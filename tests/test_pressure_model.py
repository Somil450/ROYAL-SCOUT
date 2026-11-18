"""
tests/test_pressure_model.py
Unit tests verifying context-aware pressure classification (including the exact
prompt benchmark: 5 off 30 is NOT equivalent to 50 off 18), RRR calculation,
pre-delivery state accumulation, and DLS target handling.
"""
import os
import sys
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis.data_cleaning import clean_ball_by_ball
from analysis.pressure_model import add_match_context, classify_pressure


def test_cruising_chase_5_off_30_is_normal_not_high_pressure():
    # Needing 5 runs from 30 balls (over 16, RRR = 1.0) MUST be Normal!
    cat = classify_pressure(
        {"innings": 2, "overid": 16, "balls_remaining": 30, "runs_required": 5, "wickets_remaining": 7}
    )
    assert cat == "Normal"


def test_steep_chase_50_off_18_is_high_pressure():
    # Needing 50 runs from 18 balls (RRR = 16.67) MUST be High Pressure!
    cat = classify_pressure(
        {"innings": 2, "overid": 18, "balls_remaining": 18, "runs_required": 50, "wickets_remaining": 6}
    )
    assert cat == "High Pressure"


def test_collapse_chase_30_off_24_with_3_wkts_is_high_pressure():
    # 30 off 24 (RRR = 7.5) with only 3 wickets remaining -> High Pressure
    cat = classify_pressure(
        {"innings": 2, "overid": 17, "balls_remaining": 24, "runs_required": 30, "wickets_remaining": 3}
    )
    assert cat == "High Pressure"


def test_moderate_pressure_chase():
    # 36 off 24 (RRR = 9.0) with 8 wickets remaining -> Moderate Pressure
    cat = classify_pressure(
        {"innings": 2, "overid": 17, "balls_remaining": 24, "runs_required": 36, "wickets_remaining": 8}
    )
    assert cat == "Moderate Pressure"


def test_first_innings_collapse_vs_comfortable():
    # 3 down in over 4 -> High Pressure
    assert classify_pressure({"innings": 1, "overid": 4, "wickets_fallen_before": 3, "current_run_rate": 6.5}) == "High Pressure"
    # 0 down in over 4 -> Normal
    assert classify_pressure({"innings": 1, "overid": 4, "wickets_fallen_before": 0, "current_run_rate": 8.0}) == "Normal"


def test_super_over_is_always_high_pressure():
    assert classify_pressure({"innings": 3, "overid": 1, "balls_remaining": 6, "wickets_remaining": 2}) == "High Pressure"


def test_match_context_accumulation_and_rrr():
    rows = [
        # Innings 1: 180 runs across 2 synthetic deliveries (just testing target derivation)
        dict(match_id=99, innings=1, overid=1, over_ball_num=1, innings_ball_num=1, batting_team_id=1, bowling_team_id=2, striker_id=1, striker_name="A", non_striker_id=2, non_striker_name="B", bowler_id=3, bowler_name="C", runs=6, is_four=False, is_six=True, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type=None, extras1_runs=0, extras_2_runs=0),
        dict(match_id=99, innings=1, overid=1, over_ball_num=2, innings_ball_num=2, batting_team_id=1, bowling_team_id=2, striker_id=1, striker_name="A", non_striker_id=2, non_striker_name="B", bowler_id=3, bowler_name="C", runs=4, is_four=True, is_six=False, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type=None, extras1_runs=0, extras_2_runs=0),
        # Innings 2: target = 10 + 1 = 11
        dict(match_id=99, innings=2, overid=1, over_ball_num=1, innings_ball_num=1, batting_team_id=2, bowling_team_id=1, striker_id=4, striker_name="D", non_striker_id=5, non_striker_name="E", bowler_id=6, bowler_name="F", runs=4, is_four=True, is_six=False, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type=None, extras1_runs=0, extras_2_runs=0),
        dict(match_id=99, innings=2, overid=1, over_ball_num=2, innings_ball_num=2, batting_team_id=2, bowling_team_id=1, striker_id=4, striker_name="D", non_striker_id=5, non_striker_name="E", bowler_id=6, bowler_name="F", runs=2, is_four=False, is_six=False, is_wicket=True, dismissal_type="Caught", dismissed_player_id=4, extras_type=None, extras1_runs=0, extras_2_runs=0),
    ]
    ctx = add_match_context(clean_ball_by_ball(pd.DataFrame(rows)))
    inn2 = ctx[ctx["innings"] == 2].reset_index(drop=True)
    # Before ball 1: 0 runs, 11 required from 120 balls
    assert inn2.loc[0, "runs_before"] == 0
    assert inn2.loc[0, "target"] == 11
    assert inn2.loc[0, "runs_required"] == 11
    assert inn2.loc[0, "balls_remaining"] == 120
    assert inn2.loc[0, "required_run_rate"] == pytest.approx(11 / 120 * 6, abs=0.001)
    # Before ball 2: 4 runs, 7 required from 119 balls
    assert inn2.loc[1, "runs_before"] == 4
    assert inn2.loc[1, "runs_required"] == 7
    assert inn2.loc[1, "balls_remaining"] == 119
    assert inn2.loc[1, "required_run_rate"] == pytest.approx(7 / 119 * 6, abs=0.001)

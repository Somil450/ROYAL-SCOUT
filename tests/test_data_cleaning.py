"""
tests/test_data_cleaning.py
Unit tests for delivery legality, extras accounting, bowler wicket attribution,
over-stage classification, duplicate removal, and safe player ID matching.
"""
import os
import sys
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis.data_cleaning import (
    bowler_runs_conceded,
    classify_over_stage,
    clean_ball_by_ball,
    is_batter_ball,
    is_bowler_wicket,
    is_legal_delivery,
)
from analysis.data_validation import resolve_player_id


def test_legal_delivery_classification():
    assert is_legal_delivery(None) is True
    assert is_legal_delivery(float("nan")) is True
    assert is_legal_delivery("byes") is True
    assert is_legal_delivery("legbyes") is True
    assert is_legal_delivery("Penalty") is True
    assert is_legal_delivery("wide") is False
    assert is_legal_delivery("Overstep") is False
    assert is_legal_delivery("other") is False
    assert is_legal_delivery("No Ball") is False


def test_batter_ball_faced():
    assert is_batter_ball(None) is True
    assert is_batter_ball("Overstep") is True  # Batters face no-balls
    assert is_batter_ball("byes") is True
    assert is_batter_ball("legbyes") is True
    assert is_batter_ball("wide") is False     # Wides do NOT count as balls faced


def test_bowler_wicket_attribution():
    assert is_bowler_wicket("Caught", True) is True
    assert is_bowler_wicket("Bowled", True) is True
    assert is_bowler_wicket("LBW", True) is True
    assert is_bowler_wicket("Stump", True) is True
    assert is_bowler_wicket("Hit Wicket", True) is True
    assert is_bowler_wicket("RunOut", True) is False
    assert is_bowler_wicket("Retire Out", True) is False
    assert is_bowler_wicket("Obstracting the field", True) is False
    assert is_bowler_wicket("Obstructing the field", True) is False
    assert is_bowler_wicket("Caught", False) is False


def test_bowler_runs_conceded_extras():
    # Normal boundary
    assert bowler_runs_conceded({"runs": 4, "extras_type": None, "extras1_runs": 0, "extras_2_runs": 0}) == 4
    # Wide (1 wide run charged to bowler)
    assert bowler_runs_conceded({"runs": 0, "extras_type": "wide", "extras1_runs": 1, "extras_2_runs": 0}) == 1
    # 5 wides
    assert bowler_runs_conceded({"runs": 0, "extras_type": "wide", "extras1_runs": 5, "extras_2_runs": 0}) == 5
    # No-ball (Overstep) with 4 off bat + 1 NB = 5
    assert bowler_runs_conceded({"runs": 4, "extras_type": "Overstep", "extras1_runs": 1, "extras_2_runs": 0}) == 5
    # No-ball with 4 byes (extras_2_runs=4 NOT charged to bowler, only 1 NB penalty)
    assert bowler_runs_conceded({"runs": 0, "extras_type": "Overstep", "extras1_runs": 1, "extras_2_runs": 4}) == 1
    # Byes / legbyes / penalty NOT charged to bowler
    assert bowler_runs_conceded({"runs": 0, "extras_type": "byes", "extras1_runs": 4, "extras_2_runs": 0}) == 0
    assert bowler_runs_conceded({"runs": 0, "extras_type": "legbyes", "extras1_runs": 4, "extras_2_runs": 0}) == 0
    assert bowler_runs_conceded({"runs": 0, "extras_type": "Penalty", "extras1_runs": 5, "extras_2_runs": 0}) == 0


def test_over_stage_classification():
    assert classify_over_stage(1) == "Powerplay"
    assert classify_over_stage(6) == "Powerplay"
    assert classify_over_stage(7) == "Middle"
    assert classify_over_stage(15) == "Middle"
    assert classify_over_stage(16) == "Death"
    assert classify_over_stage(20) == "Death"


def test_clean_ball_by_ball_removes_exact_duplicates():
    row = {
        "match_id": 1, "innings": 1, "overid": 1, "over_ball_num": 1, "innings_ball_num": 1,
        "batting_team_id": 10, "bowling_team_id": 20, "striker_id": 100, "striker_name": "Batter A",
        "non_striker_id": 101, "non_striker_name": "Batter B", "bowler_id": 200, "bowler_name": "Bowler X",
        "runs": 4, "is_four": True, "is_six": False, "is_wicket": False,
        "dismissal_type": None, "dismissed_player_id": None,
        "extras_type": None, "extras1_runs": 0, "extras_2_runs": 0,
    }
    df = pd.DataFrame([row, row])
    cleaned = clean_ball_by_ball(df)
    assert len(cleaned) == 1
    assert bool(cleaned.loc[0, "is_legal_delivery"]) is True
    assert int(cleaned.loc[0, "bowler_runs_conceded"]) == 4


def test_player_id_matching_handles_alias_and_blocks_homonym_merge():
    ctpm = pd.DataFrame(
        [
            {"player_id": 3782, "player_name": "M Shahrukh Khan"},
            {"player_id": 1001, "player_name": "Duplicate Name"},
            {"player_id": 1002, "player_name": "Duplicate Name"},
        ]
    )
    assert resolve_player_id("M. Shahrukh Khan", ctpm) == 3782
    # Ambiguous homonymous name must NOT be merged -> returns None
    assert resolve_player_id("Duplicate Name", ctpm) is None

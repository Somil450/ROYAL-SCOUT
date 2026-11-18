"""
tests/test_cricket_metrics.py
Unit tests for batting and bowling formulas PLUS independent raw-CSV
reconciliation against 5 shortlisted batters and 5 shortlisted bowlers.
"""
import os
import sys
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis.batting_metrics import compute_single_batter_profile
from analysis.bowling_metrics import compute_single_bowler_profile
from analysis.data_cleaning import clean_ball_by_ball, load_all_data
from analysis.pressure_model import add_match_context


def _sample_deliveries():
    """Hand-calculated mini innings: 6 legal balls + 1 wide + 1 no-ball (8 rows)."""
    rows = [
        # Ball 1: 4 off bat
        dict(match_id=1, innings=1, overid=1, over_ball_num=1, innings_ball_num=1, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=11, non_striker_name="Bat2", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=4, is_four=True, is_six=False, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type=None, extras1_runs=0, extras_2_runs=0),
        # Ball 2: wide (1 extra, NOT ball faced, NOT legal ball, +1 bowler run)
        dict(match_id=1, innings=1, overid=1, over_ball_num=2, innings_ball_num=2, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=11, non_striker_name="Bat2", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=0, is_four=False, is_six=False, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type="wide", extras1_runs=1, extras_2_runs=0),
        # Ball 3: 6 off bat on Overstep no-ball (IS ball faced, NOT legal ball, +7 bowler runs)
        dict(match_id=1, innings=1, overid=1, over_ball_num=3, innings_ball_num=3, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=11, non_striker_name="Bat2", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=6, is_four=False, is_six=True, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type="Overstep", extras1_runs=1, extras_2_runs=0),
        # Ball 4: dot ball (0 runs)
        dict(match_id=1, innings=1, overid=1, over_ball_num=4, innings_ball_num=4, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=11, non_striker_name="Bat2", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=0, is_four=False, is_six=False, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type=None, extras1_runs=0, extras_2_runs=0),
        # Ball 5: 4 legbyes (IS legal ball, IS ball faced, 0 batter runs, 0 bowler runs)
        dict(match_id=1, innings=1, overid=1, over_ball_num=5, innings_ball_num=5, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=11, non_striker_name="Bat2", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=0, is_four=False, is_six=False, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type="legbyes", extras1_runs=4, extras_2_runs=0),
        # Ball 6: 2 runs
        dict(match_id=1, innings=1, overid=1, over_ball_num=6, innings_ball_num=6, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=11, non_striker_name="Bat2", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=2, is_four=False, is_six=False, is_wicket=False, dismissal_type=None, dismissed_player_id=None, extras_type=None, extras1_runs=0, extras_2_runs=0),
        # Ball 7: RunOut of non-striker (Bat2, id=11) — NOT bowler wicket, NOT Bat1 dismissal
        dict(match_id=1, innings=1, overid=1, over_ball_num=7, innings_ball_num=7, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=11, non_striker_name="Bat2", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=0, is_four=False, is_six=False, is_wicket=True, dismissal_type="RunOut", dismissed_player_id=11, extras_type=None, extras1_runs=0, extras_2_runs=0),
        # Ball 8: Caught of Bat1 (id=10) — IS bowler wicket, IS Bat1 dismissal
        dict(match_id=1, innings=1, overid=1, over_ball_num=8, innings_ball_num=8, batting_team_id=1, bowling_team_id=2, striker_id=10, striker_name="Bat1", non_striker_id=12, non_striker_name="Bat3", bowler_id=20, bowler_name="Bowl1", batting_order=1, batting_type="RHB", bowling_type="Fast", pace_or_spin="Pace", runs=0, is_four=False, is_six=False, is_wicket=True, dismissal_type="Caught", dismissed_player_id=10, extras_type=None, extras1_runs=0, extras_2_runs=0),
    ]
    df = clean_ball_by_ball(pd.DataFrame(rows))
    return add_match_context(df)


def test_hand_calculated_batting_formulas():
    ctx = _sample_deliveries()
    prof = compute_single_batter_profile(ctx, player_id=10, player_name="Bat1")
    # Runs = 4 + 6 + 2 = 12; Balls faced = 7 (excludes only the wide)
    # Dismissals = 1 (Caught; RunOut was Bat2); Boundaries = 2 (1 four, 1 six)
    # Batter dots = balls 4, 5 (legbyes=0 bat runs), 7, 8 = 4 dots
    assert prof["runs"] == 12
    assert prof["balls_faced"] == 7
    assert prof["dismissals"] == 1
    assert prof["average"] == pytest.approx(12.0, abs=0.01)
    assert prof["strike_rate"] == pytest.approx(12 / 7 * 100, abs=0.01)
    assert prof["fours"] == 1
    assert prof["sixes"] == 1
    assert prof["boundary_pct"] == pytest.approx(2 / 7 * 100, abs=0.01)
    assert prof["dot_ball_pct"] == pytest.approx(4 / 7 * 100, abs=0.01)


def test_hand_calculated_bowling_formulas():
    ctx = _sample_deliveries()
    prof = compute_single_bowler_profile(ctx, player_id=20, player_name="Bowl1")
    # Legal balls = 6 (excludes wide & Overstep);
    # Bowler runs conceded = 4 + 1(wide) + 7(NB+6) + 0 + 0(legbyes excluded!) + 2 + 0 + 0 = 14
    # Bowler wickets = 1 (Caught only; RunOut excluded!)
    # Bowler dots (legal & bowler_runs==0) = balls 4, 5, 7, 8 = 4
    assert prof["legal_balls"] == 6
    assert prof["runs_conceded"] == 14
    assert prof["wickets"] == 1
    assert prof["economy"] == pytest.approx(14 / 6 * 6, abs=0.01)
    assert prof["bowling_avg"] == pytest.approx(14.0, abs=0.01)
    assert prof["bowling_sr"] == pytest.approx(6.0, abs=0.01)
    assert prof["dot_ball_pct"] == pytest.approx(4 / 6 * 100, abs=0.01)


def test_independent_raw_csv_reconciliation_5_batters_and_5_bowlers():
    """
    Independently verify 5 batters and 5 bowlers straight against raw ball_by_ball.csv
    to guarantee zero formula discrepancies.
    """
    raw = load_all_data()
    raw_bbb = raw["ball_by_ball"]
    clean_bbb = add_match_context(clean_ball_by_ball(raw_bbb, raw["matches"], raw["competitions"]), raw["matches"])

    five_batters = [
        (3297, "Shimron Hetmyer"),
        (4246, "Nitish Rana"),
        (3782, "M. Shahrukh Khan"),
        (7059, "Nehal Wadhera"),
        (930, "Karun Nair"),
    ]
    for pid, name in five_batters:
        # Independent raw calculation
        r_s = raw_bbb[raw_bbb["striker_id"] == pid]
        raw_runs = int(r_s["runs"].sum())
        raw_bf = int((r_s["extras_type"].fillna("") != "wide").sum())
        raw_dism = int(((raw_bbb["is_wicket"] == True) & (raw_bbb["dismissed_player_id"] == pid)).sum())  # noqa: E712

        prof = compute_single_batter_profile(clean_bbb, pid, name, p11=raw["playing_eleven"])
        assert prof["runs"] == raw_runs, f"{name} runs mismatch"
        assert prof["balls_faced"] == raw_bf, f"{name} balls faced mismatch"
        assert prof["dismissals"] == raw_dism, f"{name} dismissals mismatch"
        assert prof["strike_rate"] == pytest.approx(raw_runs / raw_bf * 100.0, abs=0.02)

    five_bowlers = [
        (4900, "Wanindu Hasaranga"),
        (1813, "Deepak Chahar"),
        (6683, "Mayank Markande"),
        (7473, "Akash Deep"),
        (37939, "Nahid Rana"),
    ]
    illegal = {"wide", "Overstep", "other"}
    b_wkts_set = {"Caught", "Bowled", "LBW", "Stump", "Hit Wicket"}
    for pid, name in five_bowlers:
        r_b = raw_bbb[raw_bbb["bowler_id"] == pid]
        et = r_b["extras_type"].fillna("")
        raw_legal = int((~et.isin(illegal)).sum())
        raw_runs = int(r_b["runs"].sum() + r_b.loc[et.isin(illegal), "extras1_runs"].sum())
        raw_wkts = int(((r_b["is_wicket"] == True) & (r_b["dismissal_type"].isin(b_wkts_set))).sum())  # noqa: E712

        prof = compute_single_bowler_profile(clean_bbb, pid, name, p11=raw["playing_eleven"])
        assert prof["legal_balls"] == raw_legal, f"{name} legal balls mismatch"
        assert prof["runs_conceded"] == raw_runs, f"{name} runs conceded mismatch"
        assert prof["wickets"] == raw_wkts, f"{name} wickets mismatch"
        assert prof["economy"] == pytest.approx(raw_runs / raw_legal * 6.0, abs=0.02)
        assert prof["vs_rhb_balls"] + prof["vs_lhb_balls"] == raw_legal


def test_external_career_and_strong_weak_points_all_20_players():
    """Verify all 20 fixed shortlist players have verified career tables + strong/weak points."""
    from analysis.constants import BATTERS, BOWLERS
    from analysis.external_career_stats import (
        EXTERNAL_BATTER_STATS,
        EXTERNAL_BOWLER_STATS,
        get_player_career_table,
    )

    for b in BATTERS:
        assert b in EXTERNAL_BATTER_STATS, f"Missing batter {b}"
        rec = EXTERNAL_BATTER_STATS[b]
        assert len(rec.get("strong_points", [])) >= 3, f"{b} needs >=3 strong points"
        assert len(rec.get("weak_points_to_work", [])) >= 3, f"{b} needs >=3 weak points"
        assert len(get_player_career_table(b, role="Batter")) >= 3
        assert isinstance(rec["total_senior_matches"], int) and rec["total_senior_matches"] > 0

    for w in BOWLERS:
        assert w in EXTERNAL_BOWLER_STATS, f"Missing bowler {w}"
        rec = EXTERNAL_BOWLER_STATS[w]
        assert len(rec.get("strong_points", [])) >= 3, f"{w} needs >=3 strong points"
        assert len(rec.get("weak_points_to_work", [])) >= 3, f"{w} needs >=3 weak points"
        assert len(get_player_career_table(w, role="Bowler")) >= 3
        assert isinstance(rec["total_senior_matches"], int)


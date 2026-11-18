"""
analysis/bowling_metrics.py
Complete cricket bowling statistics and pressure-bowling performance calculations
for ROYAL SCOUT (IPL 2027).

Formulas:
- Bowling Economy = (Runs Conceded / Legal Balls) * 6
- Bowling Average = Runs Conceded / Bowler-Credited Wickets
- Bowling Strike Rate = Legal Balls / Bowler-Credited Wickets
- Dot-Ball Percentage = (Bowler Dot Balls / Legal Balls) * 100
- Boundary Conceded Percentage = (Boundary Balls Conceded / Legal Balls) * 100
- Boundary Prevention = 100 - Boundary Conceded Percentage
- Runs Conceded = batter runs + wide/no-ball extras1_runs (NEVER total team runs,
  and excludes byes, legbyes, penalty runs, and extras_2_runs).
"""
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd


def _safe_div(num: float, den: float, mult: float = 1.0) -> Optional[float]:
    if den is None or den == 0 or pd.isna(den):
        return None
    return float(num) / float(den) * mult


def _format_overs(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def _compute_bowler_slice(sub: pd.DataFrame) -> Dict[str, Any]:
    """Compute core bowling metrics for an arbitrary delivery slice."""
    legal_balls = int(sub["is_legal_delivery"].sum())
    runs = int(sub["bowler_runs_conceded"].sum())
    wickets = int(sub["is_bowler_wicket"].sum())
    dots = int(sub["is_bowler_dot"].sum())
    bnds = int(sub["is_boundary"].sum())
    wides = int(sub["is_wide"].sum()) if "is_wide" in sub.columns else 0
    noballs = int(sub["is_noball"].sum()) if "is_noball" in sub.columns else 0
    innings = int(sub.groupby(["match_id", "innings"]).ngroups) if len(sub) else 0
    matches = int(sub["match_id"].nunique()) if len(sub) else 0

    econ = _safe_div(runs, legal_balls, 6.0)
    avg = _safe_div(runs, wickets, 1.0)
    sr = _safe_div(legal_balls, wickets, 1.0)
    dot_pct = _safe_div(dots, legal_balls, 100.0)
    bnd_pct = _safe_div(bnds, legal_balls, 100.0)
    bnd_prev = (100.0 - bnd_pct) if bnd_pct is not None else None
    wpm = _safe_div(wickets, innings, 1.0)
    wkts_per_24 = _safe_div(wickets, legal_balls, 24.0)  # wickets per 4-over spell

    return {
        "matches": matches,
        "innings": innings,
        "legal_balls": legal_balls,
        "overs": _format_overs(legal_balls),
        "runs_conceded": runs,
        "wickets": wickets,
        "economy": round(econ, 2) if econ is not None else None,
        "bowling_avg": round(avg, 2) if avg is not None else None,
        "bowling_sr": round(sr, 2) if sr is not None else None,
        "dot_ball_pct": round(dot_pct, 2) if dot_pct is not None else None,
        "boundary_balls": bnds,
        "boundary_pct": round(bnd_pct, 2) if bnd_pct is not None else None,
        "boundary_prevention": round(bnd_prev, 2) if bnd_prev is not None else None,
        "wickets_per_spell": round(wpm, 2) if wpm is not None else None,
        "wickets_per_24_balls": round(wkts_per_24, 2) if wkts_per_24 is not None else None,
        "wides": wides,
        "noballs": noballs,
    }


def compute_single_bowler_profile(
    bbb_ctx: pd.DataFrame,
    player_id: int,
    player_name: str,
    p11: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Compute complete overall, phase, defending, and pressure bowling metrics for one player."""
    b_df = bbb_ctx[bbb_ctx["bowler_id"] == player_id]

    valid_match_ids = set(bbb_ctx["match_id"].unique())
    if p11 is not None:
        p11_m = set(
            p11[(p11["player_id"] == player_id) & (p11["is_played"] == True)]["match_id"].unique()  # noqa: E712
        ) & valid_match_ids
    else:
        p11_m = set()
    bbb_m = set(b_df["match_id"].unique())
    total_matches = len(p11_m | bbb_m)

    if len(b_df) == 0:
        return {
            "player_name": player_name,
            "player_id": int(player_id),
            "has_data": False,
            "matches": total_matches,
            "bowling_innings": 0,
            "legal_balls": 0,
            "overs": "0.0",
            "runs_conceded": 0,
            "wickets": 0,
            "bowling_avg": None,
            "economy": None,
            "bowling_sr": None,
            "dot_ball_pct": None,
            "boundary_balls": 0,
            "boundary_pct": None,
            "boundary_prevention": None,
            "wickets_per_match": None,
            "multi_wicket_spells_2plus": 0,
            "multi_wicket_spells_3plus": 0,
            "bowling_type_ds": None,
            "pace_or_spin_ds": None,
            "powerplay_balls": 0,
            "powerplay_econ": None,
            "powerplay_wickets": 0,
            "middle_balls": 0,
            "middle_econ": None,
            "middle_wickets": 0,
            "death_balls": 0,
            "death_econ": None,
            "death_wickets": 0,
            "defending_balls": 0,
            "defending_econ": None,
            "defending_wickets": 0,
            "normal_balls": 0,
            "normal_econ": None,
            "normal_wickets": 0,
            "normal_dot_pct": None,
            "high_pressure_matches": 0,
            "high_pressure_spells": 0,
            "high_pressure_balls": 0,
            "high_pressure_runs": 0,
            "high_pressure_wickets": 0,
            "high_pressure_econ": None,
            "high_pressure_dot_pct": None,
            # Combined pressure (High + Moderate)
            "pressure_matches": 0,
            "pressure_spells": 0,
            "pressure_balls": 0,
            "pressure_runs": 0,
            "pressure_wickets": 0,
            "pressure_econ": None,
            "pressure_bowling_avg": None,
            "pressure_bowling_sr": None,
            "pressure_dot_pct": None,
            "pressure_boundary_pct": None,
            "pressure_boundary_prevention": None,
            "pressure_wickets_per_24": None,
            "econ_delta_normal_minus_pressure": None,
            "pressure_consistency_pct": None,
            "pressure_econ_std": None,
            "recent_5_spells_wickets": 0,
            "recent_5_spells_econ": None,
            "vs_rhb_balls": 0,
            "vs_rhb_wickets": 0,
            "vs_rhb_econ": None,
            "vs_lhb_balls": 0,
            "vs_lhb_wickets": 0,
            "vs_lhb_econ": None,
            "competitions_list": [],
            "teams_list": [],
        }

    overall = _compute_bowler_slice(b_df)

    # Multi-wicket spells
    spell_wkts = b_df.groupby(["match_id", "innings"])["is_bowler_wicket"].sum()
    multi_2 = int((spell_wkts >= 2).sum())
    multi_3 = int((spell_wkts >= 3).sum())
    wpm = _safe_div(overall["wickets"], max(total_matches, overall["innings"]), 1.0)

    # Dataset bowling style
    bt_vals = b_df["bowling_type"].dropna()
    bowling_type_ds = str(bt_vals.mode().iloc[0]) if len(bt_vals) else None
    ps_vals = b_df["pace_or_spin"].dropna()
    pace_or_spin_ds = str(ps_vals.mode().iloc[0]) if len(ps_vals) else None

    # Phase splits
    phases = {}
    for ph in ["Powerplay", "Middle", "Death"]:
        phases[ph] = _compute_bowler_slice(b_df[b_df["over_stage"] == ph])

    # Defending targets (innings == 2)
    defend = _compute_bowler_slice(b_df[b_df["innings"] == 2])

    # Pressure splits
    norm = _compute_bowler_slice(b_df[b_df["pressure_category"] == "Normal"])
    high = _compute_bowler_slice(b_df[b_df["pressure_category"] == "High Pressure"])
    pres_df = b_df[b_df["pressure_category"].isin(["High Pressure", "Moderate Pressure"])]
    pres = _compute_bowler_slice(pres_df)

    # Economy delta: normal_econ - pressure_econ (positive means tighter under pressure!)
    econ_delta = (
        round(norm["economy"] - pres["economy"], 2)
        if norm["economy"] is not None and pres["economy"] is not None
        else None
    )

    # Consistency across pressure spells:
    # Share of meaningful pressure spells (>= 4 legal balls) with econ <= 9.0 OR taking >= 1 wicket at econ <= 10.5
    pres_spells = (
        pres_df.groupby(["match_id", "innings"])
        .agg(
            runs=("bowler_runs_conceded", "sum"),
            balls=("is_legal_delivery", "sum"),
            wkts=("is_bowler_wicket", "sum"),
        )
        .reset_index()
    )
    meaningful = pres_spells[pres_spells["balls"] >= 4].copy()
    if len(meaningful) > 0:
        meaningful["econ"] = meaningful["runs"] / meaningful["balls"] * 6.0
        good_spell = (meaningful["econ"] <= 9.0) | ((meaningful["wkts"] >= 1) & (meaningful["econ"] <= 10.5))
        # Laplace-smoothed consistency prevents 1/1 spell from receiving an artificial 100%
        consistency_pct = round(float((good_spell.sum() + 0.5) / (len(good_spell) + 1.0)) * 100.0, 2)
        econ_std = round(float(meaningful["econ"].std(ddof=0)), 2) if len(meaningful) > 1 else 0.0
    elif len(pres_spells) > 0:
        valid_sp = pres_spells[pres_spells["balls"] > 0].copy()
        if len(valid_sp) > 0:
            valid_sp["econ"] = valid_sp["runs"] / valid_sp["balls"] * 6.0
            good_sp = valid_sp["econ"] <= 9.0
            consistency_pct = round(float((good_sp.sum() + 0.5) / (len(good_sp) + 1.0)) * 100.0, 2)
            econ_std = round(float(valid_sp["econ"].std(ddof=0)), 2) if len(valid_sp) > 1 else 0.0
        else:
            consistency_pct, econ_std = None, None
    else:
        consistency_pct, econ_std = None, None

    # Recent form (last 5 bowling spells)
    if "match_date" in b_df.columns:
        sp_dates = (
            b_df.groupby(["match_id", "innings"])
            .agg(
                match_date=("match_date", "first"),
                runs=("bowler_runs_conceded", "sum"),
                balls=("is_legal_delivery", "sum"),
                wkts=("is_bowler_wicket", "sum"),
            )
            .sort_values("match_date", ascending=False)
            .head(5)
        )
        rec_wkts = int(sp_dates["wkts"].sum())
        rec_balls = int(sp_dates["balls"].sum())
        rec_runs = int(sp_dates["runs"].sum())
        rec_econ = round(rec_runs / rec_balls * 6.0, 2) if rec_balls > 0 else None
    else:
        rec_wkts, rec_econ = 0, None

    comps_list = sorted(b_df["comp_name"].dropna().unique().tolist()) if "comp_name" in b_df.columns else []

    # Matchup splits: vs RHB vs LHB (from actual ball-by-ball `batting_type`)
    if "batting_type" in b_df.columns:
        bt_norm = b_df["batting_type"].astype(str).str.strip().str.upper()
        rhb_sl = _compute_bowler_slice(b_df[bt_norm == "RHB"])
        lhb_sl = _compute_bowler_slice(b_df[bt_norm == "LHB"])
    else:
        rhb_sl = {"legal_balls": 0, "wickets": 0, "economy": None}
        lhb_sl = {"legal_balls": 0, "wickets": 0, "economy": None}

    return {
        "player_name": player_name,
        "player_id": int(player_id),
        "has_data": True,
        "matches": total_matches,
        "bowling_innings": overall["innings"],
        "legal_balls": overall["legal_balls"],
        "overs": overall["overs"],
        "runs_conceded": overall["runs_conceded"],
        "wickets": overall["wickets"],
        "bowling_avg": overall["bowling_avg"],
        "economy": overall["economy"],
        "bowling_sr": overall["bowling_sr"],
        "dot_ball_pct": overall["dot_ball_pct"],
        "boundary_balls": overall["boundary_balls"],
        "boundary_pct": overall["boundary_pct"],
        "boundary_prevention": overall["boundary_prevention"],
        "wickets_per_match": round(wpm, 2) if wpm is not None else None,
        "multi_wicket_spells_2plus": multi_2,
        "multi_wicket_spells_3plus": multi_3,
        "bowling_type_ds": bowling_type_ds,
        "pace_or_spin_ds": pace_or_spin_ds,
        # Phases
        "powerplay_balls": phases["Powerplay"]["legal_balls"],
        "powerplay_econ": phases["Powerplay"]["economy"],
        "powerplay_wickets": phases["Powerplay"]["wickets"],
        "middle_balls": phases["Middle"]["legal_balls"],
        "middle_econ": phases["Middle"]["economy"],
        "middle_wickets": phases["Middle"]["wickets"],
        "death_balls": phases["Death"]["legal_balls"],
        "death_econ": phases["Death"]["economy"],
        "death_wickets": phases["Death"]["wickets"],
        # Defending
        "defending_balls": defend["legal_balls"],
        "defending_econ": defend["economy"],
        "defending_wickets": defend["wickets"],
        # Normal
        "normal_balls": norm["legal_balls"],
        "normal_econ": norm["economy"],
        "normal_wickets": norm["wickets"],
        "normal_dot_pct": norm["dot_ball_pct"],
        # High Pressure
        "high_pressure_matches": high["matches"],
        "high_pressure_spells": high["innings"],
        "high_pressure_balls": high["legal_balls"],
        "high_pressure_runs": high["runs_conceded"],
        "high_pressure_wickets": high["wickets"],
        "high_pressure_econ": high["economy"],
        "high_pressure_dot_pct": high["dot_ball_pct"],
        # Combined Pressure (High + Moderate)
        "pressure_matches": pres["matches"],
        "pressure_spells": pres["innings"],
        "pressure_balls": pres["legal_balls"],
        "pressure_runs": pres["runs_conceded"],
        "pressure_wickets": pres["wickets"],
        "pressure_econ": pres["economy"],
        "pressure_bowling_avg": pres["bowling_avg"],
        "pressure_bowling_sr": pres["bowling_sr"],
        "pressure_dot_pct": pres["dot_ball_pct"],
        "pressure_boundary_pct": pres["boundary_pct"],
        "pressure_boundary_prevention": pres["boundary_prevention"],
        "pressure_wickets_per_24": pres["wickets_per_24_balls"],
        "econ_delta_normal_minus_pressure": econ_delta,
        "pressure_consistency_pct": consistency_pct,
        "pressure_econ_std": econ_std,
        "recent_5_spells_wickets": rec_wkts,
        "recent_5_spells_econ": rec_econ,
        "vs_rhb_balls": rhb_sl["legal_balls"],
        "vs_rhb_wickets": rhb_sl["wickets"],
        "vs_rhb_econ": rhb_sl["economy"],
        "vs_lhb_balls": lhb_sl["legal_balls"],
        "vs_lhb_wickets": lhb_sl["wickets"],
        "vs_lhb_econ": lhb_sl["economy"],
        "competitions_list": comps_list,
    }


def calculate_bowling_stats(
    bbb_ctx: pd.DataFrame,
    registry: pd.DataFrame,
    p11: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Calculate full bowling + pressure statistics for all 10 shortlisted bowlers."""
    bowlers_reg = registry[registry["role_group"] == "Bowler"]
    rows: List[Dict[str, Any]] = []
    for rec in bowlers_reg.itertuples():
        if pd.isna(rec.player_id):
            rows.append(
                {
                    "player_name": rec.player_name,
                    "player_id": None,
                    "has_data": False,
                    "matches": 0,
                    "bowling_innings": 0,
                    "legal_balls": 0,
                    "wickets": 0,
                }
            )
        else:
            profile = compute_single_bowler_profile(
                bbb_ctx, int(rec.player_id), str(rec.player_name), p11=p11
            )
            profile["teams_list"] = list(rec.teams) if isinstance(rec.teams, list) else []
            profile["coverage_status"] = rec.coverage_status
            rows.append(profile)
    return pd.DataFrame(rows)


def get_bowling_phase_breakdown(bbb_ctx: pd.DataFrame, player_id: int) -> pd.DataFrame:
    """Breakdown of bowling performance across Powerplay, Middle, and Death overs."""
    b_df = bbb_ctx[bbb_ctx["bowler_id"] == player_id]
    rows = []
    for ph in ["Powerplay", "Middle", "Death"]:
        st = _compute_bowler_slice(b_df[b_df["over_stage"] == ph])
        rows.append(
            {
                "phase": ph,
                "legal_balls": st["legal_balls"],
                "overs": st["overs"],
                "runs_conceded": st["runs_conceded"],
                "wickets": st["wickets"],
                "economy": st["economy"],
                "bowling_avg": st["bowling_avg"],
                "bowling_sr": st["bowling_sr"],
                "dot_ball_pct": st["dot_ball_pct"],
                "boundary_prevention": st["boundary_prevention"],
            }
        )
    return pd.DataFrame(rows)


def get_bowling_season_breakdown(bbb_ctx: pd.DataFrame, player_id: int) -> pd.DataFrame:
    """Season-wise bowling & pressure performance for one player."""
    b_df = bbb_ctx[bbb_ctx["bowler_id"] == player_id]
    if len(b_df) == 0 or "year" not in b_df.columns:
        return pd.DataFrame()
    rows = []
    for yr, grp in b_df.dropna(subset=["year"]).groupby("year"):
        yr_int = int(yr)
        st = _compute_bowler_slice(grp)
        pst = _compute_bowler_slice(grp[grp["pressure_category"].isin(["High Pressure", "Moderate Pressure"])])
        rows.append(
            {
                "year": yr_int,
                "spells": st["innings"],
                "legal_balls": st["legal_balls"],
                "wickets": st["wickets"],
                "economy": st["economy"],
                "bowling_avg": st["bowling_avg"],
                "pressure_balls": pst["legal_balls"],
                "pressure_wickets": pst["wickets"],
                "pressure_econ": pst["economy"],
            }
        )
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)

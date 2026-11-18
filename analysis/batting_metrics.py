"""
analysis/batting_metrics.py
Complete cricket batting statistics and pressure-batting performance calculations
for ROYAL SCOUT (IPL 2027).

Formulas:
- Batting Strike Rate = (Runs / Balls Faced) * 100
- Batting Average = Runs / Dismissals (None if 0 dismissals)
- Boundary Percentage = ((Fours + Sixes) / Balls Faced) * 100
- Dot-Ball Percentage = (Batter Dot Balls / Balls Faced) * 100
- Balls per Boundary = Balls Faced / (Fours + Sixes)
- Balls Faced excludes wides (`is_batter_ball == True`).
- Dismissals use `dismissed_player_id == player_id` (accurate even on non-striker run-outs).
"""
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd


def _safe_div(num: float, den: float, mult: float = 1.0) -> Optional[float]:
    if den is None or den == 0 or pd.isna(den):
        return None
    return float(num) / float(den) * mult


def _compute_batter_slice(
    sub_striker: pd.DataFrame,
    sub_dismissals: pd.DataFrame,
) -> Dict[str, Any]:
    """Compute core batting stats for an arbitrary delivery slice."""
    balls = int(sub_striker["is_batter_ball"].sum())
    runs = int(sub_striker["runs"].sum())
    fours = int(sub_striker["is_four"].sum())
    sixes = int(sub_striker["is_six"].sum())
    boundaries = fours + sixes
    dots = int(sub_striker["is_batter_dot"].sum())
    dismissals = int(len(sub_dismissals))
    innings = int(sub_striker.groupby(["match_id", "innings"]).ngroups) if len(sub_striker) else 0
    matches = int(sub_striker["match_id"].nunique()) if len(sub_striker) else 0

    sr = _safe_div(runs, balls, 100.0)
    avg = _safe_div(runs, dismissals, 1.0) if dismissals > 0 else (float(runs) if runs > 0 and innings > 0 else None)
    # True average is None (not out) when 0 dismissals; also track strict_avg
    strict_avg = _safe_div(runs, dismissals, 1.0)
    bnd_pct = _safe_div(boundaries, balls, 100.0)
    dot_pct = _safe_div(dots, balls, 100.0)
    bpb = _safe_div(balls, boundaries, 1.0)
    dism_freq = _safe_div(dismissals, balls, 100.0)  # dismissals per 100 balls

    return {
        "matches": matches,
        "innings": innings,
        "runs": runs,
        "balls_faced": balls,
        "dismissals": dismissals,
        "not_outs": max(0, innings - dismissals),
        "average": round(strict_avg, 2) if strict_avg is not None else None,
        "effective_avg": round(avg, 2) if avg is not None else None,
        "strike_rate": round(sr, 2) if sr is not None else None,
        "fours": fours,
        "sixes": sixes,
        "boundaries": boundaries,
        "boundary_pct": round(bnd_pct, 2) if bnd_pct is not None else None,
        "dot_ball_pct": round(dot_pct, 2) if dot_pct is not None else None,
        "balls_per_boundary": round(bpb, 2) if bpb is not None else None,
        "dismissal_freq_per_100": round(dism_freq, 2) if dism_freq is not None else None,
    }


def compute_single_batter_profile(
    bbb_ctx: pd.DataFrame,
    player_id: int,
    player_name: str,
    p11: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Compute complete overall, phase, chase, and pressure batting metrics for one player."""
    # All balls where player was striker or non-striker (for accurate dismissals & innings)
    s_df = bbb_ctx[bbb_ctx["striker_id"] == player_id]
    d_df = bbb_ctx[(bbb_ctx["is_wicket"] == True) & (bbb_ctx["dismissed_player_id"] == player_id)]  # noqa: E712

    # Matches played (union of p11 is_played in filtered matches and bbb appearances)
    valid_match_ids = set(bbb_ctx["match_id"].unique())
    if p11 is not None:
        p11_m = set(
            p11[(p11["player_id"] == player_id) & (p11["is_played"] == True)]["match_id"].unique()  # noqa: E712
        ) & valid_match_ids
    else:
        p11_m = set()
    bbb_m = set(s_df["match_id"].unique()) | set(
        bbb_ctx[bbb_ctx["non_striker_id"] == player_id]["match_id"].unique()
    )
    total_matches = len(p11_m | bbb_m)

    if len(s_df) == 0:
        return {
            "player_name": player_name,
            "player_id": int(player_id),
            "has_data": False,
            "matches": total_matches,
            "innings": 0,
            "runs": 0,
            "balls_faced": 0,
            "average": None,
            "strike_rate": None,
            "fours": 0,
            "sixes": 0,
            "boundary_pct": None,
            "dot_ball_pct": None,
            "balls_per_boundary": None,
            "dismissals": 0,
            "not_outs": 0,
            "highest_score": None,
            "highest_score_not_out": False,
            "batting_type_ds": None,
            "typical_batting_pos": None,
            "powerplay_sr": None,
            "middle_sr": None,
            "death_sr": None,
            "powerplay_runs": 0,
            "middle_runs": 0,
            "death_runs": 0,
            "batting_first_sr": None,
            "batting_first_avg": None,
            "chasing_sr": None,
            "chasing_avg": None,
            "successful_chase_runs": 0,
            "successful_chase_balls": 0,
            "successful_chase_sr": None,
            "successful_chase_avg": None,
            # Pressure metrics
            "normal_matches": 0,
            "normal_innings": 0,
            "normal_runs": 0,
            "normal_balls": 0,
            "normal_sr": None,
            "normal_avg": None,
            "normal_dot_pct": None,
            "normal_boundary_pct": None,
            "moderate_runs": 0,
            "moderate_balls": 0,
            "moderate_sr": None,
            "high_pressure_matches": 0,
            "high_pressure_innings": 0,
            "high_pressure_runs": 0,
            "high_pressure_balls": 0,
            "high_pressure_sr": None,
            "high_pressure_avg": None,
            "high_pressure_dot_pct": None,
            "high_pressure_boundary_pct": None,
            # Combined pressure (High + Moderate, primary pressure pool for reliability)
            "pressure_matches": 0,
            "pressure_innings": 0,
            "pressure_runs": 0,
            "pressure_balls": 0,
            "pressure_dismissals": 0,
            "pressure_sr": None,
            "pressure_avg": None,
            "pressure_effective_avg": None,
            "pressure_dot_pct": None,
            "pressure_boundary_pct": None,
            "pressure_dismissal_freq": None,
            "pressure_vs_normal_sr_delta": None,
            "pressure_vs_normal_avg_delta": None,
            "wickets_falling_runs": 0,
            "wickets_falling_balls": 0,
            "wickets_falling_sr": None,
            "high_rrr_runs": 0,
            "high_rrr_balls": 0,
            "high_rrr_sr": None,
            "pressure_consistency_pct": None,
            "pressure_sr_std": None,
            "recent_5_inn_runs": 0,
            "recent_5_inn_sr": None,
            "pace_runs": 0,
            "pace_balls": 0,
            "pace_sr": None,
            "pace_avg": None,
            "spin_runs": 0,
            "spin_balls": 0,
            "spin_sr": None,
            "spin_avg": None,
            "top_dismissal_mode": None,
            "competitions_list": [],
            "teams_list": [],
        }

    overall = _compute_batter_slice(s_df, d_df)

    # Highest score (per match+innings)
    inn_scores = s_df.groupby(["match_id", "innings"])["runs"].sum()
    dism_keys = set(zip(d_df["match_id"], d_df["innings"]))
    if len(inn_scores):
        max_idx = inn_scores.idxmax()
        highest_score = int(inn_scores.loc[max_idx])
        highest_not_out = max_idx not in dism_keys
    else:
        highest_score = None
        highest_not_out = False

    # Batting style & typical batting order from dataset
    bt_vals = s_df["batting_type"].dropna()
    batting_type_ds = str(bt_vals.mode().iloc[0]) if len(bt_vals) else None
    bo_vals = pd.to_numeric(s_df["batting_order"], errors="coerce").dropna()
    typical_pos = int(round(bo_vals.median())) if len(bo_vals) else None

    # Phase splits
    phases = {}
    for ph in ["Powerplay", "Middle", "Death"]:
        p_s = s_df[s_df["over_stage"] == ph]
        p_d = d_df[d_df["over_stage"] == ph]
        phases[ph] = _compute_batter_slice(p_s, p_d)

    # Batting first (innings == 1) vs Chasing (innings == 2)
    bf_s = s_df[s_df["innings"] == 1]
    bf_d = d_df[d_df["innings"] == 1]
    bf = _compute_batter_slice(bf_s, bf_d)

    ch_s = s_df[s_df["innings"] == 2]
    ch_d = d_df[d_df["innings"] == 2]
    ch = _compute_batter_slice(ch_s, ch_d)

    # Successful chases (innings == 2 and batting_team_id == win_team_id)
    if "win_team_id" in s_df.columns:
        sc_s = s_df[(s_df["innings"] == 2) & (s_df["batting_team_id"] == s_df["win_team_id"])]
        sc_d = d_df[(d_df["innings"] == 2) & (d_df["batting_team_id"] == d_df["win_team_id"])]
        sc = _compute_batter_slice(sc_s, sc_d)
    else:
        sc = {"runs": 0, "balls_faced": 0, "strike_rate": None, "average": None}

    # Pressure splits
    norm_s = s_df[s_df["pressure_category"] == "Normal"]
    norm_d = d_df[d_df["pressure_category"] == "Normal"]
    norm = _compute_batter_slice(norm_s, norm_d)

    mod_s = s_df[s_df["pressure_category"] == "Moderate Pressure"]
    mod_d = d_df[d_df["pressure_category"] == "Moderate Pressure"]
    mod = _compute_batter_slice(mod_s, mod_d)

    high_s = s_df[s_df["pressure_category"] == "High Pressure"]
    high_d = d_df[d_df["pressure_category"] == "High Pressure"]
    high = _compute_batter_slice(high_s, high_d)

    # Combined pressure (High + Moderate Pressure)
    pres_s = s_df[s_df["pressure_category"].isin(["High Pressure", "Moderate Pressure"])]
    pres_d = d_df[d_df["pressure_category"].isin(["High Pressure", "Moderate Pressure"])]
    pres = _compute_batter_slice(pres_s, pres_d)

    # Specific sub-pressure scenarios:
    # 1. Wickets falling (>=3 wickets down before delivery)
    wf_s = s_df[s_df["wickets_fallen_before"] >= 3]
    wf_d = d_df[d_df["wickets_fallen_before"] >= 3]
    wf = _compute_batter_slice(wf_s, wf_d)

    # 2. High RRR chasing (RRR >= 10)
    hrrr_s = s_df[(s_df["innings"] == 2) & (s_df["required_run_rate"] >= 10.0)]
    hrrr_d = d_df[(d_df["innings"] == 2) & (d_df["required_run_rate"] >= 10.0)]
    hrrr = _compute_batter_slice(hrrr_s, hrrr_d)

    # Pressure-vs-Normal deltas
    sr_delta = (
        round(pres["strike_rate"] - norm["strike_rate"], 2)
        if pres["strike_rate"] is not None and norm["strike_rate"] is not None
        else None
    )
    avg_delta = (
        round(pres["effective_avg"] - norm["effective_avg"], 2)
        if pres["effective_avg"] is not None and norm["effective_avg"] is not None
        else None
    )

    # Consistency across pressure innings:
    # For each pressure innings with >= 4 balls faced, evaluate innings pressure SR.
    # Consistency % = share of meaningful pressure innings with SR >= 120 OR >= 15 pressure runs at SR >= 105.
    pres_inn_stats = (
        pres_s.groupby(["match_id", "innings"])
        .agg(runs=("runs", "sum"), balls=("is_batter_ball", "sum"))
        .reset_index()
    )
    pres_inn_meaningful = pres_inn_stats[pres_inn_stats["balls"] >= 4].copy()
    if len(pres_inn_meaningful) > 0:
        pres_inn_meaningful["sr"] = pres_inn_meaningful["runs"] / pres_inn_meaningful["balls"] * 100.0
        good_inn = (
            (pres_inn_meaningful["sr"] >= 120.0)
            | ((pres_inn_meaningful["runs"] >= 15) & (pres_inn_meaningful["sr"] >= 105.0))
        )
        # Laplace-smoothed consistency rate prevents 1/1 innings from scoring an artificial 100%
        consistency_pct = round(float((good_inn.sum() + 0.5) / (len(good_inn) + 1.0)) * 100.0, 2)
        pressure_sr_std = round(float(pres_inn_meaningful["sr"].std(ddof=0)), 2) if len(pres_inn_meaningful) > 1 else 0.0
    elif len(pres_inn_stats) > 0:
        pres_inn_stats["sr"] = np.where(
            pres_inn_stats["balls"] > 0, pres_inn_stats["runs"] / pres_inn_stats["balls"] * 100.0, 0.0
        )
        good_inn = pres_inn_stats["sr"] >= 120.0
        consistency_pct = round(float((good_inn.sum() + 0.5) / (len(good_inn) + 1.0)) * 100.0, 2)
        pressure_sr_std = round(float(pres_inn_stats["sr"].std(ddof=0)), 2) if len(pres_inn_stats) > 1 else 0.0
    else:
        consistency_pct = None
        pressure_sr_std = None

    # Recent form (last 5 batting innings by match_date)
    if "match_date" in s_df.columns:
        inn_dates = (
            s_df.groupby(["match_id", "innings"])
            .agg(
                match_date=("match_date", "first"),
                runs=("runs", "sum"),
                balls=("is_batter_ball", "sum"),
            )
            .sort_values("match_date", ascending=False)
            .head(5)
        )
        rec_runs = int(inn_dates["runs"].sum())
        rec_balls = int(inn_dates["balls"].sum())
        rec_sr = round(rec_runs / rec_balls * 100.0, 2) if rec_balls > 0 else None
    else:
        rec_runs, rec_sr = 0, None

    comps_list = sorted(s_df["comp_name"].dropna().unique().tolist()) if "comp_name" in s_df.columns else []

    # Pace vs Spin splits (from actual ball-by-ball `pace_or_spin`)
    if "pace_or_spin" in s_df.columns:
        ps_norm = s_df["pace_or_spin"].astype(str).str.strip().str.lower()
        pd_norm = d_df["pace_or_spin"].astype(str).str.strip().str.lower() if len(d_df) else pd.Series([], dtype=str)
        pace_sl = _compute_batter_slice(s_df[ps_norm == "pace"], d_df[pd_norm == "pace"] if len(d_df) else d_df)
        spin_sl = _compute_batter_slice(s_df[ps_norm == "spin"], d_df[pd_norm == "spin"] if len(d_df) else d_df)
    else:
        pace_sl = {"runs": 0, "balls_faced": 0, "strike_rate": None, "average": None}
        spin_sl = {"runs": 0, "balls_faced": 0, "strike_rate": None, "average": None}

    # Most common dismissal mode
    top_dism = None
    if len(d_df) > 0 and "dismissal_type" in d_df.columns:
        d_counts = d_df["dismissal_type"].dropna().value_counts()
        if len(d_counts) > 0:
            top_dism = f"{d_counts.index[0]} ({int(d_counts.iloc[0])}/{len(d_df)})"

    return {
        "player_name": player_name,
        "player_id": int(player_id),
        "has_data": True,
        "matches": total_matches,
        "innings": overall["innings"],
        "runs": overall["runs"],
        "balls_faced": overall["balls_faced"],
        "average": overall["average"],
        "effective_avg": overall["effective_avg"],
        "strike_rate": overall["strike_rate"],
        "fours": overall["fours"],
        "sixes": overall["sixes"],
        "boundary_pct": overall["boundary_pct"],
        "dot_ball_pct": overall["dot_ball_pct"],
        "balls_per_boundary": overall["balls_per_boundary"],
        "dismissals": overall["dismissals"],
        "not_outs": overall["not_outs"],
        "highest_score": highest_score,
        "highest_score_not_out": highest_not_out,
        "batting_type_ds": batting_type_ds,
        "typical_batting_pos": typical_pos,
        # Phases
        "powerplay_runs": phases["Powerplay"]["runs"],
        "powerplay_balls": phases["Powerplay"]["balls_faced"],
        "powerplay_sr": phases["Powerplay"]["strike_rate"],
        "middle_runs": phases["Middle"]["runs"],
        "middle_balls": phases["Middle"]["balls_faced"],
        "middle_sr": phases["Middle"]["strike_rate"],
        "death_runs": phases["Death"]["runs"],
        "death_balls": phases["Death"]["balls_faced"],
        "death_sr": phases["Death"]["strike_rate"],
        # First vs Chasing
        "batting_first_runs": bf["runs"],
        "batting_first_balls": bf["balls_faced"],
        "batting_first_sr": bf["strike_rate"],
        "batting_first_avg": bf["average"],
        "chasing_runs": ch["runs"],
        "chasing_balls": ch["balls_faced"],
        "chasing_sr": ch["strike_rate"],
        "chasing_avg": ch["average"],
        "successful_chase_runs": sc["runs"],
        "successful_chase_balls": sc["balls_faced"],
        "successful_chase_sr": sc["strike_rate"],
        "successful_chase_avg": sc["average"],
        # Normal
        "normal_matches": norm["matches"],
        "normal_innings": norm["innings"],
        "normal_runs": norm["runs"],
        "normal_balls": norm["balls_faced"],
        "normal_sr": norm["strike_rate"],
        "normal_avg": norm["average"],
        "normal_dot_pct": norm["dot_ball_pct"],
        "normal_boundary_pct": norm["boundary_pct"],
        # Moderate Pressure
        "moderate_runs": mod["runs"],
        "moderate_balls": mod["balls_faced"],
        "moderate_sr": mod["strike_rate"],
        # High Pressure
        "high_pressure_matches": high["matches"],
        "high_pressure_innings": high["innings"],
        "high_pressure_runs": high["runs"],
        "high_pressure_balls": high["balls_faced"],
        "high_pressure_sr": high["strike_rate"],
        "high_pressure_avg": high["average"],
        "high_pressure_dot_pct": high["dot_ball_pct"],
        "high_pressure_boundary_pct": high["boundary_pct"],
        # Combined Pressure (High + Moderate)
        "pressure_matches": pres["matches"],
        "pressure_innings": pres["innings"],
        "pressure_runs": pres["runs"],
        "pressure_balls": pres["balls_faced"],
        "pressure_dismissals": pres["dismissals"],
        "pressure_sr": pres["strike_rate"],
        "pressure_avg": pres["average"],
        "pressure_effective_avg": pres["effective_avg"],
        "pressure_dot_pct": pres["dot_ball_pct"],
        "pressure_boundary_pct": pres["boundary_pct"],
        "pressure_dismissal_freq": pres["dismissal_freq_per_100"],
        "pressure_vs_normal_sr_delta": sr_delta,
        "pressure_vs_normal_avg_delta": avg_delta,
        # Sub-pressure situations
        "wickets_falling_runs": wf["runs"],
        "wickets_falling_balls": wf["balls_faced"],
        "wickets_falling_sr": wf["strike_rate"],
        "high_rrr_runs": hrrr["runs"],
        "high_rrr_balls": hrrr["balls_faced"],
        "high_rrr_sr": hrrr["strike_rate"],
        "pressure_consistency_pct": consistency_pct,
        "pressure_sr_std": pressure_sr_std,
        "recent_5_inn_runs": rec_runs,
        "recent_5_inn_sr": rec_sr,
        "pace_runs": pace_sl["runs"],
        "pace_balls": pace_sl["balls_faced"],
        "pace_sr": pace_sl["strike_rate"],
        "pace_avg": pace_sl["average"],
        "spin_runs": spin_sl["runs"],
        "spin_balls": spin_sl["balls_faced"],
        "spin_sr": spin_sl["strike_rate"],
        "spin_avg": spin_sl["average"],
        "top_dismissal_mode": top_dism,
        "competitions_list": comps_list,
    }


def calculate_batting_stats(
    bbb_ctx: pd.DataFrame,
    registry: pd.DataFrame,
    p11: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Calculate full batting + pressure statistics for all 10 shortlisted batters."""
    batters_reg = registry[registry["role_group"] == "Batter"]
    rows: List[Dict[str, Any]] = []
    for rec in batters_reg.itertuples():
        if pd.isna(rec.player_id):
            rows.append(
                {
                    "player_name": rec.player_name,
                    "player_id": None,
                    "has_data": False,
                    "matches": 0,
                    "innings": 0,
                    "runs": 0,
                    "balls_faced": 0,
                }
            )
        else:
            profile = compute_single_batter_profile(
                bbb_ctx, int(rec.player_id), str(rec.player_name), p11=p11
            )
            profile["teams_list"] = list(rec.teams) if isinstance(rec.teams, list) else []
            profile["coverage_status"] = rec.coverage_status
            rows.append(profile)
    return pd.DataFrame(rows)


def get_batting_position_breakdown(bbb_ctx: pd.DataFrame, player_id: int) -> pd.DataFrame:
    """Breakdown of batting performance by batting order position."""
    s_df = bbb_ctx[bbb_ctx["striker_id"] == player_id].copy()
    if len(s_df) == 0:
        return pd.DataFrame(columns=["batting_order", "innings", "runs", "balls_faced", "average", "strike_rate"])

    d_df = bbb_ctx[(bbb_ctx["is_wicket"] == True) & (bbb_ctx["dismissed_player_id"] == player_id)]  # noqa: E712
    s_df["batting_order"] = pd.to_numeric(s_df["batting_order"], errors="coerce")
    rows = []
    for pos, grp in s_df.dropna(subset=["batting_order"]).groupby("batting_order"):
        pos_int = int(pos)
        inn_keys = set(zip(grp["match_id"], grp["innings"]))
        d_pos = d_df[d_df.apply(lambda r: (r["match_id"], r["innings"]) in inn_keys, axis=1)] if len(d_df) else d_df
        st = _compute_batter_slice(grp, d_pos)
        rows.append(
            {
                "batting_order": f"#{pos_int}",
                "pos_num": pos_int,
                "innings": st["innings"],
                "runs": st["runs"],
                "balls_faced": st["balls_faced"],
                "dismissals": st["dismissals"],
                "average": st["average"],
                "strike_rate": st["strike_rate"],
                "boundary_pct": st["boundary_pct"],
                "dot_ball_pct": st["dot_ball_pct"],
            }
        )
    return pd.DataFrame(rows).sort_values("pos_num").reset_index(drop=True)


def get_batting_season_breakdown(bbb_ctx: pd.DataFrame, player_id: int) -> pd.DataFrame:
    """Season-wise batting & pressure performance for one player."""
    s_df = bbb_ctx[bbb_ctx["striker_id"] == player_id]
    if len(s_df) == 0 or "year" not in s_df.columns:
        return pd.DataFrame()
    d_df = bbb_ctx[(bbb_ctx["is_wicket"] == True) & (bbb_ctx["dismissed_player_id"] == player_id)]  # noqa: E712
    rows = []
    for yr, grp in s_df.dropna(subset=["year"]).groupby("year"):
        yr_int = int(yr)
        d_yr = d_df[d_df["year"] == yr_int]
        st = _compute_batter_slice(grp, d_yr)
        p_grp = grp[grp["pressure_category"].isin(["High Pressure", "Moderate Pressure"])]
        p_d = d_yr[d_yr["pressure_category"].isin(["High Pressure", "Moderate Pressure"])]
        pst = _compute_batter_slice(p_grp, p_d)
        rows.append(
            {
                "year": yr_int,
                "innings": st["innings"],
                "runs": st["runs"],
                "balls_faced": st["balls_faced"],
                "average": st["average"],
                "strike_rate": st["strike_rate"],
                "pressure_balls": pst["balls_faced"],
                "pressure_runs": pst["runs"],
                "pressure_sr": pst["strike_rate"],
            }
        )
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)


def get_batting_competition_breakdown(bbb_ctx: pd.DataFrame, player_id: int) -> pd.DataFrame:
    """Competition-wise batting performance for one player."""
    s_df = bbb_ctx[bbb_ctx["striker_id"] == player_id]
    if len(s_df) == 0 or "comp_category" not in s_df.columns:
        return pd.DataFrame()
    d_df = bbb_ctx[(bbb_ctx["is_wicket"] == True) & (bbb_ctx["dismissed_player_id"] == player_id)]  # noqa: E712
    rows = []
    for cat, grp in s_df.groupby("comp_category"):
        d_cat = d_df[d_df["comp_category"] == cat]
        st = _compute_batter_slice(grp, d_cat)
        p_grp = grp[grp["pressure_category"].isin(["High Pressure", "Moderate Pressure"])]
        p_d = d_cat[d_cat["pressure_category"].isin(["High Pressure", "Moderate Pressure"])]
        pst = _compute_batter_slice(p_grp, p_d)
        rows.append(
            {
                "format": str(cat),
                "matches": st["matches"],
                "innings": st["innings"],
                "runs": st["runs"],
                "balls_faced": st["balls_faced"],
                "average": st["average"],
                "strike_rate": st["strike_rate"],
                "pressure_balls": pst["balls_faced"],
                "pressure_sr": pst["strike_rate"],
            }
        )
    return pd.DataFrame(rows)

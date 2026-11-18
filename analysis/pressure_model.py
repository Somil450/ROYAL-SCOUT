"""
analysis/pressure_model.py
Match-context-based Pressure Performance Engine for ROYAL SCOUT (IPL 2027).

Core principle:
Pressure is NEVER determined solely by over number (e.g., overs 16-20).
Needing 5 runs off 30 balls (RRR = 1.0) is NORMAL (low-leverage cruise),
whereas needing 50 runs off 18 balls (RRR = 16.67) is HIGH PRESSURE.

Match context computed strictly BEFORE each delivery (zero target leakage):
- runs_before: cumulative innings team runs before this ball
- wickets_fallen_before: cumulative wickets fallen before this ball
- wickets_remaining: 10 - wickets_fallen_before
- legal_balls_before: legal deliveries bowled in innings before this ball
- total_innings_balls: 120 (or DLS revised overs * 6; 6 for Super Over)
- balls_remaining: max(1, total_innings_balls - legal_balls_before)
- overs_remaining: balls_remaining / 6.0
- target: revised_target if DLS-adjusted, else (1st innings total + 1)
- runs_required: max(0, target - runs_before) [Innings 2]
- required_run_rate (RRR): runs_required / balls_remaining * 6.0 [Innings 2]
- current_run_rate (CRR): runs_before / legal_balls_before * 6.0

Categories:
- "Normal"
- "Moderate Pressure"
- "High Pressure"
"""
from typing import Any, Dict, Optional
import numpy as np
import pandas as pd

from analysis.constants import PressureConfig


def add_match_context(
    bbb: pd.DataFrame,
    matches: Optional[pd.DataFrame] = None,
    config: Optional[PressureConfig] = None,
) -> pd.DataFrame:
    """
    Compute delivery-by-delivery match state and pressure classification.
    Fully vectorized over 200k+ deliveries in < 0.5 seconds.
    """
    cfg = config or PressureConfig()
    df = bbb.copy()

    # Ensure required flags exist if called directly on raw/test df
    if "total_runs" not in df.columns:
        df["total_runs"] = (
            pd.to_numeric(df.get("runs", 0), errors="coerce").fillna(0)
            + pd.to_numeric(df.get("extras1_runs", 0), errors="coerce").fillna(0)
            + pd.to_numeric(df.get("extras_2_runs", 0), errors="coerce").fillna(0)
        ).astype(int)

    if "is_legal_delivery" not in df.columns:
        et = df.get("extras_type", pd.Series("", index=df.index)).fillna("").astype(str).str.strip().str.lower()
        df["is_legal_delivery"] = ~et.isin({"wide", "wides", "no ball", "noball", "no-ball", "overstep", "other"})

    if "is_wicket" not in df.columns:
        df["is_wicket"] = False
    else:
        df["is_wicket"] = df["is_wicket"].fillna(False).astype(bool)

    if "over_stage" not in df.columns:
        df["over_stage"] = np.where(
            df["overid"] <= 6, "Powerplay", np.where(df["overid"] <= 15, "Middle", "Death")
        )

    # Merge DLS columns if not already present
    if matches is not None:
        needed = [
            c
            for c in ["revised_target", "first_inn_revised_overs", "second_inn_revised_overs", "knock_out", "win_team_id"]
            if c in matches.columns and c not in df.columns
        ]
        if needed:
            m_sub = matches[["match_id"] + needed].drop_duplicates(subset=["match_id"])
            df = df.merge(m_sub, on="match_id", how="left")

    # Ensure deterministic delivery order
    sort_cols = [c for c in ["match_id", "innings", "overid", "over_ball_num", "innings_ball_num"] if c in df.columns]
    df = df.sort_values(sort_cols).reset_index(drop=True)

    grp = df.groupby(["match_id", "innings"], sort=False)

    # Pre-delivery state (shift by 1 within each match+innings)
    df["runs_after"] = grp["total_runs"].cumsum()
    df["runs_before"] = df["runs_after"] - df["total_runs"]

    df["_wkt_int"] = df["is_wicket"].astype(int)
    df["wickets_fallen_after"] = grp["_wkt_int"].cumsum()
    df["wickets_fallen_before"] = df["wickets_fallen_after"] - df["_wkt_int"]
    df["wickets_remaining"] = (10 - df["wickets_fallen_before"]).clip(lower=0, upper=10)

    df["_legal_int"] = df["is_legal_delivery"].astype(int)
    df["legal_balls_after"] = grp["_legal_int"].cumsum()
    df["legal_balls_before"] = df["legal_balls_after"] - df["_legal_int"]

    # Determine scheduled total balls for each innings (respecting DLS & Super Overs)
    first_rev = pd.to_numeric(
        df["first_inn_revised_overs"] if "first_inn_revised_overs" in df.columns else pd.Series(np.nan, index=df.index),
        errors="coerce",
    )
    second_rev = pd.to_numeric(
        df["second_inn_revised_overs"] if "second_inn_revised_overs" in df.columns else pd.Series(np.nan, index=df.index),
        errors="coerce",
    )

    total_balls = np.full(len(df), 120.0, dtype=float)
    inn = df["innings"].values
    mask_inn1_rev = (inn == 1) & np.isfinite(first_rev) & (first_rev > 0)
    mask_inn2_rev = (inn == 2) & np.isfinite(second_rev) & (second_rev > 0)
    mask_super = inn >= 3

    total_balls = np.where(mask_inn1_rev, np.round(first_rev * 6), total_balls)
    total_balls = np.where(mask_inn2_rev, np.round(second_rev * 6), total_balls)
    total_balls = np.where(mask_super, 6.0, total_balls)

    df["total_innings_balls"] = total_balls.astype(int)
    df["balls_remaining"] = np.maximum(1, df["total_innings_balls"] - df["legal_balls_before"])
    df["overs_remaining"] = df["balls_remaining"] / 6.0

    # First-innings total per match -> chase target for innings 2
    inn1_totals = (
        df[df["innings"] == 1].groupby("match_id")["total_runs"].sum().rename("_inn1_total")
    )
    df = df.merge(inn1_totals, on="match_id", how="left")

    # Super over target (innings 3 total -> innings 4 target)
    inn3_totals = (
        df[df["innings"] == 3].groupby("match_id")["total_runs"].sum().rename("_inn3_total")
    )
    df = df.merge(inn3_totals, on="match_id", how="left")

    rev_target = pd.to_numeric(
        df["revised_target"] if "revised_target" in df.columns else pd.Series(np.nan, index=df.index),
        errors="coerce",
    )
    base_target = np.where(
        df["innings"] == 2,
        np.where(np.isfinite(rev_target) & (rev_target > 0), rev_target, df["_inn1_total"] + 1),
        np.where(df["innings"] == 4, df["_inn3_total"] + 1, np.nan),
    )
    df["target"] = base_target

    # Chasing metrics
    is_chase = df["innings"].isin([2, 4])
    df["is_chasing"] = is_chase
    df["runs_required"] = np.where(is_chase, np.maximum(0.0, df["target"] - df["runs_before"]), np.nan)
    df["required_run_rate"] = np.where(
        is_chase & (df["balls_remaining"] > 0),
        (df["runs_required"] / df["balls_remaining"]) * 6.0,
        np.nan,
    )
    df["current_run_rate"] = np.where(
        df["legal_balls_before"] > 0,
        (df["runs_before"] / df["legal_balls_before"]) * 6.0,
        0.0,
    )

    # Vectorized pressure classification
    df["pressure_category"] = _classify_pressure_vectorized(df, cfg)
    df["pressure_score"] = _compute_delivery_pressure_score(df)

    # Clean temporary helper columns
    df.drop(columns=["_wkt_int", "_legal_int", "_inn1_total", "_inn3_total"], inplace=True, errors="ignore")
    return df


def _classify_pressure_vectorized(df: pd.DataFrame, cfg: PressureConfig) -> pd.Series:
    """Vectorized 3-tier pressure classification ('Normal', 'Moderate Pressure', 'High Pressure')."""
    inn = df["innings"].values
    over = df["overid"].values
    wkts_fallen = df["wickets_fallen_before"].values
    wkts_rem = df["wickets_remaining"].values
    balls_rem = df["balls_remaining"].values
    runs_req = df["runs_required"].values
    rrr = df["required_run_rate"].values
    crr = df["current_run_rate"].values
    knock_out_s = df["knock_out"] if "knock_out" in df.columns else pd.Series(0, index=df.index)
    knock_out = pd.to_numeric(knock_out_s, errors="coerce").fillna(0).values

    # Super overs are always High Pressure
    is_super = inn >= 3

    # --- INNINGS 2 (Chasing) ---
    is_inn2 = inn == 2
    valid_chase = is_inn2 & np.isfinite(rrr) & np.isfinite(runs_req)

    # Crucially: if runs_required < min_runs (e.g., 5 off 30), it's NOT high pressure unless final-ball thriller
    chase_high = valid_chase & (
        ((rrr >= cfg.chase_high_rrr) & (balls_rem <= cfg.chase_high_max_balls_rem) & (runs_req >= cfg.chase_min_runs_high))
        | ((rrr >= cfg.chase_extreme_rrr) & (runs_req >= cfg.chase_min_runs_high))
        | ((balls_rem <= cfg.chase_crunch_balls_rem) & (rrr >= cfg.chase_crunch_rrr) & (runs_req >= cfg.chase_min_runs_high))
        | ((wkts_rem <= cfg.chase_collapse_wkts_rem) & (rrr >= cfg.chase_collapse_rrr) & (runs_req >= cfg.chase_min_runs_high))
        | ((wkts_rem <= cfg.chase_tail_wkts_rem) & (rrr >= cfg.chase_tail_rrr) & (runs_req >= cfg.chase_min_runs_high))
        | ((balls_rem <= 6) & (runs_req >= 4) & (runs_req <= 24))  # Last-over close finish
    )

    chase_mod = valid_chase & (~chase_high) & (
        ((rrr >= cfg.chase_mod_rrr) & (balls_rem <= cfg.chase_mod_max_balls_rem) & (runs_req >= cfg.chase_min_runs_mod))
        | ((rrr >= 9.5) & (runs_req >= cfg.chase_min_runs_high))  # Steep 190+ chase even in Powerplay
        | ((wkts_rem <= cfg.chase_mod_wkts_rem) & (rrr >= cfg.chase_mod_wkts_rrr) & (runs_req >= cfg.chase_min_runs_mod))
        | ((balls_rem <= cfg.chase_mod_late_balls_rem) & (rrr >= cfg.chase_mod_late_rrr) & (runs_req >= cfg.chase_min_runs_mod))
    )

    # --- INNINGS 1 (Setting a Target) ---
    is_inn1 = inn == 1
    inn1_collapse_high = is_inn1 & (
        ((over <= 6) & (wkts_fallen >= cfg.inn1_pp_collapse_wkts))
        | ((over <= 10) & (wkts_fallen >= cfg.inn1_mid_collapse_wkts))
        | ((over <= 15) & (wkts_fallen >= cfg.inn1_late_collapse_wkts))
    )
    # Late overs in 1st innings: high pressure when batting is under-par / exposed OR launching at death (high-leverage for both sides)
    inn1_death_high = is_inn1 & (over >= cfg.inn1_death_start_over) & (
        (wkts_fallen >= 5)
        | (crr < cfg.inn1_death_low_crr)
        | ((wkts_rem >= 5) & (crr >= cfg.inn1_death_launch_crr))
        | (knock_out == 1)
    )
    inn1_high = inn1_collapse_high | inn1_death_high

    inn1_mod = is_inn1 & (~inn1_high) & (
        ((over <= 6) & (wkts_fallen == 2))
        | ((over <= 12) & (wkts_fallen == 3))
        | ((over >= 16) & (over <= 20))
    )

    is_high = is_super | chase_high | inn1_high
    is_mod = (~is_high) & (chase_mod | inn1_mod)

    result = np.where(is_high, "High Pressure", np.where(is_mod, "Moderate Pressure", "Normal"))
    return pd.Series(result, index=df.index)


def _compute_delivery_pressure_score(df: pd.DataFrame) -> pd.Series:
    """Continuous 0-100 match-leverage pressure intensity score per delivery."""
    inn = df["innings"].values
    over = df["overid"].values
    wkts_fallen = df["wickets_fallen_before"].values
    wkts_rem = df["wickets_remaining"].values
    balls_rem = df["balls_remaining"].values
    rrr = np.nan_to_num(df["required_run_rate"].values, nan=0.0)
    runs_req = np.nan_to_num(df["runs_required"].values, nan=0.0)
    crr = np.nan_to_num(df["current_run_rate"].values, nan=0.0)

    # Chasing score components
    rrr_comp = np.clip((rrr - 6.0) / 8.0, 0.0, 1.0) * 50.0
    wkt_comp = np.clip((10.0 - wkts_rem) / 8.0, 0.0, 1.0) * 25.0
    late_comp = np.clip((60.0 - balls_rem) / 54.0, 0.0, 1.0) * 25.0
    chase_raw = rrr_comp + wkt_comp + late_comp
    # Suppress pressure when chase is effectively already won (runs_req < 10 and RRR < 6)
    chase_score = np.where((runs_req < 10) & (rrr < 6.0), np.minimum(chase_raw, 15.0), chase_raw)

    # First-innings score components
    expected_wkts = np.clip(over * 0.25, 0.5, 5.0)
    collapse_comp = np.clip((wkts_fallen - expected_wkts + 1.0) / 4.0, 0.0, 1.0) * 45.0
    stage_comp = np.where(over >= 17, 35.0, np.where(over >= 15, 22.0, np.where(over <= 6, 15.0, 10.0)))
    rate_tension = np.where(over >= 12, np.clip(np.abs(crr - 8.2) / 3.0, 0.0, 1.0) * 20.0, 5.0)
    inn1_score = np.clip(collapse_comp + stage_comp + rate_tension, 0.0, 100.0)

    score = np.where(inn >= 3, 98.0, np.where(inn == 2, chase_score, inn1_score))
    return pd.Series(np.round(np.clip(score, 0.0, 100.0), 1), index=df.index)


def classify_pressure(row: Dict[str, Any], config: Optional[PressureConfig] = None) -> str:
    """
    Single-delivery pressure classifier (convenience API for tests and inspection).
    Returns 'Normal', 'Moderate Pressure', or 'High Pressure'.
    """
    cfg = config or PressureConfig()
    innings = int(row.get("innings", 2))
    over = int(row.get("overid", row.get("over", 15)))
    balls_rem = int(row.get("balls_remaining", 30))
    wkts_rem = int(row.get("wickets_remaining", 10 - int(row.get("wickets_fallen_before", 2))))
    wkts_fallen = int(row.get("wickets_fallen_before", 10 - wkts_rem))
    runs_req = row.get("runs_required", None)
    rrr = row.get("required_run_rate", None)
    crr = float(row.get("current_run_rate", 8.0) or 0.0)
    knock_out = int(row.get("knock_out", 0) or 0)

    if innings >= 3:
        return "High Pressure"

    if innings == 2:
        if rrr is None and runs_req is not None and balls_rem > 0:
            rrr = (float(runs_req) / balls_rem) * 6.0
        if runs_req is None and rrr is not None:
            runs_req = float(rrr) * balls_rem / 6.0
        if rrr is None or runs_req is None:
            return "Normal"
        rrr = float(rrr)
        runs_req = float(runs_req)

        if (
            (rrr >= cfg.chase_high_rrr and balls_rem <= cfg.chase_high_max_balls_rem and runs_req >= cfg.chase_min_runs_high)
            or (rrr >= cfg.chase_extreme_rrr and runs_req >= cfg.chase_min_runs_high)
            or (balls_rem <= cfg.chase_crunch_balls_rem and rrr >= cfg.chase_crunch_rrr and runs_req >= cfg.chase_min_runs_high)
            or (wkts_rem <= cfg.chase_collapse_wkts_rem and rrr >= cfg.chase_collapse_rrr and runs_req >= cfg.chase_min_runs_high)
            or (wkts_rem <= cfg.chase_tail_wkts_rem and rrr >= cfg.chase_tail_rrr and runs_req >= cfg.chase_min_runs_high)
            or (balls_rem <= 6 and 4 <= runs_req <= 24)
        ):
            return "High Pressure"

        if (
            (rrr >= cfg.chase_mod_rrr and balls_rem <= cfg.chase_mod_max_balls_rem and runs_req >= cfg.chase_min_runs_mod)
            or (rrr >= 9.5 and runs_req >= cfg.chase_min_runs_high)
            or (wkts_rem <= cfg.chase_mod_wkts_rem and rrr >= cfg.chase_mod_wkts_rrr and runs_req >= cfg.chase_min_runs_mod)
            or (balls_rem <= cfg.chase_mod_late_balls_rem and rrr >= cfg.chase_mod_late_rrr and runs_req >= cfg.chase_min_runs_mod)
        ):
            return "Moderate Pressure"

        return "Normal"

    # Innings 1
    if (
        (over <= 6 and wkts_fallen >= cfg.inn1_pp_collapse_wkts)
        or (over <= 10 and wkts_fallen >= cfg.inn1_mid_collapse_wkts)
        or (over <= 15 and wkts_fallen >= cfg.inn1_late_collapse_wkts)
        or (
            over >= cfg.inn1_death_start_over
            and (
                wkts_fallen >= 5
                or crr < cfg.inn1_death_low_crr
                or (wkts_rem >= 5 and crr >= cfg.inn1_death_launch_crr)
                or knock_out == 1
            )
        )
    ):
        return "High Pressure"

    if (
        (over <= 6 and wkts_fallen == 2)
        or (over <= 12 and wkts_fallen == 3)
        or (16 <= over <= 20)
    ):
        return "Moderate Pressure"

    return "Normal"


def summarize_pressure_distribution(bbb_ctx: pd.DataFrame) -> pd.DataFrame:
    """Summarize delivery counts, run rates, and wicket rates across pressure categories."""
    rows = []
    for cat in ["Normal", "Moderate Pressure", "High Pressure"]:
        sub = bbb_ctx[bbb_ctx["pressure_category"] == cat]
        legal = int(sub["is_legal_delivery"].sum())
        runs = int(sub["total_runs"].sum())
        wkts = int(sub["is_wicket"].sum())
        bballs = int(sub["is_batter_ball"].sum())
        dots = int(sub["is_batter_dot"].sum()) if "is_batter_dot" in sub.columns else 0
        bnds = int(sub["is_boundary"].sum()) if "is_boundary" in sub.columns else 0
        rows.append(
            {
                "pressure_category": cat,
                "deliveries": int(len(sub)),
                "share_pct": round(len(sub) / len(bbb_ctx) * 100.0, 2) if len(bbb_ctx) else 0.0,
                "legal_balls": legal,
                "run_rate": round(runs / legal * 6.0, 2) if legal else np.nan,
                "wickets": wkts,
                "balls_per_wicket": round(legal / wkts, 1) if wkts else np.nan,
                "dot_ball_pct": round(dots / bballs * 100.0, 2) if bballs else np.nan,
                "boundary_pct": round(bnds / bballs * 100.0, 2) if bballs else np.nan,
            }
        )
    return pd.DataFrame(rows)

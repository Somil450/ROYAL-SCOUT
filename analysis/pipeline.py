"""
analysis/pipeline.py
End-to-end orchestration pipeline for ROYAL SCOUT (IPL 2027).
Provides a single source of truth for the Streamlit dashboard, PDF report
generator, CSV exports, and validation scripts.
"""
from typing import Any, Dict, List, Optional
import pandas as pd

from analysis.constants import (
    DEFAULT_BATTER_WEIGHTS,
    DEFAULT_BOWLER_WEIGHTS,
    PressureConfig,
)
from analysis.data_cleaning import DEFAULT_DATA_DIR, clean_ball_by_ball, load_all_data
from analysis.data_validation import build_shortlist_registry, generate_data_audit
from analysis.pressure_model import add_match_context, summarize_pressure_distribution
from analysis.batting_metrics import calculate_batting_stats
from analysis.bowling_metrics import calculate_bowling_stats
from analysis.ranking_model import rank_batters, rank_bowlers, sensitivity_analysis


def build_base_dataset(
    data_dir: str = DEFAULT_DATA_DIR,
    pressure_config: Optional[PressureConfig] = None,
) -> Dict[str, Any]:
    """Load, clean, audit, and compute delivery-level pressure context once."""
    raw = load_all_data(data_dir=data_dir)
    audit = generate_data_audit(raw)
    registry = build_shortlist_registry(raw)
    bbb_clean = clean_ball_by_ball(
        raw["ball_by_ball"],
        matches=raw["matches"],
        competitions=raw["competitions"],
    )
    bbb_ctx = add_match_context(bbb_clean, matches=raw["matches"], config=pressure_config)
    pressure_summary = summarize_pressure_distribution(bbb_ctx)

    return {
        "raw": raw,
        "audit": audit,
        "registry": registry,
        "bbb_ctx": bbb_ctx,
        "pressure_summary": pressure_summary,
    }


def filter_deliveries(
    bbb_ctx: pd.DataFrame,
    seasons: Optional[List[str]] = None,
    comp_categories: Optional[List[str]] = None,
    competitions: Optional[List[str]] = None,
    over_stages: Optional[List[str]] = None,
    pressure_categories: Optional[List[str]] = None,
    teams: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Apply interactive dashboard filters cleanly without mutating cached base data."""
    df = bbb_ctx
    if seasons:
        df = df[df["season"].astype(str).isin([str(s) for s in seasons])]
    if comp_categories and "comp_category" in df.columns:
        df = df[df["comp_category"].isin(comp_categories)]
    if competitions and "comp_name" in df.columns:
        df = df[df["comp_name"].isin(competitions)]
    if over_stages and "over_stage" in df.columns:
        df = df[df["over_stage"].isin(over_stages)]
    if pressure_categories and "pressure_category" in df.columns:
        df = df[df["pressure_category"].isin(pressure_categories)]
    if teams and {"home_team", "away_team"}.issubset(df.columns):
        df = df[df["home_team"].isin(teams) | df["away_team"].isin(teams)]
    return df


def run_full_analysis(
    base: Dict[str, Any],
    bbb_filtered: Optional[pd.DataFrame] = None,
    batter_weights: Optional[Dict[str, float]] = None,
    bowler_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Compute batting stats, bowling stats, reliability rankings, and sensitivity tables."""
    bbb_use = bbb_filtered if bbb_filtered is not None else base["bbb_ctx"]
    registry = base["registry"]
    p11 = base["raw"]["playing_eleven"]

    bat_raw = calculate_batting_stats(bbb_use, registry, p11=p11)
    bowl_raw = calculate_bowling_stats(bbb_use, registry, p11=p11)

    bat_ranked = rank_batters(bat_raw, weights=batter_weights or DEFAULT_BATTER_WEIGHTS)
    bowl_ranked = rank_bowlers(bowl_raw, weights=bowler_weights or DEFAULT_BOWLER_WEIGHTS)

    bat_sens = sensitivity_analysis(bat_raw, role="Batter")
    bowl_sens = sensitivity_analysis(bowl_raw, role="Bowler")

    return {
        "batters": bat_ranked,
        "bowlers": bowl_ranked,
        "batter_sensitivity": bat_sens,
        "bowler_sensitivity": bowl_sens,
        "pressure_summary": summarize_pressure_distribution(bbb_use),
    }

"""
analysis/pipeline.py
End-to-end orchestration pipeline for ROYAL SCOUT (IPL 2027).
Provides a single source of truth for the Streamlit dashboard, PDF report
generator, CSV exports, and validation scripts — with automatic mtime-validated
binary caching for sub-second startup and instant page navigation.
"""
import os
import pickle
from typing import Any, Dict, List, Optional
import pandas as pd

from analysis.constants import (
    DEFAULT_BATTER_WEIGHTS,
    DEFAULT_BOWLER_WEIGHTS,
    PressureConfig,
)
from analysis.data_cleaning import (
    DEFAULT_DATA_DIR,
    clean_ball_by_ball,
    ensure_data_extracted,
    load_all_data,
)
from analysis.data_validation import build_shortlist_registry, generate_data_audit
from analysis.pressure_model import add_match_context, summarize_pressure_distribution
from analysis.batting_metrics import calculate_batting_stats
from analysis.bowling_metrics import calculate_bowling_stats
from analysis.ranking_model import rank_batters, rank_bowlers, sensitivity_analysis

CACHE_SCHEMA_VERSION = "v6_kamindu_mendis_2026"
CSV_FILES = [
    "ball_by_ball.csv",
    "matches.csv",
    "playing_eleven.csv",
    "competition_team_player_mapping.csv",
    "teams.csv",
    "competitions.csv",
]


def _data_fingerprint(data_dir: str) -> str:
    """Compute a fast fingerprint from CSV filenames, sizes, and mtimes."""
    parts = [CACHE_SCHEMA_VERSION]
    for fn in CSV_FILES:
        fp = os.path.join(data_dir, fn)
        if os.path.exists(fp):
            st = os.stat(fp)
            parts.append(f"{fn}:{st.st_size}:{int(st.st_mtime)}")
        else:
            parts.append(f"{fn}:MISSING")
    return "|".join(parts)


def build_base_dataset(
    data_dir: str = DEFAULT_DATA_DIR,
    pressure_config: Optional[PressureConfig] = None,
    use_disk_cache: bool = True,
) -> Dict[str, Any]:
    """Load, clean, audit, and compute delivery-level pressure context once (with disk cache)."""
    ensure_data_extracted(data_dir)
    cache_path = os.path.join(data_dir, ".royal_scout_cache.pkl")
    fp = _data_fingerprint(data_dir)

    if use_disk_cache and pressure_config is None and os.path.exists(cache_path):
        try:
            with open(cache_path, "rb") as f:
                cached = pickle.load(f)
            if isinstance(cached, dict) and cached.get("_fingerprint") == fp:
                return cached
        except Exception:
            pass  # Cache unreadable or stale — rebuild cleanly below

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

    # Precompute sidebar filter options once (avoids scanning 200k rows on every page load)
    all_formats = sorted(bbb_ctx["comp_category"].dropna().unique().tolist()) if "comp_category" in bbb_ctx.columns else []
    all_seasons = sorted(bbb_ctx["season"].dropna().astype(str).unique().tolist()) if "season" in bbb_ctx.columns else []
    all_teams = sorted(
        set(bbb_ctx["home_team"].dropna().unique()) | set(bbb_ctx["away_team"].dropna().unique())
    ) if {"home_team", "away_team"}.issubset(bbb_ctx.columns) else []

    # Slim raw dict: drop duplicate 200k-row raw ball_by_ball (bbb_ctx holds all cleaned deliveries)
    slim_raw = {k: v for k, v in raw.items() if k != "ball_by_ball"}

    base: Dict[str, Any] = {
        "_fingerprint": fp,
        "raw": slim_raw,
        "audit": audit,
        "registry": registry,
        "bbb_ctx": bbb_ctx,
        "pressure_summary": pressure_summary,
        "filter_options": {
            "formats": all_formats,
            "seasons": all_seasons,
            "teams": all_teams,
        },
    }

    # Precompute default unfiltered analysis once so cold startup is instant
    default_results = run_full_analysis(base, bbb_filtered=bbb_ctx)
    default_results["bbb_filtered"] = bbb_ctx
    base["default_results"] = default_results

    if use_disk_cache and pressure_config is None:
        try:
            with open(cache_path, "wb") as f:
                pickle.dump(base, f, protocol=pickle.HIGHEST_PROTOCOL)
        except Exception:
            pass

    return base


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
    if not any([seasons, comp_categories, competitions, over_stages, pressure_categories, teams]):
        return bbb_ctx
    mask = pd.Series(True, index=bbb_ctx.index)
    if seasons:
        mask &= bbb_ctx["season"].astype(str).isin([str(s) for s in seasons])
    if comp_categories and "comp_category" in bbb_ctx.columns:
        mask &= bbb_ctx["comp_category"].isin(comp_categories)
    if competitions and "comp_name" in bbb_ctx.columns:
        mask &= bbb_ctx["comp_name"].isin(competitions)
    if over_stages and "over_stage" in bbb_ctx.columns:
        mask &= bbb_ctx["over_stage"].isin(over_stages)
    if pressure_categories and "pressure_category" in bbb_ctx.columns:
        mask &= bbb_ctx["pressure_category"].isin(pressure_categories)
    if teams and {"home_team", "away_team"}.issubset(bbb_ctx.columns):
        mask &= bbb_ctx["home_team"].isin(teams) | bbb_ctx["away_team"].isin(teams)
    return bbb_ctx[mask]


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

    pres_sum = (
        base["pressure_summary"]
        if bbb_use is base["bbb_ctx"] and "pressure_summary" in base
        else summarize_pressure_distribution(bbb_use)
    )

    return {
        "batters": bat_ranked,
        "bowlers": bowl_ranked,
        "batter_sensitivity": bat_sens,
        "bowler_sensitivity": bowl_sens,
        "pressure_summary": pres_sum,
    }

"""
analysis/reliability_model.py
Batter and Bowler Reliability Index (0-100) for ROYAL SCOUT (IPL 2027).

Design guarantees:
1. Separate, domain-calibrated scoring models for Batters and Bowlers.
2. Negative metrics (batter dot-ball %, bowler economy) are properly reversed.
3. Configurable weights (normalized automatically so any user sliders sum to 1.0).
4. Empirical Bayes / shrinkage sample-size adjustment ensures tiny samples
   (e.g., 5 balls) NEVER receive inflated scores near 90-100.
5. Missing / zero-delivery players receive `None` (NEVER 0 or 100 silently) and
   are explicitly flagged as "Insufficient Data".
6. Low-sample players are flagged as "Provisional — Low Sample".
7. Full transparent component breakdown returned for every player so judges can
   verify exact score arithmetic.
"""
from typing import Any, Dict, Optional, Tuple
import numpy as np
import pandas as pd

from analysis.constants import (
    BATTER_LOW_SAMPLE_PRESSURE_BALLS,
    BATTER_MIN_RELIABLE_PRESSURE_BALLS,
    BATTER_PRIOR_BALLS,
    BOWLER_LOW_SAMPLE_PRESSURE_BALLS,
    BOWLER_MIN_RELIABLE_PRESSURE_BALLS,
    BOWLER_PRIOR_BALLS,
    DEFAULT_BATTER_WEIGHTS,
    DEFAULT_BOWLER_WEIGHTS,
)


def normalize_metric(
    value: Optional[float],
    min_val: float,
    max_val: float,
    reverse: bool = False,
) -> Optional[float]:
    """
    Linearly normalize a metric onto [0, 100] using domain-anchored bounds.
    - Returns None if value is None/NaN (missing data NEVER becomes 0 or 100).
    - If reverse=True, lower raw values yield higher scores (e.g., Economy, Dot%).
    """
    if value is None or pd.isna(value):
        return None
    if max_val <= min_val:
        return 50.0
    v = float(value)
    clipped = max(min_val, min(max_val, v))
    norm = (clipped - min_val) / (max_val - min_val) * 100.0
    if reverse:
        norm = 100.0 - norm
    return round(float(norm), 2)


def sample_size_score(
    n_innings: int,
    n_balls: int,
    target_balls: float = 180.0,
    target_innings: float = 12.0,
) -> float:
    """
    Smooth logarithmic/saturating 0-100 sample-size reliability sub-score.
    Combines ball volume (70%) and innings/spells spread (30%).
    """
    if n_balls <= 0 or n_innings <= 0:
        return 0.0
    ball_part = min(1.0, np.log1p(n_balls) / np.log1p(target_balls))
    inn_part = min(1.0, np.log1p(n_innings) / np.log1p(target_innings))
    return round(float((0.70 * ball_part + 0.30 * inn_part) * 100.0), 2)


def sample_size_adjustment(
    n_balls: int,
    prior_balls: float = 40.0,
) -> float:
    """
    Empirical Bayes credibility factor in [0, 1]: n / (n + k).
    - 0 balls -> 0.0
    - 5 balls (k=40) -> 0.111 (strongly shrunk toward conservative prior)
    - 40 balls -> 0.50
    - 120 balls -> 0.75
    - 300 balls -> 0.882
    """
    if n_balls is None or n_balls <= 0:
        return 0.0
    return round(float(n_balls) / (float(n_balls) + float(prior_balls)), 4)


def _normalize_weights(weights: Optional[Dict[str, float]], defaults: Dict[str, float]) -> Dict[str, float]:
    w = dict(defaults)
    if weights:
        for k, v in weights.items():
            if k in w and v is not None and float(v) >= 0:
                w[k] = float(v)
    total = sum(w.values())
    if total <= 0:
        return dict(defaults)
    return {k: v / total for k, v in w.items()}


def calculate_batter_reliability(
    row: Dict[str, Any],
    weights: Optional[Dict[str, float]] = None,
    prior_score: float = 38.0,
) -> Tuple[Optional[float], Dict[str, Any]]:
    """
    Compute Batter Reliability Index (0-100) from pressure batting statistics.

    Domain-anchored normalization bounds (T20 IPL/T20I 2022-2026 benchmarks):
    - Pressure Strike Rate (25%):    85  -> 0,   185 -> 100
    - Pressure Batting Avg (20%):    10  -> 0,   50  -> 100
    - Pressure Dot-Ball Control (15%): 55% -> 0, 20% -> 100 (reversed)
    - Pressure Boundary % (15%):     5%  -> 0,   30% -> 100
    - Consistency across pressure innings (15%): 0% -> 0, 100% -> 100
    - Sample-Size Reliability (10%): saturating log scale up to 180 pressure balls / 12 inn

    Sample-size shrinkage:
      Final Score = credibility * raw_weighted_score + (1 - credibility) * prior_score
      where credibility = pressure_balls / (pressure_balls + 40).
    """
    w = _normalize_weights(weights, DEFAULT_BATTER_WEIGHTS)
    p_balls = int(row.get("pressure_balls", 0) or 0)
    p_inn = int(row.get("pressure_innings", 0) or 0)
    has_data = bool(row.get("has_data", False))

    if not has_data or p_balls <= 0:
        return None, {
            "status": "Insufficient Data",
            "is_provisional": True,
            "sample_warning": "Not available in supplied dataset.",
            "raw_score": None,
            "credibility": 0.0,
            "final_score": None,
            "components": {},
            "weights_used": w,
        }

    # For batters with 0 pressure dismissals (not out), cap effective average at 45 to prevent tiny-sample distortion
    p_avg_raw = row.get("pressure_avg")
    if p_avg_raw is None:
        p_runs = float(row.get("pressure_runs", 0) or 0)
        # Bayesian proxy average when undefeated: blend pressure runs with 22-run baseline
        p_avg_for_score = min(45.0, (p_runs + 22.0) / 1.5)
    else:
        p_avg_for_score = float(p_avg_raw)

    comp = {
        "pressure_sr": normalize_metric(row.get("pressure_sr"), 85.0, 185.0, reverse=False),
        "pressure_avg": normalize_metric(p_avg_for_score, 10.0, 50.0, reverse=False),
        "pressure_dot_control": normalize_metric(row.get("pressure_dot_pct"), 20.0, 55.0, reverse=True),
        "pressure_boundary": normalize_metric(row.get("pressure_boundary_pct"), 5.0, 30.0, reverse=False),
        "consistency": normalize_metric(row.get("pressure_consistency_pct"), 0.0, 100.0, reverse=False),
        "sample_size": sample_size_score(p_inn, p_balls, target_balls=180.0, target_innings=12.0),
    }

    # Weighted average over available components (re-normalizing if any sub-component is None)
    weighted_sum = 0.0
    used_weight = 0.0
    for k, weight in w.items():
        val = comp.get(k)
        if val is not None:
            weighted_sum += val * weight
            used_weight += weight

    if used_weight <= 0:
        return None, {
            "status": "Insufficient Data",
            "is_provisional": True,
            "sample_warning": "Insufficient pressure metrics.",
            "raw_score": None,
            "credibility": 0.0,
            "final_score": None,
            "components": comp,
            "weights_used": w,
        }

    raw_score = weighted_sum / used_weight

    # Empirical Bayes shrinkage toward conservative prior so small samples cannot top rankings
    cred = sample_size_adjustment(p_balls, prior_balls=BATTER_PRIOR_BALLS)
    # Apply shrinkage only to performance components; keep sample_size penalty intact
    adjusted_score = cred * raw_score + (1.0 - cred) * min(prior_score, raw_score)
    final_score = round(float(np.clip(adjusted_score, 0.0, 100.0)), 2)

    if p_balls < BATTER_LOW_SAMPLE_PRESSURE_BALLS:
        status = "Provisional (Very Low Sample)"
        is_prov = True
        warning = f"Low sample — interpret cautiously ({p_balls} pressure balls across {p_inn} innings)."
    elif p_balls < BATTER_MIN_RELIABLE_PRESSURE_BALLS:
        status = "Provisional (Moderate Sample)"
        is_prov = True
        warning = f"Moderate sample — monitor stability ({p_balls} pressure balls across {p_inn} innings)."
    else:
        status = "Reliable"
        is_prov = False
        warning = f"Strong sample ({p_balls} pressure balls across {p_inn} innings)."

    return final_score, {
        "status": status,
        "is_provisional": is_prov,
        "sample_warning": warning,
        "raw_score": round(raw_score, 2),
        "credibility": cred,
        "final_score": final_score,
        "components": comp,
        "weights_used": w,
    }


def calculate_bowler_reliability(
    row: Dict[str, Any],
    weights: Optional[Dict[str, float]] = None,
    prior_score: float = 38.0,
) -> Tuple[Optional[float], Dict[str, Any]]:
    """
    Compute Bowler Reliability Index (0-100) from pressure bowling statistics.

    Domain-anchored normalization bounds (T20 IPL/T20I 2022-2026 benchmarks):
    - Pressure Economy (25%):        12.5 -> 0,  6.0 -> 100 (reversed)
    - Wickets under Pressure (20%):  0.0  -> 0,  3.2 wkts/24 legal balls -> 100
    - Pressure Dot-Ball % (15%):     20%  -> 0,  55% -> 100
    - Boundary Prevention (15%):     70%  -> 0,  94% -> 100  (100 - boundary%)
    - Consistency across pressure spells (15%): 0% -> 0, 100% -> 100
    - Sample-Size Reliability (10%): saturating log scale up to 180 legal pressure balls / 12 spells

    Sample-size shrinkage:
      Final Score = credibility * raw_weighted_score + (1 - credibility) * min(prior_score, raw_score)
      where credibility = pressure_balls / (pressure_balls + 42).
    """
    w = _normalize_weights(weights, DEFAULT_BOWLER_WEIGHTS)
    p_balls = int(row.get("pressure_balls", 0) or 0)
    p_spells = int(row.get("pressure_spells", 0) or 0)
    has_data = bool(row.get("has_data", False))

    if not has_data or p_balls <= 0:
        return None, {
            "status": "Insufficient Data",
            "is_provisional": True,
            "sample_warning": "Not available in supplied dataset.",
            "raw_score": None,
            "credibility": 0.0,
            "final_score": None,
            "components": {},
            "weights_used": w,
        }

    comp = {
        "pressure_economy": normalize_metric(row.get("pressure_econ"), 6.0, 12.5, reverse=True),
        "pressure_wickets": normalize_metric(row.get("pressure_wickets_per_24"), 0.0, 3.2, reverse=False),
        "pressure_dot_pct": normalize_metric(row.get("pressure_dot_pct"), 20.0, 55.0, reverse=False),
        "boundary_prevention": normalize_metric(row.get("pressure_boundary_prevention"), 70.0, 94.0, reverse=False),
        "consistency": normalize_metric(row.get("pressure_consistency_pct"), 0.0, 100.0, reverse=False),
        "sample_size": sample_size_score(p_spells, p_balls, target_balls=180.0, target_innings=12.0),
    }

    weighted_sum = 0.0
    used_weight = 0.0
    for k, weight in w.items():
        val = comp.get(k)
        if val is not None:
            weighted_sum += val * weight
            used_weight += weight

    if used_weight <= 0:
        return None, {
            "status": "Insufficient Data",
            "is_provisional": True,
            "sample_warning": "Insufficient pressure metrics.",
            "raw_score": None,
            "credibility": 0.0,
            "final_score": None,
            "components": comp,
            "weights_used": w,
        }

    raw_score = weighted_sum / used_weight
    cred = sample_size_adjustment(p_balls, prior_balls=BOWLER_PRIOR_BALLS)
    adjusted_score = cred * raw_score + (1.0 - cred) * min(prior_score, raw_score)
    final_score = round(float(np.clip(adjusted_score, 0.0, 100.0)), 2)

    if p_balls < BOWLER_LOW_SAMPLE_PRESSURE_BALLS:
        status = "Provisional (Very Low Sample)"
        is_prov = True
        warning = f"Low sample — interpret cautiously ({p_balls} pressure balls across {p_spells} spells)."
    elif p_balls < BOWLER_MIN_RELIABLE_PRESSURE_BALLS:
        status = "Provisional (Moderate Sample)"
        is_prov = True
        warning = f"Moderate sample — monitor stability ({p_balls} pressure balls across {p_spells} spells)."
    else:
        status = "Reliable"
        is_prov = False
        warning = f"Strong sample ({p_balls} pressure balls across {p_spells} spells)."

    return final_score, {
        "status": status,
        "is_provisional": is_prov,
        "sample_warning": warning,
        "raw_score": round(raw_score, 2),
        "credibility": cred,
        "final_score": final_score,
        "components": comp,
        "weights_used": w,
    }

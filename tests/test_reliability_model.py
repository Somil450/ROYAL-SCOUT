"""
tests/test_reliability_model.py
Unit tests for metric normalization, reverse direction handling, Empirical Bayes
sample-size shrinkage, and strict missing-data safety.
"""
import os
import sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis.reliability_model import (
    calculate_batter_reliability,
    calculate_bowler_reliability,
    normalize_metric,
    sample_size_adjustment,
)


def test_normalize_metric_standard_and_reversed():
    assert normalize_metric(100, 100, 200, reverse=False) == 0.0
    assert normalize_metric(200, 100, 200, reverse=False) == 100.0
    assert normalize_metric(150, 100, 200, reverse=False) == 50.0
    # Reversed (lower economy -> higher score)
    assert normalize_metric(6.0, 6.0, 12.0, reverse=True) == 100.0
    assert normalize_metric(12.0, 6.0, 12.0, reverse=True) == 0.0
    assert normalize_metric(9.0, 6.0, 12.0, reverse=True) == 50.0
    # Missing input returns None (never 0 or 100)
    assert normalize_metric(None, 0, 100) is None
    assert normalize_metric(float("nan"), 0, 100, reverse=True) is None


def test_sample_size_adjustment_monotonicity():
    c0 = sample_size_adjustment(0, 60.0)
    c10 = sample_size_adjustment(10, 60.0)
    c60 = sample_size_adjustment(60, 60.0)
    c300 = sample_size_adjustment(300, 60.0)
    assert c0 == 0.0
    assert 0.0 < c10 < 0.25
    assert c60 == pytest.approx(0.5, abs=0.001)
    assert c300 > 0.80


def test_missing_data_never_scores_0_or_100():
    score_b, bd_b = calculate_batter_reliability({"has_data": False, "pressure_balls": 0, "pressure_innings": 0})
    assert score_b is None
    assert bd_b["status"] == "Insufficient Data"

    score_w, bd_w = calculate_bowler_reliability({"has_data": False, "pressure_balls": 0, "pressure_spells": 0})
    assert score_w is None
    assert bd_w["status"] == "Insufficient Data"


def test_tiny_sample_cannot_beat_proven_elite_performer():
    elite_large = {
        "has_data": True,
        "pressure_balls": 240,
        "pressure_innings": 18,
        "pressure_runs": 384,
        "pressure_sr": 160.0,
        "pressure_avg": 38.4,
        "pressure_dot_pct": 28.0,
        "pressure_boundary_pct": 23.0,
        "pressure_consistency_pct": 72.0,
    }
    tiny_lucky = {
        "has_data": True,
        "pressure_balls": 6,
        "pressure_innings": 1,
        "pressure_runs": 14,
        "pressure_sr": 233.3,
        "pressure_avg": None,
        "pressure_dot_pct": 16.7,
        "pressure_boundary_pct": 50.0,
        "pressure_consistency_pct": 75.0,
    }
    s_large, bd_large = calculate_batter_reliability(elite_large)
    s_tiny, bd_tiny = calculate_batter_reliability(tiny_lucky)
    assert s_large is not None and s_tiny is not None
    assert s_large > s_tiny
    assert bd_large["is_provisional"] is False
    assert bd_tiny["is_provisional"] is True

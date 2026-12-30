import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from experiment_stats import (  # noqa: E402
    achieved_power,
    chi_square_independence,
    cumulative_peeking_pvalues,
    minimum_detectable_effect,
    obrien_fleming_bounds,
    relative_lift_ci,
    required_sample_size,
    srm_check,
    two_proportion_test,
)


def test_known_proportion_result():
    # Hand-checked: 120/1000 vs 150/1000.
    r = two_proportion_test(120, 1000, 150, 1000)
    assert r.rate_control == pytest.approx(0.12)
    assert r.rate_treatment == pytest.approx(0.15)
    assert r.diff == pytest.approx(0.03)
    assert r.relative_lift == pytest.approx(0.25)
    # Pooled z by hand: p_pool=0.135, se=0.01529, z=1.962
    assert r.z_stat == pytest.approx(1.962, abs=0.01)
    assert r.p_value == pytest.approx(0.0498, abs=0.002)
    assert r.ci_low < r.diff < r.ci_high


def test_no_effect_gives_large_pvalue():
    r = two_proportion_test(500, 5000, 505, 5000)
    assert r.p_value > 0.5


def test_ci_covers_zero_when_not_significant():
    r = two_proportion_test(100, 1000, 105, 1000)
    assert r.ci_low < 0 < r.ci_high


def test_relative_lift_ci_brackets_estimate():
    r = two_proportion_test(1200, 10000, 1500, 10000)
    lo, hi = relative_lift_ci(r)
    assert lo < r.relative_lift < hi
    assert lo > 0  # clearly positive effect


def test_srm_balanced_split_passes():
    _, p = srm_check(50_000, 50_100)
    assert p > 0.05


def test_srm_skewed_split_fails():
    _, p = srm_check(50_000, 53_000)
    assert p < 0.001


def test_sample_size_increases_as_mde_shrinks():
    big = required_sample_size(0.12, 0.01)
    small = required_sample_size(0.12, 0.005)
    assert small > big > 0


def test_sample_size_known_value():
    # Standard textbook figure: baseline 10%, +2pp, 80% power -> ~3,841/group
    # (normal approximation without continuity correction gives ~3,838).
    n = required_sample_size(0.10, 0.02)
    assert 3_700 < n < 4_000


def test_power_round_trip():
    n = required_sample_size(0.12, 0.01)
    assert achieved_power(0.12, 0.01, n) == pytest.approx(0.80, abs=0.02)


def test_mde_shrinks_with_more_data():
    mde_small_n = minimum_detectable_effect(0.12, 5_000)
    mde_large_n = minimum_detectable_effect(0.12, 100_000)
    assert mde_large_n < mde_small_n


def test_peeking_returns_one_pvalue_per_day():
    daily_c = [(100, 12)] * 5
    daily_t = [(100, 15)] * 5
    pvals = cumulative_peeking_pvalues(daily_c, daily_t)
    assert len(pvals) == 5
    assert all(0 <= p <= 1 for p in pvals)


def test_obrien_fleming_bounds_decrease():
    bounds = obrien_fleming_bounds(5)
    assert bounds == sorted(bounds, reverse=True)
    assert bounds[-1] == pytest.approx(1.96, abs=0.01)
    assert bounds[0] > 4.0


def test_chi_square_independence_detects_dependence():
    _, p = chi_square_independence([[100, 50], [50, 100]])
    assert p < 0.001
    _, p2 = chi_square_independence([[75, 75], [75, 75]])
    assert p2 == pytest.approx(1.0)


def test_invalid_group_size_rejected():
    with pytest.raises(ValueError):
        two_proportion_test(0, 0, 5, 100)

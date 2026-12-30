"""Core statistics for a two-arm conversion experiment.

Functions are deliberately small and dependency-light (NumPy / SciPy only)
so each one can be unit-tested against hand-computed values.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats


@dataclass
class ProportionResult:
    n_control: int
    conv_control: int
    n_treatment: int
    conv_treatment: int
    rate_control: float
    rate_treatment: float
    diff: float            # treatment - control, in probability units
    relative_lift: float   # diff / rate_control
    se_diff: float
    z_stat: float
    p_value: float         # two-sided
    ci_low: float
    ci_high: float         # CI for diff


def two_proportion_test(conv_c: int, n_c: int, conv_t: int, n_t: int,
                        alpha: float = 0.05) -> ProportionResult:
    """Pooled two-proportion z-test with a Wald CI for the difference."""
    if n_c <= 0 or n_t <= 0:
        raise ValueError("group sizes must be positive")
    p_c = conv_c / n_c
    p_t = conv_t / n_t
    diff = p_t - p_c
    p_pool = (conv_c + conv_t) / (n_c + n_t)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z_stat = diff / se_pool if se_pool > 0 else 0.0
    p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))
    # Unpooled SE for the confidence interval (standard practice).
    se_diff = math.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    z_crit = stats.norm.ppf(1 - alpha / 2)
    return ProportionResult(
        n_control=n_c, conv_control=conv_c, n_treatment=n_t,
        conv_treatment=conv_t, rate_control=p_c, rate_treatment=p_t,
        diff=diff, relative_lift=diff / p_c if p_c else float("nan"),
        se_diff=se_diff, z_stat=z_stat, p_value=float(p_value),
        ci_low=diff - z_crit * se_diff, ci_high=diff + z_crit * se_diff,
    )


def relative_lift_ci(result: ProportionResult, alpha: float = 0.05):
    """Delta-method CI for the relative lift (treatment/control - 1)."""
    p_c, p_t = result.rate_control, result.rate_treatment
    var_log = ((1 - p_t) / (result.n_treatment * p_t)
               + (1 - p_c) / (result.n_control * p_c))
    se_log = math.sqrt(var_log)
    z_crit = stats.norm.ppf(1 - alpha / 2)
    log_ratio = math.log(p_t / p_c)
    return (math.exp(log_ratio - z_crit * se_log) - 1,
            math.exp(log_ratio + z_crit * se_log) - 1)


def srm_check(n_control: int, n_treatment: int, expected_treatment_share: float = 0.5):
    """Sample Ratio Mismatch check: chi-square goodness of fit on the split.

    Returns (chi2, p_value). A very small p-value means the observed split
    is implausible under the intended randomisation.
    """
    total = n_control + n_treatment
    expected_c = total * (1 - expected_treatment_share)
    expected_t = total * expected_treatment_share
    chi2 = ((n_control - expected_c) ** 2 / expected_c
            + (n_treatment - expected_t) ** 2 / expected_t)
    p_value = 1 - stats.chi2.cdf(chi2, df=1)
    return float(chi2), float(p_value)


def required_sample_size(baseline_rate: float, mde_absolute: float,
                         alpha: float = 0.05, power: float = 0.8) -> int:
    """Per-group sample size for a two-sided two-proportion test."""
    p1 = baseline_rate
    p2 = baseline_rate + mde_absolute
    if not (0 < p1 < 1 and 0 < p2 < 1):
        raise ValueError("rates must lie in (0, 1)")
    p_bar = (p1 + p2) / 2
    z_a = stats.norm.ppf(1 - alpha / 2)
    z_b = stats.norm.ppf(power)
    num = (z_a * math.sqrt(2 * p_bar * (1 - p_bar))
           + z_b * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return int(math.ceil(num / (p2 - p1) ** 2))


def achieved_power(baseline_rate: float, effect_absolute: float, n_per_group: int,
                   alpha: float = 0.05) -> float:
    """Power to detect `effect_absolute` with `n_per_group` in each arm."""
    p1, p2 = baseline_rate, baseline_rate + effect_absolute
    se = math.sqrt(p1 * (1 - p1) / n_per_group + p2 * (1 - p2) / n_per_group)
    z_crit = stats.norm.ppf(1 - alpha / 2)
    return float(stats.norm.cdf(abs(effect_absolute) / se - z_crit))


def minimum_detectable_effect(baseline_rate: float, n_per_group: int,
                              alpha: float = 0.05, power: float = 0.8) -> float:
    """Smallest absolute effect detectable at the given power (bisection)."""
    lo, hi = 1e-6, 0.5
    for _ in range(60):
        mid = (lo + hi) / 2
        if achieved_power(baseline_rate, mid, n_per_group, alpha) < power:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cumulative_peeking_pvalues(daily_control, daily_treatment):
    """Re-run the two-proportion test after each day, as a naive analyst
    who peeks daily and stops at the first p < 0.05 would see it.

    daily_* are sequences of (n, conversions) per day.
    Returns a list of cumulative p-values, one per day.
    """
    pvals, nc, cc, nt, ct = [], 0, 0, 0, 0
    for (n_c, c_c), (n_t, c_t) in zip(daily_control, daily_treatment):
        nc += n_c; cc += c_c; nt += n_t; ct += c_t
        pvals.append(two_proportion_test(cc, nc, ct, nt).p_value)
    return pvals


def obrien_fleming_bounds(n_looks: int, alpha: float = 0.05):
    """O'Brien-Fleming alpha-spending critical z-values for equally
    spaced looks (Lan-DeMets approximation): z_k = z_{a/2} * sqrt(K/k)."""
    z_crit = stats.norm.ppf(1 - alpha / 2)
    return [float(z_crit * math.sqrt(n_looks / k)) for k in range(1, n_looks + 1)]


def chi_square_independence(table) -> tuple[float, float]:
    """Chi-square test of independence for a 2-D contingency table."""
    chi2, p_value, _, _ = stats.chi2_contingency(np.asarray(table))
    return float(chi2), float(p_value)

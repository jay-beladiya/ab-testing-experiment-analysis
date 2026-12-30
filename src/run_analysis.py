"""Run the full experiment analysis and write outputs/ + results summary.

Usage:  python src/run_analysis.py
Expects data/ab_data.csv and data/countries.csv (see scripts/download_data.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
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

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def main() -> dict:
    OUT.mkdir(exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "ab_data.csv", parse_dates=["timestamp"])
    countries = pd.read_csv(ROOT / "data" / "countries.csv")
    summary: dict = {}
    summary["rows_raw"] = int(len(df))
    summary["date_min"] = str(df["timestamp"].min())
    summary["date_max"] = str(df["timestamp"].max())
    summary["n_days"] = int(df["timestamp"].dt.date.nunique())

    # ---- Data quality / randomisation integrity -------------------------
    mismatch = df[(df["group"] == "treatment") & (df["landing_page"] == "old_page") |
                  (df["group"] == "control") & (df["landing_page"] == "new_page")]
    summary["mismatch_rows"] = int(len(mismatch))
    summary["mismatch_rate"] = float(len(mismatch) / len(df))
    dup_users = df[df.duplicated("user_id", keep=False)]["user_id"].unique()
    summary["duplicate_user_ids"] = int(len(dup_users))

    clean = df[~df.index.isin(mismatch.index)].copy()
    clean = clean.drop_duplicates("user_id", keep="first")
    summary["rows_clean"] = int(len(clean))

    # ---- SRM check on the cleaned split ---------------------------------
    counts = clean["group"].value_counts()
    chi2, srm_p = srm_check(int(counts["control"]), int(counts["treatment"]))
    summary["srm"] = {"n_control": int(counts["control"]),
                      "n_treatment": int(counts["treatment"]),
                      "chi2": chi2, "p_value": srm_p}

    # ---- Primary metric --------------------------------------------------
    g = clean.groupby("group")["converted"].agg(["sum", "count"])
    res = two_proportion_test(int(g.loc["control", "sum"]), int(g.loc["control", "count"]),
                              int(g.loc["treatment", "sum"]), int(g.loc["treatment", "count"]))
    lift_lo, lift_hi = relative_lift_ci(res)
    summary["primary"] = {
        "rate_control": res.rate_control, "rate_treatment": res.rate_treatment,
        "diff_pp": res.diff * 100, "relative_lift_pct": res.relative_lift * 100,
        "relative_lift_ci_pct": [lift_lo * 100, lift_hi * 100],
        "ci_diff_pp": [res.ci_low * 100, res.ci_high * 100],
        "z": res.z_stat, "p_value": res.p_value,
        "conv_control": res.conv_control, "conv_treatment": res.conv_treatment,
    }

    # ---- Power / sample size (post-hoc design audit) ---------------------
    base = res.rate_control
    summary["power"] = {
        "baseline_rate": base,
        "n_per_group_avg": int((res.n_control + res.n_treatment) / 2),
        "mde_at_80pct_power_pp": minimum_detectable_effect(base, int((res.n_control + res.n_treatment) / 2)) * 100,
        "n_needed_for_1pp": required_sample_size(base, 0.01),
        "n_needed_for_0.5pp": required_sample_size(base, 0.005),
        "n_needed_for_2pp": required_sample_size(base, 0.02),
        "power_for_observed_effect": achieved_power(base, abs(res.diff), int((res.n_control + res.n_treatment) / 2)),
    }

    # ---- Daily series, peeking and novelty -------------------------------
    clean["date"] = clean["timestamp"].dt.date
    daily = (clean.groupby(["date", "group"])["converted"]
             .agg(["sum", "count"]).reset_index())
    daily.to_csv(OUT / "daily_results.csv", index=False)
    dc = daily[daily.group == "control"][["count", "sum"]].values.tolist()
    dt = daily[daily.group == "treatment"][["count", "sum"]].values.tolist()
    peek = cumulative_peeking_pvalues([(int(n), int(c)) for n, c in dc],
                                      [(int(n), int(c)) for n, c in dt])
    peek_df = pd.DataFrame({"date": sorted(clean["date"].unique()), "cumulative_p": peek})
    peek_df["obf_z_bound"] = np.nan
    cum = daily.pivot(index="date", columns="group", values="sum")
    # O'Brien-Fleming bounds evaluated at 5 equally spaced looks
    bounds = obrien_fleming_bounds(5)
    summary["peeking"] = {
        "min_cumulative_p": float(min(peek)),
        "days_below_0.05": int(sum(p < 0.05 for p in peek)),
        "final_p": float(peek[-1]),
        "obf_bounds_5_looks": bounds,
    }
    peek_df.to_csv(OUT / "peeking_series.csv", index=False)

    # Novelty / time drift: effect in first half vs second half of the run
    median_date = clean["timestamp"].median().date()
    halves = {}
    for label, part in [("first_half", clean[clean["date"] <= median_date]),
                        ("second_half", clean[clean["date"] > median_date])]:
        gg = part.groupby("group")["converted"].agg(["sum", "count"])
        r = two_proportion_test(int(gg.loc["control", "sum"]), int(gg.loc["control", "count"]),
                                int(gg.loc["treatment", "sum"]), int(gg.loc["treatment", "count"]))
        halves[label] = {"diff_pp": r.diff * 100, "p_value": r.p_value, "n": int(len(part))}
    summary["novelty"] = halves

    # Weekly effect table
    clean["week"] = clean["timestamp"].dt.to_period("W").apply(lambda p: str(p.start_time.date()))
    weekly_rows = []
    for wk, part in clean.groupby("week"):
        gg = part.groupby("group")["converted"].agg(["sum", "count"])
        if {"control", "treatment"} <= set(gg.index):
            r = two_proportion_test(int(gg.loc["control", "sum"]), int(gg.loc["control", "count"]),
                                    int(gg.loc["treatment", "sum"]), int(gg.loc["treatment", "count"]))
            weekly_rows.append({"week_start": wk, "n": int(len(part)),
                                "rate_control": r.rate_control, "rate_treatment": r.rate_treatment,
                                "diff_pp": r.diff * 100, "p_value": r.p_value})
    pd.DataFrame(weekly_rows).to_csv(OUT / "weekly_effect.csv", index=False)

    # ---- Guardrails -------------------------------------------------------
    guard = {}
    # 1) Assignment balance by country (join companion file)
    merged = clean.merge(countries, on="user_id", how="left")
    summary["country_match_rate"] = float(merged["country"].notna().mean())
    ctab = pd.crosstab(merged["country"], merged["group"])
    ctab.to_csv(OUT / "country_by_group.csv")
    chi2_c, p_c = chi_square_independence(ctab.values)
    guard["country_balance"] = {"chi2": chi2_c, "p_value": p_c}
    # 2) Conversion by country (segment / guardrail against a localised harm)
    seg_rows = []
    for country, part in merged.groupby("country"):
        gg = part.groupby("group")["converted"].agg(["sum", "count"])
        if {"control", "treatment"} <= set(gg.index):
            r = two_proportion_test(int(gg.loc["control", "sum"]), int(gg.loc["control", "count"]),
                                    int(gg.loc["treatment", "sum"]), int(gg.loc["treatment", "count"]))
            seg_rows.append({"country": country, "n": int(len(part)),
                             "rate_control": r.rate_control, "rate_treatment": r.rate_treatment,
                             "diff_pp": r.diff * 100, "p_value": r.p_value})
    seg = pd.DataFrame(seg_rows)
    seg.to_csv(OUT / "country_segments.csv", index=False)
    guard["country_segments"] = seg.to_dict("records")
    # 3) Daily traffic volume stability (coefficient of variation)
    daily_tot = daily.groupby("date")["count"].sum()
    guard["daily_traffic_cv"] = float(daily_tot.std() / daily_tot.mean())
    guard["daily_traffic_min"] = int(daily_tot.min())
    guard["daily_traffic_max"] = int(daily_tot.max())
    summary["guardrails"] = guard

    # Primary results table
    pd.DataFrame([{
        "group": "control", "n": res.n_control, "conversions": res.conv_control,
        "rate": res.rate_control},
        {"group": "treatment", "n": res.n_treatment, "conversions": res.conv_treatment,
         "rate": res.rate_treatment}]).to_csv(OUT / "primary_results.csv", index=False)

    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, indent=2, default=str))
    return summary


if __name__ == "__main__":
    main()

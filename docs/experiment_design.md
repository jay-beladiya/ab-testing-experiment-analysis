# Experiment design

## The change under test

An e-commerce site tested a redesigned landing page against the existing
page. Visitors were assigned to one of two arms:

| Arm | Assignment label | Page shown |
|---|---|---|
| Control | `control` | `old_page` |
| Treatment | `treatment` | `new_page` |

- **Randomisation unit:** user (`user_id`), intended 50 / 50 split.
- **Run window in the data:** 2–24 January 2017 (23 days).
- **Primary metric:** conversion — the binary `converted` flag per user
  (1 = the user converted, 0 = did not). One row per user after cleaning.
- **Hypotheses.** H0: conversion rates are equal. H1 (two-sided):
  they differ. A one-sided test was not pre-committed, so none is used.

## Guardrail / invariant metrics

These should *not* move if randomisation and logging are healthy, or
must not degrade if the change ships:

1. **Sample ratio** between arms (SRM check, chi-square on the split).
2. **Assignment–page consistency:** a control user must see the old page
   and a treatment user the new page. Mismatched rows are a logging or
   routing defect, not data to analyse.
3. **Duplicate exposure:** no `user_id` should appear twice, and never
   in both arms.
4. **Country mix by arm** (from the companion `countries.csv`): the
   geographic composition should be independent of arm.
5. **Daily traffic volume:** no arm-specific drop-off over the run.

## Analysis plan (as executed)

1. Clean: drop assignment–page mismatches, then de-duplicate users
   (first exposure kept).
2. SRM check on the cleaned split.
3. Primary test: pooled two-proportion z-test, two-sided, alpha = 0.05,
   with a Wald 95% CI for the absolute difference and a delta-method CI
   for the relative lift.
4. Design audit: achieved minimum detectable effect at 80% power given
   the realised sample size, and the sample sizes that *would* have been
   needed for 0.5 / 1 / 2 percentage-point effects at the baseline rate.
5. Robustness: effect by week and by half of the run (novelty / drift),
   effect by country, and a peeking audit (cumulative p-value by day,
   compared against O'Brien–Fleming bounds for 5 equally spaced looks).

## Sample-size context (computed in `src/run_analysis.py`)

At the observed baseline conversion of about 12.0%, detecting a
1-percentage-point lift with 80% power needs about 17.2k users per arm,
and a 0.5-point lift needs about 67.7k per arm. The realised ~145k users
per arm can detect about a 0.34-point effect at 80% power — the test was
comfortably powered for any effect of practical size, so a null result
here is informative rather than merely inconclusive.

## Known limitations

- The dataset records conversion only: no revenue, session depth or
  latency, so no monetary guardrail can be checked.
- Country is the only user attribute available; no device or channel
  breakdown is possible.
- Timestamps mark assignment, not conversion time, so time-to-convert
  analysis is not possible.

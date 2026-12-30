# Decision memo: do not ship the new landing page

**Recommendation: NO-SHIP.** Keep the existing page. The new page did
not improve conversion, the test was large enough to detect any effect
worth having, and every integrity check passed — so this is a genuine
negative result, not a broken experiment.

## Evidence

| Check | Result |
|---|---|
| Users analysed (after cleaning) | 290,584 (145,274 control / 145,310 treatment) |
| Conversion, control | 12.04% (17,489 / 145,274) |
| Conversion, treatment | 11.88% (17,264 / 145,310) |
| Absolute difference | −0.16 percentage points |
| 95% CI for the difference | −0.39 pp to +0.08 pp |
| Relative lift | −1.31% (95% CI −3.24% to +0.66%) |
| Two-proportion z-test | z = −1.31, p = 0.190 |
| SRM check | chi-square = 0.004, p = 0.947 — no mismatch |
| Minimum detectable effect (80% power) | 0.34 pp — test was well powered |
| Guardrails | Country mix independent of arm (p = 0.409); no country segment harmed or helped significantly; daily traffic stable |
| Novelty check | Weekly effects between −0.14 pp and −0.16 pp; no early spike or fade |
| Peeking audit | Cumulative p never below 0.05 on any of the 23 days (min 0.127) |

## Reasoning

1. **The point estimate is negative.** The best single guess is that the
   new page converts slightly *worse* than the old one.
2. **The confidence interval rules out a useful win.** Even the
   optimistic end of the interval (+0.08 pp, +0.66% relative) is below
   any plausible threshold for the cost of a redesign rollout.
3. **Power is not an excuse.** With ~145k users per arm the experiment
   could detect a 0.34 pp effect at 80% power. "Run it longer" would
   only narrow the interval around a negative estimate.
4. **The experiment itself was healthy.** SRM, country balance and
   traffic stability all pass. The one real defect — 3,893
   assignment/page mismatches (1.32%) in the raw log, including users
   recorded in both arms — was removed before analysis and should be
   fixed in the assignment/logging pipeline before the next test,
   because contamination of that size biases effects toward zero.

## What would change this decision

- A pre-registered follow-up testing a *different* change (this result
  says nothing about other designs), or
- Evidence of a benefit on a metric this dataset does not contain
  (revenue per user, retention), collected in a new experiment — not by
  re-slicing this one until something turns significant.

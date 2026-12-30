# Common pitfalls, checked against this experiment

## 1. Peeking and optional stopping

Re-running a fixed-horizon test every day and stopping at the first
p < 0.05 inflates the false-positive rate well above the nominal 5% —
with daily looks over a long run it can exceed 20–30%. The honest ways
to look early are alpha-spending boundaries (O'Brien–Fleming, used
here), group-sequential designs, or always-valid (sequential) p-values.

**In this data:** the cumulative p-value was recomputed after each of
the 23 days (`outputs/peeking_series.csv`). It never fell below 0.05 —
its minimum was 0.127 on day 4 — so even a peeking analyst could not
have manufactured a win here. That is luck, not method: the same habit
on a noisier run would eventually produce a false ship decision.

## 2. Sample Ratio Mismatch (SRM)

If the realised split differs from the intended split by more than
chance allows, randomisation or logging is broken and the effect
estimate cannot be trusted, however clean the p-value looks.

**In this data:** after cleaning, 145,274 control vs 145,310 treatment,
chi-square = 0.004, p = 0.947. No SRM.

## 3. Assignment / logging contamination

3,893 rows (1.32%) show a page that contradicts the assignment, and
3,894 user ids appear more than once in the raw file — 1,895 of them in
*both* arms. Analysing the raw file as-is would mix both pages into both
arms and bias the effect toward zero. These rows were removed before
any test; after removal only one duplicated user remained, also dropped.

## 4. Novelty and primacy effects

A new page can spike (novelty) or dip (change aversion) in its first
days and then settle. Splitting the run in half and by week tests this:
the estimated effect was −0.07 pp in the first half and −0.26 pp in the
second, and the weekly estimates were tightly clustered between
−0.14 pp and −0.16 pp. There is no early spike that later reversed —
the null result is stable, not a novelty artefact.

## 5. Underpowered tests and "no significant difference"

A non-significant result from a small test means little. Here the
design audit matters: with ~145k users per arm the test had 80% power
for a 0.34 pp effect, and the 95% CI for the difference
(−0.39 pp to +0.08 pp) excludes any lift worth shipping for. The correct
reading is "no meaningful benefit", not "we couldn't tell".

## 6. Multiple comparisons and segment fishing

Three country segments were examined as guardrails. None is significant,
and none should be promoted to a finding without a correction for
multiple testing — with enough segments, one will always cross p = 0.05
by chance. Segments here are a harm check, not a discovery tool.

## 7. Regression to the mean / seasonality

The run covers 23 consecutive days including three full weekends, and
daily traffic was stable apart from a partial first and last day, so a
day-of-week imbalance between arms is unlikely to drive the result.
A shorter run (under a week) would not have had this protection.

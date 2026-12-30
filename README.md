# A/B Testing / Experiment Analysis

A complete, decision-grade analysis of a real landing-page experiment:
an e-commerce site split 294,478 users between its existing page
(control) and a redesigned page (treatment) over 23 days in January
2017, with conversion as the primary metric.

**Verdict: do not ship the new page.** It converted slightly worse than
the old one, the confidence interval rules out any lift worth having,
and the experiment was big enough that "underpowered" is not an excuse.
The full reasoning is in [`docs/decision_memo.md`](docs/decision_memo.md).

## Headline results (from `src/run_analysis.py`, full tables in `outputs/`)

| | Control (old page) | Treatment (new page) |
|---|---|---|
| Users analysed | 145,274 | 145,310 |
| Conversions | 17,489 | 17,264 |
| Conversion rate | 12.04% | 11.88% |

- **Difference:** −0.16 percentage points, 95% CI **−0.39 pp to +0.08 pp**
- **Relative lift:** −1.31%, 95% CI −3.24% to +0.66%
- **Two-proportion z-test:** z = −1.31, **p = 0.190** — not significant
- **SRM check:** chi-square = 0.004, p = 0.947 — split is clean
- **Power:** with ~145k users per arm, the test had 80% power to detect
  a **0.34 pp** effect at the 12.04% baseline. Detecting 1 pp would have
  needed only ~17.2k per arm; 0.5 pp ~67.7k per arm.

## Data quality findings

The raw log is not analysis-ready, and pretending otherwise would bias
the result:

- **3,893 rows (1.32%)** show a page that contradicts the assignment
  (e.g. a control user recorded on the new page).
- **3,894 user ids appear more than once** in the raw file — 1,895 of
  them in *both* arms.
- After dropping mismatches and de-duplicating, 290,584 users remain
  and every integrity check passes.

## Guardrails and robustness

- **Country balance:** country mix is independent of arm
  (chi-square p = 0.409). By segment: US −0.22 pp (p = 0.132),
  UK +0.11 pp (p = 0.635), CA −0.69 pp (p = 0.195) — no localised harm
  or hidden win.
- **Novelty / drift:** weekly effects sit between −0.14 pp and
  −0.16 pp; first half −0.07 pp vs second half −0.26 pp. No novelty
  spike, no fade — the null is stable.
- **Peeking audit:** the cumulative p-value never dropped below 0.05
  on any of the 23 days (minimum 0.127), so even daily peeking could
  not have manufactured a win here. See `docs/pitfalls.md` for why
  that habit is still dangerous, and the O'Brien–Fleming bounds for
  legitimate early looks.

![Daily conversion rate by group](outputs/daily_conversion.png)
![Cumulative p-value under daily peeking](outputs/peeking_pvalues.png)

## Dataset

E-commerce landing-page A/B test distributed with Udacity's Data
Analyst Nanodegree project "Analyze A/B Test Results" (`ab_data.csv`:
`user_id, timestamp, group, landing_page, converted`), plus its
companion `countries.csv` (user country: US / UK / CA).

- **Provenance:** course dataset released by Udacity for that project;
  mirrored in many public repositories. The mirror used by
  `scripts/download_data.py` is
  `abhishek-tiwari-nitrr/Analyze-AB-Test-Results` on GitHub.
- **Licence:** no explicit licence is published for the dataset itself
  (a survey of public experiment datasets, arXiv:2111.10198, likewise
  lists its licence as unknown), so **the raw data is not committed to
  this repo** — the download script fetches it, and `.gitignore`
  keeps it out. All code in this repo is MIT (see `LICENSE`).

## Project structure

```
docs/        experiment design, pitfalls write-up, decision memo
notebooks/   01_ab_test_analysis.ipynb — executed walkthrough
src/         experiment_stats.py (tested stats functions),
             run_analysis.py (full pipeline -> outputs/),
             make_charts.py
scripts/     download_data.py
tests/       pytest suite for the statistics functions (14 tests)
outputs/     result tables, summary.json, charts
```

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py     # fetches data/ab_data.csv + countries.csv
python src/run_analysis.py          # writes outputs/
python src/make_charts.py
pytest tests/
```

## Method notes

- Primary test is a pooled two-proportion z-test, two-sided,
  alpha = 0.05; the CI uses the unpooled standard error, and the
  relative-lift CI uses the delta method on the log ratio.
- Sample-size and power figures use the standard normal approximation
  (no continuity correction); the functions are unit-tested against
  hand-computed and textbook values.
- Design, guardrails and the analysis plan are written up in
  [`docs/experiment_design.md`](docs/experiment_design.md); peeking,
  SRM, novelty effects and other failure modes in
  [`docs/pitfalls.md`](docs/pitfalls.md).

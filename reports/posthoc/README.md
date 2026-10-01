# Post-hoc diagnostics (examiner-prep, Phase B) — NOT YET APPROVED

Status 2026-10-01: B1, B2, B3, B5 run; **B4 not run** (Phase B stopped at B1's
decision rule, see below). Numbers are unapproved and untagged; `v1.2-posthoc`
is applied only after the author approves them. Every number here is
«تحلیل تکمیلی پس از تثبیت» and never replaces a frozen value.

All scripts are in `scripts/posthoc/`, read frozen inputs only, and write only
to this folder. Each one first reproduces the frozen table it builds on and
aborts if it cannot.

| File | Script | What |
|---|---|---|
| `b1_ood_rescore.csv` | `b1_ood_rescore.py` | Frozen OOD models re-scored on the same 173 live days (4,152 scored hours) with exog_1 divided by 2.5527 (feature_support.csv). Arms: `raw` (reproduces ood_summary.csv exactly), `exog1` (the brief), `exog1+exog2` (exog_2 also divided by 2.7150; beyond the brief, reported separately). `share_of_excess_recovered` = (MAE_raw − MAE_arm) / (MAE_raw − MAE_benchmark). |
| `b1_ood_rescore_recalibrated.csv` | same | Each arm after the 7-day causal rolling bias correction of Table 5-2, on its 166 common days (`raw` reproduces ood_recalibration.csv, window 7). |
| `b2_exog_support.csv` | `b2_exog2_support.py` | Support/overlap of exog_1 and exog_2 against two training references: the benchmark train split (reproduces feature_support.csv) and the frozen models' own 1092-day window. |
| `b3_rq4_dm.csv` | `b3_rq4_dm.py` | RQ4: HAC DM, aggregated vs direct daily baseload, 728 days, two-sided, Holm across 4. MAEs reproduce results_canonical.csv. DM_stat > 0 means aggregated more accurate. |
| `b5_two_sided.csv` | `b5_two_sided.py` | Two-sided equivalents (2 × smaller one-sided p) of the confirmatory test and subsets, the 21-test family of Table 4-5 (Holm reproduced first), and every Lago comparison. |

**B1 decision rule triggered.** Rescaling exog_1 recovers *none* of the excess
error: every fitted model and both ensembles get worse (share recovered −0.03
to −0.96). Per the brief, the "dominant cause" wording must be dropped; the
framing is the author's decision.

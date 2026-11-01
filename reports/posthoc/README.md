# Post-hoc diagnostics (examiner-prep, Phase B) — all approved, tagged `v1.2-posthoc`

Status: B1, B2, B3, B5 approved by the author 2026-10-01; B4 approved
2026-10-02 (gate max |recomputed − cache| = 4.4e-16, every share column sums to
1, split on the D-1 daily mean within calm days only). Tagged `v1.2-posthoc`
(local) on 3a7d327. Every number here is
«تحلیل تکمیلی پس از تثبیت» and never replaces a frozen value.

All scripts are in `scripts/posthoc/`, read frozen inputs only, and write only
to this folder. Each one first reproduces the frozen table it builds on and
aborts if it cannot.

| File | Script | What |
|---|---|---|
| `b1_ood_rescore.csv` | `b1_ood_rescore.py` | Frozen OOD models re-scored on the same 173 live days (4,152 scored hours) with exog_1 divided by 2.5527 (feature_support.csv). Arms: `raw` (reproduces ood_summary.csv exactly), `exog1` (the brief), `exog1+exog2` (exog_2 also divided by 2.7150; beyond the brief, reported separately). `share_of_excess_recovered` = (MAE_raw − MAE_arm) / (MAE_raw − MAE_benchmark). |
| `b1_ood_rescore_recalibrated.csv` | same | Each arm after the 7-day causal rolling bias correction of Table 5-2, on its 166 common days (`raw` reproduces ood_recalibration.csv, window 7). |
| `b2_exog_support.csv` | `b2_exog2_support.py` | Support/overlap of exog_1 and exog_2 against two training references: the benchmark train split (reproduces feature_support.csv) and the frozen models' own 1092-day window. |
| `b4a_shap_shares.csv` | `b4_shap_shares.py` | Table 4-11 as shares of each column's total mean \|SHAP\| (from the committed cache; no recomputation). |
| `b4b_selection_effect.csv` | same | price_D-1 family mean \|SHAP\| (hourly) inside calm days: top decile of D-1 daily mean vs the rest (the brief), and top decile of distance from the calm median (beyond the brief, CSV only). Needs per-day SHAP: recomputed with the frozen interpretation model; GATE max \|recomputed − cache\| = 4.4e-16 (limit 1e-10). |
| `b3_rq4_dm.csv` | `b3_rq4_dm.py` | RQ4: HAC DM, aggregated vs direct daily baseload, 728 days, two-sided, Holm across 4. MAEs reproduce results_canonical.csv. DM_stat > 0 means aggregated more accurate. |
| `b5_two_sided.csv` | `b5_two_sided.py` | Two-sided equivalents (2 × smaller one-sided p) of the confirmatory test and subsets, the 21-test family of Table 4-5 (Holm reproduced first), and every Lago comparison. |
| `b6_episode_concentration.csv`, `b6_daily_differential.csv` | `b6_episode_concentration.py` | Audit 2026-10-27, M5 (after `v1.2-posthoc`). Daily loss differential d = MAE_static − MAE_regime and the HAC DM test (same function, default bandwidth) on five subsets: all, stressed, Jan–Feb 2017, and both with Jan–Feb 2017 excluded. GATE: all/stressed reproduce dm_regime_split.csv (p 0.0226 / 0.0063, to 1e-12). 96.6 % of the cumulative gain (12.17 of 12.60) is in Jan–Feb 2017; excluding it p = 0.3746 (669 days) and 0.2145 (49 stressed days). The daily file feeds figure 19. |
| `b7_naive_standard.csv` | `b7_naive_standard.py` | Audit 2026-10-27, M1 (after `v1.2-posthoc`, not in that tag). The epftoolbox-standard naive (Monday D-7) beside the project's similar-day variant (Monday D-3) on the 728 test origins. GATES: the project rule rebuilt from `data/raw/DE.csv` equals `naive.csv` exactly and reproduces results_canonical.csv (MAE 7.7501, rMAE 0.8491); the standard rule equals `epftoolbox.evaluation.naive_forecast(m=None)` exactly. rMAE denominator unchanged (weekly naive, `m="W"`). |
| `b8a_merit_order_deciles.csv` | `b8_merit_order_diagnostics.py` | Residual-load deciles (17,470 h): mean RL, price, within-decile OLS slope, MAE of every model; r(regime MAE, slope) = 0.96 over 10 deciles (descriptive). PE integration 2026-10-30 (after `v1.2-posthoc`). `b8_merit_order_diagnostics.py`; frozen v1.0 test forecasts joined to REALISED German generation (ec_public_power, sha256-verified) — ex-post, explanation only; Germany-only generation vs DE-AT-LU price. GATES: J1 snapshot price = benchmark within 0.011 on 99.989 % of 26,300 h; J2 17,472 test hours, RL missing on 2; D0 HAC helper reproduces dm_regime_split 'all' 0.0226. |
| `b8b_segment_dm.csv` | `b8_merit_order_diagnostics.py` | Top/bottom decile: daily loss differentials, HAC DM (project bandwidth), 4 tests two-sided with Holm (not pre-specified); one-sided reported. Day-level MAEs weight each day equally. |
| `b8c_episode_mix.csv` | `b8_merit_order_diagnostics.py` | Means over Jan–Feb 2017, Jan–Feb 2016 and the rest of the test period: load, RL, wind, solar, nuclear, lignite, hard coal, gas, net cross-border (negative = export), price, share of hours in the top RL decile. |
| `b8d_negative_price.csv` | `b8_merit_order_diagnostics.py` | The 241 negative-price test hours vs all test hours: RL, wind, nuclear + lignite (mean, min), regime-aware MAE. |
| `b8e_hourly_profile.csv` | `b8_merit_order_diagnostics.py` | Per hour of day: regime-aware MAE, mean |hour-to-hour ΔRL|, price std; r(MAE, |ΔRL|) = 0.05, r(MAE, price std) = 0.93. |
| `b8_hourly_join.csv` | `b8_merit_order_diagnostics.py` | The joined test hours (input of figures 20–21, `scripts/figures/merit_order_error.py`). |
| `b8f_regime_weights.csv` | `b8f_regime_weights.py` | PE integration 2026-10-30. Calm and stressed weight vectors of the regime-aware ensemble, recovered as an exact convex decomposition of `ensemble_regime.csv` over the member forecasts on days labelled by the previous-day rule (no frozen table carried them; Table 3-8 typed them). GATES: max residual < 1e-9 (observed ~1e-13), weights >= 0 and sum to 1, split 651 calm / 77 stressed = dm_regime_split.csv. LEAR-LASSO 0.237 calm -> 0.375 stressed. |
| `b9a_battery_base.csv` | `b9_economic_value.py` | EV integration 2026-11-01 (section 4-10). Battery arbitrage, 1 MW / 2 MWh / 90 % round trip, price-taker MILP per day (scipy.optimize.milp, scipy 1.17.1 with bundled HiGHS 1.12.0, **mip_rel_gap = 0, exact optimum**; binary mode, so no simultaneous charge/discharge), scheduled on each frozen forecast and settled at y_true: 2-year profit, % of perfect foresight, loss days. GATES: V0 y_true identical in all 7 files; V1-V6 = docs/audit/thesis_economic_value_for_claude_code.md; no simultaneous c/d, SoC in [0, E] ending at 0, perfect foresight >= every model on every day (1e-6). |
| `b9b_battery_dm.csv` | `b9_economic_value.py` | HAC DM (b8 helper, L = 6) on daily realised profit, two-sided, Holm over 6 (not pre-specified). |
| `b9c_battery_sensitivity.csv` | `b9_economic_value.py` | Four alternative designs (1 h, 4 h, 80 %, 5 EUR/MWh degradation): % of perfect foresight for six models; raw two-sided p (robustness only). The audit's reference values used HiGHS's default gap 1e-4; at the exact optimum the regime-aware-vs-static p is 0.8015 (1 h) and 0.5358 (4 h) instead of 0.8277 / 0.4343; no conclusion changes (author decision 2026-11-01). |
| `b9d_flex_load.csv` | `b9_economic_value.py` | Flexible load: 4 MWh/day bought in the 4 lowest-forecast hours (max 1 MW/h), settled at y_true; cost and % of perfect-foresight saving vs flat consumption (92,130.7 EUR). |
| `b9e_flex_dm.csv` | `b9_economic_value.py` | HAC DM on the daily cost differential, two-sided, Holm over 4. |
| `b9f_spread.csv` | `b9_economic_value.py` | Mean forecast daily spread (max - min) as % of the actual mean spread (26.92 EUR/MWh). |

**B1 decision rule triggered.** Rescaling exog_1 recovers *none* of the excess
error: every fitted model and both ensembles get worse (share recovered −0.03
to −0.96). Per the brief, the "dominant cause" wording must be dropped; the
framing is the author's decision.

B1 also reports `mean_bias` (mean of prediction − realized, EUR/MWh): rescaling
makes it more negative for every fitted model, i.e. the inflated served load
was partly offsetting the models' underprediction of the 2026 price level.

Approval checks (2026-10-01): B1 uses exactly Table 5-1's sample (173 days,
4,152 scored hours) and rMAE denominator (weekly naive via the same
`_metrics`; raw arm max |diff| 0); B3 is two-sided with Holm across 4; B5
changes no stated conclusion at 5 %.

Selection ratios used in the thesis (`b4b_selection_effect.csv`):
(calm subset − other calm) / (stressed − calm) = −0.15 for the top decile of the
D-1 daily mean, and 1.04 for the top decile of distance from the calm median.
The second is ≥ 0.8, so the thesis attributes the D-1 SHAP rise to the price's
distance from typical rather than to the regime (author's rule, 2026-10-02).

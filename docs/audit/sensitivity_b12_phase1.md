# Phase 1: three post-hoc sensitivity analyses (numbers only, NO thesis text)

Base: v14 (HEAD `fab442c` or later). This phase writes **no `.tex`** and builds no new thesis version.
It produces result CSVs and a short results report. The thesis text (Phase 2) is written only after the author has reviewed the results.

## 0. Rules (all three analyses)
- **Post hoc, on frozen material.** No frozen `v1.0-results` / `v1.1-ood` / `v1.2-posthoc` artifact may change. The new outputs go to `reports/posthoc/b12*` (CSV) and `logs/b12_results.md`.
- **Pre-registration.** Before running anything, commit this file unchanged as `docs/audit/sensitivity_b12_phase1.md` ("pre-registered analyses"). The results are reported **whatever they show**. Do not change a definition after seeing a result. If a definition turns out to be unworkable, stop and report.
- **Data.** New external data is downloaded **once** by a fetch script into a pinned snapshot with a sha256 provenance record, following the existing pattern (`scripts/fetch_physical_snapshot.py`, `scripts/fetch_entsoe_snapshot.py`). Feature and analysis code never touches the network (`tests/test_no_network_in_features.py` must still pass).
- **Reproduction gate first.** Each analysis must first reproduce its existing thesis result exactly, using the same harness, before the new variant runs.

## A. B1 with national-scale load (examiner weakness 2)
**Question.** Does the B1 gain survive when "residual load" is put on a national scale?

**Definition.**
- `B1_scaled` is B1 built from `k·exog_1 − exog_2` instead of `exog_1 − exog_2`.
- k is a **training-era constant**: `k = mean(EC Load) / mean(exog_1)` over calendar year 2015 (hourly join on timestamps, before the test period). The reference value is **k = 2.7585** (8,759 hours); differences up to 0.01 are acceptable.
- Do **not** use 2.553: that factor was estimated from 2026 data.

**Implementation.**
- Add an optional `scale: float = 1.0` argument to `residual_load_frame` (default 1.0, so existing behaviour is byte-identical), and thread it through the B1 block only.
- Add a variant `B1_scaled` to `scripts/run_full_physical_ablation.py`.
- Use the thesis settings exactly: `--origins 80 --calibration 990 --criterion aic`, the same common day pool, and the same leakage guard.

**Gates.**
- **A0:** the baseline and the unscaled `B1` reproduce the cached `data/ablation_cache/o80_c990_aic/` predictions exactly (max |Δ| ≤ 1e-9), and therefore the thesis numbers: base MAE `\physBaseMAE`, B1 MAE `\physBoneMAE`, change `\physBonePct` = −7.72%, and the DM p-values.
- **A1:** `B1_scaled` runs on the same day pool and passes the leakage guard.

**Output.** `reports/posthoc/b12a_b1_scaled.csv` with, for each of base, B1 and B1_scaled: MAE, % change vs base, the one-sided DM p-value vs base (same test and family as 4-8), and Holm within the original family plus this one added test. Also add a row comparing B1_scaled with B1 directly (two-sided DM).

## B. National load-forecast error (examiner weakness 3)
**Question.** How much of the price error does the full residual-load forecast error explain, once the national load-forecast error is added to the renewable error?

**Data (fetch once).** Through `scripts/fetch_entsoe_snapshot.py` (new key `entsoe_load_de_2015_2017`), using the ENTSO-E Transparency Platform, document A65:
- day-ahead total load forecast (processType A01);
- actual total load (A16).

Both are for the German **country** area (`10Y1001A1001A83F`), 2015-01-01 to 2018-01-01, hourly, in the same local-time convention as `b8_hourly_join.csv`. Write them to `data/raw/live_v2/`, or to a new `data/raw/physical/entsoe_load_de.csv`, with provenance. Use the existing token mechanism and never print the token. If the country area returns no data, use the bidding zone `10Y1001A1001A63L` (DE-AT-LU) and **say so** in the report. Do not mix the two.

**Definitions.**
- `e_load = (ENTSO-E actual − ENTSO-E day-ahead forecast)` in GW. Both values come from the same source, deliberately; do not mix in the Energy-Charts load.
- `e_re` exactly as in b10.
- Full residual-load forecast error: `e_rl = e_load − e_re`.
- Bins: the same forecast-side bins as b10, recomputed **with the ENTSO-E day-ahead load forecast**: `rl_fc = load_fc − re_fc`. Also report the result with the b10 bins, for comparability.
- Per bin, for regime-aware, LEAR-LASSO and LightGBM, fit OLS of `eps = a + b1·e_re + b2·e_load` with SEs clustered by day. Also fit `eps = a + c·e_rl`.
- **Variance shares within bins:** the share explained by `e_re` alone (must reproduce b10e: 0.0207 / 0.0107 / 0.0200 on the b10 bins), by `e_load` alone, and by both together.

**Gates.**
- **B0:** with the b10 bins and `e_re` only, `b12b` reproduces `b10a` and `b10e` to 1e-6.
- **B1 (sanity):** the ENTSO-E day-ahead load forecast has MAE ≤ 3 GW against its own actual, and r(ENTSO-E actual, EC Load) ≥ 0.97. Report both numbers.

**Outputs.** `reports/posthoc/b12b_load_error_transfer.csv` (per bin: coefficients, SEs, R²) and `b12b_summary.csv` (variance shares, the e_load MAE and bias, the area code used).

## C. Price-zone generation: DE + AT (examiner weakness 4)
**Question.** Do the 4-9 results hold when residual load covers the whole DE-AT-LU price zone instead of Germany only? The results are: the U-shaped MAE, the top/bottom slopes, and the top-decile LEAR > LightGBM and bottom-decile LightGBM > LEAR rankings after Holm.

**Data (fetch once).** Through `scripts/fetch_physical_snapshot.py` (new key `ec_public_power_at`): Energy-Charts `public_power` for **country = at**, 2015-01-01 to 2018-01-01, with the same columns and timestamp handling as `ec_public_power.csv`. If Energy-Charts does not serve Austria for that period, use ENTSO-E (AT area `10YAT-APG------L`, A65 actual load plus A75 wind and solar), say so in the report, and record its provenance. Luxembourg is left out; state why (its load is about 1% of the zone).

**Definitions.**
- `rl_zone = (load_DE + load_AT) − (wind_DE + solar_DE + wind_AT + solar_AT)`.
- Re-run the `b8_merit_order_diagnostics.py` logic, made parametric in the residual-load column, with `rl_zone`: deciles, slopes, MAE per decile for the 3 models, and the four segment DM tests with Holm.

**Gates.**
- **C0:** with the DE-only column, the parametric script reproduces `b8a` and `b8b` exactly.
- **C1:** the share of hours in which `rl_zone` and the DE-only RL fall in the same decile; report it.

**Outputs.** `reports/posthoc/b12c_zone_deciles.csv` and `b12c_zone_segment_dm.csv`.

## Report back (`logs/b12_results.md`, plus paste the summary here)
1. **Gate table:** A0, A1, B0, B1, C0, C1.
2. **A:** k used; MAE and % change for base, B1 and B1_scaled; DM p-values with Holm.
3. **B:** area code; e_load MAE and bias; the within-bin variance shares (e_re / e_load / both) for the 3 models; the top- and bottom-bin coefficients.
4. **C:** data source; the decile overlap; slopes (bottom, mid range, top); MAE for the end and middle deciles; the four segment DM p-values with Holm, next to the DE-only values.
5. Snapshot sha256s and fetch commands.

No `.tex`, no new thesis version, no APPROVALS entry in this phase.

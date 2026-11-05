# b12 phase 1: results of the three pre-registered post-hoc sensitivity analyses

Pre-registration: `docs/audit/sensitivity_b12_phase1.md`, committed unchanged as `d421ea5`
before any run. All three analyses are post hoc, on frozen material; nothing was refitted
except the walk-forward fits that analysis A's harness requires (baseline and B1 refitted
only to reproduce the pinned thesis cache, then B1_scaled). Results are reported as they came out.
Run date 2026-11-05. No `.tex`, no thesis version, no APPROVALS entry.

## 1. Gate table

| Gate | Result | Evidence |
|---|---|---|
| A0 | PASS | Common pool reproduces the gen-A cache fingerprints (`baseline__479cc81ed49b`, `B1_ramp__c5e646a1922e`). Refitted predictions vs the pinned cache: baseline max abs delta 1.4e-14, B1 7.1e-15 (limit 1e-9). Thesis numbers: base MAE 6.2645, B1 MAE 5.7811, change -7.72 %, DM p 4.961817e-05, Holm(7) 3.473272e-04, all equal to `reports/tables/physical_ablation.csv`. |
| A1 | PASS | B1_scaled passes the leakage guard; scored on the same 1,079-day pool (2015-01-12..2017-12-31), 80 origins (2017-10-13..2017-12-31), calibration 990, LEAR-LASSO AIC. |
| B0 | PASS | b10 bins with e_re only reproduce b10a (beta, SE, R2 per bin and model) and b10e (0.0207 / 0.0107 / 0.0200): max abs deviation 0.0. |
| B1 | PASS (narrowly) | e_load MAE 2.914 GW (limit 3 GW); r(ENTSO-E actual, EC Load) = 1.0000 (limit 0.97). See note B-ii. |
| C0 | PASS | Parametric b8 with the DE-only column reproduces b8a (max abs delta 7.1e-15) and b8b (6.9e-17). |
| C1 | reported | rl_zone and the DE-only residual load fall in the same decile in 81.35 % of 17,470 hours. |

## 2. A: B1 with national-scale load

k = 2.758435 = mean(EC Load) / mean(exog_1), calendar 2015, hourly inner join, 8,758 hours
(reference 2.7585 from 8,759 hours; |diff| 0.000065 is within the 0.01 tolerance; the one-hour
difference is the duplicated October DST hour, dropped keep='first' as everywhere else).

| Variant | MAE | % vs base | DM p (one-sided, vs base) | Holm, original family (7) | Holm, family + B1_scaled (8) |
|---|---|---|---|---|---|
| baseline | 6.2645 | | | | |
| B1 | 5.7811 | -7.72 | 4.96e-05 | 3.47e-04 | 3.47e-04 |
| B1_scaled | 5.7809 | -7.72 | 1.96e-05 | n/a | 1.57e-04 |

B1_scaled vs B1 directly: MAE difference -0.004 % (5.7809 vs 5.7811); two-sided DM p = 0.9973
(one-sided p that B1_scaled is better = 0.4986). DM test as 4-8: one-sided multivariate DM on
daily-averaged absolute errors (scripts/build_dashboard_data.py `dm_multivariate`).

Note A-i: B1_scaled and B1 share the same feature-column names and pool size, so the harness's
cache fingerprint is identical for both (`c5e646a1922e`). The b12a script therefore wrote its
predictions only to `reports/posthoc/b12a_pred_*.csv` and nothing to `data/ablation_cache`; a
later harness run must not reuse a cached B1 file for B1_scaled (the cache key includes the
variant name, so it does not, but the fingerprint alone would not distinguish them).

## 3. B: national load-forecast error

Area code: **10Y1001A1001A83F** (German country area). It returned data, so the DE-AT-LU
fallback was not used. 17,470 analysis hours (the b10 set).

e_load = ENTSO-E actual - ENTSO-E day-ahead forecast: MAE 2.914 GW, bias +2.799 GW.
e_re MAE 1.561 GW; e_rl = e_load - e_re MAE 2.658 GW; corr(e_re, e_load) = -0.051.

Within-bin variance share of the signed price error (1 - sum SSR / sum SST over the 10 bins):

| Model | ENTSO-E bins: e_re | e_load | both | e_rl | b10 bins: e_re | e_load | both | e_rl |
|---|---|---|---|---|---|---|---|---|
| Regime-aware | 0.0184 | 0.0095 | 0.0303 | 0.0153 | 0.0207 | 0.0016 | 0.0217 | 0.0109 |
| LEAR-LASSO | 0.0100 | 0.0040 | 0.0145 | 0.0077 | 0.0107 | 0.0034 | 0.0128 | 0.0069 |
| LightGBM | 0.0171 | 0.0087 | 0.0281 | 0.0151 | 0.0200 | 0.0017 | 0.0210 | 0.0100 |

Top and bottom bins (ENTSO-E bins), joint model eps = a + b1 e_re + b2 e_load, and eps = a + c e_rl;
EUR/MWh per GW, day-clustered SE in parentheses. Sign convention: eps = forecast - price, so an
unforecast load surplus (e_load > 0) should give b2 < 0, and e_rl should give c < 0.

| Bin | Model | b1 (e_re) | b2 (e_load) | c (e_rl) |
|---|---|---|---|---|
| 10 (top) | Regime-aware | +1.148 (0.451) | -0.709 (0.416) | -0.857 (0.370) |
| 10 | LEAR-LASSO | +0.836 (0.368) | -0.308 (0.368) | -0.485 (0.312) |
| 10 | LightGBM | +1.249 (0.569) | -0.834 (0.489) | -0.974 (0.445) |
| 1 (bottom) | Regime-aware | -0.940 (0.754) | -0.691 (0.377) | +0.226 (0.404) |
| 1 | LEAR-LASSO | -0.538 (0.446) | -0.261 (0.346) | +0.188 (0.243) |
| 1 | LightGBM | -1.030 (0.902) | -0.688 (0.423) | +0.277 (0.486) |

With the b10 bins the top-bin b2 is +0.08 / +0.14 / +0.18 (SE 0.35 / 0.31 / 0.41) and the bottom-bin
b2 is -0.04 / +0.40 / -0.03; full per-bin tables in `reports/posthoc/b12b_load_error_transfer.csv`.

Note B-i: the e_load bias (+2.80 GW) is almost as large as its MAE (2.91 GW). The ENTSO-E day-ahead
forecast for the country area runs systematically below actual load in 2015-2017, so most of e_load
is a level offset, not hour-to-hour forecast noise. B1's MAE gate passes only narrowly.

Note B-ii: Energy-Charts' German `Load` is the ENTSO-E actual series itself (max abs difference
4.5e-05 GW over the analysis hours). The B1 correlation gate (r = 1.0000) is therefore an identity,
not an independent cross-check.

## 4. C: price-zone residual load (DE + AT)

Data source: **Energy-Charts** `public_power`, country = at (it serves Austria for the whole
period, so the ENTSO-E fallback was not used). Luxembourg left out: about 1 % of the zone's load.
Austria has no offshore wind; its terms are Load, Wind onshore and Solar. The DE part
(load - wind - solar) equals Energy-Charts' DE `Residual load` to within 0.0001 GW. rl_zone is
missing on 2 of 17,472 test hours (the same 2 as DE-only). Mean rl_zone 49.68 GW vs DE 43.28 GW;
mean AT load 7.20 GW.

Decile overlap (C1): 81.35 % of hours in the same decile.

Slopes (EUR/MWh per GW), zone vs DE-only: bottom 2.50 vs 2.50; deciles 3-8 0.45-0.92 vs 0.45-0.81;
top 3.07 vs 3.39. r(regime-aware MAE, slope) across deciles: 0.97 vs 0.96.

MAE (EUR/MWh), zone vs DE-only:

| Model | Bottom decile | Deciles 3-8 | Top decile |
|---|---|---|---|
| Regime-aware | 7.21 vs 7.29 | 2.24-2.63 vs 2.21-2.67 | 7.14 vs 7.13 |
| LEAR-LASSO | 7.86 vs 8.06 | 2.68-3.12 vs 2.62-3.03 | 6.48 vs 6.44 |
| LightGBM | 8.02 vs 8.11 | 2.38-2.92 vs 2.38-2.95 | 8.70 vs 8.66 |

Segment DM tests (daily MAE over the decile's hours, HAC, Holm over the four two-sided tests):

| Hypothesis | Zone: days | Zone: p (one-sided) | Zone: Holm | DE-only: days | DE-only: p | DE-only: Holm |
|---|---|---|---|---|---|---|
| LEAR-LASSO better than LightGBM (top) | 215 | 0.0028 | 0.0222 | 226 | 0.0039 | 0.0316 |
| LEAR-LASSO better than LSTM (top) | 215 | 0.0279 | 0.1114 | 226 | 0.0243 | 0.0972 |
| LEAR-LASSO better than regime-aware (top) | 215 | 0.2680 | 0.5359 | 226 | 0.2320 | 0.4641 |
| LightGBM better than LEAR-LASSO (bottom) | 227 | 0.0056 | 0.0335 | 218 | 0.0061 | 0.0368 |

Both end-dependent rankings survive Holm on the zone column (top LEAR > LightGBM, bottom
LightGBM > LEAR), as on the DE-only column; LEAR over LSTM at the top still does not.

## 5. Snapshots and fetch commands

| Key | File | sha256 | Rows | Fetched (UTC) | Command |
|---|---|---|---|---|---|
| ec_public_power_at | data/raw/physical/ec_public_power_at.csv | cd9dd37dbd8ccf79201bdba7dab9e2b263dfba2a6c1f327a7178972ba6c08962 | 26,327 | 2026-11-05T03:54:50Z | `./.venv/Scripts/python.exe scripts/fetch_physical_snapshot.py --only energy_charts_at` |
| entsoe_load_de_2015_2017 | data/raw/live_v2/entsoe_load_de_2015_2017.csv | d00aea3a41039f18ada83f55366777f2b2b4a04a1a2cf06f7d8900dd36d66e17 | 26,304 | 2026-11-05T03:59:17Z | `./.venv/Scripts/python.exe scripts/fetch_entsoe_snapshot.py --only entsoe_load_de_2015_2017` |

Both provenance records were merged into the existing manifests; every previously pinned file was
verified byte-identical after the fetches.

## 6. Code touched (required by the pre-registration, outside the b12 outputs)

- `src/features/physical.py`: optional `scale: float = 1.0` on `residual_load_frame`, passed through
  `residual_load_gradient_block` only; the default skips the multiplication, so the existing path is
  unchanged (`tests/test_physical_features.py` and `tests/test_no_network_in_features.py` pass, 22 tests).
- `scripts/run_full_physical_ablation.py`: variant `B1_scaled` (k resolved at build time from the
  pinned snapshot by `national_load_scale_2015`; never 2.553).
- `scripts/fetch_physical_snapshot.py`: `--only energy_charts_at` (never in the default run; refuses
  to overwrite).
- `scripts/fetch_entsoe_snapshot.py`: key `entsoe_load_de_2015_2017` (country area first, DE-AT-LU only
  if empty, never mixed).
- New: `scripts/posthoc/b12a_b1_scaled.py`, `b12b_load_error_transfer.py`, `b12c_zone_merit_order.py`.

Outputs: `reports/posthoc/b12a_b1_scaled.csv`, `b12a_pred_{baseline,B1_ramp,B1_scaled}.csv`,
`b12b_load_error_transfer.csv`, `b12b_summary.csv`, `b12c_zone_deciles.csv`, `b12c_zone_segment_dm.csv`.

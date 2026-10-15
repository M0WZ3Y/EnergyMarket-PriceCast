# Live forecasting v2: ENTSO-E serving path + rolling recalibration

**Date:** 2026-10-15 · **Branch:** `live/entsoe-v2` · **Target tag:** `v2.0-live`
**Status:** design approved in conversation (approach A, "best accuracy"); spec awaiting review.

## 1. Why

The v1.1-ood stress test found every trained model worse than naive on live
2026 data (LightGBM rMAE 1.828). Three causes are now known. Only the last is
"the market changed".

| # | Defect | Evidence | Status before this work |
|---|---|---|---|
| D1 | **Timezone.** Live data reaches the models as UTC hours, but the models were trained on tz-naive Europe/Berlin hours. Day boundaries and every hour-of-day feature are shifted by 1 h (winter) or 2 h (summer). | Normalised load shape: the morning ramp crosses 1.00× mean at UTC h05 in the served data, against local h07 in the benchmark. `data/raw/live_ood_de.csv` starts `2025-12-31 23:00+00:00`. `clients.utc_seconds_to_local_naive` exists, but the OOD path never calls it. | **New finding, 2026-10-15** |
| D2 | **Definition.** Models were trained on Amprion control-area load and are served German national load (×2.553). | `logs/decisions.md` 2026-09-02: exog_1 overlap 0.0002. | Diagnosed, never fixed |
| D3 | **Drift.** The price level and the renewable share moved after 2016. | 2026-08-07 bias study: short windows win, so the level is drifting rather than shifted once. | Partly mitigated post hoc (bias correction) |

ENTSO-E (token verified working 2026-10-15) publishes the **Amprion
control-area day-ahead load forecast** (A65, `10YDE-RWENET---I`): October
2026 mean 19.4 GW, against a training mean of 21.5 GW. Feeding it fixes D2 at
the source, with no invented scale factor.

## 2. Goal and success criteria

The aim is the most accurate live day-ahead forecaster the sanctioned model
list can give, with each improvement attributed to a mechanism.

- A ladder table that separates D1, D2 and D3 on one fixed test window.
- Every selection (bias window, hyperparameters, ensemble weights, regime
  threshold, served model) is made on the **validation window only**.
- PriceCast serves the validation-selected best rung live.
- The frozen tags `v1.0-results`, `v1.1-ood`, `v1.2-*` and `v1.3-defense`,
  and every artifact they cover, stay byte-identical. v2 adds to them and
  replaces nothing.

## 3. Windows (fixed now, before any v2 number exists)

| Window | Dates (local) | Use |
|---|---|---|
| History | 2019-01-01 .. 2025-06-30 | Training only. Starts after the 2018-10-01 DE-LU split, so there's a single bidding zone. |
| **Validation** | 2025-07-01 .. 2025-12-31 | All selection: bias window, Optuna, ensemble weights, regime k, served-model choice |
| **Test** | 2026-01-01 .. 2026-09-30 | Scored once per rung. Never used for any choice. |
| Definition check | 2015-01-01 .. 2017-12-31 | V1 gate only (§5) |

## 4. Data: `EntsoeLoader`

New class in `src/data/loader.py`. It produces the shared schema (`price`,
`exog_1`, `exog_2`, hourly, tz-naive local), and its HTTP and token handling
come from `clients.EntsoeClient`.

| Column | ENTSO-E query | Domain |
|---|---|---|
| `price` | A44 day-ahead prices | DE-LU `10Y1001A1001A82H` (DE-AT-LU `10Y1001A1001A63L` before 2018-10-01) |
| `exog_1` | A65, processType A01 (day-ahead total load forecast) | **Amprion CA `10YDE-RWENET---I`** |
| `exog_2` | A69, processType A01, sum of B16 solar + B18 wind offshore + B19 wind onshore | DE-LU (or whichever pre-2018 domain V1 shows matches the benchmark) |

Processing rules:

- **Request chunking.** Requests cover at most one year.
- **Resolution.** PT15M and PT60M are both handled. Aggregation to hourly
  uses the existing completeness rule: an hour is the mean of its
  constituents only when all of them are present. Otherwise it is NaN, and
  nothing is filled.
- **Time.** UTC → Europe/Berlin → naive, through
  `utc_seconds_to_local_naive`. The DST-day convention is copied from what the
  benchmark actually does on the 23- and 25-hour days (to be determined
  empirically in V1 and pinned by a test), and is not assumed.
- **Token hygiene.** Every exception message passes through token
  redaction. On 2026-10-15 an unredacted `SSLError` printed the request URL
  with the token into a session transcript, so a test asserts that a raised
  network error never contains the token.

**Snapshot.** `scripts/fetch_entsoe_snapshot.py` fetches the history,
validation, test and definition-check windows once. It writes
`data/raw/entsoe/*.csv` and a `provenance.json` record containing sha256,
query parameters and fetch time, and both are committed. Evaluation reads
only the snapshot, and `tests/test_no_network_in_features.py` stays green.

**Energy-Charts arm.** For R0/R1a to cover the full test window, the
Energy-Charts as-served window is extended to 2026-09-30. It is fetched once
and snapshotted with the same discipline. The existing
`live_ood_de.csv` is not modified.

## 5. Gate V1: definition validation (blocking)

ENTSO-E 2015–2017 is compared with `data/raw/DE.csv` (epftoolbox):

- `exog_1` against Amprion A65 must show Pearson r ≥ 0.98, |mean ratio − 1| ≤ 5%,
  and a cross-correlation peak at lag 0 h (lag 0 also proves the time
  convention).
- `exog_2` must meet the same criteria, tried on DE-AT-LU, then DE; the
  domain that passes is recorded.
- `price`: A44 must equal the benchmark within 0.01 EUR/MWh on at least 99% of hours.

**If V1 fails, work stops and the result is reported.** Training on a
series that isn't the trained definition is exactly the error this work
exists to remove. The result goes into `logs/decisions.md` either way.

## 6. The ladder

All rungs are scored on the same test days with the existing
`src/evaluation/metrics.py` (MAE, RMSE, sMAPE, rMAE), and DM tests are run
between adjacent rungs. Each rung covers naive, SARIMAX, LEAR-LASSO,
LightGBM, LSTM, the static ensemble and the regime-aware ensemble.

| Rung | Models | Inputs | Isolates |
|---|---|---|---|
| R0 | frozen (`--fit`, benchmark-era) | Energy-Charts as served (UTC, national) | baseline (v1.1-ood protocol, extended window) |
| R1a | frozen | Energy-Charts converted to local time | D1 |
| R1b | frozen | ENTSO-E (Amprion, local time) | D2 |
| R2 | frozen | R1b + causal rolling bias correction (2026-08-07 method); window chosen from {3, 7, 14, 30, 60} on validation | D3, level only |
| R3 | **rolling recalibration**, frozen hyperparameters | ENTSO-E | D3, full |
| R4 | rolling recalibration, **re-tuned** LightGBM + LSTM (50 Optuna trials each) | ENTSO-E | tuning for the new regime |

The ensembles work as follows:

- **R0–R2** use the frozen v1.0 weights and the frozen threshold.
- **R3–R4** refit the static and regime-aware weights on that rung's
  validation predictions.
- **Regime threshold for R3–R4.** It is recomputed with the same
  validation-only k-rule (largest k in {3.0, 2.5, 2.0, 1.5} giving at least 20
  days per regime) on prices before the validation window. The 62.6989 value
  comes from a 2012–2015 price level and does not transfer.

Rolling recalibration (R3/R4) works like this:

- It keeps the existing per-model cadence from `configs/models.yaml`
  (LightGBM refits daily, SARIMAX and LSTM every 7 days) and the trailing
  1092-day calibration window.
- **LEAR-LASSO** additionally averages forecasts from calibration windows of
  364, 728, 1092 and 1456 days (amended 2026-10-15 before any result: Lago's
  56 and 84 are infeasible because LassoLarsIC rejects n_samples < 247
  features, per logs/decisions.md 2026-08-20). This is Lago et al.'s best-performing LEAR
  configuration, so it is the "best accuracy" choice within the sanctioned
  model.
- No new model is added.

R4 tuning:

- Optuna runs 50 trials with seed 42 per model.
- The objective is MAE on the validation window under the same rolling
  protocol, and the training data never extends past the validation origin.
- SARIMAX keeps its fixed order. LEAR keeps its per-recalibration AIC λ,
  exactly as in v1.

The **served model** is the rung × model (or ensemble) with the lowest
validation MAE. That choice is logged before the test results are read.

## 7. PriceCast live mode

- The source selector is ENTSO-E when `ENTSOE_API_TOKEN` is set.
- Without the token, the app shows the offline demo and an explicit "live
  mode needs ENTSO-E" note. Energy-Charts can't supply Amprion load, so
  serving the R3/R4 models from it would recreate D2.
- `scripts/refresh_live_model.py` refits the served model on the latest
  calibration window, writes `models/live/` (gitignored) and records its
  fit date.
- The app warns when the model is more than 7 days old.
- The UI reads its displayed metrics from the v2 ladder CSV. Nothing is
  hand-typed, per the 2026-08-05 rule.
- Live fetches go to a gitignored cache and never feed a reported number.

## 8. Leakage

- The target-day exogenous inputs are A65/A69 day-ahead forecasts,
  published before the 12:00 D-1 gate closure.
- Prices up to D-1 are known at the origin.
- The feature pipeline itself is unchanged.
- The rolling bias correction keeps its causality test.
- The `leakage-reviewer` agent reviews all new evaluation and tuning code
  before the tag.

## 9. Tests (offline, recorded XML fixtures with no token)

- XML parsing for A44, A65 and A69, including multi-Period documents and
  PT15M/PT60M.
- 15→60 aggregation completeness.
- DST 23-hour and 25-hour days match the benchmark convention.
- A network error message never contains the token.
- Snapshot sha256 verification.
- The V1 gate thresholds.
- Ladder causality (no rung uses test-window data for a choice).
- An R0 reproduction check: on the original 2026-01..06 window, R0 equals
  the frozen v1.1-ood numbers (if the reproduction diverges, the extended
  run is not trusted).

## 10. Outputs

- `data/raw/entsoe/` (snapshot + provenance)
- `data/processed/live_v2/<rung>/<model>.csv`
- `reports/tables/live_ladder.{csv,tex}`, with the test-window ladder and DM
  results
- A figure in `reports/figures/`, made through the export-results conventions
- A dated `logs/decisions.md` entry written before code, and a results entry
  written after
- Tag `v2.0-live`

## 11. Out of scope (separate follow-ups)

- **Thesis prose.** 4-7, 5-2, 5-4 and limitations get rewritten from the v2
  numbers once they exist. This is a separate writing task, committed
  locally and not pushed.
- **Deck and presenter script.**
- **A80/A61/A72** (outages, NTC, hydro) as new features. These would be new
  model inputs and are a separate decision.
- **The France rerun.**

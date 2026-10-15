# Live forecasting v2 (ENTSO-E + rolling recalibration) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Serve an accurate next-day (D+1) hourly and baseload price forecast for DE-LU from ENTSO-E inputs, with a measured ladder that attributes the gain to the timezone fix, the definition fix and recalibration.

**Architecture:**
- A new `src/data/entsoe.py` parses Transparency Platform XML into the shared hourly local-time schema.
- A pinned snapshot feeds every reported number, behind a blocking definition gate (V1).
- One ladder script produces per-rung long-format forecasts, selects on validation only, and then scores test.
- PriceCast and a CLI serve the selected model for tomorrow.

**Tech Stack:** Python 3.11 venv (`./.venv/Scripts/python.exe`), pandas, requests, epftoolbox LEAR, LightGBM, TensorFlow LSTM, statsmodels SARIMAX, Optuna, Streamlit, pytest.

Spec: `docs/superpowers/specs/2026-10-15-live-entsoe-recalibration-design.md`.

## Global Constraints

- Seed 42 everywhere. 50 Optuna trials per tuned model.
- Windows: history 2019-01-01..2025-06-30, validation 2025-07-01..2025-12-31, test 2026-01-01..2026-09-30 (local dates).
- Every selection reads validation frames only. Test frames are scored after `selection.json` is written.
- Frozen tags and their artifacts stay byte-identical. Never write to `data/processed/ood/`, `data/raw/live_ood_de.csv`, `reports/tables/ood_*` or `models/frozen/<existing>`.
- Feature code never touches the network (`tests/test_no_network_in_features.py`).
- The token is read from `ENTSOE_API_TOKEN` only. It never appears on a command line, and every network exception is re-raised redacted `from None`.
- Metrics: MAE, RMSE, sMAPE (zero-safe), rMAE (weekly naive), DM-HAC. No MAPE.
- Models: naive, SARIMAX, LEAR-LASSO, LightGBM, LSTM + static and regime-aware ensembles. No new model families.
- **Spec amendment (2026-10-15, before any results):** R3 LEAR averages windows {364, 728, 1092, 1456}. Lago's 56 and 84 are infeasible because `LassoLarsIC` rejects n_samples < n_features (247), as logged on 2026-08-20.
- Docs and thesis are committed locally and never pushed.
- Python is run as `./.venv/Scripts/python.exe`. In PowerShell, load the token per process with `$env:ENTSOE_API_TOKEN=[Environment]::GetEnvironmentVariable('ENTSOE_API_TOKEN','User')`.

## File structure

| File | Responsibility |
|---|---|
| `src/data/entsoe.py` (new) | XML parsing, UTC→local hourly with the benchmark DST convention, redaction, `EntsoeLoader.fetch_exog` |
| `src/evaluation/definition_gate.py` (new) | Series comparison statistics and the V1 pass rules |
| `src/evaluation/live_ladder.py` (new) | Rung helpers: frozen prediction, bias-window selection, regime k-rule, served-model selection, scoring |
| `scripts/fetch_entsoe_snapshot.py` (new) | Pins `data/raw/entsoe/*.csv` + `provenance.json`; extends the Energy-Charts as-served window into a new file |
| `scripts/check_entsoe_definitions.py` (new) | Runs gate V1 and writes `reports/tables/entsoe_definition_gate.csv` |
| `scripts/run_live_ladder.py` (new) | `frozen` (R0/R1a/R1b), `recal` (R3/R4 walk-forward), `score` (R2, ensembles, selection, test table) |
| `scripts/tune_live.py` (new) | R4 Optuna for LightGBM/LSTM on the v2 validation window |
| `scripts/refresh_live_model.py` (new) | Fits the served configuration on the latest window into `models/live/` |
| `scripts/forecast_tomorrow.py` (new) | CLI: fetches live ENTSO-E and prints D+1 hourly forecasts + baseload |
| `app/forecast_service.py`, `app/pricecast.py` (modify) | "live (ENTSO-E)" source + served-model loading + staleness |
| `tests/test_entsoe.py`, `tests/test_definition_gate.py`, `tests/test_live_ladder.py`, `tests/test_live_serving.py` (new) | Offline tests |

---

### Task 1: ENTSO-E parser, time conversion, redaction, loader

**Files:**
- Create: `src/data/entsoe.py`
- Test: `tests/test_entsoe.py`

**Interfaces:**
- Produces:
  - `parse_timeseries(xml: str) -> pd.DataFrame`, with columns `psr, res_minutes, timestamp` (UTC tz-aware) and `value`. It returns an empty frame on "No matching data".
  - `utc_to_local_hourly(long: pd.DataFrame, fill: str) -> pd.Series`, which returns a naive local hourly series.
  - `redact(text, token=None) -> str`.
  - `class EntsoeFetchError(RuntimeError)`.
  - `class EntsoeLoader(client=None)`, with `fetch_prices`, `fetch_load_forecast`, `fetch_wind_solar_forecast` and `fetch_exog(start, end) -> DataFrame[price, exog_1, exog_2]`.
  - Constants `DE_LU, DE_AT_LU, DE, AMPRION`.

- [ ] **Step 1: Write failing tests** (`tests/test_entsoe.py`). They use handwritten XML fixtures:
  - an A44-style PT15M document with an A03 curve and a skipped position;
  - an A69 document with two psrTypes;
  - an acknowledgement document carrying "No matching data found";
  - the DST spring and autumn days, built from synthetic UTC series;
  - redaction of a `requests.ConnectionError` whose message contains a token-shaped UUID, raised through a fake client.

- [ ] **Step 2: Run** `./.venv/Scripts/python.exe -m pytest tests/test_entsoe.py -q`. Expected: ImportError.
- [ ] **Step 3: Implement `src/data/entsoe.py`.** The rules are:
  - An hour is complete only when the durations of its observations sum to 60 minutes.
  - Times go UTC → Europe/Berlin → naive.
  - The autumn duplicate hour takes the mean of the two observations.
  - The spring nonexistent hour is filled `interpolate` (price, exog_2) or `ffill` (exog_1). This matches DE.csv on 2015-03-29: price 7.01 = mean(8.93, 5.08), load repeats 17011.
  - Other gaps stay NaN.
  - A03 curves forward-fill skipped positions up to the period end.
  - When TimeSeries overlap, the finest resolution wins, then the first document order.
  - Price domain: DE_AT_LU before 2018-10-01, DE_LU after.
  - Requests are chunked at ≤ 90 days and padded by one day on each side, then trimmed to the local dates.
- [ ] **Step 4: Run the tests.** Expected: all pass.
- [ ] **Step 5: Live smoke test.** Fetch 2026-10-10..2026-10-16 through `EntsoeLoader().fetch_exog`, using a script in the scratchpad and the token from the environment. Assert 24 rows per day and that the last day's price is present or NaN. Then commit `feat(entsoe): XML loader with local-time DST convention and redaction`.

### Task 2: Snapshot + Energy-Charts extension

**Files:** Create `scripts/fetch_entsoe_snapshot.py`. It writes `data/raw/entsoe/entsoe_de_2019_2026.csv`, `data/raw/entsoe/entsoe_check_2015_2017.csv` (check file columns: `price, exog_1, exog_2_DE_AT_LU, exog_2_DE_LU, exog_2_DE`), `data/raw/entsoe/provenance.json`, and `data/raw/live_ood_de_ext.csv` (Energy-Charts as served, 2026-06-20..2026-10-01, through `run_ood_stress.fetch_live(..., cache=<ext path>)`).

**Interfaces:**
- Produces: `ENTSOE_DIR = data/raw/entsoe`, keys `entsoe_de_2019_2026` and `entsoe_check_2015_2017`, written with `write_manifest(..., path=ENTSOE_DIR/'provenance.json')`. The record format is `ProvenanceRecord` with the 2026-10-15 fetch time, source "ENTSO-E Transparency Platform", and query parameters in `notes`.

- [ ] Step 1: Write the script. Each window is fetched to a temp file and then moved into place. The script refuses to overwrite an existing pinned file unless `--force` is passed.
- [ ] Step 2: Run it with the token loaded per process. Expect 24 rows per local day and report the NaN hours per column.
- [ ] Step 3: Verify with `verify_snapshot(key, manifest=load_manifest(ENTSOE_DIR/'provenance.json'))`, which needs the `SNAPSHOT_DIR` override (pass the directory as a parameter, added below). Commit the data + manifest + script.

Minimal provenance change: `verify_snapshot(key, manifest=None, snapshot_dir=SNAPSHOT_DIR)`. The default behaviour is unchanged.

### Task 3: Gate V1

**Files:** Create `src/evaluation/definition_gate.py`, `scripts/check_entsoe_definitions.py`, `tests/test_definition_gate.py`.

**Interfaces:**
- `compare(reference: pd.Series, candidate: pd.Series, max_lag: int = 3) -> dict` returns keys `n, r, ratio, best_lag, share_within_0_01`.
- `exog_passes(stats, r_min=0.98, ratio_tol=0.05) -> bool`.
- `price_passes(stats, share_min=0.99) -> bool`.

- [ ] Step 1: Write the tests:
  - a shifted series yields `best_lag` 2;
  - a ×2.5 series fails on ratio;
  - identical prices pass.
- [ ] Step 2: Implement. `best_lag` is the k maximising corr(reference, candidate.shift(k)).
- [ ] Step 3: Run the script against `data/raw/DE.csv` (2015-01-01..2017-12-31). It writes the CSV table and exits 1 if `exog_1` fails, no exog_2 domain passes, or price fails. It prints the chosen exog_2 domain.
- [ ] Step 4: **Blocking.** On failure, write a decisions entry and stop. On pass, record the domain in the decisions entry and commit.

### Task 4: Ladder R0/R1a/R1b (frozen models)

**Files:** Create `src/evaluation/live_ladder.py`, `scripts/run_live_ladder.py`, and `tests/test_live_ladder.py`.

**Interfaces:**
- `live_ladder.as_served_local(df_utc) -> DataFrame`: converts the Energy-Charts UTC frame with `utc_to_local_hourly` semantics, applied to an already-hourly frame.
- `live_ladder.long_frame(name, Y, preds) -> DataFrame[origin, hour, y_true, y_pred, model]`.
- `live_ladder.frozen_ensembles(members: dict) -> dict[str, DataFrame]`, which applies v1 weights and the v1 threshold.
- Output: `data/processed/live_v2/<RUNG>/<slug>.csv`, where `slug(name)` matches run_ood_stress naming.

Steps:
- [ ] Ensure the frozen naive and SARIMAX exist. Fit only the missing ones with exactly `fit_frozen`'s train window, and never touch existing files.
- [ ] R0 replays on the original cache + ext (UTC as served). The reproduction check: R0 on 2026-01-01..2026-06-30 days must match `data/processed/ood/<slug>.csv` y_pred within 1e-6 for the deterministic models (naive, LEAR, LightGBM, SARIMAX). If it doesn't, stop.
- [ ] R1a is the same as R0 but on `as_served_local`. R1b runs frozen models on the ENTSO-E snapshot over validation + test origins.
- [ ] Commit.

### Task 5: R3 rolling recalibration (frozen hyperparameters)

`scripts/run_live_ladder.py recal --rung R3 --model <name>` reuses `scripts/run_full_baselines.run_one`. It passes `out_dir=data/processed/live_v2/R3`, `first_origin=2025-07-01` and `last_origin=2026-09-30`, with X and Y built from the ENTSO-E snapshot. Resumable.
- LEAR: windows {364, 728, 1092, 1456}. Each is set in BOTH the evaluation config and the model config (the `run_lear_windows._window_cfg` pattern) and written to `R3/lear_w{w}.csv`. `combine-lear` takes the arithmetic mean into `R3/lear_lasso.csv` over the common origins.
- Each model runs in the background, and progress is checked from file row counts.
- [ ] Commit the outputs when complete.

### Task 6: R4 tuning + rerun

`scripts/tune_live.py --model lightgbm|lstm` follows the `tune_lightgbm.py` / `tune_lstm.py` protocol:
- one static fit on the 1092 days ending 2025-06-30, scored on validation 2025-07-01..2025-12-31 (MAE);
- 50 TPE trials, seed 42;
- `assert_validation_before_test`.

It writes `configs/tuned/live/{lightgbm,lstm}_params.yaml` and `data/processed/tuning/live_{model}_trials.csv`. R4 then runs `recal --rung R4 --model LightGBM|LSTM` with `tuned_params_file` pointed at the live file. The other R4 members are R3's (SARIMAX/LEAR/naive have no Optuna step), copied by reference in `score`.
- [ ] Commit.

### Task 7: Score — R2, ensembles, selection, test table

`scripts/run_live_ladder.py score`:
1. **R2:** for each R1b frame, `select_bias_window(val_frame, [3,7,14,30,60])` picks the window by validation MAE (using `run_ood_recalibration.recalibrate`, cold start `expanding`). That window is then applied over validation + test.
2. **R3/R4 ensembles:**
   - weights come from `fit_weights` on the validation slice of that rung's members;
   - the threshold comes from `regime_threshold(prices ≤ 2025-06-30, val labels)` using the k-rule {3.0, 2.5, 2.0, 1.5}, ≥ 20 days per regime, mean + k·std;
   - `combine_regime_aware` builds the regime-aware ensemble.
3. **Selection:** `select_served(validation MAE per (rung, model) over R1b, R2, R3, R4)` writes `data/processed/live_v2/selection.json` with all validation scores, BEFORE any test metric is computed. A test asserts that `score` computes selection from validation-only frames.
4. **Test table:** all rungs × models on test days common to all rungs → `reports/tables/live_ladder.{csv,tex}`, plus DM-HAC between adjacent rungs per model → `reports/tables/live_ladder_dm.csv`.
- [ ] Leakage-reviewer agent pass on `src/evaluation/live_ladder.py`, `scripts/run_live_ladder.py` and `scripts/tune_live.py`.
- [ ] Commit, then add a decisions results entry.

### Task 8: Serving — tomorrow's forecast

- `scripts/refresh_live_model.py` reads `selection.json`. It fetches ENTSO-E history live, from the configured window ending today, into a gitignored `data/live_cache/`. Then it fits every member the served configuration needs on the trailing window that ends at the last complete day, and writes `models/live/<member>/`, `models/live/served.json` (rung, members, windows, weights, threshold, fit date, data end).
- `app/forecast_service.py`:
  - `load_served(path=models/live)` returns a `ServedModel` with `.predict_day(df, target_day) -> pd.Series`;
  - `fetch_live_window_entsoe(start, end)`;
  - `served_staleness_days()`.
- `scripts/forecast_tomorrow.py` fetches through tomorrow and prints 24 hourly EUR/MWh values and the baseload mean. It exits 2 with a clear message if tomorrow's A65/A69 aren't published yet.
- PriceCast gets a `live_entsoe` radio option, offered when the token is set and `models/live/served.json` exists. It shows a staleness warning after 7 days, and its caption reads its metrics from `live_ladder.csv`.
- [ ] Tests (`tests/test_live_serving.py`):
  - the served-ensemble combine equals a manual weighted sum;
  - the price placeholder does not change the output (-500 vs 5000);
  - the staleness check works.
- [ ] Run the end-to-end `forecast_tomorrow.py`, then commit.

### Task 9: Close-out

- [ ] Run the full `pytest -q`. The suite must be green, including `test_no_network_in_features`.
- [ ] Decisions entry with the ladder results. Tag `v2.0-live`, locally only.
- [ ] Update CHECKLIST.md: thesis prose (4-7, 5-2, 5-4, limitations) from v2 numbers is the next writing item.

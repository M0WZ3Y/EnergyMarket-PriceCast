# Headroom levers implementation plan (v2 live, part 2)

**Goal:** Pursue only the levers the headroom tests (2026-10-15 f) showed are NOT exhausted: model combination, and new or better input information. The plan does not pursue single-model tuning, residual post-correction, or bias correction beyond R2.

**Evidence (test window, R3, 273 days):**
- **Single models.** The six single models fall within 0.39 EUR/MWh of each other (14.41–14.80).
- **Combination.** A plain average reaches 13.35 (−7%); the hindsight per-day oracle reaches 11.08.
- **Residuals.** A residual model trained on validation made test accuracy worse (+11%; r = 0.095).
- **Conclusion:** the remaining error is information-limited.

## Global constraints (unchanged)

- **Windows.** Validation 2025-07-01..2025-12-31; test 2026-01-01..2026-09-30.
- **Selection.** Selection uses validation only, and test is scored after `selection.json` is written.
- **Pinned data.** Every new series is pinned in `data/raw/live_v2/` with sha256 provenance.
- **Models.** No new model families; seed 42.
- **Ex-ante rule.** Ex-ante variants must not contain any feature derived from D+1 wind/solar. That covers `exog_2_D0_*` and also `resload_D0_*`, and a test enforces it.
- **Decision log.** Each step is logged in logs/decisions.md before code.

## Task 1: Combination (no new data)

- Add **`Ensemble (mean)`**, the equal-weight average of the R3/R4 members. It has zero parameters, so it cannot overfit, and it is the 13.35 result above.
- Make the combined four-window LEAR a member, replacing a single window.
- The candidates for selection are mean, static and regime-aware, per rung and variant.

## Task 2: Extra ENTSO-E snapshot (network-bound; runs while the CPU is busy)

The key is `entsoe_extra_2019_2026`, covering local dates 2019-01-01..2026-09-30. Columns:

| column | query | use |
|---|---|---|
| `load_fc_national` | A65 processType A01, DE-LU | R5 input (a forecast, so legal at the origin) |
| `load_act_amprion` | A65 processType A16, Amprion CA | test D only |
| `load_act_national` | A65 processType A16, DE-LU | test D only |
| `ws_act` | A75 processType A16, DE-LU, B16+B18+B19 | test D only |

Actuals are realized values. **They never enter a served or selected model.** The D rung is excluded from selection by code (the selection candidate lists are explicit).

## Task 3: Test D, the perfect-input ceiling (diagnostic)

Rung `D` reruns LEAR (four windows, R3 protocol). Every `exog_1` and `exog_2` value is replaced with the realized value: load act Amprion and ws act. The result bounds what better load and renewables inputs can ever buy.

| Outcome | Read |
|---|---|
| `D` MAE ≥ ~12.5 | input-quality work has little value; stop at Task 4 |
| `D` MAE ≤ ~10 | inputs are the main lever; Tasks 4–5 are worth it |

## Task 4: R5, national load + residual load (shadow) and R5x (ex-ante)

- `exog_1` becomes `load_fc_national`, and `physical_blocks.residual_load_block` is switched on for this rung only.
- R5x drops `exog_2_D0_*` and `resload_D0_*`.
- Models: LEAR (four windows), LSTM, SARIMAX and LightGBM, with the R3 protocol and frozen hyperparameters.
- R5 and R5x join the shadow and ex-ante candidate sets respectively.

## Task 5: Earlier renewables (ex-ante gap 21.6 vs 14.4); measurement first

1. Measure the publication time of every keyless D+1 wind/solar source over several days (the existing poller approach).
2. Proceed only if some source is published before ~11:00 D-1. A new source needs the author's written approval (data rule), plus a backfillable history for training.

## Task 6: Outages (A80) + lagged neighbour prices; only if D shows input headroom

- A80 needs paged queries because of the 200-instance cap.
- Neighbour prices are used lagged (D-1) only.

## Order

1. Task 2 starts now (network only).
2. Task 1 is written now and runs in `score` when R3 completes.
3. Task 3 follows when Task 2 lands (LEAR, ~1 h CPU).
4. Task 4 follows after the overnight LightGBM frees the CPU.
5. Tasks 5 and 6 are decided by D's result.

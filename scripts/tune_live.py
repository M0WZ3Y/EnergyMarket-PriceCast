"""R4 Optuna re-tuning for the v2 era — scripts/tune_live.py

Same protocol and search spaces as scripts/tune_lightgbm.py / tune_lstm.py
(imported, not copied): one static fit per trial on the 1092 days ending
2025-06-30, scored by MAE on validation 2025-07-01 .. 2025-12-31; 50 TPE
trials seeded 42; SQLite-resumable. The test window (2026) is asserted
untouched. Only the inputs differ: the pinned ENTSO-E snapshot.

Outputs configs/tuned/live/{lightgbm,lstm}_params.yaml and
data/processed/tuning/live_{model}_trials.csv. The v1 tuned files are not
touched.

    ./.venv/Scripts/python.exe scripts/tune_live.py --model lightgbm|lstm
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts.run_live_ladder import load_entsoe  # noqa: E402
from src.evaluation import live_ladder as LL  # noqa: E402
from src.evaluation.walk_forward import assert_validation_before_test, load_evaluation_config  # noqa: E402
from src.features.pipeline import build_features  # noqa: E402

TUNED_DIR = REPO_ROOT / "configs" / "tuned" / "live"
TUNING_DIR = REPO_ROOT / "data" / "processed" / "tuning"


def _windows(X: pd.DataFrame, eval_cfg: dict):
    days = X.index
    val_days = days[(days >= LL.VAL_START) & (days <= LL.VAL_END)]
    test_days = days[(days >= LL.TEST_START) & (days <= LL.TEST_END)]
    assert_validation_before_test(val_days, test_days)
    window = eval_cfg["walk_forward"]["calibration_window_days"]
    fit_window = days[days < LL.VAL_START][-window:]
    assert fit_window.max() <= LL.HISTORY_END
    return fit_window, val_days


def objective_lightgbm(X_fit, Y_fit, X_val, Y_val):
    import lightgbm as lgb

    from scripts.tune_lightgbm import search_space
    from src.models.base import HOURS
    from src.models.lgbm import FORCED_PARAMS

    def objective(trial):
        params = {**search_space(trial), **FORCED_PARAMS}
        t0 = time.monotonic()
        errs = []
        for hour in HOURS:
            m = lgb.LGBMRegressor(**params).fit(X_fit.values, Y_fit[f"y_{hour}"].values)
            errs.append(np.abs(Y_val[f"y_{hour}"].values - m.predict(X_val.values)))
        mae = float(np.mean(errs))
        print(f"trial {trial.number:2d}: MAE={mae:.4f} ({time.monotonic() - t0:.0f}s)", flush=True)
        return mae

    return objective, lambda best: {"objective": "regression_l1", **best}


def objective_lstm(X_fit, Y_fit, X_val, Y_val):
    from scripts.tune_lstm import search_space
    from src.models import LSTMModel

    def objective(trial):
        t0 = time.monotonic()
        model = LSTMModel(dict(**search_space(trial), refit_every_n_days=10**6, tuned_params_file=None)).fit(X_fit, Y_fit)
        seq_scaler, static_scaler, y_scaler = model._scalers
        seq, static = model._split(X_val)
        n = len(X_val)
        seq_s = seq_scaler.transform(seq.reshape(n, -1)).reshape(seq.shape)
        pred = y_scaler.inverse_transform(model._net.predict([seq_s, static_scaler.transform(static)], verbose=0))
        mae = float(np.mean(np.abs(Y_val.to_numpy() - pred)))
        print(f"trial {trial.number:2d}: MAE={mae:.4f} ({time.monotonic() - t0:.0f}s)", flush=True)
        return mae

    return objective, lambda best: dict(best)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["lightgbm", "lstm"], required=True)
    args = ap.parse_args()

    eval_cfg = load_evaluation_config()
    X, Y = build_features(load_entsoe())
    fit_window, val_days = _windows(X, eval_cfg)
    print(f"fit {fit_window.min().date()} -> {fit_window.max().date()} ({len(fit_window)} d); "
          f"validation {val_days.min().date()} -> {val_days.max().date()} ({len(val_days)} d); "
          f"test from {LL.TEST_START.date()} untouched", flush=True)

    make = {"lightgbm": objective_lightgbm, "lstm": objective_lstm}[args.model]
    objective, to_params = make(X.loc[fit_window], Y.loc[fit_window], X.loc[val_days], Y.loc[val_days])

    TUNING_DIR.mkdir(parents=True, exist_ok=True)
    db = TUNING_DIR / f"live_{args.model}_study.db"
    study = optuna.create_study(
        direction="minimize", sampler=optuna.samplers.TPESampler(seed=eval_cfg["random_seed"]),
        storage=f"sqlite:///{db.as_posix()}", study_name=f"{args.model}_hourly_live_v2", load_if_exists=True,
    )
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    done = len([t for t in study.trials if t.state.is_finished()])
    remaining = max(0, eval_cfg["optuna"]["n_trials"] - done)
    print(f"{done} finished trials in storage, {remaining} to run", flush=True)
    from src.runtime import keep_awake

    with keep_awake():
        study.optimize(objective, n_trials=remaining)

    study.trials_dataframe().to_csv(TUNING_DIR / f"live_{args.model}_trials.csv", index=False)
    TUNED_DIR.mkdir(parents=True, exist_ok=True)
    out = TUNED_DIR / f"{args.model}_params.yaml"
    with open(out, "w") as f:
        yaml.safe_dump(dict(
            params=to_params(study.best_params), validation_mae=round(study.best_value, 4),
            n_trials=len(study.trials),
            validation_window=f"{val_days.min().date()} -> {val_days.max().date()}",
            fit_window=f"{fit_window.min().date()} -> {fit_window.max().date()}",
            sampler_seed=eval_cfg["random_seed"], data="data/raw/live_v2/entsoe_de_2019_2026_sdac.csv",
        ), f, sort_keys=False)
    print(f"best MAE={study.best_value:.4f} -> {out}", flush=True)


if __name__ == "__main__":
    main()

"""B1 (post-hoc, v1.2-posthoc): OOD re-score with the load input rescaled.

Examiner-prep brief, Phase B1. Question: how much of the out-of-distribution
degradation in Table 5-1 disappears when the served load forecast (exog_1)
is put back on the training definition, i.e. divided by the live/train mean
ratio already reported in reports/tables/feature_support.csv (2.553)?

Nothing is refitted. The frozen models in models/frozen/ (the exact ones
behind Table 5-1, v1.1-ood) are loaded and asked to predict the same 173
live days from the committed live cache; only exog_1 differs between arms.
Model construction, ensemble weights, regime threshold and metrics are taken
from scripts/run_ood_stress.py itself (imported, not copied), so the two arms
differ in the input and nothing else.

Arms (all on the same days and hours):
  raw           the input exactly as served; must reproduce ood_summary.csv
  exog1         exog_1 / 2.553                                  (the brief)
  exog1+exog2   exog_1 / 2.553 and exog_2 / its own live/train
                mean ratio (2.715). NOT requested by the brief; included
                because feature_support.csv shows exog_2 has the same
                definition mismatch. Reported separately, never mixed.

Each arm is also scored after the 7-day causal rolling bias correction of
Table 5-2 (scripts/run_ood_recalibration.py, imported), on its common days.

Writes only to reports/posthoc/. Frozen files are read, never written.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
OUT = REPO_ROOT / "reports" / "posthoc"


def _load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ood = _load_script("run_ood_stress")
recal = _load_script("run_ood_recalibration")

from src.evaluation.ensemble import (  # noqa: E402
    combine_forecasts, combine_regime_aware, fit_weights, regime_labels,
)
from src.evaluation.results import load_long_frame  # noqa: E402
from src.evaluation.walk_forward import load_evaluation_config  # noqa: E402
from src.features.pipeline import build_features  # noqa: E402
from src.models import load_models_config  # noqa: E402

ORDER = ["naive", "SARIMAX", "LEAR-LASSO", "LightGBM", "LSTM",
         "Ensemble (static)", "Ensemble (regime-aware)"]


def score_arm(live: pd.DataFrame, models: dict, weights: tuple) -> dict[str, pd.DataFrame]:
    X, Y = build_features(live)
    frames = {}
    for name, model in models.items():
        preds = pd.concat([model.predict(X.loc[[day]]) for day in Y.index])
        frames[name] = ood._long(name, Y.index, Y, preds)
        print(f"    {name}", flush=True)
    w_static, w_regime, threshold = weights
    members = {m: frames[m] for m in ood.MEMBERS}
    frames["Ensemble (static)"] = combine_forecasts(members, w_static, name="Ensemble (static)")
    frames["Ensemble (regime-aware)"] = combine_regime_aware(
        members, w_regime, threshold=threshold, name="Ensemble (regime-aware)")
    return frames


def main() -> None:
    support = pd.read_csv(REPO_ROOT / "reports" / "tables" / "feature_support.csv", index_col=0)
    k1 = float(support.loc["exog_1", "live_over_train_mean"])
    k2 = float(support.loc["exog_2", "live_over_train_mean"])
    print(f"factors from feature_support.csv: exog_1 {k1:.4f}, exog_2 {k2:.4f}")

    live = pd.read_csv(ood.LIVE_CACHE, index_col=0, parse_dates=True)
    models = {}
    for name, model in ood._build_models(load_models_config()).items():
        models[name] = model.load(ood.FROZEN_DIR / name.lower().replace("-", "_"))

    val = {m: load_long_frame(ood.VAL_DIR / f) for m, f in ood.VAL_FILES.items()}
    w_static = fit_weights(val)
    threshold = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    val_labels = regime_labels(val["LightGBM"], threshold=threshold)
    w_regime = {
        reg: fit_weights({m: f[f["origin"].isin(
            [o for o, lab in val_labels.items() if lab == reg])] for m, f in val.items()})
        for reg in ("calm", "stressed")
    }
    weights = (w_static, w_regime, threshold)

    arms = {
        "raw": live,
        "exog1": live.assign(exog_1=live["exog_1"] / k1),
        "exog1+exog2": live.assign(exog_1=live["exog_1"] / k1, exog_2=live["exog_2"] / k2),
    }
    bench = ood._benchmark_reference()
    frozen = pd.read_csv(REPO_ROOT / "data" / "processed" / "ood" / "ood_summary.csv", index_col=0)

    rows, recal_rows = [], []
    for arm, frame in arms.items():
        print(f"arm {arm}", flush=True)
        frames = score_arm(frame, models, weights)
        n_days = frames["naive"]["origin"].nunique()
        for m in ORDER:
            f = frames[m]
            rows.append({"arm": arm, "model": m, "days": n_days,
                         "hours": len(f), **ood._metrics(f),
                         # mean signed forecast bias, prediction minus realized:
                         # negative = the model under-predicts the price level
                         "mean_bias": float((f["y_pred"] - f["y_true"]).mean()),
                         "mean_pred": float(f["y_pred"].mean()),
                         "mean_true": float(f["y_true"].mean())})
            one = recal.compare_one(frames[m], window=7, cold_start="exclude")
            fixed = one.pop("_frame")
            recal_rows.append({"arm": arm, "model": m, **one,
                               "RMSE recal": recal.metrics(fixed)["RMSE"]})

    table = pd.DataFrame(rows)
    rtable = pd.DataFrame(recal_rows)

    # Reproduction check: the raw arm must equal the frozen Table 5-1 numbers.
    # Tolerance 1e-6: the two frozen tables themselves differ by ~3e-10 on
    # LSTM rMAE (float32 network); anything larger is a real mismatch.
    raw = table[table["arm"] == "raw"].set_index("model")
    worst = 0.0
    for m in ORDER:
        for c in ("MAE", "RMSE", "rMAE"):
            diff = abs(raw.loc[m, c] - frozen.loc[m, c])
            worst = max(worst, diff)
            if diff > 1e-6:
                raise SystemExit(f"raw arm does not reproduce ood_summary.csv: {m} {c} "
                                 f"{raw.loc[m, c]} vs {frozen.loc[m, c]}")
    print(f"raw arm reproduces data/processed/ood/ood_summary.csv; max |diff| {worst:.2e}")
    rraw = rtable[rtable["arm"] == "raw"].set_index("model")
    t52 = pd.read_csv(REPO_ROOT / "reports" / "tables" / "ood_recalibration.csv")
    t52 = t52[t52["window"] == 7].set_index("model")
    worst = max(abs(rraw.loc[m, c] - t52.loc[m, c]) for m in ORDER
                for c in ("MAE raw", "MAE recal", "rMAE raw", "rMAE recal"))
    if worst > 1e-6:
        raise SystemExit(f"raw recalibrated arm does not reproduce Table 5-2 (max diff {worst})")
    print(f"raw recalibrated arm reproduces reports/tables/ood_recalibration.csv; max |diff| {worst:.2e}")

    # Share of the excess error recovered: (MAE_raw - MAE_arm) / (MAE_raw - MAE_benchmark).
    table["MAE_benchmark"] = table["model"].map(bench["MAE"])
    raw_mae = table["model"].map(raw["MAE"])
    table["share_of_excess_recovered"] = (raw_mae - table["MAE"]) / (raw_mae - table["MAE_benchmark"])
    table.loc[table["arm"] == "raw", "share_of_excess_recovered"] = 0.0

    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "b1_ood_rescore.csv", index=False)
    rtable.to_csv(OUT / "b1_ood_rescore_recalibrated.csv", index=False)
    pd.set_option("display.width", 200)
    print(table.round(4).to_string(index=False))
    print(rtable.round(4).to_string(index=False))


if __name__ == "__main__":
    main()

"""B8f (post-hoc, PE integration 2026-10-30): per-regime ensemble weights, recovered.

3-8 states that the stressed weight set moves weight toward LEAR-LASSO and
section 4-9 reads that shift physically. No frozen table carries the
per-regime weight vectors (Table 3-8's values were typed), so this script
recovers them from the frozen forecasts themselves: on the days labelled calm
(stressed) by the previous-day rule, the regime-aware forecast is an exact
convex combination of the four member forecasts; least squares over all
hours of those days returns the weights.

GATES (abort on failure): each regime's fit reproduces ensemble_regime.csv
with max |residual| < 1e-9 EUR/MWh; each weight vector is non-negative and
sums to one within 1e-9; the label split is 651 calm / 77 stressed test days
(dm_regime_split.csv). Labels come from src.evaluation.ensemble.regime_labels
with the threshold in configs/evaluation.yaml, as in run_dm_ensembles.py.

Reads frozen forecasts only. Writes reports/posthoc/b8f_regime_weights.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.ensemble import regime_labels  # noqa: E402
from src.evaluation.results import load_long_frame  # noqa: E402
from src.evaluation.walk_forward import load_evaluation_config  # noqa: E402

BASE = REPO_ROOT / "data" / "processed" / "baselines"
SPLIT = REPO_ROOT / "reports" / "tables" / "dm_regime_split.csv"
OUT = REPO_ROOT / "reports" / "posthoc"
MEMBERS = {"SARIMAX": "sarimax.csv", "LEAR-LASSO": "lear_lasso.csv", "LightGBM": "lightgbm.csv", "LSTM": "lstm.csv"}


def main() -> None:
    reg = load_long_frame(BASE / "ensemble_regime.csv").sort_values(["origin", "hour"]).reset_index(drop=True)
    X = np.column_stack([
        load_long_frame(BASE / f).sort_values(["origin", "hour"]).reset_index(drop=True)
        .pipe(lambda d: (assert_keys(d, reg), d["y_pred"].to_numpy())[1])
        for f in MEMBERS.values()
    ])
    threshold = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    labels = regime_labels(reg, threshold=threshold)
    lab = reg["origin"].map(labels).to_numpy()

    split = pd.read_csv(SPLIT).set_index("subset")
    days = pd.Series(labels).value_counts()
    if days.get("calm") != split.loc["calm", "days"] or days.get("stressed") != split.loc["stressed", "days"]:
        raise SystemExit(f"GATE FAIL: label split {dict(days)} vs dm_regime_split.csv")

    rows = []
    for regime in ("calm", "stressed"):
        m = lab == regime
        w, *_ = np.linalg.lstsq(X[m], reg.loc[m, "y_pred"].to_numpy(), rcond=None)
        resid = float(np.abs(X[m] @ w - reg.loc[m, "y_pred"].to_numpy()).max())
        if resid >= 1e-9 or (w < -1e-9).any() or abs(w.sum() - 1) > 1e-9:
            raise SystemExit(f"GATE FAIL ({regime}): max residual {resid}, weights {w}, sum {w.sum()}")
        print(f"GATE ok ({regime}): exact convex decomposition, max |residual| = {resid:.2e}, sum = {w.sum():.12f}")
        rows += [{"regime": regime, "member": k, "weight": float(v), "max_abs_residual": resid,
                  "days": int(days[regime])} for k, v in zip(MEMBERS, w)]
    table = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "b8f_regime_weights.csv", index=False)
    print(table.pivot(index="member", columns="regime", values="weight").round(3).to_string())


def assert_keys(member: pd.DataFrame, reg: pd.DataFrame) -> None:
    assert member["origin"].equals(reg["origin"]) and member["hour"].equals(reg["hour"])


if __name__ == "__main__":
    main()

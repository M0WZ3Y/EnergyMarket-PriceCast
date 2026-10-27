"""B7 (post-hoc, audit 2026-10-27, item M1): the epftoolbox-standard naive.

The project's naive (src/models/naive.py, rule "lago_dow") sends Monday to
D-3, the previous Friday. The reference implementation,
epftoolbox.evaluation.naive_forecast with m=None, sends Monday to D-7
(Tue-Fri D-1, Sat/Sun D-7). The thesis called the project rule "the reference
definition"; this script measures what the standard rule would have scored
on the same 728 test origins, so the prose can say how the two differ.

Both rules are parameter-free column selections over realized prices, so
building them from the pinned raw file is not a rerun of any model.

GATE: the project rule rebuilt from data/raw/DE.csv must equal the frozen
data/processed/baselines/naive.csv forecast exactly and reproduce its
results_canonical.csv row (MAE 7.7501, rMAE 0.8491). Abort otherwise.

rMAE uses the project convention, rmae(real, pred, m="W") on an hourly frame
(as scripts/export_tables.py::_hourly_metrics), so the denominator is the
weekly naive, unaffected by either rule.

Reads frozen inputs only. Writes reports/posthoc/b7_naive_standard.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from epftoolbox.evaluation._ancillary_functions import naive_forecast

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.metrics import mae, rmae  # noqa: E402

RAW = REPO_ROOT / "data" / "raw" / "DE.csv"
NAIVE = REPO_ROOT / "data" / "processed" / "baselines" / "naive.csv"
CANON = REPO_ROOT / "reports" / "tables" / "results_canonical.csv"
OUT = REPO_ROOT / "reports" / "posthoc"

# day-of-week (Monday=0) -> lag in days
RULES = {
    "project (Mon D-3)": {0: 3, 1: 1, 2: 1, 3: 1, 4: 1, 5: 7, 6: 7},
    "epftoolbox standard (Mon D-7)": {0: 7, 1: 1, 2: 1, 3: 1, 4: 1, 5: 7, 6: 7},
}


def build(price: pd.Series, origins: pd.DatetimeIndex, lags: dict) -> pd.DataFrame:
    rows = []
    for d in origins:
        src = d - pd.Timedelta(days=lags[d.dayofweek])
        true = price.loc[d: d + pd.Timedelta(hours=23)].to_numpy()
        pred = price.loc[src: src + pd.Timedelta(hours=23)].to_numpy()
        assert len(true) == 24 and len(pred) == 24, d
        rows.append(pd.DataFrame({"origin": d, "hour": range(24), "y_true": true, "y_pred": pred}))
    return pd.concat(rows, ignore_index=True)


def metrics(frame: pd.DataFrame) -> dict:
    ts = pd.DatetimeIndex(frame["origin"] + pd.to_timedelta(frame["hour"], unit="h"))
    real = pd.Series(frame["y_true"].values, index=ts).sort_index().to_frame("price")
    pred = pd.Series(frame["y_pred"].values, index=ts).sort_index().to_frame("price")
    return {"MAE": float(mae(real.values, pred.values)), "rMAE": float(rmae(real, pred, m="W"))}


def main() -> None:
    raw = pd.read_csv(RAW, index_col=0, parse_dates=True)
    price = raw.iloc[:, 0].astype(float)
    frozen = pd.read_csv(NAIVE, parse_dates=["origin"])
    origins = pd.DatetimeIndex(sorted(frozen["origin"].unique()))
    assert len(origins) == 728, len(origins)

    canon = pd.read_csv(CANON)
    row = canon[(canon["model"] == "naive") & (canon["target"] == "hourly")].iloc[0]

    out = []
    for name, lags in RULES.items():
        f = build(price, origins, lags)
        m = metrics(f)
        if name.startswith("project"):
            merged = f.merge(frozen, on=["origin", "hour"], suffixes=("", "_frozen"))
            assert len(merged) == len(frozen) == 728 * 24
            d_pred = float(np.abs(merged["y_pred"] - merged["y_pred_frozen"]).max())
            d_true = float(np.abs(merged["y_true"] - merged["y_true_frozen"]).max())
            if d_pred > 1e-9 or d_true > 1e-9:
                raise SystemExit(f"GATE FAIL: rebuilt naive differs from naive.csv (pred {d_pred}, true {d_true})")
            if round(m["MAE"], 4) != 7.7501 or round(m["rMAE"], 4) != 0.8491:
                raise SystemExit(f"GATE FAIL: project naive MAE {m['MAE']} rMAE {m['rMAE']}")
            if abs(m["MAE"] - row["MAE"]) > 1e-9 or abs(m["rMAE"] - row["rMAE"]) > 1e-9:
                raise SystemExit("GATE FAIL: project naive does not match results_canonical.csv")
            print(f"GATE ok: rebuilt project naive == naive.csv (max diff {d_pred}); "
                  f"MAE {m['MAE']:.4f}, rMAE {m['rMAE']:.4f} == results_canonical.csv")
        else:
            ref = naive_forecast(price.to_frame("Price"), m=None)
            ts = f["origin"] + pd.to_timedelta(f["hour"], unit="h")
            d_ref = float(np.abs(f["y_pred"].values - ref.loc[ts, "Price"].astype(float).values).max())
            if d_ref > 1e-9:
                raise SystemExit(f"GATE FAIL: standard rule differs from epftoolbox naive_forecast ({d_ref})")
            print(f"GATE ok: standard rule == epftoolbox naive_forecast(m=None) (max diff {d_ref})")
        out.append({"rule": name, "monday_lag_days": lags[0], "days": len(origins), **m})

    table = pd.DataFrame(out)
    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "b7_naive_standard.csv", index=False)
    print(table.round(4).to_string(index=False))


if __name__ == "__main__":
    main()

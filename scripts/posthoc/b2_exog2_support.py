"""B2 (post-hoc, v1.2-posthoc): is exog_2 (renewable forecast) also out of support?

Examiner-prep brief, Phase B2. Same two measures as
scripts/run_feature_support.py (imported, not copied): histogram overlap of the
live vs training distribution, and the share of live values outside the
training range, here split into above-max and below-min. exog_1 is reported
alongside as the reference row.

Two training references, reported separately:
  benchmark_train   the BenchmarkLoader train split, exactly as
                    run_feature_support.py uses it; must reproduce the frozen
                    reports/tables/feature_support.csv.
  frozen_window     the 1092 days the frozen OOD models were actually fitted
                    on (models/frozen/metadata.json), the more relevant
                    reference for Table 5-1.

Read-only: fits nothing, writes only reports/posthoc/b2_exog_support.csv.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
OUT = REPO_ROOT / "reports" / "posthoc"

spec = importlib.util.spec_from_file_location(
    "run_feature_support", REPO_ROOT / "scripts" / "run_feature_support.py")
fs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fs)

from src.data.loader import BenchmarkLoader, load_config  # noqa: E402


def measures(train: np.ndarray, live: np.ndarray) -> dict:
    ratio = live.mean() / train.mean()
    return {
        "train_min": train.min(), "train_max": train.max(),
        "live_over_train_mean": ratio,
        "overlap_raw": fs.overlap(train, live),
        "out_of_support_raw": fs.out_of_support(train, live),
        "share_above_train_max": float((live > train.max()).mean()),
        "share_below_train_min": float((live < train.min()).mean()),
        "overlap_rescaled": fs.overlap(train, live / ratio),
        "out_of_support_rescaled": fs.out_of_support(train, live / ratio),
    }


def main() -> None:
    bench_train, live = fs.load_windows()
    df_train, df_test = BenchmarkLoader(load_config()).load()
    full = pd.concat([df_train, df_test])
    meta = json.loads((REPO_ROOT / "models" / "frozen" / "metadata.json").read_text())
    lo = pd.Timestamp(meta["train_start"])
    hi = pd.Timestamp(meta["frozen_on"]) + pd.Timedelta(hours=23)
    frozen_train = full.loc[lo:hi]

    rows = []
    for ref, train in (("benchmark_train", bench_train), ("frozen_window", frozen_train)):
        for col in ("exog_1", "exog_2"):
            a = train[col].dropna().to_numpy()
            b = live[col].dropna().to_numpy()
            rows.append({"reference": ref, "series": col, "n_train": len(a),
                         "n_live": len(b), **measures(a, b)})
    table = pd.DataFrame(rows)

    frozen = pd.read_csv(REPO_ROOT / "reports" / "tables" / "feature_support.csv", index_col=0)
    ref = table[table["reference"] == "benchmark_train"].set_index("series")
    for col in ("exog_1", "exog_2"):
        # The frozen script rescales live UP by train/live; this one scales
        # live DOWN by live/train. Same operation, so the overlap must agree.
        for c in ("overlap_raw", "out_of_support_raw", "overlap_rescaled", "out_of_support_rescaled"):
            if not np.isclose(ref.loc[col, c], frozen.loc[col, c], atol=1e-12):
                raise SystemExit(f"does not reproduce feature_support.csv: {col} {c}")
    print("benchmark_train rows reproduce reports/tables/feature_support.csv")

    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "b2_exog_support.csv", index=False)
    pd.set_option("display.width", 220)
    print(table.round(4).to_string(index=False))


if __name__ == "__main__":
    main()

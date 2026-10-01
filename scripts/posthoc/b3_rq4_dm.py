"""B3 (post-hoc, v1.2-posthoc): DM tests for RQ4, direct vs aggregated baseload.

Examiner-prep brief, Phase B3. For SARIMAX, LEAR-LASSO, LightGBM and LSTM:
HAC (Newey-West) Diebold-Mariano test on the daily absolute loss of the
baseload forecast, aggregated (mean of the 24 hourly forecasts) against
direct (model trained on the daily target), over the 728 test days.

This family was NOT pre-specified, so the tests are TWO-SIDED and corrected
with Holm-Bonferroni across the four. The statistic comes from the repo's own
diebold_mariano_hac (same variance estimator and bandwidth as every reported
DM test): its one-sided p is converted to z, and the two-sided p is
2 * min(p, 1 - p). Sign: z > 0 means the AGGREGATED path is more accurate.

Inputs are the frozen forecasts (data/processed/baselines, daily_direct);
nothing is refitted. Writes only reports/posthoc/b3_rq4_dm.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
OUT = REPO_ROOT / "reports" / "posthoc"

from src.evaluation.metrics import diebold_mariano_hac  # noqa: E402
from src.evaluation.results import daily_baseload, load_long_frame  # noqa: E402

BASE = REPO_ROOT / "data" / "processed" / "baselines"
DIRECT = REPO_ROOT / "data" / "processed" / "daily_direct"
MODELS = {
    "SARIMAX": ("sarimax.csv", "dailysarimax.csv"),
    "LEAR-LASSO": ("lear_lasso.csv", "dailylear_lasso.csv"),
    "LightGBM": ("lightgbm.csv", "dailylightgbm.csv"),
    "LSTM": ("lstm.csv", "dailylstm.csv"),
}


def main() -> None:
    canon = pd.read_csv(REPO_ROOT / "reports" / "tables" / "results_canonical.csv")
    rows = []
    for model, (hourly_file, direct_file) in MODELS.items():
        agg = daily_baseload(load_long_frame(BASE / hourly_file)).set_index("origin")
        direct = pd.read_csv(DIRECT / direct_file, parse_dates=["origin"]).set_index("origin")
        days = agg.index.intersection(direct.index)
        agg, direct = agg.loc[days], direct.loc[days]
        if not np.allclose(agg["y_true"], direct["y_true"], atol=1e-9):
            raise SystemExit(f"{model}: realized baseload differs between the two paths")

        # Reproduction check against the frozen canonical table.
        for target, frame in (("daily-aggregated", agg), ("daily-direct", direct)):
            frozen = canon[(canon["model"] == model) & (canon["target"] == target)]["MAE"].item()
            got = float(np.abs(frame["y_true"] - frame["y_pred"]).mean())
            if abs(got - frozen) > 1e-9:
                raise SystemExit(f"{model} {target}: MAE {got} != canonical {frozen}")

        real = agg["y_true"].to_numpy()[:, None]
        p_one = diebold_mariano_hac(real, direct["y_pred"].to_numpy()[:, None],
                                    agg["y_pred"].to_numpy()[:, None], norm=1)
        z = float(stats.norm.ppf(1.0 - p_one))
        rows.append({
            "model": model, "days": len(days),
            "MAE_direct": float(np.abs(direct["y_true"] - direct["y_pred"]).mean()),
            "MAE_aggregated": float(np.abs(agg["y_true"] - agg["y_pred"]).mean()),
            "DM_stat": z,
            "p_one_sided_aggregated_better": p_one,
            "p_two_sided": min(1.0, 2.0 * min(p_one, 1.0 - p_one)),
        })
    table = pd.DataFrame(rows)
    table["MAE_diff_agg_minus_direct"] = table["MAE_aggregated"] - table["MAE_direct"]
    table["p_holm"] = multipletests(table["p_two_sided"], method="holm")[1]
    table["significant_5pct_holm"] = table["p_holm"] < 0.05
    print("MAEs reproduce reports/tables/results_canonical.csv (atol 1e-9)")

    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "b3_rq4_dm.csv", index=False)
    pd.set_option("display.width", 220)
    print(table.round(4).to_string(index=False))


if __name__ == "__main__":
    main()

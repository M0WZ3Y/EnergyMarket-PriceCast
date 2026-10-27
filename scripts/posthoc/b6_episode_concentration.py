"""B6 (post-hoc, audit 2026-10-27, item M5): where the regime-aware gain accrues.

The confirmatory test (Table dm_regime_split) says the regime-aware ensemble
beats the static one over all 728 test days (HAC p 0.0226) and on the 77
stressed days (0.0063). This script asks WHEN: it accumulates the daily loss
differential d_D = MAE_static(D) - MAE_regime(D) (24-h mean absolute error)
over the test window and re-runs the same HAC test with the January-February
2017 high-price episode excluded.

Same machinery as scripts/run_dm_ensembles.py: frames from
data/processed/baselines/, labels from src.evaluation.ensemble.regime_labels
(previous-day rule, threshold from configs/evaluation.yaml), p-values from
src.evaluation.metrics.diebold_mariano_hac with its default bandwidth
floor(4 (n/100)^(2/9)), static as p_pred_1 and regime-aware as p_pred_2
(small p supports "regime-aware more accurate").

GATE: the "all" and "stressed" rows must reproduce
reports/tables/dm_regime_split.csv (days and p to 1e-12). Abort otherwise.

Reads frozen inputs only. Writes reports/posthoc/b6_episode_concentration.csv
(the subset table) and b6_daily_differential.csv (one row per test day, the
input of figure 19).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.evaluation.ensemble import regime_labels  # noqa: E402
from src.evaluation.metrics import diebold_mariano_hac, loss_differential  # noqa: E402
from src.evaluation.results import load_long_frame  # noqa: E402
from src.evaluation.walk_forward import load_evaluation_config  # noqa: E402

TEST_DIR = REPO_ROOT / "data" / "processed" / "baselines"
SPLIT = REPO_ROOT / "reports" / "tables" / "dm_regime_split.csv"
OUT = REPO_ROOT / "reports" / "posthoc"
EPISODE = (pd.Timestamp("2017-01-01"), pd.Timestamp("2017-02-28"))


def bandwidth(n: int) -> int:
    # mirrors the default inside diebold_mariano_hac, so the table can print it
    return min(max(1, int(np.floor(4 * (n / 100.0) ** (2.0 / 9.0)))), n - 1)


def main() -> None:
    regime = load_long_frame(TEST_DIR / "ensemble_regime.csv")
    static = load_long_frame(TEST_DIR / "ensemble_static.csv")
    threshold = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    labels = regime_labels(regime, threshold=threshold)

    pr = regime.pivot(index="origin", columns="hour", values="y_pred").sort_index()
    ps = static.pivot(index="origin", columns="hour", values="y_pred").sort_index()
    truth = regime.pivot(index="origin", columns="hour", values="y_true").sort_index()
    truth_s = static.pivot(index="origin", columns="hour", values="y_true").sort_index()
    assert truth.index.equals(ps.index) and np.array_equal(truth.values, truth_s.values)

    days = truth.index
    d = pd.Series(loss_differential(truth.values, ps.values, pr.values, norm=1), index=days)
    stressed = pd.Series([labels[o] == "stressed" for o in days], index=days)
    in_ep = (days >= EPISODE[0]) & (days <= EPISODE[1])

    subsets = {
        "all": np.ones(len(days), bool),
        "stressed": stressed.values,
        "Jan-Feb 2017": in_ep,
        "all excluding Jan-Feb 2017": ~in_ep,
        "stressed excluding Jan-Feb 2017": stressed.values & ~in_ep,
    }
    rows = []
    for name, mask in subsets.items():
        idx = days[mask]
        p = diebold_mariano_hac(truth.loc[idx].values, ps.loc[idx].values, pr.loc[idx].values)
        rows.append({"subset": name, "days": int(mask.sum()), "stressed_days": int((stressed.values & mask).sum()),
                     "bandwidth": bandwidth(int(mask.sum())), "p_one_sided": float(p),
                     "sum_d": float(d[mask].sum())})
    table = pd.DataFrame(rows).set_index("subset")

    split = pd.read_csv(SPLIT).set_index("subset")
    for s in ("all", "stressed"):
        if table.loc[s, "days"] != split.loc[s, "days"] or abs(table.loc[s, "p_one_sided"] - split.loc[s, "DM p (HAC)"]) > 1e-12:
            raise SystemExit(f"GATE FAIL ({s}): {table.loc[s].to_dict()} vs dm_regime_split.csv {split.loc[s].to_dict()}")
    print("GATE ok: all/stressed days and HAC p reproduce dm_regime_split.csv")

    table["share_of_total_gain"] = table["sum_d"] / table.loc["all", "sum_d"]
    OUT.mkdir(parents=True, exist_ok=True)
    table.reset_index().to_csv(OUT / "b6_episode_concentration.csv", index=False)
    pd.DataFrame({"origin": days, "d": d.values, "cum_d": d.cumsum().values,
                  "stressed": stressed.values, "in_episode": in_ep}).to_csv(
        OUT / "b6_daily_differential.csv", index=False)
    pd.set_option("display.width", 200)
    print(table.round(4).to_string())


if __name__ == "__main__":
    main()

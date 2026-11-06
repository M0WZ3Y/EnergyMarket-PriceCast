"""EPSR graphical abstract: empirical merit order and forecast error by residual-load decile (post hoc).

    python scripts/paper/make_epsr_graphical_abstract.py [--out paper_epsr]

Input: reports/posthoc/b8a_merit_order_deciles.csv (frozen test forecasts joined to realised
Energy-Charts residual load, 17,470 hours). Output: <out>/graphical_abstract_epsr.png (>= 1328 x 531 px).
"""
from __future__ import annotations
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CM = 1 / 2.54


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="paper_epsr"); ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(Path(a.root) / "reports/posthoc/b8a_merit_order_deciles.csv").set_index("decile")
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans",
                         "savefig.dpi": 300, "axes.titlesize": 10, "axes.titleweight": "bold"})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(17 * CM, 7.2 * CM), layout="constrained")
    a1.plot(d.rl_mean_gw, d.price_mean, "-o", color="#333333", ms=5)
    for dec, c in [(1, "#2a9d8f"), (10, "#c0392b")]:
        a1.plot(d.loc[dec, "rl_mean_gw"], d.loc[dec, "price_mean"], "o", ms=9, color=c, zorder=3)
    a1.annotate("steep lower end (inflexible\nunits online, negative prices)", (d.loc[1, "rl_mean_gw"], d.loc[1, "price_mean"]), xytext=(16, 8),
                textcoords="offset points", fontsize=8, color="#2a9d8f", va="center")
    a1.annotate("steep upper end\n(gas and coal output highest)", (d.loc[10, "rl_mean_gw"], d.loc[10, "price_mean"]), xytext=(-150, 2),
                textcoords="offset points", fontsize=8, color="#c0392b", va="center")
    a1.set_ylim(0, 60); a1.set_xlabel("Residual load, decile mean (GW)"); a1.set_ylabel("Mean day-ahead price (EUR/MWh)")
    a1.set_title("Empirical merit order, 2016-17", loc="left")
    x = np.arange(1, 11); w = 0.27
    for i, (col, lab, c) in enumerate([("mae_LEAR-LASSO", "LEAR-LASSO (linear)", "#1f5fa8"), ("mae_LightGBM", "LightGBM (trees)", "#e09f3e"),
                                        ("mae_Ensemble (regime-aware)", "Ensemble", "#7a7a7a")]):
        a2.bar(x + (i - 1) * w, d[col], width=w, color=c, label=lab)
    a2.set_xticks(x); a2.set_xlabel("Residual-load decile (1 = lowest)"); a2.set_ylabel("MAE (EUR/MWh)")
    a2.set_title("Forecast error peaks at both ends", loc="left")
    a2.legend(frameon=False, fontsize=8, loc="upper center")
    fig.savefig(out / "graphical_abstract_epsr.png")


if __name__ == "__main__":
    main()

"""Figure 18 -- per-regime physical-ablation heatmap (Delta MAE vs baseline).

Feeds the physical-ablation results section (4-8). Source:
reports/tables/physical_regimes.csv (scripts/export_physical_regimes.py), rows
with reference == "baseline". delta = MAE(variant) - MAE(baseline): negative
(blue) = variant better. A box marks Holm-adjusted p < 0.05 in the one-sided
"variant better than baseline" DM test, so it can only mark a significant
IMPROVEMENT. In-figure text is English (export-results convention).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

INK, MUTED = "#1F1F1F", "#6B6B6B"
REPO = Path(__file__).resolve().parents[2]
FIG_DIR = REPO / "reports" / "figures"

VARIANTS = ["B1_ramp", "B2_merit", "B3_carbon", "B4_coupling", "B5_reserve", "B6_storage", "ALL"]
LABEL_VARIANT = {
    "B1_ramp": "B1 ramp / residual load", "B2_merit": "B2 merit order",
    "B3_carbon": "B3 carbon & fuel switch", "B4_coupling": "B4 market coupling",
    "B5_reserve": "B5 reserve margin (proxy)", "B6_storage": "B6 storage / hydro",
    "ALL": "All blocks",
}
REGIMES = ["negative_price", "spike", "steep_ramp", "high_res", "low_residual",
           "gas_marginal", "coupling_stress", "high_hydro"]
# "spike" is the CSV's regime id: the top 5% of realized prices. It is shown as
# "Upper tail (top 5%)", never "spike" (controller ruling 2026-10-24, task 7;
# thesis-fa-latex RULE 3). It is not the ensemble's stressed regime.
LABEL_REGIME = {
    "negative_price": "Negative\nprice", "spike": "Upper tail\n(top 5%)",
    "steep_ramp": "Steep\nramp", "high_res": "High\nrenewables",
    "low_residual": "Low residual\nload", "gas_marginal": "Gas\nmarginal",
    "coupling_stress": "Coupling\nstress", "high_hydro": "High\nhydro",
}
FOOTNOTE = ("LEAR-LASSO (LassoLarsIC, AIC), 80 days 2017-10-13 to 2017-12-31; "
            "one-sided DM vs baseline,\nHolm-corrected; box = significant improvement")
# diverging: blue (better) - neutral grey - vermilion (worse); colour-blind safe pair
CMAP = LinearSegmentedColormap.from_list("div", ["#1F5FA8", "#F0F0F0", "#C8541B"])


def main() -> None:
    d = pd.read_csv(REPO / "reports" / "tables" / "physical_regimes.csv")
    d = d[d.reference == "baseline"]
    delta = d.pivot(index="variant", columns="regime", values="delta").loc[VARIANTS, REGIMES]
    ph = d.pivot(index="variant", columns="regime", values="p_holm").loc[VARIANTS, REGIMES]
    n = d.groupby("regime").n.first()[REGIMES]
    assert delta.notna().all().all() and ph.notna().all().all()

    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(6.3, 4.1))
    vmax = float(np.abs(delta.values).max())
    norm = TwoSlopeNorm(0, -vmax, vmax)
    ax.imshow(delta.values, cmap=CMAP, norm=norm, aspect="auto")
    for i in range(len(VARIANTS)):
        for j in range(len(REGIMES)):
            v, sig = delta.values[i, j], ph.values[i, j] < 0.05
            ax.text(j, i, f"{v:+.1f}".replace("-", "−"), ha="center", va="center",
                    fontsize=7, weight="bold" if sig else "normal", color=INK)
            if sig:
                ax.add_patch(plt.Rectangle((j - .47, i - .47), .94, .94, fill=False,
                                           ec=INK, lw=1.8, zorder=6))
    ax.set_xticks(range(len(REGIMES)))
    ax.set_xticklabels([f"{LABEL_REGIME[r]}\n(n={int(n[r])} h)" for r in REGIMES], fontsize=6.5)
    ax.set_yticks(range(len(VARIANTS)))
    ax.set_yticklabels([LABEL_VARIANT[v] for v in VARIANTS], fontsize=7.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(REGIMES)), minor=True)
    ax.set_yticks(np.arange(-.5, len(VARIANTS)), minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="minor", length=0)
    ax.set_xlabel("Market regime (n = hours in regime)", fontsize=8)
    ax.text(0.5, -0.30, FOOTNOTE, transform=ax.transAxes, ha="center", va="top",
            fontsize=6.5, color=MUTED)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=CMAP), ax=ax,
                      location="right", fraction=0.03, pad=0.02)
    cb.set_label("ΔMAE vs baseline (EUR/MWh); blue = better, orange = worse", fontsize=7)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6.5)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "18_physical_regime_heatmap.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / "18_physical_regime_heatmap.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote reports/figures/18_physical_regime_heatmap.pdf/.png")


if __name__ == "__main__":
    main()

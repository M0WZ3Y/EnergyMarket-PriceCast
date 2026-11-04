"""Figure 17 -- merit-order schematic (hand-drawn, NO data, no axis numbers).

Feeds the merit-order background section (2-1b). Stack widths/heights are
arbitrary and chosen only so the picture shows the mechanism: a renewable
infeed shift moves the stack right, and the same demand then clears on a
cheaper marginal unit. In-figure text is English (export-results convention);
the Farsi caption lives in the thesis.

v09 (2026-11-04): all text >= 8 pt where it prints; the P_L / P_H subscripts were
6.3 pt (9 pt mathtext x 0.7) and are now about 8.4 pt. Appearance only.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

INK, MUTED, GREEN = "#1F1F1F", "#6B6B6B", "#2E6B2B"
FIG_DIR = Path(__file__).resolve().parents[2] / "reports" / "figures"

# (label, width, SRMC level, colour) in merit order; levels are illustrative only
BLOCKS = [
    ("Renewables\n(SRMC ~ 0)", 2.2, 0.4, "#6BA368"),
    ("Nuclear", 1.0, 1.3, "#8E7CC3"),
    ("Lignite", 2.0, 2.3, "#8C6D4F"),
    ("Hard coal", 1.6, 3.4, "#555555"),
    ("Gas CCGT", 2.6, 4.7, "#3F7FBF"),
    ("Gas/oil\npeakers", 1.4, 7.0, "#C0504D"),
]
SHIFT = 1.8
D_LOW, D_HIGH = 4.5, 8.0


def level_at(d: float, shift: float = 0.0) -> float:
    """SRMC of the marginal block serving demand d (renewables widened by shift)."""
    x = 0.0
    for i, (_, w, lvl, _) in enumerate(BLOCKS):
        x += w + (shift if i == 0 else 0.0)
        if d <= x:
            return lvl
    return BLOCKS[-1][2]


def main() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(6.3, 4.2))
    x = 0.0
    for name, w, lvl, col in BLOCKS:
        ax.add_patch(Rectangle((x, 0), w, lvl, fc=col, ec="white", lw=1.5, alpha=0.9))
        # white backing: the demand and price lines used to run through these labels
        ax.text(x + w / 2, lvl + 0.12, name, ha="center", va="bottom", fontsize=8.5, zorder=7,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
        x += w
    # dashed copy: renewable block widened by SHIFT, everything else shifted right
    x = BLOCKS[0][1] + SHIFT
    ax.add_patch(Rectangle((BLOCKS[0][1], 0), SHIFT, BLOCKS[0][2], fc="none",
                           ec=GREEN, ls="--", lw=1.2))
    for _, w, lvl, _ in BLOCKS[1:]:
        ax.add_patch(Rectangle((x, 0), w, lvl, fc="none", ec=INK, ls="--", lw=1.0))
        x += w
    ax.annotate("", xy=(BLOCKS[0][1] + SHIFT, 10.2), xytext=(BLOCKS[0][1], 10.2),
                arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.6))
    ax.text(BLOCKS[0][1] + SHIFT / 2, 10.45, "Renewable infeed shift\n(merit-order effect)",
            ha="center", va="bottom", fontsize=8, color=GREEN)
    for d, tag, lab in ((D_LOW, "L", "Low demand"), (D_HIGH, "H", "High demand")):
        p0, p1 = level_at(d), level_at(d, SHIFT)
        ax.plot([d, d], [0, 8.6], color=INK, lw=1.6)
        ax.text(d, 8.7, lab, ha="center", va="bottom", fontsize=8, weight="bold")
        for p, lbl, c in ((p0, rf"$P_{tag}$", INK), (p1, rf"$P_{tag}'$", GREEN)):
            ax.plot([-0.15, d], [p, p], color=c, lw=1.0, ls=":")
            ax.plot([d], [p], "o", color=c, ms=5, zorder=8)  # above the label backing
            ax.text(-0.3, p, lbl, ha="right", va="center", fontsize=12, color=c)
    ax.set_xlim(0, 13.8)
    ax.set_ylim(0, 12.4)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("Cumulative capacity, ordered by SRMC (schematic, not to scale)", fontsize=8.5)
    ax.set_ylabel("SRMC / clearing price", fontsize=8.5, labelpad=38)
    ax.text(13.7, 9.4, "Dashed: stack after the renewable infeed shift\n"
            "P' < P: lower clearing price", ha="right", va="bottom", fontsize=8.5,
            color=MUTED, linespacing=1.5)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "17_merit_order_schematic.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / "17_merit_order_schematic.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote reports/figures/17_merit_order_schematic.pdf/.png")


if __name__ == "__main__":
    main()

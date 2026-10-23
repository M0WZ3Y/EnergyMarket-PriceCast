"""Figure 17 -- merit-order schematic (hand-drawn, NO data, no axis numbers).

Feeds thesis section 2-1b. Stack widths/heights are arbitrary and chosen only so
the picture shows the mechanism: a renewable infeed shift moves the stack right,
and the same demand then clears on a cheaper marginal unit.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _fa_style as S  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

# (label, width, SRMC level, colour) in merit order; levels are illustrative only
BLOCKS = [
    ("تجدیدپذیر\n(≈ هزینه صفر)", 2.2, 0.4, "#6BA368"),
    ("هسته‌ای", 1.0, 1.3, "#8E7CC3"),
    ("لیگنیت", 2.0, 2.3, "#8C6D4F"),
    ("زغال‌سنگ", 1.6, 3.4, "#555555"),
    ("گاز (سیکل ترکیبی)", 2.6, 4.7, "#3F7FBF"),
    ("پیک‌سای گاز/نفت", 1.4, 7.0, "#C0504D"),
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
    S.setup(10)
    fig, ax = plt.subplots(figsize=(7.4, 4.9))
    x = 0.0
    for name, w, lvl, col in BLOCKS:
        ax.add_patch(Rectangle((x, 0), w, lvl, fc=col, ec="white", lw=1.5, alpha=0.9))
        ax.text(x + w / 2, lvl + 0.12, name, ha="center", va="bottom", fontsize=8.5)
        x += w
    # dashed copy: renewable block widened by SHIFT, everything else shifted right
    x = BLOCKS[0][1] + SHIFT
    ax.add_patch(Rectangle((BLOCKS[0][1], 0), SHIFT, BLOCKS[0][2], fc="none",
                           ec="#2E6B2B", ls="--", lw=1.2))
    for _, w, lvl, _ in BLOCKS[1:]:
        ax.add_patch(Rectangle((x, 0), w, lvl, fc="none", ec=S.INK, ls="--", lw=1.1))
        x += w
    ax.annotate("", xy=(BLOCKS[0][1] + SHIFT, 10.2), xytext=(BLOCKS[0][1], 10.2),
                arrowprops=dict(arrowstyle="->", color="#2E6B2B", lw=1.6))
    ax.text(BLOCKS[0][1] + SHIFT / 2, 10.45, "افزایش تولید تجدیدپذیر\n(اثر ترتیب شایستگی)",
            ha="center", va="bottom", fontsize=8.5, color="#2E6B2B")
    for d, tag, lab in ((D_LOW, "L", "تقاضای کم"), (D_HIGH, "H", "تقاضای زیاد")):
        p0, p1 = level_at(d), level_at(d, SHIFT)
        ax.plot([d, d], [0, 8.6], color=S.INK, lw=1.6)
        ax.text(d, 8.7, lab, ha="center", va="bottom", fontsize=9, weight="bold")
        for p, lbl, c in ((p0, rf"$P_{tag}$", S.INK), (p1, rf"$P_{tag}'$", "#2E6B2B")):
            ax.plot([-0.15, d], [p, p], color=c, lw=1.0, ls=":")
            ax.plot([d], [p], "o", color=c, ms=5, zorder=5)
            ax.text(-0.3, p, lbl, ha="right", va="center", fontsize=10, color=c)
    ax.set_xlim(0, 13.8)
    ax.set_ylim(0, 12.4)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("ظرفیت تجمعی نیروگاه‌ها (مرتب‌شده بر حسب هزینه نهایی کوتاه‌مدت؛ بدون مقیاس)", fontsize=9.5)
    ax.set_ylabel("هزینه نهایی کوتاه‌مدت / قیمت تسویه", fontsize=9.5, labelpad=28)
    ax.text(13.7, 9.4, "خط‌چین: انباشت پس از افزایش تولید تجدیدپذیر\n"
            "P′: قیمت تسویه جدید (کمتر از P)", ha="right", va="bottom", fontsize=8.5, color=S.MUTED, linespacing=1.5)
    S.save(fig, "17_merit_order_schematic")


if __name__ == "__main__":
    main()

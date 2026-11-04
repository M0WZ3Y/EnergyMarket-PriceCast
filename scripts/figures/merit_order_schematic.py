"""Figure 17 -- merit-order schematic (hand-drawn, NO data, no axis numbers).

Feeds the merit-order background section (2-1b). Stack widths/heights are
arbitrary and chosen only so the picture shows the mechanism: a renewable
infeed shift moves the stack right, and the same demand then clears on a
cheaper marginal unit.

    python scripts/figures/merit_order_schematic.py            # Persian (thesis)
    python scripts/figures/merit_order_schematic.py --lang en  # English: *_en.*

v09 (2026-11-04): all text >= 8 pt where it prints; the P_L / P_H subscripts were
6.3 pt (9 pt mathtext x 0.7) and are now about 8.4 pt. Appearance only.
v13 (2026-11-04): Persian labels and digits for the thesis, English kept as _en.
Persian text follows merit_order_error.py / economic_value.py: B Nazanin first
with Tahoma as the per-glyph fallback; no arabic_reshaper / get_display
(matplotlib shapes and orders Persian itself). The rotated y label is
all-Persian on purpose (Latin inside a rotated Persian label is reordered);
the P / P' price symbols stay as mathtext. Terms follow 2-1b.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

INK, MUTED, GREEN = "#1F1F1F", "#6B6B6B", "#2E6B2B"
FIG_DIR = Path(__file__).resolve().parents[2] / "reports" / "figures"
FONTS = {"fa": ["B Nazanin", "Tahoma", "DejaVu Sans"], "en": ["DejaVu Sans"]}

# (width, SRMC level, colour) in merit order; levels are illustrative only
BLOCKS = [
    (2.2, 0.4, "#6BA368"),
    (1.0, 1.3, "#8E7CC3"),
    (2.0, 2.3, "#8C6D4F"),
    (1.6, 3.4, "#555555"),
    (2.6, 4.7, "#3F7FBF"),
    (1.4, 7.0, "#C0504D"),
]
TXT = {
    "en": {
        "blocks": ["Renewables\n(SRMC ~ 0)", "Nuclear", "Lignite", "Hard coal", "Gas CCGT", "Gas/oil\npeakers"],
        "shift": "Renewable infeed shift\n(merit-order effect)",
        "low": "Low demand", "high": "High demand",
        "x": "Cumulative capacity, ordered by SRMC (schematic, not to scale)",
        "y": "SRMC / clearing price",
        "note": "Dashed: stack after the renewable infeed shift\nP' < P: lower clearing price",
    },
    "fa": {
        # no "(... ≈ ۰)": a neutral + digit run at the end left the opening parenthesis unmirrored
        "blocks": ["تجدیدپذیر\n(هزینه نزدیک صفر)", "هسته‌ای", "لیگنیت", "زغال‌سنگ", "گاز چرخه ترکیبی",
                   "توربین گازی\nساده‌چرخه و نفتی"],
        "shift": "افزایش تولید تجدیدپذیر\n(اثر ترتیب شایستگی)",
        "low": "تقاضای کم", "high": "تقاضای زیاد",
        "x": "ظرفیت تجمعی، مرتب‌شده بر حسب هزینه نهایی کوتاه‌مدت (کیفی، بدون مقیاس)",
        "y": "هزینه نهایی کوتاه‌مدت / قیمت تسویه",
        "note": "خط‌چین: منحنی پس از افزایش تولید تجدیدپذیر\nقیمت تسویه سبز کمتر از قیمت مشکی است",
    },
}
SHIFT = 1.8
D_LOW, D_HIGH = 4.5, 8.0


def level_at(d: float, shift: float = 0.0) -> float:
    """SRMC of the marginal block serving demand d (renewables widened by shift)."""
    x = 0.0
    for i, (w, lvl, _) in enumerate(BLOCKS):
        x += w + (shift if i == 0 else 0.0)
        if d <= x:
            return lvl
    return BLOCKS[-1][1]


def main(lang: str) -> None:
    t = TXT[lang]
    sfx = "" if lang == "fa" else "_en"
    fs = 1.12 if lang == "fa" else 1.0  # B Nazanin sets smaller than DejaVu at the same size
    plt.rcParams.update({"font.family": FONTS[lang], "pdf.fonttype": 42,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(6.3, 4.2))
    x = 0.0
    for name, (w, lvl, col) in zip(t["blocks"], BLOCKS):
        ax.add_patch(Rectangle((x, 0), w, lvl, fc=col, ec="white", lw=1.5, alpha=0.9))
        # white backing: the demand and price lines used to run through these labels
        ax.text(x + w / 2, lvl + 0.12, name, ha="center", va="bottom", fontsize=8.5 * fs, zorder=7,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
        x += w
    # dashed copy: renewable block widened by SHIFT, everything else shifted right
    x = BLOCKS[0][0] + SHIFT
    ax.add_patch(Rectangle((BLOCKS[0][0], 0), SHIFT, BLOCKS[0][1], fc="none",
                           ec=GREEN, ls="--", lw=1.2))
    for w, lvl, _ in BLOCKS[1:]:
        ax.add_patch(Rectangle((x, 0), w, lvl, fc="none", ec=INK, ls="--", lw=1.0))
        x += w
    ax.annotate("", xy=(BLOCKS[0][0] + SHIFT, 10.2), xytext=(BLOCKS[0][0], 10.2),
                arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.6))
    ax.text(BLOCKS[0][0] + SHIFT / 2, 10.45, t["shift"], ha="center", va="bottom", fontsize=8 * fs, color=GREEN)
    for d, tag, lab in ((D_LOW, "L", t["low"]), (D_HIGH, "H", t["high"])):
        p0, p1 = level_at(d), level_at(d, SHIFT)
        ax.plot([d, d], [0, 8.6], color=INK, lw=1.6)
        ax.text(d, 8.7, lab, ha="center", va="bottom", fontsize=8 * fs, weight="bold")
        for p, lbl, c in ((p0, rf"$P_{tag}$", INK), (p1, rf"$P_{tag}'$", GREEN)):
            ax.plot([-0.15, d], [p, p], color=c, lw=1.0, ls=":")
            ax.plot([d], [p], "o", color=c, ms=5, zorder=8)  # above the label backing
            ax.text(-0.3, p, lbl, ha="right", va="center", fontsize=12, color=c)
    ax.set_xlim(0, 13.8)
    ax.set_ylim(0, 12.4)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel(t["x"], fontsize=8.5 * fs)
    ax.set_ylabel(t["y"], fontsize=8.5 * fs, labelpad=38)
    ax.text(13.7, 9.4, t["note"], ha="right", va="bottom", fontsize=8.5 * fs, color=MUTED, linespacing=1.5)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"17_merit_order_schematic{sfx}"
    fig.savefig(FIG_DIR / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{stem}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote reports/figures/{stem}.pdf/.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["fa", "en"], default="fa")
    main(ap.parse_args().lang)

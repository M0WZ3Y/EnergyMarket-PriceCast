"""Shared Persian-figure setup for the power-engineering thesis figures.

Same approach as scripts/run_shap.py::_fa and scripts/defense/make_slide_assets.py:
matplotlib shapes + bidi-reorders Persian itself when the font has the glyphs, so
NO arabic_reshaper/get_display here (double reordering mirrors the text).
Vazirmatn is loaded from app/assets/fonts and embedded (pdf.fonttype 42).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = REPO_ROOT / "app" / "assets" / "fonts"
FIG_DIR = REPO_ROOT / "reports" / "figures"
INK, MUTED, GRID = "#1F1F1F", "#6B6B6B", "#D9D9D9"
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def setup(base_size: float = 10) -> None:
    for f in FONT_DIR.glob("Vazirmatn-*.ttf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({
        "font.family": "Vazirmatn", "font.size": base_size,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "text.color": INK, "axes.labelcolor": INK,
        "xtick.color": INK, "ytick.color": INK, "axes.edgecolor": MUTED,
        "axes.spines.top": False, "axes.spines.right": False,
        "pdf.fonttype": 42, "axes.unicode_minus": False,
        "mathtext.fontset": "dejavusans",
    })


def fa_num(x: float, nd: int = 1, sign: bool = False) -> str:
    s = f"{abs(x):.{nd}f}".translate(FA_DIGITS).replace(".", "٫")
    if x < 0:
        return "−" + s
    return ("+" + s) if sign and x > 0 else s


def save(fig, slug: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{slug}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{slug}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote reports/figures/{slug}.pdf/.png")

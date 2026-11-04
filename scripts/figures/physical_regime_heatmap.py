"""Figure 18 -- per-regime physical-ablation heatmap (Delta MAE vs baseline).

Feeds the physical-ablation results section (4-8). Source:
reports/tables/physical_regimes.csv (scripts/export_physical_regimes.py), rows
with reference == "baseline". delta = MAE(variant) - MAE(baseline): negative
(blue) = variant better. A box marks Holm-adjusted p < 0.05 in the one-sided
"variant better than baseline" DM test, so it can only mark a significant
IMPROVEMENT.

v09 (2026-11-04): drawn at the printed width (\\textwidth, 4-8) with >= 8 pt
text, in Persian for the thesis (B Nazanin + Tahoma fallback, Persian digits, as
in figures 20-22) and in English as *_en for the paper and slides. The Persian
upper-tail column keeps "Upper tail" because the 4-8 caption names that column.
The English footnote is carried by the thesis caption, so the Persian version
omits it. Appearance only: same cells, colour map and limits.

    python scripts/figures/physical_regime_heatmap.py            # Persian (thesis)
    python scripts/figures/physical_regime_heatmap.py --lang en  # *_en
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_style import TEXTWIDTH_IN  # noqa: E402

INK, MUTED = "#1F1F1F", "#6B6B6B"
REPO = Path(__file__).resolve().parents[2]
FIG_DIR = REPO / "reports" / "figures"
FONTS = {"fa": ["B Nazanin", "Tahoma", "DejaVu Sans"], "en": ["DejaVu Sans"]}
FA_DIGITS = str.maketrans("0123456789.-", "۰۱۲۳۴۵۶۷۸۹٫−")

VARIANTS = ["B1_ramp", "B2_merit", "B3_carbon", "B4_coupling", "B5_reserve", "B6_storage", "ALL"]
LABEL_VARIANT = {
    "B1_ramp": "B1 ramp / residual load", "B2_merit": "B2 merit order",
    "B3_carbon": "B3 carbon & fuel switch", "B4_coupling": "B4 market coupling",
    "B5_reserve": "B5 reserve margin (proxy)", "B6_storage": "B6 storage / hydro",
    "ALL": "All blocks",
}
# Block codes stay Latin as in the text (\lr{B1}). B Nazanin draws ASCII digits as
# Persian and mathtext would unshape the Persian, so in the Persian figure the code
# is a separate DejaVu text next to the axis and the Persian name sits beyond it.
FA_VARIANT = {
    "B1_ramp": "گرادیان بار خالص", "B2_merit": "ترتیب شایستگی",
    "B3_carbon": "کربن و جایگزینی سوخت", "B4_coupling": "جفت‌شدگی بازار",
    "B5_reserve": "حاشیه ذخیره (جانشین)", "B6_storage": "ذخیره‌سازی و برق‌آبی",
    "ALL": "همه بلوک‌ها",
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
FA_REGIME = {
    "negative_price": "قیمت\nمنفی", "spike": "Upper tail\n(۵٪ بالا)",
    "steep_ramp": "شیب\nتند", "high_res": "تجدیدپذیر\nبالا",
    "low_residual": "بار خالص\nپایین", "gas_marginal": "گاز\nنهایی",
    "coupling_stress": "تنش\nجفت‌شدگی", "high_hydro": "برق‌آبی\nبالا",
}
FOOTNOTE = ("LEAR-LASSO (LassoLarsIC, AIC), 80 days 2017-10-13 to 2017-12-31; "
            "one-sided DM vs baseline,\nHolm-corrected; box = significant improvement")
# diverging: blue (better) - neutral grey - vermilion (worse); colour-blind safe pair
CMAP = LinearSegmentedColormap.from_list("div", ["#1F5FA8", "#F0F0F0", "#C8541B"])


def main(lang: str = "fa") -> None:
    fa = lang == "fa"
    sfx = "" if fa else "_en"
    d = pd.read_csv(REPO / "reports" / "tables" / "physical_regimes.csv")
    d = d[d.reference == "baseline"]
    delta = d.pivot(index="variant", columns="regime", values="delta").loc[VARIANTS, REGIMES]
    ph = d.pivot(index="variant", columns="regime", values="p_holm").loc[VARIANTS, REGIMES]
    n = d.groupby("regime").n.first()[REGIMES]
    assert delta.notna().all().all() and ph.notna().all().all()

    plt.rcParams.update({"font.family": FONTS[lang], "font.sans-serif": FONTS[lang],
                         "axes.unicode_minus": False, "pdf.fonttype": 42})

    def num(s: str) -> str:
        return s.translate(FA_DIGITS) if fa else s.replace("-", "−")

    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 4.3 if fa else 4.7))
    vmax = float(np.abs(delta.values).max())
    norm = TwoSlopeNorm(0, -vmax, vmax)
    ax.imshow(delta.values, cmap=CMAP, norm=norm, aspect="auto")
    for i in range(len(VARIANTS)):
        for j in range(len(REGIMES)):
            v, sig = delta.values[i, j], ph.values[i, j] < 0.05
            ax.text(j, i, num(f"{v:+.1f}"), ha="center", va="center",
                    fontsize=8, weight="bold" if sig else "normal", color=INK)
            if sig:
                ax.add_patch(plt.Rectangle((j - .47, i - .47), .94, .94, fill=False,
                                           ec=INK, lw=1.8, zorder=6))
    ax.set_xticks(range(len(REGIMES)))
    if fa:
        ax.set_xticklabels([f"{FA_REGIME[r]}\n({num(str(int(n[r])))} ساعت)" for r in REGIMES], fontsize=8)
    else:
        ax.set_xticklabels([f"{LABEL_REGIME[r]}\n(n={int(n[r])} h)" for r in REGIMES], fontsize=8)
    ax.set_yticks(range(len(VARIANTS)))
    ax.set_yticklabels([(FA_VARIANT if fa else LABEL_VARIANT)[v] for v in VARIANTS], fontsize=8.5)
    ax.tick_params(length=0)
    if fa:
        ax.tick_params(axis="y", pad=24)
        for i, v in enumerate(VARIANTS):
            if v != "ALL":
                ax.text(-0.58, i, v.split("_")[0], ha="right", va="center", fontsize=8.5,
                        family="DejaVu Sans", color=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(REGIMES)), minor=True)
    ax.set_yticks(np.arange(-.5, len(VARIANTS)), minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="minor", length=0)
    ax.set_xlabel("رژیم بازار (شمار ساعت‌ها)" if fa else "Market regime (n = hours in regime)", fontsize=9)
    if not fa:  # the thesis caption carries this note; the paper/slide version keeps it
        ax.text(0.5, -0.36, FOOTNOTE, transform=ax.transAxes, ha="center", va="top",
                fontsize=8, color=MUTED)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=CMAP), ax=ax,
                      location="right", fraction=0.03, pad=0.02)
    cb.set_label("تغییر MAE نسبت به مبنا (یورو بر مگاوات‌ساعت)؛ آبی بهتر، نارنجی بدتر" if fa
                 else "ΔMAE vs baseline (EUR/MWh); blue = better, orange = worse", fontsize=8)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8)
    cb.ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: num(f"{v:g}")))
    # Persian (thesis) version: keep the labels inside the drawn width, so the PDF is
    # not scaled down on placement. Not for *_en: its footnote sits below the axes
    # and tight_layout would squeeze the axes to make room for it.
    if fa:
        fig.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"18_physical_regime_heatmap{sfx}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"18_physical_regime_heatmap{sfx}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote reports/figures/18_physical_regime_heatmap{sfx}.pdf/.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["fa", "en"], default="fa")
    main(ap.parse_args().lang)

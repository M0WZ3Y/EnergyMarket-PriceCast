"""Figures 20-21 -- forecast error on the empirical merit order (section 4-9).

Source: reports/posthoc/b8_*.csv (scripts/posthoc/b8_merit_order_diagnostics.py),
post-hoc on frozen forecasts; realised generation is ex-post and Germany-only.

  20_merit_order_error      (a) hexbin of hourly price vs realised residual load
                            over the 17,470 test hours, decile means overlaid,
                            bottom / middle (deciles 3-8) / top slopes annotated;
                            (b) MAE per residual-load decile for LightGBM,
                            LEAR-LASSO and the regime-aware ensemble
  21_negative_price_inflexibility
                            nuclear + lignite output vs residual load, all test
                            hours grey, the 241 negative-price hours highlighted,
                            identity line

    python scripts/figures/merit_order_error.py            # Persian (thesis)
    python scripts/figures/merit_order_error.py --lang en  # English (paper, slides): *_en.*

Persian text follows scripts/run_shap.py: B Nazanin first with Tahoma as the
per-glyph fallback for Latin; no arabic_reshaper / get_display (matplotlib
shapes and orders Persian itself; pre-shaping mirrors it).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import ListedColormap, LogNorm  # noqa: E402

INK, MUTED = "#1F1F1F", "#6B6B6B"
C_LGBM, C_LEAR, C_RA, C_NEG = "#C8541B", "#1F5FA8", "#1F1F1F", "#C8541B"
REPO = Path(__file__).resolve().parents[2]
PH = REPO / "reports" / "posthoc"
FIG_DIR = REPO / "reports" / "figures"
FONTS = {"fa": ["B Nazanin", "Tahoma", "DejaVu Sans"], "en": ["DejaVu Sans"]}
FA_DIGITS = str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫")

TXT = {
    "fa": {
        "rl": "بار خالص محقق‌شده (گیگاوات)",
        "price": "قیمت (یورو بر مگاوات‌ساعت)",
        # all-Persian on purpose: Latin inside a rotated Persian label is reordered
        "mae": "میانگین خطای مطلق (یورو بر مگاوات‌ساعت)؛ کمتر بهتر است",
        "ta": "(الف) منحنی ترتیب شایستگی: میانه هموار، دو انتهای پرشیب",
        "tb": "(ب) خطا در انتهای پرشیب منحنی بالا می‌رود",
        "means": "میانگین دهک‌ها",
        "count": "شمار ساعت‌ها",
        "bot": "دهک پایینی: شیب {v}",
        "mid": "دهک‌های ۳ تا ۸: شیب {a} تا {b}",
        "top": "دهک بالایی: شیب {v}",
        "unit": "شیب بر حسب یورو بر مگاوات‌ساعت به‌ازای هر گیگاوات",
        "ra": "ترکیب رژیم‌محور",
        "inflex": "تولید هسته‌ای و لیگنیت (گیگاوات)",
        "all": "همه ساعت‌های آزمون",
        "neg": "ساعت‌های با قیمت منفی ({n})",
        "ident": "تولید انعطاف‌ناپذیر = بار خالص",
        "t21": "قیمت منفی در مرز انعطاف‌ناپذیری تولید",
    },
    "en": {
        "rl": "Realised residual load (GW)",
        "price": "Price (EUR/MWh)",
        "mae": "MAE (EUR/MWh); lower is better",
        "ta": "(a) Merit order: flat middle, two steep ends",
        "tb": "(b) Error rises on the steep ends",
        "means": "Decile means",
        "count": "Hours",
        "bot": "Bottom decile: slope {v}",
        "mid": "Deciles 3-8: slope {a} to {b}",
        "top": "Top decile: slope {v}",
        "unit": "slopes in EUR/MWh per GW",
        "ra": "Regime-aware ensemble",
        "inflex": "Nuclear + lignite output (GW)",
        "all": "All test hours",
        "neg": "Negative-price hours ({n})",
        "ident": "Inflexible output = residual load",
        "t21": "Negative prices at the inflexibility boundary",
    },
}


def num(v: float, nd: int, lang: str) -> str:
    s = f"{v:.{nd}f}"
    return s.translate(FA_DIGITS) if lang == "fa" else s


def main(lang: str) -> None:
    t = TXT[lang]
    sfx = "" if lang == "fa" else "_en"
    j = pd.read_csv(PH / "b8_hourly_join.csv", parse_dates=["ts"])
    dec = pd.read_csv(PH / "b8a_merit_order_deciles.csv").set_index("decile")
    neg_tab = pd.read_csv(PH / "b8d_negative_price.csv").set_index("set")
    h = j.dropna(subset=["residual_load"])
    assert len(h) == 17470 and len(dec) == 10
    n_neg = int(neg_tab.loc["negative-price hours", "hours"])

    plt.rcParams.update({"font.family": FONTS[lang], "font.sans-serif": FONTS[lang],
                         "axes.unicode_minus": False, "pdf.fonttype": 42})

    # ---------------- figure 20 ----------------
    # 2026-11-02: stacked at the printed size (	extwidth = 15.5 cm = 6.1 in) so the
    # 8-9.5 pt fonts print at that size; side by side at 10.5 in they printed at ~5 pt
    fig, (axa, axb) = plt.subplots(2, 1, figsize=(6.1, 8.2))
    # v09: Greys starts at white, so a hexbin holding one hour (count 1 = the LogNorm
    # minimum) was invisible on paper -- including the negative-price hours. The map
    # now starts at 20 % grey; the norm, its limits and the bins are unchanged.
    greys = ListedColormap(plt.cm.Greys(np.linspace(0.2, 1.0, 256)))
    hb = axa.hexbin(h["residual_load"], h["price"], gridsize=55, cmap=greys, norm=LogNorm(), mincnt=1, linewidths=0)
    axa.plot(dec["rl_mean_gw"], dec["price_mean"], "o-", color=C_LEAR, lw=1.6, ms=4, label=t["means"], zorder=5)
    s = dec["slope_eur_mwh_per_gw"]
    mid = s.loc[3:8]
    box = dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85)
    axa.annotate(t["bot"].format(v=num(s.loc[1], 2, lang)), xy=(dec.loc[1, "rl_mean_gw"], dec.loc[1, "price_mean"]),
                 xytext=(0.03, 0.06), textcoords="axes fraction", fontsize=8, color=INK, bbox=box,
                 arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.7))
    axa.annotate(t["mid"].format(a=num(mid.min(), 2, lang), b=num(mid.max(), 2, lang)),
                 xy=(dec.loc[5, "rl_mean_gw"], dec.loc[5, "price_mean"]), xytext=(0.30, 0.80),
                 textcoords="axes fraction", fontsize=8, color=INK, bbox=box,
                 arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.7))
    axa.annotate(t["top"].format(v=num(s.loc[10], 2, lang)), xy=(dec.loc[10, "rl_mean_gw"], dec.loc[10, "price_mean"]),
                 xytext=(0.60, 0.93), textcoords="axes fraction", fontsize=8, color=INK, bbox=box,
                 arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.7))
    axa.text(0.99, 0.01, t["unit"], transform=axa.transAxes, ha="right", va="bottom", fontsize=8, color=MUTED)
    axa.set_xlabel(t["rl"], fontsize=9)
    axa.set_ylabel(t["price"], fontsize=9)
    axa.set_title(t["ta"], fontsize=9.5)
    axa.legend(fontsize=8, frameon=False, loc="center left", bbox_to_anchor=(0.0, 0.62))
    cb = fig.colorbar(hb, ax=axa, fraction=0.04, pad=0.02)
    cb.set_label(t["count"], fontsize=8)
    cb.ax.tick_params(labelsize=8)
    # plain counts: the default 10^k mathtext loses its superscript in B Nazanin
    cb.ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: num(v, 0, lang)))
    cb.ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())

    x = dec["rl_mean_gw"]
    axb.plot(x, dec["mae_LightGBM"], "s-", color=C_LGBM, lw=1.4, ms=4, label="LightGBM")
    axb.plot(x, dec["mae_LEAR-LASSO"], "^-", color=C_LEAR, lw=1.4, ms=4, label="LEAR-LASSO")
    axb.plot(x, dec["mae_Ensemble (regime-aware)"], "o-", color=C_RA, lw=1.4, ms=4, label=t["ra"])
    axb.set_xlabel(t["rl"], fontsize=9)
    axb.set_ylabel(t["mae"], fontsize=9)
    axb.set_title(t["tb"], fontsize=9.5)
    axb.set_ylim(bottom=0)
    axb.legend(fontsize=8, frameon=False, loc="upper center")
    for ax in (axa, axb):
        ax.tick_params(labelsize=8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    fig.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"20_merit_order_error{sfx}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"20_merit_order_error{sfx}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ---------------- figure 21 ----------------
    # printed at 0.85	extwidth = 13.2 cm = 5.2 in (4-9): drawn at that size
    fig, ax = plt.subplots(figsize=(5.2, 3.9))
    allh = j.dropna(subset=["residual_load", "inflexible"])
    neg = allh[allh["price"] < 0]
    assert len(neg) == n_neg
    ax.scatter(allh["residual_load"], allh["inflexible"], s=2, color="#BDBDBD", alpha=0.5, lw=0, label=t["all"], rasterized=True)
    ax.scatter(neg["residual_load"], neg["inflexible"], s=9, color=C_NEG, lw=0, label=t["neg"].format(n=num(n_neg, 0, lang)), zorder=4)
    lo = 0.0
    hi = float(max(allh["residual_load"].max(), allh["inflexible"].max()))
    ax.plot([lo, hi], [lo, hi], "--", color=INK, lw=0.9, label=t["ident"])
    ax.set_xlabel(t["rl"], fontsize=9)
    ax.set_ylabel(t["inflex"], fontsize=9)
    ax.set_title(t["t21"], fontsize=9.5)
    ax.set_xlim(left=min(0.0, float(allh["residual_load"].min())))
    ax.set_ylim(0, float(allh["inflexible"].max()) * 1.08)
    ax.tick_params(labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    # lower right is empty; at upper left the identity line crossed the legend text
    ax.legend(fontsize=8, frameon=False, loc="lower right", markerscale=2)
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"21_negative_price_inflexibility{sfx}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"21_negative_price_inflexibility{sfx}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote reports/figures/20_merit_order_error{sfx} and 21_negative_price_inflexibility{sfx} (.pdf/.png)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["fa", "en"], default="fa")
    main(ap.parse_args().lang)

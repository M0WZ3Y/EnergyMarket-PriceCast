"""Figure 22 -- economic value of the frozen forecasts (section 4-10).

Source: reports/posthoc/b9_*.csv (scripts/posthoc/b9_economic_value.py),
post-hoc on frozen forecasts; decisions settled at realised prices.

  22_economic_value   two stacked panels at the printed width (15.5 cm):
                      (a) dot plot, one row per model: % of perfect-foresight
                      value for the battery (1 MW / 2 MWh / 90 %, circles) and
                      the flexible load (squares)
                      (b) battery % of perfect foresight across the five
                      designs (base + four sensitivity designs) for naive,
                      LSTM, LightGBM, LEAR-LASSO and the static ensemble

    python scripts/figures/economic_value.py            # Persian (thesis)
    python scripts/figures/economic_value.py --lang en  # English (paper, slides): *_en.*

Persian text follows merit_order_error.py: B Nazanin first with Tahoma as the
per-glyph fallback for Latin; no arabic_reshaper / get_display.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

INK, MUTED = "#1F1F1F", "#6B6B6B"
C_BAT, C_FLEX = "#1F5FA8", "#C8541B"
LINES = {  # model -> (colour, marker)
    "Naive": ("#9E9E9E", "v"),
    "LSTM": ("#7B3294", "D"),
    "LightGBM": ("#C8541B", "s"),
    "LEAR-LASSO": ("#1F5FA8", "^"),
    "Static ens.": ("#1F1F1F", "o"),
}
REPO = Path(__file__).resolve().parents[2]
PH = REPO / "reports" / "posthoc"
FIG_DIR = REPO / "reports" / "figures"
FONTS = {"fa": ["B Nazanin", "Tahoma", "DejaVu Sans"], "en": ["DejaVu Sans"]}
FA_DIGITS = str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫")
ROWS = ["Naive", "SARIMAX", "LEAR-LASSO", "LightGBM", "LSTM", "Static ens.", "Regime-aware ens."]
DESIGNS = ["1h, 90%", "base", "4h, 90%", "2h, 80%", "2h, 90%, 5 EUR/MWh deg."]

TXT = {
    "fa": {
        "names": {"Naive": "ساده", "SARIMAX": "SARIMAX", "LEAR-LASSO": "LEAR-LASSO", "LightGBM": "LightGBM",
                  "LSTM": "LSTM", "Static ens.": "ترکیب ایستا", "Regime-aware ens.": "ترکیب رژیم‌محور"},
        "ta": "(الف) ارزش پیش‌بینی به نوع تصمیم بستگی دارد",
        "tb": "(ب) برتری LEAR-LASSO بر LSTM در همه طرح‌های باتری",
        "xa": "درصد ارزش حالت پیش‌آگاهی کامل",
        "yb": "درصد سود پیش‌آگاهی کامل؛ بیشتر بهتر است",
        "bat": "آربیتراژ باتری",
        "flex": "بار انعطاف‌پذیر",
        "designs": ["۱ ساعت، ۹۰٪", "۲ ساعت، ۹۰٪\n(پایه)", "۴ ساعت، ۹۰٪", "۲ ساعت، ۸۰٪", "۲ ساعت، ۹۰٪\nفرسایش ۵ یورو/مگاوات‌ساعت"],
        "xb": "طرح باتری (ظرفیت انرژی، بازده رفت‌وبرگشت)",
    },
    "en": {
        "names": {"Naive": "Naive", "SARIMAX": "SARIMAX", "LEAR-LASSO": "LEAR-LASSO", "LightGBM": "LightGBM",
                  "LSTM": "LSTM", "Static ens.": "Static ensemble", "Regime-aware ens.": "Regime-aware ensemble"},
        "ta": "(a) Forecast value depends on the decision",
        "tb": "(b) LEAR-LASSO beats LSTM in every battery design",
        "xa": "% of perfect-foresight value",
        "yb": "% of perfect-foresight profit; higher is better",
        "bat": "Battery arbitrage",
        "flex": "Flexible load",
        "designs": ["1 h, 90%", "2 h, 90%\n(base)", "4 h, 90%", "2 h, 80%", "2 h, 90%\ndeg. 5 EUR/MWh"],
        "xb": "Battery design (energy capacity, round-trip efficiency)",
    },
}


def main(lang: str) -> None:
    t = TXT[lang]
    sfx = "" if lang == "fa" else "_en"
    bat = pd.read_csv(PH / "b9a_battery_base.csv", index_col="model")["pct_of_perfect"]
    flex = pd.read_csv(PH / "b9d_flex_load.csv", index_col="model")["pct_of_perfect_saving"]
    sens = pd.read_csv(PH / "b9c_battery_sensitivity.csv", index_col="config")
    sens.loc["base"] = bat
    sens = sens.loc[DESIGNS]

    plt.rcParams.update({"font.family": FONTS[lang], "font.sans-serif": FONTS[lang],
                         "axes.unicode_minus": False, "pdf.fonttype": 42})
    fmt = (lambda v, _: f"{v:.0f}".translate(FA_DIGITS)) if lang == "fa" else (lambda v, _: f"{v:.0f}")

    # 2026-11-02: stacked at the printed size (\textwidth = 15.5 cm = 6.1 in), so the
    # 8-9.5 pt fonts below print at 8-9.5 pt; side by side at 11 in they printed at 4-5 pt
    fig, (axa, axb) = plt.subplots(2, 1, figsize=(6.1, 7.4), gridspec_kw={"height_ratios": [1, 1.05]})

    # (a) dot plot: battery vs flexible load, one row per model (naive at the bottom)
    ys = range(len(ROWS))
    for y, m in zip(ys, ROWS):
        axa.plot([bat[m], flex[m]], [y, y], "-", color="#D0D0D0", lw=1.2, zorder=1)
    axa.scatter(bat[ROWS], list(ys), marker="o", s=38, color=C_BAT, label=t["bat"], zorder=3)
    axa.scatter(flex[ROWS], list(ys), marker="s", s=34, color=C_FLEX, label=t["flex"], zorder=3)
    axa.set_yticks(list(ys))
    axa.set_yticklabels([t["names"][m] for m in ROWS], fontsize=8.5)
    axa.set_xlim(70, 100)
    axa.set_xlabel(t["xa"], fontsize=9)
    axa.set_title(t["ta"], fontsize=9.5)
    axa.legend(fontsize=8, frameon=False, loc="lower right")
    axa.grid(axis="x", color="#EEEEEE", lw=0.6)
    axa.set_axisbelow(True)

    # (b) battery % of perfect foresight across designs
    xs = range(len(DESIGNS))
    for m, (col, mk) in LINES.items():
        axb.plot(list(xs), sens[m], marker=mk, color=col, lw=1.4, ms=4.5, label=t["names"][m])
    axb.set_xticks(list(xs))
    axb.set_xticklabels(t["designs"], fontsize=8)
    axb.set_xlabel(t["xb"], fontsize=9)
    axb.set_ylabel(t["yb"], fontsize=9)
    axb.set_title(t["tb"], fontsize=9.5)
    axb.set_ylim(45, 100)
    axb.legend(fontsize=8, frameon=False, loc="lower left", ncol=2)
    axb.grid(axis="y", color="#EEEEEE", lw=0.6)
    axb.set_axisbelow(True)

    axa.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(fmt))
    axb.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(fmt))
    for ax in (axa, axb):
        ax.tick_params(labelsize=8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    fig.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"22_economic_value{sfx}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"22_economic_value{sfx}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote reports/figures/22_economic_value{sfx} (.pdf/.png)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["fa", "en"], default="fa")
    main(ap.parse_args().lang)

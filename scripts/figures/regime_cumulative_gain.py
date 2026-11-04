"""Figure 19 -- cumulative regime-aware gain over the static ensemble (4-5-1).

Audit 2026-10-27, item M5. Source: reports/posthoc/b6_daily_differential.csv
(scripts/posthoc/b6_episode_concentration.py). d = MAE_static(D) - MAE_regime(D),
24-h mean absolute error per test day, so a rising line means the
regime-aware ensemble is gaining. Ticks mark the 77 stressed days (previous-day
rule); the shaded band is January-February 2017. Post-hoc, after the freeze.

v09 (2026-11-04): drawn at the printed width (\\textwidth) with >= 8 pt text, in
Persian for the thesis (B Nazanin + Tahoma fallback, Persian digits, as in
figures 20-22) and in English as *_en for the paper and slides. Appearance only.

    python scripts/figures/regime_cumulative_gain.py            # Persian (thesis)
    python scripts/figures/regime_cumulative_gain.py --lang en  # *_en
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_style import TEXTWIDTH_IN  # noqa: E402

INK, MUTED, ACCENT, BAND = "#1F1F1F", "#6B6B6B", "#C8541B", "#DCE6F2"
REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "reports" / "posthoc" / "b6_daily_differential.csv"
FIG_DIR = REPO / "reports" / "figures"
FONTS = {"fa": ["B Nazanin", "Tahoma", "DejaVu Sans"], "en": ["DejaVu Sans"]}
FA_DIGITS = str.maketrans("0123456789.-", "۰۱۲۳۴۵۶۷۸۹٫−")
FA_MONTHS = {1: "ژانویه", 4: "آوریل", 7: "ژوئیه", 10: "اکتبر"}
TXT = {
    "fa": {"band": "ژانویه و فوریه ۲۰۱۷", "line": "بهبود تجمعی، ترکیب رژیم‌محور در برابر ایستا",
           "tick": "روز پرتنش (۷۷ روز)", "y": "مجموع تجمعی بهبود روزانه MAE (یورو بر مگاوات‌ساعت)",
           "x": "روز آزمون"},
    "en": {"band": "Jan–Feb 2017", "line": "Cumulative gain, regime-aware vs static",
           "tick": "Stressed day (n = 77)", "y": "Cumulative Σ daily MAE gain (EUR/MWh)",
           "x": "Test day"},
}


def main(lang: str = "fa") -> None:
    fa = lang == "fa"
    t = TXT[lang]
    sfx = "" if fa else "_en"
    d = pd.read_csv(SRC, parse_dates=["origin"])
    assert len(d) == 728 and int(d["stressed"].sum()) == 77 and int(d["in_episode"].sum()) == 59
    ep = d[d["in_episode"]]

    plt.rcParams.update({"font.family": FONTS[lang], "font.sans-serif": FONTS[lang],
                         "axes.unicode_minus": False, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 3.2))
    ax.axvspan(ep["origin"].min(), ep["origin"].max() + pd.Timedelta(days=1), color=BAND, lw=0,
               label=t["band"])
    ax.axhline(0, color=MUTED, lw=0.6)
    ax.plot(d["origin"], d["cum_d"], color=INK, lw=1.2, label=t["line"])
    s = d[d["stressed"]]
    ax.plot(s["origin"], s["cum_d"], "|", color=ACCENT, ms=7, mew=1.0, label=t["tick"])
    ax.set_ylabel(t["y"], fontsize=8.5)
    ax.set_xlabel(t["x"], fontsize=9)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    if fa:
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda v, _: f"{FA_MONTHS[mdates.num2date(v).month]} {mdates.num2date(v).year}".translate(FA_DIGITS)))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".translate(FA_DIGITS)))
    else:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=8.5, frameon=False, loc="upper left")
    fig.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"19_regime_cumulative_gain{sfx}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"19_regime_cumulative_gain{sfx}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote reports/figures/19_regime_cumulative_gain{sfx}.pdf/.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["fa", "en"], default="fa")
    main(ap.parse_args().lang)

"""Figure 19 -- cumulative regime-aware gain over the static ensemble (4-5-1).

Audit 2026-10-27, item M5. Source: reports/posthoc/b6_daily_differential.csv
(scripts/posthoc/b6_episode_concentration.py). d = MAE_static(D) - MAE_regime(D),
24-h mean absolute error per test day, so a rising line means the
regime-aware ensemble is gaining. Ticks mark the 77 stressed days (previous-day
rule); the shaded band is January-February 2017. Post-hoc, after the freeze.
In-figure text is English (export-results convention).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

INK, MUTED, ACCENT, BAND = "#1F1F1F", "#6B6B6B", "#C8541B", "#DCE6F2"
REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "reports" / "posthoc" / "b6_daily_differential.csv"
FIG_DIR = REPO / "reports" / "figures"


def main() -> None:
    d = pd.read_csv(SRC, parse_dates=["origin"])
    assert len(d) == 728 and int(d["stressed"].sum()) == 77 and int(d["in_episode"].sum()) == 59
    ep = d[d["in_episode"]]

    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(6.3, 3.2))
    ax.axvspan(ep["origin"].min(), ep["origin"].max() + pd.Timedelta(days=1), color=BAND, lw=0,
               label="Jan–Feb 2017")
    ax.axhline(0, color=MUTED, lw=0.6)
    ax.plot(d["origin"], d["cum_d"], color=INK, lw=1.2, label="Cumulative gain, regime-aware vs static")
    s = d[d["stressed"]]
    ax.plot(s["origin"], s["cum_d"], "|", color=ACCENT, ms=7, mew=1.0, label="Stressed day (n = 77)")
    ax.set_ylabel("Cumulative Σ daily MAE gain (EUR/MWh)", fontsize=8)
    ax.set_xlabel("Test day", fontsize=8)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(labelsize=7)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=7, frameon=False, loc="upper left")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "19_regime_cumulative_gain.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / "19_regime_cumulative_gain.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote reports/figures/19_regime_cumulative_gain.pdf/.png")


if __name__ == "__main__":
    main()

"""EDA figures 01-09 (thesis 3-3-3) re-drawn at their printed size (v08, 2026-11-02).

Appearance only. The originals were drawn in notebooks/01_eda.ipynb at 8-16 in
wide and printed at 0.80-0.90\\textwidth, so their 11 pt text printed at
3.8-6.8 pt. This script draws the SAME plotted arrays at the printed width with
8-9.5 pt text (scripts/figures/print_style.py).

Inputs: results/figdata/eda/*.parquet, written once by
scripts/figures/redraw_v08.py from the notebook's own cells (rule 1 of
docs/audit/figure_redraw_v08_for_claude_code.md: arrays created inside a
notebook cell are saved once and plotted from the file). Gate G1 in that
script proves the arrays drawn here equal the notebook's, figure by figure.
The ACF/PACF panel (06) is still drawn by statsmodels' plot_acf / plot_pacf
from the saved train prices, exactly as in the notebook.

    python scripts/figures/eda_figures.py      # writes reports/figures/0*.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_style import RC, despine, printed_width_in  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FIGDATA = REPO / "results" / "figdata" / "eda"
FIG_DIR = REPO / "reports" / "figures"

# \includegraphics widths in sections/3-3-3-eda.tex (fraction of \textwidth)
PLACEMENT = {
    "01_price_distribution": 0.85, "02_hourly_seasonality": 0.80, "03_weekly_seasonality": 0.80,
    "04_annual_seasonality": 0.80, "05_volatility_clustering": 0.85, "06_acf_pacf": 0.85,
    "07_exogenous_correlation": 0.85, "07b_rolling_correlation": 0.85,
    "08_full_series_structural_breaks": 0.90, "09_daily_baseload": 0.90,
}
HEIGHT_IN = {
    "01_price_distribution": 2.5, "02_hourly_seasonality": 2.5, "03_weekly_seasonality": 2.4,
    "04_annual_seasonality": 2.4, "05_volatility_clustering": 2.1, "06_acf_pacf": 4.3,
    "07_exogenous_correlation": 2.5, "07b_rolling_correlation": 1.9,
    "08_full_series_structural_breaks": 2.2, "09_daily_baseload": 2.1,
}
GRID = dict(color="#E6E6E6", lw=0.6)


def load() -> dict[str, pd.DataFrame | pd.Series]:
    d = {p.stem: pd.read_parquet(p) for p in FIGDATA.glob("*.parquet")}
    for k, v in list(d.items()):
        if v.shape[1] == 1 and k != "hourly":
            d[k] = v.iloc[:, 0]
    return d


def _fig(name: str, nrows: int = 1, ncols: int = 1):
    return plt.subplots(nrows, ncols, figsize=(printed_width_in(PLACEMENT[name]), HEIGHT_IN[name]))


def draw(d: dict) -> dict[str, plt.Figure]:
    """Return {figure name: Figure}; plotting calls mirror notebooks/01_eda.ipynb."""
    plt.rcParams.update(RC)
    train, test = d["train"], d["test"]
    figs = {}

    name = "01_price_distribution"
    fig, axes = _fig(name, 1, 2)
    axes[0].hist(train["price"], bins=100, alpha=0.7, label="train")
    axes[0].hist(test["price"], bins=100, alpha=0.7, label="test")
    axes[0].set_xlabel("Price (EUR/MWh)")
    axes[0].set_ylabel("Count")
    axes[0].legend(frameon=False)
    axes[0].set_title("Price distribution")
    axes[1].boxplot([train["price"], test["price"]], tick_labels=["train", "test"],
                    flierprops=dict(markersize=3))
    axes[1].set_title("Price spread by split")
    figs[name] = fig

    name = "02_hourly_seasonality"
    fig, ax = _fig(name)
    d["hourly"].plot(ax=ax, marker="o", ms=3.5, lw=1.2)
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Mean price (EUR/MWh)")
    ax.set_title("Average price by hour: weekday vs weekend")
    ax.legend(frameon=False)
    figs[name] = fig

    name = "03_weekly_seasonality"
    fig, ax = _fig(name)
    ax.bar(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], d["by_weekday"].values)
    ax.set_ylabel("Mean price (EUR/MWh)")
    ax.set_title("Average price by day of week")
    figs[name] = fig

    name = "04_annual_seasonality"
    fig, ax = _fig(name)
    m = d["by_month"]
    ax.plot(m.index, m.values, marker="o", ms=3.5, lw=1.2)
    ax.set_xticks(range(1, 13))
    ax.set_xlabel("Month")
    ax.set_ylabel("Mean price (EUR/MWh)")
    ax.set_title("Average price by month (all years combined)")
    figs[name] = fig

    name = "05_volatility_clustering"
    fig, ax = _fig(name)
    r = d["rolling_std"]
    ax.plot(r.index, r.values, linewidth=0.6)
    ax.set_ylabel("Rolling std (7-day window)")
    ax.set_title("Volatility clustering over time")
    figs[name] = fig

    name = "06_acf_pacf"
    fig, axes = _fig(name, 2, 1)
    plot_acf(train["price"].dropna(), lags=192, ax=axes[0], markersize=2)
    axes[0].set_title("ACF (up to 192 hours / 8 days)")
    axes[0].axvline(24, color="red", linestyle="--", alpha=0.5, label="24h")
    axes[0].axvline(168, color="green", linestyle="--", alpha=0.5, label="168h")
    axes[0].legend(frameon=False)
    plot_pacf(train["price"].dropna(), lags=192, ax=axes[1], method="ywm", markersize=2)
    axes[1].set_title("PACF (up to 192 hours / 8 days)")
    axes[1].axvline(24, color="red", linestyle="--", alpha=0.5)
    axes[1].axvline(168, color="green", linestyle="--", alpha=0.5)
    figs[name] = fig

    name = "07_exogenous_correlation"
    fig, axes = _fig(name, 1, 2)
    axes[0].scatter(train["exog_1"], train["price"], s=2, alpha=0.3)
    axes[0].set_xlabel("Exogenous 1 (load forecast)")
    axes[0].set_ylabel("Price")
    axes[0].set_title(f"corr = {train['price'].corr(train['exog_1']):.3f}")
    axes[1].scatter(train["exog_2"], train["price"], s=2, alpha=0.3, color="orange")
    axes[1].set_xlabel("Exogenous 2 (renewables forecast)")
    axes[1].set_ylabel("Price")
    axes[1].set_title(f"corr = {train['price'].corr(train['exog_2']):.3f}")
    figs[name] = fig

    name = "07b_rolling_correlation"
    fig, ax = _fig(name)
    rc = d["roll_corr"]
    ax.plot(rc.index, rc.values, linewidth=0.6)
    ax.axhline(0, color="gray", linestyle="--")
    ax.set_title("30-day rolling correlation: price vs. exog_1 (load)")
    figs[name] = fig

    name = "08_full_series_structural_breaks"
    fig, ax = _fig(name)
    p = d["price_full"]
    ax.plot(p.index, p.values, linewidth=0.3)
    ax.axvline(test.index.min(), color="red", linestyle="--", label="train/test split")
    ax.set_ylabel("Price (EUR/MWh)")
    ax.set_title("Full price series (2012-2017) - visually inspect for regime shifts")
    ax.legend(frameon=False)
    figs[name] = fig

    name = "09_daily_baseload"
    fig, ax = _fig(name)
    dl = d["daily"]
    ax.plot(dl.index, dl.values, linewidth=0.5)
    ax.set_ylabel("Daily baseload (EUR/MWh)")
    ax.set_title("Daily average price (D+1 target aggregation)")
    figs[name] = fig

    for fig in figs.values():
        for ax in fig.axes:
            despine(ax)
            ax.grid(**GRID)
            ax.set_axisbelow(True)
        fig.tight_layout()
    return figs


def main() -> None:
    figs = draw(load())
    for name, fig in figs.items():
        fig.savefig(FIG_DIR / f"{name}.png", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print(f"wrote reports/figures/{name}.png")


if __name__ == "__main__":
    main()

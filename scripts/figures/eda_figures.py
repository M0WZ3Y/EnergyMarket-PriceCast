"""EDA figures 01-09 (thesis 3-3-3) drawn at their printed size.

v08 (2026-11-02): appearance only. The originals were drawn in
notebooks/01_eda.ipynb at 8-16 in wide and printed at 0.80-0.90\\textwidth, so
their 11 pt text printed at 3.8-6.8 pt. This script draws the SAME plotted
arrays at the printed width with 8-9.5 pt text (scripts/figures/print_style.py).

v09 (2026-11-04, docs/audit/figure_table_fixes_v09_for_claude_code.md item 4):
Persian for the thesis (B Nazanin + Tahoma fallback, Persian digits, as in
figures 20-22) and English as *_en for the paper and slides; notebook-style
titles that repeat the caption are removed (3-9's "visually inspect for regime
shifts" included); 3-6 gets the lag axis label; 3-7 gets units, the Chapter 3
names of exog_1 / exog_2 and "Pearson correlation". The plotted arrays are
unchanged (gate G1 in scripts/figures/redraw_v09.py).

Inputs: results/figdata/eda/*.parquet, written once by
scripts/figures/redraw_v08.py from the notebook's own cells. The ACF/PACF panel
(06) is still drawn by statsmodels' plot_acf / plot_pacf from the saved train
prices, exactly as in the notebook.

    python scripts/figures/eda_figures.py            # Persian: reports/figures/0*.png
    python scripts/figures/eda_figures.py --lang en  # English: reports/figures/0*_en.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from print_style import RC, despine, printed_width_in  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FIGDATA = REPO / "results" / "figdata" / "eda"
FIG_DIR = REPO / "reports" / "figures"
FONTS = {"fa": ["B Nazanin", "Tahoma", "DejaVu Sans"], "en": ["DejaVu Sans"]}
FA_DIGITS = str.maketrans("0123456789.-−", "۰۱۲۳۴۵۶۷۸۹٫−−")

# \includegraphics widths in sections/3-3-3-eda.tex (fraction of \textwidth)
PLACEMENT = {
    "01_price_distribution": 0.85, "02_hourly_seasonality": 0.80, "03_weekly_seasonality": 0.80,
    "04_annual_seasonality": 0.80, "05_volatility_clustering": 0.85, "06_acf_pacf": 0.85,
    "07_exogenous_correlation": 0.85, "07b_rolling_correlation": 0.85,
    "08_full_series_structural_breaks": 0.90, "09_daily_baseload": 0.90,
}
HEIGHT_IN = {
    "01_price_distribution": 2.5, "02_hourly_seasonality": 2.4, "03_weekly_seasonality": 2.3,
    "04_annual_seasonality": 2.3, "05_volatility_clustering": 2.0, "06_acf_pacf": 4.4,
    "07_exogenous_correlation": 2.7, "07b_rolling_correlation": 1.9,
    "08_full_series_structural_breaks": 2.0, "09_daily_baseload": 2.0,
}
GRID = dict(color="#E6E6E6", lw=0.6)

PRICE = {"fa": "قیمت (یورو بر مگاوات‌ساعت)", "en": "Price (EUR/MWh)"}
MEAN_PRICE = {"fa": "میانگین قیمت (یورو بر مگاوات‌ساعت)", "en": "Mean price (EUR/MWh)"}
TXT = {
    "fa": {
        "count": "شمار ساعت‌ها", "train": "آموزش", "test": "آزمون",
        "t01a": "(الف) توزیع قیمت", "t01b": "(ب) پراکندگی قیمت در دو بخش داده",
        "hour": "ساعت روز", "weekday": "روز کاری", "weekend": "آخر هفته",
        "days": ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"],
        "month": "ماه", "rstd": "انحراف معیار غلتان ۷ روزه\n(یورو بر مگاوات‌ساعت)",
        "acf": "(الف) تابع خودهمبستگی (ACF)", "pacf": "(ب) تابع خودهمبستگی جزئی (PACF)",
        "lag": "تأخیر (ساعت)", "h24": "۲۴ ساعت", "h168": "۱۶۸ ساعت",
        # names as in 3-3-1: exog_1 is the Amprion control-area load forecast
        "exog1": "پیش‌بینی روزپیش بار مصرفی\nناحیه کنترلی Amprion (مگاوات)",
        "exog2": "پیش‌بینی روزپیش تولید\nبادی و خورشیدی (مگاوات)",
        "pearson": "ضریب همبستگی پیرسون = {r}",
        "rcorr": "همبستگی غلتان ۳۰ روزه\nقیمت و پیش‌بینی بار",
        "split": "مرز آموزش و آزمون", "daily": "بار پایه روزانه\n(یورو بر مگاوات‌ساعت)",
    },
    "en": {
        "count": "Hours", "train": "train", "test": "test",
        "t01a": "(a) Price distribution", "t01b": "(b) Price spread by split",
        "hour": "Hour of day", "weekday": "Weekday", "weekend": "Weekend",
        "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "month": "Month", "rstd": "7-day rolling std\n(EUR/MWh)",
        "acf": "(a) Autocorrelation (ACF)", "pacf": "(b) Partial autocorrelation (PACF)",
        "lag": "Lag (hours)", "h24": "24 h", "h168": "168 h",
        "exog1": "Day-ahead load forecast,\nAmprion control area (MW)",
        "exog2": "Day-ahead wind + solar\nforecast (MW)",
        "pearson": "Pearson correlation = {r}",
        "rcorr": "30-day rolling corr.,\nprice vs load forecast",
        "split": "train/test split", "daily": "Daily baseload\n(EUR/MWh)",
    },
}


def load() -> dict[str, pd.DataFrame | pd.Series]:
    d = {p.stem: pd.read_parquet(p) for p in FIGDATA.glob("*.parquet")}
    for k, v in list(d.items()):
        if v.shape[1] == 1 and k != "hourly":
            d[k] = v.iloc[:, 0]
    return d


def _fig(name: str, nrows: int = 1, ncols: int = 1):
    return plt.subplots(nrows, ncols, figsize=(printed_width_in(PLACEMENT[name]), HEIGHT_IN[name]))


class _PersianFormatter(matplotlib.ticker.Formatter):
    """Delegates to the axis' own formatter (which needs set_locs / set_axis, so a
    plain FuncFormatter wrapper prints nothing) and only swaps the digits and the
    decimal separator; the values and their precision stay matplotlib's own."""

    def __init__(self, inner):
        self.inner = inner

    def set_axis(self, axis):
        super().set_axis(axis)
        self.inner.set_axis(axis)

    def set_locs(self, locs):
        self.inner.set_locs(locs)

    def __call__(self, x, pos=None):
        return self.inner(x, pos).translate(FA_DIGITS)

    def format_ticks(self, values):
        return [s.translate(FA_DIGITS) for s in self.inner.format_ticks(values)]

    def get_offset(self):
        return self.inner.get_offset().translate(FA_DIGITS)


def _persian_ticks(ax) -> None:
    """Tick labels in Persian digits with the Persian decimal separator."""
    for axis in (ax.xaxis, ax.yaxis):
        inner = axis.get_major_formatter()
        if isinstance(inner, (matplotlib.ticker.FixedFormatter, _PersianFormatter)):
            continue  # categorical labels set explicitly, or already wrapped
        axis.set_major_formatter(_PersianFormatter(inner))


def draw(d: dict, lang: str = "en") -> dict[str, plt.Figure]:
    """Return {figure name: Figure}; plotting calls mirror notebooks/01_eda.ipynb."""
    fa = lang == "fa"
    t = TXT[lang]
    plt.rcParams.update(RC)
    plt.rcParams.update({"font.family": FONTS[lang], "font.sans-serif": FONTS[lang],
                         "axes.unicode_minus": False})
    num = (lambda s: s.translate(FA_DIGITS)) if fa else (lambda s: s)
    train, test = d["train"], d["test"]
    figs = {}

    name = "01_price_distribution"
    fig, axes = _fig(name, 1, 2)
    axes[0].hist(train["price"], bins=100, alpha=0.7, label=t["train"])
    axes[0].hist(test["price"], bins=100, alpha=0.7, label=t["test"])
    axes[0].set_xlabel(PRICE[lang])
    axes[0].set_ylabel(t["count"])
    axes[0].legend(frameon=False)
    axes[0].set_title(t["t01a"])
    axes[1].boxplot([train["price"], test["price"]], tick_labels=[t["train"], t["test"]],
                    flierprops=dict(markersize=3))
    axes[1].set_ylabel(PRICE[lang])
    axes[1].set_title(t["t01b"])
    figs[name] = fig

    name = "02_hourly_seasonality"
    fig, ax = _fig(name)
    d["hourly"].plot(ax=ax, marker="o", ms=3.5, lw=1.2)
    ax.set_xlabel(t["hour"])
    ax.set_ylabel(MEAN_PRICE[lang])
    ax.legend([t["weekday"], t["weekend"]], frameon=False)
    figs[name] = fig

    name = "03_weekly_seasonality"
    fig, ax = _fig(name)
    ax.bar(t["days"], d["by_weekday"].values)
    ax.set_ylabel(MEAN_PRICE[lang])
    figs[name] = fig

    name = "04_annual_seasonality"
    fig, ax = _fig(name)
    m = d["by_month"]
    ax.plot(m.index, m.values, marker="o", ms=3.5, lw=1.2)
    ax.set_xticks(range(1, 13))
    ax.set_xlabel(t["month"])
    ax.set_ylabel(MEAN_PRICE[lang])
    figs[name] = fig

    name = "05_volatility_clustering"
    fig, ax = _fig(name)
    r = d["rolling_std"]
    ax.plot(r.index, r.values, linewidth=0.6)
    ax.set_ylabel(t["rstd"])
    figs[name] = fig

    name = "06_acf_pacf"
    fig, axes = _fig(name, 2, 1)
    plot_acf(train["price"].dropna(), lags=192, ax=axes[0], markersize=2)
    axes[0].set_title(t["acf"])
    axes[0].axvline(24, color="red", linestyle="--", alpha=0.5, label=t["h24"])
    axes[0].axvline(168, color="green", linestyle="--", alpha=0.5, label=t["h168"])
    axes[0].legend(frameon=False)
    plot_pacf(train["price"].dropna(), lags=192, ax=axes[1], method="ywm", markersize=2)
    axes[1].set_title(t["pacf"])
    axes[1].axvline(24, color="red", linestyle="--", alpha=0.5)
    axes[1].axvline(168, color="green", linestyle="--", alpha=0.5)
    for ax in axes:
        ax.set_xlabel(t["lag"])
    figs[name] = fig

    name = "07_exogenous_correlation"
    fig, axes = _fig(name, 1, 2)
    r1 = f"{train['price'].corr(train['exog_1']):.3f}"
    r2 = f"{train['price'].corr(train['exog_2']):.3f}"
    axes[0].scatter(train["exog_1"], train["price"], s=2, alpha=0.3)
    axes[0].set_xlabel(t["exog1"])
    axes[0].set_ylabel(PRICE[lang])
    axes[0].set_title(t["pearson"].format(r=num(r1)))
    axes[1].scatter(train["exog_2"], train["price"], s=2, alpha=0.3, color="orange")
    axes[1].set_xlabel(t["exog2"])
    axes[1].set_ylabel(PRICE[lang])
    axes[1].set_title(t["pearson"].format(r=num(r2)))
    figs[name] = fig

    name = "07b_rolling_correlation"
    fig, ax = _fig(name)
    rc = d["roll_corr"]
    ax.plot(rc.index, rc.values, linewidth=0.6)
    ax.axhline(0, color="gray", linestyle="--")
    ax.set_ylabel(t["rcorr"])
    figs[name] = fig

    name = "08_full_series_structural_breaks"
    fig, ax = _fig(name)
    p = d["price_full"]
    ax.plot(p.index, p.values, linewidth=0.3)
    ax.axvline(test.index.min(), color="red", linestyle="--", label=t["split"])
    ax.set_ylabel(PRICE[lang])
    ax.legend(frameon=False, loc="lower right")
    figs[name] = fig

    name = "09_daily_baseload"
    fig, ax = _fig(name)
    dl = d["daily"]
    ax.plot(dl.index, dl.values, linewidth=0.5)
    ax.set_ylabel(t["daily"])
    figs[name] = fig

    for fig in figs.values():
        for ax in fig.axes:
            despine(ax)
            ax.grid(**GRID)
            ax.set_axisbelow(True)
            if fa:
                _persian_ticks(ax)
        fig.tight_layout()
    return figs


def main(lang: str = "fa") -> None:
    sfx = "" if lang == "fa" else "_en"
    figs = draw(load(), lang)
    for name, fig in figs.items():
        fig.savefig(FIG_DIR / f"{name}{sfx}.png", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print(f"wrote reports/figures/{name}{sfx}.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["fa", "en"], default="fa")
    main(ap.parse_args().lang)

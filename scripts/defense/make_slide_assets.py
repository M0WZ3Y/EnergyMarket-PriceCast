"""Slide-ready figures for the defense deck (examiner prep, Phase D).

    python scripts/defense/make_slide_assets.py

Writes defense/slide_assets/<name>.png (1600x900) and <name>.pdf for:

  walkforward_diagram      1092-day window sliding over 728 origins; the three model categories
  stressed_week_forecast   realized vs static, regime-aware and LEAR-LASSO, one stressed week
  eda_profiles             intraday and weekly price profiles
  volatility_clustering    7-day rolling standard deviation of the hourly price
  shap_share_by_regime     B4a shares, calm vs stressed, hourly horizon
  ood_rescore              rMAE per model: as served vs load rescaled (B1), with rMAE = 1

Reads only frozen inputs and reports/posthoc/ (v1.2-posthoc). Does not touch
thesis figures. Persian text is passed to matplotlib unshaped: its text stack
shapes and orders it (see scripts/run_shap.py::_fa); Vazirmatn is embedded
(pdf.fonttype 42). Every tick label is in Persian digits.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
OUT = REPO_ROOT / "defense" / "slide_assets"
FONT_DIR = REPO_ROOT / "app" / "assets" / "fonts"

from src.data.loader import BenchmarkLoader, load_config  # noqa: E402
from src.evaluation.ensemble import regime_labels  # noqa: E402
from src.evaluation.results import load_long_frame  # noqa: E402
from src.evaluation.walk_forward import load_evaluation_config  # noqa: E402

BG = "#F5F2EC"
INK = "#1F1F1F"
MUTED = "#6B6B6B"
C_RAW = "#8C8C8C"
C_BAD = "#B2432F"
C_CALM = "#5B8DB8"
C_STRESS = "#C0392B"
C_STATIC = "#2E7D6B"
C_LEAR = "#7B5EA7"
FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTHS = ("ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن", "ژوئیه", "اوت",
          "سپتامبر", "اکتبر", "نوامبر", "دسامبر")
DOW = ("دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه")


def setup() -> None:
    for f in FONT_DIR.glob("Vazirmatn-*.ttf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({
        "font.family": "Vazirmatn", "font.size": 22, "axes.titlesize": 30,
        "axes.labelsize": 24, "xtick.labelsize": 21, "ytick.labelsize": 21,
        "legend.fontsize": 21, "figure.facecolor": BG, "axes.facecolor": BG,
        "savefig.facecolor": BG, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
        "text.color": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.spines.top": False, "axes.spines.right": False,
        "pdf.fonttype": 42, "axes.unicode_minus": False,
    })


def fa_num(x: float, nd: int = 0) -> str:
    s = f"{x:.{nd}f}" if nd else f"{int(round(x))}"
    return s.translate(FA).replace(".", "٫").replace("-", "−")


def fa_axis(ax, axis: str = "y", nd: int = 0) -> None:
    fmt = FuncFormatter(lambda v, _: fa_num(v, nd))
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def fa_date(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{fa_num(ts.day)} {MONTHS[ts.month - 1]}"


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=100)
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print(f"  wrote defense/slide_assets/{name}.png/.pdf")


def fig16x9():
    return plt.figure(figsize=(16, 9), dpi=100)


# ------------------------------------------------------------------------- 1
def walkforward_diagram() -> dict:
    meta_frozen = json.loads((REPO_ROOT / "models" / "frozen" / "metadata.json").read_text())
    facts = json.loads((REPO_ROOT / "data" / "processed" / "shap" / "facts.json").read_text())
    calib = int(load_evaluation_config()["walk_forward"]["calibration_window_days"])
    test0, test1 = pd.Timestamp(facts["test_start"]), pd.Timestamp(facts["test_end"])
    n_origins = int(facts["n_test_days"])

    fig = fig16x9()
    ax = fig.add_axes([0.04, 0.44, 0.92, 0.40])
    ax.set_xlim(pd.Timestamp("2012-10-01"), pd.Timestamp("2018-03-01"))
    ax.set_ylim(-0.4, 4)
    ax.axis("off")
    ax.axvspan(test0, test1, color=C_CALM, alpha=0.12)
    ax.text(test0 + (test1 - test0) / 2, 3.35, f"دوره آزمون: {fa_num(n_origins)} مبدأ", ha="center", va="center")
    examples = [test0, test0 + (test1 - test0) / 2, test1]
    for row, origin in zip((2.9, 1.9, 0.9), examples):
        origin = pd.Timestamp(origin).normalize()
        start = origin - pd.Timedelta(days=calib)
        ax.add_patch(Rectangle((matplotlib.dates.date2num(start), row - 0.28),
                               calib, 0.56, color=C_STATIC, alpha=0.85))
        ax.plot([origin, origin], [row - 0.4, row + 0.4], color=C_STRESS, lw=4)
    ax.text(pd.Timestamp("2013-01-15"), 2.9, f"پنجره {fa_num(calib)} روزه", ha="left", va="center", color="white")
    ax.annotate("", xy=(examples[2], 0.25), xytext=(examples[0], 0.25),
                arrowprops=dict(arrowstyle="->", lw=3, color=INK))
    ax.text(examples[1], 0.0, "پنجره هر روز یک گام جلو می‌رود و مدل دوباره واسنجی می‌شود", ha="center", va="top")
    for yr in range(2013, 2019):
        ax.text(pd.Timestamp(f"{yr}-01-01"), 3.75, fa_num(yr), ha="center", va="center", color=MUTED)
    fig.text(0.5, 0.94, "اعتبارسنجی پیش‌رونده: هر پیش‌بینی فقط با داده پیش از مبدأ",
             ha="center", fontsize=30, weight="bold")

    fs, fe = pd.Timestamp(meta_frozen["train_start"]), pd.Timestamp(meta_frozen["frozen_on"])
    ins, ine = pd.Timestamp(facts["train_start"]), pd.Timestamp(facts["train_end"])
    boxes = [
        ("پیش‌رونده", f"{fa_num(n_origins)} بار واسنجی روزانه\nهمه اعداد دقت فصل چهارم"),
        ("تثبیت‌شده بر کل داده", f"یک برازش بر {fa_num(calib)} روز پایانی\n({fa_num(fs.year)} تا {fa_num(fe.year)})؛ آزمون خارج از توزیع"),
        ("مدل تفسیر", f"یک برازش بر {fa_num(calib)} روز پیش از آزمون\n({fa_num(ins.year)} تا {fa_num(ine.year)})؛ تحلیل SHAP"),
    ]
    for i, (title, body) in enumerate(boxes):
        x = 0.68 - i * 0.32
        fig.patches.append(FancyBboxPatch((x, 0.04), 0.28, 0.26, boxstyle="round,pad=0.01",
                                          transform=fig.transFigure, facecolor="white",
                                          edgecolor=MUTED, lw=1.5))
        fig.text(x + 0.14, 0.255, title, ha="center", va="center", fontsize=25, weight="bold")
        fig.text(x + 0.14, 0.14, body, ha="center", va="center", fontsize=20, linespacing=1.5)
    save(fig, "walkforward_diagram")
    return {"calibration_days": calib, "origins": n_origins}


# ------------------------------------------------------------------------- 2
def stressed_week_forecast() -> dict:
    base = REPO_ROOT / "data" / "processed" / "baselines"
    frames = {k: load_long_frame(base / f) for k, f in
              (("static", "ensemble_static.csv"), ("regime", "ensemble_regime.csv"), ("lear", "lear_lasso.csv"))}
    thr = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    labels = pd.Series(regime_labels(frames["static"], threshold=thr))
    labels.index = pd.DatetimeIndex(labels.index)
    stressed = (labels == "stressed").astype(int)
    week = stressed.groupby(stressed.index.to_period("W-SUN")).sum()
    full = stressed.groupby(stressed.index.to_period("W-SUN")).size() == 7
    best = week[full].sort_values(ascending=False, kind="stable")
    top = best.iloc[0]
    period = sorted(p for p, v in best.items() if v == top)[0]
    days = pd.date_range(period.start_time, periods=7, freq="D")

    def hourly(f):
        g = f[f["origin"].isin(days)].sort_values(["origin", "hour"])
        return g["y_true"].to_numpy(), g["y_pred"].to_numpy()

    y, ps = hourly(frames["static"])
    _, pr = hourly(frames["regime"])
    _, pl = hourly(frames["lear"])
    x = np.arange(len(y))

    fig = fig16x9()
    ax = fig.add_axes([0.08, 0.16, 0.88, 0.62])
    for i, d in enumerate(days):
        if labels.get(d) == "stressed":
            ax.axvspan(i * 24, (i + 1) * 24, color=C_STRESS, alpha=0.08, lw=0)
    ax.plot(x, y, color=INK, lw=3.2, label="قیمت محقق‌شده")
    ax.plot(x, pr, color=C_STRESS, lw=2.4, label="ترکیب رژیم‌محور")
    ax.plot(x, ps, color=C_STATIC, lw=2.4, ls="--", label="ترکیب ایستا")
    ax.plot(x, pl, color=C_LEAR, lw=2.0, ls=":", label="LEAR-LASSO")
    ax.set_xticks([i * 24 + 12 for i in range(7)])
    ax.set_xticklabels([f"{DOW[d.dayofweek]}\n{fa_date(d)}" for d in days], fontsize=20)
    ax.set_xlim(0, len(y))
    fa_axis(ax)
    ax.set_ylabel("قیمت (یورو بر مگاوات‌ساعت)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=4)
    n = int(top)
    fig.text(0.5, 0.92, f"هفته‌ای پرتنش در دوره آزمون: {fa_num(n)} روز پرتنش از ۷ روز (سایه)",
             ha="center", fontsize=28, weight="bold")
    save(fig, "stressed_week_forecast")
    return {"week_start": str(days[0].date()), "week_end": str(days[-1].date()), "stressed_days": n,
            "threshold": thr}


# ------------------------------------------------------------------------- 3, 4
def _benchmark() -> pd.DataFrame:
    train, test = BenchmarkLoader(load_config()).load()
    return pd.concat([train, test]).sort_index()


def eda_profiles(df: pd.DataFrame) -> dict:
    by_hour = df["price"].groupby(df.index.hour).mean()
    by_dow = df["price"].groupby(df.index.dayofweek).mean()
    fig = fig16x9()
    a1 = fig.add_axes([0.57, 0.18, 0.40, 0.62])
    a2 = fig.add_axes([0.06, 0.20, 0.42, 0.60])
    a1.plot(by_hour.index, by_hour.values, color=C_STATIC, lw=4, marker="o", ms=8)
    a1.set_xticks(range(0, 24, 3))
    fa_axis(a1, "x"); fa_axis(a1)
    a1.set_xlabel("ساعت شبانه‌روز")
    a1.set_ylabel("میانگین قیمت (یورو بر مگاوات‌ساعت)")
    a1.set_title("نیم‌رخ درون‌روزی")
    a2.bar(range(7), by_dow.values, color=[C_CALM] * 5 + [C_RAW] * 2)
    a2.set_xticks(range(7))
    a2.set_xticklabels(DOW, rotation=35, ha="right", fontsize=20)
    fa_axis(a2)
    a2.set_title("نیم‌رخ هفتگی")
    fig.text(0.5, 0.92, "قیمت برق الگوی روزانه و هفتگی روشنی دارد (۲۰۱۲ تا ۲۰۱۷)",
             ha="center", fontsize=30, weight="bold")
    save(fig, "eda_profiles")
    return {"hour_min": float(by_hour.min()), "hour_max": float(by_hour.max()),
            "peak_hour": int(by_hour.idxmax()), "weekday_mean": float(by_dow.iloc[:5].mean()),
            "weekend_mean": float(by_dow.iloc[5:].mean())}


def volatility_clustering(df: pd.DataFrame) -> dict:
    roll = df["price"].rolling(24 * 7).std()
    fig = fig16x9()
    ax = fig.add_axes([0.13, 0.14, 0.84, 0.68])
    ax.plot(roll.index, roll.values, color=C_STRESS, lw=1.6)
    years = pd.date_range("2012-01-01", "2018-01-01", freq="YS")
    ax.set_xticks(years)
    ax.set_xticklabels([fa_num(y.year) for y in years])
    fa_axis(ax)
    ax.set_ylabel("انحراف معیار غلتان هفت‌روزه\n(یورو بر مگاوات‌ساعت)")
    fig.text(0.5, 0.92, "نوسان قیمت خوشه‌ای است: دوره‌های آرام و پرتلاطم پشت هم می‌آیند",
             ha="center", fontsize=30, weight="bold")
    save(fig, "volatility_clustering")
    return {"rolling_std_median": float(roll.median()), "rolling_std_max": float(roll.max())}


# ------------------------------------------------------------------------- 5
FAMILY_FA = {
    "price_D-1": "قیمت روز قبل", "price_D-2": "قیمت دو روز قبل", "price_D-3": "قیمت سه روز قبل",
    "price_D-7": "قیمت هفت روز قبل", "exog_1_D0": "پیش‌بینی بار، روز هدف",
    "exog_1_D-1": "پیش‌بینی بار، روز قبل", "exog_1_D-7": "پیش‌بینی بار، هفت روز قبل",
    "exog_2_D0": "پیش‌بینی تجدیدپذیر، روز هدف", "exog_2_D-1": "پیش‌بینی تجدیدپذیر، روز قبل",
    "exog_2_D-7": "پیش‌بینی تجدیدپذیر، هفت روز قبل", "dow": "روز هفته",
}


def shap_share_by_regime() -> dict:
    s = pd.read_csv(REPO_ROOT / "reports" / "posthoc" / "b4a_shap_shares.csv", index_col=0)
    s = s[["hourly_calm", "hourly_stressed"]] * 100
    s = s.sort_values("hourly_stressed")
    fig = fig16x9()
    ax = fig.add_axes([0.07, 0.15, 0.60, 0.69])
    y = np.arange(len(s))
    ax.barh(y + 0.2, s["hourly_calm"], 0.4, color=C_CALM, label="آرام")
    ax.barh(y - 0.2, s["hourly_stressed"], 0.4, color=C_STRESS, label="پرتنش")
    ax.set_yticks(y)
    ax.set_yticklabels([FAMILY_FA[i] for i in s.index], fontsize=20)
    ax.yaxis.tick_right()
    ax.invert_xaxis()
    fa_axis(ax, "x")
    ax.set_xlabel("سهم از مجموع اهمیت SHAP (درصد)")
    ax.legend(loc="lower left", frameon=False)
    d1 = s.loc["price_D-1"]
    ax.text(d1["hourly_stressed"] + 0.5, y[list(s.index).index("price_D-1")] - 0.2,
            f"{fa_num(d1['hourly_stressed'], 1)}٪", va="center", ha="right", fontsize=20)
    ax.text(d1["hourly_calm"] + 0.5, y[list(s.index).index("price_D-1")] + 0.2,
            f"{fa_num(d1['hourly_calm'], 1)}٪", va="center", ha="right", fontsize=20)
    fig.text(0.5, 0.92, "در روزهای پرتنش سهم قیمت روز قبل بیشتر است، اما نه به سبب رژیم",
             ha="center", fontsize=30, weight="bold")
    fig.text(0.5, 0.875, "روزهای آرام با قیمت روز قبل به همان اندازه نامعمول نیز همین افزایش را دارند؛ این افزایش به رژیم وابسته نیست",
             ha="center", fontsize=20, color=MUTED)
    save(fig, "shap_share_by_regime")
    return {"d1_calm": float(d1["hourly_calm"]), "d1_stressed": float(d1["hourly_stressed"])}


# ------------------------------------------------------------------------- 6
MODEL_FA = {"LEAR-LASSO": "LEAR-LASSO", "SARIMAX": "SARIMAX", "LightGBM": "LightGBM", "LSTM": "LSTM",
            "Ensemble (static)": "ترکیب ایستا", "Ensemble (regime-aware)": "ترکیب رژیم‌محور"}


def ood_rescore() -> dict:
    t = pd.read_csv(REPO_ROOT / "reports" / "posthoc" / "b1_ood_rescore.csv")
    raw = t[t["arm"] == "raw"].set_index("model")
    resc = t[t["arm"] == "exog1"].set_index("model")
    order = list(raw.loc[list(MODEL_FA)].sort_values("rMAE").index)
    assert all(resc.loc[m, "rMAE"] > raw.loc[m, "rMAE"] for m in order), "chart premise: rescaling worsens"
    fig = fig16x9()
    ax = fig.add_axes([0.08, 0.14, 0.88, 0.62])
    x = np.arange(len(order))
    b1 = ax.bar(x - 0.2, raw.loc[order, "rMAE"], 0.4, color=C_RAW, label="بار همان‌طور که سرویس شد")
    b2 = ax.bar(x + 0.2, resc.loc[order, "rMAE"], 0.4, color=C_BAD, label="بار تقسیم‌شده بر ۲٫۵۵۳")
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.03, fa_num(b.get_height(), 2),
                    ha="center", va="bottom", fontsize=20)
    ax.axhline(1.0, color=INK, lw=2.5, ls="--")
    ax.text(len(order) - 0.45, 0.97, "سطح پیش‌بینی ساده", ha="right", va="top", fontsize=20)
    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_FA[m] for m in order], fontsize=20)
    ax.set_ylim(0, max(resc["rMAE"].max(), raw["rMAE"].max()) * 1.15)
    fa_axis(ax, "y", 1)
    ax.set_ylabel("rMAE")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=2)
    fig.text(0.5, 0.865, "آزمون خارج از توزیع بر ۱۷۳ روز داده ۲۰۲۶؛ مدل‌ها بازآموزی نشده‌اند", ha="center", fontsize=20, color=MUTED)
    fig.text(0.5, 0.92, "اصلاح مقیاس بار خطا را کم نمی‌کند؛ همه مدل‌ها بدتر می‌شوند",
             ha="center", fontsize=30, weight="bold")
    save(fig, "ood_rescore")
    return {m: (float(raw.loc[m, "rMAE"]), float(resc.loc[m, "rMAE"])) for m in order}


def main() -> None:
    setup()
    facts = {"walkforward": walkforward_diagram(), "stressed_week": stressed_week_forecast()}
    df = _benchmark()
    facts["eda"] = eda_profiles(df)
    facts["volatility"] = volatility_clustering(df)
    facts["shap"] = shap_share_by_regime()
    facts["ood"] = ood_rescore()
    (OUT / "facts.json").write_text(json.dumps(facts, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(facts, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

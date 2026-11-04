"""SHAP interpretability run for thesis section 4-6.

Two stages, mirroring scripts/run_ood_stress.py:

    run_shap.py --fit     fit the interpretation-only models, save + metadata
    run_shap.py           (default) compute SHAP over the test days, cache the
                          summaries, export figures 10-15 and the 4-6 table

Why a separate fit at all: the models in models/frozen/ were trained on the
trailing 1092 days ending 2017-12-31, which contains the entire test period,
so explaining them over test days would be in-sample. `--fit` trains the same
wrappers on the trailing 1092 days ending strictly BEFORE the first test day,
so every explained day is unseen. See src/interpretability/shap_analysis.py.

FREEZE DISCIPLINE. This script only ever creates new paths --
models/interpretation/, data/processed/shap/, reports/figures/1[0-5]_*,
reports/tables/shap_importance.* -- and never opens an existing v1.0-results
artifact. `_assert_writable` enforces that at runtime rather than trusting it:
the PreToolUse freeze hook guards Edit/Write tool calls, not scripts.

Determinism: TreeSHAP with no background dataset is exact and has no random
component, so repeated runs are bit-identical. Seed 42 is still forced through
the model wrappers.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: this runs unattended, never in a GUI session

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.loader import BenchmarkLoader, load_config
from src.evaluation.walk_forward import load_evaluation_config
from src.features.pipeline import build_features, daily_target
from src.interpretability.shap_analysis import (
    FEATURE_GROUPS,
    fit_interpretation_models,
    group_importance,
    interpretation_train_days,
    regime_split,
    shap_values_daily,
    shap_values_hourly,
    split_boundary,
)
from src.models import load_models_config
from src.models.daily import DailyLightGBMModel
from src.models.lgbm import LightGBMModel

INTERP_DIR = REPO_ROOT / "models" / "interpretation"
CACHE_DIR = REPO_ROOT / "data" / "processed" / "shap"
# A truncated smoke run (--limit) writes here instead, so it can never replace
# the committed artifacts behind figures 10-15. The captions interpolate their
# own statistics, so a smoke run's output stays truthful -- but it would still
# silently become the thing the thesis figures were drawn from.
SMOKE_DIR = CACHE_DIR / "_smoke"
FIG_DIR = REPO_ROOT / "reports" / "figures"
TAB_DIR = REPO_ROOT / "reports" / "tables"

# Every path this script is permitted to create. Anything else is a bug, and
# an unguarded one would silently overwrite a frozen result.
WRITABLE_PREFIXES = (INTERP_DIR, CACHE_DIR)
WRITABLE_FILES = tuple(
    FIG_DIR / name
    for name in (
        "10_shap_global_importance_hourly.png",
        "11_shap_beeswarm_hourly.png",
        "12_shap_hour_profile.png",
        "13_shap_calm_vs_stressed.png",
        "14_shap_hourly_vs_daily.png",
        "15_shap_waterfall_case_study.png",
    )
) + tuple(TAB_DIR / f"shap_importance.{ext}" for ext in ("tex", "csv"))

# The hour whose beeswarm goes in the thesis: the evening peak, where the
# price-formation story is most pronounced.
BEESWARM_HOUR = 18

ATTRIBUTION = "Data: Lago et al. (2021) open EPEX-DE benchmark via epftoolbox."

# --------------------------------------------------------------------------
# Persian figure labels (thesis review, 2026-09-20)
# --------------------------------------------------------------------------
# The examiner asked that the axis/legend labels carry standard power-
# engineering terms instead of the raw python identifiers (exog_2_D0_h17 and
# friends). Every feature name goes through feature_label_fa(), which RAISES on
# a name it does not know, so a raw identifier can never reach a figure.
#
# Rendering (re-verified 2026-09-24 by drawing the same strings four ways):
# matplotlib shapes and bidi-orders Persian by itself. arabic_reshaper +
# python-bidi's get_display() reorders a second time and MIRRORS the text, so
# they are deliberately not used (see _fa below).
#
# This affects LABELS ONLY. No cached SHAP value, no model and no number is
# touched; `--figures-only` redraws from the committed cache.
PERSIAN_FIGURES = True
# B Nazanin (the thesis body face) first, Tahoma as matplotlib's per-glyph
# fallback (matplotlib >= 3.6) for the Latin that remains (SHAP, LightGBM,
# f(x)): B Nazanin has no Latin letters. B Nazanin draws ASCII digits as Persian
# digits, so tick labels and interpolated numbers render in Persian too.
PERSIAN_FONT_CANDIDATES = ("B Nazanin", "Tahoma", "DejaVu Sans")

# Supervisor mapping, confirmed against src/data/loader.py:
# exog_1 = day-ahead load forecast, exog_2 = day-ahead wind + solar forecast.
_EXOG_FA = {"1": "پیش‌بینی بار مصرفی", "2": "پیش‌بینی تولید تجدیدپذیر"}
# dow_0..dow_6 are pandas dayofweek (0 = Monday), src/features/pipeline.py.
_DOW_FA = ("دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه")
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# v08 (2026-11-02): figures 10-13 are drawn at the size they print, 0.85\textwidth
# (sections/4-6-shap.tex), with 8-9.5 pt text (scripts/figures/print_style.py);
# drawn at 7.5-9 in and scaled down they printed at about 4-7 pt. Appearance only.
sys.path.insert(0, str(REPO_ROOT / "scripts" / "figures"))
from print_style import RC as PRINT_RC  # noqa: E402
from print_style import LABEL_PT, TICK_PT, TITLE_PT, printed_width_in  # noqa: E402

SHAP_FIG_W = printed_width_in(0.85)


def _print_size(fn):
    """Draw `fn`'s figure under the print-size rc, scoped to that call only."""
    import functools

    @functools.wraps(fn)
    def wrapped(*args, **kwargs):
        with plt.rc_context(PRINT_RC):
            return fn(*args, **kwargs)
    return wrapped
_FA_MONTHS = ("ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن",
              "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر")


def fa_int(n: int) -> str:
    """Integer in Persian digits, no leading zero."""
    return str(int(n)).translate(_FA_DIGITS)


def fa_date(iso: str) -> str:
    """'2016-01-04' -> '۴ ژانویه ۲۰۱۶'."""
    d = pd.Timestamp(iso)
    return f"{fa_int(d.day)} {_FA_MONTHS[d.month - 1]} {fa_int(d.year)}"


def _days_before(k: int) -> str:
    return "روز قبل" if k == 1 else f"{fa_int(k)} روز قبل"


def feature_label_fa(name: str) -> str:
    """Persian engineering label for a feature or feature-family identifier.

    price_D-k[_hHH] -> «قیمت محقق‌شده (k) روز قبل[ – ساعت H]»
    exog_1/2_D0[_hHH] -> «پیش‌بینی بار مصرفی / تولید تجدیدپذیر – [ساعت H ]روز هدف»
    exog_1/2_D-k[_hHH] -> «… – [ساعت H، ](k) روز قبل»
    dow -> «متغیر روزهای هفته»; dow_i -> the weekday name
    Anything else raises: a raw name must never reach a figure.
    """
    m = re.fullmatch(r"price_D-(\d+)(?:_h(\d+))?", name)
    if m:
        label = f"قیمت محقق‌شده {_days_before(int(m.group(1)))}"
        return label if m.group(2) is None else f"{label} – ساعت {fa_int(m.group(2))}"
    m = re.fullmatch(r"exog_([12])_D(0|-\d+)(?:_h(\d+))?", name)
    if m:
        base, day, hour = _EXOG_FA[m.group(1)], int(m.group(2)), m.group(3)
        when = "روز هدف" if day == 0 else _days_before(-day)
        if hour is None:
            return f"{base} – {when}"
        sep = " " if day == 0 else "، "
        return f"{base} – ساعت {fa_int(hour)}{sep}{when}"
    if name == "dow":
        return "متغیر روزهای هفته"
    m = re.fullmatch(r"dow_([0-6])", name)
    if m:
        return f"روز هفته: {_DOW_FA[int(m.group(1))]}"
    raise ValueError(f"feature_label_fa: no Persian label for feature {name!r}")


def _fa(text: str) -> str:
    """Persian label passthrough.

    Deliberately a no-op. Matplotlib's text stack already does BOTH Arabic
    shaping (joined letter forms) and the bidi reordering for these labels,
    provided the font carries the glyphs -- verified 2026-09-20 by rendering
    the same string four ways. Running it through arabic_reshaper +
    python-bidi's get_display() reorders it a SECOND time and the label comes
    out mirrored, which is what the first regenerated figures showed.

    Kept as a named hook so the intent is visible at each call site and so a
    renderer that does need pre-shaping can be handled in one place.
    """
    return text


def _fa_feature(name: str) -> str:
    return _fa(feature_label_fa(name))


def _apply_persian_font() -> None:
    if not PERSIAN_FIGURES:
        return
    import matplotlib.font_manager as fm

    available = {f.name for f in fm.fontManager.ttflist}
    chosen = [n for n in PERSIAN_FONT_CANDIDATES if n in available]
    if chosen:
        # The list itself, not the "sans-serif" alias: only an explicit family
        # list enables matplotlib's per-glyph fallback (B Nazanin lacks the en
        # dash and Latin letters; Tahoma supplies them).
        plt.rcParams["font.family"] = list(chosen)
        plt.rcParams["font.sans-serif"] = list(chosen)
        plt.rcParams["axes.unicode_minus"] = False


def _rel(path: Path) -> str:
    try:
        return str(Path(path).relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _assert_writable(path: Path) -> Path:
    """Refuse to write anywhere outside this script's own new namespace.

    The freeze hook intercepts Edit/Write TOOL calls, not scripts, so a script
    is exactly the thing that can still clobber a frozen artifact. This makes
    that impossible here rather than merely unlikely.
    """
    path = Path(path).resolve()
    for prefix in WRITABLE_PREFIXES:
        if path == prefix.resolve() or prefix.resolve() in path.parents:
            return path
    if path in {p.resolve() for p in WRITABLE_FILES}:
        return path
    raise RuntimeError(
        f"run_shap: refusing to write {_rel(path)} -- outside the interpretability "
        "namespace. v1.0-results artifacts are frozen; this script only creates "
        "models/interpretation/, data/processed/shap/, figures 10-15 and "
        "reports/tables/shap_importance.*"
    )


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    _assert_writable(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path)
    print(f"  wrote {_rel(path)}")


def _savefig(fig, path: Path) -> None:
    _assert_writable(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  wrote {_rel(path)}")


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------
def load_features() -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    data_cfg = load_config()
    df_train, df_test = BenchmarkLoader(data_cfg).load()
    boundary = split_boundary(df_test)
    X, Y = build_features(pd.concat([df_train, df_test]))
    return X, Y, boundary


# --------------------------------------------------------------------------
# stage 1: fit the interpretation-only models
# --------------------------------------------------------------------------
def fit_interpretation() -> None:
    X, Y, boundary = load_features()
    calib = int(load_evaluation_config()["walk_forward"]["calibration_window_days"])
    train_days = interpretation_train_days(X.index, boundary, calib)

    print(
        f"interpretation fit on {len(train_days)} days: "
        f"{train_days.min().date()} -> {train_days.max().date()} "
        f"(test opens {boundary.date()})"
    )

    hourly, daily = fit_interpretation_models(X, Y, train_days, load_models_config())

    INTERP_DIR.mkdir(parents=True, exist_ok=True)
    for name, model in (("lightgbm", hourly), ("daily_lightgbm", daily)):
        path = _assert_writable(INTERP_DIR / name)
        model.save(path)
        print(f"  saved {name} -> {_rel(path)}")

    meta = {
        "purpose": "SHAP interpretation only (thesis 4-6); NOT a results artifact",
        "train_start": str(train_days.min().date()),
        "train_end": str(train_days.max().date()),
        "n_train_days": int(len(train_days)),
        "calibration_window_days": calib,
        "test_boundary": str(boundary.date()),
        "n_features": int(X.shape[1]),
    }
    meta_path = _assert_writable(INTERP_DIR / "metadata.json")
    meta_path.write_text(json.dumps(meta, indent=2))
    print(f"  wrote {_rel(meta_path)}")


def load_interpretation_models() -> tuple[LightGBMModel, DailyLightGBMModel, dict]:
    meta_path = INTERP_DIR / "metadata.json"
    if not meta_path.exists():
        raise FileNotFoundError(
            f"{_rel(meta_path)} not found -- run `run_shap.py --fit` first. The "
            "interpretation models are deliberately not committed (models/ is "
            "gitignored); the fit is deterministic and takes under a minute."
        )
    meta = json.loads(meta_path.read_text())
    models_cfg = load_models_config()
    hourly = LightGBMModel(models_cfg["lightgbm"]).load(INTERP_DIR / "lightgbm")
    daily = DailyLightGBMModel(models_cfg["daily_lightgbm"]).load(
        INTERP_DIR / "daily_lightgbm"
    )
    return hourly, daily, meta


def assert_explained_days_unseen(train_end: pd.Timestamp, first_explained: pd.Timestamp) -> None:
    """Runtime restatement of the guarantee the unit tests pin.

    Cheap, and it is the single property that makes every figure in 4-6
    defensible. It lives here as well as in the tests because the tests
    check the windowing FUNCTION, while this checks the artifacts actually
    on disk -- a stale models/interpretation/ from an older config could
    satisfy the former and violate the latter.
    """
    train_end, first_explained = pd.Timestamp(train_end), pd.Timestamp(first_explained)
    if train_end >= first_explained:
        raise RuntimeError(
            f"run_shap: interpretation model trained through {train_end.date()} but "
            f"the first explained day is {first_explained.date()} -- the explained "
            "days must be strictly unseen. Refusing to produce in-sample figures. "
            "Re-run `run_shap.py --fit` if the split moved."
        )


def assert_windows_disjoint(train_days: pd.Index, explained_days: pd.Index) -> None:
    """No explained day may appear in the training window, as a SET.

    Comparing only `train_end` against the first explained day is sufficient
    only while both windows are contiguous and adjacent. That is true today
    and silently stops being true if the feature index ever gains a gap, so
    the property is checked directly rather than inferred from two scalars.
    """
    overlap = pd.DatetimeIndex(train_days).intersection(pd.DatetimeIndex(explained_days))
    if len(overlap):
        raise RuntimeError(
            f"run_shap: {len(overlap)} day(s) appear in BOTH the interpretation "
            f"training window and the explained set (first: {overlap[0].date()}) "
            "-- these attributions would be in-sample. Refusing."
        )


# --------------------------------------------------------------------------
# stage 2: compute + cache
# --------------------------------------------------------------------------
def compute(x_limit: int | None = None) -> dict:
    """Compute SHAP over the test days and cache every summary a figure needs.

    Only summaries are cached, never the full (24, n_days, 247) tensor: the
    tensor is ~35 MB of float64 that nothing downstream reads twice, and
    data/processed is a partially-tracked tree where a large binary would be
    easy to commit by accident.
    """
    hourly, daily, meta = load_interpretation_models()
    X, Y, boundary = load_features()

    train_end = pd.Timestamp(meta["train_end"])
    train_start = pd.Timestamp(meta["train_start"])
    test_days = X.index[X.index >= boundary]
    if x_limit:
        test_days = test_days[:x_limit]

    assert_explained_days_unseen(train_end, test_days.min())
    assert_windows_disjoint(
        X.index[(X.index >= train_start) & (X.index <= train_end)], test_days
    )

    X_test = X.loc[test_days]
    print(
        f"explaining {len(test_days)} test days "
        f"({test_days.min().date()} -> {test_days.max().date()}), "
        f"{X_test.shape[1]} features"
    )

    threshold = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    regimes = regime_split(Y, threshold).loc[test_days]
    calm = regimes == "calm"
    stressed = regimes == "stressed"
    print(
        f"  regimes at {threshold} EUR/MWh: {int(calm.sum())} calm, "
        f"{int(stressed.sum())} stressed"
    )

    hourly_res = shap_values_hourly(hourly, X_test)
    daily_res = shap_values_daily(daily, X_test)
    columns = list(X_test.columns)

    # group x hour: the heatmap, and the source of the hourly column of every
    # other figure (averaged over hours).
    by_hour = pd.DataFrame(
        {h: group_importance(res.values, columns) for h, res in hourly_res.items()}
    )
    by_hour.columns.name = "hour"
    by_hour.index.name = "feature_group"

    def _grouped(res_values: np.ndarray, mask: pd.Series) -> pd.Series:
        return group_importance(res_values[mask.to_numpy()], columns)

    splits = pd.DataFrame(
        {
            "hourly_all": by_hour.mean(axis=1),
            "hourly_calm": pd.concat(
                [_grouped(r.values, calm) for r in hourly_res.values()], axis=1
            ).mean(axis=1),
            "hourly_stressed": pd.concat(
                [_grouped(r.values, stressed) for r in hourly_res.values()], axis=1
            ).mean(axis=1),
            "daily_all": group_importance(daily_res.values, columns),
            "daily_calm": _grouped(daily_res.values, calm),
            "daily_stressed": _grouped(daily_res.values, stressed),
        }
    )
    splits.index.name = "feature_group"

    # Beeswarm source: top-20 raw features at the evening peak, with the
    # feature VALUES alongside (the beeswarm colours by feature value).
    peak = hourly_res[BEESWARM_HOUR]
    top20 = peak.mean_abs().sort_values(ascending=False).head(20).index.tolist()
    idx = [columns.index(c) for c in top20]
    beeswarm = pd.DataFrame(peak.values[:, idx], index=test_days, columns=top20)
    beeswarm_data = X_test[top20]

    # Waterfall source: the day the MODEL itself called highest, explained by
    # the daily arm.
    #
    # Deliberately not the highest realized baseload. Selecting the argmax of
    # the OUTCOME and then captioning the figure "the model under-forecasts
    # the extreme" is circular: regression to the mean alone guarantees that
    # any well-calibrated forecast sits below the outcome-argmax, so such a
    # figure cannot fail to show under-forecasting whatever the model does,
    # and is therefore no evidence for the claim. Selecting by the model's own
    # prediction asks the question a waterfall actually answers -- what drove
    # this forecast -- and uses no test-period outcome at all.
    daily_prediction = pd.Series(
        daily_res.values.sum(axis=1) + daily_res.expected_value, index=test_days
    )
    baseload = daily_target(Y.loc[test_days])
    case_day = daily_prediction.idxmax()
    w_pos = list(test_days).index(case_day)

    # The under-forecasting claim is instead backed by an aggregate over the
    # top-decile baseload days, which is not selection-fragile the way a
    # single argmax day is.
    top_decile = baseload >= baseload.quantile(0.9)
    top_decile_bias = float(
        (daily_prediction[top_decile] - baseload[top_decile]).mean()
    )
    waterfall = pd.DataFrame(
        {
            "shap_value": daily_res.values[w_pos],
            "feature_value": X_test.iloc[w_pos].to_numpy(),
        },
        index=columns,
    )
    waterfall.index.name = "feature"

    out_dir = SMOKE_DIR if x_limit else CACHE_DIR
    if x_limit:
        print(f"  --limit is set: writing to {_rel(out_dir)}, NOT the thesis cache")

    _write_csv(by_hour, out_dir / "group_by_hour.csv")
    _write_csv(splits, out_dir / "group_importance_splits.csv")
    _write_csv(beeswarm, out_dir / f"beeswarm_h{BEESWARM_HOUR:02d}_shap.csv")
    _write_csv(beeswarm_data, out_dir / f"beeswarm_h{BEESWARM_HOUR:02d}_data.csv")
    _write_csv(waterfall, out_dir / "waterfall_case_study.csv")

    facts = {
        "n_test_days": int(len(test_days)),
        "test_start": str(test_days.min().date()),
        "test_end": str(test_days.max().date()),
        "n_calm": int(calm.sum()),
        "n_stressed": int(stressed.sum()),
        "threshold": threshold,
        "train_start": meta["train_start"],
        "train_end": meta["train_end"],
        "n_train_days": meta["n_train_days"],
        "beeswarm_hour": BEESWARM_HOUR,
        "waterfall_day": str(pd.Timestamp(case_day).date()),
        "waterfall_selection": "highest predicted daily baseload (no outcome used)",
        "waterfall_baseload": float(baseload.loc[case_day]),
        "waterfall_prediction": float(daily_prediction.loc[case_day]),
        "waterfall_regime": str(regimes.loc[case_day]),
        "top_decile_bias": top_decile_bias,
        "n_top_decile": int(top_decile.sum()),
        "daily_expected_value": float(daily_res.expected_value),
    }
    facts_path = _assert_writable(out_dir / "facts.json")
    facts_path.write_text(json.dumps(facts, indent=2))
    print(f"  wrote {_rel(facts_path)}")
    return facts


def load_cache() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    def _read(name: str) -> pd.DataFrame:
        path = CACHE_DIR / name
        if not path.exists():
            raise FileNotFoundError(
                f"{_rel(path)} not found -- run `run_shap.py` without --figures-only "
                "to compute the SHAP cache first."
            )
        return pd.read_csv(path, index_col=0)

    by_hour = _read("group_by_hour.csv")
    by_hour.columns = [int(c) for c in by_hour.columns]
    splits = _read("group_importance_splits.csv")
    beeswarm = _read(f"beeswarm_h{BEESWARM_HOUR:02d}_shap.csv")
    beeswarm_data = _read(f"beeswarm_h{BEESWARM_HOUR:02d}_data.csv")
    waterfall = _read("waterfall_case_study.csv")
    facts = json.loads((CACHE_DIR / "facts.json").read_text())
    return by_hour, splits, beeswarm, beeswarm_data, waterfall, facts


# --------------------------------------------------------------------------
# stage 3: figures
# --------------------------------------------------------------------------
def _order(series: pd.Series) -> pd.Series:
    return series.sort_values(ascending=True)


@_print_size
def figure_global_importance(splits: pd.DataFrame, facts: dict) -> None:
    imp = _order(splits["hourly_all"])
    fig, ax = plt.subplots(figsize=(SHAP_FIG_W, 3.6))
    ax.barh([_fa_feature(i) for i in imp.index], imp.to_numpy(), color="#2b6cb0")
    ax.set_xlabel(_fa("میانگین قدرمطلق مقدار شپلی (یورو بر مگاوات‌ساعت)"))
    ax.set_ylabel(_fa("خانواده ویژگی"))
    ax.set_title(
        _fa("اهمیت سراسری خانواده‌های ویژگی در مدل ساعتی LightGBM")
        + "\n"
        + _fa(f"{fa_int(facts['n_test_days'])} روز آزمون دیده‌نشده "
              f"({fa_date(facts['test_start'])} تا {fa_date(facts['test_end'])})"),
        fontsize=TITLE_PT,
    )
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()  # v08: keep the Persian labels inside the printed width
    _savefig(fig, FIG_DIR / "10_shap_global_importance_hourly.png")


@_print_size
def figure_beeswarm(beeswarm: pd.DataFrame, beeswarm_data: pd.DataFrame, facts: dict) -> None:
    import shap

    expl = shap.Explanation(
        values=beeswarm.to_numpy(),
        data=beeswarm_data.to_numpy(),
        feature_names=[_fa_feature(c) for c in beeswarm.columns],
    )
    shap.plots.beeswarm(expl, max_display=20, show=False, color_bar_label=_fa("مقدار ویژگی"))
    fig = plt.gcf()
    # all 20 features kept; the figure is made taller instead (v08 rule 5)
    fig.set_size_inches(SHAP_FIG_W, 6.6)
    # shap draws the colour bar last, with two ticks labelled Low / High.
    cbar_ax = fig.axes[-1]
    cbar_ax.set_yticks(cbar_ax.get_yticks()[:2])
    cbar_ax.set_yticklabels([_fa("کم"), _fa("زیاد")])
    ax = fig.axes[0]
    ax.set_xlabel(_fa("مقدار شپلی (یورو بر مگاوات‌ساعت)"), fontsize=LABEL_PT)
    ax.set_title(
        _fa(f"سهم ویژگی‌ها در ساعت {fa_int(facts['beeswarm_hour'])} (اوج عصرگاهی)")
        + "\n"
        + _fa(f"بیست ویژگی برتر، {fa_int(facts['n_test_days'])} روز آزمون دیده‌نشده"),
        fontsize=TITLE_PT,
    )
    # shap sets its own 11-13 pt sizes; bring every label to the print sizes
    ax.tick_params(labelsize=TICK_PT)
    cbar_ax.tick_params(labelsize=TICK_PT)
    cbar_ax.yaxis.label.set_size(LABEL_PT)
    fig.tight_layout()  # v08: keep the Persian labels inside the printed width
    _savefig(fig, FIG_DIR / "11_shap_beeswarm_hourly.png")


@_print_size
def figure_hour_profile(by_hour: pd.DataFrame, facts: dict) -> None:
    ordered = by_hour.loc[[g for g in FEATURE_GROUPS if g in by_hour.index]]
    fig, ax = plt.subplots(figsize=(SHAP_FIG_W, 3.7))
    im = ax.imshow(ordered.to_numpy(), aspect="auto", cmap="viridis")
    # v09: at print size the 24 hour labels ran into each other (10-23); label every
    # second hour. All 24 cells, the colour scale and the limits are unchanged.
    ax.set_xticks(range(0, len(ordered.columns), 2))
    ax.set_xticklabels([fa_int(h) for h in list(ordered.columns)[::2]], fontsize=TICK_PT)
    ax.set_yticks(range(len(ordered.index)))
    ax.set_yticklabels([_fa_feature(i) for i in ordered.index], fontsize=TICK_PT)
    ax.set_xlabel(_fa("ساعت روز هدف"))
    ax.set_ylabel(_fa("خانواده ویژگی"))
    ax.set_title(
        _fa("اهمیت خانواده‌های ویژگی به تفکیک ساعت در مدل ساعتی")
        + "\n"
        + _fa(f"{fa_int(facts['n_test_days'])} روز آزمون دیده‌نشده")
    )
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label(_fa("میانگین قدرمطلق مقدار شپلی (یورو بر مگاوات‌ساعت)"), fontsize=8.5)
    fig.tight_layout()  # v08: keep the Persian labels inside the printed width
    _savefig(fig, FIG_DIR / "12_shap_hour_profile.png")


@_print_size
def figure_calm_vs_stressed(splits: pd.DataFrame, facts: dict) -> None:
    order = _order(splits["hourly_all"]).index
    calm = splits.loc[order, "hourly_calm"]
    stressed = splits.loc[order, "hourly_stressed"]

    y = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(SHAP_FIG_W, 4.2))
    ax.barh(y - 0.2, calm.to_numpy(), height=0.4,
            label=_fa(f"آرام ({fa_int(facts['n_calm'])} روز)"), color="#2b6cb0")
    ax.barh(y + 0.2, stressed.to_numpy(), height=0.4,
            label=_fa(f"پرتنش ({fa_int(facts['n_stressed'])} روز)"), color="#c05621")
    ax.set_yticks(y)
    ax.set_yticklabels([_fa_feature(i) for i in order])
    ax.set_xlabel(_fa("میانگین قدرمطلق مقدار شپلی (یورو بر مگاوات‌ساعت)، میانگین ۲۴ مدل ساعتی"))
    ax.set_ylabel(_fa("خانواده ویژگی"))
    ax.set_title(
        _fa("اهمیت ویژگی‌ها به تفکیک رژیم بازار در مدل ساعتی LightGBM")
        + "\n"
        + _fa(f"رژیم بر پایه قیمت اوج روز قبل نسبت به آستانه "
              f"{facts['threshold']:.2f} یورو بر مگاوات‌ساعت")
    )
    ax.legend()
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()  # v08: keep the Persian labels inside the printed width
    _savefig(fig, FIG_DIR / "13_shap_calm_vs_stressed.png")


@_print_size
def figure_hourly_vs_daily(splits: pd.DataFrame, facts: dict) -> None:
    order = _order(splits["hourly_all"]).index
    hourly = splits.loc[order, "hourly_all"]
    daily = splits.loc[order, "daily_all"]

    y = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(SHAP_FIG_W, 4.2))  # v09: printed size
    ax.barh(y - 0.2, hourly.to_numpy(), height=0.4,
            label=_fa("افق ساعتی (۲۴ مدل تک‌ساعتی)"), color="#2b6cb0")
    ax.barh(y + 0.2, daily.to_numpy(), height=0.4,
            label=_fa("افق روزانه (مدل مستقیم بار پایه)"), color="#276749")
    ax.set_yticks(y)
    ax.set_yticklabels([_fa_feature(i) for i in order])
    ax.set_xlabel(_fa("میانگین قدرمطلق مقدار شپلی (یورو بر مگاوات‌ساعت)"))
    ax.set_ylabel(_fa("خانواده ویژگی"))
    ax.set_title(
        _fa("مقایسه سهم ویژگی‌ها در افق ساعتی و افق روزانه مستقیم، مدل LightGBM")
        + "\n"
        + _fa(f"{fa_int(facts['n_test_days'])} روز آزمون دیده‌نشده (پرسش چهارم پژوهش)")
    )
    ax.legend()
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()  # v09: keep the Persian labels inside the printed width
    _savefig(fig, FIG_DIR / "14_shap_hourly_vs_daily.png")


_REGIME_FA = {"stressed": "پرتنش", "calm": "آرام"}


@_print_size
def figure_waterfall(waterfall: pd.DataFrame, facts: dict) -> None:
    import shap

    # shap draws each row twice (a grey "value = name" string and a black name
    # overlay) and aligns the two as left-to-right text, so Persian names collide
    # with the value. Instead: no `data` (one label layer only) and the feature
    # value written into the Persian label itself, so nothing is lost.
    # One decimal keeps the labels short enough that the figure, at text width,
    # stays legible (three decimals pushed it to 3614 px and ~5 pt labels).
    def _value(v: float) -> str:
        return f"{v:.1f}"

    labels = [
        _fa(f"{feature_label_fa(i)} (مقدار: {_value(v)})")
        for i, v in zip(waterfall.index, waterfall["feature_value"].to_numpy())
    ]
    expl = shap.Explanation(
        values=waterfall["shap_value"].to_numpy(),
        base_values=facts["daily_expected_value"],
        feature_names=labels,
    )
    shap.plots.waterfall(expl, max_display=15, show=False)
    fig = plt.gcf()
    # v09: drawn at the printed size (0.85\textwidth); all 14 features plus the
    # "other features" row kept, the figure made taller instead of dropping rows.
    fig.set_size_inches(SHAP_FIG_W, 5.4)
    for ax in fig.axes:
        ax.tick_params(labelsize=TICK_PT)
    # shap writes the bar values at 12 pt (about 4 pt once scaled): print size
    for txt in fig.axes[0].texts:
        txt.set_fontsize(TICK_PT)
    # shap's Latin f(x) / E[f(X)] axis labels -> Persian. shap draws the name and
    # its value as two ticks a hair apart; right-to-left they collide, so the value
    # (shap's own string: same number, same precision) joins the name in ONE label.
    _FX = {"$f(x)$": "پیش‌بینی مدل", "\n$E[f(X)]$": "\nمیانگین پیش‌بینی‌ها"}
    for ax in fig.axes[1:]:
        labels = [t.get_text() for t in ax.get_xticklabels()]
        if len(labels) == 2 and labels[0] in _FX:
            value = labels[1].replace("$", "").replace("\n", "").replace(" = ", "").strip()
            ax.set_xticklabels([f"{_FX[labels[0]]} = {value}", ""], fontsize=LABEL_PT)
    # shap chose white-inside-the-bar vs outside at 12 pt; at print size a white
    # value that no longer fits inside its bar moves past the bar tip in the bar
    # colour (same text, same number).
    ax0 = fig.axes[0]
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bars = [pt for pt in ax0.patches if hasattr(pt, "get_xy") and np.ndim(pt.get_xy()) == 2]
    for txt in ax0.texts:
        if matplotlib.colors.to_hex(txt.get_color()) != "#ffffff":
            continue
        tb = txt.get_window_extent(renderer)
        ty = txt.get_position()[1]
        for bar in bars:
            xy = np.asarray(bar.get_xy())
            if xy[:, 1].min() <= ty <= xy[:, 1].max():
                bb = bar.get_window_extent(renderer)
                if tb.width > 0.75 * bb.width:  # the arrow tip leaves ~3/4 usable
                    txt.set_x(xy[:, 0].max() + 0.15)
                    txt.set_ha("left")
                    txt.set_color(bar.get_facecolor())
                break
    # The title states the miss, it does not hide it: attribution explains what
    # the model DID, not what was right (see the 2026-09-20 note in git history).
    # shap labels the collapsed tail "N other features" on every twin axis.
    for ax in fig.axes:
        ticks = [t.get_text() for t in ax.get_yticklabels()]
        if any(re.fullmatch(r"\d+ other features", s) for s in ticks):
            ax.set_yticklabels([
                _fa(f"{fa_int(s.split()[0])} ویژگی دیگر")
                if re.fullmatch(r"\d+ other features", s) else s
                for s in ticks
            ])
    # v09: one line (was three). It still states the miss: attribution explains what
    # the model DID, not what was right (see the 2026-09-20 note in git history).
    plt.title(
        _fa(f"{fa_date(facts['waterfall_day'])} (رژیم {_REGIME_FA[facts['waterfall_regime']]}): "
            f"پیش‌بینی {facts['waterfall_prediction']:.1f} در برابر محقق‌شده "
            f"{facts['waterfall_baseload']:.1f} یورو بر مگاوات‌ساعت"),
        fontsize=TITLE_PT,
        pad=22,
    )
    fig.tight_layout()
    _savefig(fig, FIG_DIR / "15_shap_waterfall_case_study.png")


# --------------------------------------------------------------------------
# stage 4: table
# --------------------------------------------------------------------------
def export_table(splits: pd.DataFrame, facts: dict) -> None:
    shown = splits[["hourly_calm", "hourly_stressed", "daily_calm", "daily_stressed"]].copy()
    shown.columns = ["Hourly calm", "Hourly stressed", "Daily calm", "Daily stressed"]
    shown = shown.loc[[g for g in FEATURE_GROUPS if g in shown.index]]
    shown.index.name = "Feature family"

    csv_path = _assert_writable(TAB_DIR / "shap_importance.csv")
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    shown.to_csv(csv_path, float_format="%.4f")
    print(f"  wrote {_rel(csv_path)}")

    # Every number in the caption is interpolated, never hand-typed -- the
    # ood_stress.tex caption carried a hand-typed rounding error for exactly
    # this reason (logs/decisions.md 2026-08-05).
    caption = (
        f"Mean |SHAP| attribution per feature family (EUR/MWh), LightGBM, over "
        f"{facts['n_test_days']} unseen test days from {facts['test_start']} to "
        f"{facts['test_end']}. The explained models are interpretation-only fits "
        f"trained on {facts['n_train_days']} days ending {facts['train_end']}, "
        f"strictly before the test period, so no explained day was seen in "
        f"training. Hourly columns average the 24 per-hour models; daily columns "
        f"are the direct baseload model. Regimes follow the ensemble definition "
        f"(previous day's peak above {facts['threshold']:.2f} EUR/MWh): "
        f"{facts['n_calm']} calm and {facts['n_stressed']} stressed days. "
        f"Note that the explained fit is STATIC, held fixed across the whole "
        f"test period, whereas the models behind the chapter's accuracy "
        f"results are recalibrated at every origin; these attributions "
        f"therefore describe a first-origin fit and cannot show drift in "
        f"feature reliance across 2016--2017. {ATTRIBUTION}"
    )
    tex_path = _assert_writable(TAB_DIR / "shap_importance.tex")
    shown.to_latex(
        tex_path,
        float_format="%.2f",
        caption=caption,
        label="tab:shap-importance",
        position="htbp",
        escape=True,
    )
    print(f"  wrote {_rel(tex_path)}")


def make_figures() -> None:
    _apply_persian_font()
    by_hour, splits, beeswarm, beeswarm_data, waterfall, facts = load_cache()
    figure_global_importance(splits, facts)
    figure_beeswarm(beeswarm, beeswarm_data, facts)
    figure_hour_profile(by_hour, facts)
    figure_calm_vs_stressed(splits, facts)
    figure_hourly_vs_daily(splits, facts)
    figure_waterfall(waterfall, facts)
    export_table(splits, facts)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fit", action="store_true", help="fit and save the interpretation-only models"
    )
    parser.add_argument(
        "--figures-only",
        action="store_true",
        help="redraw figures from the existing cache without recomputing SHAP",
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="explain only the first N test days (smoke test)"
    )
    args = parser.parse_args(argv)

    if args.fit:
        fit_interpretation()
        return

    if not args.figures_only:
        compute(x_limit=args.limit)
    make_figures()
    print("\nSHAP run complete (thesis 4-6).")


if __name__ == "__main__":
    # Writing is the binding constraint; new technical output does not
    # move it. Gate is inside the guard on purpose -- at module level it
    # would fire on import and gate the test suite too.
    from src.ledger_gate import require_ledger_progress

    require_ledger_progress(__file__)

    main()

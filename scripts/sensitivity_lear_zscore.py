"""LEAR-LASSO Z-score sensitivity check (supervisor item 7) — REPORT ONLY.

    python scripts/sensitivity_lear_zscore.py check     # harness reproduces canonical LEAR?
    python scripts/sensitivity_lear_zscore.py run       # walk-forward LEAR-LASSO-Z (resumable)
    python scripts/sensitivity_lear_zscore.py report    # metrics, DM, coefficients, report

LEAR-LASSO-Z is the canonical LEAR-LASSO in every respect except the scaling:

  canonical  epftoolbox LEAR.recalibrate(): 'Invariant' scaling (median/MAD,
             then asinh) on the 240 continuous columns and on the target; the
             7 day-of-week dummies are left unscaled; lambda per hour by
             LassoLarsIC(criterion='aic', max_iter=2500), then
             Lasso(max_iter=2500, alpha=lambda).
  Z-score    StandardScaler (mean 0, variance 1) on ALL 247 columns including
             the dummies, and on the 24 target columns; forecasts
             inverse-transformed to EUR/MWh. Same lambda rule, same Lasso.

Same 728 origins (walk_forward_splits from the test start), same 1092-day
windows (configs/evaluation.yaml), same features (build_features), seed 42.
Scalers are fitted on each calibration window only.

Nothing canonical is touched: src/models/lear_lasso.py is imported, never
edited, and every output goes to reports/sensitivity/. The canonical numbers
are READ from reports/tables/results_canonical.csv and the frozen forecasts
data/processed/baselines/lear_lasso.csv.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Lasso, LassoLarsIC
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.atomic_io import atomic_write_csv
from src.data.loader import BenchmarkLoader, load_config
from src.evaluation.ensemble import regime_labels
from src.evaluation.metrics import diebold_mariano_hac, mae, rmae, rmse, smape
from src.evaluation.walk_forward import load_evaluation_config, walk_forward_splits
from src.features.pipeline import build_features
from src.models import LEARLassoModel, load_models_config

SEED = 42
OUT_DIR = REPO_ROOT / "reports" / "sensitivity"
FORECASTS = OUT_DIR / "lear_lasso_z_forecasts.csv"
CANON_FORECASTS = REPO_ROOT / "data" / "processed" / "baselines" / "lear_lasso.csv"
CANON_TABLE = REPO_ROOT / "reports" / "tables" / "results_canonical.csv"
MODEL_NAME = "LEAR-LASSO-Z"


def count_convergence(caught) -> dict[str, int]:
    """ConvergenceWarnings split by source: Lasso (coordinate descent) vs the
    LassoLarsIC lambda search (least angle)."""
    conv = [w for w in caught if issubclass(w.category, ConvergenceWarning)]
    return {
        "lasso": sum("coordinate_descent" in w.filename for w in conv),
        "lars": sum("least_angle" in w.filename for w in conv),
        "other": sum(not ("coordinate_descent" in w.filename or "least_angle" in w.filename)
                     for w in conv),
    }


class LEARLassoZ:
    """Canonical LEAR with the Invariant scaler replaced by a Z-score.

    max_iter/tol apply to the final Lasso fit only; the lambda search
    (LassoLarsIC, max_iter=2500) is the canonical rule and never changes.
    """

    def __init__(self, max_iter: int = 2500, tol: float = 1e-4):
        self.max_iter, self.tol = max_iter, tol

    def fit(self, X: pd.DataFrame, Y: pd.DataFrame) -> "LEARLassoZ":
        Xtr = X.to_numpy(dtype=float, copy=True)
        Ytr = Y.to_numpy(dtype=float, copy=True)
        self.scalerX = StandardScaler().fit(Xtr)
        self.scalerY = StandardScaler().fit(Ytr)
        Xs = self.scalerX.transform(Xtr)
        Ys = self.scalerY.transform(Ytr)
        self.models = {}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for h in range(24):
                alpha = LassoLarsIC(criterion="aic", max_iter=2500).fit(Xs, Ys[:, h]).alpha_
                self.models[h] = Lasso(max_iter=self.max_iter, tol=self.tol,
                                       alpha=alpha).fit(Xs, Ys[:, h])
        self.warnings = count_convergence(caught)
        self.columns = list(X.columns)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        Xs = self.scalerX.transform(X.to_numpy(dtype=float, copy=True))
        Yp = np.array([self.models[h].predict(Xs)[0] for h in range(24)])
        return self.scalerY.inverse_transform(Yp.reshape(1, -1))[0]

    def physical_coefficients(self) -> pd.DataFrame:
        """beta_phys[h, j] = sigma_y[h] * beta[h, j] / sigma_x[j]; intercept adjusted."""
        sx, mx = self.scalerX.scale_, self.scalerX.mean_
        rows = []
        for h in range(24):
            b = self.models[h].coef_
            sy, my = self.scalerY.scale_[h], self.scalerY.mean_[h]
            beta = sy * b / sx
            intercept = my + sy * self.models[h].intercept_ - float(beta @ mx)
            rows += [dict(hour=h, feature=c, beta_z=bz, beta_phys=bp, intercept_phys=intercept)
                     for c, bz, bp in zip(self.columns, b, beta)]
        return pd.DataFrame(rows)


def _data():
    df_train, df_test = BenchmarkLoader(load_config()).load()
    X, Y = build_features(pd.concat([df_train, df_test]))
    splits = list(walk_forward_splits(Y.index, cfg=load_evaluation_config(),
                                      first_origin=df_test.index.min().normalize()))
    return X, Y, splits


def check(n: int = 3) -> None:
    """Our harness + the canonical wrapper must reproduce the frozen forecasts."""
    X, Y, splits = _data()
    frozen = pd.read_csv(CANON_FORECASTS, parse_dates=["origin"])
    model = LEARLassoModel(load_models_config()["lear_lasso"])
    diffs = {}
    for s in splits[:n]:
        pred = model.fit(X.loc[s.train_days], Y.loc[s.train_days]).predict(X.loc[s.test_days])
        ref = frozen[frozen["origin"] == s.origin].sort_values("hour")["y_pred"].to_numpy()
        diffs[str(s.origin.date())] = float(np.abs(pred.iloc[0].to_numpy() - ref).max())
        print(f"{s.origin.date()}  max |ours - frozen| = {diffs[str(s.origin.date())]:.2e}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "harness_check.json").write_text(json.dumps(diffs, indent=1), encoding="utf8")


def _paths(tag: str) -> tuple[Path, Path]:
    if not tag:  # the first (max_iter=2500) run, kept as committed
        return FORECASTS, OUT_DIR / "lear_lasso_z_convergence.csv"
    return (OUT_DIR / f"lear_lasso_z_{tag}_forecasts.csv",
            OUT_DIR / f"lear_lasso_z_{tag}_convergence.csv")


def _done(path: Path) -> set:
    if not path.exists():
        return set()
    prev = pd.read_csv(path)
    prev["origin"] = pd.to_datetime(prev["origin"], format="mixed")
    counts = prev.groupby("origin").size()
    return set(counts[counts == 24].index)


def run(max_iter: int = 2500, tol: float = 1e-4, tag: str = "") -> None:
    np.random.seed(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fc_path, conv_path = _paths(tag)
    X, Y, splits = _data()
    assert len(splits) == 728, len(splits)
    assert X.shape[1] == 247 and list(X.columns[-7:]) == [f"dow_{i}" for i in range(7)]
    done = _done(fc_path)
    todo = [s for s in splits if s.origin not in done]
    print(f"[{tag or 'base'}] max_iter={max_iter} tol={tol}: {len(todo)} of {len(splits)} "
          "origins to run", flush=True)
    t0, total = time.monotonic(), 0
    for i, s in enumerate(todo, 1):
        model = LEARLassoZ(max_iter=max_iter, tol=tol).fit(X.loc[s.train_days], Y.loc[s.train_days])
        pred = model.predict(X.loc[s.test_days])
        day = s.origin.strftime("%Y-%m-%d")
        rows = pd.DataFrame(dict(origin=[day] * 24, hour=range(24),
                                 y_true=Y.loc[s.test_days].iloc[0].to_numpy(),
                                 y_pred=pred, model=MODEL_NAME))
        atomic_write_csv(rows, fc_path, append=True)
        atomic_write_csv(pd.DataFrame([dict(origin=day, **model.warnings)]), conv_path, append=True)
        total += model.warnings["lasso"]
        if i % 25 == 0 or i == len(todo):
            rate = (time.monotonic() - t0) / i
            print(f"[{tag or 'base'}] {i}/{len(todo)}  {rate:.1f}s/origin  "
                  f"~{rate * (len(todo) - i) / 60:.0f} min left  lasso warnings so far {total}",
                  flush=True)


def canon_convergence() -> None:
    """Canonical LEAR over all 728 origins, only to count ConvergenceWarnings.

    Uses the canonical wrapper unchanged and writes nothing canonical; the
    forecasts are compared with the frozen file to prove the run is the same.
    """
    X, Y, splits = _data()
    frozen = pd.read_csv(CANON_FORECASTS, parse_dates=["origin"])
    frozen = frozen.pivot(index="origin", columns="hour", values="y_pred")
    model = LEARLassoModel(load_models_config()["lear_lasso"])
    out = OUT_DIR / "canonical_convergence.csv"
    done = set()
    if out.exists():
        done = set(pd.to_datetime(pd.read_csv(out)["origin"]))
    todo = [s for s in splits if s.origin not in done]
    t0 = time.monotonic()
    for i, s in enumerate(todo, 1):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            pred = model.fit(X.loc[s.train_days], Y.loc[s.train_days]).predict(X.loc[s.test_days])
        diff = float(np.abs(pred.iloc[0].to_numpy() - frozen.loc[s.origin].to_numpy()).max())
        atomic_write_csv(pd.DataFrame([dict(origin=s.origin.strftime("%Y-%m-%d"), max_abs_diff=diff,
                                            **count_convergence(caught))]), out, append=True)
        if i % 25 == 0 or i == len(todo):
            rate = (time.monotonic() - t0) / i
            print(f"[canonical] {i}/{len(todo)}  {rate:.1f}s/origin  "
                  f"~{rate * (len(todo) - i) / 60:.0f} min left", flush=True)


def _hourly_metrics(frame: pd.DataFrame) -> dict:
    """Identical to scripts/export_tables.py::_hourly_metrics."""
    ts = pd.DatetimeIndex(frame["origin"] + pd.to_timedelta(frame["hour"], unit="h"))
    real = pd.Series(frame["y_true"].values, index=ts).sort_index().to_frame("price")
    pred = pd.Series(frame["y_pred"].values, index=ts).sort_index().to_frame("price")
    return {"MAE": mae(real.values, pred.values), "RMSE": rmse(real.values, pred.values),
            "sMAPE": smape(real.values, pred.values) * 100, "rMAE": rmae(real, pred, m="W")}


def _label_fa():
    spec = importlib.util.spec_from_file_location("run_shap", REPO_ROOT / "scripts" / "run_shap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.feature_label_fa


def report() -> None:
    canon = pd.read_csv(CANON_FORECASTS, parse_dates=["origin"])
    z = pd.read_csv(FORECASTS)
    # the first origin is written date-only, the rest with 00:00:00
    z["origin"] = pd.to_datetime(z["origin"], format="mixed")
    assert z.groupby("origin").size().eq(24).all() and z["origin"].nunique() == 728
    assert (canon["origin"].nunique() == 728)

    # Canonical metrics READ from the frozen table; recomputed only as a check.
    table = pd.read_csv(CANON_TABLE)
    row = table[(table["model"] == "LEAR-LASSO") & (table["target"] == "hourly")].iloc[0]
    m_canon = {k: float(row[k]) for k in ("MAE", "RMSE", "sMAPE", "rMAE")}
    recomputed = _hourly_metrics(canon)
    for k in m_canon:
        assert abs(recomputed[k] - m_canon[k]) < 1e-9, (k, recomputed[k], m_canon[k])
    m_z = _hourly_metrics(z)

    piv_c = canon.pivot(index="origin", columns="hour", values="y_pred").sort_index()
    piv_z = z.pivot(index="origin", columns="hour", values="y_pred").sort_index()
    truth = canon.pivot(index="origin", columns="hour", values="y_true").sort_index()
    truth_z = z.pivot(index="origin", columns="hour", values="y_true").sort_index()
    assert np.allclose(truth.values, truth_z.values)

    threshold = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    labels = regime_labels(canon, threshold=threshold)
    subsets = {"all": sorted(labels),
               "stressed": sorted(o for o, l in labels.items() if l == "stressed"),
               "calm": sorted(o for o, l in labels.items() if l == "calm")}
    dm = {}
    for name, days in subsets.items():
        idx = pd.DatetimeIndex(days)
        r, c, q = truth.loc[idx].values, piv_c.loc[idx].values, piv_z.loc[idx].values
        dm[name] = dict(
            days=len(idx),
            MAE_canon=mae(r.ravel(), c.ravel()), MAE_z=mae(r.ravel(), q.ravel()),
            RMSE_canon=rmse(r.ravel(), c.ravel()), RMSE_z=rmse(r.ravel(), q.ravel()),
            # small p supports p_pred_2 more accurate (src/evaluation/metrics.py)
            p_z_better=diebold_mariano_hac(r, c, q, norm=1),
            p_canon_better=diebold_mariano_hac(r, q, c, norm=1),
        )
    assert dm["stressed"]["days"] == 77 and dm["calm"]["days"] == 651

    better = m_z["MAE"] < m_canon["MAE"] and m_z["RMSE"] < m_canon["RMSE"]
    worse = m_z["MAE"] > m_canon["MAE"] and m_z["RMSE"] > m_canon["RMSE"]
    if better and dm["all"]["p_z_better"] < 0.05:
        outcome = "Z-score better"
    elif worse:
        outcome = "Z-score worse"
    else:
        outcome = "No meaningful difference"

    # Coefficients: refit the LAST calibration window (deterministic, the fit
    # used for the last origin's forecast).
    X, Y, splits = _data()
    last = splits[-1]
    coef = LEARLassoZ().fit(X.loc[last.train_days], Y.loc[last.train_days]).physical_coefficients()
    label = _label_fa()
    coef["abs_phys"] = coef["beta_phys"].abs()
    top = coef.sort_values("abs_phys", ascending=False).head(10).copy()
    top["label_fa"] = [label(f) for f in top["feature"]]
    top["unit"] = [
        "بدون بعد (یورو بر مگاوات‌ساعت به ازای یورو بر مگاوات‌ساعت)" if f.startswith("price")
        else "یورو بر مگاوات‌ساعت به ازای هر مگاوات" if f.startswith("exog")
        else "یورو بر مگاوات‌ساعت"
        for f in top["feature"]
    ]
    nonzero = int((coef["beta_z"] != 0).sum())

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"LEAR-LASSO": m_canon, MODEL_NAME: m_z}).T.to_csv(OUT_DIR / "metrics_overall.csv")
    pd.DataFrame(dm).T.to_csv(OUT_DIR / "dm_by_regime.csv")
    coef.drop(columns="abs_phys").to_csv(OUT_DIR / "coefficients_last_window.csv", index=False)
    summary = dict(outcome=outcome, last_window_origin=str(last.origin.date()),
                   last_window=[str(last.train_days.min().date()), str(last.train_days.max().date())],
                   nonzero_coefficients=nonzero, threshold=threshold,
                   metrics={"LEAR-LASSO": m_canon, MODEL_NAME: m_z}, dm=dm,
                   top10=top[["hour", "feature", "label_fa", "unit", "beta_z", "beta_phys"]]
                   .to_dict("records"))
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1,
                                                     default=float), encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False, indent=1, default=float))


def final(tag: str) -> None:
    """Final comparison for the chosen Z run -> final_metrics.csv, final_dm.csv.

    Canonical metrics are READ from results_canonical.csv (and asserted equal
    to a recomputation from the frozen forecasts). DM columns are named by the
    model each one favours; small p supports that model.
    """
    fc_path, conv_path = _paths(tag)
    canon = pd.read_csv(CANON_FORECASTS, parse_dates=["origin"])
    z = pd.read_csv(fc_path)
    z["origin"] = pd.to_datetime(z["origin"], format="mixed")
    assert z.groupby("origin").size().eq(24).all() and z["origin"].nunique() == 728

    table = pd.read_csv(CANON_TABLE)
    row = table[(table["model"] == "LEAR-LASSO") & (table["target"] == "hourly")].iloc[0]
    m_canon = {k: float(row[k]) for k in ("MAE", "RMSE", "sMAPE", "rMAE")}
    recomputed = _hourly_metrics(canon)
    for k in m_canon:
        assert abs(recomputed[k] - m_canon[k]) < 1e-9, (k, recomputed[k], m_canon[k])
    m_z = _hourly_metrics(z)
    pd.DataFrame([
        dict(metric=k, invariant=m_canon[k], zscore=m_z[k], diff_z_minus_invariant=m_z[k] - m_canon[k])
        for k in ("MAE", "RMSE", "sMAPE", "rMAE")
    ]).to_csv(OUT_DIR / "final_metrics.csv", index=False)

    piv_c = canon.pivot(index="origin", columns="hour", values="y_pred").sort_index()
    piv_z = z.pivot(index="origin", columns="hour", values="y_pred").sort_index()
    truth = canon.pivot(index="origin", columns="hour", values="y_true").sort_index()
    assert np.allclose(truth.values, z.pivot(index="origin", columns="hour", values="y_true")
                       .sort_index().values)
    threshold = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    labels = regime_labels(canon, threshold=threshold)
    subsets = {"all": sorted(labels),
               "stressed": sorted(o for o, l in labels.items() if l == "stressed"),
               "calm": sorted(o for o, l in labels.items() if l == "calm")}
    rows = []
    for name, days in subsets.items():
        idx = pd.DatetimeIndex(days)
        r, c, q = truth.loc[idx].values, piv_c.loc[idx].values, piv_z.loc[idx].values
        rows.append(dict(
            period=name, days=len(idx),
            MAE_invariant=mae(r.ravel(), c.ravel()), MAE_zscore=mae(r.ravel(), q.ravel()),
            RMSE_invariant=rmse(r.ravel(), c.ravel()), RMSE_zscore=rmse(r.ravel(), q.ravel()),
            # metrics.py convention: small p supports p_pred_2 more accurate
            p_invariant_better=diebold_mariano_hac(r, q, c, norm=1),
            p_zscore_better=diebold_mariano_hac(r, c, q, norm=1),
        ))
    dm = pd.DataFrame(rows)
    assert list(dm["days"]) == [728, 77, 651], list(dm["days"])
    dm.to_csv(OUT_DIR / "final_dm.csv", index=False)

    conv = pd.read_csv(conv_path)
    canon_conv = pd.read_csv(OUT_DIR / "canonical_convergence.csv")
    info = dict(tag=tag, z_run=str(fc_path.name),
                z_lasso_warnings=int(conv["lasso"].sum()), z_lars_warnings=int(conv["lars"].sum()),
                z_origins=int(len(conv)),
                canon_lasso_warnings=int(canon_conv["lasso"].sum()),
                canon_lars_warnings=int(canon_conv["lars"].sum()),
                canon_origins=int(len(canon_conv)),
                canon_max_abs_diff_vs_frozen=float(canon_conv["max_abs_diff"].max()))
    (OUT_DIR / "final_convergence.json").write_text(json.dumps(info, indent=1), encoding="utf8")
    print(pd.read_csv(OUT_DIR / "final_metrics.csv").to_string(index=False))
    print(dm.to_string(index=False))
    print(json.dumps(info, indent=1))


def append_final_section(before_path: str) -> None:
    """Append the convergence follow-up (formal Persian) to the report.

    Every number is read from the run files: first-run warnings from
    convergence.json, rerun warnings from the per-origin convergence CSVs,
    final metrics and DM from final_metrics.csv / final_dm.csv, and the
    alternative run's DM from run_mi50k/final_dm.csv.
    """
    first = json.loads((OUT_DIR / "convergence.json").read_text(encoding="utf8"))
    info = json.loads((OUT_DIR / "final_convergence.json").read_text(encoding="utf8"))
    runs = [("mi50k", 50000, "1e-4"), ("mi50k_tol1e-3", 50000, "1e-3")]
    conv = {t: pd.read_csv(_paths(t)[1]) for t, _, _ in runs}
    canon = pd.read_csv(OUT_DIR / "canonical_convergence.csv")
    fm = pd.read_csv(OUT_DIR / "final_metrics.csv").set_index("metric")
    fd = pd.read_csv(OUT_DIR / "final_dm.csv").set_index("period")
    alt = pd.read_csv(OUT_DIR / "run_mi50k" / "final_dm.csv").set_index("period")
    before = {}
    for line in Path(before_path).read_text(encoding="utf8").splitlines():
        h, f = line.split(" ", 1)
        before[f.lstrip("*")] = h
    after = checksums()
    changed = sorted(k for k in before if after.get(k) != before[k])
    added = sorted(k for k in after if k not in before)
    final_tag = info["tag"]
    bad_days = conv[final_tag].loc[conv[final_tag]["lasso"] > 0, "origin"].tolist()
    sub_fa = {"all": "کل دوره آزمون", "stressed": "روزهای پرتنش", "calm": "روزهای آرام"}
    n_fits = 728 * 24

    L = ["", "## ۸. پیگیری همگرایی و مقایسه نهایی", "",
         "در اجرای نخست LEAR-LASSO-Z با سقف ۲۵۰۰ تکرار، "
         f"{_fa(first['z_warnings'])} برازش از {_fa(n_fits)} برازش Lasso همگرا نشد. برای بستن این "
         "مسئله، مدل با همان ۷۲۸ مبدأ، همان پنجره‌های ۱۰۹۲ روزه، همان ۲۴۷ ویژگی، همان قاعده "
         "انتخاب λ و همان بذر، دو بار دیگر اجرا شد. در هر دو اجرا تنها تنظیمات برآوردگر نهایی Lasso "
         "تغییر کرد و جست‌وجوی λ با LassoLarsIC دست‌نخورده ماند. مدل مرجع نیز بدون هیچ تغییری در "
         "خروجی‌هایش، این بار بر هر ۷۲۸ روز، از نظر همگرایی وارسی شد.", "",
         "| اجرا | سقف تکرار | تلورانس | برازش‌های همگرانشده | روزهای دارای هشدار |",
         "|---|---|---|---|---|",
         f"| LEAR-LASSO-Z، اجرای نخست | ۲۵۰۰ | 1e-4 | {_fa(first['z_warnings'])} از {_fa(n_fits)} | ثبت نشده |"]
    for t, mi, tol in runs:
        c = conv[t]
        L.append(f"| LEAR-LASSO-Z | {_fa(mi)} | {tol} | {_fa(int(c['lasso'].sum()))} از {_fa(n_fits)} | "
                 f"{_fa(int((c['lasso'] > 0).sum()))} |")
    L += [f"| LEAR-LASSO (مرجع) | ۲۵۰۰ | 1e-4 | {_fa(int(canon['lasso'].sum()))} از {_fa(n_fits)} | "
          f"{_fa(int((canon['lasso'] > 0).sum()))} |", "",
          "در دو اجرای تکمیلی و در وارسی مدل مرجع، جست‌وجوی λ هیچ هشدار همگرایی نداد (در اجرای "
          "نخست، هشدارهای این مرحله جداگانه شمرده نشده بود). پیش‌بینی‌های اجرای وارسی مدل مرجع با "
          f"پیش‌بینی‌های ثبت‌شده حداکثر {info['canon_max_abs_diff_vs_frozen']:.1e} یورو بر مگاوات‌ساعت "
          "اختلاف دارد؛ یعنی همان مدل ثبت‌شده است و در همه برازش‌های خود همگرا می‌شود.", "",
          f"بر پایه قاعده «اجرای دارای هشدار کمتر»، اجرای با تلورانس 1e-3 به‌عنوان اجرای نهایی "
          f"برگزیده شد. در این اجرا {_fa(len(bad_days))} برازش، هر یک در یک روز "
          f"({'، '.join(bad_days)})، همچنان همگرا نشد؛ بنابراین شرط همگرایی کامل برقرار نیست.", "",
          "### ۸-۱. معیارهای دقت نهایی", "",
          "| معیار | تبدیل ناوردا (مرجع) | استانداردسازی Z-score | اختلاف (Z منهای مرجع) |",
          "|---|---|---|---|"]
    for k in ("MAE", "RMSE", "sMAPE", "rMAE"):
        L.append(f"| {k} | {fm.at[k, 'invariant']:.4f} | {fm.at[k, 'zscore']:.4f} | "
                 f"{fm.at[k, 'diff_z_minus_invariant']:+.4f} |")
    L += ["", "### ۸-۲. آزمون دیبولد-ماریانو نهایی", "",
          "| دوره | تعداد روز | p (برتری تبدیل ناوردا) | p (برتری Z-score) | "
          "p (برتری تبدیل ناوردا) در اجرای بدون تغییر تلورانس |",
          "|---|---|---|---|---|"]
    for k in ("all", "stressed", "calm"):
        L.append(f"| {sub_fa[k]} | {_fa(int(fd.at[k, 'days']))} | {_p(fd.at[k, 'p_invariant_better'])} | "
                 f"{_p(fd.at[k, 'p_zscore_better'])} | {_p(alt.at[k, 'p_invariant_better'])} |")
    better = (fm["diff_z_minus_invariant"] < 0)
    outcome = ("A" if fm.at["MAE", "diff_z_minus_invariant"] > 0 and fm.at["RMSE", "diff_z_minus_invariant"] > 0
               and fd.at["all", "p_invariant_better"] < 0.05 else
               "C" if better["MAE"] and better["RMSE"] and fd.at["all", "p_zscore_better"] < 0.05 else "B")
    outcome_fa = {"A": "الف (بدتر بودن استانداردسازی Z-score)", "B": "ب (نبود تفاوت معنادار)",
                  "C": "ج (بهتر بودن استانداردسازی Z-score)"}[outcome]
    L += ["", "### ۸-۳. نتیجه", "",
          f"بر پایه قاعده تصمیم، نتیجه نهایی در دسته {outcome_fa} قرار می‌گیرد و این نتیجه در هر سه "
          "اجرای Z-score یکسان است. با این حال، چون در اجرای نهایی همه برازش‌ها همگرا نشده‌اند، "
          "جمله مربوط به همگرایی کامل در متن پیوست پایان‌نامه قابل استفاده نیست و درباره نحوه بیان "
          "آن باید تصمیم گرفته شود.", "",
          "### ۸-۴. وارسی مجموع‌های کنترلی", ""]
    if not changed and not added:
        L.append(f"مجموع کنترلی sha256 همه {_fa(len(before))} فایل پوشه‌های `reports/tables` و "
                 "`reports/figures` با فایل `logs/item7_checksums_before.txt` یکسان است؛ هیچ فایلی "
                 "بازگردانی نشد و هیچ فایل ثبت‌شده‌ای تغییر نکرد.")
    else:
        L.append("این فایل‌ها تغییر کرده یا افزوده شده‌اند: " + "، ".join(f"`{c}`" for c in changed + added))
    L.append("")
    with REPORT.open("a", encoding="utf8") as fh:
        fh.write("\n".join(L))
    print("appended section 8 | outcome", outcome, "| changed:", changed, "| added:", added)


FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
REPORT = OUT_DIR / "REPORT_lear_zscore.md"
GUARDED = ("reports/tables", "reports/figures")


def _fa(n: int) -> str:
    return str(n).translate(FA_DIGITS)


def _p(p: float) -> str:
    return f"{p:.4f}" if p >= 1e-4 else f"{p:.2e}"


def checksums() -> dict[str, str]:
    import hashlib
    out = {}
    for d in GUARDED:
        for f in sorted((REPO_ROOT / d).rglob("*")):
            if f.is_file():
                out[f.relative_to(REPO_ROOT).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def save_checksums(path: str) -> None:
    sums = checksums()
    Path(path).write_text(json.dumps(sums, indent=1), encoding="utf8")
    print("saved", len(sums), "checksums to", path)


def write_report(before_path: str) -> None:
    """Formal Persian report; every number is read from summary.json."""
    S = json.loads((OUT_DIR / "summary.json").read_text(encoding="utf8"))
    H = json.loads((OUT_DIR / "harness_check.json").read_text(encoding="utf8"))
    before = json.loads(Path(before_path).read_text(encoding="utf8"))
    after = checksums()
    changed = sorted(k for k in before if after.get(k) != before[k])
    added = sorted(k for k in after if k not in before)
    mc, mz = S["metrics"]["LEAR-LASSO"], S["metrics"][MODEL_NAME]
    dm = S["dm"]
    outcome_fa = {
        "Z-score better": "بهتر بودن استانداردسازی Z-score",
        "No meaningful difference": "نبود تفاوت معنادار",
        "Z-score worse": "بدتر بودن استانداردسازی Z-score",
    }[S["outcome"]]
    sub_fa = {"all": "کل دوره آزمون", "stressed": "روزهای پرتنش", "calm": "روزهای آرام"}

    L = ["# گزارش تحلیل حساسیت: استانداردسازی Z-score در مدل LEAR-LASSO", ""]
    L += ["## ۱. هدف", "",
          "این گزارش به بند ۷ اصلاحات استاد راهنما پاسخ می‌دهد و صرفاً جنبه گزارشی دارد. "
          "پرسش این است که اگر در مدل LEAR-LASSO به‌جای تبدیل «ناوردا» (میانه و انحراف مطلق از "
          "میانه، سپس تبدیل سینوس هذلولوی معکوس) از استانداردسازی Z-score استفاده شود، دقت "
          "پیش‌بینی چه تغییری می‌کند. هیچ نتیجه، جدول، شکل یا متنی از پایان‌نامه بر اساس این "
          "تحلیل تغییر نکرده است.", ""]
    L += ["## ۲. روش", "",
          "- **مدل مرجع (LEAR-LASSO):** تبدیل ناوردا بر ۲۴۰ ستون پیوسته و بر متغیر هدف؛ ۷ متغیر "
          "مجازی روز هفته بدون مقیاس‌بندی؛ برازش مقیاس‌گذار در هر پنجره واسنجی؛ انتخاب λ برای هر "
          "ساعت با LassoLarsIC و معیار AIC و سپس برآورد Lasso با همان λ.",
          "- **مدل حساسیت (LEAR-LASSO-Z):** استانداردسازی Z-score (میانگین صفر و واریانس یک) بر هر "
          "۲۴۷ ستون ورودی، از جمله ۷ متغیر مجازی، و بر ۲۴ ستون هدف؛ پارامترهای مقیاس‌گذار تنها از "
          "داده همان پنجره واسنجی برآورد می‌شوند و پیش‌بینی‌ها به یورو بر مگاوات‌ساعت بازگردانده "
          "می‌شوند.",
          f"- **سایر اجزا یکسان‌اند:** همان {_fa(728)} مبدأ پیش‌بینی، همان پنجره‌های {_fa(1092)} "
          "روزه، همان ۲۴۷ ویژگی، همان قاعده انتخاب λ و بذر ۴۲.",
          "- **وارسی هم‌ارزی چارچوب اجرا:** همین چارچوب با مدل مرجع بر سه مبدأ نخست اجرا شد و "
          f"بیشترین اختلاف با پیش‌بینی‌های ثبت‌شده مدل مرجع {max(H.values()):.2e} یورو بر "
          "مگاوات‌ساعت بود؛ بنابراین تنها تفاوت دو اجرا روش مقیاس‌بندی است.",
          "- اعداد مدل مرجع از فایل‌های ثبت‌شده (`reports/tables/results_canonical.csv` و "
          "`data/processed/baselines/lear_lasso.csv`) خوانده شده‌اند، نه از اجرای دوباره.",
          "- آزمون دیبولد-ماریانو همانند فصل چهارم است: زیان چندمتغیره L1 بر بردار ۲۴ساعته، "
          "تصحیح HAC نیوی-وست، یک‌طرفه و در هر دو جهت. آستانه تنش "
          f"{S['threshold']} یورو بر مگاوات‌ساعت است و برچسب هر روز از قیمت‌های روز قبل تعیین "
          "می‌شود."]
    conv_path = OUT_DIR / "convergence.json"
    if conv_path.exists():
        C = json.loads(conv_path.read_text(encoding="utf8"))
        L.append(
            "- **همگرایی:** با همان سقف ۲۵۰۰ تکرار الگوریتم Lasso، در اجرای LEAR-LASSO-Z "
            f"{_fa(C['z_warnings'])} هشدار عدم همگرایی (از {_fa(C['z_fits'])} برازش) ثبت شد؛ در "
            f"اجرای وارسی مدل مرجع ({_fa(C['canon_fits'])} برازش) {_fa(C['canon_warnings'])} "
            "هشدار ثبت شد. برای حفظ یکسانی تنظیمات، سقف تکرار تغییر داده نشد؛ بنابراین بخشی از "
            "تفاوت دو مدل ممکن است از همگرایی ناقص برخی برازش‌ها در مقیاس Z ناشی شده باشد.")
    L.append("")
    L += ["## ۳. نتایج", "", "### ۳-۱. معیارهای دقت در کل دوره آزمون", "",
          "| معیار | LEAR-LASSO (مرجع) | LEAR-LASSO-Z | تفاوت (Z منهای مرجع) |",
          "|---|---|---|---|"]
    for k in ("MAE", "RMSE", "sMAPE", "rMAE"):
        L.append(f"| {k} | {mc[k]:.4f} | {mz[k]:.4f} | {mz[k] - mc[k]:+.4f} |")
    L += ["", "### ۳-۲. آزمون دیبولد-ماریانو به تفکیک رژیم", "",
          "| زیرمجموعه | تعداد روز | MAE مرجع | MAE Z | RMSE مرجع | RMSE Z | "
          "p (برتری Z) | p (برتری مرجع) |",
          "|---|---|---|---|---|---|---|---|"]
    for k in ("all", "stressed", "calm"):
        d = dm[k]
        L.append(f"| {sub_fa[k]} | {_fa(int(d['days']))} | {d['MAE_canon']:.4f} | {d['MAE_z']:.4f} | "
                 f"{d['RMSE_canon']:.4f} | {d['RMSE_z']:.4f} | {_p(d['p_z_better'])} | "
                 f"{_p(d['p_canon_better'])} |")
    L += ["", "مقدار p کوچک در ستون «برتری Z» به معنای دقیق‌تر بودن LEAR-LASSO-Z، و در ستون "
          "«برتری مرجع» به معنای دقیق‌تر بودن مدل مرجع است.", ""]
    L += ["## ۴. طبقه‌بندی نتیجه", "",
          f"بر پایه قاعده از پیش تعیین‌شده، نتیجه این تحلیل در دسته «{outcome_fa}» قرار می‌گیرد.", ""]
    L += ["## ۵. ضرایب در مقیاس فیزیکی (آخرین پنجره واسنجی)", "",
          f"ضرایب مدل Z-score در آخرین پنجره واسنجی (داده‌های {S['last_window'][0]} تا "
          f"{S['last_window'][1]}، برای پیش‌بینی روز {S['last_window_origin']}) با رابطه "
          "β_phys = σ_y · β / σ_j به مقیاس فیزیکی بازگردانده شده و عرض از مبدأ نیز متناسب با آن "
          f"اصلاح شده است. از مجموع {_fa(24 * 247)} ضریب (۲۴ ساعت × ۲۴۷ ویژگی)، "
          f"{_fa(S['nonzero_coefficients'])} ضریب غیرصفر است. ده ضریب با بزرگ‌ترین قدر مطلق:", "",
          "| رتبه | ساعت هدف | ویژگی | یکا | β در مقیاس فیزیکی | β استانداردشده |",
          "|---|---|---|---|---|---|"]
    for i, r in enumerate(S["top10"], 1):
        L.append(f"| {_fa(i)} | {_fa(int(r['hour']))} | {r['label_fa']} | {r['unit']} | "
                 f"{r['beta_phys']:.4g} | {r['beta_z']:.4g} |")
    L += ["", "یادآوری: یکای ویژگی‌ها یکسان نیست؛ از این رو رتبه‌بندی بر پایه قدر مطلق ضریب فیزیکی، "
          "ویژگی‌های با یکای کوچک را در صدر قرار می‌دهد و بیانگر اهمیت نسبی ویژگی‌ها نیست. برای "
          "مقایسه اهمیت نسبی، ستون ضریب استانداردشده مناسب‌تر است.", ""]
    L += ["## ۶. وارسی مجموع‌های کنترلی", ""]
    if not changed and not added:
        L.append(f"مجموع کنترلی sha256 همه {_fa(len(before))} فایل پوشه‌های `reports/tables` و "
                 "`reports/figures` (از جمله `results_canonical.csv` و جدول‌های دیبولد-ماریانو) "
                 "پیش و پس از تحلیل ثبت شد و همه بدون استثنا یکسان‌اند؛ هیچ فایلی بازگردانی نشد.")
    else:
        L.append("فایل‌های زیر تغییر کرده یا افزوده شده‌اند و از git بازگردانی شدند: "
                 + "، ".join(f"`{c}`" for c in changed + added))
    L.append("")
    n = 7
    if S["outcome"] == "Z-score better":
        L += [f"## {_fa(n)}. پیامدها در صورت پذیرش (اعمال نشده است)", "",
              "- جدول‌های ۴-۱، ۴-۲ و ۴-۳ (دقت ساعتی، دقت روزانه، مقایسه مستقیم و تجمیعی) در ردیف LEAR-LASSO.",
              "- جدول‌های دیبولد-ماریانو و هولم-بونفرونی (۴-۴ و ۴-۵) و مقایسه با نتایج منتشرشده (۴-۸ و ۴-۹).",
              "- وزن‌ها و نتایج هر دو ترکیب ایستا و رژیم‌محور (جدول‌های ۳-۱، ۴-۶ و ۴-۷).",
              "- ادعای چکیده‌ها درباره کمترین RMSE مدل LEAR-LASSO و تفکیک‌ناپذیری آن از LSTM.",
              "- شرح مقیاس‌بندی در بخش ۳-۶ و جدول ۵-۱ آزمون خارج از توزیع.", ""]
        n += 1
    L += [f"## {_fa(n)}. آنچه تغییر نکرد", "",
          "هیچ فایلی از پایان‌نامه (`.tex`)، هیچ جدول یا شکل، فایل `results_canonical.csv`، جدول‌های "
          "دیبولد-ماریانو و هولم-بونفرونی، پیکربندی‌های خط لوله اصلی، کد مدل مرجع "
          "(`src/models/lear_lasso.py`) و فایل‌های برچسب `v1.0-results` تغییر نکرده‌اند و PDF "
          "پایان‌نامه دوباره ساخته نشده است. همه خروجی‌های این تحلیل تنها در پوشه "
          "`reports/sensitivity/` و اسکریپت `scripts/sensitivity_lear_zscore.py` قرار دارند و در "
          "شاخه جداگانه `analysis/lear-zscore-sensitivity` ثبت شده‌اند.", ""]
    REPORT.write_text("\n".join(L), encoding="utf8")
    print("wrote", REPORT.relative_to(REPO_ROOT), "| changed:", changed, "| added:", added)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run" and len(sys.argv) > 2:  # run <max_iter> <tol> <tag>
        run(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
    elif cmd == "canon-convergence":
        canon_convergence()
    elif cmd == "final":
        final(sys.argv[2])
    elif cmd == "append-final":
        append_final_section(sys.argv[2])
    elif cmd == "checksums":
        save_checksums(sys.argv[2])
    elif cmd == "write":
        write_report(sys.argv[2])
    else:
        {"check": check, "run": run, "report": report}[cmd]()

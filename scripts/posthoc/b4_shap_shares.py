"""B4 (post-hoc, v1.2-posthoc): SHAP shares and the regime selection effect.

Examiner-prep brief, Phase B4.

(a) Table 4-11 as SHARES: each family's mean |SHAP| divided by its column
    total, from the committed cache data/processed/shap/
    group_importance_splits.csv. No SHAP is recomputed for (a).

(b) Selection effect. A day is 'stressed' when the previous day's realized
    daily mean price exceeds tau, so the regime label is built from the very
    feature (price_D-1) whose SHAP rises under stress. Within CALM days only,
    split by the D-1 daily-mean price into the top decile vs the rest and
    report the mean |SHAP| of the price_D-1 family in each (hourly arm, the
    family total averaged over the 24 hours, exactly as Table 4-11).

    (b) needs per-day SHAP values, which the cache does not keep (summaries
    only). They are recomputed with the frozen interpretation model
    (models/interpretation/, TreeExplainer, deterministic). GATE: the
    recomputed summaries must equal the cache to within 1e-10 in every cell,
    otherwise the script stops and nothing is written.

Reads frozen inputs only; writes reports/posthoc/b4_*.csv.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
OUT = REPO_ROOT / "reports" / "posthoc"
CACHE = REPO_ROOT / "data" / "processed" / "shap" / "group_importance_splits.csv"
GATE = 1e-10

spec = importlib.util.spec_from_file_location("run_shap", REPO_ROOT / "scripts" / "run_shap.py")
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)

from src.interpretability.shap_analysis import (  # noqa: E402
    feature_group, group_importance, regime_split, shap_values_daily, shap_values_hourly,
)
from src.evaluation.walk_forward import load_evaluation_config  # noqa: E402

COLS = ["hourly_calm", "hourly_stressed", "daily_calm", "daily_stressed"]


def main() -> None:
    cache = pd.read_csv(CACHE, index_col=0)

    # (a) shares, from the cache alone
    shares = cache[COLS + ["hourly_all", "daily_all"]] / cache[COLS + ["hourly_all", "daily_all"]].sum()
    shares.index.name = "feature_group"

    # (b) recompute, gate, then split
    hourly, daily, meta = rs.load_interpretation_models()
    X, Y, boundary = rs.load_features()
    test_days = X.index[X.index >= boundary]
    rs.assert_explained_days_unseen(pd.Timestamp(meta["train_end"]), test_days.min())
    X_test = X.loc[test_days]
    columns = list(X_test.columns)
    threshold = float(load_evaluation_config()["regime"]["stress_threshold_eur_mwh"])
    regimes = regime_split(Y, threshold).loc[test_days]
    calm = (regimes == "calm").to_numpy()
    stressed = (regimes == "stressed").to_numpy()

    hourly_res = shap_values_hourly(hourly, X_test)
    daily_res = shap_values_daily(daily, X_test)

    def hourly_group(mask: np.ndarray) -> pd.Series:
        return pd.concat([group_importance(r.values[mask], columns)
                          for r in hourly_res.values()], axis=1).mean(axis=1)

    every = np.ones(len(test_days), dtype=bool)
    recomputed = pd.DataFrame({
        "hourly_all": hourly_group(every),
        "hourly_calm": hourly_group(calm),
        "hourly_stressed": hourly_group(stressed),
        "daily_all": group_importance(daily_res.values, columns),
        "daily_calm": group_importance(daily_res.values[calm], columns),
        "daily_stressed": group_importance(daily_res.values[stressed], columns),
    }).loc[cache.index, cache.columns]
    worst = float((recomputed - cache).abs().to_numpy().max())
    print(f"GATE: max |recomputed - cache| = {worst:.3e} (limit {GATE:.0e})")
    if not worst <= GATE:
        raise SystemExit("B4 gate FAILED: recomputed SHAP does not match the cache; nothing written")

    # D-1 daily mean price of each test day = mean of its 24 price_D-1 lags
    d1_cols = [c for c in columns if feature_group(c) == "price_D-1"]
    if len(d1_cols) != 24:
        raise SystemExit(f"expected 24 price_D-1 columns, found {len(d1_cols)}")
    d1_mean = X_test[d1_cols].mean(axis=1).to_numpy()

    calm_idx = np.flatnonzero(calm)
    cut = np.quantile(d1_mean[calm_idx], 0.9)
    top = np.zeros(len(test_days), dtype=bool)
    top[calm_idx[d1_mean[calm_idx] >= cut]] = True
    rest = calm & ~top

    # Beyond the brief (CSV only): distance from the calm median, both tails,
    # because |SHAP| tracks how far a feature sits from its typical value.
    dist = np.abs(d1_mean - np.median(d1_mean[calm_idx]))
    far_cut = np.quantile(dist[calm_idx], 0.9)
    far = np.zeros(len(test_days), dtype=bool)
    far[calm_idx[dist[calm_idx] >= far_cut]] = True
    near = calm & ~far

    def d1_family(mask: np.ndarray) -> float:
        return float(hourly_group(mask).loc["price_D-1"])

    rows = [
        {"subset": "calm, top decile of D-1 mean price", "days": int(top.sum()),
         "d1_mean_price_avg": float(d1_mean[top].mean()), "price_D-1_mean_abs_shap": d1_family(top)},
        {"subset": "calm, other 90%", "days": int(rest.sum()),
         "d1_mean_price_avg": float(d1_mean[rest].mean()), "price_D-1_mean_abs_shap": d1_family(rest)},
        {"subset": "calm, top decile of |D-1 mean - calm median| (beyond brief)", "days": int(far.sum()),
         "d1_mean_price_avg": float(d1_mean[far].mean()), "price_D-1_mean_abs_shap": d1_family(far)},
        {"subset": "calm, other 90% by distance (beyond brief)", "days": int(near.sum()),
         "d1_mean_price_avg": float(d1_mean[near].mean()), "price_D-1_mean_abs_shap": d1_family(near)},
        {"subset": "calm, all (Table 4-11)", "days": int(calm.sum()),
         "d1_mean_price_avg": float(d1_mean[calm].mean()), "price_D-1_mean_abs_shap": d1_family(calm)},
        {"subset": "stressed, all (Table 4-11)", "days": int(stressed.sum()),
         "d1_mean_price_avg": float(d1_mean[stressed].mean()), "price_D-1_mean_abs_shap": d1_family(stressed)},
    ]
    sel = pd.DataFrame(rows)
    sel["calm_top_decile_cut"] = cut
    sel["threshold_tau"] = threshold

    OUT.mkdir(parents=True, exist_ok=True)
    shares.to_csv(OUT / "b4a_shap_shares.csv")
    sel.to_csv(OUT / "b4b_selection_effect.csv", index=False)
    pd.set_option("display.width", 200)
    print(shares.round(4).to_string())
    print(sel.round(4).to_string(index=False))


if __name__ == "__main__":
    main()

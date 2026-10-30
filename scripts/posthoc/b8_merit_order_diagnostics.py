"""B8 (post-hoc, PE integration 2026-10-30): forecast error on the empirical merit order.

Power-engineering reading of the frozen forecasts (docs/audit/
thesis_pe_integration_for_claude_code.md, section 2). The v1.0-results test
forecasts are joined hour by hour to REALISED German generation by fuel from
the pinned Energy-Charts snapshot (data/raw/physical/ec_public_power.csv,
sha256-verified on load by src.data.sources.snapshot). Realised generation is
ex-post: it was not available at the forecast origin and is used here only to
explain errors after the fact, never as a model input. Generation covers
Germany only; the benchmark-era price zone is DE-AT-LU. Nothing is refitted.

Outputs (reports/posthoc/ only):
  b8a_merit_order_deciles.csv  residual-load deciles: mean RL (GW), mean price,
                               within-decile OLS slope of price on RL, MAE of
                               every model
  b8b_segment_dm.csv           top/bottom decile: daily loss differentials and
                               HAC DM tests, two-sided Holm across the 4 tests
                               (family not pre-specified); one-sided reported too
  b8c_episode_mix.csv          means over Jan-Feb 2017, Jan-Feb 2016 and the rest
                               of the test period: load, RL, fuels, net trade,
                               price, share of hours in the top RL decile
  b8d_negative_price.csv       the negative-price test hours vs all test hours
  b8e_hourly_profile.csv       per hour of day: regime-aware MAE, mean |dRL|,
                               price std; the ramp-hypothesis correlations
  b8_hourly_join.csv           the joined test hours (input of figures 20-21)

GATES (abort on failure): J1 the snapshot price equals the benchmark price
within 0.011 EUR/MWh on >= 99.98 % of overlapping hours; J2 17,472 test hours,
residual load missing on exactly 2; D0 the HAC helper reproduces
dm_regime_split.csv 'all' (0.0226) from the regime/static daily differential.
The published gate values of every table are pinned in
tests/test_posthoc_merit_order.py.

The HAC helper replicates src.evaluation.metrics.diebold_mariano_hac on a
precomputed differential (Bartlett kernel, bandwidth max(1, floor(4 (n/100)^(2/9))),
iid fallback when the HAC variance is non-positive); D0 proves the replication.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data.sources.snapshot import load_series  # noqa: E402
from src.evaluation.metrics import loss_differential  # noqa: E402
from src.evaluation.results import load_long_frame  # noqa: E402

BASE = REPO_ROOT / "data" / "processed" / "baselines"
RAW = REPO_ROOT / "data" / "raw" / "DE.csv"
SPLIT = REPO_ROOT / "reports" / "tables" / "dm_regime_split.csv"
OUT = REPO_ROOT / "reports" / "posthoc"

MODELS = {
    "naive": "naive.csv",
    "SARIMAX": "sarimax.csv",
    "LEAR-LASSO": "lear_lasso.csv",
    "LightGBM": "lightgbm.csv",
    "LSTM": "lstm.csv",
    "Ensemble (static)": "ensemble_static.csv",
    "Ensemble (regime-aware)": "ensemble_regime.csv",
}
RA, ST, LEAR, LGBM, LSTM = "Ensemble (regime-aware)", "Ensemble (static)", "LEAR-LASSO", "LightGBM", "LSTM"
EP17 = (pd.Timestamp("2017-01-01"), pd.Timestamp("2017-02-28 23:00"))
EP16 = (pd.Timestamp("2016-01-04"), pd.Timestamp("2016-02-29 23:00"))
GEN = {  # Energy-Charts column(s) -> output name; all MW, converted to GW
    "load": ["Load"],
    "residual_load": ["Residual load"],
    "wind": ["Wind onshore", "Wind offshore"],
    "solar": ["Solar"],
    "nuclear": ["Nuclear"],
    "lignite": ["Fossil brown coal / lignite"],
    "hard_coal": ["Fossil hard coal"],
    "gas": ["Fossil gas"],
    "net_cross_border": ["Cross border electricity trading"],
}


def hac_p(d: np.ndarray) -> float:
    """One-sided p that the mean of d is > 0; same estimator as diebold_mariano_hac."""
    d = np.asarray(d, dtype=float)
    n = len(d)
    dbar = float(d.mean())
    e = d - dbar
    L = min(max(1, int(np.floor(4 * (n / 100.0) ** (2.0 / 9.0)))), n - 1)
    iid_var = float(e @ e) / n
    var = iid_var
    for k in range(1, L + 1):
        var += 2.0 * (1.0 - k / (L + 1.0)) * (float(e[k:] @ e[:-k]) / n)
    if var <= 0:
        var = iid_var
    return float(1.0 - stats.norm.cdf(dbar / np.sqrt(var / n)))


def bandwidth(n: int) -> int:
    return min(max(1, int(np.floor(4 * (n / 100.0) ** (2.0 / 9.0)))), n - 1)


def load_join() -> pd.DataFrame:
    frames = {m: load_long_frame(BASE / f) for m, f in MODELS.items()}
    base = frames[RA][["origin", "hour", "y_true"]].copy()
    base["ts"] = base["origin"] + pd.to_timedelta(base["hour"], unit="h")
    for m, f in frames.items():
        f = f.assign(ts=f["origin"] + pd.to_timedelta(f["hour"], unit="h")).set_index("ts")
        assert np.allclose(f["y_true"].reindex(base["ts"]).values, base["y_true"].values), m
        base[f"ae_{m}"] = np.abs(f["y_pred"].reindex(base["ts"]).values - base["y_true"].values)
    base = base.set_index("ts").sort_index()

    pp = load_series("ec_public_power")
    gen = pd.DataFrame(index=pp.index)
    for name, cols in GEN.items():
        gen[name] = pp[cols].sum(axis=1, min_count=len(cols)) / 1000.0
    # hour-to-hour residual-load change on the snapshot's own calendar; NaN
    # where the previous hour is not the immediately preceding clock hour
    rl = gen["residual_load"]
    prev = rl.reindex(rl.index - pd.Timedelta(hours=1))
    gen["abs_d_rl"] = np.abs(rl.values - prev.values)
    gen = gen[~gen.index.duplicated(keep="first")]
    out = base.join(gen, how="left")
    out["price"] = out["y_true"]
    return out


def gate_j1() -> tuple[int, float]:
    bench = pd.read_csv(RAW, index_col=0, parse_dates=True).iloc[:, 0].astype(float)
    ec = load_series("ec_price_de")["price_de"].astype(float)
    ec = ec[~ec.index.duplicated(keep="first")]
    both = pd.concat([bench.rename("b"), ec.rename("e")], axis=1, join="inner").dropna()
    share = float((np.abs(both["b"] - both["e"]) <= 0.011).mean())
    if share < 0.9998:
        raise SystemExit(f"GATE J1 FAIL: {share:.5%} of {len(both)} overlapping hours within 0.011")
    return len(both), share


def main() -> None:
    n_overlap, share = gate_j1()
    print(f"GATE J1 ok: snapshot price == benchmark within 0.011 on {share:.3%} of {n_overlap} hours")

    df = load_join()
    n_missing = int(df["residual_load"].isna().sum())
    if len(df) != 17472 or n_missing != 2:
        raise SystemExit(f"GATE J2 FAIL: {len(df)} test hours, residual load missing on {n_missing}")
    print(f"GATE J2 ok: {len(df)} test hours, residual load missing on {n_missing}")

    # D0: the helper reproduces the frozen confirmatory test from the daily differential
    piv = {m: load_long_frame(BASE / MODELS[m]).pivot(index="origin", columns="hour", values="y_pred").sort_index() for m in (RA, ST)}
    truth = load_long_frame(BASE / MODELS[RA]).pivot(index="origin", columns="hour", values="y_true").sort_index()
    d0 = loss_differential(truth.values, piv[ST].values, piv[RA].values, norm=1)
    p0 = hac_p(d0)
    frozen = float(pd.read_csv(SPLIT).set_index("subset").loc["all", "DM p (HAC)"])
    if abs(p0 - frozen) > 1e-12:
        raise SystemExit(f"GATE D0 FAIL: helper {p0} vs dm_regime_split {frozen}")
    print(f"GATE D0 ok: HAC helper reproduces dm_regime_split 'all' p = {p0:.4f}")

    models = list(MODELS)
    h = df.dropna(subset=["residual_load"]).copy()
    h["decile"] = pd.qcut(h["residual_load"], 10, labels=range(1, 11)).astype(int)
    df["decile"] = h["decile"]

    # ---- 2.1 deciles --------------------------------------------------------
    rows = []
    for k, g in h.groupby("decile"):
        slope = float(np.polyfit(g["residual_load"], g["price"], 1)[0])
        r = {"decile": k, "hours": len(g), "rl_min_gw": g["residual_load"].min(), "rl_max_gw": g["residual_load"].max(),
             "rl_mean_gw": g["residual_load"].mean(), "price_mean": g["price"].mean(), "slope_eur_mwh_per_gw": slope}
        r.update({f"mae_{m}": g[f"ae_{m}"].mean() for m in models})
        rows.append(r)
    dec = pd.DataFrame(rows)
    dec_corr = float(np.corrcoef(dec[f"mae_{RA}"], dec["slope_eur_mwh_per_gw"])[0, 1])

    # ---- 2.2 segment DM -----------------------------------------------------
    tests = [(10, LEAR, LGBM), (10, LEAR, LSTM), (10, LEAR, RA), (1, LGBM, LEAR)]
    rows = []
    for k, better, other in tests:
        g = h[h["decile"] == k]
        day = g.groupby(g["origin"])[[f"ae_{better}", f"ae_{other}"]].mean()
        d = (day[f"ae_{other}"] - day[f"ae_{better}"]).values  # > 0 where `better` wins
        p1 = hac_p(d)
        rows.append({"segment": "top decile" if k == 10 else "bottom decile", "decile": k, "days": len(day),
                     "bandwidth": bandwidth(len(day)), "hypothesis": f"{better} better than {other}",
                     "better": better, "other": other, "mae_better_daily": day[f"ae_{better}"].mean(),
                     "mae_other_daily": day[f"ae_{other}"].mean(), "p_one_sided": p1,
                     "p_two_sided": float(min(1.0, 2 * min(p1, 1 - p1)))})
    seg = pd.DataFrame(rows)
    seg["p_holm_two_sided"] = multipletests(seg["p_two_sided"], method="holm")[1]
    seg["note"] = "daily MAE = mean over the day's hours in the decile; each day weighted equally"

    # ---- 2.3 episode mix ----------------------------------------------------
    in17 = (df.index >= EP17[0]) & (df.index <= EP17[1])
    in16 = (df.index >= EP16[0]) & (df.index <= EP16[1])
    windows = {"Jan-Feb 2017": in17, "Jan-Feb 2016": in16, "rest of test": ~in17}
    rows = []
    for name, mask in windows.items():
        g = df[mask]
        r = {"window": name, "hours": int(mask.sum()), "price": g["price"].mean()}
        r.update({c: g[c].mean() for c in GEN})
        r["share_top_rl_decile"] = float((g["decile"] == 10).sum() / g["decile"].notna().sum())
        rows.append(r)
    mix = pd.DataFrame(rows)

    # ---- 2.4 negative prices ------------------------------------------------
    df["inflexible"] = df["nuclear"] + df["lignite"]
    neg = df[df["price"] < 0]
    rows = []
    for name, g in (("negative-price hours", neg), ("all test hours", df)):
        rows.append({"set": name, "hours": len(g), "rl_mean_gw": g["residual_load"].mean(), "wind_mean_gw": g["wind"].mean(),
                     "inflexible_mean_gw": g["inflexible"].mean(), "inflexible_min_gw": g["inflexible"].min(),
                     f"mae_{RA}": g[f"ae_{RA}"].mean()})
    negt = pd.DataFrame(rows)

    # ---- 2.5 hourly profile -------------------------------------------------
    prof = df.groupby("hour").agg(mae_regime=(f"ae_{RA}", "mean"), mean_abs_d_rl_gw=("abs_d_rl", "mean"),
                                  price_std=("price", "std")).reset_index()
    r_ramp = float(np.corrcoef(prof["mae_regime"], prof["mean_abs_d_rl_gw"])[0, 1])
    r_sd = float(np.corrcoef(prof["mae_regime"], prof["price_std"])[0, 1])

    OUT.mkdir(parents=True, exist_ok=True)
    dec.assign(r_mae_regime_vs_slope=dec_corr).to_csv(OUT / "b8a_merit_order_deciles.csv", index=False)
    seg.to_csv(OUT / "b8b_segment_dm.csv", index=False)
    mix.to_csv(OUT / "b8c_episode_mix.csv", index=False)
    negt.to_csv(OUT / "b8d_negative_price.csv", index=False)
    prof.assign(r_mae_vs_abs_d_rl=r_ramp, r_mae_vs_price_std=r_sd).to_csv(OUT / "b8e_hourly_profile.csv", index=False)
    keep = ["origin", "hour", "price", "decile", "inflexible", *GEN, *[f"ae_{m}" for m in models]]
    df.reset_index()[["ts", *keep]].to_csv(OUT / "b8_hourly_join.csv", index=False)

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 30)
    print("\n2.1 deciles (r regime MAE vs slope = %.2f)" % dec_corr)
    print(dec[["decile", "rl_mean_gw", "price_mean", "slope_eur_mwh_per_gw", f"mae_{RA}", f"mae_{LEAR}", f"mae_{LGBM}"]].round(2).to_string(index=False))
    print("\n2.2 segment DM")
    print(seg[["segment", "days", "bandwidth", "hypothesis", "mae_better_daily", "mae_other_daily", "p_one_sided", "p_two_sided", "p_holm_two_sided"]].round(4).to_string(index=False))
    print("\n2.3 episode mix")
    print(mix.set_index("window").T.round(3).to_string())
    print("\n2.4 negative prices")
    print(negt.round(2).to_string(index=False))
    print(f"\n2.5 hourly profile: r(MAE, mean|dRL|) = {r_ramp:.2f}; r(MAE, price std) = {r_sd:.2f}")


if __name__ == "__main__":
    main()

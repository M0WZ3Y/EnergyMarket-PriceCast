"""B10 (post-hoc, PE-depth package 2026-11-04): examiner items M1-M5, minor 2, minor 5.

docs/audit/pe_depth_package_for_claude_code.md, section 1. Post-hoc on the frozen
v1.0-results forecasts; nothing is refitted. Realised generation (Energy-Charts,
via reports/posthoc/b8_hourly_join.csv) is EX-POST: it explains errors after the
fact and is never something a model could have used. No network access.

Inputs: reports/posthoc/b8_hourly_join.csv; data/raw/DE.csv (Price, exog_1 =
"Ampirion Load Forecast", exog_2 = "PV+Wind Forecast"); data/processed/baselines/
{ensemble_regime, ensemble_static, lear_lasso, lightgbm, lstm}.csv.

Definitions (GW): re_act = wind + solar; re_fc = exog_2 / 1000; e_re = re_act - re_fc;
rl_fc = load - re_fc (forecast-side residual load); bin = qcut(rl_fc, 10) + 1;
slope_bin = OLS slope of price on realised residual load within the bin; signed
price error eps = y_pred - price; within each bin OLS eps = a + b e_re with the SE
of b clustered by origin day (CR0, no small-sample factor) and R^2. Scaled variant
e_re_s = re_act / (mean(re_act) / mean(re_fc)) - re_fc. Within-bin variance share
= 1 - sum_bins SSR / sum_bins sum (eps - mean_bin eps)^2. B1 gradient: on the full
DE.csv series, d1 = diff(exog_1), d2 = diff(exog_2), dB = d1 - d2.

Outputs (reports/posthoc/): b10a_re_error_propagation.csv, b10b_merit_order_by_year.csv,
b10c_genmix_by_decile.csv, b10d_negative_price_forecasts.csv, b10e_summary.csv,
b10f_mae_over_sd.csv; b10g_negative_price_mix.csv (no reference file).

GATES (abort before writing): the joins (price = DE.csv Price exactly; |y_pred -
price| reproduces ae_Ensemble (regime-aware) to 1e-9; 17,470 hours after dropping
missing wind/solar); gate N -- every output equals its
docs/audit/pe_depth_gates/*_reference.csv to 1e-6 (when the reference is present).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REPO = Path(__file__).resolve().parents[2]
PH = REPO / "reports" / "posthoc"
BASE = REPO / "data" / "processed" / "baselines"
REF = REPO / "docs" / "audit" / "pe_depth_gates"
MODELS = {"regime": "ensemble_regime.csv", "static": "ensemble_static.csv", "LEAR": "lear_lasso.csv",
          "LGBM": "lightgbm.csv", "LSTM": "lstm.csv"}
TOL = 1e-6


def ols_cluster(y: np.ndarray, x: np.ndarray, groups: np.ndarray) -> tuple[float, float, float, float]:
    """OLS y = a + b x; returns (b, CR0 cluster SE of b, R^2, SSR)."""
    X = np.column_stack([np.ones_like(x), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    bread = np.linalg.inv(X.T @ X)
    meat = np.zeros((2, 2))
    for g in np.unique(groups):
        s = X[groups == g].T @ u[groups == g]
        meat += np.outer(s, s)
    v = bread @ meat @ bread
    ssr = float(u @ u)
    r2 = 1.0 - ssr / float(((y - y.mean()) ** 2).sum())
    return float(beta[1]), float(np.sqrt(v[1, 1])), r2, ssr


def load() -> pd.DataFrame:
    j = pd.read_csv(PH / "b8_hourly_join.csv", parse_dates=["ts", "origin"])
    de = pd.read_csv(REPO / "data" / "raw" / "DE.csv", index_col=0, parse_dates=True)
    de = de.rename(columns={"Ampirion Load Forecast": "exog_1", "PV+Wind Forecast": "exog_2"})
    j = j.join(de, on="ts")
    assert float(np.abs(j["price"] - j["Price"]).max()) == 0.0, "price != DE.csv Price"
    for m, f in MODELS.items():
        b = pd.read_csv(BASE / f, parse_dates=["origin"])[["origin", "hour", "y_pred"]]
        j = j.merge(b.rename(columns={"y_pred": f"fc_{m}"}), on=["origin", "hour"], how="left")
    err = np.abs(j["fc_regime"] - j["price"]) - j["ae_Ensemble (regime-aware)"]
    assert float(np.abs(err).max()) < 1e-9, "forecast join does not reproduce ae_regime"
    j = j.dropna(subset=["wind", "solar"]).copy()
    assert len(j) == 17470, len(j)
    j["re_act"] = j["wind"] + j["solar"]
    j["re_fc"] = j["exog_2"] / 1000.0
    j["e_re"] = j["re_act"] - j["re_fc"]
    j["rl_fc"] = j["load"] - j["re_fc"]
    j["bin"] = pd.qcut(j["rl_fc"], 10, labels=False) + 1
    scale = j["re_act"].mean() / j["re_fc"].mean()
    j["e_re_s"] = j["re_act"] / scale - j["re_fc"]
    for m in MODELS:
        j[f"eps_{m}"] = j[f"fc_{m}"] - j["price"]
    return j


def main() -> None:
    j = load()
    g_day = j["origin"].dt.strftime("%Y-%m-%d").to_numpy()

    # ---- b10a: propagation of the renewable forecast error, per forecast-side bin ----
    rows, ssr, sst = [], {m: 0.0 for m in ("regime", "LEAR", "LGBM")}, {m: 0.0 for m in ("regime", "LEAR", "LGBM")}
    for k, g in j.groupby("bin"):
        idx = g.index
        r = {"bin": int(k), "n": len(g), "rl_fc_mean_gw": g["rl_fc"].mean(),
             "slope_bin": float(np.polyfit(g["residual_load"], g["price"], 1)[0]),
             "mean_e_re_gw": g["e_re"].mean(), "mae_e_re_gw": g["e_re"].abs().mean()}
        groups = g_day[j.index.get_indexer(idx)]
        for m in ("regime", "LEAR", "LGBM"):
            y = g[f"eps_{m}"].to_numpy()
            b, se, r2, s = ols_cluster(y, g["e_re"].to_numpy(), groups)
            r.update({f"beta_{m}": b, f"se_{m}": se, f"r2_{m}": r2, f"mae_{m}": float(np.abs(y).mean())})
            ssr[m] += s
            sst[m] += float(((y - y.mean()) ** 2).sum())
        b, se, _, _ = ols_cluster(g["eps_regime"].to_numpy(), g["e_re_s"].to_numpy(), groups)
        r.update({"beta_regime_scaled": b, "se_regime_scaled": se})
        rows.append(r)
    a = pd.DataFrame(rows)

    # ---- b10b: merit order by year on the pooled realised-RL deciles -----------------
    rows = []
    for (yr, dec), g in j.groupby([j["ts"].dt.year, "decile"]):
        rows.append({"year": int(yr), "decile": int(dec), "n": len(g), "price_mean": g["price"].mean(),
                     "slope": float(np.polyfit(g["residual_load"], g["price"], 1)[0]),
                     "mae_regime": g["ae_Ensemble (regime-aware)"].mean(), "sd_price": g["price"].std()})
    b = pd.DataFrame(rows)

    # ---- b10c: generation mix per realised-RL decile (2 dp, as the reference) --------
    cols = ["residual_load", "nuclear", "lignite", "hard_coal", "gas", "wind", "solar", "net_cross_border", "price"]
    c = j.groupby("decile")[cols].mean().round(2).reset_index()

    # ---- b10d: the negative-price hours -------------------------------------------------
    neg = j[j["price"] < 0]
    assert len(neg) == 241, len(neg)
    d = pd.DataFrame([{"model": m, "n_fc_below0": int((neg[f"fc_{m}"] < 0).sum()),
                       "mean_fc": round(float(neg[f"fc_{m}"].mean()), 2),
                       "mae": round(float((neg[f"fc_{m}"] - neg["price"]).abs().mean()), 2)} for m in MODELS])

    # ---- b10e: summary -----------------------------------------------------------------
    de = pd.read_csv(REPO / "data" / "raw" / "DE.csv", index_col=0)
    d1, d2 = de["Ampirion Load Forecast"].diff(), de["PV+Wind Forecast"].diff()
    dB = d1 - d2
    e = {}
    for m in ("regime", "LEAR", "LGBM"):
        rho, p = stats.spearmanr(a[f"beta_{m}"], a["slope_bin"])
        e[f"within_bin_var_share_{m}"] = 1.0 - ssr[m] / sst[m]
        e[f"spearman_beta_slope_{m}"] = float(rho)
        e[f"spearman_p_{m}"] = float(p)
    e.update({"n_hours": float(len(j)), "e_re_mae_gw": float(j["e_re"].abs().mean()),
              "e_re_bias_gw": float(j["e_re"].mean()),
              "re_act_over_fc": float(j["re_act"].mean() / j["re_fc"].mean()),
              "r_re_act_fc": float(np.corrcoef(j["re_act"], j["re_fc"])[0, 1]),
              "b1_grad_corr_neg_dexog2": float(dB.corr(-d2)), "b1_grad_corr_dexog1": float(dB.corr(d1))})
    s = pd.Series(e, name="value")

    # ---- b10f: MAE / sd(price) per realised-RL decile ------------------------------------
    f = j.groupby("decile").agg(mae_regime=("ae_Ensemble (regime-aware)", "mean"), sd_price=("price", "std")).reset_index()
    f["decile"] = f["decile"].astype(int)
    f["mae_over_sd"] = f["mae_regime"] / f["sd_price"]

    # ---- b10g (no reference file; added for the 4-9 M4 sentences): generation mix and
    # price in the negative-price hours vs all hours of the same 17,470-hour sample ----
    gcols = ["price", "hard_coal", "gas", "net_cross_border"]
    gm = pd.DataFrame([{"set": "negative-price hours", "hours": len(neg), **neg[gcols].mean().to_dict()},
                       {"set": "all test hours", "hours": len(j), **j[gcols].mean().to_dict()}])
    assert gm.loc[0, "hours"] == 241 and gm.loc[1, "hours"] == 17470
    assert gm.loc[0, "price"] < 0 and gm.loc[0, "net_cross_border"] < gm.loc[1, "net_cross_border"] < 0

    outputs = {"b10a_re_error_propagation": a, "b10b_merit_order_by_year": b, "b10c_genmix_by_decile": c,
               "b10d_negative_price_forecasts": d, "b10e_summary": s.to_frame(), "b10f_mae_over_sd": f,
               "b10g_negative_price_mix": gm}

    # ---- gate N ------------------------------------------------------------------------
    for name, out in outputs.items():
        ref_path = REF / f"{name}_reference.csv"
        if not ref_path.exists():
            print(f"gate N: no reference for {name} (skipped)")
            continue
        ref = pd.read_csv(ref_path, index_col=0 if name == "b10e_summary" else None)
        got = out if name == "b10e_summary" else out.reset_index(drop=True)
        if name == "b10e_summary":
            got = got.loc[ref.index]
        assert list(got.columns) == list(ref.columns), (name, list(got.columns), list(ref.columns))
        for col in ref.columns:
            if ref[col].dtype.kind in "fi":
                diff = float(np.abs(got[col].astype(float).to_numpy() - ref[col].astype(float).to_numpy()).max())
                if diff > TOL:
                    raise SystemExit(f"GATE N FAIL: {name}.{col} max |diff| {diff:.3g} > {TOL}")
            else:
                assert (got[col].astype(str).to_numpy() == ref[col].astype(str).to_numpy()).all(), (name, col)
        print(f"gate N pass: {name}")

    for name, out in outputs.items():
        out.to_csv(PH / f"{name}.csv", index=(name == "b10e_summary"))
    print("wrote reports/posthoc/b10a..b10f")


if __name__ == "__main__":
    main()

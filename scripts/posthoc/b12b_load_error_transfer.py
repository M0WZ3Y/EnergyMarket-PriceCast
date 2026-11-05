"""B12b (post hoc, pre-registered in docs/audit/sensitivity_b12_phase1.md, analysis B).

How much of the price error does the full residual-load forecast error explain once
the national load-forecast error is added to the renewable error?

Data: the b10 join (b10_pe_depth.load(): frozen forecasts, Energy-Charts realised
generation, DE.csv) plus the pinned ENTSO-E snapshot entsoe_load_de_2015_2017
(A65 day-ahead total load forecast A01 and actual total load A16, German country
area; data/raw/live_v2/, sha256-verified on load). Both ENTSO-E series use the
benchmark's local-time convention, so they join on the b8 timestamps directly.

Definitions (GW):
  e_load = ENTSO-E actual - ENTSO-E day-ahead forecast (one source, deliberately)
  e_re   = re_act - re_fc, exactly as b10
  e_rl   = e_load - e_re
  bins   "entsoe": qcut(load_fc - re_fc, 10) with the ENTSO-E day-ahead load forecast
         "b10":    the b10 bins (realised EC load - re_fc), for comparability
  per bin and model (regime, LEAR, LGBM): eps = a + b1 e_re + b2 e_load and
  eps = a + c e_rl, OLS with CR0 SEs clustered by origin day (as b10).
  Within-bin variance share = 1 - sum_bins SSR / sum_bins SST (as b10) for e_re
  alone, e_load alone, both together, and e_rl.

GATES: B0 -- b10 bins with e_re only reproduce b10a (beta, se, r2) and the b10e
shares (0.0207 / 0.0107 / 0.0200) to 1e-6; B1 -- e_load MAE <= 3 GW and
r(ENTSO-E actual, EC Load) >= 0.97 on the analysis hours (both reported).

Outputs: reports/posthoc/b12b_load_error_transfer.csv, b12b_summary.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b10_pe_depth as b10  # noqa: E402

from src.data.sources.provenance import load_manifest, verify_snapshot  # noqa: E402

PH = REPO / "reports" / "posthoc"
LIVE_V2 = REPO / "data" / "raw" / "live_v2"
KEY = "entsoe_load_de_2015_2017"
MODELS = ("regime", "LEAR", "LGBM")
TOL = 1e-6


def ols_cluster_multi(y: np.ndarray, X0: np.ndarray, groups: np.ndarray):
    """OLS y = a + X0 b; returns (coefs without intercept, CR0 cluster SEs, R^2, SSR)."""
    X = np.column_stack([np.ones(len(y)), X0])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    bread = np.linalg.inv(X.T @ X)
    meat = np.zeros((X.shape[1], X.shape[1]))
    for g in np.unique(groups):
        s = X[groups == g].T @ u[groups == g]
        meat += np.outer(s, s)
    v = bread @ meat @ bread
    ssr = float(u @ u)
    r2 = 1.0 - ssr / float(((y - y.mean()) ** 2).sum())
    return beta[1:], np.sqrt(np.diag(v))[1:], r2, ssr


def load() -> tuple[pd.DataFrame, str]:
    rec = verify_snapshot(KEY, manifest=load_manifest(LIVE_V2 / "provenance.json"), snapshot_dir=LIVE_V2)
    area = "10Y1001A1001A83F" if "DE country area" in rec.notes else "10Y1001A1001A63L"
    en = pd.read_csv(LIVE_V2 / rec.filename, index_col=0, parse_dates=True)
    j = b10.load()
    j = j.join(en[["load_fc", "load_act"]] / 1000.0, on="ts")
    if j[["load_fc", "load_act"]].isna().any().any():
        raise SystemExit(f"ENTSO-E join leaves {int(j[['load_fc', 'load_act']].isna().sum().sum())} NaN")
    j["e_load"] = j["load_act"] - j["load_fc"]
    j["e_rl"] = j["e_load"] - j["e_re"]
    j["bin_entsoe"] = pd.qcut(j["load_fc"] - j["re_fc"], 10, labels=False) + 1
    return j, area


def fit_all(j: pd.DataFrame, bin_col: str) -> tuple[pd.DataFrame, dict]:
    g_day = j["origin"].dt.strftime("%Y-%m-%d").to_numpy()
    specs = {"re": ["e_re"], "load": ["e_load"], "both": ["e_re", "e_load"], "rl": ["e_rl"]}
    ssr = {(m, s): 0.0 for m in MODELS for s in specs}
    sst = {m: 0.0 for m in MODELS}
    rows = []
    for k, g in j.groupby(bin_col):
        groups = g_day[j.index.get_indexer(g.index)]
        r = {"binning": bin_col.replace("bin_", "") if bin_col != "bin" else "b10", "bin": int(k), "n": len(g),
             "mae_e_load_gw": g["e_load"].abs().mean(), "mean_e_load_gw": g["e_load"].mean(),
             "mae_e_re_gw": g["e_re"].abs().mean()}
        for m in MODELS:
            y = g[f"eps_{m}"].to_numpy()
            sst[m] += float(((y - y.mean()) ** 2).sum())
            for s, cols in specs.items():
                b, se, r2, s_ = ols_cluster_multi(y, g[cols].to_numpy(), groups)
                ssr[(m, s)] += s_
                for c, bb, ss in zip(cols, b, se):
                    tag = {"e_re": "re", "e_load": "load", "e_rl": "rl"}[c]
                    r[f"{s}_{m}_b_{tag}"] = bb
                    r[f"{s}_{m}_se_{tag}"] = ss
                r[f"{s}_{m}_r2"] = r2
        rows.append(r)
    shares = {f"{s}_{m}": 1.0 - ssr[(m, s)] / sst[m] for m in MODELS for s in specs}
    return pd.DataFrame(rows), shares


def main() -> None:
    j, area = load()
    print(f"analysis hours {len(j)}; ENTSO-E area {area}")

    # ---- B0: b10 bins, e_re only, must reproduce b10a / b10e ----------------------
    t_b10, sh_b10 = fit_all(j, "bin")
    ref_a = pd.read_csv(PH / "b10a_re_error_propagation.csv").set_index("bin")
    ref_e = pd.read_csv(PH / "b10e_summary.csv", index_col=0)["value"]
    dev = 0.0
    for _, r in t_b10.iterrows():
        for m in MODELS:
            dev = max(dev, abs(r[f"re_{m}_b_re"] - ref_a.loc[r["bin"], f"beta_{m}"]),
                      abs(r[f"re_{m}_se_re"] - ref_a.loc[r["bin"], f"se_{m}"]),
                      abs(r[f"re_{m}_r2"] - ref_a.loc[r["bin"], f"r2_{m}"]))
    for m in MODELS:
        dev = max(dev, abs(sh_b10[f"re_{m}"] - ref_e[f"within_bin_var_share_{m}"]))
    print(f"B0 max |deviation| vs b10a/b10e = {dev:.3e}")
    if dev > TOL:
        raise SystemExit("GATE B0 FAIL: b10 not reproduced")

    # ---- B1: sanity ----------------------------------------------------------------
    mae_load = float(j["e_load"].abs().mean())
    r_ec = float(np.corrcoef(j["load_act"], j["load"])[0, 1])
    print(f"B1 e_load MAE {mae_load:.3f} GW (<= 3), r(ENTSO-E actual, EC Load) {r_ec:.4f} (>= 0.97)")
    b1_ok = mae_load <= 3.0 and r_ec >= 0.97
    if not b1_ok:
        raise SystemExit("GATE B1 FAIL")

    # ---- the analysis --------------------------------------------------------------
    t_en, sh_en = fit_all(j, "bin_entsoe")
    out = pd.concat([t_en, t_b10], ignore_index=True)
    out.to_csv(PH / "b12b_load_error_transfer.csv", index=False)
    summ = {"area_code": area, "n_hours": len(j), "e_load_mae_gw": mae_load,
            "e_load_bias_gw": float(j["e_load"].mean()), "r_entsoe_act_ec_load": r_ec,
            "e_re_mae_gw": float(j["e_re"].abs().mean()), "e_rl_mae_gw": float(j["e_rl"].abs().mean()),
            "corr_e_re_e_load": float(np.corrcoef(j["e_re"], j["e_load"])[0, 1]),
            "b0_max_dev": dev}
    for tag, sh in (("entsoe_bins", sh_en), ("b10_bins", sh_b10)):
        for k, v in sh.items():
            summ[f"share_{k}_{tag}"] = v
    s = pd.Series(summ, name="value")
    s.to_csv(PH / "b12b_summary.csv", header=True)
    print(s.to_string())
    for tag, t in (("ENTSO-E bins", t_en), ("b10 bins", t_b10)):
        print(f"\n{tag}: top/bottom bin coefficients (b_re, b_load; c_rl) with SE")
        for k in (1, 10):
            r = t[t["bin"] == k].iloc[0]
            for m in MODELS:
                print(f"  bin {k:>2} {m:<6} b_re {r[f'both_{m}_b_re']:+.3f} ({r[f'both_{m}_se_re']:.3f})  "
                      f"b_load {r[f'both_{m}_b_load']:+.3f} ({r[f'both_{m}_se_load']:.3f})  "
                      f"c_rl {r[f'rl_{m}_b_rl']:+.3f} ({r[f'rl_{m}_se_rl']:.3f})")


if __name__ == "__main__":
    main()

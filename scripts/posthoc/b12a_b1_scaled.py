"""B12a (post hoc, pre-registered in docs/audit/sensitivity_b12_phase1.md, analysis A).

Does the B1 gain survive with residual load on a national scale? B1_scaled builds
the B1 ramp block from k * exog_1 - exog_2, with k = mean(EC Load) / mean(exog_1)
over calendar 2015 (training era; reference 2.7585, tolerance 0.01).

Harness: scripts/run_full_physical_ablation.py (build_variant, leakage guard,
common day pool, drop_unscalable_over_windows, run_model, LEAR-LASSO AIC) at the
thesis settings --origins 80 --calibration 990 --criterion aic. The common pool is
the intersection over the gen-A variant set that produced the thesis table
(baseline, B1..B6, ALL), verified by reproducing the cache fingerprints of the
pinned thesis files.

GATES (abort before B1_scaled is fitted):
  POOL  baseline and B1 fingerprints equal the pinned gen-A files.
  A0    refitted baseline and B1 predictions equal the pinned cached ones
        (max |delta| <= 1e-9); MAE 6.2645 / 5.7811, change -7.72 %, DM p and Holm
        equal reports/tables/physical_ablation.csv.
  A1    B1_scaled passes the leakage guard and is scored on the same pool.

Outputs (reports/posthoc/ only): b12a_b1_scaled.csv, b12a_pred_*.csv (refits).
Writes nothing to data/ablation_cache.
"""
from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
import run_full_physical_ablation as h  # noqa: E402

from src.data.loader import BenchmarkLoader, load_config  # noqa: E402
from src.evaluation.run_baselines import run_model  # noqa: E402
from src.features import collinearity as col  # noqa: E402
from src.features import leakage_guard as lg  # noqa: E402
from src.models import LEARLassoModel, load_models_config  # noqa: E402

# Imported LAST: it installs a socket guard (any network call aborts), and ssl
# must already be loaded by then. The guard keeps this analysis offline.
import build_dashboard_data as dash  # noqa: E402  (dm_multivariate, holm, pinned SHA256)

ORIGINS, CALIBRATION = 80, 990
CACHE = REPO / "data" / "ablation_cache" / "o80_c990_aic"
OUT = REPO / "reports" / "posthoc"
GEN_A = ["baseline", "B1_ramp", "B2_merit_explicit", "B3_carbon_switch", "B4_coupling",
         "B5_reserve_margin", "B6_storage", "ALL"]
PINNED = {"baseline": "baseline__479cc81ed49b.csv", "B1_ramp": "B1_ramp__c5e646a1922e.csv"}
FAMILY = {  # the 7 tested rows of reports/tables/physical_ablation.csv, gen-A files
    "B1_ramp": "B1_ramp__c5e646a1922e.csv",
    "B2_merit": "B2_merit_explicit__95baadcab6a5.csv",
    "B3_carbon": "B3_carbon_switch__5049c2c411a8.csv",
    "B4_coupling": "B4_coupling__7a426b3f71ef.csv",
    "B5_reserve": "B5_reserve_margin__850e188fccf6.csv",
    "B6_storage": "B6_storage__7b960f39f311.csv",
    "ALL": "ALL__7d6b7e928c61.csv",
}
K_REF, K_TOL = 2.7585, 0.01


def grid(frame: pd.DataFrame) -> np.ndarray:
    """(n_days, 24) error y_true - y_pred, origin-major, as dash.load_preds."""
    f = frame.copy()
    f["origin"] = pd.to_datetime(f["origin"])
    f = f.sort_values(["origin", "hour"])
    return (f["y_true"] - f["y_pred"]).to_numpy().reshape(-1, 24)


def main() -> None:
    k, n_k = h.national_load_scale_2015()
    print(f"k = {k:.6f} from {n_k} hours (reference {K_REF}, |diff| {abs(k - K_REF):.6f})")
    if abs(k - K_REF) > K_TOL:
        raise SystemExit("k outside tolerance: definition unworkable, stop and report")

    df_train, df_test = BenchmarkLoader(load_config()).load()
    df = pd.concat([df_train, df_test])

    built, guard = {}, {}
    for name in GEN_A + ["B1_scaled"]:
        physical, exog = h.VARIANTS[name]
        X, Y, _ = h.build_variant(df, physical, exog)
        try:
            lg.assert_no_leakage(strict=False)
            guard[name] = "PASS"
        except lg.LeakageError as exc:
            guard[name] = f"FAIL {exc}"
        built[name] = (X, Y)
    print("leakage guard:", guard)
    if guard["B1_scaled"] != "PASS":
        raise SystemExit("GATE A1 FAIL: B1_scaled fails the leakage guard")

    common = None
    for name in GEN_A:
        X = built[name][0]
        common = X.index if common is None else common.intersection(X.index)
    origins = common[-ORIGINS:]
    calibration = min(CALIBRATION, len(common) - len(origins))
    print(f"common pool {len(common)} days ({common.min().date()}..{common.max().date()}), "
          f"origins {origins.min().date()}..{origins.max().date()}, calibration {calibration}")
    if not built["B1_scaled"][0].index.intersection(common).equals(common):
        raise SystemExit("GATE A1 FAIL: B1_scaled does not cover the common pool")

    prepared, fps = {}, {}
    for name in ["baseline", "B1_ramp", "B1_scaled"]:
        X, Y = built[name]
        Xa, Ya = X.loc[common], Y.loc[common]
        Xa, dropped = col.drop_unscalable_over_windows(Xa, origins, calibration)
        fps[name] = hashlib.md5(("|".join(Xa.columns) + f"|{len(Xa)}").encode()).hexdigest()[:12]
        prepared[name] = (Xa, Ya)
    print("fingerprints:", fps)
    for name, fname in PINNED.items():
        if f"{name}__{fps[name]}.csv" != fname:
            raise SystemExit(f"GATE POOL FAIL: {name} fingerprint {fps[name]} != pinned {fname}")
    for fname in list(PINNED.values()) + list(FAMILY.values()):
        if dash.hashlib.sha256((CACHE / fname).read_bytes()).hexdigest() != dash.SHA256[fname]:
            raise SystemExit(f"pinned cache file changed: {fname}")

    eval_cfg = {"walk_forward": {"calibration_window_days": calibration, "step_days": 1}}
    models_cfg = load_models_config()
    preds = {}
    for name in ["baseline", "B1_ramp", "B1_scaled"]:
        if name == "B1_scaled":  # gate A0 must pass before the new variant runs
            for ref in ["baseline", "B1_ramp"]:
                cached = pd.read_csv(CACHE / PINNED[ref])
                d = np.abs(grid(preds[ref]) - grid(cached)).max()
                print(f"A0 {ref}: max |delta| vs pinned cache = {d:.3e}")
                if d > 1e-9:
                    raise SystemExit(f"GATE A0 FAIL: {ref} refit differs from the pinned cache by {d}")
        Xa, Ya = prepared[name]
        t0 = time.time()
        print(f"[fit] {name} X={Xa.shape} ...", flush=True)
        frame = run_model(name, LEARLassoModel(models_cfg["lear_lasso"]), Xa, Ya,
                          eval_cfg=eval_cfg, first_origin=origins.min())
        frame.to_csv(OUT / f"b12a_pred_{name}.csv", index=False, lineterminator="\n")
        preds[name] = frame
        print(f"      {len(frame) // 24} origins in {time.time() - t0:.0f}s", flush=True)

    # ---- scoring ------------------------------------------------------------
    E = {"baseline": grid(preds["baseline"]), "B1_ramp": grid(preds["B1_ramp"]),
         "B1_scaled": grid(preds["B1_scaled"])}
    fam = {key: dash.load_preds(CACHE / f, dash.SHA256[f])[0] for key, f in FAMILY.items()}
    fam["B1_ramp"] = E["B1_ramp"]  # identical to the pinned file (gate A0)
    base_mae = dash.mae(E["baseline"])
    keys = list(FAMILY) + ["B1_scaled"]
    errs = {**fam, "B1_scaled": E["B1_scaled"]}
    p_raw = [dash.dm_multivariate(E["baseline"], errs[key]) for key in keys]
    p_holm8 = dash.holm(p_raw)
    p_holm7 = dash.holm(p_raw[:-1])
    thesis = pd.read_csv(REPO / "reports" / "tables" / "physical_ablation.csv").set_index("variant")
    b1_pct = 100 * (dash.mae(E["B1_ramp"]) - base_mae) / base_mae
    ok = (round(base_mae, 4) == thesis.loc["baseline", "mae"]
          and round(dash.mae(E["B1_ramp"]), 4) == thesis.loc["B1_ramp", "mae"]
          and round(b1_pct, 2) == thesis.loc["B1_ramp", "pct"]
          and abs(p_raw[0] - thesis.loc["B1_ramp", "p_raw"]) < 1e-12
          and abs(p_holm7[0] - thesis.loc["B1_ramp", "p_holm"]) < 1e-12)
    print(f"A0 thesis numbers: base {base_mae:.4f}, B1 {dash.mae(E['B1_ramp']):.4f}, {b1_pct:.2f} %, "
          f"p {p_raw[0]:.6e}, Holm(7) {p_holm7[0]:.6e} -> {'PASS' if ok else 'FAIL'}")
    if not ok:
        raise SystemExit("GATE A0 FAIL: thesis numbers not reproduced")

    rows = [dict(variant="baseline", mae=base_mae, pct_vs_base=np.nan, p_one_sided_vs_base=np.nan,
                 p_holm_family7=np.nan, p_holm_family8=np.nan, k=np.nan)]
    for key, pr, h8 in zip(keys, p_raw, p_holm8):
        if key not in ("B1_ramp", "B1_scaled"):
            continue
        m = dash.mae(errs[key])
        rows.append(dict(variant=key, mae=m, pct_vs_base=100 * (m - base_mae) / base_mae,
                         p_one_sided_vs_base=pr,
                         p_holm_family7=p_holm7[keys.index(key)] if key != "B1_scaled" else np.nan,
                         p_holm_family8=h8, k=k if key == "B1_scaled" else 1.0))
    p_sc_better = dash.dm_multivariate(E["B1_ramp"], E["B1_scaled"])  # B1_scaled better than B1
    p_two = 2 * min(p_sc_better, 1 - p_sc_better)
    rows.append(dict(variant="B1_scaled vs B1_ramp (two-sided DM)", mae=dash.mae(E["B1_scaled"]),
                     pct_vs_base=100 * (dash.mae(E["B1_scaled"]) - dash.mae(E["B1_ramp"])) / dash.mae(E["B1_ramp"]),
                     p_one_sided_vs_base=np.nan, p_holm_family7=np.nan, p_holm_family8=np.nan, k=k,
                     p_two_sided=p_two, p_one_sided_scaled_better=p_sc_better))
    out = pd.DataFrame(rows)
    out.insert(len(out.columns), "n_hours_k", n_k)
    out.insert(len(out.columns), "pool_days", len(common))
    out.to_csv(OUT / "b12a_b1_scaled.csv", index=False)
    print(out.to_string(index=False))
    print("Holm family 8 (all):", dict(zip(keys, [f"{x:.4g}" for x in p_holm8])))


if __name__ == "__main__":
    main()

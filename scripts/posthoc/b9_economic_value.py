"""B9 (post-hoc, EV integration 2026-11-01): economic value of the frozen forecasts.

Section 4-10 (docs/audit/thesis_economic_value_for_claude_code.md, section 1).
Each frozen v1.0-results test forecast drives a day-ahead operating decision
that is then settled at the REALISED price; the result is compared with the
same decision taken under perfect foresight. Nothing is refitted and no price
other than the benchmark's own y_true is used.

Two decisions, each scheduled independently per test day (728 days x 24 h):

  battery arbitrage  price-taker MILP (scipy.optimize.milp / HiGHS): charge
                     c_h, discharge d_h in [0, P]; binary mode u_h with
                     c_h <= P u_h and d_h <= P (1 - u_h), so no simultaneous
                     charge and discharge; SoC_t = sum_{h<=t} (eta c_h - d_h/eta)
                     in [0, E], SoC_24 = 0, eta = sqrt(round-trip efficiency).
                     Objective: max sum p_h (d_h - c_h) - deg sum (c_h + d_h),
                     with p the forecast; realised profit uses y_true on the
                     schedule the forecast chose. Base case 1 MW / 2 MWh / 90 %
                     / deg 0; four sensitivity designs.
                     Solved to the EXACT optimum: HiGHS mip_rel_gap = 0 (scipy
                     1.17.1, bundled HiGHS 1.12.0). The audit file's reference
                     values used the default gap 1e-4; only two near-zero
                     V3 p-values (regime-aware vs static, 1 h and 4 h designs)
                     differ, and the gates carry the exact-optimum values
                     (author decision 2026-11-01, logs/decisions.md).
                     A plain LP without u_h charges and discharges at once in
                     about 131 perfect-foresight hours (burning energy to
                     collect negative prices), which one inverter cannot do.
  flexible load      buy 4 MWh a day, at most 1 MW per hour, in the 4 hours
                     with the lowest forecast price; reference = flat
                     consumption (4 x daily mean realised price).

DM tests: HAC helper hac_p from b8_merit_order_diagnostics (project bandwidth
max(1, floor(4 (n/100)^(2/9))), L = 6 for 728 days), two-sided as
2 min(p, 1 - p), Holm within each family (battery: 6 tests, flexible load:
4 tests; neither family was pre-specified). Sensitivity p-values are raw
two-sided and are robustness only, not a new inference family.

Outputs (reports/posthoc/ only):
  b9a_battery_base.csv         V1  profit (2 yrs), % of perfect foresight, loss days
  b9b_battery_dm.csv           V2  daily-profit DM, Holm over 6
  b9c_battery_sensitivity.csv  V3  four alternative designs
  b9d_flex_load.csv            V4  cost (2 yrs), % of perfect-foresight saving
  b9e_flex_dm.csv              V5  daily-cost DM, Holm over 4
  b9f_spread.csv               V6  mean forecast daily spread, % of actual

GATES (abort on failure, before anything is written): V0 y_true identical in
all seven files; V1-V6 equal the published values in GATES below at the
tolerance of the instruction file; perfect foresight >= every model on every
day (1e-6); no schedule charges and discharges in the same hour; SoC within
[0, E] and ending at 0. The same values are pinned in
tests/test_posthoc_economic_value.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix, hstack, identity, vstack
from statsmodels.stats.multitest import multipletests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from b8_merit_order_diagnostics import hac_p  # noqa: E402

BASE = REPO_ROOT / "data" / "processed" / "baselines"
OUT = REPO_ROOT / "reports" / "posthoc"

MODELS = {
    "Naive": "naive.csv",
    "SARIMAX": "sarimax.csv",
    "LEAR-LASSO": "lear_lasso.csv",
    "LightGBM": "lightgbm.csv",
    "LSTM": "lstm.csv",
    "Static ens.": "ensemble_static.csv",
    "Regime-aware ens.": "ensemble_regime.csv",
}
PF = "Perfect foresight"
H = 24
TOL = 1e-6
# (P MW, E MWh, round-trip efficiency, degradation EUR/MWh)
BASE_DESIGN = (1.0, 2.0, 0.90, 0.0)
SENS = {
    "1h, 90%": (1.0, 1.0, 0.90, 0.0),
    "4h, 90%": (1.0, 4.0, 0.90, 0.0),
    "2h, 80%": (1.0, 2.0, 0.80, 0.0),
    "2h, 90%, 5 EUR/MWh deg.": (1.0, 2.0, 0.90, 5.0),
}
SENS_MODELS = ["Naive", "LEAR-LASSO", "LightGBM", "LSTM", "Static ens.", "Regime-aware ens."]
BATTERY_DM = [("LEAR-LASSO", "LSTM"), ("LEAR-LASSO", "LightGBM"), ("LightGBM", "LSTM"),
              ("Static ens.", "LEAR-LASSO"), ("Regime-aware ens.", "Static ens."), ("LEAR-LASSO", "Naive")]
SENS_DM = {"p2 LEAR vs LGBM": ("LEAR-LASSO", "LightGBM"), "p2 LEAR vs LSTM": ("LEAR-LASSO", "LSTM"),
           "p2 RA vs static": ("Regime-aware ens.", "Static ens.")}
FLEX_DM = [("LSTM", "LEAR-LASSO"), ("LSTM", "LightGBM"), ("Static ens.", "LSTM"), ("Regime-aware ens.", "Static ens.")]
FLEX_MWH = 4

# Published gate values (docs/audit/thesis_economic_value_for_claude_code.md, section 1;
# V3 regime-aware-vs-static p for 1h and 4h updated to the exact optimum 2026-11-01)
GATES = {
    "V1": {  # profit EUR 2y, % of perfect, loss days
        PF: (37448.40, 100.00, 0), "Naive": (28287.46, 75.54, 11), "SARIMAX": (32909.70, 87.88, 1),
        "LEAR-LASSO": (33317.77, 88.97, 1), "LightGBM": (32909.11, 87.88, 0), "LSTM": (31876.68, 85.12, 0),
        "Static ens.": (33798.89, 90.25, 0), "Regime-aware ens.": (33786.50, 90.22, 0),
    },
    "V2": [(1441.09, 0.0000, 0.0000), (408.66, 0.0116, 0.0232), (1032.42, 0.0000, 0.0000),
           (481.12, 0.0001, 0.0003), (-12.38, 0.5945, 0.5945), (5030.31, 0.0000, 0.0000)],
    "V3": {  # perfect EUR, % for SENS_MODELS, then the three raw p
        "1h, 90%": (20641.2, 71.50, 85.75, 83.20, 79.72, 87.40, 87.42, 0.0001, 0.0000, 0.8015),
        "4h, 90%": (61548.8, 76.99, 90.86, 90.22, 89.72, 92.49, 92.45, 0.0707, 0.0009, 0.5358),
        "2h, 80%": (28596.1, 66.73, 86.07, 85.33, 82.22, 87.89, 87.89, 0.1632, 0.0000, 0.9403),
        "2h, 90%, 5 EUR/MWh deg.": (17119.4, 50.13, 80.60, 79.20, 76.75, 83.45, 83.51, 0.1500, 0.0003, 0.5885),
    },
    "V4": {  # cost EUR 2y, % of perfect-foresight saving
        "Naive": (67013.63, 77.71), "SARIMAX": (62630.50, 91.27), "LEAR-LASSO": (62721.55, 90.99),
        "LightGBM": (62462.69, 91.79), "LSTM": (62404.05, 91.97), "Static ens.": (61951.31, 93.37),
        "Regime-aware ens.": (61981.71, 93.28), PF: (59810.02, 100.00),
    },
    "V4_flat": 92130.7,
    "V5": [(317.50, 0.1476, 0.4429), (58.64, 0.7225, 0.7225), (452.74, 0.0000, 0.0001), (-30.40, 0.1526, 0.4429)],
    "V6_actual": 26.92,
    "V6": {"Naive": 99.98, "SARIMAX": 98.25, "LEAR-LASSO": 94.84, "LightGBM": 87.30, "LSTM": 89.87,
           "Static ens.": 88.41, "Regime-aware ens.": 88.50},
}


def load_matrices() -> tuple[pd.Index, np.ndarray, dict[str, np.ndarray]]:
    """728 x 24 forecast matrix per model and the realised matrix Y (gate V0)."""
    preds, truths, origins = {}, {}, None
    for m, f in MODELS.items():
        df = pd.read_csv(BASE / f)
        p = df.pivot(index="origin", columns="hour", values="y_pred").sort_index()
        t = df.pivot(index="origin", columns="hour", values="y_true").sort_index()
        assert p.shape == (728, H) and not p.isna().any().any(), m
        if origins is None:
            origins = p.index
        assert p.index.equals(origins), m
        preds[m], truths[m] = p.to_numpy(float), t.to_numpy(float)
    y = truths["Naive"]
    for m, t in truths.items():
        if not np.array_equal(t, y):
            raise SystemExit(f"GATE V0 FAIL: y_true differs in {m}")
    return origins, y, preds


class Battery:
    """Daily price-taker MILP; variables x = [c (24), d (24), u (24)]."""

    def __init__(self, P: float, E: float, rte: float, deg: float):
        self.P, self.E, self.deg = P, E, deg
        self.eta = float(np.sqrt(rte))
        low = csr_matrix(np.tril(np.ones((H, H))))
        soc = hstack([self.eta * low, -low / self.eta, csr_matrix((H, H))])  # SoC_t for every t
        end = csr_matrix(np.concatenate([np.full(H, self.eta), np.full(H, -1 / self.eta), np.zeros(H)]))
        eye, zero = identity(H, format="csr"), csr_matrix((H, H))
        mode_c = hstack([eye, zero, -P * eye])   # c - P u <= 0
        mode_d = hstack([zero, eye, P * eye])    # d + P u <= P
        self.soc_matrix = soc.toarray()
        self.constraints = [
            LinearConstraint(soc, 0.0, E),
            LinearConstraint(end, 0.0, 0.0),
            LinearConstraint(vstack([mode_c, mode_d]),
                             np.full(2 * H, -np.inf), np.concatenate([np.zeros(H), np.full(H, P)])),
        ]
        self.bounds = Bounds(np.zeros(3 * H), np.concatenate([np.full(2 * H, P), np.ones(H)]))
        self.integrality = np.concatenate([np.zeros(2 * H), np.ones(H)])

    def schedule(self, p: np.ndarray) -> np.ndarray:
        """Return x maximising p.(d - c) - deg.(c + d)."""
        cost = np.concatenate([p + self.deg, -p + self.deg, np.zeros(H)])
        res = milp(cost, constraints=self.constraints, bounds=self.bounds, integrality=self.integrality,
                   options={"mip_rel_gap": 0})
        if not res.success:
            raise RuntimeError(res.message)
        return res.x

    def profit(self, x: np.ndarray, y: np.ndarray) -> float:
        c, d = x[:H], x[H:2 * H]
        return float(y @ (d - c) - self.deg * (c + d).sum())

    def check(self, x: np.ndarray) -> None:
        c, d = x[:H], x[H:2 * H]
        if (np.minimum(c, d) > TOL).any():
            raise SystemExit("GATE FAIL: simultaneous charge and discharge")
        soc = self.soc_matrix @ x
        if soc.min() < -TOL or soc.max() > self.E + TOL or abs(soc[-1]) > TOL:
            raise SystemExit(f"GATE FAIL: SoC out of range ({soc.min()}, {soc.max()}, end {soc[-1]})")


def run_battery(design: tuple, y: np.ndarray, preds: dict[str, np.ndarray], models: list[str]) -> pd.DataFrame:
    """Daily realised profit (728 x models+PF) for one design, with the physical gates."""
    bat = Battery(*design)
    daily = {}
    for m in [PF] + models:
        f = y if m == PF else preds[m]
        prof = np.empty(len(y))
        for i in range(len(y)):
            x = bat.schedule(f[i])
            bat.check(x)
            prof[i] = bat.profit(x, y[i])
        daily[m] = prof
    out = pd.DataFrame(daily)
    worst = (out[models].sub(out[PF], axis=0)).max().max()
    if worst > TOL:
        raise SystemExit(f"GATE FAIL: a model beats perfect foresight on a day by {worst}")
    return out


def dm_two_sided(d: np.ndarray) -> float:
    p1 = hac_p(d)
    return float(min(1.0, 2 * min(p1, 1 - p1)))


def check(name: str, got: float, want: float, tol: float, rel: bool = False) -> None:
    bad = abs(got - want) > (tol * abs(want) if rel else tol)
    if bad:
        raise SystemExit(f"GATE {name} FAIL: got {got:.6f}, published {want} (tol {tol}{' rel' if rel else ''})")


def main() -> None:
    origins, y, preds = load_matrices()
    print("V0 pass: y_true identical in all 7 files, 728 x 24")
    names = list(MODELS)

    # ---- battery, base case (V1, V2) -----------------------------------------
    daily = run_battery(BASE_DESIGN, y, preds, names)
    tot = daily.sum()
    v1 = pd.DataFrame({"profit_eur_2y": tot, "pct_of_perfect": 100 * tot / tot[PF],
                       "loss_days": (daily < -TOL).sum()})
    for m, (eur, pct, loss) in GATES["V1"].items():
        check(f"V1 {m} EUR", v1.loc[m, "profit_eur_2y"], eur, 0.005, rel=True)
        check(f"V1 {m} %", v1.loc[m, "pct_of_perfect"], pct, 0.2)
        check(f"V1 {m} loss days", v1.loc[m, "loss_days"], loss, 0)

    rows = []
    for a, b in BATTERY_DM:
        d = (daily[a] - daily[b]).to_numpy()
        rows.append({"model_a": a, "model_b": b, "delta_eur_2y": d.sum(), "p_two_sided": dm_two_sided(d)})
    v2 = pd.DataFrame(rows)
    v2["p_holm"] = multipletests(v2["p_two_sided"], method="holm")[1]
    for i, (eur, p2, ph) in enumerate(GATES["V2"]):
        check(f"V2 row {i} EUR", v2.loc[i, "delta_eur_2y"], eur, 0.005, rel=True)
        check(f"V2 row {i} p", v2.loc[i, "p_two_sided"], p2, 0.003)
        check(f"V2 row {i} Holm", v2.loc[i, "p_holm"], ph, 0.003)

    # ---- battery, sensitivity (V3) -------------------------------------------
    rows = []
    for name, design in SENS.items():
        dd = run_battery(design, y, preds, SENS_MODELS)
        t = dd.sum()
        r = {"config": name, "P_mw": design[0], "E_mwh": design[1], "round_trip": design[2],
             "deg_eur_mwh": design[3], "perfect_eur": t[PF]}
        r.update({m: 100 * t[m] / t[PF] for m in SENS_MODELS})
        r.update({k: dm_two_sided((dd[a] - dd[b]).to_numpy()) for k, (a, b) in SENS_DM.items()})
        rows.append(r)
    v3 = pd.DataFrame(rows).set_index("config")
    cols = ["perfect_eur"] + SENS_MODELS + list(SENS_DM)
    for name, vals in GATES["V3"].items():
        for col, want in zip(cols, vals):
            if col == "perfect_eur":
                check(f"V3 {name} perfect", v3.loc[name, col], want, 0.005, rel=True)
            else:
                check(f"V3 {name} {col}", v3.loc[name, col], want, 0.01 if col.startswith("p2") else 0.2)

    # ---- flexible load (V4, V5) ----------------------------------------------
    flat = FLEX_MWH * y.mean(axis=1)
    fcost = {}
    for m in names + [PF]:
        f = y if m == PF else preds[m]
        idx = np.argsort(f, axis=1, kind="stable")[:, :FLEX_MWH]
        fcost[m] = np.take_along_axis(y, idx, axis=1).sum(axis=1)
    fcost = pd.DataFrame(fcost)
    ct = fcost.sum()
    v4 = pd.DataFrame({"cost_eur_2y": ct, "pct_of_perfect_saving": 100 * (flat.sum() - ct) / (flat.sum() - ct[PF])})
    check("V4 flat", flat.sum(), GATES["V4_flat"], 0.005, rel=True)
    for m, (eur, pct) in GATES["V4"].items():
        check(f"V4 {m} EUR", v4.loc[m, "cost_eur_2y"], eur, 0.005, rel=True)
        check(f"V4 {m} %", v4.loc[m, "pct_of_perfect_saving"], pct, 0.2)
    v4["flat_cost_eur_2y"] = flat.sum()

    rows = []
    for a, b in FLEX_DM:
        d = (fcost[b] - fcost[a]).to_numpy()  # > 0 where `a` is cheaper
        rows.append({"cheaper": a, "than": b, "saving_eur_2y": d.sum(), "p_two_sided": dm_two_sided(d)})
    v5 = pd.DataFrame(rows)
    v5["p_holm"] = multipletests(v5["p_two_sided"], method="holm")[1]
    for i, (eur, p2, ph) in enumerate(GATES["V5"]):
        check(f"V5 row {i} EUR", v5.loc[i, "saving_eur_2y"], eur, 0.005, rel=True)
        check(f"V5 row {i} p", v5.loc[i, "p_two_sided"], p2, 0.003)
        check(f"V5 row {i} Holm", v5.loc[i, "p_holm"], ph, 0.003)

    # ---- daily spread (V6) ---------------------------------------------------
    actual = float((y.max(axis=1) - y.min(axis=1)).mean())
    check("V6 actual spread", actual, GATES["V6_actual"], 0.01)
    v6 = pd.DataFrame({"forecast_spread_mean": {m: float((preds[m].max(1) - preds[m].min(1)).mean()) for m in names}})
    v6["pct_of_actual"] = 100 * v6["forecast_spread_mean"] / actual
    v6["actual_spread_mean"] = actual
    for m, pct in GATES["V6"].items():
        check(f"V6 {m}", v6.loc[m, "pct_of_actual"], pct, 0.2)

    print("V1-V6 pass; physical gates pass (no simultaneous c/d, SoC in [0, E] ending at 0, PF >= every model daily)")
    OUT.mkdir(parents=True, exist_ok=True)
    v1.rename_axis("model").to_csv(OUT / "b9a_battery_base.csv")
    v2.to_csv(OUT / "b9b_battery_dm.csv", index=False)
    v3.to_csv(OUT / "b9c_battery_sensitivity.csv")
    v4.rename_axis("model").to_csv(OUT / "b9d_flex_load.csv")
    v5.to_csv(OUT / "b9e_flex_dm.csv", index=False)
    v6.rename_axis("model").to_csv(OUT / "b9f_spread.csv")
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        for tag, t in [("V1", v1), ("V2", v2), ("V3", v3), ("V4", v4), ("V5", v5), ("V6", v6)]:
            print(f"\n{tag}\n{t.round(4).to_string()}")


if __name__ == "__main__":
    main()

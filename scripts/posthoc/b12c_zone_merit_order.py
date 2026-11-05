"""B12c (post hoc, pre-registered in docs/audit/sensitivity_b12_phase1.md, analysis C).

Do the 4-9 merit-order results hold when residual load covers the whole DE-AT-LU
price zone instead of Germany only?

  rl_zone = (load_DE + load_AT) - (wind_DE + solar_DE + wind_AT + solar_AT)   [GW]

DE terms are b8's own (Energy-Charts ec_public_power: Load, Wind onshore + offshore,
Solar). AT terms come from the pinned snapshot ec_public_power_at (Energy-Charts,
country=at; Austria has no offshore wind), joined on the same timestamps with the
same DST handling (keep='first'). Luxembourg is left out: its load is about 1 % of
the zone.

The analysis is b8_merit_order_diagnostics.py sections 2.1 (deciles, within-decile
OLS slope, MAE per decile) and 2.2 (the four segment DM tests, HAC, Holm over the
four two-sided tests), copied with the residual-load column as a parameter.

GATES: C0 -- with b8's DE-only column the parametric code reproduces b8a and b8b
exactly (max |delta| <= 1e-12); C1 -- share of hours where rl_zone and the DE-only
residual load fall in the same decile (reported).

Outputs: reports/posthoc/b12c_zone_deciles.csv, b12c_zone_segment_dm.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b8_merit_order_diagnostics as b8  # noqa: E402

from src.data.sources.snapshot import load_series  # noqa: E402

PH = REPO / "reports" / "posthoc"
RA, LEAR, LGBM, LSTM = b8.RA, b8.LEAR, b8.LGBM, b8.LSTM
TOL = 1e-12


def deciles_and_dm(df: pd.DataFrame, rl: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """b8 sections 2.1 and 2.2 with `rl` as the residual-load column."""
    models = list(b8.MODELS)
    h = df.dropna(subset=[rl]).copy()
    h["decile"] = pd.qcut(h[rl], 10, labels=range(1, 11)).astype(int)
    rows = []
    for k, g in h.groupby("decile"):
        slope = float(np.polyfit(g[rl], g["price"], 1)[0])
        r = {"decile": k, "hours": len(g), "rl_min_gw": g[rl].min(), "rl_max_gw": g[rl].max(),
             "rl_mean_gw": g[rl].mean(), "price_mean": g["price"].mean(), "slope_eur_mwh_per_gw": slope}
        r.update({f"mae_{m}": g[f"ae_{m}"].mean() for m in models})
        rows.append(r)
    dec = pd.DataFrame(rows)
    dec["r_mae_regime_vs_slope"] = float(np.corrcoef(dec[f"mae_{RA}"], dec["slope_eur_mwh_per_gw"])[0, 1])
    tests = [(10, LEAR, LGBM), (10, LEAR, LSTM), (10, LEAR, RA), (1, LGBM, LEAR)]
    rows = []
    for k, better, other in tests:
        g = h[h["decile"] == k]
        day = g.groupby(g["origin"])[[f"ae_{better}", f"ae_{other}"]].mean()
        d = (day[f"ae_{other}"] - day[f"ae_{better}"]).values
        p1 = b8.hac_p(d)
        rows.append({"segment": "top decile" if k == 10 else "bottom decile", "decile": k, "days": len(day),
                     "bandwidth": b8.bandwidth(len(day)), "hypothesis": f"{better} better than {other}",
                     "better": better, "other": other, "mae_better_daily": day[f"ae_{better}"].mean(),
                     "mae_other_daily": day[f"ae_{other}"].mean(), "p_one_sided": p1,
                     "p_two_sided": float(min(1.0, 2 * min(p1, 1 - p1)))})
    seg = pd.DataFrame(rows)
    seg["p_holm_two_sided"] = multipletests(seg["p_two_sided"], method="holm")[1]
    return dec, seg, h[["decile"]]


def max_dev(new: pd.DataFrame, ref: pd.DataFrame, key: str) -> float:
    a, b = new.set_index(key), ref.set_index(key)
    cols = [c for c in b.columns if c in a.columns and pd.api.types.is_numeric_dtype(b[c])]
    return float(max((a.loc[b.index, c] - b[c]).abs().max() for c in cols))


def main() -> None:
    df = b8.load_join()

    # ---- C0: DE-only column reproduces b8a / b8b -----------------------------------
    dec_de, seg_de, lab_de = deciles_and_dm(df, "residual_load")
    d_a = max_dev(dec_de, pd.read_csv(PH / "b8a_merit_order_deciles.csv"), "decile")
    d_b = max_dev(seg_de, pd.read_csv(PH / "b8b_segment_dm.csv"), "hypothesis")
    print(f"C0 max |delta| vs b8a {d_a:.3e}, vs b8b {d_b:.3e}")
    if max(d_a, d_b) > TOL:
        raise SystemExit("GATE C0 FAIL: parametric code does not reproduce b8a/b8b")

    # ---- zone residual load --------------------------------------------------------
    at = load_series("ec_public_power_at")
    at = at[~at.index.duplicated(keep="first")]
    at_gw = pd.DataFrame({"load_at": at["Load"], "wind_at": at["Wind onshore"], "solar_at": at["Solar"]}) / 1000.0
    df = df.join(at_gw, how="left")
    df["rl_zone"] = (df["load"] + df["load_at"]) - (df["wind"] + df["solar"] + df["wind_at"] + df["solar_at"])
    de_formula = df["load"] - df["wind"] - df["solar"]
    gap = (de_formula - df["residual_load"]).abs()
    print(f"DE part (load - wind - solar) vs EC 'Residual load': max |diff| {gap.max():.4f} GW, "
          f"mean {gap.mean():.4f} GW")
    print(f"rl_zone missing on {int(df['rl_zone'].isna().sum())} of {len(df)} test hours; "
          f"mean rl_zone {df['rl_zone'].mean():.2f} GW vs DE {df['residual_load'].mean():.2f} GW; "
          f"AT load mean {df['load_at'].mean():.2f} GW")

    dec_z, seg_z, lab_z = deciles_and_dm(df, "rl_zone")
    both = lab_de.join(lab_z, lsuffix="_de", rsuffix="_zone", how="inner")
    overlap = float((both["decile_de"] == both["decile_zone"]).mean())
    print(f"C1 same decile on {overlap:.4f} of {len(both)} hours")

    dec_z.insert(0, "rl_column", "rl_zone")
    dec_z["c1_same_decile_share"] = overlap
    dec_z.to_csv(PH / "b12c_zone_deciles.csv", index=False)
    seg = seg_z.merge(seg_de[["hypothesis", "days", "mae_better_daily", "mae_other_daily", "p_one_sided",
                              "p_two_sided", "p_holm_two_sided"]],
                      on="hypothesis", suffixes=("_zone", "_de_only"))
    seg.to_csv(PH / "b12c_zone_segment_dm.csv", index=False)

    mid = dec_z[dec_z["decile"].between(3, 8)]
    mid_de = dec_de[dec_de["decile"].between(3, 8)]
    print("\nslopes (EUR/MWh per GW)   zone | DE-only")
    print(f"  bottom   {dec_z.loc[0, 'slope_eur_mwh_per_gw']:.2f} | {dec_de.loc[0, 'slope_eur_mwh_per_gw']:.2f}")
    print(f"  mid 3-8  {mid['slope_eur_mwh_per_gw'].min():.2f}-{mid['slope_eur_mwh_per_gw'].max():.2f} | "
          f"{mid_de['slope_eur_mwh_per_gw'].min():.2f}-{mid_de['slope_eur_mwh_per_gw'].max():.2f}")
    print(f"  top      {dec_z.loc[9, 'slope_eur_mwh_per_gw']:.2f} | {dec_de.loc[9, 'slope_eur_mwh_per_gw']:.2f}")
    for m in (RA, LEAR, LGBM):
        print(f"MAE {m:<24} bottom {dec_z.loc[0, f'mae_{m}']:.2f} | mid {mid[f'mae_{m}'].min():.2f}-"
              f"{mid[f'mae_{m}'].max():.2f} | top {dec_z.loc[9, f'mae_{m}']:.2f}   "
              f"(DE: {dec_de.loc[0, f'mae_{m}']:.2f} | {mid_de[f'mae_{m}'].min():.2f}-"
              f"{mid_de[f'mae_{m}'].max():.2f} | {dec_de.loc[9, f'mae_{m}']:.2f})")
    print(f"r(MAE regime, slope) zone {dec_z['r_mae_regime_vs_slope'].iloc[0]:.2f}, "
          f"DE {dec_de['r_mae_regime_vs_slope'].iloc[0]:.2f}")
    print("\nsegment DM (Holm over four two-sided)")
    print(seg[["hypothesis", "days_zone", "mae_better_daily_zone", "mae_other_daily_zone", "p_one_sided_zone",
               "p_holm_two_sided_zone", "days_de_only", "p_one_sided_de_only", "p_holm_two_sided_de_only"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()

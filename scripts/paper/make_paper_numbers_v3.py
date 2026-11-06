"""Paper v3 numbers and tables (Applied Energy). Complements make_paper_numbers.py (v1/v2 macros unchanged).

    python scripts/paper/make_paper_numbers_v3.py [--out paper]

Writes <out>/numbers_v3.tex, <out>/tab_ood_v3.tex, <out>/tab_zone.tex, <out>/tab_ood_windows.tex
from repo CSVs only (no network). GATES (abort before writing):
  P2  every macro equals docs/audit/paper_v3_gates/p2_new_macros_reference.csv (value column, as printed)
  P1  every ph* macro equals thesis tables/posthoc_numbers.tex digit for digit
  C   no macro name collides with paper/numbers.tex
Printing: ASCII digits; negatives as \ensuremath{-}.
"""
from __future__ import annotations
import argparse, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def fmt(v: float, nd: int) -> str:
    return f"{v:.{nd}f}"


def tex(s: str) -> str:
    return s.replace("-", r"\ensuremath{-}", 1) if s.startswith("-") else s


def compute(root: Path) -> tuple[dict[str, str], dict[str, str]]:
    TAB, PH, BASE = root / "reports/tables", root / "reports/posthoc", root / "data/processed/baselines"
    m: dict[str, str] = {}
    rc = pd.read_csv(TAB / "results_canonical.csv"); rch = rc[rc.target == "hourly"].set_index("model")["MAE"]
    m["RegGainMAE"] = fmt(rch["Ensemble (static)"] - rch["Ensemble (regime-aware)"], 3)
    b4b = pd.read_csv(PH / "b4b_selection_effect.csv").set_index("subset")
    tau = float(b4b.threshold_tau.iloc[0]); m["RegTau"] = fmt(tau, 2)
    m["SelShapDist"] = fmt(b4b.loc["calm, top decile of |D-1 mean - calm median| (beyond brief)", "price_D-1_mean_abs_shap"], 2)
    m["SelShapStr"] = fmt(b4b.loc["stressed, all (Table 4-11)", "price_D-1_mean_abs_shap"], 2)
    price = pd.read_csv(root / "data/raw/DE.csv", index_col=0, parse_dates=True).iloc[:, 0].astype(float)
    dmax = price.groupby(price.index.normalize()).max()
    ratio = {}
    for k in ["sarimax", "lear_lasso", "lightgbm", "lstm", "ensemble_static", "ensemble_regime"]:
        d = pd.read_csv(BASE / f"{k}.csv", parse_dates=["origin"])
        st = d.origin.map(lambda o: bool(dmax.get(o - pd.Timedelta(days=1), np.nan) > tau))
        ae = (d.y_true - d.y_pred).abs(); ratio[k] = ae[st].mean() / ae[~st].mean()
    m["StressRatioMin"] = fmt(min(ratio.values()), 1); m["StressRatioMax"] = fmt(max(ratio.values()), 1)
    m["StressRatioLear"] = fmt(ratio["lear_lasso"], 2); m["StressRatioLgbm"] = fmt(ratio["lightgbm"], 2)
    b1 = pd.read_csv(PH / "b1_ood_rescore.csv"); raw = b1[b1.arm == "raw"].set_index("model")
    for mac, k in [("OodBiasLear", "LEAR-LASSO"), ("OodBiasSarimax", "SARIMAX"), ("OodBiasLstm", "LSTM"),
                   ("OodBiasLgbm", "LightGBM"), ("OodBiasRegime", "Ensemble (regime-aware)")]:
        m[mac] = fmt(raw.loc[k, "mean_bias"], 2)
    oo = pd.read_csv(TAB / "ood_recalibration.csv"); w7 = oo[oo.window == 7].set_index("model")
    m["OodRecalWindow"] = "7"; m["OodRecalDays"] = str(int(w7["n days"].iloc[0]))
    names = {"naive": "Naive", "SARIMAX": "Sarimax", "LEAR-LASSO": "Lear", "LightGBM": "Lgbm", "LSTM": "Lstm",
             "Ensemble (static)": "Static", "Ensemble (regime-aware)": "Regime"}
    for k, s in names.items():
        m[f"{s}OodRawCom"] = fmt(w7.loc[k, "rMAE raw"], 3); m[f"{s}OodRecal"] = fmt(w7.loc[k, "rMAE recal"], 3)
    reg = oo[oo.model == "Ensemble (regime-aware)"]["rMAE recal"]
    m["OodRecalRegMin"] = fmt(reg.min(), 3); m["OodRecalRegMax"] = fmt(reg.max(), 3)
    fitted = [k for k in names if k != "naive"]
    rr = pd.read_csv(PH / "b1_ood_rescore_recalibrated.csv")
    m["RegimeOodRecalResc"] = fmt(rr[rr.arm == "exog1"].set_index("model").loc["Ensemble (regime-aware)", "rMAE recal"], 3)
    ex = b1[b1.arm == "exog1"].set_index("model")["rMAE"]
    m["OodRescRmaeMin"] = fmt(ex[fitted].min(), 3); m["OodRescRmaeMax"] = fmt(ex[fitted].max(), 3)
    m["LearOodRescRaw"] = fmt(ex["LEAR-LASSO"], 3)
    a = pd.read_csv(PH / "b12a_b1_scaled.csv").set_index("variant")
    m["AblBaseMAE"] = fmt(a.loc["baseline", "mae"], 3); m["AblBOneMAE"] = fmt(a.loc["B1_ramp", "mae"], 3)
    m["AblBOnePct"] = fmt(a.loc["B1_ramp", "pct_vs_base"], 2); m["AblBOneCutPct"] = fmt(-a.loc["B1_ramp", "pct_vs_base"], 2); m["AblBOneHolm"] = fmt(a.loc["B1_ramp", "p_holm_family7"], 4)
    # ph*: thesis macros (gate P1); values taken from the thesis generator output
    th = (root / "thesis/latex/Latex template 2018/tables/posthoc_numbers.tex").read_text(encoding="utf-8")
    thm = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{\\fnum\{([^}]*)\}\}", th))
    ph = ["phLeMae", "phLeBias", "phLeShareRegime", "phLeShareLear", "phLeShareLgbm", "phZnSame", "phZnSlopeBot",
          "phZnSlopeMidMin", "phZnSlopeMidMax", "phZnSlopeTop", "phZnMaeBot", "phZnMaeMidMin", "phZnMaeMidMax",
          "phZnMaeTop", "phZnTopHolm", "phZnBotHolm", "phZnTopLstmHolm", "phBsK", "phBsPct", "phBsHolm", "phBsVsBoneP"]
    for k in ph:
        m[k] = thm[k]
    return m, thm


def tables(root: Path, m: dict[str, str]) -> dict[str, str]:
    TAB, PH = root / "reports/tables", root / "reports/posthoc"
    oo = pd.read_csv(TAB / "ood_recalibration.csv"); st = pd.read_csv(TAB / "ood_stress.csv").set_index("model")
    w7 = oo[oo.window == 7].set_index("model")
    order = ["naive", "LEAR-LASSO", "SARIMAX", "Ensemble (regime-aware)", "Ensemble (static)", "LSTM", "LightGBM"]
    lab = {"naive": "Naive (similar day)", "Ensemble (regime-aware)": "Regime-aware ensemble", "Ensemble (static)": "Static ensemble"}
    b1 = pd.read_csv(PH / "b1_ood_rescore.csv"); bias = b1[b1.arm == "raw"].set_index("model")["mean_bias"]
    rows = []
    for k in order:
        rows.append(f"{lab.get(k, k)} & {st.loc[k, 'MAE']:.2f} & {tex(fmt(bias[k], 2))} & {st.loc[k, 'rMAE']:.3f} & "
                    f"{w7.loc[k, 'rMAE raw']:.3f} & {w7.loc[k, 'rMAE recal']:.3f}\\\\")
    t_ood = ("% GENERATED by scripts/paper/make_paper_numbers_v3.py from reports/tables/ood_stress.csv, ood_recalibration.csv, reports/posthoc/b1_ood_rescore.csv.\n"
             "\\begin{table}[t]\\centering\\small\n\\caption{Frozen benchmark-era models on live DE-LU data, 2026-01-08 to 2026-06-29. "
             "Columns 2--4: all 173 days, no recalibration; bias is mean forecast minus realised price (\\eur). Columns 5--6: the "
             f"{m['OodRecalDays']} days on which a {m['OodRecalWindow']}-day rolling bias correction is defined, before and after the correction. "
             "rMAE $>1$ means worse than the weekly naive forecast.}\\label{tab:ood}\n"
             "\\begin{tabular}{lrrrrr}\n\\toprule\n & \\multicolumn{3}{c}{173 days, raw} & \\multicolumn{2}{c}{" + m['OodRecalDays'] + " days, rMAE}\\\\\n"
             "\\cmidrule(lr){2-4}\\cmidrule(lr){5-6}\nModel & MAE & Bias & rMAE & Raw & Bias-corrected\\\\\n\\midrule\n" + "\n".join(rows) +
             "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")
    ws = oo.pivot(index="model", columns="window", values="rMAE recal")
    wr = oo.pivot(index="model", columns="window", values="rMAE raw").loc["naive"]
    cols = list(ws.columns)
    wrows = [f"{lab.get(k, k)} & " + " & ".join(f"{ws.loc[k, c]:.3f}" for c in cols) + "\\\\" for k in order if k != "naive"]
    wrows.append("\\midrule\nNaive, uncorrected & " + " & ".join(f"{wr[c]:.3f}" for c in cols) + "\\\\")
    days = oo.groupby("window")["n days"].first()
    t_w = ("% GENERATED by scripts/paper/make_paper_numbers_v3.py from reports/tables/ood_recalibration.csv.\n"
           "\\begin{table}[t]\\centering\\small\n\\caption{Sensitivity of the 2026 bias correction to its window. rMAE after a rolling "
           "bias correction over the previous $w$ days; each column uses the days on which that window is defined.}\\label{tab:ood-windows}\n"
           "\\begin{tabular}{l" + "r" * len(cols) + "}\n\\toprule\nWindow $w$ (days) & " + " & ".join(str(c) for c in cols) + "\\\\\n"
           "Days scored & " + " & ".join(str(int(days[c])) for c in cols) + "\\\\\n\\midrule\n" + "\n".join(wrows) +
           "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")
    z = pd.read_csv(PH / "b12c_zone_deciles.csv").set_index("decile")
    zrows = [f"{d} & {z.loc[d, 'rl_mean_gw']:.1f} & {z.loc[d, 'price_mean']:.1f} & {z.loc[d, 'slope_eur_mwh_per_gw']:.2f} & "
             f"{z.loc[d, 'mae_LEAR-LASSO']:.2f} & {z.loc[d, 'mae_LightGBM']:.2f} & {z.loc[d, 'mae_Ensemble (regime-aware)']:.2f}\\\\" for d in z.index]
    t_z = ("% GENERATED by scripts/paper/make_paper_numbers_v3.py from reports/posthoc/b12c_zone_deciles.csv.\n"
           "\\begin{table}[t]\\centering\\small\n\\caption{Post hoc sensitivity. Merit-order diagnostics with the residual load of the DE+AT "
           "price zone (Luxembourg omitted) instead of Germany alone. Deciles of realised zone residual load; slope of price on residual "
           "load within the decile (\\eur\\ per GW); MAE in \\eur. " + m['phZnSame'] + "\\% of hours stay in the same decile as with German residual load.}\\label{tab:zone}\n"
           "\\begin{tabular}{rrrrrrr}\n\\toprule\nDecile & Residual load (GW) & Mean price & Slope & LEAR-LASSO & LightGBM & Regime-aware\\\\\n\\midrule\n" +
           "\n".join(zrows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")
    return {"tab_ood_v3.tex": t_ood, "tab_ood_windows.tex": t_w, "tab_zone.tex": t_z}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="paper"); ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--ref", default=None); ap.add_argument("--v2numbers", default=None)
    a = ap.parse_args(); root = Path(a.root); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    m, thm = compute(root)
    ref = pd.read_csv(a.ref or root / "docs/audit/paper_v3_gates/p2_new_macros_reference.csv", dtype=str).set_index("macro")["value"]
    bad = [(k, m.get(k), v) for k, v in ref.items() if m.get(k) != v] + [(k, m[k], None) for k in m if k not in ref.index]
    if bad: sys.exit(f"GATE P2 FAILED: {bad}")
    badp1 = [k for k in m if k.startswith("ph") and m[k] != thm.get(k)]
    if badp1: sys.exit(f"GATE P1 FAILED: {badp1}")
    v2 = Path(a.v2numbers or root / "paper/numbers.tex").read_text(encoding="utf-8")
    coll = [k for k in m if re.search(r"\\newcommand\{\\" + k + r"\}", v2)]
    if coll: sys.exit(f"GATE C FAILED: {coll}")
    body = "".join(f"\\newcommand{{\\{k}}}{{{tex(v)}}}\n" for k, v in m.items())
    (out / "numbers_v3.tex").write_text("% GENERATED by scripts/paper/make_paper_numbers_v3.py -- do not edit.\n" + body, encoding="utf-8")
    for fn, t in tables(root, m).items():
        (out / fn).write_text(t, encoding="utf-8")
    print(f"P2 ok ({len(m)} macros), P1 ok, C ok; wrote numbers_v3.tex and 3 tables to {out}")


if __name__ == "__main__":
    main()

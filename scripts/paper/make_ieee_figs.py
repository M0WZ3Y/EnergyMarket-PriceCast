"""IEEE conference version: three figures redrawn at one-column width (8.8 cm), from frozen CSVs only.

    python scripts/paper/make_ieee_figs.py [--out paper_ieee]

The EPSR figures are 13.7-15.3 cm wide; at the IEEE column width (3.5 in = 8.89 cm) their text would print
near 5 pt. These are drawn at 8.8 cm with 7-8 pt text, so they print at >= 7 pt when placed at \\columnwidth.
  27 merit order + MAE by decile     <- reports/posthoc/b8_hourly_join.csv, b8a_merit_order_deciles.csv
  28 generation mix by decile         <- reports/posthoc/b10c_genmix_by_decile.csv
  29 2026 rMAE raw vs bias-corrected  <- reports/tables/results_canonical.csv, ood_recalibration.csv
Writes reports/figures/27..29_*_col_en.{pdf,png} (export-results convention) and copies the PDFs to
<out>/fig_merit_col.pdf, fig_genmix_col.pdf, fig_ood_col.pdf.
GATE (abort before writing): plotted values that the manuscript quotes equal their macros in
paper_epsr/numbers.tex / numbers_v3.tex at printed precision. Palettes as in make_epsr_figs_v12.py
(validated with the dataviz validator).
"""
from __future__ import annotations
import argparse, re, shutil, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CM = 1 / 2.54
W = 8.8
INK, MUTED, GRID = "#222222", "#5a5a58", "#e4e4e2"
FUEL = [("nuclear", "Nuclear", "#6250d6"), ("lignite", "Lignite", "#eb6834"),
        ("hard_coal", "Hard coal", "#1baf7a"), ("gas", "Gas", "#eda100")]
MODEL = [("mae_LEAR-LASSO", "LEAR-LASSO", "#1f5fa8", "o"), ("mae_LightGBM", "LightGBM", "#e09f3e", "s"),
         ("mae_Ensemble (regime-aware)", "Regime-aware ens.", "#333333", "^")]


def style():
    plt.rcParams.update({"font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 7.5, "legend.fontsize": 7,
                         "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": MUTED, "xtick.color": MUTED,
                         "ytick.color": MUTED, "axes.labelcolor": INK, "pdf.fonttype": 42, "savefig.dpi": 300,
                         "font.family": "DejaVu Sans", "axes.linewidth": 0.6})


def macros(root: Path) -> dict[str, str]:
    m = {}
    for f in ("numbers.tex", "numbers_v3.tex"):
        t = (root / "paper_epsr" / f).read_text(encoding="utf-8")
        m.update(dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*$", t, re.M)))
    return {k: v.replace(r"\ensuremath{-}", "-") for k, v in m.items()}


def check(m, name, value, bad):
    s = m[name]; nd = len(s.split(".")[1]) if "." in s else 0
    if f"{value:.{nd}f}" != s:
        bad.append((name, s, f"{value:.{nd}f}"))


def save(fig, root, stem, out, short):
    fd = root / "reports/figures"
    for ext in ("pdf", "png"):
        fig.savefig(fd / f"{stem}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.02)
    shutil.copyfile(fd / f"{stem}.pdf", out / f"{short}.pdf"); plt.close(fig)


def fig_merit(h, d, root, out):
    fig, (a, b) = plt.subplots(2, 1, figsize=(W * CM, 9.4 * CM), layout="constrained", sharex=True,
                               gridspec_kw={"height_ratios": [1.15, 1]})
    a.hexbin(h.residual_load, h.price, gridsize=55, bins="log", cmap="Greys", mincnt=1, linewidths=0, extent=(5, 77, -40, 110))
    a.plot(d.rl_mean_gw, d.price_mean, "-o", color="#2a78d6", ms=3.2, lw=1.2, label="Decile means")
    a.set_ylim(-40, 110); a.set_ylabel("Price (EUR/MWh)")
    a.annotate("steep lower end", (d.rl_mean_gw[1], d.price_mean[1]), xytext=(6, -14), textcoords="offset points", fontsize=7, color=INK)
    a.annotate("steep upper end", (d.rl_mean_gw[10], d.price_mean[10]), xytext=(-62, 12), textcoords="offset points", fontsize=7, color=INK)
    a.legend(frameon=False, loc="upper left", handletextpad=0.3)
    a.set_title("(a) Empirical merit order, 2016-17", loc="left")
    for col, lab, c, mk in MODEL:
        b.plot(d.rl_mean_gw, d[col], marker=mk, ms=3.2, lw=1.1, color=c, label=lab)
    b.set_ylabel("MAE (EUR/MWh)"); b.set_xlabel("Realised residual load (GW); points at decile means")
    b.set_ylim(0, max(d[c[0]].max() for c in MODEL) * 1.12)
    b.yaxis.grid(True, color=GRID, lw=0.5); b.set_axisbelow(True)
    b.legend(frameon=False, loc="upper center", ncol=3, handletextpad=0.3, columnspacing=0.9, handlelength=1.4)
    b.set_title("(b) Forecast error by residual-load decile", loc="left")
    save(fig, root, "27_merit_order_error_col_en", out, "fig_merit_col")


def fig_genmix(g, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 5.4 * CM), layout="constrained")
    x = g.index.values; base = np.zeros(len(g))
    for col, lab, c in FUEL:
        ax.bar(x, g[col], bottom=base, width=0.72, color=c, edgecolor="white", linewidth=0.6, label=lab, zorder=2)
        ax.annotate(lab, (x[-1] + 0.4, base[-1] + g[col].iloc[-1] / 2), xytext=(3, 0), textcoords="offset points",
                    va="center", fontsize=7, color=INK)
        base = base + g[col].values
    ax.set_xticks(x); ax.set_xticklabels([str(v) for v in x])
    ax.set_xlabel("Realised residual-load decile (1 = lowest)"); ax.set_ylabel("Mean output (GW)")
    ax.yaxis.grid(True, color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
    ax.set_xlim(0.4, 12.6); ax.set_ylim(0, base.max() * 1.2)
    ax.legend(frameon=False, loc="upper left", ncol=4, handlelength=0.9, handletextpad=0.3, columnspacing=0.7)
    save(fig, root, "28_generation_mix_by_decile_col_en", out, "fig_genmix_col")


LAB = {"naive": "Naive (similar day)", "SARIMAX": "SARIMAX", "LEAR-LASSO": "LEAR-LASSO", "LightGBM": "LightGBM",
       "LSTM": "LSTM", "Ensemble (static)": "Static ens.", "Ensemble (regime-aware)": "Regime-aware ens."}


def fig_ood(w7, rc, root, out):
    order = list(w7.sort_values("rMAE raw").index)
    fig, ax = plt.subplots(figsize=(W * CM, 5.6 * CM), layout="constrained")
    for i, k in enumerate(order):
        r, c = w7.loc[k, "rMAE raw"], w7.loc[k, "rMAE recal"]
        ax.plot([r, c], [i, i], color="#c9c9c6", lw=1.6, zorder=1, solid_capstyle="round")
        ax.scatter(rc.loc[k, "rMAE"], i, marker="D", s=14, color="#9e9e9e", zorder=3, label="2016-17 test" if i == 0 else None)
        ax.scatter(r, i, s=22, facecolor="white", edgecolor="#b2182b", lw=1.1, zorder=3, label="2026, raw" if i == 0 else None)
        ax.scatter(c, i, s=22, color="#2166ac", zorder=4, label="2026, bias-corrected" if i == 0 else None)
    ax.axvline(1.0, color="#444444", ls="--", lw=0.8, zorder=0)
    ax.set_yticks(range(len(order))); ax.set_yticklabels([LAB[k] for k in order]); ax.invert_yaxis()
    ax.set_xlabel("rMAE (MAE relative to the weekly naive forecast)"); ax.set_xlim(0.3, 1.95)
    ax.xaxis.grid(True, color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.42, 1.0), ncol=3, handletextpad=0.2, columnspacing=0.8)
    save(fig, root, "29_ood_raw_vs_corrected_col_en", out, "fig_ood_col")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="paper_ieee"); ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(); root = Path(a.root); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    P, T = root / "reports/posthoc", root / "reports/tables"
    m = macros(root); bad = []
    d = pd.read_csv(P / "b8a_merit_order_deciles.csv").set_index("decile")
    ra = "mae_Ensemble (regime-aware)"
    for k, v in [("phPeMaeBot", d[ra][1]), ("phPeMaeTop", d[ra][10]), ("phPeSlopeBot", d.slope_eur_mwh_per_gw[1]),
                 ("phPeSlopeTop", d.slope_eur_mwh_per_gw[10]), ("phPeMaeMidMin", d.loc[3:8, ra].min()), ("phPeMaeMidMax", d.loc[3:8, ra].max())]:
        check(m, k, v, bad)
    h = pd.read_csv(P / "b8_hourly_join.csv", usecols=["price", "residual_load"]).dropna()
    g = pd.read_csv(P / "b10c_genmix_by_decile.csv"); g["decile"] = g.decile.astype(int); g = g.set_index("decile")
    for k, v in [("phGmGasBot", g.gas[1]), ("phGmGasTop", g.gas[10]), ("phGmCoalBot", g.hard_coal[1]), ("phGmCoalTop", g.hard_coal[10])]:
        check(m, k, v, bad)
    oo = pd.read_csv(T / "ood_recalibration.csv"); w7 = oo[oo.window == 7].set_index("model")
    rc = pd.read_csv(T / "results_canonical.csv"); rc = rc[rc.target == "hourly"].set_index("model")
    names = {"naive": "Naive", "SARIMAX": "Sarimax", "LEAR-LASSO": "Lear", "LightGBM": "Lgbm", "LSTM": "Lstm",
             "Ensemble (static)": "Static", "Ensemble (regime-aware)": "Regime"}
    for k, s in names.items():
        check(m, f"{s}OodRawCom", w7.loc[k, "rMAE raw"], bad); check(m, f"{s}OodRecal", w7.loc[k, "rMAE recal"], bad)
    if bad:
        sys.exit(f"GATE FAILED: {bad}")
    print("gate ieee figs: merit 6/6, genmix 4/4, ood 14/14 macros equal")
    style(); fig_merit(h, d, root, out); fig_genmix(g, root, out); fig_ood(w7, rc, root, out)
    print("wrote reports/figures/27-29_*_col_en.{pdf,png} and", out / "fig_{merit,genmix,ood}_col.pdf")


if __name__ == "__main__":
    main()

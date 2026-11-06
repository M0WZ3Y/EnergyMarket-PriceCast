"""EPSR v1.2 figures: four system-state visuals from frozen post hoc CSVs (no refits, no network).

    python scripts/paper/make_epsr_figs_v12.py [--out paper_epsr]

Writes reports/figures/23..26_*_en.{pdf,png} (export-results convention) and copies the PDFs to
<out>/fig_genmix.pdf, fig_transfer.pdf, fig_negative.pdf, fig_stress_deciles.pdf.
  23 generation mix by residual-load decile       <- reports/posthoc/b10c_genmix_by_decile.csv      (sec. 4.2)
  24 renewable / load forecast-error transfer     <- b10a_re_error_propagation.csv, b12b_load_error_transfer.csv (sec. 4.3)
  25 system state in negative-price hours         <- b8d_negative_price.csv, b10g_negative_price_mix.csv (sec. 4.4)
  26 stressed vs calm hours by decile             <- b8_hourly_join.csv, data/raw/DE.csv, b4b tau     (sec. 4.6)
GATE (abort before writing): every plotted value that the manuscript quotes equals its macro in
<out>/numbers.tex / numbers_v3.tex at the macro's printed precision; the stressed-hour shares equal the
values verified in docs/audit/paper_epsr_fixes_v1.md (63.7 %, 38.6 %, 26.0 %).
Palettes validated with the dataviz validator (fuel: #6250d6 #eb6834 #1baf7a #eda100; calm/stressed:
#2166ac #b2182b, as fig_regime). Drawn at printed width 13.7 cm, text >= 7 pt.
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
W = 13.7
INK, MUTED, GRID = "#222222", "#5a5a58", "#e4e4e2"
FUEL = [("nuclear", "Nuclear", "#6250d6"), ("lignite", "Lignite", "#eb6834"),
        ("hard_coal", "Hard coal", "#1baf7a"), ("gas", "Gas", "#eda100")]
CALM, STRESS = "#2166ac", "#b2182b"


def style():
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7.5,
                         "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": MUTED, "xtick.color": MUTED,
                         "ytick.color": MUTED, "axes.labelcolor": INK, "pdf.fonttype": 42, "savefig.dpi": 300,
                         "font.family": "DejaVu Sans"})


def macros(out: Path) -> dict[str, str]:
    m = {}
    for f in ("numbers.tex", "numbers_v3.tex"):
        t = (out / f).read_text(encoding="utf-8")
        m.update(dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*$", t, re.M)))
    return {k: v.replace(r"\ensuremath{-}", "-") for k, v in m.items()}


def check(m, name, value, bad):
    s = m[name]
    nd = len(s.split(".")[1]) if "." in s else 0
    if f"{value:.{nd}f}" != s:
        bad.append((name, s, f"{value:.{nd}f}"))


def stress_shares(root: Path) -> tuple[pd.DataFrame, float]:
    tau = float(pd.read_csv(root / "reports/posthoc/b4b_selection_effect.csv").threshold_tau.iloc[0])
    price = pd.read_csv(root / "data/raw/DE.csv", index_col=0, parse_dates=True).iloc[:, 0].astype(float)
    dmax = price.groupby(price.index.normalize()).max()
    j = pd.read_csv(root / "reports/posthoc/b8_hourly_join.csv", usecols=["origin", "decile"], parse_dates=["origin"])
    lab = {o: bool(dmax.get(o - pd.Timedelta(days=1), np.nan) > tau) for o in j.origin.unique()}
    j["stressed"] = j.origin.map(lab)
    sh = j.groupby("stressed").decile.value_counts(normalize=True).unstack(0).fillna(0) * 100
    sh.index = sh.index.astype(int)
    return sh.sort_index(), tau


def save(fig, root: Path, stem: str, out: Path, short: str):
    fd = root / "reports/figures"
    for ext in ("pdf", "png"):
        fig.savefig(fd / f"{stem}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.03)
    shutil.copyfile(fd / f"{stem}.pdf", out / f"{short}.pdf")
    plt.close(fig)


def fig_genmix(g: pd.DataFrame, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 6.2 * CM), layout="constrained")
    x = g.index.values
    base = np.zeros(len(g))
    for col, lab, c in FUEL:
        ax.bar(x, g[col], bottom=base, width=0.74, color=c, edgecolor="white", linewidth=0.8, label=lab, zorder=2)
        mid = base[-1] + g[col].iloc[-1] / 2
        ax.annotate(lab, (x[-1] + 0.42, mid), xytext=(4, 0), textcoords="offset points", va="center",
                    fontsize=7.5, color=INK)
        base = base + g[col].values
    ax.set_xticks(x)
    ax.set_xticklabels([f"{d}\n{rl:.0f}" for d, rl in zip(x, g.residual_load)])
    ax.set_xlabel("Residual-load decile (upper) and its mean residual load in GW (lower)")
    ax.set_ylabel("Mean output (GW)")
    ax.yaxis.grid(True, color=GRID, lw=0.6, zorder=0); ax.set_axisbelow(True)
    ax.set_xlim(0.4, 11.6)
    ax.legend(frameon=False, loc="upper left", ncol=4, handlelength=1.0, handletextpad=0.4, columnspacing=1.0)
    ax.set_ylim(0, base.max() * 1.16)
    save(fig, root, "23_generation_mix_by_decile_en", out, "fig_genmix")


def fig_transfer(re_: pd.DataFrame, ld: pd.DataFrame, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 6.0 * CM), layout="constrained")
    x = re_.bin.values
    for off, b, se, lab, c, mk in [(-0.14, re_.beta_regime, re_.se_regime, "Wind and solar forecast error", "#2a78d6", "o"),
                                   (0.14, ld.load_regime_b_load, ld.load_regime_se_load, "National load forecast error", "#5a5a58", "s")]:
        ax.errorbar(x + off, b, yerr=1.96 * se, fmt=mk, ms=4.5, color=c, ecolor=c, elinewidth=1.0, capsize=0,
                    label=lab, zorder=3, markeredgecolor="white", markeredgewidth=0.6)
    ax.axhline(0, color=MUTED, lw=0.8, zorder=1)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b}\n{v:.0f}" for b, v in zip(x, re_.rl_fc_mean_gw)])
    ax.set_xlabel("Bin of forecast-side residual load (upper) and its mean in GW (lower)")
    ax.set_ylabel("Price-error response\n(EUR/MWh per GW of error)")
    ax.yaxis.grid(True, color=GRID, lw=0.6, zorder=0); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.4, columnspacing=1.6)
    save(fig, root, "24_forecast_error_transfer_en", out, "fig_transfer")


def fig_negative(rows, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 5.6 * CM), layout="constrained")
    y = np.arange(len(rows))
    for i, (lab, a, n) in enumerate(rows):
        ax.plot([a, n], [i, i], color="#c9c9c6", lw=2.0, zorder=1, solid_capstyle="round")
        ax.scatter(a, i, s=36, facecolor="white", edgecolor="#7a7a78", lw=1.3, zorder=3, label="All test hours" if i == 0 else None)
        ax.scatter(n, i, s=40, color="#2a78d6", edgecolor="white", lw=0.6, zorder=4, label="Negative-price hours" if i == 0 else None)
        ax.annotate(f"{n:.1f}", (n, i), xytext=(0, 6), textcoords="offset points", ha="center", va="bottom",
                    fontsize=7, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlabel("Mean over the hours (GW)")
    ax.xaxis.grid(True, color=GRID, lw=0.6, zorder=0); ax.set_axisbelow(True)
    ax.set_xlim(0, 48); ax.set_ylim(len(rows) - 0.4, -0.9)
    ax.legend(frameon=False, loc="lower right", handletextpad=0.3)
    save(fig, root, "25_negative_price_system_state_en", out, "fig_negative")


def fig_stress(sh: pd.DataFrame, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 5.8 * CM), layout="constrained")
    x = sh.index.values; w = 0.38
    ax.bar(x - w / 2, sh[False], width=w, color=CALM, edgecolor="white", linewidth=0.6, label="Calm days (651)", zorder=2)
    ax.bar(x + w / 2, sh[True], width=w, color=STRESS, edgecolor="white", linewidth=0.6, label="Stressed days (77)", zorder=2)
    ax.axvspan(7.5, 10.5, color="#f1f0ec", zorder=0)
    top3s, top3c = sh.loc[8:10, True].sum(), sh.loc[8:10, False].sum()
    ax.text(9, sh[True].max() * 1.04, f"Deciles 8-10: {top3s:.1f}% of stressed-day\nhours, {top3c:.1f}% of calm-day hours",
            ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_xticks(x); ax.set_xlabel("Residual-load decile (1 = lowest)")
    ax.set_ylabel("Share of the regime's hours (%)")
    ax.yaxis.grid(True, color=GRID, lw=0.6, zorder=0); ax.set_axisbelow(True)
    ax.set_ylim(0, sh[True].max() * 1.32)
    ax.legend(frameon=False, loc="upper left", handletextpad=0.4)
    save(fig, root, "26_stress_by_residual_load_decile_en", out, "fig_stress_deciles")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="paper_epsr"); ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(); root = Path(a.root); out = Path(a.out)
    P = root / "reports/posthoc"
    m = macros(out); bad = []
    g = pd.read_csv(P / "b10c_genmix_by_decile.csv"); g["decile"] = g.decile.astype(int); g = g.set_index("decile")
    for k, v in [("phGmGasBot", g.gas[1]), ("phGmGasTop", g.gas[10]), ("phGmCoalBot", g.hard_coal[1]), ("phGmCoalTop", g.hard_coal[10])]:
        check(m, k, v, bad)
    re_ = pd.read_csv(P / "b10a_re_error_propagation.csv")
    lt = pd.read_csv(P / "b12b_load_error_transfer.csv"); ld = lt[lt.binning == "b10"].sort_values("bin").reset_index(drop=True)
    assert (ld.bin.values == re_.bin.values).all() and np.allclose(ld.re_regime_b_re, re_.beta_regime), "binning mismatch"
    rb = re_.set_index("bin")
    for k, v in [("phReBetaTwo", rb.beta_regime[2]), ("phReBetaTwoSe", rb.se_regime[2]), ("phReBetaTop", rb.beta_regime[10]),
                 ("phReBetaTopSe", rb.se_regime[10]), ("phReBetaBot", rb.beta_regime[1]), ("phReBetaBotSe", rb.se_regime[1]),
                 ("phReBetaMidMax", rb.beta_regime[[3, 4, 5, 6]].max()), ("phReBetaUpMin", rb.beta_regime[[7, 8, 9]].min()),
                 ("phReBetaUpMax", rb.beta_regime[[7, 8, 9]].max())]:
        check(m, k, v, bad)
    nd = pd.read_csv(P / "b8d_negative_price.csv").set_index("set"); ng = pd.read_csv(P / "b10g_negative_price_mix.csv").set_index("set")
    A, N = "all test hours", "negative-price hours"
    rows = [("Residual load", nd.rl_mean_gw[A], nd.rl_mean_gw[N]),
            ("Nuclear + lignite", nd.inflexible_mean_gw[A], nd.inflexible_mean_gw[N]),
            ("Wind", nd.wind_mean_gw[A], nd.wind_mean_gw[N]),
            ("Hard coal", ng.hard_coal[A], ng.hard_coal[N]),
            ("Gas", ng.gas[A], ng.gas[N]),
            ("Net exports", -ng.net_cross_border[A], -ng.net_cross_border[N])]
    for k, v in [("phPeNegRL", nd.rl_mean_gw[N]), ("phPeNegInflex", nd.inflexible_mean_gw[N]), ("phNegCoal", ng.hard_coal[N]),
                 ("phNegGas", ng.gas[N]), ("phNegExport", -ng.net_cross_border[N])]:
        check(m, k, v, bad)
    sh, tau = stress_shares(root)
    if f"{tau:.2f}" != m["RegTau"]:
        bad.append(("RegTau", m["RegTau"], f"{tau:.2f}"))
    for lab, v, ref in [("stressed deciles 8-10", sh.loc[8:10, True].sum(), "63.7"), ("stressed decile 10", sh.loc[10, True], "38.6"),
                        ("calm deciles 8-10", sh.loc[8:10, False].sum(), "26.0")]:
        if f"{v:.1f}" != ref:
            bad.append((lab, ref, f"{v:.1f}"))
    if bad:
        sys.exit(f"GATE FAILED: {bad}")
    print("gate v12: genmix 4/4, transfer 9/9, negative 5/5 macros equal; tau equal; stress shares 63.7/38.6/26.0 equal")
    style()
    fig_genmix(g, root, out); fig_transfer(re_, ld, root, out); fig_negative(rows, root, out); fig_stress(sh, root, out)
    print("wrote reports/figures/23-26_*_en.{pdf,png} and", out / "fig_{genmix,transfer,negative,stress_deciles}.pdf")


if __name__ == "__main__":
    main()

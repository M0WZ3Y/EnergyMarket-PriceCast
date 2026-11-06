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


CALM, STRESS = "#2166ac", "#b2182b"
DAILY = {"SARIMAX": "sarimax", "LEAR-LASSO": "lear_lasso", "LightGBM": "lightgbm", "LSTM": "lstm",
         "Static ens.": "ensemble_static", "Regime-aware ens.": "ensemble_regime"}


def daily_ae(root):
    """Daily MAE per fitted model and the D-1 regime label (same construction as make_paper_figs_v3.py)."""
    tau = float(pd.read_csv(root / "reports/posthoc/b4b_selection_effect.csv").threshold_tau.iloc[0])
    price = pd.read_csv(root / "data/raw/DE.csv", index_col=0, parse_dates=True).iloc[:, 0].astype(float)
    dmax = price.groupby(price.index.normalize()).max()
    df = pd.DataFrame({lab: pd.read_csv(root / f"data/processed/baselines/{f}.csv", parse_dates=["origin"])
                       .assign(ae=lambda d: (d.y_true - d.y_pred).abs()).groupby("origin").ae.mean()
                       for lab, f in DAILY.items()})
    df["stressed"] = [bool(dmax.get(o - pd.Timedelta(days=1), np.nan) > tau) for o in df.index]
    return df, tau


def fig_regime(df, root, out):
    import matplotlib.dates as mdates
    fig, (a, b) = plt.subplots(2, 1, figsize=(W * CM, 8.6 * CM), layout="constrained", gridspec_kw={"height_ratios": [1.05, 1]})
    labs = list(DAILY); y = np.arange(len(labs))
    calm = [df.loc[~df.stressed, l].mean() for l in labs]; st = [df.loc[df.stressed, l].mean() for l in labs]
    a.hlines(y, calm, st, color="#c8c8c8", lw=1.1, zorder=1)
    a.scatter(calm, y, s=16, color=CALM, zorder=3, label="Calm days (651)")
    a.scatter(st, y, s=16, color=STRESS, zorder=3, label="Stressed days (77)")
    a.set_yticks(y); a.set_yticklabels(labs); a.invert_yaxis(); a.set_xlabel("MAE (EUR/MWh)")
    a.xaxis.grid(True, color=GRID, lw=0.5); a.set_axisbelow(True)
    a.set_xlim(3.0, 8.6)
    a.legend(frameon=False, loc="lower right", handletextpad=0.2, borderaxespad=0.1)
    a.set_title("(a) Calm vs stressed days", loc="left")
    gain = (df["Static ens."] - df["Regime-aware ens."]).cumsum()
    b.axvspan(pd.Timestamp("2017-01-01"), pd.Timestamp("2017-02-28"), color="#e6e6e6", zorder=0)
    b.plot(gain.index, gain.values, color="#333333", lw=1.0, zorder=2)
    s = gain[df.stressed]; b.scatter(s.index, s.values, s=5, color=STRESS, zorder=3, label="Stressed day")
    b.axhline(0, color="#888888", lw=0.5)
    b.set_ylabel("Cumulative gain\n(EUR/MWh)")
    b.annotate("Jan-Feb 2017", (pd.Timestamp("2016-12-25"), gain.max() * 0.55), ha="right", fontsize=7, color=MUTED)
    b.legend(frameon=False, loc="upper left", handletextpad=0.2)
    b.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7])); b.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    b.set_title("(b) Cumulative gain over the static ensemble", loc="left")
    save(fig, root, "30_regime_combination_col_en", out, "fig_regime_col")


VAL = [("Naive", "Naive (similar day)"), ("SARIMAX", "SARIMAX"), ("LEAR-LASSO", "LEAR-LASSO"), ("LightGBM", "LightGBM"),
       ("LSTM", "LSTM"), ("Static ens.", "Static ens."), ("Regime-aware ens.", "Regime-aware ens.")]


def fig_value(base, deg, flex, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 5.8 * CM), layout="constrained")
    for i, (k, lab) in enumerate(VAL):
        pts = [v for v in (deg.get(k), base[k], flex[k]) if v is not None and not pd.isna(v)]
        ax.plot([min(pts), max(pts)], [i, i], color="#d6d6d3", lw=1.4, zorder=1)
        if deg.get(k) is not None and not pd.isna(deg.get(k)):
            ax.scatter(deg[k], i, s=20, marker="o", facecolor="white", edgecolor="#b2182b", lw=1.1, zorder=3,
                       label="Battery + cycling cost" if i == 0 else None)
        ax.scatter(base[k], i, s=22, marker="o", color="#2a78d6", zorder=4, label="Battery" if i == 0 else None)
        ax.scatter(flex[k], i, s=20, marker="s", color="#5a5a58", zorder=3, label="Flexible load" if i == 0 else None)
    ax.set_yticks(range(len(VAL))); ax.set_yticklabels([v[1] for v in VAL]); ax.invert_yaxis()
    ax.set_xlabel("Share of the perfect-foresight value (%)"); ax.set_xlim(45, 100)
    ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=3, handletextpad=0.2, columnspacing=0.6, fontsize=6.8)
    save(fig, root, "31_scheduling_value_col_en", out, "fig_value_col")


def fig_transfer(re_, ld, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 5.4 * CM), layout="constrained")
    x = re_.bin.values
    for off, bb, se, lab, c, mk in [(-0.15, re_.beta_regime, re_.se_regime, "Wind and solar fc. error", "#2a78d6", "o"),
                                    (0.15, ld.load_regime_b_load, ld.load_regime_se_load, "National load fc. error", "#5a5a58", "s")]:
        ax.errorbar(x + off, bb, yerr=1.96 * se, fmt=mk, ms=3.4, color=c, ecolor=c, elinewidth=0.9, capsize=0, label=lab,
                    zorder=3, markeredgecolor="white", markeredgewidth=0.5)
    ax.axhline(0, color=MUTED, lw=0.7)
    ax.set_xticks(x); ax.set_xlabel("Bin of forecast-side residual load (1 = lowest)")
    ax.set_ylabel("EUR/MWh per GW of error")
    ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.3, columnspacing=1.0)
    save(fig, root, "32_forecast_error_transfer_col_en", out, "fig_transfer_col")


def fig_negative(rows, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 5.0 * CM), layout="constrained")
    for i, (lab, a_, n) in enumerate(rows):
        ax.plot([a_, n], [i, i], color="#c9c9c6", lw=1.6, zorder=1, solid_capstyle="round")
        ax.scatter(a_, i, s=22, facecolor="white", edgecolor="#7a7a78", lw=1.1, zorder=3, label="All test hours" if i == 0 else None)
        ax.scatter(n, i, s=24, color="#2a78d6", zorder=4, label="Negative-price hours" if i == 0 else None)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlabel("Mean over the hours (GW)"); ax.set_xlim(0, 47)
    ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower right", handletextpad=0.2)
    save(fig, root, "33_negative_price_state_col_en", out, "fig_negative_col")


def extra(root, out, m, bad):
    """Second batch (v2 of the IEEE version): regime, value, transfer, negative-price figures + their gates."""
    P = root / "reports/posthoc"
    df, tau = daily_ae(root)
    split = pd.read_csv(root / "reports/tables/dm_regime_split.csv").set_index("subset")
    if int(df.stressed.sum()) != 77:
        bad.append(("stressed days", 77, int(df.stressed.sum())))
    for sub, mask in [("stressed", df.stressed), ("calm", ~df.stressed)]:
        if abs(df.loc[mask, "Regime-aware ens."].mean() - split.loc[sub, "MAE regime-aware"]) > 1e-6:
            bad.append(("regime split", sub))
    check(m, "RegTau", tau, bad)
    ratio = {k: df.loc[df.stressed, k].mean() / df.loc[~df.stressed, k].mean() for k in DAILY}
    check(m, "StressRatioLear", ratio["LEAR-LASSO"], bad); check(m, "StressRatioLgbm", ratio["LightGBM"], bad)
    b9 = pd.read_csv(P / "b9a_battery_base.csv").set_index("model")["pct_of_perfect"]
    c = pd.read_csv(P / "b9c_battery_sensitivity.csv"); degrow = c[c.config.str.contains("deg")].iloc[0]
    deg = {k: degrow.get(k) for k, _ in VAL if k in c.columns}
    fl = pd.read_csv(P / "b9d_flex_load.csv")
    flc = "pct_of_perfect" if "pct_of_perfect" in fl.columns else [x for x in fl.columns if "pct" in x][0]
    flex = fl.set_index("model")[flc]
    for k, v in [("phEvStaticPct", b9["Static ens."]), ("phEvRegimePct", b9["Regime-aware ens."]), ("phEvLearPct", b9["LEAR-LASSO"]),
                 ("phEvLgbmPct", b9["LightGBM"]), ("phEvLstmPct", b9["LSTM"]), ("phEvNaivePct", b9["Naive"]),
                 ("phEvNaiveDegPct", deg["Naive"]), ("phEvLearDegPct", deg["LEAR-LASSO"]), ("phEvStaticDegPct", deg["Static ens."]),
                 ("phEvFlexStaticPct", flex["Static ens."])]:
        check(m, k, v, bad)
    re_ = pd.read_csv(P / "b10a_re_error_propagation.csv")
    lt = pd.read_csv(P / "b12b_load_error_transfer.csv"); ld = lt[lt.binning == "b10"].sort_values("bin").reset_index(drop=True)
    if not np.allclose(ld.re_regime_b_re, re_.beta_regime):
        bad.append(("transfer binning mismatch",))
    rb = re_.set_index("bin")
    for k, v in [("phReBetaTop", rb.beta_regime[10]), ("phReBetaBot", rb.beta_regime[1]), ("phReBetaMidMax", rb.beta_regime[[3, 4, 5, 6]].max())]:
        check(m, k, v, bad)
    nd = pd.read_csv(P / "b8d_negative_price.csv").set_index("set"); ng = pd.read_csv(P / "b10g_negative_price_mix.csv").set_index("set")
    A, N = "all test hours", "negative-price hours"
    rows = [("Residual load", nd.rl_mean_gw[A], nd.rl_mean_gw[N]), ("Nuclear + lignite", nd.inflexible_mean_gw[A], nd.inflexible_mean_gw[N]),
            ("Wind", nd.wind_mean_gw[A], nd.wind_mean_gw[N]), ("Hard coal", ng.hard_coal[A], ng.hard_coal[N]),
            ("Gas", ng.gas[A], ng.gas[N]), ("Net exports", -ng.net_cross_border[A], -ng.net_cross_border[N])]
    for k, v in [("phPeNegRL", nd.rl_mean_gw[N]), ("phPeNegInflex", nd.inflexible_mean_gw[N]), ("phNegCoal", ng.hard_coal[N]),
                 ("phNegGas", ng.gas[N]), ("phNegExport", -ng.net_cross_border[N])]:
        check(m, k, v, bad)
    return lambda: (fig_regime(df, root, out), fig_value(b9, deg, flex, root, out), fig_transfer(re_, ld, root, out),
                    fig_negative(rows, root, out))


def fig_stress(sh, root, out):
    fig, ax = plt.subplots(figsize=(W * CM, 5.0 * CM), layout="constrained")
    x = sh.index.values; w = 0.38
    ax.axvspan(7.5, 10.5, color="#f1f0ec", zorder=0)
    ax.bar(x - w / 2, sh[False], width=w, color=CALM, edgecolor="white", linewidth=0.5, label="Calm days (651)", zorder=2)
    ax.bar(x + w / 2, sh[True], width=w, color=STRESS, edgecolor="white", linewidth=0.5, label="Stressed days (77)", zorder=2)
    ax.text(9, sh[True].max() * 1.03, f"Deciles 8-10: {sh.loc[8:10, True].sum():.1f}% vs {sh.loc[8:10, False].sum():.1f}%",
            ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_xticks(x); ax.set_xlabel("Realised residual-load decile (1 = lowest)"); ax.set_ylabel("Share of hours (%)")
    ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True); ax.set_ylim(0, sh[True].max() * 1.3)
    ax.legend(frameon=False, loc="upper left", handletextpad=0.3)
    save(fig, root, "34_stress_by_decile_col_en", out, "fig_stress_col")


RK = [("Naive", "Naive", "#222222", "--"), ("SARIMAX", "SARIMAX", "#b5b5b5", "-"), ("LEAR-LASSO", "LEAR-LASSO", "#1f5fa8", "-"),
      ("LightGBM", "LightGBM", "#9c9c9c", "-"), ("LSTM", "LSTM", "#d9711c", "-"),
      ("Ensemble (static)", "Static ens.", "#7a7a7a", "-"), ("Ensemble (regime-aware)", "Regime-aware ens.", "#4d4d4d", "-")]
FOCAL = {"Naive", "LEAR-LASSO", "LSTM"}


def fig_ranks(rk, root, out):
    cols = [("rank_mae", "Accuracy\n2016-17"), ("rank_value", "Battery\nvalue"), ("rank_ood_raw", "2026\nraw"),
            ("rank_ood_corrected", "2026\ncorrected")]
    fig, ax = plt.subplots(figsize=(W * CM, 5.6 * CM))
    xs = range(len(cols))
    for k, lab, c, ls in RK:
        ys = [rk.loc[k, cc] for cc, _ in cols]; f = k in FOCAL
        ax.plot(xs, ys, color=c, lw=1.6 if f else 0.8, ls=ls, zorder=3 if f else 2)
        ax.scatter(xs, ys, s=22 if f else 10, color=c, zorder=4, edgecolor="white", linewidth=0.5)
        ax.annotate(lab, (len(cols) - 1, ys[-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=6.8,
                    color=c if f else MUTED, fontweight="bold" if f else "normal")
    ax.set_xticks(list(xs)); ax.set_xticklabels([c[1] for c in cols]); ax.xaxis.tick_top()
    for s in ("bottom", "top"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="x", length=0, pad=2); ax.set_ylim(7.6, 0.5); ax.set_yticks(range(1, 8)); ax.set_ylabel("Rank (1 = best)")
    ax.set_xlim(-0.2, len(cols) - 1 + 0.2)
    fig.subplots_adjust(left=0.11, right=0.72, top=0.82, bottom=0.04)
    save(fig, root, "35_ranks_col_en", out, "fig_ranks_col")


SHFAM = {"Price, D-1": ["price_D-1"], "Price, D-2/3/7": ["price_D-2", "price_D-3", "price_D-7"],
         "Load fc., day D": ["exog_1_D0"], "Load fc., D-1/D-7": ["exog_1_D-1", "exog_1_D-7"],
         "Wind+solar fc., day D": ["exog_2_D0"], "Wind+solar fc., D-1/D-7": ["exog_2_D-1", "exog_2_D-7"], "Day of week": ["dow"]}
SHSUB = [("calm, all (Table 4-11)", "Calm, all", CALM), ("calm, top decile of D-1 mean price", "Calm, top-decile level", "#7fa6cf"),
         ("calm, top decile of |D-1 mean - calm median| (beyond brief)", "Calm, top-decile atypical", "#7fa6cf"),
         ("stressed, all (Table 4-11)", "Stressed, all", STRESS)]


def fig_shap(sh, v, root, out):
    g = pd.DataFrame({k: sh.loc[c, ["hourly_calm", "hourly_stressed"]].sum() for k, c in SHFAM.items()}).T * 100
    fig, (a, b) = plt.subplots(2, 1, figsize=(W * CM, 8.4 * CM), layout="constrained", gridspec_kw={"height_ratios": [1.5, 1]})
    y = np.arange(len(g))
    a.barh(y - 0.19, g.hourly_calm, height=0.36, color=CALM, label="Calm days")
    a.barh(y + 0.19, g.hourly_stressed, height=0.36, color=STRESS, label="Stressed days")
    a.set_yticks(y); a.set_yticklabels(g.index); a.invert_yaxis(); a.set_xlabel("Share of total mean |SHAP| (%)")
    a.xaxis.grid(True, color=GRID, lw=0.5); a.set_axisbelow(True)
    a.legend(frameon=False, loc="lower right", handletextpad=0.3, handlelength=1.0)
    a.set_title("(a) Attribution by feature family", loc="left")
    yy = np.arange(len(SHSUB))
    b.barh(yy, [v[s[0]] for s in SHSUB], color=[s[2] for s in SHSUB], height=0.6)
    for i, s in enumerate(SHSUB):
        b.text(v[s[0]] + 0.1, i, f"{v[s[0]]:.2f}", va="center", fontsize=7)
    b.set_yticks(yy); b.set_yticklabels([s[1] for s in SHSUB]); b.invert_yaxis(); b.set_xlim(0, 7.6)
    b.set_xlabel("Mean |SHAP| of the D-1 price (EUR/MWh)")
    b.set_title("(b) Selection control within calm days", loc="left")
    save(fig, root, "36_shap_col_en", out, "fig_shap_col")


def extra2(root, out, m, bad):
    """Third batch: stress-by-decile, ranks and SHAP figures + their gates."""
    import importlib.util
    P = root / "reports/posthoc"
    tau = float(pd.read_csv(P / "b4b_selection_effect.csv").threshold_tau.iloc[0])
    price = pd.read_csv(root / "data/raw/DE.csv", index_col=0, parse_dates=True).iloc[:, 0].astype(float)
    dmax = price.groupby(price.index.normalize()).max()
    j = pd.read_csv(P / "b8_hourly_join.csv", usecols=["origin", "decile"], parse_dates=["origin"])
    lab = {o: bool(dmax.get(o - pd.Timedelta(days=1), np.nan) > tau) for o in j.origin.unique()}
    j["stressed"] = j.origin.map(lab)
    sh = j.groupby("stressed").decile.value_counts(normalize=True).unstack(0).fillna(0) * 100
    sh.index = sh.index.astype(int); sh = sh.sort_index()
    for lab_, v, ref in [("stressed 8-10", sh.loc[8:10, True].sum(), "63.7"), ("calm 8-10", sh.loc[8:10, False].sum(), "26.0")]:
        if f"{v:.1f}" != ref:
            bad.append((lab_, ref, f"{v:.1f}"))
    spec = importlib.util.spec_from_file_location("mfr", root / "scripts/paper/make_fig_ranks.py")
    mfr = importlib.util.module_from_spec(spec); spec.loader.exec_module(mfr)
    rk = mfr.load(root)
    ref = pd.read_csv(root / "docs/audit/paper_v3_gates/fig_ranks_reference.csv").set_index("model")
    if not np.allclose(rk.round(6)[ref.columns].values.astype(float), ref.loc[rk.index].values.astype(float), atol=1e-6):
        bad.append(("ranks differ from fig_ranks_reference.csv",))
    shp = pd.read_csv(P / "b4a_shap_shares.csv", index_col=0)
    v = pd.read_csv(P / "b4b_selection_effect.csv").set_index("subset")["price_D-1_mean_abs_shap"]
    check(m, "ShareDOneCalm", 100 * shp.loc["price_D-1", "hourly_calm"], bad); check(m, "ShareDOneStr", 100 * shp.loc["price_D-1", "hourly_stressed"], bad)
    check(m, "SelShapDist", v[SHSUB[2][0]], bad); check(m, "SelShapStr", v[SHSUB[3][0]], bad)
    return lambda: (fig_stress(sh, root, out), fig_ranks(rk, root, out), fig_shap(shp, v, root, out))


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
    draw_extra = extra(root, out, m, bad)
    draw_extra2 = extra2(root, out, m, bad)
    if bad:
        sys.exit(f"GATE FAILED: {bad}")
    print("gate ieee figs: merit 6/6, genmix 4/4, ood 14/14; regime 77 days + split + tau + 2 ratios; value 10/10; "
          "transfer 3/3 + binning; negative 5/5; stress 2/2; ranks = reference; shap 4/4 -- all equal")
    style(); fig_merit(h, d, root, out); fig_genmix(g, root, out); fig_ood(w7, rc, root, out); draw_extra(); draw_extra2()
    print("wrote reports/figures/27-36_*_col_en.{pdf,png} and the paper_ieee/fig_*_col.pdf copies")


if __name__ == "__main__":
    main()

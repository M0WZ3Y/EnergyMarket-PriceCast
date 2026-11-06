"""Paper v3: fig_regime and fig_shap redrawn at printed width (13.7 cm, >= 7 pt), from frozen CSVs only.

    python scripts/paper/make_paper_figs_v3.py [--out paper]

Inputs: data/processed/baselines/*.csv (frozen test forecasts), data/raw/DE.csv (D-1 max price for the
regime label), reports/posthoc/b4b_selection_effect.csv (threshold tau; SHAP selection control),
reports/posthoc/b4a_shap_shares.csv (SHAP shares by feature group). No refits, no network.
Gate (printed to stdout): stressed-day count = 77; calm/stressed MAE of both ensembles equal
reports/tables/dm_regime_split.csv to 1e-6.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CM = 1 / 2.54
W = 13.7
FILES = {"SARIMAX": "sarimax", "LEAR-LASSO": "lear_lasso", "LightGBM": "lightgbm", "LSTM": "lstm",
         "Static ens.": "ensemble_static", "Regime-aware ens.": "ensemble_regime"}


def style():
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7.5,
                         "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42, "savefig.dpi": 300, "font.family": "DejaVu Sans"})


def daily(root: Path):
    b4b = pd.read_csv(root / "reports/posthoc/b4b_selection_effect.csv")
    tau = float(b4b.threshold_tau.iloc[0])
    price = pd.read_csv(root / "data/raw/DE.csv", index_col=0, parse_dates=True).iloc[:, 0].astype(float)
    dmax = price.groupby(price.index.normalize()).max()
    out = {}
    for lab, f in FILES.items():
        d = pd.read_csv(root / f"data/processed/baselines/{f}.csv", parse_dates=["origin"])
        out[lab] = d.assign(ae=(d.y_true - d.y_pred).abs()).groupby("origin").ae.mean()
    df = pd.DataFrame(out)
    df["stressed"] = [bool(dmax.get(o - pd.Timedelta(days=1), np.nan) > tau) for o in df.index]
    return df, tau, b4b


def fig_regime(df, root, out):
    split = pd.read_csv(root / "reports/tables/dm_regime_split.csv").set_index("subset")
    n_str = int(df.stressed.sum()); assert n_str == 77, n_str
    for sub, mask in [("stressed", df.stressed), ("calm", ~df.stressed)]:
        assert abs(df.loc[mask, "Regime-aware ens."].mean() - split.loc[sub, "MAE regime-aware"]) < 1e-6
        assert abs(df.loc[mask, "Static ens."].mean() - split.loc[sub, "MAE static"]) < 1e-6
    print("gate fig_regime: 77 stressed days; ensemble calm/stressed MAE equal dm_regime_split.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(W * CM, 5.8 * CM), gridspec_kw={"width_ratios": [1, 1.25]}, layout="constrained")
    labs = list(FILES)
    calm = [df.loc[~df.stressed, l].mean() for l in labs]; st = [df.loc[df.stressed, l].mean() for l in labs]
    y = np.arange(len(labs))
    a.hlines(y, calm, st, color="#c8c8c8", lw=1.2, zorder=1)
    a.scatter(calm, y, s=22, color="#2166ac", zorder=3, label="Calm (651 days)")
    a.scatter(st, y, s=22, color="#b2182b", zorder=3, label="Stressed (77 days)")
    a.set_yticks(y); a.set_yticklabels(labs); a.set_xlabel("MAE (EUR/MWh)"); a.set_xticks([4, 5, 6, 7])
    a.annotate("calm (651 d)", (calm[0], 0), xytext=(0, 6), textcoords="offset points", ha="center", va="bottom", fontsize=7, color="#2166ac")
    a.annotate("stressed (77 d)", (st[0], 0), xytext=(0, 6), textcoords="offset points", ha="center", va="bottom", fontsize=7, color="#b2182b")
    a.set_xlim(3.0, 7.4); a.set_ylim(len(labs) - 0.5, -0.9)
    gain = (df["Static ens."] - df["Regime-aware ens."]).cumsum()
    b.axvspan(pd.Timestamp("2017-01-01"), pd.Timestamp("2017-02-28"), color="#e6e6e6", zorder=0)
    b.plot(gain.index, gain.values, color="#333333", lw=1.1, zorder=2)
    s = gain[df.stressed]
    b.scatter(s.index, s.values, s=7, color="#b2182b", zorder=3, label="Stressed day")
    b.axhline(0, color="#888888", lw=0.6)
    b.set_ylabel("Cumulative gain over\nstatic ens. (EUR/MWh)")
    b.annotate("Jan-Feb 2017", (pd.Timestamp("2016-12-20"), gain.max() * 0.55), ha="right", va="center", fontsize=7, color="#555555")
    b.legend(frameon=False, loc="upper left", handletextpad=0.2)
    import matplotlib.dates as mdates
    b.xaxis.set_major_locator(mdates.YearLocator()); b.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); b.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 7, 10]))
    for t in b.get_xticklabels(): t.set_rotation(0)
    for ax_, l in [(a, "(a)"), (b, "(b)")]:
        ax_.set_title(l, loc="left", fontweight="bold")
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_regime.{ext}")


def fig_shap(root, b4b, out):
    sh = pd.read_csv(root / "reports/posthoc/b4a_shap_shares.csv", index_col=0)
    fam = {"Price, D-1": ["price_D-1"], "Price, D-2/3/7": ["price_D-2", "price_D-3", "price_D-7"],
           "Load fc., day D": ["exog_1_D0"], "Load fc., D-1/D-7": ["exog_1_D-1", "exog_1_D-7"],
           "Wind+solar fc., day D": ["exog_2_D0"], "Wind+solar fc., D-1/D-7": ["exog_2_D-1", "exog_2_D-7"],
           "Day of week": ["dow"]}
    g = pd.DataFrame({k: sh.loc[v, ["hourly_calm", "hourly_stressed"]].sum() for k, v in fam.items()}).T * 100
    fig, (a, b) = plt.subplots(1, 2, figsize=(W * CM, 5.8 * CM), gridspec_kw={"width_ratios": [1.1, 1]}, layout="constrained")
    y = np.arange(len(g))
    a.barh(y - 0.19, g.hourly_calm, height=0.36, color="#2166ac", label="Calm days")
    a.barh(y + 0.19, g.hourly_stressed, height=0.36, color="#b2182b", label="Stressed days")
    a.set_yticks(y); a.set_yticklabels(g.index); a.invert_yaxis(); a.set_xlabel("Share of total mean |SHAP| (%)")
    a.legend(frameon=False, loc="lower right", handletextpad=0.3, handlelength=1.2, fontsize=7)
    rows = [("calm, all (Table 4-11)", "Calm, all", "#2166ac"),
            ("calm, top decile of D-1 mean price", "Calm, top-decile level", "#7fa6cf"),
            ("calm, top decile of |D-1 mean - calm median| (beyond brief)", "Calm, top-decile atypical", "#7fa6cf"),
            ("stressed, all (Table 4-11)", "Stressed, all", "#b2182b")]
    v = b4b.set_index("subset")["price_D-1_mean_abs_shap"]
    yy = np.arange(len(rows))
    b.barh(yy, [v[r[0]] for r in rows], color=[r[2] for r in rows], height=0.6)
    for i, r in enumerate(rows):
        b.text(v[r[0]] + 0.1, i, f"{v[r[0]]:.2f}", va="center", fontsize=7)
    b.set_yticks(yy); b.set_yticklabels([r[1] for r in rows]); b.invert_yaxis()
    b.set_xlabel("Mean |SHAP|, price D-1\n(EUR/MWh)"); b.set_xlim(0, 7.6)
    for ax_, l in [(a, "(a)"), (b, "(b)")]:
        ax_.set_title(l, loc="left", fontweight="bold")
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_shap.{ext}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="paper"); ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(); root = Path(a.root); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    style(); df, tau, b4b = daily(root); fig_regime(df, root, out); fig_shap(root, b4b, out)


if __name__ == "__main__":
    main()

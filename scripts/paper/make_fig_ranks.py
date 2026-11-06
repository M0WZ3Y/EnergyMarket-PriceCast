"""Paper v3 figures: fig_ranks (Fig. 1 + graphical abstract) and fig_ood_v3 (OOD raw vs bias-corrected).

    python scripts/paper/make_fig_ranks.py [--out paper]

Reads frozen repo CSVs only (no network, no refits):
  reports/tables/results_canonical.csv      in-era hourly MAE (728 days, 2016-17)
  reports/posthoc/b9a_battery_base.csv      battery value, % of perfect-foresight profit
  reports/tables/ood_recalibration.csv      2026 rMAE raw and 7-day rolling bias-corrected (166 common days)
Writes <out>/fig_ranks.pdf/.png, <out>/fig_ood_v3.pdf/.png, <out>/graphical_abstract.png and
<out>/fig_ranks_values.csv (gate: must equal docs/audit/paper_v3_gates/fig_ranks_reference.csv).
Figures are drawn at their printed width (textwidth 388 pt = 13.7 cm) so no text prints below 7 pt.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2] if "__file__" in globals() else Path.cwd()
CM = 1 / 2.54
TEXTWIDTH_CM = 13.7
ORDER = ["Naive", "SARIMAX", "LEAR-LASSO", "LightGBM", "LSTM", "Ensemble (static)", "Ensemble (regime-aware)"]
B9 = {"Naive": "Naive", "SARIMAX": "SARIMAX", "LEAR-LASSO": "LEAR-LASSO", "LightGBM": "LightGBM", "LSTM": "LSTM",
      "Ensemble (static)": "Static ens.", "Ensemble (regime-aware)": "Regime-aware ens."}
CSVNAME = {"Naive": "naive"}
LABEL = {"Naive": "Naive (similar day)", "SARIMAX": "SARIMAX", "LEAR-LASSO": "LEAR-LASSO", "LightGBM": "LightGBM",
         "LSTM": "LSTM", "Ensemble (static)": "Static ensemble", "Ensemble (regime-aware)": "Regime-aware ensemble"}
COLOR = {"LEAR-LASSO": "#1f5fa8", "LSTM": "#d9711c", "Naive": "#222222",
         "Ensemble (static)": "#7a7a7a", "Ensemble (regime-aware)": "#4d4d4d", "SARIMAX": "#b5b5b5", "LightGBM": "#9c9c9c"}
FOCAL = {"LEAR-LASSO", "LSTM", "Naive"}


def load(root: Path) -> pd.DataFrame:
    rc = pd.read_csv(root / "reports/tables/results_canonical.csv")
    mae = rc[rc.target == "hourly"].set_index("model")["MAE"]
    b9 = pd.read_csv(root / "reports/posthoc/b9a_battery_base.csv").set_index("model")["pct_of_perfect"]
    oo = pd.read_csv(root / "reports/tables/ood_recalibration.csv")
    w7 = oo[oo.window == 7].set_index("model")
    rows = []
    for m in ORDER:
        k = CSVNAME.get(m, m)
        rows.append({"model": m, "mae_2016_17": mae[k], "battery_pct_of_perfect": b9[B9[m]],
                     "ood_raw_rmae_166d": w7.loc[k, "rMAE raw"], "ood_corrected_rmae_166d": w7.loc[k, "rMAE recal"],
                     "rmae_2016_17": rc[(rc.target == "hourly")].set_index("model").loc[k, "rMAE"]})
    df = pd.DataFrame(rows).set_index("model")
    df["rank_mae"] = df.mae_2016_17.rank().astype(int)
    df["rank_value"] = df.battery_pct_of_perfect.rank(ascending=False).astype(int)
    df["rank_ood_raw"] = df.ood_raw_rmae_166d.rank().astype(int)
    df["rank_ood_corrected"] = df.ood_corrected_rmae_166d.rank().astype(int)
    return df


def style(base=8.0):
    plt.rcParams.update({"font.size": base, "axes.labelsize": base, "axes.titlesize": base, "legend.fontsize": base - 0.5,
                         "xtick.labelsize": base - 0.5, "ytick.labelsize": base - 0.5, "axes.spines.top": False,
                         "axes.spines.right": False, "xtick.direction": "out", "ytick.direction": "out",
                         "pdf.fonttype": 42, "savefig.dpi": 300, "font.family": "DejaVu Sans"})


def fig_ranks(df: pd.DataFrame, out: Path, width_cm=TEXTWIDTH_CM, height_cm=7.2, stem="fig_ranks", compact=False):
    cols = [("rank_mae", "mae_2016_17", "Accuracy\n2016-17 MAE", "{:.2f}"),
            ("rank_value", "battery_pct_of_perfect", "Battery value\n% of perfect", "{:.1f}%"),
            ("rank_ood_raw", "ood_raw_rmae_166d", "Live 2026\nraw rMAE", "{:.2f}"),
            ("rank_ood_corrected", "ood_corrected_rmae_166d", "Live 2026\ncorrected rMAE", "{:.2f}")]
    fig, ax = plt.subplots(figsize=(width_cm * CM, height_cm * CM))
    xs = range(len(cols))
    for m in ORDER:
        ys = [df.loc[m, c[0]] for c in cols]
        focal = m in FOCAL
        ax.plot(xs, ys, color=COLOR[m], lw=2.0 if focal else 1.0, zorder=3 if focal else 2,
                ls="--" if m == "Naive" else "-", alpha=1 if focal else 0.9)
        ax.scatter(xs, ys, s=34 if focal else 18, color=COLOR[m], zorder=4, edgecolor="white", linewidth=0.6)
        if not compact and focal:
            for x, (rk, vc, _, fmt) in zip(xs, cols):
                ax.annotate(fmt.format(df.loc[m, vc]), (x, df.loc[m, rk]), xytext=(0, -6.5), textcoords="offset points",
                            ha="center", va="top", fontsize=7, color=COLOR[m],
                            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85), zorder=6)
        ax.annotate(LABEL[m], (len(cols) - 1, ys[-1]), xytext=(10, 0), textcoords="offset points", va="center",
                    fontsize=7.5, color=COLOR[m], fontweight="bold" if focal else "normal")
    ax.set_xticks(list(xs)); ax.set_xticklabels([c[2] for c in cols])
    ax.xaxis.tick_top(); ax.spines["bottom"].set_visible(False); ax.spines["top"].set_visible(False)
    ax.tick_params(axis="x", length=0, pad=4)
    ax.set_ylim(7.75, 0.6); ax.set_yticks(range(1, 8)); ax.set_ylabel("Rank (1 = best)")
    ax.set_xlim(-0.25, len(cols) - 1 + 0.25)
    fig.subplots_adjust(left=0.08, right=0.74 if not compact else 0.70, top=0.80, bottom=0.04)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"{stem}.{ext}")
    return fig


def fig_ood(df: pd.DataFrame, out: Path):
    order = list(df.sort_values("ood_raw_rmae_166d").index)
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_CM * CM, 6.4 * CM))
    y = range(len(order))
    for i, m in enumerate(order):
        a, b, c = df.loc[m, "rmae_2016_17"], df.loc[m, "ood_raw_rmae_166d"], df.loc[m, "ood_corrected_rmae_166d"]
        ax.plot([b, c], [i, i], color="#bdbdbd", lw=1.2, zorder=1)
        ax.scatter(a, i, marker="D", s=20, color="#9e9e9e", zorder=3, label="2016-17 benchmark" if i == 0 else None)
        ax.scatter(b, i, marker="o", s=30, facecolor="white", edgecolor="#b2182b", lw=1.3, zorder=3, label="2026, raw" if i == 0 else None)
        ax.scatter(c, i, marker="o", s=30, color="#2166ac", zorder=4, label="2026, bias-corrected (7 days)" if i == 0 else None)
    ax.axvline(1.0, color="#444444", ls="--", lw=0.9, zorder=0)
    ax.annotate("weekly naive = 1", (1.0, len(order) - 0.55), xytext=(3, 0), textcoords="offset points", fontsize=7, color="#444444", va="center")
    ax.set_yticks(list(y)); ax.set_yticklabels([LABEL[m] for m in order]); ax.invert_yaxis()
    ax.set_xlabel("rMAE (lower = better; MAE relative to the weekly naive forecast)")
    ax.set_xlim(0.3, 1.95)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=3, fontsize=7, handletextpad=0.3, columnspacing=1.2)
    fig.subplots_adjust(left=0.27, right=0.97, top=0.88, bottom=0.2)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_ood_v3.{ext}")
    return fig


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="paper"); ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(); root = Path(a.root); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    style(); df = load(root); df.round(6).to_csv(out / "fig_ranks_values.csv")
    fig_ranks(df, out); fig_ood(df, out)
    style(11)  # graphical abstract: 13.28 x 5.31 cm minimum aspect, larger type
    fig_ranks(df, out, width_cm=17.0, height_cm=6.8, stem="graphical_abstract", compact=True)
    print(df.to_string())


if __name__ == "__main__":
    main()

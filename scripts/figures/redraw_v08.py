"""v08 print-size re-draw of figures 01-09 and 10-13, with gate G1 (and the G2 estimate).

docs/audit/figure_redraw_v08_for_claude_code.md. Appearance only:

  EDA 01-09   OLD = the cells of notebooks/01_eda.ipynb executed as written
              (savefig intercepted, nothing written; the cell that writes
              data/processed/daily_baseload.csv is skipped -- frozen path).
              Their plotting inputs are saved ONCE to results/figdata/eda/
              (rule 1), and NEW = scripts/figures/eda_figures.py drawn from
              those files.
  SHAP 10-13  OLD = scripts/run_shap.py as committed at HEAD, NEW = the
              working copy; both draw from the committed cache
              (data/processed/shap/), nothing recomputed. shap's beeswarm
              shuffles and jitters with numpy's global RNG, so both runs are
              seeded (42); the cached SHAP arrays themselves are hashed too.

G1: sha256 of every array plotted on the figure (print_style.plotted_sha256),
OLD vs NEW, must be equal. G2 estimate: smallest text size x placement width /
saved PNG width. Writes docs/audit/figure_redraw_gates.csv and the new PNGs.

    python scripts/figures/redraw_v08.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import eda_figures  # noqa: E402
from print_style import TEXTWIDTH_IN, min_font_pt, plotted_sha256  # noqa: E402

FIG_DIR = REPO / "reports" / "figures"
PRE = FIG_DIR / "_pre_v08"
GATES = REPO / "docs" / "audit" / "figure_redraw_gates.csv"
SHAP_PLACEMENT = 0.85  # sections/4-6-shap.tex
THESIS_NO = {
    "01_price_distribution": "3-1", "02_hourly_seasonality": "3-2", "03_weekly_seasonality": "3-3",
    "04_annual_seasonality": "3-4", "05_volatility_clustering": "3-5", "06_acf_pacf": "3-6",
    "07_exogenous_correlation": "3-7", "07b_rolling_correlation": "3-8",
    "08_full_series_structural_breaks": "3-9", "09_daily_baseload": "3-10",
    "10_shap_global_importance_hourly": "4-2", "11_shap_beeswarm_hourly": "4-3",
    "12_shap_hour_profile": "4-4", "13_shap_calm_vs_stressed": "4-5",
}
SHAP_FIGS = ("10_shap_global_importance_hourly", "11_shap_beeswarm_hourly",
             "12_shap_hour_profile", "13_shap_calm_vs_stressed")


def eda_old() -> tuple[dict[str, plt.Figure], dict]:
    nb = json.loads((REPO / "notebooks" / "01_eda.ipynb").read_text(encoding="utf-8"))
    figs: dict[str, plt.Figure] = {}

    def capture(path, *a, **k):
        figs[Path(path).stem] = plt.gcf()

    ns: dict = {}
    real_savefig, real_show = plt.savefig, plt.show
    plt.savefig, plt.show = capture, (lambda *a, **k: None)
    cwd = os.getcwd()
    os.chdir(REPO / "notebooks")
    try:
        for cell in nb["cells"]:
            if cell["cell_type"] != "code":
                continue
            src = "".join(cell["source"])
            # never write into data/processed (frozen) from a figure re-draw
            src = src.replace("daily.to_csv('../data/processed/daily_baseload.csv')", "pass")
            exec(compile(src, "01_eda.ipynb", "exec"), ns)
    finally:
        os.chdir(cwd)
        plt.savefig, plt.show = real_savefig, real_show
    return figs, ns


def save_figdata(ns: dict) -> None:
    out = eda_figures.FIGDATA
    out.mkdir(parents=True, exist_ok=True)
    frames = {
        "train": ns["train"][["price", "exog_1", "exog_2"]],
        "test": ns["test"][["price", "exog_1", "exog_2"]],
        "hourly": ns["hourly"],
        "by_weekday": ns["by_weekday"].to_frame(),
        "by_month": ns["by_month"].to_frame(),
        "rolling_std": ns["rolling_std"].to_frame("rolling_std"),
        "roll_corr": ns["roll_corr"].to_frame("roll_corr"),
        "price_full": ns["df"]["price"].to_frame(),
        "daily": ns["daily"].to_frame(),
    }
    for name, frame in frames.items():
        frame.to_parquet(out / f"{name}.parquet")


def load_run_shap(source: str, name: str):
    """Load a run_shap.py source as a module that believes it lives at scripts/run_shap.py."""
    path = REPO / "scripts" / "run_shap.py"
    mod = type(sys)(name)
    mod.__file__ = str(path)
    sys.modules[name] = mod
    exec(compile(source, str(path), "exec"), mod.__dict__)
    return mod


def shap_figs(mod, write: bool) -> dict[str, tuple[str, float]]:
    """{figure: (plotted sha256, smallest text pt)}, taken at save time.

    Like the real _savefig, the hook CLOSES each figure after saving: shap's
    beeswarm draws into the current figure, so an open figure 10 would
    otherwise receive figure 11's points.
    """
    figs: dict[str, tuple[str, float]] = {}
    real = mod._savefig

    def capture(fig, path):
        figs[Path(path).stem] = (plotted_sha256(fig), min_font_pt(fig))
        if write:
            fig.savefig(path, dpi=300, bbox_inches="tight")
        plt.close(fig)

    mod._savefig = capture
    mod._apply_persian_font()
    by_hour, splits, beeswarm, beeswarm_data, _waterfall, facts = mod.load_cache()
    mod.figure_global_importance(splits, facts)
    np.random.seed(42)
    mod.figure_beeswarm(beeswarm, beeswarm_data, facts)
    mod.figure_hour_profile(by_hour, facts)
    mod.figure_calm_vs_stressed(splits, facts)
    mod._savefig = real
    return figs


def width_in(png: Path) -> float:
    im = Image.open(png)
    return im.size[0] / im.info.get("dpi", (300, 300))[0]


def placement_in(name: str) -> float:
    frac = eda_figures.PLACEMENT.get(name, SHAP_PLACEMENT)
    return frac * TEXTWIDTH_IN


def main() -> None:
    rows: dict[str, dict] = {}

    # ---- EDA ----------------------------------------------------------------
    old, ns = eda_old()
    for name, fig in old.items():
        rows[name] = {"sha_old": plotted_sha256(fig), "min_font_old": min_font_pt(fig)}
    plt.close("all")
    save_figdata(ns)
    matplotlib.rcdefaults()
    new = eda_figures.draw(eda_figures.load())
    for name, fig in new.items():
        png = FIG_DIR / f"{name}.png"
        rows[name].update(sha_new=plotted_sha256(fig), min_font_new=min_font_pt(fig))
        fig.savefig(png, dpi=300, bbox_inches="tight")
    plt.close("all")

    # ---- SHAP ---------------------------------------------------------------
    matplotlib.rcdefaults()
    head = subprocess.run(["git", "show", "HEAD:scripts/run_shap.py"], cwd=REPO, capture_output=True,
                          check=True).stdout.decode("utf-8")
    old_mod = load_run_shap(head, "run_shap_head")
    for name, (sha, font) in shap_figs(old_mod, write=False).items():
        rows[name] = {"sha_old": sha, "min_font_old": font}
    plt.close("all")
    matplotlib.rcdefaults()
    new_mod = load_run_shap((REPO / "scripts" / "run_shap.py").read_text(encoding="utf-8"), "run_shap_v08")
    for name, (sha, font) in shap_figs(new_mod, write=True).items():
        rows[name].update(sha_new=sha, min_font_new=font)
    plt.close("all")
    cache = hashlib.sha256()
    for f in sorted((REPO / "data" / "processed" / "shap").glob("*.csv")):
        cache.update(f.read_bytes())

    # ---- gates --------------------------------------------------------------
    out = []
    for name in THESIS_NO:
        r = rows[name]
        pw = placement_in(name)
        w_new, w_old = width_in(FIG_DIR / f"{name}.png"), width_in(PRE / f"{name}.png")
        out.append({
            "file": f"{name}.png", "thesis_figure": THESIS_NO[name],
            "sha256_plotted_old": r["sha_old"], "sha256_plotted_new": r["sha_new"],
            "G1_equal": r["sha_old"] == r["sha_new"],
            "placement_in": round(pw, 3), "png_width_in_old": round(w_old, 3), "png_width_in_new": round(w_new, 3),
            "min_text_pt_printed_old": round(r["min_font_old"] * pw / w_old, 2),
            "min_text_pt_printed_new": round(r["min_font_new"] * pw / w_new, 2),
        })
    gates = pd.DataFrame(out)
    gates["G2_ok"] = gates["min_text_pt_printed_new"] >= 7.5
    GATES.parent.mkdir(parents=True, exist_ok=True)
    gates.to_csv(GATES, index=False)
    print(f"SHAP cache (data/processed/shap/*.csv) sha256: {cache.hexdigest()}")
    print(gates[["file", "thesis_figure", "G1_equal", "png_width_in_new", "min_text_pt_printed_old",
                 "min_text_pt_printed_new", "G2_ok"]].to_string(index=False))
    if not gates["G1_equal"].all():
        raise SystemExit("GATE G1 FAIL: plotted arrays differ for " + ", ".join(gates.loc[~gates["G1_equal"], "file"]))


if __name__ == "__main__":
    main()

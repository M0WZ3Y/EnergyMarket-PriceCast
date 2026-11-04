"""v09 figure gates G1 and G2 (docs/audit/figure_table_fixes_v09_for_claude_code.md).

G1  For every figure script touched in v09, run the version committed at HEAD
    (v08) and the working copy. Figure.savefig is intercepted: each figure is
    hashed at save time (print_style.plotted_sha256: every plotted array, no
    text or styling) and the HEAD run writes nothing; the working run writes
    the final files. OLD = NEW for every figure, in every language variant.
    shap's beeswarm is seeded (42) as in v08; nothing is recomputed.
G2  Whole document: every \\includegraphics in the thesis with its smallest
    printed text size. Raster (PNG) figures: smallest font in the drawing code x
    placement width / saved PNG width. Vector (PDF) figures: smallest text span
    in the figure PDF x placement width / PDF width. Every figure >= 7.5 pt.

    python scripts/figures/redraw_v09.py

Writes docs/audit/figure_redraw_gates.csv (v09 rows appended) and
docs/audit/figure_g2_v09.csv.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.figure  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pymupdf  # noqa: E402
from PIL import Image  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "scripts"))
from print_style import TEXTWIDTH_IN, min_font_pt, plotted_sha256  # noqa: E402

FIG_DIR = REPO / "reports" / "figures"
TEX = REPO / "thesis" / "latex" / "Latex template 2018"
GATES = REPO / "docs" / "audit" / "figure_redraw_gates.csv"
G2_OUT = REPO / "docs" / "audit" / "figure_g2_v09.csv"

_REAL_SAVEFIG = matplotlib.figure.Figure.savefig


class Capture:
    """Intercept Figure.savefig: hash once per output stem, optionally write."""

    def __init__(self, write: bool):
        self.write, self.rows = write, {}

    def __enter__(self):
        cap = self

        def savefig(fig, fname, *a, **k):
            stem = Path(str(fname)).stem
            if stem not in cap.rows:
                cap.rows[stem] = (plotted_sha256(fig), min_font_pt(fig))
            if cap.write:
                return _REAL_SAVEFIG(fig, fname, *a, **k)
            return None

        matplotlib.figure.Figure.savefig = savefig
        return self

    def __exit__(self, *exc):
        matplotlib.figure.Figure.savefig = _REAL_SAVEFIG
        plt.close("all")


def load_source(rel: str, ref: str | None, name: str):
    """Module from HEAD (ref='HEAD') or the working copy (ref=None), as if at its real path."""
    path = REPO / rel
    if ref:
        src = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=REPO, capture_output=True,
                             check=True).stdout.decode("utf-8")
    else:
        src = path.read_text(encoding="utf-8")
    mod = type(sys)(name)
    mod.__file__ = str(path)
    sys.modules[name] = mod
    exec(compile(src, str(path), "exec"), mod.__dict__)
    return mod


def run_scripts(ref: str | None, write: bool) -> dict[str, tuple[str, float]]:
    tag = "head" if ref else "new"
    rows: dict[str, tuple[str, float]] = {}

    def capture(fn, *args):
        matplotlib.rcdefaults()
        with Capture(write) as c:
            fn(*args)
        rows.update(c.rows)

    # EDA 01-09: v08 drew English only; v09 draws Persian (no suffix) and *_en
    eda = load_source("scripts/figures/eda_figures.py", ref, f"eda_{tag}")
    data = eda.load()
    if ref:
        def eda_head():
            for nm, fig in eda.draw(data).items():
                fig.savefig(FIG_DIR / f"{nm}.png", dpi=300, bbox_inches="tight")
        capture(eda_head)
    else:
        capture(eda.main, "fa")
        capture(eda.main, "en")

    # figures with a main(): v08 single-language scripts take no argument
    for rel, langs_new in (("scripts/figures/physical_regime_heatmap.py", ("fa", "en")),
                           ("scripts/figures/regime_cumulative_gain.py", ("fa", "en")),
                           ("scripts/figures/merit_order_schematic.py", (None,)),
                           ("scripts/figures/merit_order_error.py", ("fa", "en"))):
        mod = load_source(rel, ref, f"{Path(rel).stem}_{tag}")
        if ref and rel.endswith("merit_order_error.py"):
            capture(mod.main, "fa")
            capture(mod.main, "en")
        elif ref:
            capture(mod.main)
        else:
            for lang in langs_new:
                capture(mod.main, *(() if lang is None else (lang,)))

    # SHAP 10-15 from the committed cache; 12, 14, 15 changed in v09
    shap_mod = load_source("scripts/run_shap.py", ref, f"run_shap_{tag}")
    shap_mod._apply_persian_font()
    by_hour, splits, bee, beed, wf, facts = shap_mod.load_cache()
    for fn, args, changed in ((shap_mod.figure_global_importance, (splits, facts), False),
                              (shap_mod.figure_beeswarm, (bee, beed, facts), False),
                              (shap_mod.figure_hour_profile, (by_hour, facts), True),
                              (shap_mod.figure_calm_vs_stressed, (splits, facts), False),
                              (shap_mod.figure_hourly_vs_daily, (splits, facts), True),
                              (shap_mod.figure_waterfall, (wf, facts), True)):
        np.random.seed(42)
        matplotlib.rcdefaults()
        shap_mod._apply_persian_font()
        with Capture(write and changed) as c:
            fn(*args)
        rows.update(c.rows)
    return rows


def includes() -> list[tuple[str, str, float | None]]:
    """(source file, graphic name, placement fraction of textwidth) for every include."""
    out = []
    for f in sorted(TEX.rglob("*.tex")):
        if "_template_reference" in f.parts or "_review" in f.parts:
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("%"):
                continue
            for opts, name in re.findall(r"\\includegraphics(?:\[([^\]]*)\])?\{([^}]+)\}", line):
                m = re.search(r"width=([\d.]*)\\textwidth", opts or "")
                frac = (float(m.group(1)) if m.group(1) else 1.0) if m else None
                out.append((str(f.relative_to(TEX)), name, frac))
    return out


def g2(new_rows: dict[str, tuple[str, float]]) -> pd.DataFrame:
    rows = []
    for src, name, frac in includes():
        pdf, png = FIG_DIR / f"{name}.pdf", FIG_DIR / f"{name}.png"
        if frac is None and name == "16_pricecast_screenshot":
            frac = 1.0  # width=\textwidth, height capped at 0.8\textheight (not binding)
        if name in ("besm", "fa-logo"):
            rows.append({"include": name, "file": src, "kind": "artwork (logo)", "placement_in": None,
                         "min_text_pt_printed": None, "G2_ok": "n/a: calligraphy / logo, no text layer"})
            continue
        place = frac * TEXTWIDTH_IN
        if pdf.exists():
            p = pymupdf.open(pdf)[0]
            sizes = [s["size"] for b in p.get_text("dict")["blocks"] for ln in b.get("lines", [])
                     for s in ln["spans"] if s["text"].strip()]
            if name == "16_pricecast_screenshot":
                # keepaspectratio: width \textwidth unless the height cap binds
                place = min(TEXTWIDTH_IN, 0.80 * 674.33032 / 72.27 * p.rect.width / p.rect.height)
            printed = min(sizes) * place / (p.rect.width / 72)
            kind = "vector (PDF spans)"
        else:
            im = Image.open(png)
            w_in = im.size[0] / im.info.get("dpi", (300, 300))[0]
            printed = new_rows[name][1] * place / w_in
            kind = "raster (font x placement / PNG width)"
        rows.append({"include": name, "file": src, "kind": kind, "placement_in": round(place, 3),
                     "min_text_pt_printed": round(printed, 2), "G2_ok": bool(printed >= 7.5)})
    return pd.DataFrame(rows)


def main() -> None:
    old = run_scripts("HEAD", write=False)
    new = run_scripts(None, write=True)
    g1 = []
    for stem, (sha_new, font_new) in sorted(new.items()):
        base = stem[:-3] if stem.endswith("_en") else stem
        sha_old = old.get(stem, old.get(base, (None,)))[0]
        g1.append({"version": "v09", "file": stem, "sha256_plotted_old": sha_old,
                   "sha256_plotted_new": sha_new, "G1_equal": sha_old == sha_new})
    g1 = pd.DataFrame(g1)
    prev = pd.read_csv(GATES)
    if "version" not in prev:
        prev.insert(0, "version", "v08")
    pd.concat([prev[prev["version"] != "v09"], g1], ignore_index=True).to_csv(GATES, index=False)
    print(g1[["file", "G1_equal"]].to_string(index=False))
    table = g2(new)
    table.to_csv(G2_OUT, index=False)
    print(table[["include", "kind", "min_text_pt_printed", "G2_ok"]].to_string(index=False))
    fails = []
    if not g1["G1_equal"].all():
        fails.append("G1: " + ", ".join(g1.loc[~g1["G1_equal"], "file"]))
    bad = table[table["G2_ok"] == False]  # noqa: E712
    if len(bad):
        fails.append("G2: " + ", ".join(bad["include"]))
    if fails:
        raise SystemExit("GATE FAIL -- " + "; ".join(fails))


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    main()

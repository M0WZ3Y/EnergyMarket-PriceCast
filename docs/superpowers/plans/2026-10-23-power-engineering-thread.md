# Power-Engineering Thread Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thread a visible power-engineering reading through the Farsi thesis. The thread consists of:
- a power-system background section (2-1b);
- a physical-features methods subsection in 3-4;
- a new results section 4-8 on the frozen v1.2 physical-feature ablation, plus appendix ه;
- reframing edits across chapters 1-5;
- a recurring «خوانش سیستم قدرت» paragraph.

**Spec:** `docs/superpowers/specs/2026-10-23-power-engineering-thread-design.md` (commit `caced86`).

**Architecture:** Every number is generated, never typed:
- Ablation tables come from the committed, gate-verified `reports/dashboard/ablation_dashboard.json`, produced by `scripts/build_dashboard_data.py`. That script pins exact cache filenames and sha256 values and reproduces the published p-values to the digit.
- Per-regime numbers come from a new export that reuses `scripts/run_ablation_dm.py`'s statistics with the same pinned filenames, gated against `logs/decisions.md`.
- All `.tex` table fragments follow the existing generator pattern in `scripts/posthoc/make_posthoc_tex.py`: a `% GENERATED` header, `\fnum{}` for Persian digits, a `table_float()` helper, and output into `thesis/latex/Latex template 2018/tables/`.

**Tech stack:** Python 3.11 in `.venv`, pandas/numpy/scipy, matplotlib for the figures, XeLaTeX with the AUTthesis class, and pytest.

## Global Constraints

- Frozen tags `v1.0-results`, `v1.1-ood`, `v1.2-physical-features`, `v1.2-posthoc` and `v2.0-results` are read-only. Nothing is refit, and the ablation is not rerun.
- `data/ablation_cache/` is never written to. Inputs are read from the tracked pinned copies in `reports/dashboard/inputs/`.
- **Never resolve a cache file by `basename.split("__")[0]`.** baseline, B1 and B5 each exist in 2-3 generations. Always use the exact filenames in `build_dashboard_data.SHA256`.
- Gates are fixed by aligning definitions, **never by loosening a tolerance**.
- The ablation's frame of reference must be stated wherever its numbers appear:
  - model: LEAR-LASSO (`LassoLarsIC`, criterion=aic);
  - window: 80 days, 2017-10-13..2017-12-31;
  - spike regime: n = 96 hours.
- **B5 wording rule** (from `build_dashboard_data.B5_CAVEAT_FA`): the B5 spike gain is real and significant (Holm 0.030), but its mechanism is unknown. **It must never be reinterpreted as a "scarcity" result.** B5 is a degenerate, exact linear function of load (in-year residual 3e-15).
- Verdict tiers must be carried into the prose:
  - B1/B3/B4/B5 verdicts are *measured*;
  - B2/B6 verdicts are *interpretive* readings.
- Farsi prose: load `thesis-fa-latex` before writing.
  - Latin text and decimals go in `\lr{}`.
  - Use `\fnum{}` for generated numbers.
  - Integers are written in Persian digits.
  - Register is formal academic (`persian-writing`).
- One `.tex` file per commit. **Commit locally; never push** (CLAUDE.md, Publishing).
- No hand edits to `references.bib`. Missing sources get `[NEEDS CITATION]` plus a line in `thesis/CITATIONS_TODO.md`.
- No RQ answer and no frozen number in the existing sections may change.
- Python: `./.venv/Scripts/python.exe`. A bare `python` is the Windows Store build and lacks the project dependencies.
- Paths with spaces: always quote `"thesis/latex/Latex template 2018"`.

## File map

| File | Status | Responsibility |
|---|---|---|
| `scripts/make_physical_ablation_tex.py` | create | JSON → `tables/physical_*.tex`, `tables/physical_numbers.tex`, `reports/tables/physical_ablation*.csv` |
| `scripts/export_physical_regimes.py` | create | pinned predictions → per-regime ΔMAE + HAC DM + Holm → `reports/tables/physical_regimes.csv`, `tables/app_physical_coupling.tex` |
| `scripts/figures/merit_order_schematic.py` | create | schematic supply-stack figure (no data) |
| `scripts/figures/physical_regime_heatmap.py` | create | block × regime ΔMAE heatmap from `physical_regimes.csv` |
| `tests/test_physical_ablation_tex.py` | create | pins exported numbers + wording rules |
| `tests/test_physical_regimes.py` | create | pins the regime gate + Holm family size |
| `.../commands.tex` | modify | `\powerreading` macro |
| `.../AUTthesis.tex` | modify | `\input{tables/physical_numbers}` |
| `.../dicfa2en.tex`, `.../dicen2fa.tex` | modify | replace template vocabulary with thesis terms |
| `.../sections/2-1b-power-system.tex` | create | background section |
| `.../chapter2.tex`, `chapter4.tex` | modify | `\input` new sections |
| `.../sections/3-4-features.tex` | modify | physical subsection |
| `.../sections/4-8-physical-ablation.tex` | create | results section |
| `.../appendix1.tex` | modify | پیوست ه |
| ~17 existing `sections/*.tex` | modify | reframing (Tasks 9-12) |
| `thesis/drafts/v2-integration-outline.md` | modify | v2 section 4-8 → 4-9 |
| `thesis/CITATIONS_TODO.md` | create | candidate sources for Zotero |

`...` = `thesis/latex/Latex template 2018`.

---

### Task 0: Branch

- [ ] **Step 1:** Create the work branch from the current HEAD.

```bash
cd "/c/Users/win-10/Desktop/Thesis Project/Programming Workspace"
git switch -c thesis/power-engineering
```

Expected: `Switched to a new branch 'thesis/power-engineering'`. Do not set an upstream.

---

### Task 1: Ablation table generator (from the dashboard JSON)

**Files:**
- Create: `scripts/make_physical_ablation_tex.py`
- Create: `tests/test_physical_ablation_tex.py`

**Interfaces:**
- Consumes: `reports/dashboard/ablation_dashboard.json`. Keys used:
  - `pooled.vs_baseline.rows[]` and `pooled.vs_B1.rows[]`, each row with `variant, mae, delta, pct, p_raw, p_holm, verdict`;
  - `pooled.vs_B1.holm_family_size`;
  - `pooled.headline_test.{p_b1_better,p_all_better}`;
  - `b5_controls.{n,baseline_mae,rows[]}`;
  - `meta.window`, `meta.gates[]`.
- Produces:
  - `build(payload: dict) -> dict[str, str]`, which maps output filename to text;
  - `main()`, which writes the outputs;
  - files `tables/physical_ablation.tex` (`\label{tab:phys-ablation}`), `tables/physical_ablation_pairwise.tex` (`\label{tab:phys-pairwise}`), `tables/app_physical_b5.tex` (`\label{tab:app-phys-b5}`) and `tables/physical_numbers.tex`;
  - macros `\physBaseMAE`, `\physBoneMAE`, `\physBonePct`, `\physBonePraw`, `\physBoneVsAll`, `\physAllVsBone`, `\physSplitPct`, `\physSplitP`, `\physBfivePraw`, `\physBfiveHolm`, `\physSpikeN`, `\physPairFamily`;
  - `reports/tables/physical_ablation.csv` and `physical_ablation_pairwise.csv`.

- [ ] **Step 1: Verify that the source JSON is still gate-valid.**

Run: `./.venv/Scripts/python.exe scripts/build_dashboard_data.py --check`
Expected: every gate line reads `OK`, followed by `validation OK`. If any line reads FAIL, **stop**. The JSON is not trustworthy, so report it to the user.

- [ ] **Step 2: Write the failing test.**

```python
"""Tests for scripts/make_physical_ablation_tex.py — thesis section 4-8.

Pins the ablation numbers the thesis prose quotes through macros, and the two
wording rules that keep the section honest: B5 is never called a scarcity
result, and the evaluation frame (LEAR-LASSO, 80 days) is stated in every
caption.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
_spec = importlib.util.spec_from_file_location(
    "make_physical_ablation_tex", REPO_ROOT / "scripts" / "make_physical_ablation_tex.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

PAYLOAD = json.loads((REPO_ROOT / "reports" / "dashboard" / "ablation_dashboard.json")
                     .read_text(encoding="utf-8"))
OUT = gen.build(PAYLOAD)

# Duplicated from logs/decisions.md 2026-08-29 ON PURPOSE.
EXPECTED_MACROS = {
    "physBaseMAE": "6.2645", "physBoneMAE": "5.7811", "physBonePct": "-7.72",
    "physBoneVsAll": "0.3854", "physAllVsBone": "0.6146",
    "physSplitP": "0.2289", "physBfivePraw": "0.0075", "physBfiveHolm": "0.030",
}


def test_all_outputs_present():
    assert set(OUT) == {"physical_ablation.tex", "physical_ablation_pairwise.tex",
                        "app_physical_b5.tex", "physical_numbers.tex"}


def test_macros_match_published_record():
    nums = OUT["physical_numbers.tex"]
    for name, val in EXPECTED_MACROS.items():
        assert rf"\newcommand{{\{name}}}{{\fnum{{{val}}}}}" in nums, name


def test_pairwise_family_is_all_eight():
    assert PAYLOAD["pooled"]["vs_B1"]["holm_family_size"] == 8
    assert r"\newcommand{\physPairFamily}{۸}" in OUT["physical_numbers.tex"]


def test_every_caption_states_the_frame():
    for name in ("physical_ablation.tex", "physical_ablation_pairwise.tex", "app_physical_b5.tex"):
        assert r"\lr{LEAR-LASSO}" in OUT[name] and "۸۰ روز" in OUT[name], name


def test_b5_never_called_scarcity_result():
    b5 = OUT["app_physical_b5.tex"]
    assert "سازوکار آن ناشناخته" in b5
    assert "نتیجه کمیابی" not in b5


def test_generated_header():
    for name, text in OUT.items():
        assert text.startswith("% GENERATED by scripts/make_physical_ablation_tex.py"), name
```

- [ ] **Step 3: Run the test and confirm it fails.**

Run: `./.venv/Scripts/python.exe -m pytest tests/test_physical_ablation_tex.py -v`
Expected: FAIL with `FileNotFoundError` (the script does not exist yet).

- [ ] **Step 4: Write the generator.**

```python
"""Thesis fragments for the physical-feature ablation (section 4-8, appendix ه).

    python scripts/make_physical_ablation_tex.py

Reads ONLY reports/dashboard/ablation_dashboard.json, which
scripts/build_dashboard_data.py builds from sha256-pinned copies of the frozen
ablation cache and gates against the published p-values. No statistic is
recomputed here, so this file cannot disagree with the dashboard or with
logs/decisions.md 2026-08-29.

Writes into thesis/latex/Latex template 2018/tables/ and reports/tables/.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "reports" / "dashboard" / "ablation_dashboard.json"
OUT = REPO_ROOT / "thesis" / "latex" / "Latex template 2018" / "tables"
CSV_OUT = REPO_ROOT / "reports" / "tables"
FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
HEADER = ("% GENERATED by scripts/make_physical_ablation_tex.py from "
          "reports/dashboard/ablation_dashboard.json.\n"
          "% Frozen v1.2-physical-features. Do not edit by hand; rerun the script.\n")

FRAME = (r"مدل حامل \lr{LEAR-LASSO} (\lr{LassoLarsIC}، معیار \lr{AIC})، پنجره ۸۰ روز "
         r"(\lr{2017-10-13} تا \lr{2017-12-31})")

# Labels written here, not taken from name_fa, so Latin block ids sit in \lr{}.
FA_VARIANT = {
    "baseline": "مبنا",
    "B1_ramp": r"\lr{B1}: بار خالص و گرادیان آن",
    "B2_merit": r"\lr{B2}: موقعیت در منحنی ترتیب شایستگی",
    "B3_carbon": r"\lr{B3}: کربن و جابه‌جایی سوخت",
    "B4_coupling": r"\lr{B4}: جفت‌شدگی بازار",
    "B5_reserve": r"\lr{B5}: حاشیه ذخیره (جانشین)",
    "B6_storage": r"\lr{B6}: ذخیره‌سازی و نیروگاه آبی",
    "ALL": "همه بلوک‌ها",
    "B1+coupling_split": r"\lr{B1} + جفت‌شدگی تفکیک‌شده",
    "B1+B2": r"\lr{B1} + \lr{B2}", "B1+B3": r"\lr{B1} + \lr{B3}",
    "B1+B4": r"\lr{B1} + \lr{B4}", "B1+B5": r"\lr{B1} + \lr{B5}",
    "B1+B6": r"\lr{B1} + \lr{B6}",
    "B5": r"\lr{B5}: حاشیه ذخیره (جانشین)",
    "CTRL_noise": "کنترل: ستون‌های نوفه",
    "CTRL_shifted_load": "کنترل: بار جابه‌جاشده",
    "CTRL_scrambled_year": "کنترل: سال درهم‌ریخته",
}
FA_VERDICT = {
    "REFERENCE": "مرجع", "EFFECTIVE": "مؤثر", "REDUNDANT": "افزونه (تفسیری)",
    "TIMESCALE_MISMATCH": "ناهم‌خوانی مقیاس زمانی", "MISSPECIFIED": "بدتصریح",
    "DEGENERATE": "تباهیده", "NS": "غیرمعنادار",
}


def f(v: float, nd: int = 4, sign: bool = False) -> str:
    return rf"\fnum{{{v:+.{nd}f}}}" if sign else rf"\fnum{{{v:.{nd}f}}}"


def p_cell(p: float | None) -> str:
    if p is None:
        return r"\lr{—}"
    if p >= 1e-4:
        return f(p)
    mant, exp = f"{p:.1e}".split("e")
    return rf"${mant}\times10^{{{int(exp)}}}$"


def table_float(label: str, caption: str, spec: str, head: str, body: str) -> str:
    return rf"""\begin{{table}}[htbp]
\centering
\caption{{{caption}}}
\label{{{label}}}
\small
\setlength{{\tabcolsep}}{{5pt}}
\begin{{tabular}}{{{spec}}}
\toprule
{head} \\
\midrule
{body}
\bottomrule
\end{{tabular}}
\end{{table}}
"""


def _rows(rows: list[dict], with_verdict: bool) -> str:
    out = []
    for r in rows:
        cells = [FA_VARIANT[r["variant"]], f(r["mae"]),
                 r"\lr{—}" if r["delta"] is None else f(r["delta"], sign=True),
                 r"\lr{—}" if r["pct"] is None else f(r["pct"], 2, sign=True),
                 p_cell(r["p_raw"]), p_cell(r["p_holm"])]
        if with_verdict:
            cells.append(FA_VERDICT[r["verdict"]])
        out.append(" & ".join(cells) + r" \\")
    return "\n".join(out)


def _row(rows: list[dict], key: str) -> dict:
    return next(r for r in rows if r["variant"] == key)


def build(payload: dict) -> dict[str, str]:
    vb, v1 = payload["pooled"]["vs_baseline"], payload["pooled"]["vs_B1"]
    ht, b5 = payload["pooled"]["headline_test"], payload["b5_controls"]
    head = (r"گونه & \lr{MAE} & $\Delta$ & $\Delta$٪ & \lr{p} خام & \lr{p} هولم")

    out = {}
    out["physical_ablation.tex"] = HEADER + table_float(
        "tab:phys-ablation",
        rf"آزمون حذفی بلوک‌های ویژگی فیزیکی، هر بلوک جداگانه در برابر مبنا. {FRAME}. "
        r"آزمون دیبولد-ماریانو چندمتغیره یک‌طرفه؛ تصحیح هولم بر خانواده بلوک‌ها.",
        "lrrrrrl", head + " & داوری", _rows(vb["rows"], True))
    out["physical_ablation_pairwise.tex"] = HEADER + table_float(
        "tab:phys-pairwise",
        rf"آزمون جفتی: افزودن هر بلوک به \lr{{B1}}، سنجیده در برابر خود \lr{{B1}}. {FRAME}. "
        rf"تصحیح هولم بر هر {str(v1['holm_family_size']).translate(FA)} گونه آزموده‌شده.",
        "lrrrrr", head, _rows(v1["rows"], False))
    b5_body = "\n".join(
        " & ".join([FA_VARIANT[r["variant"]], f(r["mae"]), f(r["delta"], sign=True),
                    p_cell(r["p_raw"]), p_cell(r["p_holm"])]) + r" \\"
        for r in b5["rows"])
    out["app_physical_b5.tex"] = HEADER + table_float(
        "tab:app-phys-b5",
        rf"بهبود \lr{{B5}} در رژیم جهش قیمت و سه کنترل ابطال، {str(b5['n']).translate(FA)} ساعت جهش. "
        rf"{FRAME}. بهبود واقعی و معنادار است اما سازوکار آن ناشناخته است و به‌عنوان "
        r"اثر کمیابی تفسیر نمی‌شود.",
        "lrrrr", r"گونه & \lr{MAE} جهش & $\Delta$ & \lr{p} خام & \lr{p} هولم", b5_body)

    b1 = _row(vb["rows"], "B1_ramp")
    split = _row(v1["rows"], "B1+coupling_split")
    b5r = _row(b5["rows"], "B5")
    macros = {
        "physBaseMAE": f(vb["reference_mae"]), "physBoneMAE": f(b1["mae"]),
        "physBonePct": f(b1["pct"], 2), "physBonePraw": p_cell(b1["p_raw"]),
        "physBoneVsAll": f(ht["p_b1_better"]), "physAllVsBone": f(ht["p_all_better"]),
        "physSplitPct": f(split["pct"], 2), "physSplitP": f(split["p_raw"]),
        "physBfivePraw": f(b5r["p_raw"]), "physBfiveHolm": f(b5r["p_holm"], 3),
        "physSpikeN": str(b5["n"]).translate(FA),
        "physPairFamily": str(v1["holm_family_size"]).translate(FA),
    }
    out["physical_numbers.tex"] = HEADER + "\n".join(
        rf"\newcommand{{\{k}}}{{{v}}}" for k, v in macros.items()) + "\n"
    return out


def main() -> None:
    payload = json.loads(SRC.read_text(encoding="utf-8"))
    bad = [g["label"] for g in payload["meta"]["gates"] if not g["ok"]]
    if bad:
        raise SystemExit(f"dashboard JSON carries failed gates: {bad}")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in build(payload).items():
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"  wrote tables/{name}")
    pd.DataFrame(payload["pooled"]["vs_baseline"]["rows"]).to_csv(
        CSV_OUT / "physical_ablation.csv", index=False)
    pd.DataFrame(payload["pooled"]["vs_B1"]["rows"]).to_csv(
        CSV_OUT / "physical_ablation_pairwise.csv", index=False)
    print("  wrote reports/tables/physical_ablation{,_pairwise}.csv")


if __name__ == "__main__":
    main()
```

Note on the macro test: `f()` emits `\fnum{0.030}` for `physBfiveHolm`. That holds only if the JSON value rounds to 0.030 at 3 dp. The dashboard gate checks exactly that at 3 decimal places, so the test and the gate agree.

- [ ] **Step 5: Run the tests and confirm they pass.**

Run: `./.venv/Scripts/python.exe -m pytest tests/test_physical_ablation_tex.py -v`
Expected: 6 passed. If `test_macros_match_published_record` fails on a pct or p value, compare it against `logs/decisions.md` 2026-08-29. The JSON is the authority, but a mismatch with the log means one of them is stale, so **stop and report**.

- [ ] **Step 6: Generate the outputs and commit.**

```bash
./.venv/Scripts/python.exe scripts/make_physical_ablation_tex.py
git add scripts/make_physical_ablation_tex.py tests/test_physical_ablation_tex.py \
  reports/tables/physical_ablation.csv reports/tables/physical_ablation_pairwise.csv \
  "thesis/latex/Latex template 2018/tables/physical_"*.tex \
  "thesis/latex/Latex template 2018/tables/app_physical_b5.tex"
git commit -m "export: physical-ablation thesis tables + macros from the gated dashboard JSON (v1.2, read-only)"
```

---

### Task 2: Per-regime export with a reproduction gate

**Files:**
- Create: `scripts/export_physical_regimes.py`
- Create: `tests/test_physical_regimes.py`

**Interfaces:**
- Consumes:
  - from `scripts/run_ablation_dm.py`: `dm_regime(a, b, mask) -> (p, bw)` and `holm_bonferroni(list) -> list`;
  - from `src.evaluation.regimes`: `physical_context`, `mechanism_context`, `_stack_hourly`, `segment_masks`;
  - from `src.features.pipeline`: `_pivot_to_daily_wide`;
  - `BenchmarkLoader`, `load_config`;
  - from `scripts/build_dashboard_data.py`: `POOLED`, `PAIRWISE`, `INPUT_DIR`, `SHA256`, `load_preds`.
  - Import these by file path, as `tests/test_seed_ensemble_table.py` does. Importing `build_dashboard_data` replaces `socket.socket`, which is fine because this script is offline.
- Produces:
  - `regime_table() -> pd.DataFrame` with columns `variant, reference, regime, n, mae, mae_ref, delta, p_raw, p_holm`;
  - `GATES` (a list of tuples);
  - `reports/tables/physical_regimes.csv`;
  - `tables/app_physical_coupling.tex` (`\label{tab:app-phys-coupling}`), written only if the coupling gate passes.

- [ ] **Step 1: Write the failing test.**

```python
"""Pins the per-regime ablation export to logs/decisions.md 2026-08-29.

The 56-test family (7 variants x 8 regimes, vs baseline) and the coupling
re-encoding numbers are quoted in 4-8 / appendix ه. They are recomputed from
the exact pinned prediction files; a gate miss means a definitional divergence.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
_spec = importlib.util.spec_from_file_location(
    "export_physical_regimes", REPO_ROOT / "scripts" / "export_physical_regimes.py")
reg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(reg)


@pytest.fixture(scope="module")
def table():
    return reg.regime_table()


def test_family_is_56(table):
    fam = table[(table.reference == "baseline") & table.p_raw.notna()]
    assert len(fam) == 56


def test_holm_removes_6_of_11(table):
    fam = table[(table.reference == "baseline") & table.p_raw.notna()]
    assert (fam.p_raw < 0.05).sum() == 11
    assert (fam.p_holm < 0.05).sum() == 5


def test_coupling_reencoding_matches_record(table):
    cs = table[(table.regime == "coupling_stress")].set_index("variant")
    assert round(cs.loc["B1_ramp", "mae"], 3) == 14.288
    assert round(cs.loc["B1+B4", "mae"], 3) == 15.752
    assert round(cs.loc["B1+coupling_split", "mae"], 3) == 14.893
    assert round(cs.loc["B1+coupling_state", "mae"], 3) == 14.605
```

- [ ] **Step 2: Run the test and confirm it fails.**

Run: `./.venv/Scripts/python.exe -m pytest tests/test_physical_regimes.py -v`
Expected: FAIL because the script does not exist.

- [ ] **Step 3: Write the export.**

```python
"""Per-regime ablation table for section 4-8 and appendix ه.

    python scripts/export_physical_regimes.py

Same statistics as scripts/run_ablation_dm.py (imported, not copied), but the
variants are loaded by EXACT pinned filename from reports/dashboard/inputs/ via
build_dashboard_data's manifest. run_ablation_dm.load_variants resolves by
basename and would silently mix cache generations.

Gated against logs/decisions.md 2026-08-29: 56-test family, 11 raw -> 5 Holm
significances, and the coupling re-encoding MAEs. A miss aborts; it is fixed by
aligning definitions, never by loosening the check.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dash = _load("build_dashboard_data")
adm = _load("run_ablation_dm")

from src.data.loader import BenchmarkLoader, load_config  # noqa: E402
from src.evaluation import regimes  # noqa: E402
from src.features.pipeline import _pivot_to_daily_wide  # noqa: E402

TEX = REPO_ROOT / "thesis" / "latex" / "Latex template 2018" / "tables" / "app_physical_coupling.tex"
CSV = REPO_ROOT / "reports" / "tables" / "physical_regimes.csv"
GATES = [("B1_ramp", "coupling_stress", "mae", 14.288),
         ("B1+B4", "coupling_stress", "mae", 15.752),
         ("B1+coupling_split", "coupling_stress", "mae", 14.893),
         ("B1+coupling_state", "coupling_stress", "mae", 14.605)]


def _frame(fname: str) -> pd.DataFrame:
    path = dash.INPUT_DIR / fname
    dash.load_preds(path, dash.SHA256[fname])            # sha256 check, raises on drift
    return pd.read_csv(path, parse_dates=["origin"])


def _masks(base: pd.DataFrame) -> dict[str, pd.Series]:
    tr, te = BenchmarkLoader(load_config()).load()
    df = pd.concat([tr, te])
    context = regimes.physical_context(_pivot_to_daily_wide(df))
    mech = regimes._stack_hourly(regimes.mechanism_context(df.index))
    if not mech.empty:
        context = context.join(mech, how="left")
    kidx = pd.MultiIndex.from_arrays([pd.to_datetime(base["origin"]), base["hour"].astype(int)],
                                     names=["origin", "hour"])
    return {s: pd.Series(m.to_numpy(), index=kidx)
            for s, m in regimes.segment_masks(base, context).items() if s != "all"}


def _mae(frame: pd.DataFrame, mask: pd.Series) -> float:
    k = frame.set_index(["origin", "hour"]).sort_index()
    m = mask.reindex(k.index).fillna(False).to_numpy()
    return float((k["y_true"] - k["y_pred"]).abs().to_numpy()[m].mean())


def regime_table() -> pd.DataFrame:
    files = {s["key"]: s["file"] for s in dash.POOLED + dash.PAIRWISE}
    frames = {k: _frame(f) for k, f in files.items()}
    masks = _masks(frames["baseline"])
    plan = [(k, "baseline") for k in ("B1_ramp", "B2_merit", "B3_carbon", "B4_coupling",
                                      "B5_reserve", "B6_storage", "ALL")]
    plan += [(s["key"], "B1_ramp") for s in dash.PAIRWISE if s["ref"] == "B1_ramp"]
    rows = []
    for var, ref in plan:
        for seg, m in masks.items():
            p, _ = adm.dm_regime(frames[ref], frames[var], m)
            rows.append(dict(variant=var, reference=ref, regime=seg, n=int(m.sum()),
                             mae=_mae(frames[var], m), mae_ref=_mae(frames[ref], m),
                             p_raw=p))
    out = pd.DataFrame(rows)
    out["delta"] = out["mae"] - out["mae_ref"]
    out["p_holm"] = float("nan")
    for ref in out.reference.unique():                     # one Holm family per reference
        sel = out.reference == ref
        out.loc[sel, "p_holm"] = adm.holm_bonferroni(out.loc[sel, "p_raw"].tolist())
    return out


def main() -> None:
    t = regime_table()
    CSV.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(CSV, index=False)
    print(f"  wrote {CSV.relative_to(REPO_ROOT)}")
    cs = t[t.regime == "coupling_stress"].set_index("variant")
    miss = [(v, col, exp, round(cs.loc[v, col], 3)) for v, _, col, exp in GATES
            if v not in cs.index or round(cs.loc[v, col], 3) != exp]
    if miss:
        raise SystemExit(f"COUPLING GATE FAILED, no appendix table written: {miss}")
    ref = cs.loc["B1_ramp", "mae"]
    body = "\n".join(
        rf"{lab} & \fnum{{{cs.loc[v, 'mae']:.3f}}} & \fnum{{{100 * (cs.loc[v, 'mae'] - ref) / ref:+.1f}}} \\"
        for v, lab in [("B1_ramp", r"\lr{B1} به‌تنهایی"),
                       ("B1+B4", r"\lr{B1} + \lr{B4} (اختلاف قیمت تجمیعی خام)"),
                       ("B1+coupling_split", r"\lr{B1} + جفت‌شدگی با تفکیک سوئیس"),
                       ("B1+coupling_state", r"\lr{B1} + وضعیت جفت‌شدگی و اختلاف علامت‌دار")])
    TEX.write_text(
        "% GENERATED by scripts/export_physical_regimes.py. Frozen v1.2; do not edit.\n"
        r"\begin{table}[htbp]\centering" "\n"
        r"\caption{بازکدگذاری بلوک جفت‌شدگی در رژیم تنش جفت‌شدگی، در برابر \lr{B1}. "
        r"مدل حامل \lr{LEAR-LASSO}، پنجره ۸۰ روز. تشخیص بدتصریحی (ازپیش‌ثبت‌شده) تأیید شد، "
        r"اما هیچ گونه‌ای از \lr{B1} بهتر نیست.}" "\n"
        r"\label{tab:app-phys-coupling}\small" "\n"
        r"\begin{tabular}{lrr}\toprule" "\n"
        r"گونه & \lr{MAE} تنش جفت‌شدگی & نسبت به \lr{B1} (٪) \\ \midrule" "\n"
        + body + "\n" + r"\bottomrule\end{tabular}\end{table}" "\n", encoding="utf-8")
    print(f"  wrote {TEX.name}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run the tests.**

Run: `./.venv/Scripts/python.exe -m pytest tests/test_physical_regimes.py -v`
Expected: 3 passed.

**If a gate fails:**
- Check whether `segment_masks` still produces `coupling_stress`. `regimes.py:27` says it is NOT IMPLEMENTED in the regime table, but it is reachable through `mechanism_context`.
- If the regime is genuinely unavailable or the numbers differ, **do not tune anything**. Delete the coupling test, keep the CSV for the regimes that do reproduce, and record in the Task 13 decisions entry that the coupling table could not be regenerated.
- In that case 4-8 describes the coupling result qualitatively, without numbers.
- If `test_holm_removes_6_of_11` fails, the family composition differs from the published one. Investigate before going on.

- [ ] **Step 5: Generate the outputs and commit.**

```bash
./.venv/Scripts/python.exe scripts/export_physical_regimes.py
git add scripts/export_physical_regimes.py tests/test_physical_regimes.py reports/tables/physical_regimes.csv \
  "thesis/latex/Latex template 2018/tables/app_physical_coupling.tex"
git commit -m "export: per-regime physical-ablation table, pinned filenames, gated to decisions 2026-08-29"
```

---

### Task 3: Figures

**Files:**
- Create: `scripts/figures/merit_order_schematic.py`
- Create: `scripts/figures/physical_regime_heatmap.py`
- Outputs: `reports/figures/<NN>_merit_order_schematic.pdf` and `reports/figures/<NN>_physical_regime_heatmap.pdf`. `NN` is the next free figure number: run `ls reports/figures | sort | tail -3`.

**Interfaces:** consumes `reports/tables/physical_regimes.csv` from Task 2 for the heatmap only.

- [ ] **Step 1:** Load the `export-results` skill (naming, captions, LaTeX conventions) and the `dataviz` skill (palette; diverging scale for ΔMAE). Follow them exactly.
- [ ] **Step 2:** Write `merit_order_schematic.py`. The schematic is drawn by hand and holds **no data**:
  - five stepped blocks in SRMC order: renewables ≈ 0, nuclear, lignite, hard coal, gas CCGT, then gas/oil peakers;
  - two vertical demand lines (low and high residual load);
  - a dashed, right-shifted copy of the stack labelled as the renewable infeed shift (the merit-order effect);
  - the clearing prices marked on the y-axis;
  - Farsi axis labels in Vazirmatn, rendered RTL through the project's existing figure helper. Find it with `grep -rln "Vazirmatn\|arabic_reshaper" scripts src`.
  - No numbers on the axes, because the figure is qualitative.
- [ ] **Step 3:** Write `physical_regime_heatmap.py`:
  - read `physical_regimes.csv` and keep `reference == "baseline"`;
  - pivot to variant × regime with values `delta`;
  - use a diverging colormap centred at 0, with blue meaning better (negative Δ);
  - annotate cells with Holm p < 0.05 with a bullet;
  - Persian tick labels.
- [ ] **Step 4:** Run both scripts, open each PDF, and check legibility at 50% zoom.
- [ ] **Step 5:** Commit.

```bash
git add scripts/figures/merit_order_schematic.py scripts/figures/physical_regime_heatmap.py reports/figures/*merit_order* reports/figures/*physical_regime*
git commit -m "figures: merit-order schematic (no data) + physical-ablation regime heatmap"
```

---

### Task 4: Emphasis macro, numbers include, glossary

**Files:** `.../commands.tex`, `.../AUTthesis.tex`, `.../dicfa2en.tex`, `.../dicen2fa.tex`

- [ ] **Step 1:** Append this to the end of `commands.tex`:

```latex
% 2026-10-23: power-engineering thread. Run-in paragraph that closes each results
% subsection with its power-system reading; one macro so the styling changes in one place.
\newcommand{\powerreading}{\par\smallskip\noindent\textbf{خوانش سیستم قدرت.}\space}
```

- [ ] **Step 2:** In `AUTthesis.tex`, add `\input{tables/physical_numbers}` on the line after `\input{tables/posthoc_numbers}` (currently line 32).
- [ ] **Step 3: Glossary.**
  - In both `dicfa2en.tex` and `dicen2fa.tex`, delete the template vocabulary entries left over from the template (Finsler geometry: "Quotient graph", "Reducible", "Vector space", and the like). Check each one by grepping it in `sections/`; keep any entry that the thesis actually uses.
  - Add these pairs, alphabetised under the existing letter headers, using `\farsiTOenglish{fa}{en}` and its mirror:

    | فارسی | English |
    |---|---|
    | منحنی ترتیب شایستگی | Merit-order curve |
    | اثر ترتیب شایستگی | Merit-order effect |
    | بار خالص | Residual load |
    | هزینه نهایی کوتاه‌مدت | Short-run marginal cost (SRMC) |
    | قیمت‌گذاری یکنواخت نهایی | Uniform marginal pricing |
    | واحد اجباری‌الاجرا | Must-run unit |
    | حداقل بار فنی | Minimum stable generation |
    | نرخ تغییر تولید (رمپ) | Ramp rate |
    | حاشیه ذخیره | Reserve margin |
    | کمیابی | Scarcity |
    | جفت‌شدگی بازار | Market coupling |
    | ناحیه پیشنهاد قیمت | Bidding zone |
    | ناحیه کنترل | Control area |
    | بهره‌بردار شبکه انتقال | Transmission system operator (TSO) |
    | زمان بسته‌شدن دروازه | Gate closure |
    | گذار انرژی آلمان | Energiewende |
    | متغیر جانشین | Proxy variable |
    | آزمون حذفی | Ablation study |

- [ ] **Step 4:** Build to check that nothing broke.

```bash
cd "/c/Users/win-10/Desktop/Thesis Project/Programming Workspace/thesis/latex/Latex template 2018"
xelatex -interaction=nonstopmode AUTthesis.tex > /dev/null; grep -c "Undefined control sequence" AUTthesis.log
```

Expected: `0`. Use the build command that the `thesis-fa-latex` skill specifies if it differs, for example a latexmk or bibtex sequence.

- [ ] **Step 5:** Commit the three edits separately: `commands.tex` + `AUTthesis.tex` as "thesis: \powerreading macro + physical numbers include", and the glossary as "thesis: glossary — template vocabulary replaced, power-system terms added".

---

### Task 5: Section 2-1b, the power-system background (~5pp)

**Files:**
- Create: `.../sections/2-1b-power-system.tex`
- Modify: `.../chapter2.tex` (add `\input{sections/2-1b-power-system}` after line 8)
- Create: `thesis/CITATIONS_TODO.md`

- [ ] **Step 1:** Load `thesis-fa-latex` and `persian-writing`. Read `sections/2-1-reviews.tex` and `sections/2-2-statistical.tex` in full to match their voice, header-comment block and citation style.
- [ ] **Step 2:** Write the file. Follow the existing header-comment convention (see `4-7-rq-answers.tex` lines 1-9: budget, mandate, rules). Use `\section{سازوکار شکل‌گیری قیمت در سیستم قدرت}` and `\label{sec:power-system}`. Write these subsections in this order, each 2-5 paragraphs:
  1. `\subsection{بازار روز-پیش به‌مثابه مسئله توزیع اقتصادی بار}`: the auction clears supply bids sorted by price against demand. Under uniform marginal pricing, the price is set by the SRMC of the marginal unit. Bold each term (`\textbf{}`) at its first use, followed by `(\lr{English})`.
  2. `\subsection{منحنی ترتیب شایستگی و اثر تجدیدپذیرها}`: the stack, followed by `\cref{fig:merit-order}` (the Task 3 schematic, included here as a `figure`). Explain the merit-order effect: zero-SRMC infeed shifts the stack right and lowers the clearing price.
  3. `\subsection{بار خالص}`: residual load = load − wind − solar. It is the quantity that fixes the marginal unit. Forward reference: `\cref{sec:3-4-physical}`.
  4. `\subsection{انعطاف‌ناپذیری و قیمت منفی}`: must-run units, minimum stable generation, start-up costs and feed-in support. These explain why negative prices exist and why the thesis rejects MAPE. Back-reference the existing metric rationale in 3-5 (`\cref{sec:3-5}`; grep the label).
  5. `\subsection{کمیابی، شیب منحنی و رمپ}`: the steep top of the stack, the evening ramp after solar ramp-down, and why errors concentrate there.
  6. `\subsection{سوخت و کربن}`: SRMC = fuel price / efficiency + emission factor × EUA price. A level shift in fuel or carbon prices moves the whole stack. Forward reference: `\cref{sec:5-2}`.
  7. `\subsection{ویژگی‌های سیستم آلمان}`:
     - SDAC/EUPHEMIA and the 12:00 CET gate closure;
     - the DE-AT-LU bidding zone until 2018-10-01, DE-LU after;
     - four TSO control areas, which is why `exog_1` is Amprion load (`\cref{sec:3-3-1}`);
     - the Energiewende and the nuclear phase-out.
  - **Facts only from the repo or from the citations listed in Step 3.** No unsourced statistics, such as renewable shares by year. If a number is needed, cite it or omit it.
- [ ] **Step 3:** Put `[NEEDS CITATION]` wherever a claim needs a source. Create `thesis/CITATIONS_TODO.md` with one line per marker (file:line → claim → candidate). The candidates from spec §9 are:
  - Kirschen & Strbac, *Fundamentals of Power System Economics*;
  - Sensfuß, Genoese & Ragwitz (2008) on the merit-order effect in Germany;
  - Cludius et al. (2014);
  - Hirth (2013) on the market value of variable renewables;
  - Nicolosi (2010) on negative prices;
  - the NEMO Committee EUPHEMIA public description;
  - one review of the 2021-22 European energy crisis.

  Header the file "UNVERIFIED — check each in Zotero before adding".
- [ ] **Step 4:** Insert the `\input` into `chapter2.tex`. Rebuild, then check: `grep -n "Reference.*undefined\|Citation.*undefined" AUTthesis.log`. Only the expected `[NEEDS CITATION]` items may be missing; there must be zero undefined `\cref` warnings.
- [ ] **Step 5: Section-number audit.** Printed numbers 2-2..2-9 have each shifted by one. Run `grep -rn "۲-[۲-۹]\|2-[2-9]" sections/ ../../outline.md` and fix every hard-coded printed number. Leave `\cref` uses alone.
- [ ] **Step 6:** Commit: `thesis: 2-1b power-system price-formation background (+ merit-order figure, citations TODO); not pushed`.

---

### Task 6: 3-4 physical-features subsection (~2pp)

**Files:** modify `.../sections/3-4-features.tex` (append before the end of the file).

- [ ] **Step 1:** Read `3-4-features.tex` in full and `logs/decisions.md` 2026-08-27 and 2026-08-28 (lines 2924-3110).
- [ ] **Step 2:** Append `\subsection{ویژگی‌های فیزیکی سیستم قدرت}` with `\label{sec:3-4-physical}`. It contains:
  - **The nine-mechanism map**: 8 of 9 mechanisms are buildable. Clean spark and dark spreads are not, because TTF and API2 are Montel-licensed and Ember republishes only derived series.
  - **A six-row table** (block → mechanism → information source), written by hand. Its labels must match `FA_VARIANT` in Task 1 exactly.
  - **Residual load**: correlations 0.689 / 0.611 / −0.389, and the honest scale note. `exog_1` is Amprion zonal load (mean 21.4 GW), while `exog_2` is national wind+solar (max 48.6 GW). Residual load is therefore negative in 9.9% of hours, which is deliberately left uncorrected.

    **These values are quoted from decisions.md 2026-08-27, not from a generated artifact.** Before quoting them, add each one as a macro to `scripts/make_physical_ablation_tex.py`, computed from the benchmark data in a new `physical_context_numbers()` helper:
    - `corr(exog_1 - exog_2, price)`;
    - `corr(exog_1, price)`;
    - `corr(exog_2, price)`;
    - `mean(exog_1)`;
    - `max(exog_2)`;
    - `mean(exog_1 - exog_2 < 0)`;

    all over the benchmark train window via `BenchmarkLoader`. Then extend the test with these pins: 0.689, 0.611, -0.389, 21.4, 48.6, 9.9. If a value does not reproduce, write the prose without that number.
  - **The B5 degeneracy**: B5 is an exact linear function of load (3e-15). State this here, so that 4-8's B5 finding is read correctly.
  - **Information-set discipline**: the pinned snapshot with sha256, `leakage_guard.py`, and `test_no_network_in_features.py`.
  - **The ablation protocol**:
    - the vehicle is LEAR-LASSO (AIC) over 80 days;
    - the common-origin intersection;
    - single-block variants vs baseline, then B1+X vs B1;
    - multivariate DM, plus HAC DM per regime;
    - Holm correction within each family;
    - the coupling hypothesis was pre-registered (commit `8d48f41`) before its result existed.
  - Close the subsection with `\powerreading` and one paragraph explaining why ramping and residual load are the mechanisms that the three benchmark series can actually express.
- [ ] **Step 3:** Rebuild and check for zero undefined references. Commit (the script and test changes go in a separate commit, before the prose): `thesis: 3-4 physical power-system features subsection; not pushed`.

---

### Task 7: Section 4-8 and appendix ه

**Files:**
- Create: `.../sections/4-8-physical-ablation.tex`
- Modify: `.../chapter4.tex` (add the `\input` after `4-7-rq-answers`)
- Modify: `.../appendix1.tex`
- Modify: `thesis/drafts/v2-integration-outline.md`

- [ ] **Step 1:** Read the dashboard `blocks[]` in the JSON (verdicts, tiers, Farsi summaries) and `logs/decisions.md` 2026-08-29 (lines 3170-3560).
- [ ] **Step 2:** Write `\section{آزمون حذفی سازوکارهای فیزیکی شکل‌گیری قیمت}` with `\label{sec:physical-ablation}`, using only the macros from `physical_numbers.tex` and `\input{tables/physical_ablation}` / `\input{tables/physical_ablation_pairwise}`. Content in this order:
  1. **Frame**: what is tested and on what. State that this is a v1.2 study separate from the v1.0 headline models, on an 80-day LEAR window.
  2. **Headline**:
     - B1 improves on the baseline by `\physBonePct`% (p `\physBonePraw`).
     - B1 vs ALL is not separable (`\physBoneVsAll` / `\physAllVsBone`).
     - State the null as a finding: full mechanism coverage did not beat the ramp block.
  3. **Pairwise**: none of the `\physPairFamily` B1+X variants is significant, which rules out "crowded out by the other blocks".
  4. **Block verdicts**: one short paragraph per block from `blocks[]`, keeping the measured/interpretive tier explicit.
  5. **Coupling, two claims kept apart**:
     - the diagnosis was confirmed (appendix table `\cref{tab:app-phys-coupling}`, if Task 2 produced it);
     - the mechanism is still not useful.
  6. **B5**: real and significant in the spike regime (Holm `\physBfiveHolm`, n = `\physSpikeN`), with its mechanism unknown. **Use the caveat sentence; never call it scarcity.**
  7. **Significance testing earning its place**: `B1+coupling_split` shows `\physSplitPct`% at p = `\physSplitP`. This is the clearest case in the project of a DM test preventing a wrong claim.
  8. **The heatmap figure** (Task 3) with `\cref`.
  9. `\powerreading` closing paragraph:
     - why ramping survives;
     - why fuel, carbon, coupling and storage need feeds the sanctioned set lacks (outages, NTC, fuel futures);
     - pointers to `\cref{sec:5-4}` and to v2 (4-9).
- [ ] **Step 3: Appendix ه.** Append to `appendix1.tex`, after پیوست د, following its `\section*` / `\phantomsection` / `\@currentlabel` pattern (lines 175-180):
  - `\section*{پیوست ه: جزئیات آزمون حذفی سازوکارهای فیزیکی}`, `\label{app:physical}`;
  - `\input{tables/app_physical_b5}` and `\input{tables/app_physical_coupling}` (the latter only if it exists);
  - one paragraph on the AIC/BIC criterion check (decisions 2026-08-29: the B1 vs ALL gap widens under BIC). Quote the gap numbers only if they are added as macros. Otherwise state the direction only.
  - one paragraph on the harness reference defect (commit `01e6b91`) and why no conclusion depended on it, because the vs-B1 numbers were computed directly from the persisted predictions.
- [ ] **Step 4:** In `v2-integration-outline.md`, rename the v2 section from 4-8 to **4-9** (file `sections/4-9-v2-live.tex`). Add one line: "4-8 is now the physical-ablation section (2026-10-23 power-engineering thread)."
- [ ] **Step 5:** Rebuild and check for zero undefined references. Commit 4-8 + `chapter4.tex`, the appendix, and the outline as three commits.

---

### Tasks 8-12: Reframing pass, one file per commit

For every file in each task, follow this pattern:
1. Read the file in full.
2. Make the change listed (spec §7) by **replacing** text where possible.
3. Bold power-system terms only if this is their first use *in the body* (2-1b now holds most first uses, so later chapters use plain text plus `\cref{sec:power-system}`).
4. Change no number and no RQ answer.
5. Rebuild and check for zero undefined references.
6. Commit as `thesis: <file> power-system reframing; not pushed`.

Results subsections end with `\powerreading` followed by 2-5 sentences.

**Task 8, chapter 1:**
- `1-1-motivation`: open with balancing every hour, variable renewables and inflexible units; price is the signal of that balance.
- `1-2-problem`: residual-load volatility, negative prices and scarcity spikes as the physical sources of difficulty.
- `1-4-contributions`: add the mechanism-level ablation as a contribution (`\cref{sec:physical-ablation}`).
- `1-5-structure`: add 2-1b and 4-8.
- `1-6-scope`: the excluded mechanisms (clean spreads, outages, NTC) and why.

**Task 9, chapters 2-3:**
- `2-9-gap`: the gap of mechanism-level testing of exogenous drivers.
- `3-2-assumptions`: physical reading of assumptions 4 and 5. A stable merit order means stable fuel and carbon prices and a stable fleet.
- `3-3-1-benchmark`: `exog_1` = Amprion control-area load, plus the zone history.
- `3-3-3-eda`: the hourly profile as physics (07:00 load ramp, midday solar depression, evening peak); negative-price hours as inflexibility events.
- `3-8-ensemble`: the 62.6989 threshold read as the operational scarcity regime. **State that the definition stays statistical (validation-only rule, decisions 2026-08-04) and that the physical reading is interpretation only.**

**Task 10, chapter 4:**
- Add a `\powerreading` paragraph to `4-2-hourly` (error by hour against the ramp periods), `4-3-daily`, `4-4-direct-vs-agg` (aggregation smooths intra-day ramp structure) and `4-6-shap`:
  - `price_D-1` +77% under stress, read as operation on the steep part of the stack;
  - load (+) and wind/solar (−) signs, read as the merit-order effect.
- `4-1-intro`: add 4-8 to the roadmap.
- `4-7-rq-answers`: one `\cref` to 4-8 only.

**Task 11, chapter 5:**
- `5-1-summary`: one paragraph for the mechanism study.
- `5-2-limitations`: OOD drift as the 2021-22 gas and EUA shock moving the SRMC stack (`[NEEDS CITATION]` for the crisis), plus a `\powerreading` paragraph; also the zonal-load / national-RES scale mismatch.
- `5-4-future-work`: outages, NTC and reservoirs via ENTSO-E; clean spreads only if licensed data is ever approved; 15-minute products.
- `5-5-conclusion`: close on the power-system reading.

**Task 12, abstracts:**
- `fa_title.tex`/the Farsi abstract file and `en-abstract.tex`: one sentence each on the mechanism study.
- Do this last, and flag it in the final report as "for supervisor review".

---

### Task 13: Build, audit, reconcile

- [ ] **Step 1:** Run the full suite:
  `cd` to the repo root, then `./.venv/Scripts/python.exe -m pytest -q`.
  Expected: all green, with the count = previous + the new tests.
- [ ] **Step 2: Frozen-artifact check.**
  Run `git diff --stat v1.2-physical-features -- data/ablation_cache reports/dashboard/inputs` and `git diff --stat v2.0-results -- reports/tables/live_ladder.tex`.
  Expected: empty.
- [ ] **Step 3: Full XeLaTeX build** using the sequence from the `thesis-fa-latex` skill, with bibliography, run twice. Then:
  - `grep -c "undefined" AUTthesis.log` should report only the known `[NEEDS CITATION]` items;
  - grep for `??` in the PDF text should return 0;
  - record the last printed body page number.
- [ ] **Step 4: Number trace.** For each decimal in the new or edited prose, check that it comes from a macro or a table `\input`. The rule is `grep -n "[0-9]\.[0-9]" sections/2-1b-power-system.tex sections/4-8-physical-ablation.tex` → every hit must be inside a `\fnum{}` produced by a generator, or a non-result such as a date.
- [ ] **Step 5: Ledger.** Add the new body page count:
  `./.venv/Scripts/python.exe scripts/page_quota.py --add <pages> --note "power-engineering thread: 2-1b, 3-4 physical, 4-8 + appendix ه, reframing ch1-5"`.
- [ ] **Step 6:** Add a `logs/decisions.md` entry dated 2026-10-23, "Power-engineering thread", covering:
  - scope (user: full thread, no page cap);
  - the pinned-filename rule and why `run_ablation_dm.load_variants` was not reused for loading;
  - gate outcomes, including whether the coupling table was produced;
  - the 4-8 → 4-9 renumbering of v2;
  - the open `[NEEDS CITATION]` count.
- [ ] **Step 7:** Update `CHECKLIST.md`:
  - header refreshed;
  - the glossary P0 item ticked;
  - a new P0 item "add the N sources in thesis/CITATIONS_TODO.md via Zotero".
- [ ] **Step 8:** Commit as "decisions + checklist: power-engineering thread reconciled". **Do not push.**

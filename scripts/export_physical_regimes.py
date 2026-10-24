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

# Imported BEFORE the script loads: build_dashboard_data swaps socket.socket for an
# offline guard, and importing ssl/requests afterwards would crash on it.
from src.data.loader import BenchmarkLoader, load_config  # noqa: E402
from src.evaluation import regimes  # noqa: E402
from src.features.pipeline import _pivot_to_daily_wide  # noqa: E402


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dash = _load("build_dashboard_data")
adm = _load("run_ablation_dm")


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
    print(f"  wrote {CSV}")
    cs = t[t.regime == "coupling_stress"].set_index("variant")
    miss = [(v, col, exp, round(cs.loc[v, col], 3)) for v, _, col, exp in GATES
            if v not in cs.index or round(cs.loc[v, col], 3) != exp]
    if miss:
        raise SystemExit(f"COUPLING GATE FAILED, no appendix table written: {miss}")
    ref = cs.loc["B1_ramp", "mae"]
    body = "\n".join(
        rf"{lab} & \fnum{{{cs.loc[v, 'mae']:.3f}}} & \fnum{{{100 * (cs.loc[v, 'mae'] - ref) / ref:+.1f}}} \\"
        for v, lab in [("B1_ramp", r"\lr{B1} به‌تنهایی"),
                       # one \lr run: two runs joined by " + " print reversed in RTL
                       ("B1+B4", r"\lr{B1 + B4} (اختلاف قیمت تجمیعی خام)"),
                       ("B1+coupling_split", r"\lr{B1} + جفت‌شدگی با تفکیک سوئیس"),
                       ("B1+coupling_state", r"\lr{B1} + وضعیت جفت‌شدگی و اختلاف علامت‌دار")])
    TEX.write_text(
        "% GENERATED by scripts/export_physical_regimes.py. Frozen v1.2; do not edit.\n"
        r"\begin{table}[htbp]\centering" "\n"
        r"\caption{بازکدگذاری بلوک جفت‌شدگی در رژیم تنش جفت‌شدگی، در برابر \lr{B1}. "
        r"مدل حامل \lr{LEAR-LASSO} (\lr{LassoLarsIC}، معیار \lr{AIC})، پنجره ۸۰ روز (\lr{2017-10-13} تا \lr{2017-12-31}). تشخیص بدتصریحی (ازپیش‌ثبت‌شده) تأیید شد، "
        r"اما هیچ گونه‌ای از \lr{B1} بهتر نیست.}" "\n"
        r"\label{tab:app-phys-coupling}\small" "\n"
        r"\begin{tabular}{lrr}\toprule" "\n"
        r"گونه & \lr{MAE} تنش جفت‌شدگی & نسبت به \lr{B1} (درصد) \\ \midrule" "\n"
        + body + "\n" + r"\bottomrule\end{tabular}\end{table}" "\n", encoding="utf-8")
    print(f"  wrote {TEX.name}")


if __name__ == "__main__":
    main()

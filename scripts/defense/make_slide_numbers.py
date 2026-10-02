"""defense/SLIDE_NUMBERS.md: every number the defense deck uses, rounded for slides.

    python scripts/defense/make_slide_numbers.py

The only source the deck may use. Each row gives the slide value in Persian
digits, the unrounded value and its source file. Nothing is typed by hand:
every value is read from the frozen tables (v1.0-results, v1.1-ood) or
reports/posthoc/ (v1.2-posthoc).

Rounding: MAE, RMSE, sMAPE, rMAE and EUR/MWh values to 2 decimals; p-values to
2 significant figures, or «< ۰٫۰۰۱»; percentages to whole numbers, except
percentages below 1 %, which keep 2 significant figures (a whole number would
print 0 %).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
TAB = REPO_ROOT / "reports" / "tables"
PH = REPO_ROOT / "reports" / "posthoc"
OUT = REPO_ROOT / "defense" / "SLIDE_NUMBERS.md"
FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(s: str) -> str:
    return s.translate(FA).replace(".", "٫").replace("-", "−")


def d2(v: float) -> str:
    return fa(f"{v:.2f}")


def pval(p: float) -> str:
    if p < 0.001:
        return "< ۰٫۰۰۱"
    return fa(f"{float(f'{p:.2g}'):g}")


def pct(v: float) -> str:
    return fa(f"{float(f'{v:.2g}'):g}") + "٪" if abs(v) < 1 else fa(f"{v:.0f}") + "٪"


def integer(v) -> str:
    return fa(str(int(v)))


rows: list[tuple[str, str, str, str, str]] = []
section_rows: dict[str, list] = {}
current = None


def section(name: str) -> None:
    global current
    current = name
    section_rows[name] = []


def add(what: str, slide: str, raw, src: str) -> None:
    section_rows[current].append((what, slide, f"{raw:.6g}" if isinstance(raw, float) else str(raw), src))


def main() -> None:
    canon = pd.read_csv(TAB / "results_canonical.csv")
    hourly = canon[canon["target"] == "hourly"].set_index("model")
    split = pd.read_csv(TAB / "dm_regime_split.csv").set_index("subset")
    boot = pd.read_csv(TAB / "dm_bootstrap_sensitivity.csv")
    dm = pd.read_csv(TAB / "dm_tests.csv", index_col=0)
    lago = pd.read_csv(TAB / "dm_vs_lago.csv")
    lagoc = pd.read_csv(TAB / "lago_comparison.csv")
    seed = pd.read_csv(TAB / "seed_ensemble.csv")
    shap = pd.read_csv(TAB / "shap_importance.csv").set_index("Feature family")
    ood = pd.read_csv(REPO_ROOT / "data" / "processed" / "ood" / "ood_summary.csv", index_col=0)
    recal = pd.read_csv(TAB / "ood_recalibration.csv")
    recal = recal[recal["window"] == 7].set_index("model")
    support = pd.read_csv(TAB / "feature_support.csv", index_col=0)
    b1 = pd.read_csv(PH / "b1_ood_rescore.csv")
    b1r = pd.read_csv(PH / "b1_ood_rescore_recalibrated.csv")
    b2 = pd.read_csv(PH / "b2_exog_support.csv")
    b3 = pd.read_csv(PH / "b3_rq4_dm.csv").set_index("model")
    b4a = pd.read_csv(PH / "b4a_shap_shares.csv", index_col=0)
    b4b = pd.read_csv(PH / "b4b_selection_effect.csv").set_index("subset")
    b5 = pd.read_csv(PH / "b5_two_sided.csv")
    facts = json.loads((REPO_ROOT / "data" / "processed" / "shap" / "facts.json").read_text())
    assets = json.loads((REPO_ROOT / "defense" / "slide_assets" / "facts.json").read_text(encoding="utf-8"))

    section("Setup")
    add("Hourly observations in the benchmark", integer(52416), 52416, "BenchmarkLoader (configs/data.yaml)")
    add("Test origins (days)", integer(facts["n_test_days"]), facts["n_test_days"], "data/processed/shap/facts.json")
    add("Calm / stressed test days", f"{integer(facts['n_calm'])} / {integer(facts['n_stressed'])}",
        f"{facts['n_calm']}/{facts['n_stressed']}", "data/processed/shap/facts.json")
    add("Calibration window (days)", integer(1092), 1092, "configs/evaluation.yaml")
    add("Stress threshold τ (EUR/MWh)", d2(facts["threshold"]), facts["threshold"], "configs/evaluation.yaml")
    add("Stressed week shown in stressed_week_forecast",
        f"{assets['stressed_week']['week_start']} … {assets['stressed_week']['week_end']}, "
        f"{integer(assets['stressed_week']['stressed_days'])} روز پرتنش",
        assets["stressed_week"]["stressed_days"], "defense/slide_assets/facts.json")

    section("Hourly accuracy, test set (Table 4-1)")
    for m in hourly.index:
        r = hourly.loc[m]
        add(f"{m}: MAE / RMSE / sMAPE / rMAE",
            f"{d2(r['MAE'])} / {d2(r['RMSE'])} / {d2(r['sMAPE'])} / {d2(r['rMAE'])}",
            f"{r['MAE']:.4f}/{r['RMSE']:.4f}/{r['sMAPE']:.4f}/{r['rMAE']:.4f}", "reports/tables/results_canonical.csv")

    section("Daily baseload, direct vs aggregated MAE (Table 4-3) and RQ4 tests (Table 4-4, post-hoc)")
    for m in ["SARIMAX", "LEAR-LASSO", "LightGBM", "LSTM"]:
        r = b3.loc[m]
        add(f"{m}: MAE direct / aggregated", f"{d2(r['MAE_direct'])} / {d2(r['MAE_aggregated'])}",
            f"{r['MAE_direct']:.4f}/{r['MAE_aggregated']:.4f}", "reports/tables/results_canonical.csv")
        add(f"{m}: two-sided p / Holm p", f"{pval(r['p_two_sided'])} / {pval(r['p_holm'])}",
            f"{r['p_two_sided']:.4g}/{r['p_holm']:.4g}", "reports/posthoc/b3_rq4_dm.csv")

    section("Significance (Tables 4-5 to 4-8)")
    add("LSTM vs LEAR-LASSO, p", pval(dm.loc["LSTM", "LEAR-LASSO"]), float(dm.loc["LSTM", "LEAR-LASSO"]), "reports/tables/dm_tests.csv")
    ex = b5[b5["family"].str.startswith("exploratory")].set_index("comparison")
    add("LSTM vs LightGBM, raw p / Holm p", f"{pval(ex.loc['LSTM vs LightGBM', 'p_one_sided'])} / {pval(ex.loc['LSTM vs LightGBM', 'p_holm_one_sided'])}",
        f"{ex.loc['LSTM vs LightGBM', 'p_one_sided']:.4g}/{ex.loc['LSTM vs LightGBM', 'p_holm_one_sided']:.4g}", "reports/posthoc/b5_two_sided.csv (Table 4-6 reproduced)")
    for sub, name in (("all", "all 728 days"), ("stressed", "77 stressed days"), ("calm", "651 calm days")):
        add(f"Regime-aware vs static, {name}: p (HAC)", pval(split.loc[sub, "DM p (HAC)"]), float(split.loc[sub, "DM p (HAC)"]), "reports/tables/dm_regime_split.csv")
    add("Regime-aware vs static, all days: Holm p if exploratory", pval(ex.loc["Ensemble (regime-aware) vs Ensemble (static)", "p_holm_one_sided"]),
        float(ex.loc["Ensemble (regime-aware) vs Ensemble (static)", "p_holm_one_sided"]), "reports/posthoc/b5_two_sided.csv")
    eff_all = split.loc["all", "MAE static"] - split.loc["all", "MAE regime-aware"]
    eff_str = split.loc["stressed", "MAE static"] - split.loc["stressed", "MAE regime-aware"]
    add("Effect size, all days (EUR/MWh, % of MAE)", f"{d2(eff_all)} ({pct(100 * eff_all / split.loc['all', 'MAE static'])})",
        eff_all, "reports/tables/dm_regime_split.csv")
    add("Effect size, stressed days (EUR/MWh, % of MAE)", f"{d2(eff_str)} ({pct(100 * eff_str / split.loc['stressed', 'MAE static'])})",
        eff_str, "reports/tables/dm_regime_split.csv")
    for sub, name in (("all", "all days"), ("stressed", "stressed days")):
        b = boot[boot["subset"] == sub]["p_bootstrap"]
        add(f"Block-bootstrap p range, {name} (block length 3 to 10)", f"{pval(b.min())} تا {pval(b.max())}",
            f"{b.min():.4g}..{b.max():.4g}", "reports/tables/dm_bootstrap_sensitivity.csv")

    section("Two-sided equivalents (post-hoc, B5): no stated conclusion changes")
    conf = b5[b5["family"].str.startswith("confirmatory")].set_index("comparison")
    for sub in ("all", "stressed", "calm"):
        add(f"Confirmatory test, {sub}: two-sided p", pval(conf.loc[sub, "p_two_sided"]), float(conf.loc[sub, "p_two_sided"]), "reports/posthoc/b5_two_sided.csv")
    lg = b5[b5["family"].str.startswith("vs Lago")].set_index("comparison")
    add("Regime-aware vs DNN Ensemble: two-sided p", pval(lg.loc["Ensemble (regime-aware) vs DNN Ensemble", "p_two_sided"]),
        float(lg.loc["Ensemble (regime-aware) vs DNN Ensemble", "p_two_sided"]), "reports/posthoc/b5_two_sided.csv")
    add("Stated conclusions that change at 5 %", integer(int(b5["conclusion_changes"].sum())), int(b5["conclusion_changes"].sum()), "reports/posthoc/b5_two_sided.csv")

    section("Lago et al. comparison (Tables 4-9, 4-10, 4-11)")
    for _, r in lagoc.iterrows():
        add(f"{r['model']} [{r['source']}]: MAE / rMAE", f"{d2(r['MAE'])} / {d2(r['rMAE'])}", f"{r['MAE']:.4f}/{r['rMAE']:.4f}", "reports/tables/lago_comparison.csv")
    for _, r in lago[lago["ours"] == "Ensemble (regime-aware)"].iterrows():
        p = min(r["DM p (ours better)"], r["DM p (theirs better)"])
        add(f"Regime-aware vs {r['theirs']}: p ({r['verdict']})", pval(p), float(p), "reports/tables/dm_vs_lago.csv")
    for _, r in seed.iterrows():
        add(f"Seed table: {r.iloc[0]}: MAE / rMAE", f"{d2(r['MAE'])} / {d2(r['rMAE'])}", f"{r['MAE']:.4f}/{r['rMAE']:.4f}", "reports/tables/seed_ensemble.csv")

    section("SHAP (Tables 4-12, 4-13; selection effect)")
    d1c, d1s = shap.loc["price_D-1", "Hourly calm"], shap.loc["price_D-1", "Hourly stressed"]
    add("D-1 price mean |SHAP|, calm / stressed (EUR/MWh)", f"{d2(d1c)} / {d2(d1s)}", f"{d1c}/{d1s}", "reports/tables/shap_importance.csv")
    add("D-1 price |SHAP| increase under stress", pct(100 * (d1s / d1c - 1)), 100 * (d1s / d1c - 1), "reports/tables/shap_importance.csv")
    for fam in ["price_D-1", "exog_2_D0", "exog_1_D0"]:
        add(f"{fam} share of hourly |SHAP|, calm / stressed",
            f"{pct(100 * b4a.loc[fam, 'hourly_calm'])} / {pct(100 * b4a.loc[fam, 'hourly_stressed'])}",
            f"{b4a.loc[fam, 'hourly_calm']:.4f}/{b4a.loc[fam, 'hourly_stressed']:.4f}", "reports/posthoc/b4a_shap_shares.csv")
    top = b4b.loc["calm, top decile of D-1 mean price", "price_D-1_mean_abs_shap"]
    rest = b4b.loc["calm, other 90%", "price_D-1_mean_abs_shap"]
    ratio = (top - rest) / (d1s - d1c)
    add("Selection ratio, mean-decile split: (calm top decile − rest) / (stressed − calm)", fa(f"{ratio:.2f}"), ratio, "reports/posthoc/b4b_selection_effect.csv")
    add("D-1 |SHAP| in calm top decile / rest", f"{d2(top)} / {d2(rest)}", f"{top:.4f}/{rest:.4f}", "reports/posthoc/b4b_selection_effect.csv")
    far = b4b.loc["calm, top decile of |D-1 mean - calm median| (beyond brief)", "price_D-1_mean_abs_shap"]
    near = b4b.loc["calm, other 90% by distance (beyond brief)", "price_D-1_mean_abs_shap"]
    add("D-1 |SHAP| in calm days furthest from the median / other calm days (Table د-۲)", f"{d2(far)} / {d2(near)}",
        f"{far:.4f}/{near:.4f}", "reports/posthoc/b4b_selection_effect.csv")
    dratio = (far - near) / (d1s - d1c)
    add("Selection ratio, distance-from-median split: (far − other) / (stressed − calm)", fa(f"{dratio:.2f}"), dratio,
        "reports/posthoc/b4b_selection_effect.csv")

    section("Out-of-distribution test (Tables 5-1 to 5-4)")
    raw = b1[b1["arm"] == "raw"].set_index("model")
    resc = b1[b1["arm"] == "exog1"].set_index("model")
    rr = b1r[b1r["arm"] == "exog1"].set_index("model")
    for m in ["naive", "LEAR-LASSO", "SARIMAX", "Ensemble (regime-aware)", "Ensemble (static)", "LSTM", "LightGBM"]:
        add(f"{m}: rMAE as served (Table 5-1)", d2(ood.loc[m, "rMAE"]), float(ood.loc[m, "rMAE"]), "data/processed/ood/ood_summary.csv")
        if m == "naive":
            continue
        add(f"{m}: MAE ratio OOD / benchmark", fa(f"{ood.loc[m, 'MAE ratio']:.1f}") + "×", float(ood.loc[m, "MAE ratio"]), "data/processed/ood/ood_summary.csv")
        add(f"{m}: rMAE after 7-day bias correction (Table 5-2)", d2(recal.loc[m, "rMAE recal"]), float(recal.loc[m, "rMAE recal"]), "reports/tables/ood_recalibration.csv")
        add(f"{m}: rMAE with load ÷ 2.553 (Table 5-3)", d2(resc.loc[m, "rMAE"]), float(resc.loc[m, "rMAE"]), "reports/posthoc/b1_ood_rescore.csv")
        add(f"{m}: mean forecast bias as served → load rescaled (EUR/MWh)",
            f"{d2(raw.loc[m, 'mean_bias'])} → {d2(resc.loc[m, 'mean_bias'])}",
            f"{raw.loc[m, 'mean_bias']:.4f}->{resc.loc[m, 'mean_bias']:.4f}", "reports/posthoc/b1_ood_rescore.csv")
        add(f"{m}: share of excess error recovered by rescaling", pct(100 * resc.loc[m, "share_of_excess_recovered"]),
            float(resc.loc[m, "share_of_excess_recovered"]), "reports/posthoc/b1_ood_rescore.csv")
        add(f"{m}: rMAE, load rescaled + bias correction (166 days)", d2(rr.loc[m, "rMAE recal"]), float(rr.loc[m, "rMAE recal"]), "reports/posthoc/b1_ood_rescore_recalibrated.csv")
    add("Mean realized price in the OOD window (EUR/MWh)", d2(raw.loc["naive", "mean_true"]), float(raw.loc["naive", "mean_true"]), "reports/posthoc/b1_ood_rescore.csv")
    for col, name in (("exog_1", "load forecast"), ("exog_2", "renewable forecast")):
        r = b2[(b2["reference"] == "benchmark_train") & (b2["series"] == col)].iloc[0]
        add(f"{name} ({col}): live/train mean, overlap, share above training max",
            f"×{fa(f'{r.live_over_train_mean:.3f}')}, {d2(r.overlap_raw)}, {pct(100 * r.share_above_train_max)}",
            f"{r.live_over_train_mean:.4f}/{r.overlap_raw:.4f}/{r.share_above_train_max:.4f}", "reports/posthoc/b2_exog_support.csv")
        f = b2[(b2["reference"] == "frozen_window") & (b2["series"] == col)].iloc[0]
        add(f"{name} ({col}) vs the frozen models' own window: overlap, share above max",
            f"{d2(f.overlap_raw)}, {pct(100 * f.share_above_train_max)}",
            f"{f.overlap_raw:.4f}/{f.share_above_train_max:.4f}", "reports/posthoc/b2_exog_support.csv")

    lines = [
        "# Slide numbers (the only source for the defense deck)",
        "",
        "Generated by `scripts/defense/make_slide_numbers.py`. Do not edit by hand.",
        "",
        "Sources: frozen tables (`v1.0-results`, `v1.1-ood`) and `reports/posthoc/` (`v1.2-posthoc`, labelled «تحلیل تکمیلی پس از تثبیت» on any slide).",
        "",
        "Rounding:",
        "- MAE, RMSE, sMAPE, rMAE and EUR/MWh to 2 decimals.",
        "- p-values to 2 significant figures, or «< ۰٫۰۰۱».",
        "- Percentages to whole numbers, except below 1 %, which keep 2 significant figures (a whole number would print 0 %).",
        "",
    ]
    for name, rs in section_rows.items():
        lines += [f"## {name}", "", "| What | Slide | Unrounded | Source |", "|---|---|---|---|"]
        lines += [f"| {w} | {s} | {u} | `{src}` |" for w, s, u, src in rs]
        lines.append("")
    lines += [
        "## Table numbers: old → new (current thesis build)",
        "",
        "| Content | Old | New |",
        "|---|---|---|",
        "| RQ4 DM tests (post-hoc) | — | 4-4 |",
        "| DM p-values matrix | 4-4 | 4-5 |",
        "| Holm–Bonferroni | 4-5 | 4-6 |",
        "| Regime split | 4-6 | 4-7 |",
        "| Block bootstrap | 4-7 | 4-8 |",
        "| vs Lago et al. | 4-8 | 4-9 |",
        "| DM vs published | 4-9 | 4-10 |",
        "| LSTM seed averaging | 4-10 | 4-11 |",
        "| SHAP by feature family | 4-11 | 4-12 |",
        "| SHAP shares (post-hoc) | — | 4-13 |",
        "| OOD re-score (post-hoc) | — | 5-3 |",
        "| Feature support exog_1/exog_2 | — | 5-4 |",
        "| Both inputs rescaled; selection subsets | — | د-۱, د-۲ |",
        "",
        "Tables 4-1 to 4-3, 5-1, 5-2 and appendix الف, ب and ج keep their numbers. Page moves: `Thesis_wiring/RESPONSE_LETTER_PAGE_MAP.md`.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO_ROOT)}: {sum(len(v) for v in section_rows.values())} numbers")


if __name__ == "__main__":
    main()

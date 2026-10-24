# Thesis outline

Farsi body, 100-page budget, mapped to the official Amirkabir template.
Full skeleton (docx) lives outside this repo; this file is the
machine-readable map so generated tables/figures/results land in the
right section.

When asked to "add this result/figure/table to the thesis" or similar,
use this file to identify the correct section number and expected page
budget — don't guess.

## فصل اول: مقدمه [7pp]
- 1-1 انگیزه و اهمیت موضوع [2pp]
- 1-2 بیان مسئله [1pp]
- 1-3 سؤالات پژوهش [1pp] — the 4 RQs
- 1-4 نوآوری‌ها و دستاوردهای پژوهش [1pp]
- 1-5 ساختار پایان‌نامه [1pp]
- 1-6 محدوده و مفروضات کلی پروژه [1pp]

## فصل دوم: مروری بر پیشینه پژوهش [17pp + ~5pp for 2-2]
Numbers below are as PRINTED. 2-2 was inserted 2026-10-23 (power-engineering
thread); every later section shifted by one. File names keep their old
numbers (sections/2-1b-power-system.tex prints as 2-2,
sections/2-2-statistical.tex as 2-3, ... sections/2-9-gap.tex as 2-10).
Apart from 2-2, maps to the 8 Zotero subcollections, ~2pp each:
2-1 reviews/bibliometric ·
2-2 سازوکار شکل‌گیری قیمت در سیستم قدرت — power-system price formation,
`\label{sec:power-system}` [~5pp] ·
2-3 classical/statistical · 2-4 classical ML ·
2-5 deep learning · 2-6 hybrid/attention · 2-7 explainability ·
2-8 applied/market-specific (incl. Iran) · 2-9 long-term/probabilistic ·
2-10 gap & positioning [2pp]

## فصل سوم: روش تحقیق [37pp] — code-heavy chapter
- 3-1 مقدمه [1pp]
- 3-2 فرضیات بنیادی پژوهش [3pp] — the 6 formal assumptions
- 3-3 داده‌ها و بازار مورد مطالعه [8pp]
  - 3-3-1 بنچمارک EPEX-DE [3pp] — BenchmarkLoader output, verify_dataset.py report
  - 3-3-2 داده زنده Energy-Charts [2pp] — EnergyChartsLoader, attribution line
  - 3-3-3 تحلیل اکتشافی داده [3pp] — EDA notebook findings (week 2)
- 3-4 مهندسی ویژگی [7pp] — src/features/ pipeline, leakage tests
- 3-5 چارچوب اعتبارسنجی و معیارهای ارزیابی [4pp] — src/evaluation/
- 3-6 مدل‌های پایه [4pp] — naive, SARIMAX, LEAR-LASSO (week 4)
- 3-7 مدل‌های یادگیری ماشین و یادگیری عمیق [7pp]
  - 3-7-1 LightGBM [3pp] (week 5)
  - 3-7-2 LSTM [4pp] (week 6)
- 3-8 مدل ترکیبی [3pp] — ensemble (week 7); static ensemble first, then
  regime-aware ensemble weighting (calm/stressed weight sets switched on the
  **62.6989 EUR/MWh** stress threshold = train mean + 1.5*std). Week-5
  checkpoint favoured Plan B, so this arm was built.
  NOTE: the earlier 84.04 (3-sigma) threshold and the 'spike' label were
  SUPERSEDED on 2026-08-04 — 84.04 left only 3 stressed validation days.
  Never write 84.04 or 'spike' into the thesis; see logs/decisions.md
  2026-08-04.

## فصل چهارم: نتایج و تحلیل [29pp] — results-heavy chapter
- 4-1 مقدمه [1pp]
- 4-2 نتایج پیش‌بینی ساعتی [6pp] — canonical results table, hourly target
- 4-3 نتایج پیش‌بینی روزانه [5pp] — daily target
- 4-4 مقایسه روش مستقیم و تجمیعی [2pp] — direct vs. aggregated daily (RQ4)
- 4-5 آزمون دیبولد-ماریانو [3pp] — significance tests. Split into two
  subsections; the 3pp budget is unchanged (chapter 4 stays fixed at 29pp).
  - 4-5-1 — pairwise DM among our own models, HAC-corrected.
    Table reports/tables/dm_tests.tex, plus dm_regime_split.tex for the
    regime-aware vs static comparison. Never quote the uncorrected
    epftoolbox p-values, and never claim 1% significance.
  - 4-5-2 — formal comparison against Lago et al. (2021) and the
    seed-ensemble extension. Tables reports/tables/lago_comparison.tex and
    dm_vs_lago.tex (added 2026-08-07), plus seed_ensemble.tex (added
    2026-08-20) as a clearly labelled SUPPLEMENTARY result outside
    v1.0-results. The headline numbers in 4-2/4-3, the SHAP section 4-6 and
    the OOD addendum all remain on the frozen seed-42 LSTM — say so
    explicitly here so the two sets of numbers are never read as one.
    These tables previously had no home in this outline.
- 4-6 تحلیل تفسیرپذیری SHAP [8pp] — DONE 2026-08-05. calm-vs-stressed and
  hourly-vs-daily. Figures 10–15 in reports/figures/, table
  reports/tables/shap_importance.tex
- 4-7 پاسخ به سؤالات پژوهش [4pp] — explicit answers to the 4 RQs
- 4-8 آزمون حذفی سازوکارهای فیزیکی شکل‌گیری قیمت — added 2026-10-23
  (power-engineering thread). sections/4-8-physical-ablation.tex,
  \label{sec:physical-ablation}. v1.2-physical-features study, separate from
  v1.0-results: LEAR-LASSO (LassoLarsIC, AIC), 80 days 2017-10-13..2017-12-31.
  Tables tables/physical_ablation.tex, physical_ablation_pairwise.tex; figure
  18_physical_regime_heatmap; numbers only via tables/physical_numbers.tex
  macros. Details in appendix ه (\label{app:physical}). The top-5%-price
  regime is «دُم بالای قیمت», never 'spike', and is not the stressed regime.
- 4-9 بازآموزی و پیش‌بینی زنده با داده ENTSO-E (نسخه ۲) — PLANNED, not
  drafted; see thesis/drafts/v2-integration-outline.md
  (sections/4-9-v2-live.tex).

## فصل پنجم: جمع‌بندی، بحث و پیشنهادات [10pp]
- 5-1 جمع‌بندی نتایج [2pp]
- 5-2 محدودیت‌ها [2pp] — incl. benchmark-era vs. live-data regime shift;
  candidate subsection (page budget unchanged, folded into existing 2pp):
  OOD stress test — frozen benchmark-era models evaluated on live 2026
  Energy-Charts data, per logs/decisions.md 2026-07-11 gameplan decision.
  If results warrant more space, move to a new 4-x subsection in chapter
  4 instead — page budget for that chapter is fixed at 29pp regardless.
- 5-3 ابزار EnergyMarket-PriceCast [2pp] — week 11 tool, live screenshot
- 5-4 پیشنهادات برای تحقیقات آینده [2pp]
- 5-5 نتیجه‌گیری نهایی [2pp]

Total: 7+17+37+29+10 = 100pp

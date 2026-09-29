# Final thesis handoff: rendered PDF as of 2026-09-29 (supervisor revision, round 2 + Figure 5-1 + item 7 + Persian digits)

**Document:** «پیش‌بینی قیمت روزانه و ساعتی انرژی الکتریکی در بازار برق با استفاده از رویکردهای یادگیری ماشین»
MSc, Electrical Engineering (power systems), Amirkabir University of Technology.
Author: محمد عظیم‌پور چرندابی. Supervisors: دکتر سید حسین حسینیان، دکتر بهروز وحیدی. Advisor: دکتر محمدحسن نظری.
Date on the title page: شهریور ۱۴۰۵.

| | |
|---|---|
| Final PDF | `Thesis_wiring/final/thesis-final-fadigits.pdf` (134 PDF pages; body printed 1–105; every number in Persian digits) |
| Previous deliveries | `thesis-final-item7.pdf` (133 pages, body 1–104) and `thesis-final-round2.pdf` (131 pages, body 1–103), removed 2026-09-29; recover with `git show 6c735c3:Thesis_wiring/final/<name>` |
| Earlier delivery | `thesis-final-copyedit.pdf` (136 pages, body 1–105), removed 2026-09-27; recover with `git show 1bce69b:Thesis_wiring/final/thesis-final-copyedit.pdf` |
| Built from | `thesis/latex/Latex template 2018/AUTthesis.tex`, the only source tree |
| Git | branch `revision/fa-digits` (from `revision/item7-sensitivity` ← `revision/round2-2026-09` ← `copyedit/farsi-2026-09`), committed locally, **never pushed** (repo is public) |
| Build status | two clean builds from a wiped tree give identical text: 0 errors, 0 undefined refs/citations, 0 reruns, 8 missing characters, 1 overfull |

Everything below was read from the final build (`.toc`, `.lof`, `.lot`, `.bbl`, the PDF itself) and from the frozen results tables. Nothing is quoted from memory.

---

## 1. PDF page map

| PDF page | Printed | Content |
|---|---|---|
| 1 | 1 | Farsi cover / title page |
| 2 | 2 | «بسم‌الله» page |
| 3 | 3 | «صورت‌جلسه دفاع»: heading only, the page is reserved for the signed form (item 3) |
| 4 | 4 | «تعهدنامه اصالت اثر» (originality declaration) |
| 5 | 5 | «تقدیم» (dedication) |
| 6 | 6 | «تقدیر و تشکر» (acknowledgements) |
| 7 | a | «چکیده» + «واژه‌های کلیدی», one page |
| 8–9 | b–c | Table of contents |
| 10 | d | List of figures |
| 11–12 | e–f | List of tables |
| 13 | g | List of symbols |
| 14–118 | 1–105 | **Body, chapters 1–5** |
| 119–124 | 106–111 | Bibliography (42 references) |
| 125–128 | 112–115 | Appendix: الف Optuna hyperparameters, ب software environment, ج LEAR-LASSO scaling sensitivity (pp.114–115) |
| 129–130 | 116–117 | Persian→English glossary |
| 131–132 | 118–119 | English→Persian glossary |
| 133 | 120 | English Abstract + Key Words, one page |
| 134 | 121 | English title page |

Front matter is 13 PDF pages. The body is 105 pages: 103 after round 2, one more from the item-7 sensitivity paragraph in 3-6, and one more when the numbers switched to Persian digits (chapter 5 grew by a line, so «جمع‌بندی نهایی» now opens p.105). The appendix grew by two pages (appendix ج).

## 2. Body structure (printed page numbers)

| # | Chapter / section | Page | Pages (outline budget) |
|---|---|---|---|
| **1** | **مقدمه** | 1 | 9 (7) |
| 1-1 | انگیزه و اهمیت موضوع | 2 | |
| 1-2 | بیان مسئله | 3 | |
| 1-3 | سؤالات پژوهش | 4 | |
| 1-4 | نوآوری‌ها و دستاوردهای پژوهش | 5 | |
| 1-5 | ساختار پایان‌نامه | 7 | |
| 1-6 | محدوده و مفروضات کلی پروژه | 8 | |
| **2** | **مروری بر پیشینه پژوهش** | 10 | 13 (17) |
| 2-1 | مرورهای نظام‌مند و مطالعات کتاب‌سنجی | 11 | |
| 2-2 | روش‌های آماری کلاسیک | 12 | |
| 2-3 | یادگیری ماشین کلاسیک | 14 | |
| 2-4 | یادگیری عمیق | 15 | |
| 2-5 | مدل‌های ترکیبی و مکانیزم توجه | 17 | |
| 2-6 | تفسیرپذیری و هوش مصنوعی توضیح‌پذیر | 18 | |
| 2-7 | مطالعات کاربردی و بازارهای خاص | 19 | |
| 2-8 | پیش‌بینی بلندمدت و احتمالاتی | 19 | |
| 2-9 | شکاف پژوهشی و جایگاه کار حاضر | 20 | |
| **3** | **روش تحقیق** | 23 | 40 (37) |
| 3-1 | مقدمه | 24 | |
| 3-2 | فرضیات بنیادی پژوهش (the six formal assumptions) | 24 | |
| 3-3 | داده‌ها و بازار مورد مطالعه: 3-3-1 EPEX-DE benchmark (28), 3-3-2 Energy-Charts live data (30), 3-3-3 EDA (32) | 28 | |
| 3-4 | مهندسی ویژگی | 38 | |
| 3-5 | چارچوب اعتبارسنجی و معیارهای ارزیابی | 42 | |
| 3-6 | مدل‌های پایه (naive, SARIMAX, LEAR-LASSO incl. the scaling description and the item-7 sensitivity paragraph, p.50) | 47 | |
| 3-7 | مدل‌های یادگیری ماشین و یادگیری عمیق: 3-7-1 LightGBM (52), 3-7-2 LSTM (54) | 51 | |
| 3-8 | مدل ترکیبی (static + regime-aware) | 57 | |
| **4** | **نتایج و تحلیل** | 63 | 29 (29) |
| 4-1 | مقدمه | 64 | |
| 4-2 | نتایج پیش‌بینی ساعتی | 65 | |
| 4-3 | نتایج پیش‌بینی روزانه | 67 | |
| 4-4 | مقایسه روش مستقیم و تجمیعی | 70 | |
| 4-5 | آزمون دیبولد-ماریانو: 4-5-1 own models (72), 4-5-2 vs. published results (76) | 72 | |
| 4-6 | تحلیل تفسیرپذیری SHAP بر مدل درختی LightGBM | 79 | |
| 4-7 | پاسخ به سؤالات پژوهش | 88 | |
| **5** | **جمع‌بندی، بحث و پیشنهادها** | 92 | 14 (10) |
| 5-1 | جمع‌بندی نتایج | 93 | |
| 5-2 | محدودیت‌ها (incl. the OOD / covariate-shift diagnosis) | 95 | |
| 5-3 | ابزار EnergyMarket-PriceCast | 98 | |
| 5-4 | پیشنهادها برای تحقیقات آینده | 101 | |
| 5-5 | نتیجه‌گیری نهایی | 103 | |
| | **Body total** | | **105 (100)** |

## 3. Figures (18) and tables (20)

**Figures.** 2-1 literature map (TikZ, p.21) · 3-1 to 3-10 EDA: distribution, hourly/weekly/annual profiles, volatility clustering, ACF/PACF, exogenous and rolling correlation, structural breaks, daily baseload (pp.33–37) · 4-1 to 4-6 SHAP: global importance, beeswarm, hour profile, calm vs stressed, hourly vs daily, single-day waterfall (pp.82–87; all six redrawn with Persian labels, item 11) · 5-1 PriceCast tool, Persian view (p.100, alone on a float page; see below).
Image files: `reports/figures/01…15_*.png` and `16_pricecast_screenshot.pdf`, via `\graphicspath`. Figure 2-1 is TikZ in `sections/2-9-gap.tex`. Figures 4-1 to 4-6 are regenerated by `python scripts/run_shap.py --figures-only` from the cached SHAP values; nothing is recomputed.

**Figure 5-1 (recaptured 2026-09-26).** The supervisor asked for a vector or ≥300 DPI capture with the Persian warning text in a standard, fully legible font, and every string in the view in Persian. What was done:
- The app (`app/pricecast.py`) keeps all UI strings in one `STRINGS` dictionary (`en`/`fa`). `?lang=fa` selects Persian; English stays the default for the public repo.
- The Persian view embeds Vazirmatn (SIL OFL, `app/assets/fonts/`), follows the thesis numeral convention (integers in Persian digits, decimals Latin), isolates Latin tokens (DE-LU, rMAE, MAE) and runs right to left. The chart's hour axis still runs left to right.
- The warning now gives rMAE 1.8281 (read from `data/processed/ood/ood_summary.csv`, as in Table 5-1) and names the load-definition covariate shift. The old "2.8x … regime shift" sentence and the "(0.81)" figure are gone, from the English view as well.
- Captured by `python scripts/capture_pricecast.py` (Playwright driving the installed Chrome, app on port 8599) as a **vector PDF**, pdfcropped to 640×755 pt with Vazirmatn embedded. A 3000×3198 px PNG check copy is in `reports/figures/_review/16_pricecast_fa.png`. The old PNG is in git history only.
- In LaTeX the figure is `[p]` with `width=\textwidth,height=0.80\textheight,keepaspectratio`. The caption and `\label` are unchanged; every clause still matches the view.
- The worst-hour value shown is the app's 233.37. The brief's "235.37" was a typo.

**Tables.** 2-1 methodological comparison with key studies (p.22) · 3-1 fitted ensemble weights (p.61) · 4-1 hourly accuracy (p.65) · 4-2 daily accuracy (p.68) · 4-3 direct vs aggregated (p.70) · 4-4 DM p-values, HAC (p.73) · 4-5 Holm–Bonferroni (p.73) · 4-6 regime split (p.75) · 4-7 block-bootstrap sensitivity (p.76) · 4-8 vs Lago et al. variants (p.77) · 4-9 DM vs published variants (p.77) · 4-10 LSTM seed averaging, supplementary (p.79) · 4-11 SHAP by feature family (p.81) · 5-1 OOD on 173 live days (p.95) · 5-2 rolling bias correction (p.96) · appendix الف-۱, الف-۲ (LightGBM and LSTM hyperparameters) (pp.112–113), ب-۱ (software versions) (p.113), ج-۱ scaling sensitivity metrics and ج-۲ scaling sensitivity DM tests (p.114).

**Numbers (2026-09-29, author's decision).** Every number in the Persian text is in Persian digits, decimals as ۳٫۸۹۸۸ and thousands as ۵۲٬۴۱۶, via `\fnum{}` in `commands.tex` (Persian Modern, the thesis's digit font, set left-to-right so the digits cannot reorder). Scientific notation is written in math (۷٫۰۴ × ۱۰⁻⁸). Latin stays only for names and code: software versions, D-1, exog\_1, L1, CO2, sha256, LEAR 1092, DNN 4, CC BY 4.0. Rule: `Thesis_wiring/NUMERAL_CONVENTION.txt` (amended 2026-09-29); converter `tools/fa_digits.py`. Numbers inside figure images (tick labels, Figure 5-1 metric values) are unchanged.

**Appendix ج (item 7, 2026-09-29).** Supervisor item 7 asked for a Z-score on all 247 columns with coefficients returned to physical scale. The thesis keeps the Invariant transform and reports a Z-score sensitivity run instead: LEAR-LASSO-Z on the same 728 origins, 1092-day windows, features, λ rule and seed, with `max_iter` 50000 and `tol` 1e-3 (3 of 17,472 Lasso fits still not converged; canonical LEAR: 0). Z-score is worse on all four metrics; HAC DM favouring Invariant p 0.0276 overall, 0.0025 on the 77 stressed days, 0.1382 on the 651 calm days (not significant). Tables ج-۱/ج-۲ are generated by `scripts/make_sensitivity_tables.py` from `reports/sensitivity/final_metrics.csv` and `final_dm.csv`; that script also asserts every factual clause of the appendix and 3-6 text. No physical-scale coefficient table is printed (its top ten are all weekday dummies, a unit artefact). Full record: `reports/sensitivity/REPORT_lear_zscore.md`.

## 4. Headline results as printed

Every value is in `reports/tables/results_canonical.csv` or the DM tables, frozen under `v1.0-results`. Hourly horizon, test set 2016-01-04 to 2017-12-31 (728 origins), EUR/MWh:

| Model | MAE | RMSE | sMAPE | rMAE |
|---|---|---|---|---|
| naive | 7.7501 | 13.2573 | 28.5954 | 0.8491 |
| SARIMAX | 4.3507 | 7.1166 | 18.0349 | 0.4767 |
| LEAR-LASSO | 3.8988 | **6.4750** | 16.6572 | 0.4272 |
| LightGBM | 3.9678 | 7.5024 | 15.7218 | 0.4347 |
| LSTM | 3.8734 | 7.0198 | 15.5994 | 0.4244 |
| Ensemble (static) | 3.5742 | 6.6097 | 14.6710 | 0.3916 |
| Ensemble (regime-aware) | **3.5569** | 6.5575 | **14.6439** | **0.3897** |

The claims the abstract makes, all present in both abstracts:
- Regime-aware beats static only on the 77 stressed days (p = 0.0063); on the 651 calm days there is no advantage (p = 0.8465).
- LEAR-LASSO has the best RMSE of all seven configurations.
- LSTM and LEAR-LASSO are statistically indistinguishable (p = 0.4036).
- The thesis ties two of the reference variants and loses to Lago et al.'s DNN ensemble (p = 0.0127).
- SHAP: the previous day's price share rises sharply under stress and becomes the largest contributor there. Overall, the renewable-generation forecast is the largest (Table 4-11), so the round-2 abstracts no longer say the previous-day price "dominates" without qualification.
- OOD: every model falls behind a naive weekly baseline (rMAE > 1). The dominant measurable cause is a covariate shift from a load-definition mismatch in the serving data (control-area vs national load, a factor of 2.553), not structural change in EPEX.

Stress threshold: 62.6989 EUR/MWh (μ + 1.5σ, `configs/evaluation.yaml`). The superseded 84.04 does not appear as a switch anywhere.

## 5. Bibliography (42 entries, numbered by first citation in the body text)

[1] Weron 2014 IJF · [2] O'Connor 2025 Energies · [3] Chai 2024 RIBF · [4] Jędrzejewski 2022 IEEE PEM · [5] Aggarwal 2009 IJEPES · [6] Lago 2021 Applied Energy · [7] Poggi 2023 AppliedMath · [8] Nowotarski & Weron 2018 RSER · [9] Zema 2022 Energies · [10] Nogales 2002 IEEE TPWRS · [11] Conejo 2005 IEEE TPWRS · [12] Halužan 2020 Applied Energy · [13] Ziel 2016 IEEE TPWRS · [14] Uniejewski 2016 Energies · [15] Castelli 2020 Algorithms · [16] Yousaf 2021 Sustainability · [17] Lago 2018 Applied Energy · [18] Albahli 2020 IEEE Access · [19] Ugurlu 2018 Energies · [20] Zhang 2018 APPEEC *(conf.)* · [21] Miletić 2022 *(conf.)* · [22] Naz 2019 Energies · [23] Heidarpanah 2023 Energy · [24] Yu, Bunn et al. 2026 *(arXiv)* · [25] Llorente & Portela 2024 *(arXiv)* · [26] Alkawaz 2022 IEEE Access · [27] Yang 2022 Energy · [28] Moradzadeh 2025 TPEC *(conf.)* · [29] Zhang 2020 IEEE Access · [30] Ghimire 2024 Applied Energy · [31] Pourdaryaei 2024 ESWA · [32] Mubarak 2024 IJEPES · [33] Kuo 2018 Sustainability · [34] Jiang 2023 Energy Economics · [35] Ghelasi & Ziel 2025 RSER · [36] Trebbien 2023 *(MSc thesis)* · [37] Lucas 2020 Energies · [38] Nitsch 2024 Energy Reports · [39] Ziel & Steinert 2018 RSER · [40] Yousefi 2019 ISGT-Asia *(conf.)* · [41] Ziel & Weron 2018 Energy Economics · [42] Lundberg & Lee 2017 NeurIPS *(canonical SHAP paper)*

All seven conference papers the supervisor named (Eurocon, ICARCV, SMAGRIMET, NAPS, IPRECON, iCORE, AEEES) are gone. Still present: four conference papers the supervisor did not list, plus NeurIPS, two arXiv preprints and one MSc thesis (all marked above).

## 6. What was done since the supervisor's revision (commits, oldest first)

| Commit | What |
|---|---|
| `9a8f0d0` | Examiner correction pass, 16 items: LSTM equations, ∇ notation, abstract rewrite, appendix replacing the Maple template, SHAP LightGBM-only, Transformer paragraph, literature-map figure, stationarity reframed as local, and more |
| `f164cba`, `b28046c` | Figure 5-1 recaptured; Eurocon and ICARCV references retired; register pass |
| `66a20d0` | Farsi copy-edit bundle, 39 files (verifier PASS) |
| `fc1589a` | Last five conference refs retired on the supervisor's and author's order; copy-edit merged into 2-1/2-3/2-5/2-7 |
| `2a282a0` | AUT template writing rules: 11 lead-in paragraphs, 7 abbreviation footnotes, «پیشنهادها», glossary order |
| `9280abd` | Superseded copies removed from `Thesis_wiring/` |
| `d4a4031` | Caption citation no longer renumbers the bibliography; full-tree verification |
| `35f9977` | English-abstract header and appendix table numbering fixed |

**Round 2 (branch `revision/round2-2026-09`, brief items 3, 5, 7, 11, 16):**

| Commit | What |
|---|---|
| `37fda8a` | Item 3: template guidance and the self-made form table removed; the page keeps only the «صورت‌جلسه دفاع» heading, for the signed form |
| `71f4787` | Item 7: LASSO scaling described as implemented (median/MAD then arcsinh on 240 of 247 columns and the target, refit per window, dummies unscaled, AIC per hour) |
| `d5d2cb3` | Item 11: SHAP figures 4-1 to 4-6 redrawn with Persian engineering labels; raw identifiers removed from 4-6/4-7 and the Table 4-11 caption |
| `9d694fb` `2882dce` `44e92ae` `f301a32` `8cd6428` | Item 16: conventions (به‌کار, خارج از توزیع (OOD), بونفرونی, no written ezafe after silent ه) and formal register, chapters 1–5 |
| `ee55340` | Item 16: front matter, glossaries, list of symbols, captions |
| `d1252f1` | Item 5: both abstracts rewritten with the same eight facts in the same order; one page each |
| `2d437d7` | Item 16: link colour spilling from a line-broken `\cref` in 5-2 fixed |
| `1bce69b` | Handoff, decisions log and delivered PDF |
| `efb1feb` | Figure 5-1: Persian UI, vector recapture, autofit on its own page |
| `23b9f45`, `c8cd4cd` | Handoff for Figure 5-1; superseded copy-edit PDF removed |

**Item 7 sensitivity analysis (branch `revision/item7-sensitivity`):**

| Commit | What |
|---|---|
| `6f1bd5f`, `f058385` (branch `analysis/lear-zscore-sensitivity`) | Z-score sensitivity runs, report only; convergence follow-up (`max_iter` 50000, then `tol` 1e-3) |
| `e78c465` | Analysis files brought over as new files only; table generator; baselines (`logs/item7_checksums_before.txt`, `logs/item7_numbers_before.json`) |
| `5796d99` | Appendix ج, the 3-6 sensitivity paragraph, four glossary terms, delivered PDF `thesis-final-item7.pdf` |
| `6a016f3` | Item-7 handoff and decisions log |

**Persian digits (branch `revision/fa-digits`):**

| Commit | What |
|---|---|
| `2a46848` | All numbers in the Persian text in Persian digits via `\fnum`; 632 rewrites in 24 files by `tools/fa_digits.py`, no value changed; `\enlargethispage` removed from 5-5; delivered PDF `thesis-final-fadigits.pdf` |

The reasoning for each is in `logs/decisions.md` (entries 2026-09-20 to 2026-09-29).
Every round-2 commit was checked by `tools/number_guard.py` against `logs/round2_numbers_before.json`. The only differences are the ones listed, with reasons, in `logs/round2_allow.json`: the removed form table, digits inside removed raw identifiers, the corrected SHAP window date, and the abstract numbers.

**Supervisor checklist status.** Everything is done. LASSO scaling is described as the code does it (asinh "Invariant" transform on 240 of 247 columns), not as Z-score on all 247. Item 7 is answered by appendix ج: the Z-score alternative was run and is significantly worse (overall DM p 0.0276), so the Invariant transform is kept. Item-7 number guard: `logs/item7_allow.json`.

## 7. Verification (two clean builds after the Persian-digit switch, 2026-09-29)

- 60 source files resolve; 42/42 section files included; 19/19 images on disk (Figure 5-1 is now a PDF).
- 42 cited keys, all in `references.bib`, all 42 rendered, same order as before (appendix ج adds a citation of the existing [۶], Lago 2021). Three new labels (`app:sensitivity`, `tab:app-sens-metrics`, `tab:app-sens-dm`); none undefined or duplicated.
- Log: 0 errors, 0 undefined, 0 rerun requests, 8 missing characters (the documented multicol probe baseline), 1 overfull hbox.
- Reproducible: two clean builds from a wiped tree are text-identical, and identical to the delivered PDF.
- `pytest`: 487 passed, 1 failed. The failure is `test_the_repo_ledger_is_blocking_today`, a stale historical assertion about the page ledger on 2026-08-27, not a thesis defect. It already failed before round 2. After the Figure 5-1 change, `tests/test_app.py` and `tests/test_no_network_in_features.py`: 37 passed.
- Item 7: sha256 of all 42 files in `reports/tables` and `reports/figures` identical before and after; number guard shows only the new text and tables; fa_lint reports 0 issues in the inserted Persian text; no en or em dash in it.
- Persian digits: number guard against `logs/fadigits_numbers_before.json` reports no value change (the scientific-notation form changes are listed in `logs/fadigits_allow.json`); a scan of the rendered Persian pages finds Latin digits only in identifiers and software versions; frozen checksums unchanged; pytest 487 passed, 1 known stale failure.

## 8. Known issues in the rendered PDF (not fixed)

1. **Page budget:** the body is 105 pages against the outline's 100 (chapter 1 +2, chapter 2 −4, chapter 3 +3, chapter 4 ±0, chapter 5 +4).
2. The smallest text inside Figure 5-1 (the notes under the metric cards) prints at about 7 pt: legible at 100%, but the first thing to enlarge if more is wanted.
3. The defense-form page (PDF 3) is a heading only. The signed form must be scanned and inserted there; no scan exists in the repo (`defense/` is empty).

*Closed on 2026-09-29:* supervisor item 7 (appendix ج). *Closed in round 2:* Figure 5-1 is vector, with all-Persian labels (2026-09-26). Both abstracts fit on one page (the Farsi and English keywords used to spill onto a second page). Appendix numbering and the English-abstract header were fixed on 2026-09-24.

## 9. Open decisions for the author

1. Short paragraphs: the brief's rule (merge only when it continues the same idea) was applied in the register pass. A line-length estimate still counts about 230 paragraphs under 3 lines; the rest were left on purpose.
2. Whether to replace the four remaining conference citations ([20], [21], [28], [40]).
3. Confirm «شهریور ۱۴۰۵» is the date wanted on the title page and forms.
4. Read the round-2 register rewrites, especially the new 5-2/5-5 framing of the OOD result: the covariate shift from the control-area vs national load mismatch in the serving pipeline, with the benchmark results unaffected.

*Decided in round 2 (removed from this list):* «به‌کار»; «خارج از توزیع (OOD)»; «بونفرونی»; no written ezafe after a silent ه; the 1-4 item 4 wording («تغییر توزیع داده»); the SHAP window (4-6/4-7 corrected to "before the first test day", which matches `models/interpretation/metadata.json`).

## 10. How to rebuild

From `thesis/latex/Latex template 2018/`:

```
xelatex -interaction=nonstopmode AUTthesis
bibtex AUTthesis
xelatex -interaction=nonstopmode AUTthesis
xelatex -interaction=nonstopmode AUTthesis
```

(MiKTeX: `C:/Program Files/MiKTeX/miktex/bin/x64/`.) Fonts: B Nazanin, Times New Roman, Persian Modern. Figures load from `reports/figures/` via `\graphicspath`. To redo Figure 5-1: `streamlit run app/pricecast.py --server.port 8599`, then `python scripts/capture_pricecast.py`.

Rules that must hold on any further edit (see `.claude/skills/thesis-fa-latex`):
- Numbers are Persian digits: decimals, signs and thousands in `\fnum{}`, scientific notation in math, integers typed as Persian digits; `\lr{}` only for Latin identifiers and versions (`Thesis_wiring/NUMERAL_CONVENTION.txt`, amended 2026-09-29).
- Never retype a number; read it from the frozen tables.
- Every caption that contains `\cite` needs a cite-free short caption.
- After editing, compare the "Missing character" count against 8, and rebuild from a wiped tree before delivering.

## 11. What is left in `Thesis_wiring/`

`final/thesis-final-fadigits.pdf` (this PDF, the only PDF left) · `supervisor revision.docx` · `claude_code_handoff_edit_bundle.zip` (applied) · `CLAUDE_CODE_THESIS_CORRECTIONS.md`, `CLAUDE_CODE_HANDOFF_ch3-5.md`, `FRONT_BACK_MATTER_PROMPT.md` (executed briefs) · `NUMERAL_CONVENTION.txt` (still in force) · this file.
Removed copies are recoverable from git history (`9280abd^`) or the Windows Recycle Bin.

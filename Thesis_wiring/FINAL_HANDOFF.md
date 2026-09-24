# Final thesis handoff: rendered PDF as of 2026-09-24

**Document:** «پیش‌بینی قیمت روزانه و ساعتی انرژی الکتریکی در بازار برق با استفاده از رویکردهای یادگیری ماشین»
MSc, Electrical Engineering (power systems), Amirkabir University of Technology.
Author: محمد عظیم‌پور چرندابی. Supervisors: دکتر سید حسین حسینیان، دکتر بهروز وحیدی. Advisor: دکتر محمدحسن نظری.
Date on the title page: شهریور ۱۴۰۵.

| | |
|---|---|
| Final PDF | `Thesis_wiring/final/thesis-final-copyedit.pdf` (136 PDF pages; body printed 1–105) |
| Built from | `thesis/latex/Latex template 2018/AUTthesis.tex`, the only source tree |
| Git | branch `copyedit/farsi-2026-09` (see `git log` for the head), committed locally, **never pushed** (repo is public) |
| Build status | clean rebuild: 0 errors, 0 undefined refs/citations; two clean builds and one incremental build give identical text |

Everything below was read from the final build (`.toc`, `.lof`, `.lot`, `.bbl`, the PDF itself) and from the frozen results tables. Nothing is quoted from memory.

---

## 1. PDF page map

| PDF page | Printed | Content |
|---|---|---|
| 1 | 1 | Farsi cover / title page |
| 2 | 2 | «بسم‌الله» page |
| 3–4 | 3–4 | Defense-committee approval form |
| 5 | 5 | «تعهدنامه اصالت اثر» (originality declaration) |
| 6 | 6 | «تقدیم» (dedication) |
| 7 | 7 | «تقدیر و تشکر» (acknowledgements) |
| 8–9 | 8, a | «چکیده» + «واژه‌های کلیدی» (spills onto a second page, see §8) |
| 10–11 | b–c | Table of contents |
| 12 | d | List of figures |
| 13–14 | e–f | List of tables |
| 15 | g | List of symbols |
| 16–120 | 1–105 | **Body, chapters 1–5** |
| 121–126 | 106–111 | Bibliography (42 references) |
| 127–129 | 112–114 | Appendix (Optuna hyperparameters, software environment) |
| 130–131 | 115–116 | Persian→English glossary |
| 132–133 | 117–118 | English→Persian glossary |
| 134–135 | 119–120 | English Abstract + Key Words (spills, see §8) |
| 136 | 121 | English title page |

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
| 3-2 | فرضیات بنیادی پژوهش (the six formal assumptions) | 25 | |
| 3-3 | داده‌ها و بازار مورد مطالعه: 3-3-1 EPEX-DE benchmark (28), 3-3-2 Energy-Charts live data (30), 3-3-3 EDA (32) | 28 | |
| 3-4 | مهندسی ویژگی | 38 | |
| 3-5 | چارچوب اعتبارسنجی و معیارهای ارزیابی | 42 | |
| 3-6 | مدل‌های پایه (naive, SARIMAX, LEAR-LASSO) | 48 | |
| 3-7 | مدل‌های یادگیری ماشین و یادگیری عمیق: 3-7-1 LightGBM (52), 3-7-2 LSTM (55) | 51 | |
| 3-8 | مدل ترکیبی (static + regime-aware) | 58 | |
| **4** | **نتایج و تحلیل** | 63 | 29 (29) |
| 4-1 | مقدمه | 64 | |
| 4-2 | نتایج پیش‌بینی ساعتی | 65 | |
| 4-3 | نتایج پیش‌بینی روزانه | 67 | |
| 4-4 | مقایسه روش مستقیم و تجمیعی | 69 | |
| 4-5 | آزمون دیبولد-ماریانو: 4-5-1 own models (72), 4-5-2 vs. published results (76) | 71 | |
| 4-6 | تحلیل تفسیرپذیری SHAP بر مدل درختی LightGBM | 79 | |
| 4-7 | پاسخ به سؤالات پژوهش | 87 | |
| **5** | **جمع‌بندی، بحث و پیشنهادها** | 92 | 14 (10) |
| 5-1 | جمع‌بندی نتایج | 93 | |
| 5-2 | محدودیت‌ها (incl. the OOD / covariate-shift diagnosis) | 95 | |
| 5-3 | ابزار EnergyMarket-PriceCast | 99 | |
| 5-4 | پیشنهادها برای تحقیقات آینده | 101 | |
| 5-5 | نتیجه‌گیری نهایی | 103 | |
| | **Body total** | | **105 (100)** |

## 3. Figures (18) and tables (18)

**Figures.** 2-1 literature map (TikZ, p.21) · 3-1 to 3-10 EDA: distribution, hourly/weekly/annual profiles, volatility clustering, ACF/PACF, exogenous and rolling correlation, structural breaks, daily baseload (pp.33–37) · 4-1 to 4-6 SHAP: global importance, beeswarm, hour profile, calm vs stressed, hourly vs daily, single-day waterfall (pp.82–86) · 5-1 PriceCast screenshot (p.100).
Image files: `reports/figures/01…16_*.png`, via `\graphicspath`. Figure 2-1 is TikZ in `sections/2-9-gap.tex`.

**Tables.** 2-1 methodological comparison with key studies (p.22) · 3-1 fitted ensemble weights (p.61) · 4-1 hourly accuracy (p.65) · 4-2 daily accuracy (p.68) · 4-3 direct vs aggregated (p.70) · 4-4 DM p-values, HAC (p.73) · 4-5 Holm–Bonferroni (p.73) · 4-6 regime split (p.75) · 4-7 block-bootstrap sensitivity (p.76) · 4-8 vs Lago et al. variants (p.77) · 4-9 DM vs published variants (p.77) · 4-10 LSTM seed averaging, supplementary (p.79) · 4-11 SHAP by feature family (p.81) · 5-1 OOD on 173 live days (p.95) · 5-2 rolling bias correction (p.96) · appendix الف-۱, الف-۲ (LightGBM and LSTM hyperparameters) and ب-۱ (software versions) (pp.112–113).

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
- SHAP: the previous day's price dominates, and its share rises under stress.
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

The reasoning for each is in `logs/decisions.md` (entries 2026-09-20 to 2026-09-24).

**Supervisor checklist status.** All items done, with two deliberate deviations:
- **LASSO scaling** is described as the code actually does it (asinh "Invariant" transform on 240 of 247 columns), not as Z-score on all 247.
- **The formal-register request** got targeted passes, not a full rewrite.

## 7. Verification (clean build, 2026-09-24)

- 60 source files resolve; 42/42 section files included; 19/19 images on disk.
- 42 cited keys, all in `references.bib`, all 42 rendered; 64 labels, none undefined or duplicated.
- Log: 0 errors, 0 undefined, 0 rerun requests, 8 missing characters (the documented multicol probe baseline), 1 overfull hbox.
- Reproducible: two clean builds and one incremental build are text-identical.
- `pytest`: 487 passed, 1 failed. The failure is `test_the_repo_ledger_is_blocking_today`, a stale historical assertion about the page ledger on 2026-08-27, not a thesis defect.

## 8. Known issues in the rendered PDF (not fixed)

1. **Farsi abstract runs to two pages** (PDF 8–9). The keywords sit on the second page. It is too long for one page since the supervisor-mandated rewrite.
2. **English abstract runs to two pages** (PDF 134–135). *Fixed 2026-09-24:* the continuation page no longer carries the «نمایه» header and Persian page number; it now uses the empty style, like the abstract's first page.
3. *Fixed 2026-09-24:* **appendix tables** are now «الف-۱», «الف-۲» and «ب-۱» (they were 3, 4, 5), with the List of Tables number and page-number columns widened for those entries.
4. **Page budget:** the body is 105 pages against the outline's 100 (chapter 1 +2, chapter 2 −4, chapter 3 +3, chapter 4 ±0, chapter 5 +4).

## 9. Open decisions for the author

1. Merge about 218 paragraphs that are under the template's 3–4 line minimum, or leave them.
2. «به کار» vs «به‌کار». The copy-edit uses the spaced form (34 vs 7); the template's own text uses ZWNJ.
3. Items left open by the copy-edit bundle:
   - SHAP training-window wording: 3-5/3-7-2 say "strictly before the test period", while 4-6/4-7 say the window ends 2017-12-31.
   - OOD term: «برون‌توزیعی» (chapters 1–4) vs «خارج از توزیع» (abstract, glossaries, chapter 5).
   - One ezafe convention for the whole thesis.
   - Item 4 wording in 1-4.
   - Spelling «بنفرونی» (abstract, glossary) vs «بونفرونی» (chapters).
4. Whether to replace the four remaining conference citations ([20], [21], [28], [40]).
5. Confirm «شهریور ۱۴۰۵» is the date wanted on the title page and forms.
6. Review the prose added this week: the 11 lead-in paragraphs and the narrowed claims in 2-1, 2-3 and 2-5.

## 10. How to rebuild

From `thesis/latex/Latex template 2018/`:

```
xelatex -interaction=nonstopmode AUTthesis
bibtex AUTthesis
xelatex -interaction=nonstopmode AUTthesis
xelatex -interaction=nonstopmode AUTthesis
```

(MiKTeX: `C:/Program Files/MiKTeX/miktex/bin/x64/`.) Fonts: B Nazanin, Times New Roman, Persian Modern. Figures load from `reports/figures/` via `\graphicspath`.

Rules that must hold on any further edit (see `.claude/skills/thesis-fa-latex`):
- Decimals and Latin identifiers go inside `\lr{}`; integers are Persian digits (`Thesis_wiring/NUMERAL_CONVENTION.txt`).
- Never retype a number; read it from the frozen tables.
- Every caption that contains `\cite` needs a cite-free short caption.
- After editing, compare the "Missing character" count against 8, and rebuild from a wiped tree before delivering.

## 11. What is left in `Thesis_wiring/`

`final/thesis-final-copyedit.pdf` (this PDF) · `supervisor revision.docx` · `claude_code_handoff_edit_bundle.zip` (applied) · `CLAUDE_CODE_THESIS_CORRECTIONS.md`, `CLAUDE_CODE_HANDOFF_ch3-5.md`, `FRONT_BACK_MATTER_PROMPT.md` (executed briefs) · `NUMERAL_CONVENTION.txt` (still in force) · this file.
Removed copies are recoverable from git history (`9280abd^`) or the Windows Recycle Bin.

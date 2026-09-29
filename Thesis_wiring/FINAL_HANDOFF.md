# Final thesis handoff: rendered PDF as of 2026-09-29

**Document:** «پیش‌بینی قیمت روزانه و ساعتی انرژی الکتریکی در بازار برق با استفاده از رویکردهای یادگیری ماشین»
MSc, Electrical Engineering (power systems), Amirkabir University of Technology.
Author: محمد عظیم‌پور چرندابی. Supervisors: دکتر سید حسین حسینیان، دکتر بهروز وحیدی. Advisor: دکتر محمدحسن نظری.
Date on the title page: شهریور ۱۴۰۵.

| | |
|---|---|
| Final PDF | `Thesis_wiring/final/thesis-final-fadigits.pdf`: 134 PDF pages, body printed 1–105, every number in the Persian text in Persian digits |
| State | Supervisor revision round 2 (items 3, 5, 7, 11, 16), Figure 5-1 recaptured, item-7 sensitivity analysis (appendix ج), Persian digits |
| Built from | `thesis/latex/Latex template 2018/AUTthesis.tex`, the only source tree |
| Git | branch `revision/fa-digits` (← `revision/item7-sensitivity` ← `revision/round2-2026-09` ← `copyedit/farsi-2026-09`); committed locally, **never pushed** (the repo is public) |
| Build | two clean builds from a wiped tree, text-identical to each other and to the delivered PDF: 0 errors, 0 undefined references or citations, 0 rerun requests, 8 missing characters (documented baseline), 1 overfull box |
| Earlier deliveries | `thesis-final-item7.pdf`, `thesis-final-round2.pdf` (removed 2026-09-29; `git show 6c735c3:Thesis_wiring/final/<name>`) and `thesis-final-copyedit.pdf` (removed 2026-09-27; `git show 1bce69b:Thesis_wiring/final/thesis-final-copyedit.pdf`) |

Everything below was read on 2026-09-29 from the final build (`.toc`, `.lof`, `.lot`, `.bbl`, `.aux`, the PDF itself) and from the frozen results tables. Nothing is quoted from memory.

---

## 1. PDF page map

| PDF page | Printed | Content |
|---|---|---|
| 1 | 1 | Farsi cover / title page |
| 2 | 2 | «بسم‌الله» page |
| 3 | 3 | «صورت‌جلسه دفاع»: heading only, reserved for the signed form |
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
| 125–128 | 112–115 | Appendix: الف Optuna hyperparameters (p.112), ب software environment (p.113), ج LEAR-LASSO scaling sensitivity (pp.114–115) |
| 129–130 | 116–117 | Persian→English glossary |
| 131–132 | 118–119 | English→Persian glossary |
| 133 | 120 | English Abstract + Key Words, one page |
| 134 | 121 | English title page |

Front matter: 13 PDF pages. Body: 105 pages. It was 103 after round 2; the item-7 paragraph in 3-6 added one, and the switch to Persian digits added one more (chapter 5 grew by a line, so «جمع‌بندی نهایی» opens p.105). No page is blank.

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
| 3-6 | مدل‌های پایه: naive, SARIMAX, LEAR-LASSO (scaling description pp.49–50, sensitivity paragraph p.50) | 47 | |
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

**Figures.** 2-1 literature map (TikZ, p.21) · 3-1 to 3-10 EDA: distribution, hourly/weekly/annual profiles, volatility clustering, ACF/PACF, exogenous and rolling correlation, structural breaks, daily baseload (pp.32–37) · 4-1 to 4-6 SHAP: global importance, beeswarm, hour profile, calm vs stressed, hourly vs daily, single-day waterfall (pp.82–87) · 5-1 PriceCast tool, Persian view (p.100, alone on a float page).

Image files: `reports/figures/01…15_*.png` and `16_pricecast_screenshot.pdf`, via `\graphicspath`. Figure 2-1 is TikZ in `sections/2-9-gap.tex`. Figures 4-1 to 4-6 carry Persian engineering labels and are redrawn by `python scripts/run_shap.py --figures-only` from the cached SHAP values (nothing recomputed). Figure 5-1 is a vector PDF of the app's Persian view (`app/pricecast.py?lang=fa`, Vazirmatn embedded), captured by `python scripts/capture_pricecast.py`, placed `[p]` at `width=\textwidth,height=0.80\textheight,keepaspectratio`. Its warning quotes rMAE 1.8281 (from `data/processed/ood/ood_summary.csv`, as Table 5-1) and names the load-definition covariate shift.

**Tables.** 2-1 methodological comparison with key studies (p.22) · 3-1 fitted ensemble weights (p.61) · 4-1 hourly accuracy (p.65) · 4-2 daily accuracy (p.68) · 4-3 direct vs aggregated (p.70) · 4-4 DM p-values, HAC (p.73) · 4-5 Holm–Bonferroni (p.73) · 4-6 regime split (p.75) · 4-7 block-bootstrap sensitivity (p.76) · 4-8 vs Lago et al. variants (p.77) · 4-9 DM vs published variants (p.77) · 4-10 LSTM seed averaging, supplementary (p.79) · 4-11 SHAP by feature family (p.81) · 5-1 OOD on 173 live days (p.95) · 5-2 rolling bias correction (p.96) · appendix الف-۱, الف-۲ LightGBM and LSTM hyperparameters (pp.112–113) · ب-۱ software versions (p.113) · ج-۱ scaling-sensitivity metrics and ج-۲ scaling-sensitivity DM tests (p.114).

## 4. How numbers are printed

Every number in the Persian text is in Persian digits: decimals as ۳٫۸۹۸۸, thousands as ۵۲٬۴۱۶, signed values as +۰٫۱۶۴۳, scientific notation as ۷٫۰۴ × ۱۰⁻⁸. Decimals go through `\fnum{}` (`commands.tex`), which sets them left-to-right in Persian Modern, the thesis's digit font, because a bare decimal is reordered in RTL text and B Nazanin has no Persian decimal mark. Latin stays only for names and code: software versions (Table ب-۱), D-1, exog\_1, L1, CO2, sha256, v1.1-ood, CC BY 4.0, and Lago et al.'s variant names LEAR 1092 and DNN 4. The English abstract, English title page and bibliography are Latin. Numbers drawn inside figure images (chart ticks, Figure 5-1's metric values) are unchanged. Rule: `Thesis_wiring/NUMERAL_CONVENTION.txt` (amended 2026-09-29).

## 5. Headline results as printed

Every value is in `reports/tables/results_canonical.csv` or the DM tables, frozen under `v1.0-results`, and was checked against them for this handoff. The PDF prints them in Persian digits. Hourly horizon, test set 2016-01-04 to 2017-12-31 (728 origins), EUR/MWh:

| Model | MAE | RMSE | sMAPE | rMAE |
|---|---|---|---|---|
| naive | 7.7501 | 13.2573 | 28.5954 | 0.8491 |
| SARIMAX | 4.3507 | 7.1166 | 18.0349 | 0.4767 |
| LEAR-LASSO | 3.8988 | **6.4750** | 16.6572 | 0.4272 |
| LightGBM | 3.9678 | 7.5024 | 15.7218 | 0.4347 |
| LSTM | 3.8734 | 7.0198 | 15.5994 | 0.4244 |
| Ensemble (static) | 3.5742 | 6.6097 | 14.6710 | 0.3916 |
| Ensemble (regime-aware) | **3.5569** | 6.5575 | **14.6439** | **0.3897** |

Claims made in both abstracts, each checked against the tables:
- Regime-aware beats static only on the 77 stressed days (p = 0.0063); on the 651 calm days there is no advantage (p = 0.8465).
- LEAR-LASSO has the lowest RMSE of all seven configurations.
- LSTM and LEAR-LASSO are statistically indistinguishable (p = 0.4036).
- Against Lago et al.: ties two reference variants (DNN 4, LEAR Ensemble), beats LEAR 1092, loses to the DNN Ensemble (p = 0.0127).
- SHAP: the previous-day price's share rises sharply under stress and becomes the largest contributor there; overall the renewable-generation forecast is largest (Table 4-11).
- OOD: every model falls behind a weekly naive forecast (rMAE > 1); the dominant cause is a covariate shift from a load-definition mismatch in the serving data (control-area vs national load, a factor of 2.553), not structural change in EPEX.

Stress threshold: 62.6989 EUR/MWh (μ + 1.5σ, `configs/evaluation.yaml`). The superseded 84.04 appears nowhere as a switch.

## 6. Pages for the supervisor response letter

| Supervisor item | What changed | Where (printed page) |
|---|---|---|
| Item 3, defense-form page | Template guidance and self-made table removed; heading only, for the signed form | 3 |
| Item 5, abstracts | Both rewritten with the same eight facts in the same order; one page each | a (Persian), 120 (English) |
| Item 7, LASSO scaling | Scaling described as implemented (Invariant: median/MAD then asinh, 240 of 247 columns and the target, refit per window) | 49–50 |
| Item 7, Z-score request | Z-score sensitivity run reported; Z-score is significantly worse, Invariant kept | 3-6 paragraph p.50; appendix ج pp.114–115; tables ج-۱, ج-۲ p.114 |
| Item 11, SHAP figures | Persian engineering labels on figures 4-1 to 4-6 and Table 4-11 | figures pp.82–87, Table 4-11 p.81 |
| Item 16, conventions and register | «به‌کار», «خارج از توزیع (OOD)», «بونفرونی», formal register | chapters 1–5 throughout |
| Figure 5-1 | Vector capture, all labels Persian, legible warning text | 100 |
| Conference references | The seven listed conference papers replaced by journal sources | bibliography pp.106–111 |

Appendix ج in numbers (`reports/sensitivity/final_metrics.csv`, `final_dm.csv`): Z-score is worse on all four metrics (MAE 4.0631 vs 3.8988, RMSE 6.7266 vs 6.4750); HAC DM favouring Invariant p 0.0276 overall, 0.0025 on the 77 stressed days, 0.1382 on the 651 calm days. The final Z run used `max_iter` 50000 and `tol` 1e-3; 3 of 17,472 Lasso fits still did not converge (canonical LEAR: 0), and the conclusion was the same in every setting tried. Full record: `reports/sensitivity/REPORT_lear_zscore.md`.

## 7. Bibliography (42 entries, numbered by first citation in the body text)

[1] Weron 2014 IJF · [2] O'Connor 2025 Energies · [3] Chai 2024 RIBF · [4] Jędrzejewski 2022 IEEE PEM · [5] Aggarwal 2009 IJEPES · [6] Lago 2021 Applied Energy · [7] Poggi 2023 AppliedMath · [8] Nowotarski & Weron 2018 RSER · [9] Zema 2022 Energies · [10] Nogales 2002 IEEE TPWRS · [11] Conejo 2005 IEEE TPWRS · [12] Halužan 2020 Applied Energy · [13] Ziel 2016 IEEE TPWRS · [14] Uniejewski 2016 Energies · [15] Castelli 2020 Algorithms · [16] Yousaf 2021 Sustainability · [17] Lago 2018 Applied Energy · [18] Albahli 2020 IEEE Access · [19] Ugurlu 2018 Energies · [20] Zhang 2018 APPEEC *(conf.)* · [21] Miletić 2022 *(conf.)* · [22] Naz 2019 Energies · [23] Heidarpanah 2023 Energy · [24] Yu, Bunn et al. 2026 *(arXiv)* · [25] Llorente & Portela 2024 *(arXiv)* · [26] Alkawaz 2022 IEEE Access · [27] Yang 2022 Energy · [28] Moradzadeh 2025 TPEC *(conf.)* · [29] Zhang 2020 IEEE Access · [30] Ghimire 2024 Applied Energy · [31] Pourdaryaei 2024 ESWA · [32] Mubarak 2024 IJEPES · [33] Kuo 2018 Sustainability · [34] Jiang 2023 Energy Economics · [35] Ghelasi & Ziel 2025 RSER · [36] Trebbien 2023 *(MSc thesis)* · [37] Lucas 2020 Energies · [38] Nitsch 2024 Energy Reports · [39] Ziel & Steinert 2018 RSER · [40] Yousefi 2019 ISGT-Asia *(conf.)* · [41] Ziel & Weron 2018 Energy Economics · [42] Lundberg & Lee 2017 NeurIPS *(canonical SHAP paper)*

None of the seven conference papers the supervisor named (Eurocon, ICARCV, SMAGRIMET, NAPS, IPRECON, iCORE, AEEES) remains. Still present: four conference papers the supervisor did not list, plus NeurIPS, two arXiv preprints and one MSc thesis (marked above).

## 8. Commits since the supervisor's revision (oldest first)

| Commit | What |
|---|---|
| `9a8f0d0` | Examiner correction pass, 16 items |
| `f164cba`, `b28046c` | Figure 5-1 recaptured; Eurocon and ICARCV references retired; register pass |
| `66a20d0` | Farsi copy-edit bundle, 39 files |
| `fc1589a` | Last five conference references retired; copy-edit merged into 2-1/2-3/2-5/2-7 |
| `2a282a0` | AUT template writing rules: lead-in paragraphs, abbreviation footnotes, glossary order |
| `9280abd` | Superseded copies removed from `Thesis_wiring/` |
| `d4a4031` | Caption citation no longer renumbers the bibliography |
| `35f9977` | English-abstract header and appendix table numbering |
| `37fda8a` | Round 2, item 3: defense-form page |
| `71f4787` | Round 2, item 7: LASSO scaling described as implemented |
| `d5d2cb3` | Round 2, item 11: SHAP figures and Table 4-11 in Persian |
| `9d694fb` `2882dce` `44e92ae` `f301a32` `8cd6428` `ee55340` `2d437d7` | Round 2, item 16: conventions and register, chapters 1–5 and front matter; 5-2 link-colour fix |
| `d1252f1` | Round 2, item 5: both abstracts rewritten |
| `1bce69b` | Round-2 handoff and decisions log |
| `efb1feb`, `23b9f45`, `c8cd4cd` | Figure 5-1 Persian vector recapture; handoff; copy-edit PDF removed |
| `6f1bd5f`, `f058385` | Item-7 Z-score sensitivity runs (branch `analysis/lear-zscore-sensitivity`, report only) |
| `e78c465`, `5796d99`, `6a016f3` | Item 7 in the thesis: appendix ج, 3-6 paragraph, glossary terms; handoff |
| `2a46848`, `6c735c3` | All numbers in Persian digits (`\fnum`); `\enlargethispage` removed from 5-5; handoff |
| `d650742` | Superseded PDFs removed from `Thesis_wiring/final/` |

Reasoning for each: `logs/decisions.md`, entries 2026-09-20 to 2026-09-29.

## 9. Verification of the final PDF (2026-09-29)

- **Completeness check: PASS.** 62 source files resolve; 42 of 42 section files included; 19 of 19 images on disk; 42 cited keys, all in `references.bib`, all rendered, in the same order as before; 67 labels, none undefined or duplicated; 18 figures and 20 tables; no blank page.
- **Build log:** 0 errors, 0 undefined, 0 rerun requests, 8 missing characters (the documented multicol probe), 1 overfull box (unchanged since round 2).
- **Reproducible:** two clean builds from a wiped tree are text-identical, and the delivered PDF is byte-identical to the second.
- **Numbers:** `tools/number_guard.py` confirms no value changed in any revision step (allow-lists: `logs/round2_allow.json`, `logs/item7_allow.json`, `logs/fadigits_allow.json`); a scan of the rendered Persian pages finds Latin digits only in identifiers and software versions.
- **Frozen results:** sha256 of all 42 files in `reports/tables` and `reports/figures` unchanged.
- **Tests:** pytest 487 passed, 1 failed. The failure is `test_the_repo_ledger_is_blocking_today`, a stale assertion about the page ledger on 2026-08-27, not a thesis defect.

## 10. Known issues (not fixed)

1. **Page budget:** the body is 105 pages against the outline's 100 (chapter 1 +2, chapter 2 −4, chapter 3 +3, chapter 4 ±0, chapter 5 +4).
2. **Defense form:** PDF page 3 is a heading only; the signed form must be scanned and inserted. No scan exists in the repo (`defense/` is empty).
3. **Numbers inside figures** are still Latin (chart ticks in the EDA and SHAP figures, Figure 5-1's metric values), while the text is now Persian. Converting them means regenerating the figures.
4. **Figure 5-1's smallest text** (the notes under the metric cards) prints at about 7 pt: legible at 100%, the first thing to enlarge if needed.
5. **Leftover build files:** `thesis/latex/Latex template 2018/ch3only.pdf`, `ch4only.pdf`, `ch5only.pdf` (old partial builds, 2026-09-21, untracked) still exist; deleting them was blocked because it cannot be undone. `! rm "thesis/latex/Latex template 2018/"ch{3,4,5}only.pdf` removes them.

## 11. Open decisions for the author

1. Whether to convert the numbers inside the figures to Persian digits (known issue 3).
2. Terminology in 3-6: the existing text writes «نمره $Z$» and the new item-7 text writes «\lr{Z-score}»; unify or leave.
3. Whether to replace the four remaining conference citations ([20], [21], [28], [40]).
4. Confirm «شهریور ۱۴۰۵» as the date on the title page and forms.
5. Short paragraphs: about 230 paragraphs estimate under 3 lines; the merge rule (only when the idea continues) was applied in the register pass.
6. Read the round-2 register rewrites, especially the 5-2/5-5 framing of the OOD result.

## 12. How to rebuild

From `thesis/latex/Latex template 2018/`:

```
xelatex -interaction=nonstopmode AUTthesis
bibtex AUTthesis
xelatex -interaction=nonstopmode AUTthesis
xelatex -interaction=nonstopmode AUTthesis
```

MiKTeX: `C:/Program Files/MiKTeX/miktex/bin/x64/`. Fonts: B Nazanin, Times New Roman, Persian Modern. Figures load from `reports/figures/` via `\graphicspath`. Figure 5-1: `streamlit run app/pricecast.py --server.port 8599`, then `python scripts/capture_pricecast.py`. Appendix ج tables: `python scripts/make_sensitivity_tables.py` (also asserts every factual clause of the appendix and 3-6 text).

Rules for any further edit (see `.claude/skills/thesis-fa-latex`):
- Numbers in Persian digits: decimals, signs and thousands in `\fnum{}`, scientific notation in math, integers typed as Persian digits; `\lr{}` only for Latin identifiers and versions (`tools/fa_digits.py` converts, and is idempotent).
- Never retype a number; read it from the frozen tables.
- Every caption that contains `\cite` needs a cite-free short caption.
- Check the "Missing character" count stays 8, and rebuild from a wiped tree before delivering.

## 13. What is in `Thesis_wiring/`

`final/thesis-final-fadigits.pdf` (the only PDF) · `supervisor revision.docx` · `claude_code_handoff_edit_bundle.zip` (applied) · `CLAUDE_CODE_THESIS_CORRECTIONS.md`, `CLAUDE_CODE_HANDOFF_ch3-5.md`, `FRONT_BACK_MATTER_PROMPT.md` (executed briefs) · `NUMERAL_CONVENTION.txt` (in force, amended 2026-09-29) · this file.

# Final thesis handoff: rendered PDF as of 2026-10-02

**Document:** «پیش‌بینی قیمت روزانه و ساعتی انرژی الکتریکی در بازار برق با استفاده از رویکردهای یادگیری ماشین»
MSc, Electrical Engineering (power systems), Amirkabir University of Technology.
Author: محمد عظیم‌پور چرندابی. Supervisors: دکتر سید حسین حسینیان، دکتر بهروز وحیدی. Advisor: دکتر محمدحسن نظری.
Date on the title page: مهر ۱۴۰۵ (English title page: October 2026).

| | |
|---|---|
| Final PDF | `Thesis_wiring/final/thesis-final.pdf`: 137 PDF pages, body printed 1–107, every number in the Persian text in Persian digits |
| State | Supervisor revision round 2 (items 3, 5, 7, 11, 16), Figure 5-1 recaptured, item-7 sensitivity analysis (appendix ج), Persian digits, final fixes A1–A6 and register pass B (chapters 1–5, abstracts, back matter), polish (seven wording fixes, 2026-10-01), examiner prep Phases A–C (post-hoc diagnostics `reports/posthoc/`, claims revised to match them, 2026-10-01/02) |
| Built from | `thesis/latex/Latex template 2018/AUTthesis.tex`, the only source tree |
| Git | branch `revision/examiner-prep` (← `revision/polish` ← `revision/final-fixes` ← `revision/fa-digits` ← `revision/item7-sensitivity` ← `revision/round2-2026-09` ← `copyedit/farsi-2026-09`); committed locally, **never pushed** (the repo is public) |
| Build | two clean builds from a wiped tree, text-identical to each other and to the delivered PDF: 0 errors, 0 undefined references or citations, 0 rerun requests, 8 missing characters (documented baseline), 1 overfull box |
| Earlier deliveries | `thesis-final.pdf` before the examiner revisions (`git show 00c7d4e:Thesis_wiring/final/thesis-final.pdf`), `thesis-final.pdf` before the polish (`git show 1ea2146:Thesis_wiring/final/thesis-final.pdf`), `thesis-final-fadigits.pdf` (removed 2026-09-29; `git show 5c23dac:Thesis_wiring/final/thesis-final-fadigits.pdf`), `thesis-final-item7.pdf`, `thesis-final-round2.pdf` (removed 2026-09-29; `git show 6c735c3:Thesis_wiring/final/<name>`) and `thesis-final-copyedit.pdf` (removed 2026-09-27; `git show 1bce69b:Thesis_wiring/final/thesis-final-copyedit.pdf`) |

Everything below was read on 2026-10-02 from the final build (`.toc`, `.lof`, `.lot`, `.aux`, the PDF itself; page map in `logs/examiner_pages_after.txt`) and from the frozen results tables. Nothing is quoted from memory.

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
| 11–13 | e–g | List of tables (26 tables) |
| 14 | h | List of symbols |
| 15–121 | 1–107 | **Body, chapters 1–5** |
| 122–126 | 108–112 | Bibliography (38 references) |
| 127–131 | 113–117 | Appendix: الف Optuna hyperparameters (p.113), ب software environment (p.114), ج LEAR-LASSO scaling sensitivity (p.115), د post-hoc analyses (pp.116–117) |
| 132–133 | 118–119 | Persian→English glossary |
| 134–135 | 120–121 | English→Persian glossary |
| 136 | 122 | English Abstract + Key Words, one page |
| 137 | 123 | English title page |

Front matter: 14 PDF pages (one more than before: the list of tables grew). Body: 107 pages, +2 from the examiner revisions, both in chapter 4. No page is blank.

## 2. Body structure (printed page numbers)

| # | Chapter / section | Page | Pages (outline budget) |
|---|---|---|---|
| **1** | **مقدمه** | 1 | 9 (7) |
| 1-1 | انگیزه و اهمیت موضوع | 2 | |
| 1-2 | بیان مسئله | 3 | |
| 1-3 | سؤالات پژوهش | 4 | |
| 1-4 | نوآوری‌ها و دستاوردهای پژوهش | 5 | |
| 1-5 | ساختار پایان‌نامه | 7 | |
| 1-6 | محدوده و مفروضات کلی پژوهش | 8 | |
| **2** | **مروری بر پیشینه پژوهش** | 10 | 13 (17) |
| 2-1 to 2-9 | unchanged: 11, 12, 14, 15, 17, 18, 19, 19, 20 | | |
| **3** | **روش تحقیق** | 23 | 40 (37) |
| 3-1 | مقدمه | 24 | |
| 3-2 | فرضیات بنیادی پژوهش (the six formal assumptions) | 24 | |
| 3-3 | داده‌ها و بازار مورد مطالعه: 3-3-1 (28), 3-3-2 (30), 3-3-3 EDA (32) | 28 | |
| 3-4 | مهندسی ویژگی | 38 | |
| 3-5 | چارچوب اعتبارسنجی و معیارهای ارزیابی | 42 | |
| 3-6 | مدل‌های پایه (scaling description pp.49–50, sensitivity paragraph p.50) | 47 | |
| 3-7 | مدل‌های یادگیری ماشین و یادگیری عمیق: 3-7-1 (52), 3-7-2 (54) | 51 | |
| 3-8 | مدل ترکیبی | 58 | |
| **4** | **نتایج و تحلیل** | 63 | 31 (29) |
| 4-1 | مقدمه | 64 | |
| 4-2 | نتایج پیش‌بینی ساعتی | 65 | |
| 4-3 | نتایج پیش‌بینی روزانه | 67 | |
| 4-4 | مقایسه روش مستقیم و تجمیعی (new post-hoc Table 4-4) | 69 | |
| 4-5 | آزمون دیبولد-ماریانو: 4-5-1 (73), 4-5-2 (77) | 72 | |
| 4-6 | تحلیل تفسیرپذیری SHAP (new share Table 4-13, selection-effect paragraph p.85) | 80 | |
| 4-7 | پاسخ به سؤالات پژوهش | 89 | |
| **5** | **جمع‌بندی، بحث و پیشنهادها** | 94 | 14 (10) |
| 5-1 | جمع‌بندی نتایج | 95 | |
| 5-2 | محدودیت‌ها («سازوکار شناسایی‌شده…» p.98; new «تحلیل تکمیلی پس از تثبیت: مقیاس‌بندی دوباره بار» p.99; «ارزیابی مجدد فرضیات…» p.100) | 97 | |
| 5-3 | ابزار EnergyMarket-PriceCast | 101 | |
| 5-4 | پیشنهادها برای تحقیقات آینده | 104 | |
| 5-5 | نتیجه‌گیری نهایی («دامنه اعتبار نتایج پژوهش» and «جمع‌بندی نهایی» p.107) | 106 | |
| | **Body total** | | **107 (100)** |

## 3. Figures (18) and tables (26)

**Figures (18).** 2-1 literature map (TikZ, p.21) · 3-1 to 3-10 EDA (pp.32–37) · 4-1 and 4-2 (p.83), 4-3 (p.84), 4-4 (p.85), 4-5 (p.87), 4-6 (p.88) SHAP · 5-1 PriceCast tool, Persian view (p.103, alone on a float page).

Image files: `reports/figures/01…15_*.png` and `16_pricecast_screenshot.pdf`, via `\graphicspath`. Figure 2-1 is TikZ in `sections/2-9-gap.tex`. Figures 4-1 to 4-6 are redrawn by `python scripts/run_shap.py --figures-only` from the cached SHAP values. Figure 5-1 is a vector PDF of the app's Persian view, captured by `python scripts/capture_pricecast.py`; its warning quotes rMAE 1.8281 (Table 5-1), which 5-3 now quotes too.

**Tables (26).** 2-1 (p.22) · 3-1 ensemble weights (p.61) · 4-1 hourly accuracy (p.65) · 4-2 daily accuracy (p.68) · 4-3 direct vs aggregated (p.70) · **4-4 RQ4 DM tests, post-hoc (p.71)** · 4-5 DM p-values (p.73) · 4-6 Holm–Bonferroni (p.74) · 4-7 regime split (p.75) · 4-8 block bootstrap (p.76) · 4-9 vs Lago et al. (p.77) · 4-10 DM vs published (p.78) · 4-11 LSTM seed averaging (p.79) · 4-12 SHAP by feature family (p.82) · **4-13 SHAP shares, post-hoc (p.86)** · 5-1 OOD on 173 live days (p.97) · 5-2 rolling bias correction (p.98) · **5-3 OOD re-score with load rescaled, post-hoc (p.99)** · **5-4 feature support exog_1/exog_2 (p.100)** · الف-۱ (p.113), الف-۲ and ب-۱ (p.114) · ج-۱, ج-۲ (p.115) · **د-۱ both inputs rescaled (p.116)**, **د-۲ selection subsets (p.117)**.

Chapter-4 tables after 4-3 are numbered one higher than before (old 4-4…4-11 → 4-5…4-12), because the new RQ4 table sits in 4-4 (kept, author's decision 2026-10-02). Full old → new map: `Thesis_wiring/RESPONSE_LETTER_PAGE_MAP.md`.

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
- Regime-aware beats static by a small but significant margin: 0.0173 EUR/MWh, 0.48 % in MAE, p = 0.0226 (two-sided 0.0451). Because calm-regime weights nearly equal static weights, the gain arises on the 77 stressed days (p = 0.0063).
- LEAR-LASSO has the lowest RMSE of all seven configurations.
- LSTM and LEAR-LASSO are statistically indistinguishable (p = 0.4036).
- Against Lago et al.: ties two reference variants, beats LEAR 1092, loses to the DNN Ensemble (p = 0.0127).
- SHAP: the previous-day price's share of attributions rises from 17.9 % to 26.5 % under stress, but calm days with an equally atypical previous-day price show the same rise (distance-from-median selection ratio 1.04; the mean-decile ratio is −0.15), so the rise reflects the price's distance from typical, not the regime. The scarcity mechanism in 4-6 is stated as an untested hypothesis; the regime label (maximum of the previous day's hourly prices) is defined once in 3-8.
- OOD: every fitted model falls behind a weekly naive forecast. The load input differs in definition between training and serving (factor 2.553), but post-hoc constant-factor rescaling makes every model worse (mean bias of the regime-aware ensemble −25.36 → −43.77 EUR/MWh); the decline is consistent with the 2026 price-level shift (mean realized price 98.66 EUR/MWh). The "dominant cause" claim was dropped.

Post-hoc numbers (`v1.2-posthoc`, tagged 2026-10-02 on `3a7d327`) live in `reports/posthoc/` and reach the thesis only through `scripts/posthoc/make_posthoc_tex.py` (generated `tables/posthoc_*.tex`, `tables/app_posthoc_*.tex`, macros in `tables/posthoc_numbers.tex`).

Stress threshold: 62.6989 EUR/MWh (μ + 1.5σ, `configs/evaluation.yaml`). The superseded 84.04 appears nowhere as a switch.

## 6. Pages for the supervisor response letter

Read on 2026-10-02 from the final `.aux`, `.toc`, `.lof`, `.lot` and the PDF text; equation tags from the PDF. Front matter uses the printed letter pages (a = الف, … h = ح). ⚠ marks a page or number that changed with the examiner revisions; the letter must be updated wherever it cites one.

**Section 1**

| # | Supervisor item | Printed page |
|---|---|---|
| 1 | Appendix الف/ب tables | ⚠ الف-۱ p.113; الف-۲ and ب-۱ p.114 |
| 2 | LSTM equations (۲-۳)–(۲-۸), paragraph after them; symbol list | equations and paragraph p.15; ⚠ symbol list p.ح |
| 3 | Defense form | p.3 |
| 4 | OOD framing | Persian abstract p.الف; ⚠ 5-2 «سازوکار شناسایی‌شده برای افت عملکرد» p.98 and new post-hoc subsection p.99; ⚠ 5-5 opening p.106 («دامنه اعتبار نتایج پژوهش» p.107); ⚠ Figure 5-1 p.103 |
| 5 | Persian abstract; English Abstract | p.الف; ⚠ p.122 |
| 6 | Equation (۲-۲) with ∇; DM equation (۳-۵); symbol list | p.13; p.46; ⚠ p.ح |
| 7 | 3-6 scaling paragraph; sensitivity paragraph; appendix ج; tables ج-۱, ج-۲ | pp.49–50; p.50; ⚠ appendix ج p.115; ⚠ both tables p.115 |
| 8 | 4-6 title and scope paragraph | ⚠ section 4-6 p.80; scope subsection «پرسش‌های تحلیل و دامنه اعتبار آن» p.80 |
| 9 | Transformer paragraph in 2-4 | p.16 |
| 10 | Bibliography first and last page | ⚠ pp.108 and 112; the list now has 38 entries and renumbers (section 7) |
| 11 | Figures 4-1 to 4-6; Table 4-11 | ⚠ 4-1 and 4-2 p.83, 4-3 p.84, 4-4 p.85, 4-5 p.87, 4-6 p.88; ⚠ the SHAP table is now **Table 4-12**, p.82 |
| 12 | Figure 5-1 | ⚠ p.103 |
| 13 | Figure 2-1; Table 2-1 | p.21; p.22 |

**Section 2**

| # | Supervisor item | Printed page |
|---|---|---|
| 1 | Latin words and RTL alignment in 4-2, 4-5-1, 4-6 | 4-2 pp.65–66; ⚠ 4-5-1 pp.73–76; ⚠ 4-6 pp.80–88 |
| 2 | Stationarity: assumption 1 in 3-2; 5-2 «ارزیابی مجدد فرضیات بنیادی پژوهش» | «فرض یکم: ایستایی» p.25; ⚠ p.100 |
| 3 | Register pass | chapter 3 pp.23–62, ⚠ chapter 4 pp.63–93, ⚠ chapter 5 pp.94–107 |

Other table numbers the letter may cite: Holm–Bonferroni is now ⚠ Table 4-6 (was 4-5), seed averaging ⚠ Table 4-11 (was 4-10).

Appendix ج in numbers (`reports/sensitivity/final_metrics.csv`, `final_dm.csv`): Z-score is worse on all four metrics (MAE 4.0631 vs 3.8988, RMSE 6.7266 vs 6.4750); HAC DM favouring Invariant p 0.0276 overall, 0.0025 on the 77 stressed days, 0.1382 on the 651 calm days. Full record: `reports/sensitivity/REPORT_lear_zscore.md`.

## 7. Bibliography (38 entries, numbered by first citation in the body text)

[1] Weron 2014 IJF · [2] O'Connor 2025 Energies · [3] Chai 2024 RIBF · [4] Jędrzejewski 2022 IEEE PEM · [5] Aggarwal 2009 IJEPES · [6] Lago 2021 Applied Energy · [7] Poggi 2023 AppliedMath · [8] Nowotarski & Weron 2018 RSER · [9] Zema 2022 Energies · [10] Nogales 2002 IEEE TPWRS · [11] Conejo 2005 IEEE TPWRS · [12] Halužan 2020 Applied Energy · [13] Ziel 2016 IEEE TPWRS · [14] Uniejewski 2016 Energies · [15] Castelli 2020 Algorithms · [16] Yousaf 2021 Sustainability · [17] Lago 2018 Applied Energy · [18] Albahli 2020 IEEE Access · [19] Ugurlu 2018 Energies · [20] Mubarak 2024 IJEPES · [21] Naz 2019 Energies · [22] Heidarpanah 2023 Energy · [23] Yu, Bunn et al. 2026 *(arXiv)* · [24] Llorente & Portela 2024 *(arXiv)* · [25] Alkawaz 2022 IEEE Access · [26] Yang 2022 Energy · [27] Ghimire 2024 Applied Energy · [28] Zhang 2020 IEEE Access · [29] Pourdaryaei 2024 ESWA · [30] Kuo 2018 Sustainability · [31] Jiang 2023 Energy Economics · [32] Ghelasi & Ziel 2025 RSER · [33] Trebbien 2023 *(MSc thesis)* · [34] Lucas 2020 Energies · [35] Nitsch 2024 Energy Reports · [36] Ziel & Steinert 2018 RSER · [37] Ziel & Weron 2018 Energy Economics · [38] Lundberg & Lee 2017 NeurIPS *(canonical SHAP paper)*

No conference paper the supervisor named remains, and the four the supervisor did not list were replaced on 2026-10-02. Each claim was moved to a journal paper already in the bibliography, after checking that paper's own text:
- Miletić 2022 → Mubarak 2024 (LSTM for day-ahead prices) and O'Connor 2025. The "deep models are the dominant tool" claim is softened to "ML and DL have gained a prominent place".
- Moradzadeh 2025 → Ghimire 2024 (decomposition, then recurrent networks).
- Yousefi 2019 → Nitsch 2024, with the sentence reworded to ML price forecasts in simulated future-market scenarios.
- Zhang 2018 (a German CNN+RNN model with wind/solar inputs) has no journal equivalent in the library; its clause in 2-4 and its list item in 2-7 were removed.

Remaining non-journal sources: NeurIPS (Lundberg & Lee), two arXiv preprints and one MSc thesis.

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
| `a9ea8f3` | Final fixes: baselines (number guard, checksums, register counts) |
| `73a4cd5` | A1: «به‌کاربر» typos in 5-3, 5-5 back to «به کاربر» |
| `b2389ae` | A2: heading 1-6 «محدوده و مفروضات کلی پژوهش» |
| — | A3: no change; the appendix ج convergence sentence already states that 3 of 17,472 fits did not converge, and the clause assertions pass |
| `366fe08` | A4: one Z-score term (first use «استانداردسازی نمره $Z$ (Z-score)», then «نمره $Z$»), via the table generator; both glossaries |
| `4c6f066` | A5: title-page date «مهر ۱۴۰۵» |
| `fa5d509` | A6: `hidelinks` (no coloured links); section-number hyphen boxed so numbers never split |
| `1af164b` `24769ce` `2e20461` | Register pass, chapters 3, 4, 5 |
| `5c23dac` | B1/B4/B8 in chapters 1–2, both abstracts and back matter |
| `8432db2` | A6 follow-up: no line break after an explicit hyphen (LEAR-LASSO, روز-پیش) |
| `a95e671` | Polish: seven wording fixes in 3-6, appendix ج, 1-3 and 1-4; no number, page or figure changed (branch `revision/polish`) |
| `1688cef` | Examiner prep, Phase A: read-only survey of claims and the pre-registration record (`logs/examiner_prep_survey.md`) |
| `cbe8541`, `3a7d327`, `b67dfbd` | Phase B post-hoc diagnostics B1–B5 (`scripts/posthoc/`, `reports/posthoc/`), merged from `analysis/posthoc-diagnostics` |
| `3a93acd` | Phase C: claims revised to match the post-hoc evidence (C1–C8), appendix د, generated tables |
| `2e99832` | thesis-final.pdf rebuilt; handoff updated |
| `92b002b` | Selection-effect wording by the author's ratio rule (−0.15 → «بخشی»); tag `v1.2-posthoc` on `3a7d327` |
| `4684243` | `Thesis_wiring/RESPONSE_LETTER_PAGE_MAP.md` (old → new pages and table numbers) |
| `b349ef2`, `f41b3c1` | Phase D: `defense/slide_assets/` (6 figures + zip), `defense/SLIDE_NUMBERS.md`, generators in `scripts/defense/` |
| `66022b4` | The four remaining conference citations replaced by journal papers already in the bibliography (38 references) |
| `893736a` | Final consistency pass 1: remaining 'mainly due to load mismatch' claims, 5-2 heading, app warning, Figure 5-1 recaptured |
| `5d4b70f` | Final consistency pass 2: SHAP rise attributed to distance from typical (ratio 1.04); mechanism as hypothesis; label statistic in 3-8 |
| `cdb0aec` | 2-4 p.16: 'no architecture dominates' now cites the O'Connor 2025 review [2] instead of Ugurlu [19]; numbering unchanged |
| `3e52b31` | Defense: deck rebuild kit and the presented deck (39 slides) + PDF in `defense/` |
| (tag `v1.3-defense`) | Final version before the defense session |

Reasoning for each: `logs/decisions.md`, entries 2026-09-20 to 2026-10-01 (examiner prep: «Examiner prep: post-hoc diagnostics and claim revisions»).

## 9. Verification of the final PDF (2026-10-02, after examiner prep Phase C)

- **Build log:** two clean builds from a wiped tree, text-identical: 0 errors, 0 undefined references or citations, 0 rerun requests, 8 missing characters, 1 overfull box. 137 pages (after the citation replacement on 2026-10-02). The delivered PDF is the second build.
- **Numbers:** `tools/number_guard.py --compare logs/polish_numbers_before.json --allow logs/examiner_allow.json` reports no differences. The allow-list lists every number the examiner brief added or removed (generated post-hoc tables and macros, the C7 procedure sentence, deleted sentences) and every new cross-reference.
- **Post-hoc integrity:** every `scripts/posthoc/` script reproduces the frozen table it builds on before reporting (Table 5-1 exactly, Table 5-2, `feature_support.csv`, canonical daily MAEs, Table 4-6's Holm values); B4's SHAP recompute matches the cache to 4.4e-16. `make_posthoc_tex.py` asserts every clause the prose states.
- **Frozen results:** sha256 of all 42 files in `reports/tables` and `reports/figures` unchanged (`logs/final_checksums_before.txt`).
- **Abstracts:** one page each (rendered).
- **Tests:** pytest 487 passed, 1 failed (`test_the_repo_ledger_is_blocking_today`, stale date assertion; unchanged).

## 10. Known issues (not fixed)

1. **Page budget:** the body is 107 pages against the outline's 100 (chapter 4 now 31 pages against 29).
2. **Defense form:** PDF page 3 is a heading only; the signed form must be scanned and inserted.
3. **Numbers inside figures** are still Latin (chart ticks, Figure 5-1's metric values), while the text is Persian.
4. **Figure 5-1's smallest text** prints at about 7 pt.
5. **Response letter:** every page or table number marked ⚠ in section 6 changed and must be updated in the letter.
6. **To keep both abstracts on one page**, the Persian abstract no longer prints «(rMAE بزرگ‌تر از ۱)» (the sentence still says the models trail the naive forecast), and «یادگیری عمیق» / "Deep Learning" left the keywords (seven each).
7. **Response letter:** use `Thesis_wiring/RESPONSE_LETTER_PAGE_MAP.md` (40 cited items changed page or number).

## 11. Open decisions for the author

Settled 2026-10-02: the new Table 4-4 stays in chapter 4; the selection-effect wording follows the ratio rule («بخشی», ratio −0.15); B4 approved and `v1.2-posthoc` tagged; Phase D delivered.

1. Whether to convert the numbers inside the thesis figures to Persian digits.
2. Update the response letter from `RESPONSE_LETTER_PAGE_MAP.md` (the letter is not in the repo); reference numbers changed too (section 7).

## 12. How to rebuild

From `thesis/latex/Latex template 2018/`:

```
xelatex -interaction=nonstopmode AUTthesis
bibtex AUTthesis
xelatex -interaction=nonstopmode AUTthesis
xelatex -interaction=nonstopmode AUTthesis
```

MiKTeX: `C:/Program Files/MiKTeX/miktex/bin/x64/`. Fonts: B Nazanin, Times New Roman, Persian Modern. Figures load from `reports/figures/` via `\graphicspath`. Figure 5-1: `streamlit run app/pricecast.py --server.port 8599`, then `python scripts/capture_pricecast.py`. Appendix ج tables: `python scripts/make_sensitivity_tables.py` (also asserts every factual clause of the appendix and 3-6 text). Post-hoc tables and macros: `python scripts/posthoc/make_posthoc_tex.py` (reads `reports/posthoc/`; asserts every clause the prose states).

Rules for any further edit (see `.claude/skills/thesis-fa-latex`):
- Numbers in Persian digits: decimals, signs and thousands in `\fnum{}`, scientific notation in math, integers typed as Persian digits; `\lr{}` only for Latin identifiers and versions (`tools/fa_digits.py` converts, and is idempotent).
- Never retype a number; read it from the frozen tables.
- Every caption that contains `\cite` needs a cite-free short caption.
- Check the "Missing character" count stays 8, and rebuild from a wiped tree before delivering.

## 13. What is in `Thesis_wiring/`

`final/thesis-final.pdf` (the only PDF, 2026-10-02 build) · `RESPONSE_LETTER_PAGE_MAP.md` (old → new pages for the letter) · `supervisor revision.docx` · `claude_code_handoff_edit_bundle.zip` (applied) · `CLAUDE_CODE_THESIS_CORRECTIONS.md`, `CLAUDE_CODE_HANDOFF_ch3-5.md`, `FRONT_BACK_MATTER_PROMPT.md` (executed briefs) · `NUMERAL_CONVENTION.txt` (in force, amended 2026-09-29) · this file.

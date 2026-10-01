# Final thesis handoff: rendered PDF as of 2026-10-01

**Document:** «پیش‌بینی قیمت روزانه و ساعتی انرژی الکتریکی در بازار برق با استفاده از رویکردهای یادگیری ماشین»
MSc, Electrical Engineering (power systems), Amirkabir University of Technology.
Author: محمد عظیم‌پور چرندابی. Supervisors: دکتر سید حسین حسینیان، دکتر بهروز وحیدی. Advisor: دکتر محمدحسن نظری.
Date on the title page: مهر ۱۴۰۵ (English title page: September 2026, see known issue 6).

| | |
|---|---|
| Final PDF | `Thesis_wiring/final/thesis-final.pdf`: 134 PDF pages, body printed 1–105, every number in the Persian text in Persian digits |
| State | Supervisor revision round 2 (items 3, 5, 7, 11, 16), Figure 5-1 recaptured, item-7 sensitivity analysis (appendix ج), Persian digits, final fixes A1–A6 and register pass B (chapters 1–5, abstracts, back matter), polish (seven wording fixes, 2026-10-01) |
| Built from | `thesis/latex/Latex template 2018/AUTthesis.tex`, the only source tree |
| Git | branch `revision/polish` (← `revision/final-fixes` ← `revision/fa-digits` ← `revision/item7-sensitivity` ← `revision/round2-2026-09` ← `copyedit/farsi-2026-09`); committed locally, **never pushed** (the repo is public) |
| Build | two clean builds from a wiped tree, text-identical to each other and to the delivered PDF: 0 errors, 0 undefined references or citations, 0 rerun requests, 8 missing characters (documented baseline), 1 overfull box |
| Earlier deliveries | `thesis-final.pdf` before the polish (`git show 1ea2146:Thesis_wiring/final/thesis-final.pdf`), `thesis-final-fadigits.pdf` (removed 2026-09-29; `git show 5c23dac:Thesis_wiring/final/thesis-final-fadigits.pdf`), `thesis-final-item7.pdf`, `thesis-final-round2.pdf` (removed 2026-09-29; `git show 6c735c3:Thesis_wiring/final/<name>`) and `thesis-final-copyedit.pdf` (removed 2026-09-27; `git show 1bce69b:Thesis_wiring/final/thesis-final-copyedit.pdf`) |

Everything below was read on 2026-09-29 from the final build, and re-checked on 2026-10-01 after the polish (every section, figure, table and label page identical; `logs/polish_pages_before.txt`), (`.toc`, `.lof`, `.lot`, `.bbl`, `.aux`, the PDF itself) and from the frozen results tables. Nothing is quoted from memory.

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
| 1-6 | محدوده و مفروضات کلی پژوهش | 8 | |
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
| 4-4 | مقایسه روش مستقیم و تجمیعی | 69 | |
| 4-5 | آزمون دیبولد-ماریانو: 4-5-1 own models (72), 4-5-2 vs. published results (76) | 71 | |
| 4-6 | تحلیل تفسیرپذیری SHAP بر مدل درختی LightGBM | 79 | |
| 4-7 | پاسخ به سؤالات پژوهش | 87 | |
| **5** | **جمع‌بندی، بحث و پیشنهادها** | 92 | 14 (10) |
| 5-1 | جمع‌بندی نتایج | 93 | |
| 5-2 | محدودیت‌ها (incl. the OOD / covariate-shift diagnosis; «سازوکار شناسایی‌شده برای افت عملکرد» p.96, «ارزیابی مجدد فرضیات بنیادی پژوهش» p.98) | 95 | |
| 5-3 | ابزار EnergyMarket-PriceCast | 98 | |
| 5-4 | پیشنهادها برای تحقیقات آینده | 101 | |
| 5-5 | نتیجه‌گیری نهایی | 103 | |
| | **Body total** | | **105 (100)** |

## 3. Figures (18) and tables (20)

**Figures.** 2-1 literature map (TikZ, p.21) · 3-1 to 3-10 EDA: distribution, hourly/weekly/annual profiles, volatility clustering, ACF/PACF, exogenous and rolling correlation, structural breaks, daily baseload (pp.32–37) · 4-1 to 4-6 SHAP: global importance, beeswarm, hour profile, calm vs stressed, hourly vs daily, single-day waterfall (pp.82–86) · 5-1 PriceCast tool, Persian view (p.100, alone on a float page).

Image files: `reports/figures/01…15_*.png` and `16_pricecast_screenshot.pdf`, via `\graphicspath`. Figure 2-1 is TikZ in `sections/2-9-gap.tex`. Figures 4-1 to 4-6 carry Persian engineering labels and are redrawn by `python scripts/run_shap.py --figures-only` from the cached SHAP values (nothing recomputed). Figure 5-1 is a vector PDF of the app's Persian view (`app/pricecast.py?lang=fa`, Vazirmatn embedded), captured by `python scripts/capture_pricecast.py`, placed `[p]` at `width=\textwidth,height=0.80\textheight,keepaspectratio`. Its warning quotes rMAE 1.8281 (from `data/processed/ood/ood_summary.csv`, as Table 5-1) and names the load-definition covariate shift.

**Tables.** 2-1 methodological comparison with key studies (p.22) · 3-1 fitted ensemble weights (p.61) · 4-1 hourly accuracy (p.65) · 4-2 daily accuracy (p.68) · 4-3 direct vs aggregated (p.70) · 4-4 DM p-values, HAC (p.73) · 4-5 Holm–Bonferroni (p.73) · 4-6 regime split (p.75) · 4-7 block-bootstrap sensitivity (p.76) · 4-8 vs Lago et al. variants (p.77) · 4-9 DM vs published variants (p.77) · 4-10 LSTM seed averaging, supplementary (p.78) · 4-11 SHAP by feature family (p.81) · 5-1 OOD on 173 live days (p.95) · 5-2 rolling bias correction (p.96) · appendix الف-۱, الف-۲ LightGBM and LSTM hyperparameters (pp.112–113) · ب-۱ software versions (p.113) · ج-۱ scaling-sensitivity metrics and ج-۲ scaling-sensitivity DM tests (p.114).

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

Read on 2026-09-29 from the final `.aux` (unchanged by the 2026-10-01 polish), `.toc`, `.lof`, `.lot` and the PDF text. Equation tags are read from the PDF (equations carry no labels). Front matter uses the printed letter pages (PDF label a = الف, b = ب, … g = ز). In the supervisor's order:

**Section 1**

| # | Supervisor item | Printed page |
|---|---|---|
| 1 | Appendix الف/ب tables | الف-۱ p.112; الف-۲ and ب-۱ p.113 |
| 2 | LSTM equations (۲-۳)–(۲-۸), the paragraph after them; symbol list | equations p.15, paragraph p.15; symbol list p.ز |
| 3 | Defense form | p.3 (heading only, for the signed form) |
| 4 | OOD framing | Persian abstract p.الف; 5-2 subsection «سازوکار شناسایی‌شده برای افت عملکرد» p.96; 5-5 opening paragraphs p.103 (5-5 subsection «دامنه اعتبار نتایج پژوهش» p.104); Figure 5-1 p.100 |
| 5 | Persian abstract; English Abstract | p.الف; p.120 |
| 6 | Equation (۲-۲) with ∇; DM equation (۳-۵); symbol list | p.13; p.46; p.ز |
| 7 | 3-6 scaling paragraph; sensitivity paragraph; appendix ج; tables ج-۱, ج-۲ | pp.49–50; p.50; appendix ج opens p.114 (continues p.115); both tables p.114 |
| 8 | 4-6 title and scope paragraph | section 4-6 p.79; scope subsection «پرسش‌های تحلیل و دامنه اعتبار آن» p.79 (its three limits continue on p.80) |
| 9 | Transformer paragraph in 2-4 | p.16 |
| 10 | Bibliography first and last page | pp.106 and 111 |
| 11 | Figures 4-1 to 4-6; Table 4-11 | 4-1 and 4-2 p.82, 4-3 p.83, 4-4 p.84, 4-5 p.85, 4-6 p.86; Table 4-11 p.81 |
| 12 | Figure 5-1 | p.100 |
| 13 | Figure 2-1; Table 2-1 | p.21; p.22 |

**Section 2**

| # | Supervisor item | Printed page |
|---|---|---|
| 1 | Latin words and RTL alignment in 4-2, 4-5-1, 4-6 | 4-2 pp.65–67; 4-5-1 pp.72–76; 4-6 pp.79–87 |
| 2 | Stationarity: assumption 1 in 3-2; 5-2 subsection «ارزیابی مجدد فرضیات بنیادی پژوهش» | «فرض یکم: ایستایی» p.25 (3-2 opens p.24); p.98 |
| 3 | Register pass | chapter 3 pp.23–62, chapter 4 pp.63–91, chapter 5 pp.92–105; most visible rewrites: p.25 (3-2, assumption 1), p.80 (4-6 scope limits, bold labels folded into prose), p.104 (5-5 «دامنه اعتبار نتایج پژوهش») |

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

Reasoning for each: `logs/decisions.md`, entries 2026-09-20 to 2026-10-01.

## 9. Verification of the final PDF (2026-09-29 final fixes; re-run 2026-10-01 after the polish)

- **Build log:** two clean builds from a wiped tree, text-identical: 0 errors, 0 undefined references or citations, 0 rerun requests, 8 missing characters (the documented multicol probe), 1 overfull box. 134 pages. The delivered PDF is the second build.
- **Polish (2026-10-01):** number guard against `logs/polish_numbers_before.json`: no differences; 42 checksums identical (`logs/polish_checksums_before.txt`); two clean builds text-identical with the same log counts; all 160 page entries identical to `logs/polish_pages_before.txt`.
- **Numbers:** `tools/number_guard.py --compare logs/final_numbers_before.json --allow logs/final_allow.json` reports no unexpected difference. The allow-list holds only non-text tokens: glossary `\vspace*{3mm}`, the «sha256» artefact read as 56, and the two `\exhyphenpenalty` values. No A3 number changed.
- **Frozen results:** sha256 of all 42 files in `reports/tables` and `reports/figures` unchanged (`logs/final_checksums_before.txt`).
- **Links:** no coloured text in the PDF; the only colour is inside figures 2-1 (p.21) and 5-1 (p.100).
- **Splits:** no section, figure, table or equation number and no hyphenated Latin compound breaks across a line in the body.
- **Register counts:** `logs/register_counts_before.json` → `logs/register_counts_after.json` (`tools/register_counts.py`).
- **Tests:** pytest 487 passed, 1 failed. The failure is `test_the_repo_ledger_is_blocking_today`, a stale assertion about the page ledger on 2026-08-27; ledger and gate are unchanged on this branch. Not a thesis defect.

## 10. Known issues (not fixed)

1. **Page budget:** the body is 105 pages against the outline's 100 (chapter 1 +2, chapter 2 −4, chapter 3 +3, chapter 4 ±0, chapter 5 +4).
2. **Defense form:** PDF page 3 is a heading only; the signed form must be scanned and inserted. No scan exists in the repo (`defense/` is empty).
3. **Numbers inside figures** are still Latin (chart ticks in the EDA and SHAP figures, Figure 5-1's metric values), while the text is Persian.
4. **Figure 5-1's smallest text** (notes under the metric cards) prints at about 7 pt: legible at 100%, the first thing to enlarge if needed.
5. **5-3 text vs Figure 5-1:** 5-3 (p.99) says the tool quotes rMAE ۱٫۸۳, «ضعیف‌تر از پیش‌بینی ساده با ۰٫۸۱», but the recaptured Persian view in Figure 5-1 shows 1.8281 and no naive value. Aligning them changes a printed number, which the final-fix rules forbid outside A3.
6. **English title page date** still reads "September 2026" (`en_title.tex`); the Persian title page now reads «مهر ۱۴۰۵». The brief changed only the Persian date.
7. **Leftover build files:** `thesis/latex/Latex template 2018/ch3only.pdf`, `ch4only.pdf`, `ch5only.pdf` (old partial builds, untracked). `! rm "thesis/latex/Latex template 2018/"ch{3,4,5}only.pdf` removes them.

## 11. Open decisions for the author

1. Whether to convert the numbers inside the figures to Persian digits (known issue 3).
2. Whether to replace the four remaining conference citations ([20], [21], [28], [40]).
3. 5-3 wording against Figure 5-1 (known issue 5): drop the «۰٫۸۱» comparison or quote ۱٫۸۲۸۱, then rerun the number guard with that change allowed.
4. English title date (known issue 6): "October 2026" to match «مهر ۱۴۰۵», or leave.
5. Chapters 1–2 keep 4 «، نه», 3 «صرفاً», 2 «گردید»: the brief applied B2/B5/B6 to chapters 3–5 only.
6. Read the register-pass rewrites, especially the OOD framing in 5-2 and 5-5 (kept in substance).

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

`final/thesis-final.pdf` (the only PDF) · `supervisor revision.docx` · `claude_code_handoff_edit_bundle.zip` (applied) · `CLAUDE_CODE_THESIS_CORRECTIONS.md`, `CLAUDE_CODE_HANDOFF_ch3-5.md`, `FRONT_BACK_MATTER_PROMPT.md` (executed briefs) · `NUMERAL_CONVENTION.txt` (in force, amended 2026-09-29) · this file.

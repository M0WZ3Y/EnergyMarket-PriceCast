# Examiner-prep survey (Phase A, read-only), 2026-10-01

Sources: `thesis/latex/Latex template 2018/` at commit 1c09c3b (branch
`revision/polish`). Line numbers are source lines. FA = `fa_title.tex`
(Persian abstract), EN = `en-abstract.tex`.

## Claim locations

**(a) OOD "dominant cause" = load-definition covariate shift**
- FA 46–49: «جزء غالب این افت، انتقال هم‌متغیر ناشی از ناهماهنگی تعریف بار … با ضریب \fnum{2.553} است، نه تحول ساختاری بازار \lr{EPEX}.»
- EN 28–31: "The dominant cause is a covariate shift from a definitional mismatch in the load input … a factor of 2.553, not structural change in the EPEX market."
- 5-2 L116–122: «… نشان می‌دهد که جزء غالب و سنجش‌پذیر افت، انتقال هم‌متغیر ناشی از ناهماهنگی تعریف بار در خط لوله داده سرویس‌دهی است. این عامل تصحیح‌پذیر است و نباید به تحول ساختاری اقتصاد بازار \lr{EPEX} نسبت داده شود؛ …»
- 5-5 L24–30: «… سنجش پشتیبانی ویژگی معلوم کرد که بخش غالب و سنجش‌پذیر این افت، \emph{انتقال هم‌متغیر} شدیدی است … نه از دگرگونی ساختاری … بخش عمده این فاصله با یکسان‌سازی تعریف ورودی‌ها تصحیح‌پذیر است.»
- 3-3-2 L60: «ناهم‌خوانی نخست سازوکار اصلی افت عملکرد در …» (implies the same).
- 5-4 L16: «… تصحیح‌شده است. تشخیص پشتیبانی ویژگی نشان داد که سری بار …» (implies).
- 5-3 L55–64 (tool text): quotes rMAE ۱٫۸۳ vs naive ۰٫۸۱ and calls the forecast's low level «همان جابه‌جایی سطحی که سازوکار آن در \cref{sec:5-2} تحلیل شد» — implies the 5-2 mechanism. Figure 5-1 caption (5-3 L33–36) states no cause.

**(b) regime-aware improvement "entirely" / "only" on stressed days**
- FA 37–39: «برتری ترکیب رژیم‌محور بر ترکیب ایستا تنها در ۷۷ روز پرتنش پدید می‌آید … و در ۶۵۱ روز آرام وجود ندارد»
- EN 20–22: "improves on the static one only on the 77 stressed days (p = 0.0063), with no advantage on the 651 calm days"
- 4-5-1 L156: «تمام بهبود از ۷۷ روز پرتنش می‌آید …»; L160–166 already explains calm weights ≈ static weights (\cref{tab:ensemble-weights}).
- 4-7 L77: «بهبود به روزهای پرتنش محدود است: تمام بهبود از ۷۷ روز پرتنش می‌آید …»
- 5-1 L48–49: «تمام بهبود بر ۷۷ روز پرتنش متمرکز است … و اثرش بر ۶۵۱ روز آرام عملاً صفر است»
- 5-5 L19–20: «تمام بهبود بر روزهای پرتنش متمرکز است و بر روزهای آرام عملاً صفر است.»

**(c) SHAP "independently" confirms the regime result**
- 4-6 L204: «دو تحلیل مستقل، یکی بر پایه زیان پیش‌بینی و دیگری بر پایه …»
- 4-7 L84–85: «تحلیل \lr{SHAP} در \cref{sec:4-6} از راهی کاملاً مستقل همین را تأیید می‌کند»
- 5-1 L64: «یافته از مسیری کاملاً مستقل از آزمون‌های آماری به همان نتیجه‌ای می‌رسد …»
- 5-5 L21–22: «تحلیل تفسیرپذیری نیز از مسیری مستقل به همان‌جا رسید …»
- Abstracts: no "independent" wording (FA 42–44 / EN 23–25 state the D-1 share rise only).

**(d) D-1 price SHAP increase of ۷۶٫۵٪**
- 4-6 L182: «اهمیت قیمت محقق‌شده روز قبل در شرایط پرتنش \fnum{76.5} درصد افزایش می‌یابد …»
- 4-7 L103: same sentence, with \fnum{3.4833} → \fnum{6.1471}.

**(e) "no advantage of deep learning over the tuned linear model"**
- 5-1 L41: «… در این پیکربندی، یادگیری عمیق مزیتی قابل‌دفاع بر یک …»
- 5-1 L71: «برتری یادگیری عمیق بر خط‌مبناهای خطی قوی در این پیکربندی اثبات‌پذیر نبود.»
- 5-5 L44: «همچنین نشان داده نشد که یادگیری عمیق در این پیکربندی بر یک مدل خطی تنظیم‌شده مزیت …»
- 4-7 L45–51 (RQ1 answer, already scoped); 4-2 L104 (already scoped); 4-1 L53 (framing).

**(f) Lago et al.'s LEAR rows "do not reproduce"**
- 4-5-2 L16: «… یک یافته بازتولیدپذیری گزارش …»
- 4-5-2 L94: «سطرهای \lr{DNN} به‌طور کامل بازتولید می‌شوند …»
- 4-5-2 L98: «سطرهای \lr{LEAR} بازتولید نمی‌شوند: \lr{LEAR Ensemble} در جدول مقاله \fnum{3.955} است اما …»
- 3-6 L158–159: «… که بازتولیدی نزدیک با همان پروتکل و همان داده است.» (LEAR 1092 only; different claim)

**(g) "all p-values corrected / no uncorrected p quoted"**
- 3-5 L162: «… یک‌طرفه و تصحیح‌شده‌اند، و هیچ‌جا مقدار تصحیح‌نشده نقل نمی‌شود.» (printed p.46)
- 4-1 L36–38: «قید سوم آن است که تمام \lr{p}-مقدارها تصحیح‌شده‌اند: هیچ مقدار تصحیح‌نشده‌ای در این …»
- 4-5 L19: «\lr{p}-مقدارهای تصحیح‌نشده در هیچ جای این فصل …» (printed p.71–72)
- 1-4 L23 and 2-9 L17: «آزمون معناداری آماری تصحیح‌شده» (ambiguous HAC vs multiplicity).
- Contradiction risk: Table 4-5 (4-5-1 L68) and 4-7 L38 print raw and Holm p side by side.

**(h) «۲۱ آزمون مستقل»**
- 3-5 L166: «… ماتریسی هفت‌در‌هفت از مقایسه‌های زوجی گزارش می‌کند، که ۲۱ آزمون مستقل …»

**(i) "all p-values are one-sided"**
- 3-5 L162: «… یک‌طرفه و تصحیح‌شده‌اند …»
- 4-5 L21: «\item آزمون‌ها یک‌طرفه‌اند. در هر جدول، \lr{p} احتمال آن است که مدل سطر …»

**(j) SARIMAX exception "cannot be attributed to noise"**
- 4-4 L65: «این نتیجه را نمی‌توان به نوفه نسبت داد، زیرا توضیحی ساختاری دارد.»

**(k) "deliberately formulated" sentence**
- 4-4 L96: «پرسش پژوهشی نیز عامدانه چنان صورت‌بندی شده بود که چنین استثنایی بخشی از پاسخ آن …»
- Also 4-7 L141: «پرسش عامدانه دوبخشی صورت‌بندی شده بود تا چنین استثنایی بخشی از پاسخ آن باشد.»

## Pre-registration record (`logs/decisions.md`)

- **2026-07-11, "Gameplan decision: Plan A / Plan B" (L131):** records the PLAN
  to build "regime-aware ensemble weighting (calm/spike weight sets switched on
  the 84.04 EUR/MWh threshold)". It states no hypothesis, no test, no
  direction, no α and no calm/stressed split. The threshold it names was
  superseded on 2026-08-04 (L898).
- **2026-08-04, "DM test resolves the regime-aware ensemble" (L1002):** the
  first record of the test, written on the day it was run, with the result.
  The all/stressed/calm split appears here for the first time, alongside its
  p-values. It is therefore NOT pre-registered; it was added with the result.
  The same entry already notes the calm null is "partly mechanical" (L1053–1058).
- **2026-08-31, "Research questions adopted; adversarial examiner pass" (L3653,
  quoted L3692–3697):** declares the confirmatory family retroactively: "Logged
  here on 2026-07-11, when the regime-aware ensemble did not yet exist and no
  ensemble had been scored on test (v1.0-results is 2026-08-04), so it cannot
  have been selected on outcomes." The 2026-07-11 entry supports "the
  hypothesis predates the ensemble"; it does not support "the test, its
  direction or its α were fixed before evaluation".
- **Direction of the one-sided DM tests:** fixed by code, not by a log entry.
  `src/evaluation/metrics.py` (diebold_mariano / diebold_mariano_hac) and
  `src/evaluation/results.py::dm_matrix` (L77–78): cell [row, col] is the
  one-sided p that the ROW model is more accurate, and the matrix carries both
  directions for every pair. The convention docstring was corrected on
  2026-08-05 (code unchanged). For regime-aware vs static the tested direction
  (regime-aware better) is the design intent of 2026-07-11, but no entry fixes
  it in writing before 2026-08-04.

## exog_2 in the OOD serving data

Yes. `data/raw/live_ood_de.csv` (committed, v1.1-ood) carries `exog_2` for every
cached hour (4,343 rows, same span as exog_1), and the frozen
`reports/tables/feature_support.csv` ALREADY contains an exog_2 row from the
same diagnostic: live/train mean ×2.715, 20.9 % of served values outside the
training range, histogram overlap 0.49 (0.87 after rescaling). The thesis text
reports only the exog_1 row.

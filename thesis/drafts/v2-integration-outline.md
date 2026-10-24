# v2 integration outline: retraining and live forecasting in the thesis

Status: OUTLINE. No prose written yet. Show it to the supervisor before drafting.
Every number below comes from tag `v2.0-results` (logs/decisions.md 2026-10-20 b).
Quote from those files, never from this outline.

## Constraints

- **Page budget.** The body already prints 1-104 against a 100-page budget
  (page_ledger 2026-09-21). v2 must fit in about 6 net pages, so the edits to
  existing sections should be near-neutral (replace text rather than add to it).
- **The frozen v1 numbers are not touched.** Chapters 3-4 and the OOD table in 5-2
  stay byte-identical in substance. v2 is an extension measured against v1.1-ood, and
  every v2 table says so in its caption.
- **One file is one approval unit** (WRITING_HANDOFF.md 1.5). The new section gets
  its own file under sections/.
- **Writing conventions.** Use `\lr{}` for Latin, Persian digits and the thesis-fa-latex
  skill. Commit locally and never push.

## Placement decision

v2 is a results section, so it goes in chapter 4 as **4-9**, after the RQ answers. The
outline already anticipated this: "if results warrant more space, move to a new 4-x
subsection". 5-2 keeps the OOD failure as the frozen finding and forward-references
4-9 for the fix. Keeping the problem and the fix in separate sections stops a reader
from reading the two result sets as one.

4-8 is now the physical-ablation section (2026-10-23 power-engineering thread).

Alternative, if the supervisor prefers chapter 4 frozen: put it in 5-3 as an expanded
tool section. That is weaker, because it presents research results as a tool description.

## New: 4-9 بازآموزی و پیش‌بینی زنده با داده ENTSO-E (نسخه ۲) [~5pp]

File: `sections/4-9-v2-live.tex`.

1. **انگیزه و طرح (½p).**
   - The OOD test (5-2) left one question open: is the gap permanent, or is it a
     fixable train/serve mismatch?
   - Three suspected causes, each named before testing:
     - D1: UTC hours fed to local-time models.
     - D2: national load where the models were trained on Amprion load.
     - D3: level drift since 2017.
   - Data: ENTSO-E (pre-approved source), snapshot with sha256 provenance.
   - Windows, fixed before any score: validation 2025-07..12, test 2026-01-08..09-30
     (266 days common to all rows).

2. **نردبان تشخیصی (1½p).** Table: rung by model rMAE (`reports/tables/live_ladder.tex`).
   Figure: the ladder, regime-aware ensemble per rung (**new figure, to be exported**).
   - Rungs:
     - R0: frozen models, served data as-is.
     - R1a: + local time.
     - R1b: + Amprion load from ENTSO-E.
     - R2: + causal bias correction.
     - R3: rolling recalibration with frozen hyperparameters.
   - Key reading: R1b gets *worse* (1.706). Fixing D2 removes a mismatch that had
     been partly offsetting D3, so the causes cannot be fixed one at a time.
   - R2 → 0.897, R3 → 0.373. Each improving step is significant at p < 0.001 (DM,
     `live_ladder_dm.csv`). Drift (D3) is the dominant cause, and the models are not
     broken.
   - State plainly that R4 (re-tuning) was not pursued, with the reason from
     decisions 2026-10-16 (e, h).

3. **انتخاب مدل سرویس‌دهی (½p).**
   - Pre-registered rule: lowest cross-fitted validation MAE among servable rungs.
   - Pick: R3 regime-aware ensemble (val 10.745).
   - Disclose that the mean ensemble is better on test (0.365 vs 0.373) and was
     *not* re-selected, because test never chooses.

4. **پیش‌بینی پیشاپیش (ex-ante) در برابر shadow (1p).**
   - R3x drops next-day wind/solar, which is not published before the auction:
     rMAE 0.540 vs 0.373.
   - Frame the gap as the cost of real information availability, not as a model weakness.
   - Rolling 80% band coverage: 76.5% (shadow) and 73.7% (ex-ante). Both are slightly
     under nominal, so say so.

5. **سقف اطلاعات و متغیرهای اضافه (1p).**
   - Test D (realized inputs): 0.416, *worse* than R3 LEAR (0.397). There is no input
     headroom.
   - R5 (national and residual load): validation gain, no significant test gain. Not
     adopted.

6. **جمع‌بندی بخش (½p).**
   - Served v1: MAE 75.61, rMAE 1.961. v2 shadow: MAE 14.38, rMAE 0.373, from
     `reports/live_eval.md`.
   - One sentence on what this means for RQ "model generalization" (assumption 4).

## Edits to existing sections (replace text, don't add)

| Section | Change | Net pages |
|---|---|---|
| 4-1 intro | Point 4 (line 56: "models trail naive on live data"): add "and 4-9 shows the gap closes after recalibration". Add 4-9 to the roadmap paragraph. | 0 |
| 4-7 RQ answers | Line 157 (OOD): one sentence pointing to 4-9. Do not change any RQ answer, because those rest on v1. | 0 |
| 5-1 summary | One sentence for the v2 result. | +¼ |
| 5-2 limitations | Keep the OOD table and text. Add a v2 limitations paragraph (below). Compress elsewhere to stay inside 2pp. | +½ |
| 5-3 PriceCast | Line 55 says the model is "fixed at 31 Dec 2017" on Energy-Charts. Rewrite for v2: ENTSO-E, weekly refit, ex-ante and shadow, forecasts are write-once after issue, daily price cross-check. Update the screenshot. Leave out the cloud migration (unfinished). | 0 |
| 5-4 future work | The "conditional retraining and bias correction" item is now done: shorten it to a pointer to 4-9. New items: longer live record, regime-aware band calibration, a 15-minute product. | 0 |
| 5-5 conclusion | Contribution 2 (OOD diagnosis): add one clause that the diagnosis was tested and confirmed in 4-9. | 0 |
| 3-3 data | One sentence plus a footnote naming ENTSO-E as the v2 source and pointing to 4-9. No new subsection. | 0 |
| Abstracts (FA/EN) | One sentence each, after supervisor approval. | 0 |

## v2 limitations paragraph (for 5-2)

1. **Wind/solar level gate failed.** ENTSO-E wind+solar runs +6.3% vs the reference
   (decision 2026-10-15 c/d). It was used by author decision, and the ex-ante
   variant avoids it.
2. **Price-series correction.** The first v2 run scored against ENTSO-E A44 sequence 2,
   not the official SDAC price. Everything was re-run on SDAC under rules
   pre-registered before the re-score (2026-10-17 c/d, 10-18 a). All conclusions held.
3. **Repeated test scoring.** Each rung was scored on the same test window, and the
   SDAC re-run scored it again. Selection never used test, but the reader should know.
4. **Live record.** The live track record is weeks long and not cited. Evidence is
   the test window and the 273-day backtest.

## Figures and tables to export (export-results skill)

- **Table:** ladder rMAE (exists, `reports/tables/live_ladder.tex`). Check the caption
  convention.
- **Table:** v2 summary (served shadow / ex-ante / v1 as served / R3 mean / test D),
  built from `reports/live_eval.md`. **New .tex needed.**
- **Figure:** ladder chart. **New.**
- **Figure:** PriceCast v2 screenshot for 5-3. **New** (replaces the current one).

## Order of work

1. Supervisor approval of this outline (placement and ~6pp).
2. Export the 2 tables and 2 figures.
3. Draft 4-9, the one new file, as its own approval unit.
4. Make the edits to the existing sections, one file at a time.
5. Rebuild the PDF and check the page count, then do the ledger entry.
6. Slides last: 2-3 main and 4 backups, reusing the 4-9 figures.

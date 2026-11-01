# What's left — prioritized checklist

Generated 2026-08-05, last refreshed **2026-10-30**. The single
actionable list; `NEXT_SESSION.md` is the context handoff and
`thesis/page-quota.md` is the pace tracker.

> **Current state (refreshed 2026-10-30).** The thesis is written and compiles
> to 181 PDF pages; the body is printed pp. 1–142 (chapters 1–5, PDF pp. 16–157),
> including the new section 4-9 (power-system reading of forecast error, printed
> from p. 120). Audit fixes M1–M5 and the power-engineering integration are
> applied and committed locally; what remains is review and approval, not
> writing or code. Versioned builds: `Thesis_wiring/versions/` (VERSIONS.md).
>
> The 2026-08-30 schedule snapshot this file used to open with (week-8 dates,
> "0 of 100 pages written") is obsolete and was removed on 2026-10-30; see git
> history for it.

---

## P0 — Blocking. Do before writing the sections they gate.

- [x] **Thesis audit 2026-10-27 (`Thesis_wiring/thesis_audit_report.md`).**
      M4 core-method citations — 9c00759. M3 dataset-shift literature — 3c6c756.
      M1 naive is a similar-day variant of the Lago rule — 7103707 (thesis),
      1dd62c8 (docstring/config). M5 regime-aware gain concentrated in
      Jan–Feb 2017, post-hoc B6 + figure 19 — ff39399. M2 abstracts — 4d9a26a.
      Minors: 2579551, 2c7efad. Details: `logs/decisions.md` 2026-10-27.

- [x] **Table 2-1 (tab:gap): per-cell notes instead of checkmarks** — f0b276b
      (three cells corrected from the source PDFs). `logs/decisions.md` 2026-10-27 (b).

- [x] **Power-engineering integration (docs/audit/thesis_pe_integration +
      thesis_remaining_work + abstract_trim).** b8 diagnostics, tests, figures
      20–21 — b6036e7. Macros and generated tables (incl. b8f weights) —
      9ba4bc1. Section 4-9 — d7ae3f8. Edits to 4-2, 4-5-1, 3-8, 4-7, 1-4, 1-5,
      5-1/5-2/5-4/5-5 and glossary — 8af1f1e. Abstracts trimmed, one-page gate
      passes — f0e2fe5. Details: `logs/decisions.md` 2026-10-30.

- [ ] **Author approval of the 2026-10-25, 2026-10-27 and 2026-10-30 units.**
      Every unit from the power-engineering thread, the audit fixes, Table 2-1
      and section 4-9 is logged `UNREVIEWED by author` in `thesis/APPROVALS.md`.

- [ ] **Supervisor review of both abstracts** (changed 2026-10-25, 10-27 and
      10-30; EN and FA kept aligned).

- [ ] **Hand-check three bibliography entries added without a DOI check:**
      Holm 1979 (JSTOR), LightGBM 2017 (NeurIPS proceedings), Newey–West 1987
      end page (JSTOR). Flagged in the references.bib block header.

- [x] **Add the SHAP source paper to the bibliography.** *(Closed — verified
      2026-10-27: `lundberg_unified_2017` is in the working bib and cited in 4-6;
      `2-6-xai.tex` has no `[NEEDS CITATION]` left. TreeSHAP itself,
      `lundberg_local_2020`, added by audit M4.)* `references.bib` has
      **no entry for SHAP at all** (searched 2026-09-02), although SHAP is a
      named deliverable and section 4-6 rests entirely on it. Section
      `2-6-xai.tex` carries a `[NEEDS CITATION]` marker in its place. Add via
      Zotero, not by hand — the `.bib` and the export are already out of sync.
      Also add at least one source on feature-attribution limits under
      correlated features, since chapter 4 discusses exactly that.

- [x] **Add dataset-shift literature to the bibliography.** *(Closed 2026-10-27
      by audit M3, commit 3c6c756: Quiñonero-Candela 2008, Moreno-Torres 2012,
      Shimodaira 2000, Gama 2014, cited in 2-9 and 5-2.)* Zero entries on
      covariate shift, dataset shift, concept drift or domain adaptation.
      After the §10.3 finding, chapter 5's central mechanism claim has no
      support in chapter 2 — the discussion makes a claim the literature
      review never armed, which is the first thing an examiner reading the
      two together will find. Three to five canonical anchors close it.
      Marked `[NEEDS CITATION]` in `2-9-gap.tex`.

- [x] **Empty or replace the back-matter glossary.** *(Closed — verified
      2026-10-27: `dicen2fa.tex`/`dicfa2en.tex` now hold the project's own terms.)* `dicen2fa.tex` /
      `dicfa2en.tex` still ship the template's own tutorial vocabulary
      ("Quotient graph", "Reducible", "Vector space" — Finsler geometry) and
      it renders in the compiled PDF.

- [x] **Reconcile RQ1–RQ3 wording with the approved proposal.** *(Closed
      2026-11-01, author decision: the current wording in
      `sections/1-3-questions.tex` is final, no reconciliation needed, and there
      is no RQ5. See `logs/decisions.md` 2026-11-01.)* Was: no longer
      blocking: a defensible working set is adopted in
      `thesis/WRITING_HANDOFF.md` §7, each bounded to the frozen evidence
      with an explicit "not a claim" line. Sections **1-3** and **4-7** can
      be drafted now; check the wording against the proposal at review and
      rule then on whether the OOD result becomes RQ5.
- [ ] **Apply the §16A examiner-pass findings when drafting.** One is
      mandatory: LSTM vs LightGBM (raw p = 0.0405) must NOT be called
      significant — Holm-corrected 0.1215 over the 21-test family. Declare
      the confirmatory/exploratory family split in 3-5.
- [ ] **Calibrate `words_per_page`** in `configs/schedule.yaml` (currently a
      placeholder 250). Put one section into the Amirkabir docx, divide its
      word count by the pages it actually occupied, set the real value.
      Until then the drafts estimate is noise.

## P1 — The writing. 93% of the remaining work.

Order follows dependency: chapters 3 and 4 wait on nothing because every
number and figure they need is frozen.

### Chapter 3 — روش تحقیق (37pp) · target Aug 5–17

- [ ] 3-1 مقدمه — 1pp
- [ ] 3-2 فرضیات بنیادی — 3pp · the six formal assumptions. Address the honest
      tension: the OOD result challenges assumptions (4) generalization and
      (5) stable market conditions.
- [ ] 3-3-1 بنچمارک EPEX-DE — 3pp · train/test spans, price statistics,
      negative-price counts
- [ ] 3-3-2 داده زنده Energy-Charts — 2pp · CC BY 4.0 attribution required
- [ ] 3-3-3 تحلیل اکتشافی داده — 3pp · figures 01–09 already exported
- [ ] 3-4 مهندسی ویژگی — 7pp · the 247 columns; why `exog_*_D0` is legal
- [ ] 3-5 چارچوب اعتبارسنجی و معیارها — 4pp · **draft exists**:
      `thesis/drafts/3-5-evaluation-framework.md`. Includes why not MAPE.
- [ ] 3-6 مدل‌های پایه — 4pp · **draft exists**:
      `thesis/drafts/3-6-baseline-models.md`
- [ ] 3-7-1 LightGBM — 3pp
- [ ] 3-7-2 LSTM — 4pp
- [ ] 3-8 مدل ترکیبی — 3pp · threshold is **62.6989**, label is **stressed**.
      Disclose that ensemble weights were fitted on the members' tuning window.

### Chapter 4 — نتایج و تحلیل (29pp) · target Aug 18–28

- [ ] 4-1 مقدمه — 1pp
- [ ] 4-2 نتایج ساعتی — 6pp
- [ ] 4-3 نتایج روزانه — 5pp
- [ ] 4-4 مستقیم در برابر تجمیعی — 2pp · RQ4: aggregation wins for LEAR-LASSO,
      LightGBM, LSTM; SARIMAX is the exception
- [ ] 4-5 آزمون دیبولد-ماریانو — 3pp · HAC-corrected only. LSTM vs LEAR-LASSO
      is a **tie** (p=0.404).
- [ ] 4-6 تفسیرپذیری SHAP — 8pp · largest section. Figures 10–15 exported.
      Lead finding: `price_D-1` +77% under stress.
- [ ] 4-7 پاسخ به سؤالات پژوهش — 4pp · answers in HANDOFF §6;
      follow the §16A wording rules (nulls as findings, Holm where required)

**→ 66pp by Aug 28, clearing the 60pp partial review on Aug 31 with slack.**

### Chapter 5 — جمع‌بندی (10pp) · target Aug 29 – Sep 1

- [ ] 5-1 جمع‌بندی نتایج — 2pp
- [ ] 5-2 محدودیت‌ها — 2pp · the OOD stress test lives here
- [ ] 5-3 ابزار PriceCast — 2pp · needs the screenshot in P2
- [ ] 5-4 پیشنهادها — 2pp
- [ ] 5-5 نتیجه‌گیری نهایی — 2pp

### Chapters 1 and 2 (24pp) · target Sep 2–7

- [ ] 1-1 انگیزه و اهمیت — 2pp
- [ ] 1-2 بیان مسئله — 1pp
- [ ] 1-3 سؤالات پژوهش — 1pp · RQs adopted, HANDOFF §7
- [ ] 1-4 نوآوری‌ها — 1pp
- [ ] 1-5 ساختار پایان‌نامه — 1pp
- [ ] 1-6 محدوده و مفروضات — 1pp
- [ ] 2-1 … 2-8 — ~2pp each across the 8 Zotero subcollections
- [ ] 2-9 شکاف پژوهشی و جایگاه کار — 2pp

> ⚠ **The one scheduling risk worth acting on.** Chapter 2 is 17pp and is the
> *only* chapter that depends on nothing frozen — it needs literature, not
> results. Leaving it until Sep 2–7 concentrates 24pp into the final 6 days at
> ~4pp/day, above the average pace, right before the full-draft review.
> **Recommendation:** start the chapter-2 reading and note-taking now, in
> parallel, on days when the results chapters stall. It is the only work that
> can be moved earlier without waiting on anything.

### Ongoing

- [ ] Log pages daily: `./.venv/Scripts/python.exe scripts/page_quota.py --add N --note "3-3"`
      The tracker warns if the ledger goes 2 days stale.

## P2 — Small and closable. An hour each, at most.

- [x] **Thesis 5-3 screenshot** → `reports/figures/16_pricecast_screenshot.pdf` (Persian view, vector; `scripts/capture_pricecast.py`).
      Done 2026-08-05 (commit `12e4075`): captured with both the accuracy
      warning and the forecast-vs-actual chart in frame, plus the sidebar
      showing the cached-demo source and 173 forecastable days.
- [x] **Decide the week-7 pre-freeze reproducibility check.** Decided: run it
      late. Done 2026-08-07 — fresh venv, fresh benchmark download, naive exact
      match and LEAR-LASSO matching within 1e-12 over all 728 origins. Logged in
      `logs/decisions.md` as a sanity check explicitly *not* a pre-freeze gate,
      since it ran after the 08-04 freeze.
- [x] **Fix the stale data-source test table** in `logs/decisions.md`. Done
      2026-08-06. Note the scope was wider than this item stated: **four** rows
      carried `Scheduled`, not one. Rows 4, 8/11 and 11 were all already
      satisfied (2026-07-28, 2026-08-04 `v1.1-ood`, 2026-08-05 `3cee0a0`) and
      now cite their evidence; row 7 is resolved by the reproducibility check
      below.

- [x] **Promote the seed-ensemble result** (added 2026-08-20). Was reachable
      only from a commit message, with its prediction frames gitignored on one
      disk. Now: frames committed, `reports/tables/seed_ensemble.{csv,tex}`
      exported for new thesis section 4-5-2, numbers pinned by
      `tests/test_seed_ensemble_table.py`, branch merged to `main`. Kept
      SUPPLEMENTARY — no re-freeze, no frozen table touched.
      See `logs/decisions.md` 2026-08-20.

## P3 — Unscheduled deliverables. Decide *when*, not *whether*.

- [ ] **English journal article.** An approved deliverable with **no slot
      anywhere in the 12-week plan**. Assign one — realistically after the
      full draft, in the Sep 8–27 window.
- [ ] **`defense/` assets.** Directory is empty, also unscheduled. Same window.
      Confirm defense format/duration and whether a live demo is permitted (the
      cached-demo mode exists so PriceCast cannot fail on the day).

## P4 — Optional. My recommendation is to decline.

- [ ] **France stretch** (`dataset='FR'`). Config change only, but it produces a
      second results set needing its own tables, DM tests and prose, and it
      competes directly with 3pp/day. Logged as third priority from the start,
      "skip unless genuinely ahead". Being ahead *on code* is not the same as
      being ahead — the writing is at zero.
- [ ] **Skill observation backlog** — 22 open, never reviewed. Worth an hour
      someday, not ahead of pages.

---

## Done — for reference, not action

- [x] Data verification, EDA, feature pipeline, evaluation framework
- [x] All five models + static and regime-aware ensembles
- [x] Week-5 checkpoint → Plan B leads
- [x] Walk-forward results, hourly + daily, direct + aggregated
- [x] Diebold–Mariano with HAC correction and bootstrap cross-check
- [x] **`v1.0-results` freeze** (2026-08-04, 19 days early)
- [x] **`v1.1-ood`** OOD stress test on live 2026 data
- [x] Debug sweep: ~30 defects closed test-first; suite 122 → 189
- [x] **SHAP interpretability, section 4-6** (2026-08-05, 19 days early)
- [x] **PriceCast MVP**, week-11 live-path test closed (2026-08-05, ~6 weeks early)
- [x] Page quota configured and tracked
- [x] Writing handoff, numbers verified against the frozen tables
- [x] Everything pushed to GitHub; both freeze tags on the remote

### Added since the 2026-08-05 generation

- [x] **Power-engineering thread in the thesis** (2026-10-25, branch
      `thesis/power-engineering`, local only). New 2-2 power-system section, 3-4
      physical features, 4-8 physical ablation + appendix ه, chapters 1-5 reframed
      with `\powerreading` paragraphs, 15 citations resolved by hand. Body 1-134.
      **Author to do:** read and approve the units (APPROVALS.md 2026-10-25),
      confirm kirschen/denholm/delarue page refs, supervisor check of abstracts.
- [x] **Power-engineering physical features** + `v1.2-physical-features` tag.
      Six-block ablation with significance testing; merged to `main` 2026-08-29.
- [x] **Ablation controls.** B5's spike gain survived three refutation attempts
      (penalty artefact, year interaction, scrambled-year control) — see
      `logs/decisions.md` 2026-08-27..29.
- [x] **Benchmark reproducibility gap closed** (2026-08-29). `data/raw/DE.csv`
      pinned with a sha256 provenance record and `-text` in `.gitattributes`;
      the tags themselves ship no benchmark data, which is now stated in the
      provenance and pinned by `tests/test_benchmark_provenance.py`.
- [x] **MVP results dashboard** (2026-08-30, branch `mvp-dashboard`). Offline,
      self-contained, Persian/RTL; consumer-only over byte-pinned copies of the
      frozen ablation cache. Pinned by `tests/test_dashboard_generator.py`.
- [x] **Full technical checkup** (2026-08-30). 481 tests green, no frozen
      artifact modified since `v1.0-results`, no debt markers in the tree.

Suite: **481 tests** (474 offline + 7 network), 0 skipped. Working tree clean.
Run it with the project interpreter — `./.venv/Scripts/python.exe -m pytest`.
A bare `python` resolves to the Windows Store build, which lacks `lightgbm`
and fails collection on 16 modules.

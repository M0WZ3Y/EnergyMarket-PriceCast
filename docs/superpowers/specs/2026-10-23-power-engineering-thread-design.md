# Power-engineering thread through the thesis: design

Date: 2026-10-23. Status: approved in conversation and awaiting spec review. No
prose has been written. Commit locally and **never push**: this is thesis
documentation (CLAUDE.md, Publishing rule).

## 1. Problem

The thesis is an electrical/power-engineering MSc, but its prose barely shows it.
Across all 42 section files (`thesis/latex/Latex template 2018/sections/`), a search
for merit order, residual load, ramping, scarcity, coupling/interconnection,
curtailment, unit commitment and inertia returns **7 hits**. The physics is already
in the work, but the text never names it:

- The stress threshold (62.6989 EUR/MWh) is a scarcity regime, but it is described
  only statistically.
- Negative prices come from must-run and inflexible generation. The thesis treats
  them as a metric problem (no MAPE) and stops there.
- The SHAP finding that `price_D-1` matters more under stress reflects operation on
  the steep part of the supply curve. The physical reading is never given.
- The OOD drift was caused by the 2021-22 gas and carbon shock shifting the merit
  order. The thesis attributes it to "level drift" without giving the mechanism.

A complete power-engineering study is also **frozen and missing from the thesis**:
the `v1.2-physical-features` work (logs/decisions.md 2026-08-27 .. 08-29). It
includes a nine-mechanism price-formation map (8 of 9 buildable), six physical
feature blocks, residual load, and a pre-registered ablation with DM and Holm tests.
The only mention of it is a tag name in WRITING_HANDOFF.md.

## 2. Goal and decisions already taken

- **Scope: the full thread** (user, 2026-10-23). This covers reframing the existing
  sections, adding the ablation as a new results section, adding a power-system
  background section to chapter 2, and making the connections visibly emphasized.
- **Page budget: no limit** (user, 2026-10-23). The body may grow past 104pp.
  The approach is the **backbone thread**: the vocabulary is defined once in
  chapter 2, built on in chapter 3, tested in chapter 4 and reflected on in
  chapter 5. Every later mention cross-references its definition. A standalone
  power-engineering chapter was considered and rejected because it reads as
  bolted on.

## 3. Hard constraints

1. **No frozen number changes.** `v1.0-results`, `v1.1-ood`,
   `v1.2-physical-features` and `v2.0-results` are read-only. Every number in the
   new prose is quoted from a tagged artifact or from an export generated from one.
   Nothing is ever retyped from this spec or from decisions.md prose.
2. **The ablation is not rerun.** Exports *read* `data/ablation_cache/o80_c990*/`
   (the persisted prediction CSVs: baseline, B1..B6, ALL, plus the AIC/BIC variants)
   and recompute only metrics and DM tests from those predictions. If the recomputed
   numbers do not match decisions.md 2026-08-29 exactly, stop and investigate. Do
   not publish either version.
   **Which cache backs which table must be settled first.** There are three
   directories:
   - `o80_c990/` holds the single-block variants;
   - `o80_c990_aic/` holds the pairwise B1+X variants and is the run made after
     the 2026-08-29 "re-tuning confound" correction;
   - `o80_c990_bic/` holds the criterion check.

   The plain `o80_c990/` may be the superseded pre-correction run. Map each
   decisions.md table to its cache directory before exporting, and log the
   mapping. Reuse the cache loader in `scripts/build_dashboard_data.py` (the
   dashboard is already a pinned consumer of this cache) and
   `scripts/run_full_physical_ablation.py` rather than writing a new reader.
3. **One file is one approval unit** (WRITING_HANDOFF.md 1.5). Each new or edited
   `.tex` file is a separate commit.
4. **Farsi conventions.** Load the `thesis-fa-latex` skill before any prose. It
   covers the `\lr{}` rule for Latin text and numerals, Persian digits, the
   template fixes, and where the frozen numbers live. Use `persian-writing` for
   register (formal academic).
5. **Citations.** Do not hand-edit `references.bib`; the P0 rule is "via Zotero".
   Missing sources get a `[NEEDS CITATION]` marker plus an entry in the candidate
   list (section 9), which the author adds through Zotero.
6. **Honesty carries over.** The thread must not overstate what the physical work
   showed. The ablation's main result is that only B1 (ramp) significantly helps.
   Most mechanisms are physically real but add nothing measurable on this window.
   That is a finding and must be stated as one, in line with the §16A rule of
   reporting nulls as findings.

## 4. Component A: new background section in chapter 2 (~5pp)

- **File:** `sections/2-1b-power-system.tex`, `\label{sec:power-system}`.
  Inserted in `chapter2.tex` immediately after `2-1-reviews`. Labels are named
  rather than numbered, so the inserted section shifts the printed numbers of
  2-2..2-9 but breaks no `\cref`. The printed numbers are hard-coded in
  `thesis/outline.md` and possibly in prose; audit them with
  `grep -n "۲-[۲-۹]\|2-[2-9]"` after the insert.
- **Title:** سازوکار شکل‌گیری قیمت در سیستم قدرت
- **Content, in this order:**
  1. The day-ahead auction as a dispatch problem: the supply stack, short-run
     marginal cost (SRMC), uniform marginal pricing.
  2. **Merit-order effect:** zero-marginal-cost renewables shift the stack
     rightward and depress price.
  3. **Residual load** (load minus wind and solar) as the quantity that fixes the
     marginal unit.
  4. **Inflexibility and negative prices:** must-run units, minimum-load and
     start-up costs, subsidy-driven renewable bids.
  5. **Scarcity and ramping:** the steep top of the stack, the cost of ramping
     thermal units, and the evening ramp after the solar ramp-down.
  6. **Fuel and carbon:** SRMC = fuel/efficiency + emission factor × EUA price.
     This anticipates the 2021-22 shock used in 5-2.
  7. **Coupling and the German system:**
     - SDAC/EUPHEMIA and the 12:00 CET gate closure;
     - the DE-AT-LU bidding zone until 2018-10-01, DE-LU after;
     - four TSO control areas, which is why `exog_1` is Amprion load;
     - the Energiewende and the nuclear phase-out.
- **Figure (new, schematic, no data):** a merit-order supply stack with two demand
  levels and a renewable shift. It is drawn by a script under `scripts/`, exported
  through the `export-results` skill to `reports/figures/`, and carries no results.
- **Glossary:** every first-use term goes into `dicfa2en.tex` / `dicen2fa.tex`.
  This also closes the P0 item "template glossary still ships Finsler-geometry
  vocabulary": replace the template entries rather than append to them.

## 5. Component B: methods subsection in 3-4 (~2pp)

- **File:** edit `sections/3-4-features.tex`, adding a final subsection
  ویژگی‌های فیزیکی سیستم قدرت with `\label{sec:3-4-physical}`.
- **Content:**
  - **The nine-mechanism map** (`src/features/price_formation.py`,
    `src/features/audit.py`): which mechanisms are buildable from the sanctioned
    information set, and why clean spark and dark spreads are not (TTF and API2 are
    Montel-licensed; Ember is derived data and therefore a citation, not a source).
  - **The six blocks and the mechanism each targets:**

    | Block | Mechanism |
    |---|---|
    | B1 | ramp / residual-load gradient |
    | B2 | explicit merit-order position |
    | B3 | carbon / fuel switching |
    | B4 | market coupling |
    | B5 | reserve margin / scarcity proxy, `_proxy` named |
    | B6 | storage / hydro |

  - **Residual load:**
    - correlation with price 0.689, against 0.611 for load and −0.389 for
      wind+solar (source: decisions 2026-08-27);
    - the honest scale note: Amprion *zonal* load against *national* wind+solar,
      so residual load is negative in 9.9% of hours. This was deliberately left
      uncorrected rather than invented away.
  - **Information-set discipline:**
    - the pinned snapshot with sha256 provenance (`data/raw/physical/`);
    - the leakage guard (`src/features/leakage_guard.py`);
    - the no-network test.
  - **The ablation protocol:**
    - the intersection-of-origins rule (2177 → 1819 rows);
    - single-block variants, then pairwise "B1+X vs B1" variants;
    - DM with Holm correction over the 56-test per-regime family;
    - the mechanism-target regimes (`src/evaluation/regimes.py`);
    - the pre-registered coupling hypothesis (commit `8d48f41`).

## 6. Component C: new results section 4-8 (~4pp) plus an appendix

- **File:** `sections/4-8-physical-ablation.tex`, `\label{sec:physical-ablation}`.
  Inserted in `chapter4.tex` after `4-7-rq-answers`.
- **Renumbering:** the v2 section planned as 4-8 in
  `thesis/drafts/v2-integration-outline.md` becomes **4-9**. Update that outline in
  the same commit as this section is first inserted.
- **Content:**
  1. **Headline:** B1 (ramp) is the only block that is significantly better than
     the baseline. ALL is not separable from B1.
  2. **Pairwise results:** no block adds anything on top of B1 (all p ≥ 0.23 raw,
     1.000 Holm). The blocks are weak on their own, not merely crowded out inside
     ALL.
  3. **Coupling (B4), two separate claims:**
     - the pre-registered misspecification diagnosis was confirmed: the
       re-encodings recovered 59% and 78% of the damage on the coupling-stress
       regime;
     - the mechanism still contributes nothing measurable on this window.
  4. **B5 spike anomaly:** the gain survived three refutation attempts (penalty
     artefact, year interaction, scrambled-year control).
  5. **Significance testing prevented a wrong claim:** B1+coupling_split shows
     −1.1% MAE at p = 0.229.
  6. **Physical reading:** why ramping is the mechanism the benchmark's three
     series can actually express, and the others mostly cannot. Each needs a
     feed the sanctioned set lacks: fuel prices, outages, NTC.
- **New tables** (export-results skill, generated from the cache):
  - `reports/tables/physical_ablation.{csv,tex}`: single-block variants, with
    columns, MAE, Δ vs baseline, p raw, p Holm;
  - `reports/tables/physical_ablation_pairwise.{csv,tex}`.
- **New figure:** per-regime ΔMAE, block × mechanism-target regime, as a diverging
  heatmap.
- **Appendix:** a new `\section` in `appendix1.tex` holding:
  - the full per-regime table;
  - the AIC/BIC criterion check (decisions 2026-08-29: "B1 vs ALL gap widens
    under BIC");
  - the coupling re-encoding table;
  - the three B5 controls;
  - a one-paragraph disclosure of the harness reference defect (commit
    `01e6b91`) and why no conclusion depended on it.
- **Tests:** pin the exported numbers in `tests/test_physical_ablation_table.py`,
  following the existing `tests/test_seed_ensemble_table.py` pattern.

## 7. Component D: reframing existing sections (replace text where possible)

Every edit points back to `\cref{sec:power-system}` and changes no number:

| File | Change |
|---|---|
| 1-1 motivation | Open with the physical problem: a system that must balance every hour, with growing variable renewables and inflexible units. Price is the signal of that balance. |
| 1-2 problem | Name what makes this hard physically: residual-load volatility, negative prices, scarcity spikes. |
| 1-4 contributions | New contribution: a mechanism-level test of which power-system drivers carry forecastable information (4-8). |
| 1-5 structure | Add 2-1b and 4-8, and move v2 to 4-9. |
| 1-6 scope | Name the excluded mechanisms (clean spreads, outages, NTC) and why. |
| 2-9 gap | Most EPF work treats exogenous inputs as black-box regressors. Gap: testing them mechanism by mechanism. |
| 3-2 assumptions | Physical reading of assumption 4 (generalization) and assumption 5 (stable market conditions): a stable merit order means stable fuel and carbon prices and a stable plant fleet. |
| 3-3-1 benchmark | `exog_1` = Amprion control-area load; zone history DE-AT-LU / DE-LU. |
| 3-3-3 EDA | The hourly profile as physics (07:00 load ramp, midday solar depression, evening peak); negative-price hours as inflexibility events. |
| 3-8 ensemble | The 62.6989 threshold as an operational scarcity regime, i.e. the steep part of the stack. Its definition stays statistical (validation-only rule), and the physical reading is offered as interpretation only. |
| 4-2 hourly | Error by hour read against the ramp periods. |
| 4-6 SHAP | `price_D-1` +77% under stress, read as operation on the steep stack. Load and wind/solar signs, read as the merit-order effect. |
| 4-7 RQ answers | No RQ answer changes. One cross-reference to 4-8. |
| 5-1 summary | One paragraph for the mechanism study. |
| 5-2 limitations | OOD drift explained as the 2021-22 gas and EUA shock moving the SRMC stack. Limits of the zonal-load / national-RES mismatch. |
| 5-4 future work | Outages, NTC and reservoir data (via ENTSO-E); clean spreads if licensed data is ever approved; 15-minute products. |
| 5-5 conclusion | Close on the power-system reading. |
| Abstracts (FA/EN) | One sentence each, last, after the supervisor has read the new sections. |

## 8. Making it visibly emphasized

- **A recurring run-in paragraph,** «\textbf{خوانش سیستم قدرت.}», closes each
  results subsection in 4-2, 4-3, 4-4, 4-6 and 4-8, and the OOD part of 5-2. It
  holds 2-5 sentences giving the physical interpretation and a `\cref` back to
  `sec:power-system`. Define it once as a macro in `commands.tex`
  (`\powerreading`) so the styling is uniform and can be changed in one place.
- **First-use bolding:** each power-system term is `\textbf{}`'d at its first use
  only (in 2-1b), with its English term `\lr{}` in parentheses and a glossary
  entry. Later uses are plain text, so bold stays meaningful.

## 9. Citation candidates (author adds via Zotero and verifies each)

These are needed for 2-1b and the reframing. They are suggestions to verify, not
verified references:
- a power-system economics textbook (e.g. Kirschen & Strbac, *Fundamentals of
  Power System Economics*);
- the canonical merit-order-effect papers for Germany (e.g. Sensfuß et al.
  2008; Cludius et al.);
- the market value of variable renewables (Hirth 2013);
- negative prices and inflexibility in Germany (e.g. Nicolosi 2010);
- the SDAC/EUPHEMIA algorithm description (NEMO Committee public documentation);
- the 2021-22 European energy crisis and its electricity-price effects (a review);
- still-open P0 items that this thread depends on: the SHAP source paper and the
  dataset-shift anchors.

## 10. Order of work

1. **Exports:** ablation tables, regime heatmap, merit-order schematic, plus
   tests. Verify the recomputed ablation numbers against decisions 2026-08-29
   before anything else.
2. **`commands.tex` macro** plus the glossary replacement.
3. **2-1b**, the new background section.
4. **3-4** physical subsection.
5. **4-8** plus the appendix section. Update the v2 outline (4-8 → 4-9).
6. **Reframing edits**, one file per commit, in chapter order 1 → 5. Abstracts
   last.
7. **Rebuild** with XeLaTeX. Check for undefined refs, the printed section-number
   audit, and the new page count. Then add a `thesis/page_ledger.csv` entry
   (post-task reconciliation rule).
8. **Log** a dated `logs/decisions.md` entry for the thread and its scope
   decisions. Update `CHECKLIST.md`, which is stale since 2026-08-30.

## 11. Verification

- `./.venv/Scripts/python.exe -m pytest` stays green, including the new table
  tests.
- `git diff v1.2-physical-features -- data/ablation_cache` is empty. The same
  holds for every frozen artifact under each tag.
- The XeLaTeX build has zero undefined references and zero `??`.
- `grep "NEEDS CITATION"` lists exactly the open markers, and each one is matched
  by a candidate in section 9.
- Every number in the new prose traces to a table/CSV file. Spot-check each by
  grepping the number in `reports/tables/`.
- Nothing is pushed. `git status` shows the branch ahead of its remote only by
  local commits.

## 12. Out of scope

- No new models and no new feature blocks. The ablation is not rerun.
- No change to any RQ answer or frozen result.
- The v2 section (now 4-9) has its own outline and approval path.
- France and Nord Pool remain declined.

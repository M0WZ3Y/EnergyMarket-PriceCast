# Citations TODO

**UNVERIFIED — check each in Zotero before adding.**

Every `[NEEDS CITATION]` marker in the thesis body has one line here:
file:line → claim → candidate source. The candidates are suggestions from the
2026-10-23 power-engineering spec (§9). None has been read for this purpose, so
none may be cited until the author has confirmed in the PDF that the source
makes the claim. Do not hand-edit `references.bib`; add through Zotero.
When a marker is resolved, delete its line here and replace the marker with
`\cite{key}` (or rewrite the sentence if the source does not support it).

Paths are relative to `thesis/latex/Latex template 2018/`.

## sections/1-2-problem.tex

- sections/1-2-problem.tex:27 → near scarcity the marginal unit sits on the steep top of the supply curve, so a small residual-load forecast error becomes a large price error (same steep-top claim as 2-1b-power-system.tex:192) → Kirschen & Strbac

## sections/2-1b-power-system.tex (prints as 2-2)

- sections/2-1b-power-system.tex:60 → under perfect competition, uniform-price auction clearing and centralised economic dispatch give the same dispatch → Kirschen & Strbac, *Fundamentals of Power System Economics*
- sections/2-1b-power-system.tex:91 → the merit-order effect has been quantified empirically for Germany → Sensfuß, Genoese & Ragwitz (2008); Cludius et al. (2014)
- sections/2-1b-power-system.tex:93 → as the wind/solar share grows, the price that wind/solar receives in its own high-output hours falls → Hirth (2013), market value of variable renewables
- sections/2-1b-power-system.tex:151 → a thermal unit cannot run stably below a technical minimum, so at low demand it either produces at least that minimum or shuts down, and sells the minimum even at a negative price while shutdown costs more → Kirschen & Strbac
- sections/2-1b-power-system.tex:159 → start-up/shut-down cost and minimum down-time can make staying online at a negative price for a few hours cheaper than cycling the unit → Kirschen & Strbac; Nicolosi (2010)
- sections/2-1b-power-system.tex:169 → must-run units (district-heating CHP, ancillary services) stay online for reasons other than the power price → Nicolosi (2010); Kirschen & Strbac
- sections/2-1b-power-system.tex:174 → under per-MWh support, a renewable producer keeps generating while market price + support stays positive, even at negative prices → Nicolosi (2010)
- sections/2-1b-power-system.tex:192 → the top of the merit order is high-SRMC peaking plant (open-cycle gas turbines, oil), so the curve is steep there → Kirschen & Strbac
- sections/2-1b-power-system.tex:214 → evening ramp: solar falls while evening load stays high, so residual load rises quickly and thermal units must ramp up → Hirth (2013) or a German residual-load study (to be identified)
- sections/2-1b-power-system.tex:225 → under the EU ETS a generator surrenders one allowance (EUA) per tonne of CO2 emitted → Kirschen & Strbac, or the EU ETS Directive 2003/87/EC
- sections/2-1b-power-system.tex:233 → SRMC = fuel price / efficiency + emission factor × EUA price → Kirschen & Strbac
- sections/2-1b-power-system.tex:240 → coal/lignite emit more CO2 per MWh than gas, so a carbon price rise can reorder coal and gas in the merit order (fuel switching) → Kirschen & Strbac; a fuel-switching study (to be identified)
- sections/2-1b-power-system.tex:249 → the 2021-22 rise in German day-ahead prices was driven mainly by sharp gas and carbon price increases → one review of the 2021-22 European energy crisis (to be identified)
- sections/2-1b-power-system.tex:296 → Germany's gradual nuclear phase-out → an official source (Atomgesetz amendment) or a review of the Energiewende (to be identified)

Not used, but listed in spec §9 for this section: the NEMO Committee
EUPHEMIA public description. SDAC/EUPHEMIA claims in 2-2 currently rest on
`trebbien_explainable_2023` (thesis pp. 7, 9, 13-14), which describes them;
the primary source could be added alongside it.

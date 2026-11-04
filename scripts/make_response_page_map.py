"""Regenerate Thesis_wiring/RESPONSE_LETTER_PAGE_MAP.md for the current thesis build.

    python scripts/make_response_page_map.py --old-commit e701b38

"Old" = the column the map at --old-commit printed as "New" (the 2026-10-02 build).
"New" = the current build in thesis/latex/Latex template 2018/: .aux labels for tables,
figures, sections and appendices; the .toc for chapter ranges; the PDF's named
destinations (equation.C.N) for equation numbers and pages; PDF text (NFKC-normalised,
spaces and ZWNJ removed) for unnumbered headings and paragraph openings. Nothing is
estimated: an anchor that cannot be found aborts the run.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import pymupdf

REPO = Path(__file__).resolve().parents[1]
TEX = REPO / "thesis" / "latex" / "Latex template 2018"
OUT = REPO / "Thesis_wiring" / "RESPONSE_LETTER_PAGE_MAP.md"
ABJAD = dict(zip("abcdefghij", ["الف", "ب", "ج", "د", "ه", "و", "ز", "ح", "ط", "ی"]))


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("ی", "ي").replace("ک", "ك").replace("ى", "ي")
    return re.sub(r"[\s\u200c\u200f\u200e\u0640\u064b-\u0652]", "", s)


def dash(num: str) -> str:
    """'4\\mbox  {-}12' -> '4-12'."""
    return re.sub(r"\\mbox\s*\{-\}", "-", num).strip()


def brace_args(s: str, n: int) -> list[str]:
    """The first n balanced {...} groups of s."""
    out, i = [], 0
    while len(out) < n:
        i = s.index("{", i)
        depth, j = 0, i
        while True:
            depth += {"{": 1, "}": -1}.get(s[j], 0)
            if depth == 0:
                break
            j += 1
        out.append(s[i + 1:j])
        i = j + 1
    return out


class Build:
    def __init__(self) -> None:
        self.pdf = pymupdf.open(TEX / "AUTthesis.pdf")
        self.labels: dict[str, tuple[str, str]] = {}
        for aux in TEX.glob("*.aux"):
            for line in aux.read_text(encoding="utf-8").splitlines():
                m = re.match(r"\\newlabel\{([^}@]+)\}\{", line)
                if m and not m.group(1).startswith("footdir"):
                    args = brace_args(line[m.end():], 2)  # {number}{page}, numbers may hold \mbox {-}
                    self.labels[m.group(1)] = (args[0], args[1])
        self.toc = re.findall(r"\\contentsline \{(\w+)\}\{(.*)\}\{([^}]*)\}\{([^}]*)\}%",
                              (TEX / "AUTthesis.toc").read_text(encoding="utf-8"))
        self.lot = []  # (number, caption, page)
        for line in (TEX / "AUTthesis.lot").read_text(encoding="utf-8").splitlines():
            if line.startswith(r"\contentsline {table}"):
                entry, page = brace_args(line[len(r"\contentsline {table}"):], 2)
                num = brace_args(entry[entry.index(r"\numberline") + len(r"\numberline"):], 1)[0]
                self.lot.append((num, entry, page))
        self.first_body = next(i for i, p in enumerate(self.pdf) if p.get_label() == "1" and i > 10)
        self.text = [norm(p.get_text()) for p in self.pdf]
        self.dest = {k: v["page"] for k, v in self.pdf.resolve_names().items() if k.startswith("equation.")}

    def plabel(self, i: int) -> str:
        lab = self.pdf[i].get_label()
        return ABJAD.get(lab, lab)

    def label(self, key: str, kind: str = "") -> str:
        if key not in self.labels:
            raise SystemExit(f"label not found: {key}")
        num, page = self.labels[key]
        num = dash(num)
        return f"{kind} {num}, p.{page}".strip() if kind else f"p.{page}"

    def eq(self, ch: int, n: int) -> str:
        key = f"equation.{ch}.{n}"
        if key not in self.dest:
            raise SystemExit(f"equation not found: {key}")
        return f"({ch}-{n}), p.{self.plabel(self.dest[key])}"

    def find(self, query: str, front: bool = False, last: bool = False) -> str:
        q = norm(query)
        rng = range(0, self.first_body) if front else range(self.first_body, len(self.pdf))
        hits = [i for i in rng if q in self.text[i]]
        if not hits:
            raise SystemExit(f"text not found ({'front' if front else 'body'}): {query}")
        return f"p.{self.plabel(hits[-1] if last else hits[0])}"

    def lot_caption(self, fragment: str) -> str:
        for num, cap, page in self.lot:
            if fragment in cap:
                return f"Table {dash(num)}, p.{page}"
        raise SystemExit(f"table caption not found: {fragment}")

    def chapter_range(self, ch: int) -> str:
        chapters = [(t, p) for kind, t, p, _ in self.toc if kind == "chapter"]
        starts = [int(p) for t, p in chapters if p.isdigit()]
        this = next(int(p) for t, p in chapters if t.startswith(rf"\numberline {{{ch}}}"))
        nxt = min(s for s in starts if s > this)
        return f"pp.{this}–{nxt - 1}"

    def toc_page(self, title: str) -> int:
        return int(next(p for kind, t, p, _ in self.toc if kind == "chapter" and t == title))


def old_rows(commit: str) -> tuple[list[list[str]], str]:
    text = subprocess.run(["git", "show", f"{commit}:Thesis_wiring/RESPONSE_LETTER_PAGE_MAP.md"], cwd=REPO,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout
    rows = []
    main = text.split("## New items")[0]
    for line in main.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[0] not in ("Item", "---"):
            rows.append(cells)
    return rows, text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old-commit", required=True)
    ap.add_argument("--build-name", default="v13")
    args = ap.parse_args()
    b = Build()
    rows, _ = old_rows(args.old_commit)

    bib_first = b.toc_page("کتاب‌نامه")
    bib_last = b.toc_page("پیوست") - 1
    if norm("کتاب‌نامه") not in b.text[b.first_body + bib_last - 1]:
        raise SystemExit("bibliography last page check failed")
    new_of = {  # keyed by (item, what) exactly as the old map prints them
        ("1.1", "Table الف-۱"): b.label("tab:app-lgbm-params", "Table"),
        ("1.1", "Table الف-۲"): b.label("tab:app-lstm-params", "Table"),
        ("1.1", "Table ب-۱"): b.label("tab:app-packages", "Table"),
        **{("1.2", f"Equation (۲-{fa})"): b.eq(2, n + 4)
           for fa, n in zip("۳۴۵۶۷۸", range(3, 9))},
        ("1.2", "Paragraph after the LSTM equations"): b.find("تقسیم کار میان این اجزا روشن است"),
        ("1.2", "List of symbols"): b.find("فهرست نمادها", front=True),
        ("1.3", "Defense form"): b.find("صورت جلسه دفاع", front=True),
        ("1.4", "Persian abstract"): b.find("چکیده", front=True),
        ("1.4", "5-2 «سازوکار شناسایی‌شده برای افت عملکرد», renamed «ناهماهنگی تعریف بار در خط لوله سرویس‌دهی»"):
            b.find("ناهماهنگی تعریف بار در خط لوله سرویس‌دهی"),
        ("1.4", "5-2 new «تحلیل تکمیلی پس از تثبیت: مقیاس‌بندی دوباره بار»"):
            b.find("تحلیل تکمیلی پس از تثبیت: مقیاس‌بندی دوباره بار"),
        ("1.4", "Section 5-5 (opening paragraphs)"): b.label("sec:5-5"),
        ("1.4", "5-5 «دامنه اعتبار نتایج پژوهش»"): b.find("دامنه اعتبار نتایج پژوهش", last=True),
        ("1.4", "Figure 5-1"): b.label("fig:pricecast", "Figure"),
        ("1.5", "Persian abstract"): b.find("چکیده", front=True),
        ("1.5", "English Abstract"): f"p.{b.plabel(next(i for i in range(len(b.pdf)) if b.pdf[i].get_text().lstrip().startswith('Abstract')))}",
        ("1.6", "Equation (۲-۲) with ∇"): b.eq(2, 6),
        ("1.6", "DM equation (۳-۵)"): b.eq(3, 5),
        ("1.6", "List of symbols"): b.find("فهرست نمادها", front=True),
        ("1.7", "3-6 scaling paragraph (start)"): b.find("از آنجا که ستون‌های ماتریس ویژگی"),
        ("1.7", "3-6 sensitivity paragraph"): b.find("این تبدیل به‌جای استانداردسازی متعارف نمره"),
        ("1.7", "Appendix ج (first page)"): b.label("app:sensitivity"),
        ("1.7", "Table ج-۱"): b.label("tab:app-sens-metrics", "Table"),
        ("1.7", "Table ج-۲"): b.label("tab:app-sens-dm", "Table"),
        ("1.8", "Section 4-6 title"): b.label("sec:4-6"),
        ("1.8", "4-6 scope «پرسش‌های تحلیل و دامنه اعتبار آن»"): b.find("پرسش‌های تحلیل و دامنه اعتبار آن"),
        ("1.9", "Transformer paragraph in 2-4"): b.find("معماری‌های مبتنی بر توجه و دلیل انتخاب"),
        ("1.10", "Bibliography first page"): f"p.{bib_first}",
        ("1.10", "Bibliography last page"): f"p.{bib_last}",
        **{("1.11", f"Figure 4-{k}"): b.label(lab, "Figure") for k, lab in enumerate(
            ["fig:shap-global", "fig:shap-beeswarm", "fig:shap-hour", "fig:shap-regime",
             "fig:shap-horizon", "fig:shap-waterfall"], start=1)},
        ("1.11", "SHAP table (cited as Table 4-11)"): b.label("tab:shap-importance", "Table"),
        ("1.12", "Figure 5-1"): b.label("fig:pricecast", "Figure"),
        ("1.13", "Figure 2-1"): b.label("fig:lit-map", "Figure"),
        ("1.13", "Table 2-1"): b.label("tab:gap", "Table"),
        ("2.1", "Section 4-2"): b.label("sec:4-2"),
        ("2.1", "Section 4-5-1"): b.label("sec:4-5-1"),
        ("2.1", "Section 4-6"): b.label("sec:4-6"),
        ("2.2", "3-2 «فرض یکم: ایستایی»"): b.find("فرض یکم: ایستایی"),
        ("2.2", "5-2 «ارزیابی مجدد فرضیات بنیادی پژوهش»"): b.find("ارزیابی مجدد فرضیات بنیادی پژوهش", last=True),
        ("T", "Table: hourly accuracy"): b.label("tab:hourly-results", "Table"),
        ("T", "Table: daily accuracy"): b.label("tab:daily-results", "Table"),
        ("T", "Table: direct vs aggregated"): b.label("tab:direct-vs-agg", "Table"),
        ("T", "Table: DM p-values"): b.lot_caption("مقدارهای خام آزمون"),
        ("T", "Table: Holm–Bonferroni"): b.label("tab:dm-holm", "Table"),
        ("T", "Table: regime split"): b.label("tab:dm-regime", "Table"),
        ("T", "Table: block bootstrap"): b.label("tab:dm-bootstrap", "Table"),
        ("T", "Table: vs Lago et al."): b.label("tab:lago-comparison", "Table"),
        ("T", "Table: DM vs published"): b.label("tab:dm-lago", "Table"),
        ("T", "Table: LSTM seed averaging"): b.label("tab:seed-ensemble", "Table"),
        ("T", "Table: SHAP by family"): b.label("tab:shap-importance", "Table"),
        ("T", "Table: OOD on live data"): b.label("tab:ood-stress", "Table"),
        ("T", "Table: rolling bias correction"): b.label("tab:ood-recal", "Table"),
        ("2.3", "Register pass: chapter 3"): b.chapter_range(3),
        ("2.3", "Register pass: chapter 4"): b.chapter_range(4),
        ("2.3", "Register pass: chapter 5"): b.chapter_range(5),
    }
    out_rows, seen = [], set()
    for item, what, _old_old, old_new, _status in rows:
        key = (item, what)
        if key not in new_of:
            raise SystemExit(f"no resolver for old row {key}")
        seen.add(key)
        old = re.sub(r"\s*\(renamed\)", "", old_new)
        new = new_of[key]
        out_rows.append((item, what, old, new, "same" if old == new else "changed"))
    if set(new_of) - seen:
        raise SystemExit(f"resolvers without an old row: {set(new_of) - seen}")

    pages = len(b.pdf)
    body_last = b.toc_page("کتاب‌نامه") - 1
    extra = [
        ("Section 2-2 «سازوکار شکل‌گیری قیمت در سیستم قدرت» (power-system background)", b.label("sec:power-system")),
        ("Figure: merit-order schematic", b.label("fig:merit-order", "Figure")),
        ("Table: RQ4 DM tests, two-sided, Holm (post-hoc)", b.label("tab:rq4-dm", "Table")),
        ("Figure: cumulative regime-aware gain", b.label("fig:regime-cumgain", "Figure")),
        ("4-6 selection-effect paragraph (ratio −0.15)", b.find("این یافته را باید در کنار تعریف رژیم خواند")),
        ("Section 4-8: physical-feature ablation", b.label("sec:physical-ablation")),
        ("Section 4-9: power-system reading of forecast error", b.label("sec:4-9")),
        ("Section 4-10: economic value", b.label("sec:4-10")),
        ("Table: OOD feature support, exog_1 and exog_2", b.label("tab:ood-support", "Table")),
        ("Appendix د (post-hoc tables)", b.label("app:posthoc")),
        ("Appendix ه (physical features, merit order by year, generation mix)", b.label("app:physical")),
    ]
    old_meta = re.search(r"- \*\*New\*\* = (.*)", old_rows(args.old_commit)[1]).group(1).replace("the current ", "")
    lines = [
        "# Response letter: old → new page and table map",
        "",
        f"Generated by `scripts/make_response_page_map.py` from the {args.build_name} build; nothing estimated.",
        "",
        f"- **Old** = the build this map previously called New: {old_meta}",
        f"- **New** = the {args.build_name} build (`thesis/latex/Latex template 2018/AUTthesis.pdf`, "
        f"{pages} pp, body 1–{body_last}).",
        "",
        "Sources: `.aux` labels for tables, figures, sections and appendices; the `.toc` for chapter "
        "ranges and the bibliography; the PDF's named destinations (`equation.C.N`) for equation numbers "
        "and pages; PDF text for unnumbered headings and paragraph openings. Front-matter pages use the "
        "printed letters (الف, ب, …).",
        "",
        "Rows run in the supervisor's order (`Thesis_wiring/supervisor revision.docx`, item numbers "
        "section.item; every item 1.1–1.13 and 2.1–2.3 has at least one row). **T** rows are other "
        "chapter-4/5 tables the letter may cite. The **What** column keeps the numbering the letter "
        "uses; **New** gives the current number where it changed.",
        "",
        "Why things moved: section 2-2 (power-system background, with four equations and the "
        "merit-order schematic as the new Figure 2-1) was inserted in chapter 2, so later chapter-2 "
        "equations and figures renumber; chapter 4 gained sections 4-8 to 4-10 and the regime "
        "cumulative-gain figure; appendices د and ه were added.",
        "",
        "| Item | What | Old | New | Status |",
        "|---|---|---|---|---|",
    ]
    lines += [f"| {' | '.join(r)} |" for r in out_rows]
    lines += ["", "## Items added since the old build (the letter does not cite them)", "",
              "| What | New |", "|---|---|"]
    lines += [f"| {w} | {p} |" for w, p in extra]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    changed = sum(r[4] == "changed" for r in out_rows)
    print(f"wrote {OUT.relative_to(REPO)}: {len(out_rows)} rows ({changed} changed), {len(extra)} added items")


if __name__ == "__main__":
    main()

"""Count register patterns in the thesis body (final-fixes brief, Part B).

    python tools/register_counts.py logs/register_counts_before.json
    python tools/register_counts.py logs/register_counts_after.json --list   # also print every hit

Counts are per group: chapters 1-2 (sections/1-*, 2-*) and chapters 3-5
(sections/3-*, 4-*, 5-*), comments stripped, captions included. Front matter
(fa_title.tex) is reported as a third group for the dash and question rules.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "thesis", "latex", "Latex template 2018")

PATTERNS = {
    "em dash —": r"—",
    "en dash –": r"–",
    "، نه (contrast tail)": r"،\s*نه\s",
    "یعنی": r"(?<![؀-ۿ])یعنی(?![؀-ۿ])",
    "پروژه": r"پروژه",
    "ادعا (all forms)": r"ادعا",
    "صرفاً": r"صرفاً",
    "دقیقاً": r"دقیقاً",
    "اساساً": r"اساساً",
    "واقعاً": r"واقعاً",
    "می‌گردد/گردید (not بازمی‌گردد)": r"(?<!باز)می‌گردد|(?<![؀-ۿ‌])گردید",
    "مخزن": r"مخزن",
    "مصنوع (not هوش مصنوعی)": r"مصنوع(?!ی)",
    "در کد": r"در کد(?![؀-ۿ])",
    "در خود کد": r"در خود کد",
    "اجرای برنامه": r"اجرای برنامه",
    "آزمون خودکار": r"آزمون خودکار",
    "آزمون یکپارچه": r"آزمون یکپارچه",
    "sha256": r"sha256",
    "اثر انگشت": r"اثر\s?‌?انگشت",
    "دفتر تصمیمات": r"دفتر تصمیمات",
    "سر باز می‌زند": r"سر\s*باز\s*می‌زند",
}
GROUPS = {
    "chapters 1-2": ["sections/1-*.tex", "sections/2-*.tex"],
    "chapters 3-5": ["sections/3-*.tex", "sections/4-*.tex", "sections/5-*.tex"],
    "front matter": ["fa_title.tex"],
}


def strip_comments(text: str) -> str:
    return re.sub(r"(?m)(?<!\\)%.*$", "", text)


def main() -> None:
    out_path = sys.argv[1]
    listing = "--list" in sys.argv
    result = {}
    for group, pats in GROUPS.items():
        files = sorted(f for p in pats for f in glob.glob(os.path.join(ROOT, p)))
        counts = {k: 0 for k in PATTERNS}
        for f in files:
            lines = strip_comments(open(f, encoding="utf8").read()).splitlines()
            for i, line in enumerate(lines, 1):
                for k, pat in PATTERNS.items():
                    n = len(re.findall(pat, line))
                    if n:
                        counts[k] += n
                        if listing:
                            print(f"{k} | {os.path.relpath(f, ROOT)}:{i} | {line.strip()[:110]}")
        result[group] = counts
    json.dump(result, open(out_path, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    width = max(len(k) for k in PATTERNS)
    print(f"{'pattern':{width}s}  " + "  ".join(f"{g:>13s}" for g in GROUPS))
    for k in PATTERNS:
        print(f"{k:{width}s}  " + "  ".join(f"{result[g][k]:13d}" for g in GROUPS))


if __name__ == "__main__":
    main()

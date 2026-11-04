"""Gate T (v09): the printed cell values of a table, read back from the thesis PDF.

    python scripts/check_table_values.py PDF PAGE_LABEL [--out FILE.json]

Finds the booktabs rules on the page (thin horizontal rectangles or lines at
least 200 pt wide), takes every word between the rule under the header (the
second rule) and the last rule, and keeps the tokens that contain a digit
(Persian or Latin) or a minus/times sign: those are the cell values. Rows are
grouped by baseline and ordered top to bottom; tokens inside a row are ordered
by x. Two runs whose value lists are equal printed the same numbers.
"""
from __future__ import annotations

import argparse
import json
import re

import pymupdf

DIGIT = re.compile(r"[0-9۰-۹−×<]")


def rules(page) -> list[float]:
    ys = []
    for d in page.get_drawings():
        r = d["rect"]
        # y > 90 pt skips the running-header rule at the top of the page
        if r.width >= 200 and r.height <= 1.5 and r.y0 > 90:
            ys.append(round((r.y0 + r.y1) / 2, 1))
    return sorted(set(ys))


def table_values(pdf: str, label: str) -> list[list[str]]:
    doc = pymupdf.open(pdf)
    page = doc[[p.get_label() for p in doc].index(label)]
    ys = rules(page)
    if len(ys) < 3:
        raise SystemExit(f"found {len(ys)} rules on page {label}; not a booktabs table page")
    top, bottom = ys[1], ys[-1]
    words = [w for w in page.get_text("words") if top < (w[1] + w[3]) / 2 < bottom and DIGIT.search(w[4])]
    rows: list[list[tuple[float, str]]] = []
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        yc = (w[1] + w[3]) / 2
        # 5 pt: keeps a raised exponent (x10^-5) with its row; rows are ~11 pt apart
        if rows and abs(rows[-1][0][0] - yc) < 5:
            rows[-1].append((yc, w))
        else:
            rows.append([(yc, w)])
    return [[w[4] for _, w in sorted(r, key=lambda t: t[1][0])] for r in rows]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("label")
    ap.add_argument("--out")
    a = ap.parse_args()
    vals = table_values(a.pdf, a.label)
    if a.out:
        json.dump(vals, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for row in vals:
        print(" | ".join(row))

"""Convert numbers in the Persian thesis text to Persian digits (author's request, 2026-09-29).

    python tools/fa_digits.py            # dry run: counts and every distinct rewrite
    python tools/fa_digits.py --apply    # rewrite the files in place

Replaces the old numeral rule (decimals as Latin digits inside \\lr{}). Every
change is a form change; no value is retyped:

  \\lr{3.8988}             -> \\fnum{3.8988}             prints ۳٫۸۹۸۸
  \\lr{+0.1643}            -> \\fnum{+0.1643}
  \\lr{\\textbf{3.5569}}    -> \\textbf{\\fnum{3.5569}}
  \\lr{52{,}416}           -> \\fnum{52,416}             prints ۵۲٬۴۱۶
  \\lr{7.04e-08}           -> $7.04\\times10^{-8}$       math digits are Persian
  \\lr{$\\le$4.8e-06}       -> $\\le 4.8\\times10^{-6}$
  \\lr{1e-3}               -> $10^{-3}$
  \\lr{1/2.553 = 0.392}    -> $1/2.553 = 0.392$

Left in Latin on purpose (names and code, not quantities): software versions
(3.11.9), identifiers such as LEAR 1092, D-1, L1, CO2, exog\\_1, sha256,
CC BY 4.0, v1.1-ood. Comments are never touched. English files (en-abstract,
en_title, references) are not in the file list.
"""
from __future__ import annotations

import argparse
import glob
import os
import re
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "thesis", "latex", "Latex template 2018")
FILES = (sorted(glob.glob(os.path.join(ROOT, "sections", "*.tex")))
         + [os.path.join(ROOT, f) for f in ("fa_title.tex", "appendix1.tex", "list-of-symbols.tex",
                                            "taid.tex", "acknowledgement.tex")])

NUM = r"[+-]?\d+(?:\.\d+)?"
LR = re.compile(r"\\lr\{((?:[^{}]|\{[^{}]*\})*)\}")


def convert_inner(inner: str) -> str | None:
    if re.fullmatch(NUM, inner):
        return rf"\fnum{{{inner}}}"
    m = re.fullmatch(rf"\\textbf\{{({NUM})\}}", inner)
    if m:
        return rf"\textbf{{\fnum{{{m.group(1)}}}}}"
    m = re.fullmatch(r"(\d+)\{,\}(\d{3})", inner)
    if m:
        return rf"\fnum{{{m.group(1)},{m.group(2)}}}"
    m = re.fullmatch(rf"(\$\\le\$)?({NUM})e(-?)(\d+)", inner)
    if m:
        le, mant, sign, exp = m.groups()
        power = rf"10^{{{sign}{int(exp)}}}"
        core = power if mant == "1" else rf"{mant}\times{power}"
        return "$" + (r"\le " if le else "") + core + "$"
    if re.fullmatch(r"[\d./= +\-]+", inner) and "=" in inner:
        return f"${inner}$"
    return None


def split_comment(line: str) -> tuple[str, str]:
    m = re.search(r"(?<!\\)%", line)
    return (line, "") if m is None else (line[: m.start()], line[m.start():])


def convert_text(text: str, log: Counter) -> str:
    out = []
    in_versions = False  # table ب-۱ lists software versions: identifiers, kept Latin
    for line in text.splitlines(keepends=True):
        body, nl = (line[:-2], "\r\n") if line.endswith("\r\n") else \
                   (line[:-1], "\n") if line.endswith("\n") else (line, "")
        code, comment = split_comment(body)
        if r"\label{tab:app-packages}" in code:
            in_versions = True
        elif in_versions and r"\end{tabular}" in code:
            in_versions = False
        if in_versions:
            out.append(line)
            continue

        def repl(m):
            new = convert_inner(m.group(1))
            if new is None:
                return m.group(0)
            log[(m.group(0), new)] += 1
            return new

        out.append(LR.sub(repl, code) + comment + nl)
    return "".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    total, kept = Counter(), Counter()
    for f in FILES:
        if not os.path.exists(f):
            continue
        raw = open(f, encoding="utf8", newline="").read()
        log = Counter()
        new = convert_text(raw, log)
        for line in new.splitlines():
            code, _ = split_comment(line)
            kept.update(x for x in LR.findall(code) if re.search(r"\d", x))
        if log:
            print(f"{os.path.relpath(f, ROOT)}: {sum(log.values())} rewrites")
            total.update(log)
            if args.apply:
                open(f, "w", encoding="utf8", newline="").write(new)
    print(f"\nTOTAL {sum(total.values())} rewrites, {len(total)} distinct")
    kinds = Counter("sci/math" if new.startswith("$") else "bold" if new.startswith(r"\textbf")
                    else "thousands" if "," in new else "number" for (_, new) in total.elements())
    print("by kind:", dict(kinds))
    for (old, new), n in sorted(total.items()):
        if new.startswith("$") or new.startswith(r"\textbf") or "," in new:
            print(f"  {n:3d}  {old}  ->  {new}")
    print("\nleft in \\lr{} (Latin on purpose):", sorted(kept))


if __name__ == "__main__":
    main()

#!/usr/bin/env bash
# Exact text check: rebuild in a temp folder with table headers printed once
# (repeated headers are the only text the PDF adds), then compare every
# Persian letter, Persian digit and ZWNJ against the Markdown.
set -e
PY="${PY:-../../.venv/Scripts/python.exe}"
XELATEX="${XELATEX:-/c/Program Files/MiKTeX/miktex/bin/x64/xelatex.exe}"
HERE="$(pwd)"
T="$(mktemp -d)"
cp -r fonts figures defense_pack.tex "$T/"
python -I md2tex.py بسته_آمادگی_دفاع.md "$T/body.tex" --headers-once
(cd "$T" && "$XELATEX" -interaction=nonstopmode -halt-on-error defense_pack.tex > /dev/null \
         && "$XELATEX" -interaction=nonstopmode -halt-on-error defense_pack.tex > /dev/null)
"$PY" check_text.py بسته_آمادگی_دفاع.md "$T/defense_pack.pdf"
rm -rf "$T"

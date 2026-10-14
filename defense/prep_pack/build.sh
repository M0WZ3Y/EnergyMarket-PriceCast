#!/usr/bin/env bash
# Rebuild defense_pack.pdf from the Markdown. Run from this folder.
set -e
XELATEX="${XELATEX:-/c/Program Files/MiKTeX/miktex/bin/x64/xelatex.exe}"
python -I md2tex.py بسته_آمادگی_دفاع.md body.tex
"$XELATEX" -interaction=nonstopmode -halt-on-error defense_pack.tex > /dev/null
"$XELATEX" -interaction=nonstopmode -halt-on-error defense_pack.tex > /dev/null
grep "Output written" defense_pack.log
echo "missing characters: $(grep -c 'Missing character' defense_pack.log || true)"
echo "overfull boxes:     $(grep -c 'Overfull' defense_pack.log || true)"

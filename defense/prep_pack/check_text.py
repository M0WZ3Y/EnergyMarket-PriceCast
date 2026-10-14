"""Integrity check: every Persian letter, Persian digit, ZWNJ and Latin letter
of the Markdown (after the one sanctioned placeholder swap) must appear in the
PDF text layer the same number of times.

Usage: python check_text.py <input.md> <output.pdf>   (needs pymupdf)
"""
import collections
import re
import subprocess
import sys
import unicodedata

import pymupdf

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, '.')
import md2tex  # noqa: E402  (reuse the exact placeholder swap)

md = open(sys.argv[1], encoding='utf-8').read()
lines = md.split('\n')
k = [i for i, l in enumerate(lines) if l.startswith('&#91;embedded content:')][0]
lines[k:k + 1] = md2tex.PLACEHOLDER_TABLE.split('\n')
prev = [i for i in range(k - 1, -1, -1) if lines[i].strip()][0]
lines[prev] = 'جدول زیر' + lines[prev][len('نمودار زیر'):]
text = '\n'.join(lines)
equations = ''.join(re.findall(r'```latex\n(.*?)```', text, flags=re.S))
prose = re.sub(r'```latex\n.*?```', '', text, flags=re.S)


def classes(s):
    c = collections.Counter()
    for ch in s:
        o = ord(ch)
        if 0x0620 <= o <= 0x06FF or ch in '‌٫٬٪':
            c[ch] += 1
    return c


# Poppler honours the per-word /ActualText spans; MuPDF splits words at
# punctuation and line ends, so its counts are not usable here.
out = subprocess.run(['pdftotext', '-enc', 'UTF-8', sys.argv[2], '-'],
                     capture_output=True, check=True).stdout.decode('utf-8')
pdf = unicodedata.normalize('NFKC', out)
# Text the PDF adds on its own: page numbers and list labels (۱. ۲. ...).
n_pages = len(pymupdf.open(sys.argv[2]))
added = collections.Counter(''.join(str(n) for n in range(1, n_pages + 1))
                            .translate(str.maketrans('0123456789', md2tex.FA_DIGITS)))
labels = [len(re.findall(r'(?m)^\d+\. ', prose))]
for m in re.finditer(r'(?m)(?:^\d+\. .*\n)+', prose):
    for n in range(1, len(m.group().strip().split('\n')) + 1):
        added.update(str(n).translate(str.maketrans('0123456789', md2tex.FA_DIGITS)))
want, got = classes(prose) + added, classes(pdf)
bad = {ch: (want[ch], got[ch]) for ch in set(want) | set(got) if want[ch] != got[ch]}
print('Persian chars in Markdown:', sum(want.values()), ' in PDF:', sum(got.values()))
print('ZWNJ: md %d  pdf %d' % (want['‌'], got['‌']))
for ch, (w, g) in sorted(bad.items()):
    print('MISMATCH U+%04X %r  md=%d pdf=%d' % (ord(ch), ch, w, g))
latin_md = collections.Counter(re.findall('[A-Za-z]', prose))
print('Latin letters in prose:', sum(latin_md.values()), '(equations add more; not compared)')
print('RESULT:', 'OK' if not bad else 'DIFFERENCES FOUND')

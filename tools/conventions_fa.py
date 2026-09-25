"""Apply the round-2 Persian orthography decisions to thesis .tex files.

Decisions (brief, 2026-09-24):
  * no written ezafe marker: «داده‌ی» -> «داده», and the word-final ezafe
    kasra (U+0650) is dropped («قیمتِ برق» -> «قیمت برق»)
  * «به کار» -> «به‌کار» (ZWNJ), incl. به‌کارگیری / به‌کاررفته
  * «برون‌توزیعی» -> «خارج از توزیع»
  * «بنفرونی» -> «بونفرونی»
Comment lines are left untouched. Prints per-file counts.

usage: python tools/conventions_fa.py FILE [FILE ...]
"""
import re
import sys

ZW = '‌'
BOUND = r'(?=[\s.,،؛:!؟?)»}\]\\]|$)'
RULES = [
    ('ezafe ه‌ی', re.compile('ه' + ZW + 'ی' + BOUND), 'ه'),
    ('ezafe kasra', re.compile('ِ' + r'(?=[\s' + ZW + r'.,،؛:!؟?)»}\]\\]|$)'), ''),
    ('به‌کار', re.compile('به کار'), 'به' + ZW + 'کار'),
    ('خارج از توزیع', re.compile('برون' + ZW + '?توزیعی?'), 'خارج از توزیع'),
    ('بونفرونی', re.compile('بنفرونی'), 'بونفرونی'),
]


def convert_line(line, counts):
    if line.lstrip().startswith('%'):
        return line
    for name, pat, rep in RULES:
        line, n = pat.subn(rep, line)
        counts[name] = counts.get(name, 0) + n
    return line


def main(paths):
    for p in paths:
        raw = open(p, encoding='utf8', newline='').read()
        counts = {}
        # Per PHYSICAL line (keepends): some files mix CRLF and LF, and splitting
        # on one style glued a comment line to the text after it.
        out = ''.join(convert_line(l, counts) for l in raw.splitlines(keepends=True))
        if out != raw:
            open(p, 'w', encoding='utf8', newline='').write(out)
        print(f'{p}: ' + ', '.join(f'{k}={v}' for k, v in counts.items() if v))


if __name__ == '__main__':
    main(sys.argv[1:])

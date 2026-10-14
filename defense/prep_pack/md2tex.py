"""Convert the defense prep pack (Markdown) to an xepersian LaTeX body.

Typesetting only: every character of the source text reaches the PDF
unchanged. The single sanctioned content change is the chart placeholder in
section 1, replaced by a table (see PLACEHOLDER_TABLE). Image lines
`![](figures/x.png)` (section 13) become inline figures kept on the page of
the heading above them. Mentions of a table, equation or figure link to its
entry in sections 11-13, and "بخش N همین بسته" links to section N; every
heading and guide entry gets a PDF bookmark. Links and bookmarks add no text.

Usage: python md2tex.py <input.md> <body.tex> [--headers-once]
"""
import os
import re
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8')

FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹'
SUPERS = '⁰¹²³⁴⁵⁶⁷⁸⁹⁻'
GREEK = ''.join(chr(c) for c in range(0x03B1, 0x03CA))
COMBINING = '̂̄'
# Glyphs Vazirmatn lacks -> fallback font command (checked against the cmap).
FALLBACK = {c: r'\fbfont' for c in GREEK + SUPERS + COMBINING + '∇⊙÷'}
FALLBACK['✓'] = r'\symfont'
# → always sits in right-to-left text here ("خام → تصحیح‌شده"): drawn mirrored
# so it points in reading order; the text layer still carries U+2192.
FALLBACK['→'] = r'\rtlarrow'

PLACEHOLDER_TABLE = """| پیکربندی | منبع | MAE ساعتی |
|---|---|---|
| DNN Ensemble | لاگو و همکاران | ۳٫۴۱ |
| **ترکیب رژیم‌محور** | **این پژوهش** | **۳٫۵۶** |
| ترکیب ایستا | این پژوهش | ۳٫۵۷ |
| DNN 4 | لاگو و همکاران | ۳٫۵۹ |
| LEAR Ensemble | لاگو و همکاران | ۳٫۶۱ |
| LSTM | این پژوهش | ۳٫۸۷ |
| LEAR-LASSO | این پژوهش | ۳٫۹۰ |
| LEAR 1092 | لاگو و همکاران | ۳٫۹۳ |
| LightGBM | این پژوهش | ۳٫۹۷ |
| SARIMAX | این پژوهش | ۴٫۳۵ |"""

TEX_SPECIAL = {'&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
               '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}',
               '^': r'\textasciicircum{}', '\\': r'\textbackslash{}'}

problems = []
HEADERS_ONCE = '--headers-once' in sys.argv


def unescape_md(s):
    # Markdown backslash escapes: \_ \[ \] \* etc. -> the literal character
    return re.sub(r'\\([\\`*_{}\[\]()#+\-.!|])', r'\1', s)


def esc(s):
    return ''.join(TEX_SPECIAL.get(c, c) for c in s)


def fallback(s):
    """Escape s and put glyphs Vazirmatn lacks into the fallback font.
    A combining mark is set together with its base letter so it attaches."""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        nxt = s[i + 1] if i + 1 < len(s) else ''
        if nxt in COMBINING and nxt:
            out.append('{%s %s}' % (FALLBACK[nxt], esc(c + nxt)))
            i += 2
        elif c in FALLBACK:
            j = i
            while j < len(s) and s[j] in FALLBACK and FALLBACK[s[j]] == FALLBACK[c] \
                    and s[j] not in COMBINING:
                j += 1
            if FALLBACK[c] == r'\rtlarrow':
                out.append(r'\rtlarrow{%s}' % esc(s[i:j]))
            else:
                out.append('{%s %s}' % (FALLBACK[c], esc(s[i:j])))
            i = j
        else:
            out.append(esc(c))
            i += 1
    return ''.join(out)


LATIN_START = re.compile(r'[A-Za-z0-9' + GREEK + '∇]')
LATIN_BODY = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
                 + GREEK + COMBINING + "_-./+'−∇")
# scientific notation: ۹٫۳ × ۱۰⁻¹¹  or bare ۱۰⁻⁴
SCI = re.compile(r'(?:[۰-۹]+(?:٫[۰-۹]+)? × )?[۰-۹]+[' + SUPERS + ']+')
FANUM = re.compile(r'[۰-۹]+(?:[٫٬][۰-۹]+)*')


MATH_OP = re.compile(r' [−+×=] (?=[A-Za-z0-9' + GREEK + '])')


def latin_run(s, i):
    """End index of a Latin/Greek run starting at i.

    Braces and function-style parentheses -- AR(p), φ(B), α/(m−1) -- stay
    inside the run, so bidi cannot reorder them; a parenthesis that never
    closes is left to the Persian sentence."""
    j, depth, paren, last_ok = i, 0, 0, i
    while j < len(s):
        c = s[j]
        if c in LATIN_BODY:
            j += 1
        elif c == '{':
            depth += 1
            j += 1
        elif c == '}' and depth > 0:
            depth -= 1
            j += 1
        elif c == '(' and j > i and s[j - 1] in LATIN_BODY | {'/'}:
            paren += 1
            j += 1
        elif c == ')' and paren > 0:
            paren -= 1
            j += 1
        elif c in ',·' and (depth or paren):
            j += 1
        elif c == ' ' and paren:
            j += 1
        elif c == ' ' and j + 1 < len(s) and LATIN_START.match(s[j + 1]) and depth == 0:
            j += 1  # merge "DNN Ensemble", "CC BY 4.0"
        elif MATH_OP.match(s, j) and depth == 0:
            j += 3  # "1 − B" stays one left-to-right expression
        else:
            break
        if depth == 0 and paren == 0:
            last_ok = j
    j = last_ok
    while j > i and s[j - 1] in ".-/+'_ ":
        j -= 1  # trailing punctuation belongs to the Persian sentence
    return j


KIND = {'شکل': 'fig', 'جدول': 'tab', 'معادله': 'eq', 'معادلات': 'eq'}
APPX = {'الف': 'a', 'ب': 'b', 'ج': 'c', 'د': 'd'}
KEYWORD = re.compile(r'(شکل‌های|شکل|جدول‌های|جدول|معادلات|معادله) ')
ITEM = re.compile(r'\(?((?:[۰-۹]+|الف|ب|ج|د)-[۰-۹]+)\)?(?![-۰-۹])')
SEP = re.compile(r' و | تا |، ')
SECREF = re.compile(r'بخش ([۰-۹]+)(?= همین بسته)')
LATIN = str.maketrans(FA_DIGITS, '0123456789')
TARGETS = set()   # anchors that exist: guide entries and numbered sections
SELF = set()      # anchors of the heading being typeset, never linked to itself


def kind(word):
    return next(v for k, v in KIND.items() if word.startswith(k))


def anchor(kd, num):
    a, b = num.split('-')
    return '%s:%s-%s' % (kd, APPX.get(a, a).translate(LATIN), b.translate(LATIN))


def refs(s, i):
    """Cross-reference starting at s[i] -> (LaTeX, end), or None.
    In "جدول‌های ۴-۲ تا ۴-۴" the keyword stays plain and each number is a link."""
    if i and '؀' <= s[i - 1] <= 'ۿ':
        return None  # the keyword must start a word
    m = SECREF.match(s, i)
    if m:
        a = 'sec:' + m.group(1).translate(LATIN)
        if a in TARGETS and a not in SELF:
            return r'\hyperlink{%s}{%s}' % (a, inline_plain(m.group(), False)), m.end()
        return None
    m = KEYWORD.match(s, i)
    if not m:
        return None
    kd, j, linked = kind(m.group(1)), m.end(), False
    out = [inline_plain(m.group(), False)]
    while True:
        it = ITEM.match(s, j)
        if not it:
            break
        a = anchor(kd, it.group(1))
        txt = inline_plain(it.group(), False)
        if a in TARGETS and a not in SELF:
            out.append(r'\hyperlink{%s}{%s}' % (a, txt))
            linked = True
        else:
            if a not in TARGETS:
                problems.append('reference without a guide entry: ' + s[i:it.end()])
            out.append(txt)
        j = it.end()
        sp = SEP.match(s, j)
        if not (sp and ITEM.match(s, sp.end())):
            break
        out.append(inline_plain(sp.group(), False))
        j = sp.end()
    return (''.join(out), j) if linked else None


def inline_plain(s, link=True):
    """Plain (no bold markers) text -> LaTeX with direction handling."""
    out, i = [], 0
    while i < len(s):
        r = refs(s, i) if link else None
        if r:
            out.append(r[0])
            i = r[1]
            continue
        m = SCI.match(s, i)
        if m:
            out.append(r'\lr{%s}' % fallback(m.group()))
            i = m.end()
            continue
        m = FANUM.match(s, i)
        if m:
            out.append(r'\lr{%s}' % esc(m.group()))
            i = m.end()
            continue
        if LATIN_START.match(s[i]):
            j = latin_run(s, i)
            if j == i:
                j = i + 1
            out.append(r'\lr{%s}' % fallback(s[i:j]))
            i = j
            continue
        out.append(fallback(s[i]))
        i += 1
    return ''.join(out)


def inline(s):
    s = unescape_md(s)
    if '`' in s or re.search(r'\[[^\]]*\]\(', s):
        problems.append('unhandled inline code/link: ' + s[:80])
    parts = s.split('**')
    if len(parts) % 2 == 0:
        problems.append('unbalanced ** : ' + s[:80])
    res = []
    for k, p in enumerate(parts):
        t = inline_plain(p)
        res.append(r'\textbf{%s}' % t if k % 2 and t else t)
    return ''.join(res)


def split_row(line):
    line = line.strip()
    assert line.startswith('|') and line.endswith('|'), line
    cells, cur, k = [], '', 1
    while k < len(line) - 1:
        if line[k] == '\\' and line[k + 1] == '|':
            cur += '|'
            k += 2
            continue
        if line[k] == '|':
            cells.append(cur.strip())
            cur = ''
        else:
            cur += line[k]
        k += 1
    cells.append(cur.strip())
    return cells


def table(lines):
    header = split_row(lines[0])
    assert re.fullmatch(r'\|(\s*:?-+:?\s*\|)+', lines[1].replace(' ', '')), lines[1]
    rows = [split_row(l) for l in lines[2:]]
    n = len(header)
    for r in rows:
        if len(r) != n:
            problems.append('row width %d != %d: %s' % (len(r), n, r[0][:40]))
            r.extend([''] * (n - len(r)))
    if not rows:
        problems.append('table with header only: ' + ' | '.join(header))
    # column widths from content length, clipped so no column starves
    lens = [max([len(header[c])] + [len(r[c]) for r in rows]) for c in range(n)]
    w = [min(max(L, 9), 70) for L in lens]
    total = sum(w)
    size = r'\small' if n <= 4 else r'\footnotesize'
    # each column gives back its two \tabcolsep, plus a hair for rounding
    spec = ''.join(r'>{\raggedright\arraybackslash}p{\dimexpr %.3f\linewidth-2\tabcolsep-0.2pt\relax}'
                   % (x / total) for x in w)
    out = [r'{%s' % size, r'\begin{longtable}{%s}' % spec, r'\toprule']
    out.append(' & '.join(r'\textbf{%s}' % inline(h) for h in header) + r' \\')
    out.append(r'\midrule')
    # The header repeats on every page a table spans. --headers-once prints it
    # a single time, so check_text.py can compare character counts exactly.
    out.append(r'\endfirsthead' if HEADERS_ONCE else r'\endhead')
    for r in rows:
        out.append(' & '.join(inline(c) for c in r) + r' \\')
    out.append(r'\bottomrule')
    out.append(r'\end{longtable}}')
    return '\n'.join(out)


IMAGE = re.compile(r'!\[\]\((figures/[^)\s]+\.png)\)$')


def portrait(path):
    """True when a PNG is taller than wide (read from its IHDR header)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), path), 'rb') as f:
        w, h = struct.unpack('>II', f.read(24)[16:24])
    return h > w


ENTRY = re.compile(r'\*\*(شکل|جدول|معادلات|معادله) ')


def entry_anchors(s):
    """Anchors a guide-entry heading defines; '(۲-۳) تا (۲-۸)' covers the range."""
    m = ENTRY.match(s)
    if not m:
        return []
    kd, j, nums, rng = kind(m.group(1)), m.end(), [], False
    while True:
        it = ITEM.match(s, j)
        if not it:
            break
        n = it.group(1)
        if rng:
            a, b = nums[-1].split('-'), n.split('-')
            nums += ['%s-%s' % (a[0], str(k).translate(str.maketrans('0123456789', FA_DIGITS)))
                     for k in range(int(a[1].translate(LATIN)) + 1, int(b[1].translate(LATIN)))]
        nums.append(n)
        sp = SEP.match(s, it.end())
        if not (sp and ITEM.match(s, sp.end())):
            break
        rng = sp.group() == ' تا '
        j = sp.end()
    return [anchor(kd, n) for n in nums]


def bookmark(level, text, name):
    """PDF outline entry: lives in the viewer's sidebar, not in the page text."""
    return r'\pdfbookmark[%d]{%s}{%s}' % (level, esc(unescape_md(text).replace('**', '').strip()), name)


def convert(md):
    lines = md.split('\n')
    for l in lines:
        TARGETS.update(entry_anchors(l.strip()))
        m = re.match(r'## ([۰-۹]+)\. ', l)
        if m:
            TARGETS.add('sec:' + m.group(1).translate(LATIN))
    nsub = 0
    # the single sanctioned content change
    ph = [k for k, l in enumerate(lines) if l.startswith('&#91;embedded content:')]
    assert len(ph) == 1, ph
    lines[ph[0]:ph[0] + 1] = PLACEHOLDER_TABLE.split('\n')
    prev = [k for k in range(ph[0] - 1, -1, -1) if lines[k].strip()][0]
    assert lines[prev].startswith('نمودار زیر'), lines[prev][:30]
    lines[prev] = 'جدول زیر' + lines[prev][len('نمودار زیر'):]

    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        s = l.strip()
        if not s:
            out.append('')
            i += 1
        elif s.startswith('```latex'):
            j = i + 1
            while lines[j].strip() != '```':
                j += 1
            body = '\n'.join(lines[i + 1:j])
            out.append(r'\begin{center}\adjustbox{max width=\linewidth}{$\displaystyle')
            out.append(body)
            out.append(r'$}\end{center}')
            i = j + 1
        elif s.startswith('```'):
            problems.append('non-latex fence at line %d' % (i + 1))
            i += 1
        elif l.startswith('# '):
            out.append(r'\begin{center}{\LARGE\bfseries %s\par}\end{center}' % inline(l[2:]))
            i += 1
        elif l.startswith('## '):
            m = re.match(r'([۰-۹]+)\. ', l[3:])
            a = 'sec:' + (m.group(1).translate(LATIN) if m else 'x%d' % i)
            SELF.add(a)
            # anchors sit inside the title: in vertical mode they would add space
            out.append(r'\section*{%s\hypertarget{%s}{}%s}' % (bookmark(0, l[3:], a), a, inline(l[3:])))
            SELF.clear()
            i += 1
        elif l.startswith('### '):
            nsub += 1
            out.append(r'\subsection*{%s%s}' % (bookmark(1, l[4:], 'sub:%d' % nsub), inline(l[4:])))
            i += 1
        elif s.startswith('|'):
            j = i
            while j < len(lines) and lines[j].strip().startswith('|'):
                j += 1
            out.append(table(lines[i:j]))
            i = j
        elif re.match(r'- \[[ x]\] ', l):
            out.append(r'\begin{itemize}')
            while i < len(lines) and re.match(r'- \[[ x]\] ', lines[i]):
                out.append(r'\item[\symfont ☐] ' + inline(lines[i][6:]))
                i += 1
            out.append(r'\end{itemize}')
        elif l.startswith('- '):
            out.append(r'\begin{itemize}')
            while i < len(lines) and lines[i].startswith('- '):
                out.append(r'\item ' + inline(lines[i][2:]))
                i += 1
            out.append(r'\end{itemize}')
        elif re.match(r'\d+\. ', l):
            out.append(r'\begin{enumerate}')
            n = 1
            while i < len(lines) and re.match(r'\d+\. ', lines[i]):
                num, rest = lines[i].split('. ', 1)
                if int(num) != n:
                    problems.append('list numbering jumps to %s at line %d' % (num, i + 1))
                out.append(r'\item ' + inline(rest))
                n += 1
                i += 1
            out.append(r'\end{enumerate}')
        elif IMAGE.match(s):
            path = IMAGE.match(s).group(1)
            h = '0.56' if portrait(path) else '0.40'
            out.append(r'\nopagebreak\begin{center}\includegraphics[width=0.92\linewidth,'
                       r'height=%s\textheight,keepaspectratio]{%s}\end{center}' % (h, path))
            i += 1
        elif l.startswith(('  ', '\t', '>', '* ', '+ ')) or re.match(r'#{4,} ', l):
            problems.append('unhandled block at line %d: %s' % (i + 1, l[:60]))
            out.append(inline(s))
            i += 1
        else:
            # paragraph: the byline right under the title gets small centred type
            if out and out[-1] == '' and len(out) >= 2 and out[-2].startswith(r'\begin{center}{\LARGE'):
                out.append(r'\begin{center}{\small %s\par}\end{center}' % inline(s))
            else:
                # a figure heading stays on the same page as its image
                nxt = [lines[k].strip() for k in range(i + 1, len(lines)) if lines[k].strip()][:1]
                if nxt and IMAGE.match(nxt[0]):
                    big = portrait(IMAGE.match(nxt[0]).group(1))
                    need = r'\needspace{%s\textheight}' % ('0.66' if big else '0.46')
                    # a heading directly above moves with the figure, never stranded
                    k = max(n for n, o in enumerate(out) if o) if any(out) else -1
                    if k >= 0 and out[k].startswith((r'\section*', r'\subsection*')):
                        out.insert(k, need)
                    else:
                        out.append(need)
                anchors = entry_anchors(s)
                if anchors:
                    # guide entry in sections 11-13: link target and bookmark
                    SELF.update(anchors)
                    out.append(r'\leavevmode' + bookmark(2, s.split('**')[1], anchors[0])
                               + ''.join(r'\hypertarget{%s}{}' % a for a in anchors) + inline(s))
                    SELF.clear()
                else:
                    out.append(inline(s))
            i += 1
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    md = open(sys.argv[1], encoding='utf-8').read()
    tex = convert(md)
    open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(tex)
    for p in problems:
        print('WARN', p)
    print('ok:', sys.argv[2])

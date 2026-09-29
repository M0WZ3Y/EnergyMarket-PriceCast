"""Number guard for the thesis LaTeX tree.

Extracts, per .tex file (comments stripped): every number (Persian digits
normalised to Latin, decimals kept, LaTeX thousands separators removed), every
\\cite key, every \\label and every \\ref/\\cref/\\crefrange target. Saves a
snapshot, or compares the live tree with a snapshot and prints every difference.

usage:
  python tools/number_guard.py --save   logs/round2_numbers_before.json
  python tools/number_guard.py --compare logs/round2_numbers_before.json [--allow allow.json]

--allow is an optional JSON {"<file>": {"numbers": {"added": [...], "removed": [...]}, ...}}
listing differences that are expected; everything else is reported as UNEXPECTED
and the exit code is 1.
"""
import argparse, glob, json, os, re, sys
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'thesis', 'latex', 'Latex template 2018')
FA = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')


def strip_comments(t):
    return re.sub(r'(?m)(?<!\\)%.*$', '', t)


def extract(text):
    t = strip_comments(text)
    cites = Counter(k.strip() for c in re.findall(r'\\cite[a-z]*\{([^}]*)\}', t) for k in c.split(','))
    labels = Counter(re.findall(r'\\label\{([^}]*)\}', t))
    refs = Counter()
    for m in re.findall(r'\\(?:ref|cref|Cref|eqref|pageref)\{([^}]*)\}', t):
        refs.update(x.strip() for x in m.split(','))
    for a, b in re.findall(r'\\crefrange\{([^}]*)\}\{([^}]*)\}', t):
        refs.update([a, b])
    # numbers: drop macro names/keys first so e.g. \section or tab:4-2 do not count
    s = re.sub(r'\\(?:label|ref|cref|Cref|crefrange|eqref|pageref|cite[a-z]*|input|include|includegraphics(?:\[[^\]]*\])?)\{[^}]*\}(\{[^}]*\})?', ' ', t)
    s = re.sub(r'\\[A-Za-z]+', ' ', s)
    s = s.translate(FA).replace('{,}', '').replace('٫', '.').replace('٬', '')
    # \fnum{52,416} (2026-09-29): a comma between digits followed by exactly three is a thousands separator
    s = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', s)
    nums = Counter(m.rstrip('.') for m in re.findall(r'(?<![A-Za-z_])\d+(?:\.\d+)?(?:e-?\d+)?', s))
    return {'numbers': nums, 'cites': cites, 'labels': labels, 'refs': refs}


def snapshot():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.tex'), recursive=True)):
        rel = os.path.relpath(f, ROOT).replace('\\', '/')
        if re.match(r'ch\donly\.tex$', rel):
            continue
        out[rel] = {k: dict(v) for k, v in extract(open(f, encoding='utf8').read()).items()}
    return out


def compare(old, new, allow):
    bad = 0
    for f in sorted(set(old) | set(new)):
        o, n = old.get(f, {}), new.get(f, {})
        for kind in ('numbers', 'cites', 'labels', 'refs'):
            a, b = Counter(o.get(kind, {})), Counter(n.get(kind, {}))
            rem, add = sorted((a - b).elements()), sorted((b - a).elements())
            if not rem and not add:
                continue
            ok = allow.get(f, {}).get(kind, {})
            ua = [x for x in add if x not in ok.get('added', [])]
            ur = [x for x in rem if x not in ok.get('removed', [])]
            tag = 'UNEXPECTED' if (ua or ur) else 'expected'
            bad += bool(ua or ur)
            print(f'{tag:10s} {f:34s} {kind:8s} added={add} removed={rem}')
    return bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--save'); g.add_argument('--compare')
    ap.add_argument('--allow')
    a = ap.parse_args()
    snap = snapshot()
    if a.save:
        json.dump(snap, open(a.save, 'w', encoding='utf8'), ensure_ascii=False, indent=1, sort_keys=True)
        print(f'saved {len(snap)} files to {a.save}')
        sys.exit(0)
    old = json.load(open(a.compare, encoding='utf8'))
    allow = json.load(open(a.allow, encoding='utf8')) if a.allow else {}
    n = compare(old, snap, allow)
    print('RESULT:', 'no differences' if n == 0 else f'{n} unexpected difference group(s)')
    sys.exit(1 if n else 0)

"""Verify a register-only rewrite changed nothing substantive.

Compares the working tree against a git ref for every element that must be
invariant: decimals, scientific notation, Persian-digit integers, \cite keys,
\cref/\ref targets, \label names, equation bodies, and \lr{} contents.
Any difference is printed. Exit status is non-zero if anything differs.
"""
import io, re, subprocess, sys

REF = sys.argv[1] if len(sys.argv) > 1 else 'HEAD'
PATHS = sys.argv[2:] or ['thesis/latex/Latex template 2018/sections',
                         'thesis/latex/Latex template 2018/fa_title.tex',
                         'thesis/latex/Latex template 2018/en-abstract.tex']

files = []
for p in PATHS:
    out = subprocess.run(['git', 'diff', '--name-only', REF, '--', p],
                         capture_output=True, text=True).stdout
    files += [f for f in out.split('\n') if f.strip()]
files = sorted(set(files))

B = chr(92)
CHECKS = {
    'decimal':   r'\d+\.\d+(?:e-?\d+)?|\d+e-\d+',
    'fa-int':    '[۰-۹]+',
    'cite':      B + B + r'cite\{([^}]*)\}',
    'crossref':  B + B + r'cref(?:range)?\{([^}]*)\}',
    'label':     B + B + r'label\{([^}]*)\}',
    'equation':  B + B + r'begin\{(?:equation|align)\}(?:.|\n)*?' + B + B + r'end\{(?:equation|align)\}',
    'lr':        B + B + r'lr\{([^}]*)\}',
}

bad = 0
for f in files:
    old = subprocess.run(['git', 'show', REF + ':' + f],
                         capture_output=True).stdout.decode('utf-8', 'replace')
    new = io.open(f, encoding='utf-8').read()
    for name, pat in CHECKS.items():
        p = re.compile(pat)
        a, b = sorted(p.findall(old)), sorted(p.findall(new))
        if a != b:
            bad += 1
            print('%-26s %s CHANGED' % (f.split('/')[-1], name))
            rem = [x for x in a if a.count(x) > b.count(x)]
            add = [x for x in b if b.count(x) > a.count(x)]
            for x in sorted(set(rem))[:10]:
                print('    - %s' % ' '.join(str(x).split())[:90])
            for x in sorted(set(add))[:10]:
                print('    + %s' % ' '.join(str(x).split())[:90])

print('\nfiles compared: %d   invariant-violations: %d' % (len(files), bad))
sys.exit(1 if bad else 0)

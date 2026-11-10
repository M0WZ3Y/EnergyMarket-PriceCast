"""Build the Word version of the IEEE conference paper inside the conference's own Word template.

    python scripts/paper/make_ieee_docx.py --template "<English_Template.docx>" --out "<paper.docx>" [--paper paper_ieee]

Content comes from <paper>/main.tex (built first, so main.aux and main.bbl exist):
  * result numbers: macros from numbers*.tex, expanded verbatim (no number is typed here);
  * figure/table/section numbers: <paper>/main.aux (identical to the PDF);
  * citation numbers and reference list: <paper>/main.bbl (identical to the PDF);
  * figures: the column-width PDFs rendered to 300-dpi PNG with pdftoppm;
  * Table I: <paper>/tab_results.tex, placed in a one-column band as the template instructs for wide objects.
Layout comes from the template: its styles (papertitle, Author, Abstract, Keywords, Heading1/2/5, BodyText,
figurecaption, tablehead, tablecolhead, tablecopy, references), page size, margins, column sections and headers.
No network. Exits non-zero if any LaTeX command survives conversion or a label/citation is unresolved.
"""
from __future__ import annotations
import argparse, re, shutil, struct, subprocess, sys, tempfile, zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
MINUS, NBSP = "\u2212", "\u00a0"

# ----------------------------------------------------------------------------------- LaTeX helpers
def strip_comments(t: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in t.splitlines())


def braced(s: str, i: int) -> tuple[str, int]:
    """s[i] == '{'; return (content, index after the matching '}')."""
    assert s[i] == "{", s[i:i + 30]
    d = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            d += 1
        elif s[j] == "}":
            d -= 1
            if d == 0:
                return s[i + 1:j], j + 1
    raise ValueError("unbalanced braces: " + s[i:i + 60])


def load_macros(paper: Path) -> dict[str, str]:
    m: dict[str, str] = {}
    for f in ["numbers.tex", "numbers_v3.tex", "numbers_v4.tex", "main.tex"]:
        p = paper / f
        if not p.exists():
            continue
        t = strip_comments(p.read_text(encoding="utf-8"))
        for mm in re.finditer(r"\\newcommand\{\\(\w+)\}\{", t):
            body, _ = braced(t, mm.end() - 1)
            m[mm.group(1)] = body
    return m


def expand_macros(t: str, macros: dict[str, str]) -> str:
    for _ in range(3):
        t = re.sub(r"\\([A-Za-z]+)(?![A-Za-z])", lambda mm: macros.get(mm.group(1), mm.group(0)), t)
    t = t.replace(r"\ensuremath{-}", MINUS).replace("{,}", ",")
    return t


class Refs:
    def __init__(self, paper: Path):
        aux = (paper / "main.aux").read_text(encoding="utf-8")
        self.lab = {k: re.sub(r"\\mbox\s*\{(.*?)\}", r"\1", v).strip()
                    for k, v in re.findall(r"\\newlabel\{([^}@]+)\}\{\{((?:[^{}]|\{[^{}]*\})*)\}", aux)}
        bbl = (paper / "main.bbl").read_text(encoding="utf-8")
        self.keys = re.findall(r"\\bibitem\{([^}]+)\}", bbl)
        self.num = {k: i + 1 for i, k in enumerate(self.keys)}
        self.bbl = bbl
        self.missing: list[str] = []

    def cite(self, keys: str) -> str:
        ns = []
        for k in [x.strip() for x in keys.split(",")]:
            if k not in self.num:
                self.missing.append("cite:" + k)
                continue
            ns.append(self.num[k])
        ns = sorted(set(ns))
        out, i = [], 0
        while i < len(ns):
            j = i
            while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
                j += 1
            if j - i >= 2:
                out.append(f"[{ns[i]}]\u2013[{ns[j]}]")
            else:
                out += [f"[{n}]" for n in ns[i:j + 1]]
            i = j + 1
        return ", ".join(out)

    def cref(self, keys: str) -> str:
        ks = [x.strip() for x in keys.split(",")]
        for k in ks:
            if k not in self.lab:
                self.missing.append("ref:" + k)
        kind = ks[0].split(":")[0]
        vals = [self.lab.get(k, "??") for k in ks]
        name = {"fig": ("Fig.", "Figs."), "tab": ("Table", "Tables"), "sec": ("Section", "Sections")}[kind]
        if len(vals) == 1:
            return f"{name[0]}{NBSP}{vals[0]}"
        return f"{name[1]}{NBSP}" + ", ".join(vals[:-1]) + f" and {vals[-1]}"


# ----------------------------------------------------------------------------------- inline -> runs
GREEK = {"tau": "τ", "mu": "μ", "sigma": "σ", "le": "≤", "ge": "≥", "times": "×", "pm": "±"}


def math_runs(m: str) -> list[tuple[str, dict]]:
    """Small TeX-math subset used in the paper: letters italic, digits/operators upright, _ and ^ scripts."""
    runs: list[tuple[str, dict]] = []
    i = 0
    m = m.replace("|", "|")
    while i < len(m):
        c = m[i]
        if m.startswith(r"\hat", i):
            i += 4
            while m[i] == " ":
                i += 1
            base = m[i]; i += 1
            runs.append((base + "\u0302", {"i": True})); continue
        if c == "\\":
            mm = re.match(r"\\([A-Za-z]+)", m[i:])
            name = mm.group(1); i += len(name) + 1
            runs.append((GREEK.get(name, ""), {"i": name in ("tau", "mu", "sigma")}))
            continue
        if c in "_^":
            i += 1
            if m[i] == "{":
                inner, i = braced(m, i)
            else:
                inner, i = m[i], i + 1
            key = "sub" if c == "_" else "sup"
            for t, f in math_runs(inner):
                runs.append((t, {**f, key: True}))
            continue
        if c in "{}":
            i += 1; continue
        if c == "-":
            runs.append((MINUS, {})); i += 1; continue
        if c.isalpha():
            runs.append((c, {"i": True}))
        elif c == " ":
            pass
        else:
            runs.append((c, {}))
        i += 1
    return runs


TEXT_SUBS = [("---", "\u2014"), ("--", "\u2013"), ("``", "\u201c"), ("''", "\u201d"), ("`", "\u2018"),
             ("~", NBSP), (r"\%", "%"), (r"\&", "&"), (r"\_", "_"), (r"\ ", " "), (r"\,", "\u2009"),
             ("{\\ss}", "ß"), (r"\ss", "ß")]
ACCENT = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "c": "\u0327", "v": "\u030c"}


def text_fix(s: str) -> str:
    s = re.sub(r"\\([\"'`^~cv])\s*\{?\\?([A-Za-z])\}?", lambda mm: mm.group(2) + ACCENT[mm.group(1)], s)
    for a, b in TEXT_SUBS:
        s = s.replace(a, b)
    return s


def to_runs(s: str, refs: Refs, fmt: dict | None = None) -> list[tuple[str, dict]]:
    """Convert a LaTeX paragraph (macros already expanded) to (text, format) runs."""
    fmt = fmt or {}
    out: list[tuple[str, dict]] = []
    i, buf = 0, []

    def flush():
        if buf:
            out.append((text_fix("".join(buf)), dict(fmt))); buf.clear()

    while i < len(s):
        if s[i] == "$":
            flush()
            j = s.index("$", i + 1)
            for t, f in math_runs(s[i + 1:j]):
                out.append((t, {**fmt, **f}))
            i = j + 1
            continue
        mm = re.match(r"\\(cite|cref|Cref|emph|textit|textbf|texttt|textsuperscript|url)\{", s[i:])
        if mm:
            flush()
            arg, k = braced(s, i + len(mm.group(0)) - 1)
            cmd = mm.group(1)
            if cmd == "cite":
                out.append((refs.cite(arg), dict(fmt)))
            elif cmd in ("cref", "Cref"):
                out.append((refs.cref(arg), dict(fmt)))
            elif cmd in ("emph", "textit"):
                out += to_runs(arg, refs, {**fmt, "i": True})
            elif cmd == "textbf":
                out += to_runs(arg, refs, {**fmt, "b": True})
            elif cmd == "textsuperscript":
                out += to_runs(arg, refs, {**fmt, "sup": True})
            else:
                out += to_runs(arg, refs, fmt)
            i = k
            continue
        if s[i] in "{}":
            i += 1; continue
        if s[i] == "\n":
            buf.append(" "); i += 1; continue
        buf.append(s[i]); i += 1
    flush()
    merged: list[tuple[str, dict]] = []
    for t, f in out:
        t = re.sub(r"[ \t]+", " ", t)
        if merged and merged[-1][1] == f:
            merged[-1] = (merged[-1][0] + t, f)
        elif t:
            merged.append((t, f))
    return merged


# ----------------------------------------------------------------------------------- OOXML builders
def run_xml(t: str, f: dict, base_rpr: str = "") -> str:
    rpr = base_rpr
    if f.get("b"): rpr += "<w:b/><w:bCs/>"
    if f.get("i"): rpr += "<w:i/><w:iCs/>"
    if f.get("sub"): rpr += '<w:vertAlign w:val="subscript"/>'
    if f.get("sup"): rpr += '<w:vertAlign w:val="superscript"/>'
    rp = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
    return f'<w:r>{rp}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'


def para(style: str, runs: list[tuple[str, dict]], ppr_extra: str = "", base_rpr: str = "") -> str:
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{ppr_extra}</w:pPr>'
            + "".join(run_xml(t, f, base_rpr) for t, f in runs) + "</w:p>")


def sect_para(sectpr: str) -> str:
    return f"<w:p><w:pPr>{sectpr}</w:pPr></w:p>"


def png_size(p: Path) -> tuple[int, int]:
    b = p.read_bytes()
    return struct.unpack(">II", b[16:24])


# Namespace URIs differ between Strict OOXML (the IEEE template is saved as Strict) and Transitional.
NS = {
    "strict": {"a": "http://purl.oclc.org/ooxml/drawingml/main",
               "pic": "http://purl.oclc.org/ooxml/drawingml/picture",
               "img_rel": "http://purl.oclc.org/ooxml/officeDocument/relationships/image"},
    "transitional": {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
                     "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
                     "img_rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"},
}
FLAVOUR = "transitional"


def image_para(rid: str, pid: int, w_emu: int, h_emu: int, name: str) -> str:
    ns = NS[FLAVOUR]
    return (
        '<w:p><w:pPr><w:pStyle w:val="Normal"/><w:keepNext/><w:spacing w:before="6pt" w:after="0pt"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{w_emu}" cy="{h_emu}"/>'
        f'<wp:docPr id="{pid}" name="{name}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="{ns["a"]}" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic xmlns:a="{ns["a"]}"><a:graphicData uri="{ns["pic"]}"><pic:pic xmlns:pic="{ns["pic"]}">'
        f'<pic:nvPicPr><pic:cNvPr id="{pid}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{w_emu}" cy="{h_emu}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        "</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>")


def table_xml(tab_tex: str, refs: Refs, width_dxa: int) -> tuple[str, list]:
    cap_i = tab_tex.index(r"\caption{")
    cap, _ = braced(tab_tex, cap_i + len(r"\caption"))
    body = tab_tex[tab_tex.index(r"\toprule") + 8: tab_tex.index(r"\bottomrule")]
    body = re.sub(r"\\cmidrule\([^)]*\)\{[^}]*\}", "", body)
    rows, midrule_after = [], set()
    for chunk in re.split(r"\\\\", body):
        c = chunk.strip()
        if c.startswith(r"\midrule"):
            midrule_after.add(len(rows) - 1); c = c[len(r"\midrule"):].strip()
        if not c:
            continue
        cells = []
        for cell in c.split("&"):
            cell = cell.strip()
            mm = re.match(r"\\multicolumn\{(\d+)\}\{[^}]*\}\{(.*)\}$", cell, re.S)
            cells.append((int(mm.group(1)), mm.group(2)) if mm else (1, cell))
        rows.append(cells)
    ncol = sum(s for s, _ in rows[-1])
    first = int(width_dxa * 0.22); rest = (width_dxa - first) // (ncol - 1)
    widths = [first] + [rest] * (ncol - 1); widths[-1] = width_dxa - sum(widths[:-1])
    b = '<w:{0} w:val="single" w:sz="{1}" w:space="0" w:color="000000"/>'
    x = [f'<w:tbl><w:tblPr><w:tblW w:w="{width_dxa}" w:type="dxa"/><w:jc w:val="center"/>'
         f'<w:tblBorders>{b.format("top", 8)}{b.format("bottom", 8)}</w:tblBorders>'
         '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="40" w:type="dxa"/><w:right w:w="40" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
         + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>"]
    header_rows = 2
    for ri, cells in enumerate(rows):
        x.append("<w:tr>" + ("<w:trPr><w:tblHeader/></w:trPr>" if ri < header_rows else ""))
        col = 0
        for ci, (span, txt) in enumerate(cells):
            w = sum(widths[col:col + span]); col += span
            borders = ""
            if ri == header_rows - 1 or ri in midrule_after:
                borders = f"<w:tcBorders>{b.format('bottom', 4)}</w:tcBorders>"
            if ri == 0 and span > 1:
                borders = f"<w:tcBorders>{b.format('bottom', 4)}</w:tcBorders>"
            style = "tablecolhead" if ri < header_rows else "tablecopy"
            jc = '<w:jc w:val="start"/>' if (ci == 0 and ri >= header_rows) else '<w:jc w:val="center"/>'
            runs = to_runs(expand_txt(txt), refs)
            x.append(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>'
                     + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "") + borders + "</w:tcPr>"
                     + para(style, runs or [("", {})], jc) + "</w:tc>")
        x.append("</w:tr>")
    x.append("</w:tbl>")
    return "".join(x), to_runs(expand_txt(cap), refs)


def expand_txt(s: str) -> str:
    return s.replace("--", "\u2013") if s.strip() == "--" else s


# ----------------------------------------------------------------------------------- bibliography
def bib_runs(entry: str, refs: Refs) -> list[tuple[str, dict]]:
    e = re.sub(r"\\BIBentry\w+", "", entry)
    e = re.sub(r"\\hskip[^\\]*\\relax", " ", e)
    e = e.replace(r"\newblock", " ")
    e = re.sub(r"\\url\{([^}]*)\}", r"\1", e)
    e = re.sub(r"\\href\{[^}]*\}\{([^}]*)\}", r"\1", e)
    e = re.sub(r"\\(?:bibinfo|BIBforeignlanguage)\{[^}]*\}", "", e)
    e = re.sub(r"\s+", " ", e).strip()
    return to_runs(e, refs)


# ----------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--paper", default=str(ROOT / "paper_ieee"))
    a = ap.parse_args()
    paper, tpl, out = Path(a.paper), Path(a.template), Path(a.out)
    macros = load_macros(paper)
    refs = Refs(paper)
    src = strip_comments((paper / "main.tex").read_text(encoding="utf-8"))
    src = src[src.index(r"\begin{document}"):]
    src = expand_macros(src, {k: v for k, v in macros.items() if k != "eur"} | {"eur": "EUR/MWh"})

    work = Path(tempfile.mkdtemp(prefix="ieee_docx_"))
    with zipfile.ZipFile(tpl) as z:
        z.extractall(work)
    doc = (work / "word/document.xml").read_text(encoding="utf-8")
    global FLAVOUR
    FLAVOUR = "strict" if 'xmlns:w="http://purl.oclc.org/ooxml/wordprocessingml/main"' in doc else "transitional"
    head, body_rest = doc.split("<w:body>", 1)
    paras = re.findall(r"<w:p[ >].*?</w:p>", body_rest, re.S)
    final_sect = re.search(r"(<w:sectPr(?:(?!<w:sectPr).)*?</w:sectPr>)\s*</w:body>", body_rest, re.S).group(1)
    sect_title = re.search(r"<w:sectPr.*?</w:sectPr>", paras[3], re.S).group(0)
    sect_auth = re.search(r"<w:sectPr.*?</w:sectPr>", paras[8], re.S).group(0)
    sect_body2 = re.search(r"<w:sectPr.*?</w:sectPr>", paras[98], re.S).group(0)
    sect_band1 = re.sub(r'<w:cols [^>]*/>', '<w:cols w:space="36pt"/>', sect_body2)

    # page geometry from the two-column body section
    pw = float(re.search(r'w:pgSz w:w="([\d.]+)pt', sect_body2).group(1))
    ml = float(re.search(r'w:left="([\d.]+)pt', sect_body2).group(1)); mr = float(re.search(r'w:right="([\d.]+)pt', sect_body2).group(1))
    gap = float(re.search(r'w:cols w:num="2" w:space="([\d.]+)pt', sect_body2).group(1))
    text_w = pw - ml - mr; col_w = (text_w - gap) / 2

    xml: list[str] = []
    title, _ = braced(src, src.index(r"\title{") + 6)
    xml.append(para("papertitle", to_runs(title, refs)))
    xml.append(sect_para(sect_title))

    # authors: one Author paragraph, blocks separated by column breaks (as in the template)
    auth_src, _ = braced(src, src.index(r"\author{") + 7)
    blocks = [b for b in auth_src.split(r"\and")]
    sz = '<w:sz w:val="18"/><w:szCs w:val="18"/>'
    arun = []
    for bi, blk in enumerate(blocks):
        name, k = braced(blk, blk.index(r"\IEEEauthorblockN{") + len(r"\IEEEauthorblockN"))
        aff, _ = braced(blk, blk.index(r"\IEEEauthorblockA{") + len(r"\IEEEauthorblockA"))
        if bi:
            arun.append(f'<w:r><w:rPr>{sz}</w:rPr><w:br w:type="column"/></w:r>')
        arun += [run_xml(t, f, sz) for t, f in to_runs(name, refs)]
        for line in [l.strip() for l in aff.split(r"\\")]:
            arun.append(f"<w:r><w:rPr>{sz}</w:rPr><w:br/></w:r>")
            arun += [run_xml(t, f, sz) for t, f in to_runs(line, refs)]
    xml.append('<w:p><w:pPr><w:pStyle w:val="Author"/><w:spacing w:before="0pt" w:beforeAutospacing="0"/></w:pPr>' + "".join(arun) + "</w:p>")
    xml.append(sect_para(sect_auth))

    abst = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", src, re.S).group(1).strip()
    xml.append(para("Abstract", [("Abstract", {"i": True}), ("\u2014", {})] + to_runs(abst, refs)))
    kw = re.search(r"\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}", src, re.S).group(1).strip()
    xml.append(para("Keywords", [("Keywords\u2014", {})] + to_runs(kw, refs)))

    body = src[src.index(r"\begin{IEEEkeywords}"):]
    body = body[body.index(r"\end{IEEEkeywords}") + len(r"\end{IEEEkeywords}"):body.index(r"\bibliographystyle")]
    media: list[tuple[str, Path]] = []
    rid_n, pid = 900, 900
    imgdir = work / "_png"; imgdir.mkdir()

    def emit_figure(env: str):
        nonlocal rid_n, pid
        f = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", env).group(1)
        cap, _ = braced(env, env.index(r"\caption{") + 8)
        stem = imgdir / Path(f).stem
        subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(paper / f), str(stem)], check=True)
        png = stem.with_suffix(".png")
        wpx, hpx = png_size(png)
        w_emu = int(col_w * 12700); h_emu = int(w_emu * hpx / wpx)
        rid_n += 1; pid += 1; rid = f"rIdFig{rid_n}"
        media.append((rid, png))
        xml.append(image_para(rid, pid, w_emu, h_emu, png.name))
        xml.append(para("figurecaption", to_runs(cap, refs), "<w:keepLines/>"))

    tokens = re.split(r"(\\section\*?\{[^}]*\}(?:\\label\{[^}]*\})?|\\subsection\{[^}]*\}(?:\\label\{[^}]*\})?"
                      r"|\\begin\{figure\}.*?\\end\{figure\}|\{\\setlength\{\\tabcolsep\}\{[^}]*\}\\input\{tab_results\}\})", body, flags=re.S)
    for tok in tokens:
        if not tok or not tok.strip():
            continue
        if tok.startswith(r"\section"):
            star = tok.startswith(r"\section*")
            title = re.search(r"\{([^}]*)\}", tok).group(1)
            xml.append(para("Heading5" if star else "Heading1", to_runs(title, refs)))
        elif tok.startswith(r"\subsection"):
            xml.append(para("Heading2", to_runs(re.search(r"\{([^}]*)\}", tok).group(1), refs)))
        elif tok.startswith(r"\begin{figure}"):
            emit_figure(tok)
        elif "input{tab_results}" in tok:
            tex = expand_macros(strip_comments((paper / "tab_results.tex").read_text(encoding="utf-8")), macros)
            tbl, cap = table_xml(tex, refs, int(text_w * 20))
            xml.append(sect_para(sect_body2))           # close the two-column flow above the band
            xml.append(para("tablehead", cap, "<w:keepNext/><w:keepLines/>"))
            xml.append(tbl)
            xml.append(sect_para(sect_band1))           # one-column band holding the table
        else:
            for p in re.split(r"\n\s*\n", tok):
                p = p.strip()
                if p:
                    xml.append(para("BodyText", to_runs(p, refs)))
    xml.append(para("Heading5", [("References", {})]))
    for k in refs.keys:
        m = re.search(r"\\bibitem\{" + re.escape(k) + r"\}(.*?)(?=\\bibitem\{|\\end\{thebibliography\})", refs.bbl, re.S)
        xml.append(para("references", bib_runs(m.group(1), refs), '<w:ind w:start="17.70pt" w:hanging="17.70pt"/>'))
    xml.append(sect_para(sect_body2))

    new_doc = head + "<w:body>" + "".join(xml) + final_sect + "</w:body></w:document>"
    leftovers = sorted(set(re.findall(r"\\[A-Za-z]+", re.sub(r"<[^>]+>", "", new_doc))))
    if refs.missing or leftovers or "??" in re.sub(r"<[^>]+>", "", new_doc):
        sys.exit(f"CONVERSION GATE FAILED: unresolved {refs.missing}; LaTeX left {leftovers}")
    (work / "word/document.xml").write_text(new_doc, encoding="utf-8")

    rels_p = work / "word/_rels/document.xml.rels"
    rels = rels_p.read_text(encoding="utf-8")
    (work / "word/media").mkdir(exist_ok=True)
    add = []
    for rid, png in media:
        shutil.copy(png, work / "word/media" / png.name)
        add.append(f'<Relationship Id="{rid}" Type="{NS[FLAVOUR]["img_rel"]}" Target="media/{png.name}"/>')
    rels_p.write_text(rels.replace("</Relationships>", "".join(add) + "</Relationships>"), encoding="utf-8")
    ct_p = work / "[Content_Types].xml"; ct = ct_p.read_text(encoding="utf-8")
    if 'Extension="png"' not in ct:
        ct_p.write_text(ct.replace("<Types ", "<Types ", 1).replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1), encoding="utf-8")
    shutil.rmtree(imgdir)

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        ct_file = work / "[Content_Types].xml"
        z.write(ct_file, "[Content_Types].xml")
        for f in sorted(work.rglob("*")):
            if f.is_file() and f != ct_file:
                z.write(f, f.relative_to(work).as_posix())
    shutil.rmtree(work)
    print(f"ok ({FLAVOUR} OOXML): {len(media)} figures, 1 table, {len(refs.keys)} references; LaTeX residue none; wrote {out}")


if __name__ == "__main__":
    main()

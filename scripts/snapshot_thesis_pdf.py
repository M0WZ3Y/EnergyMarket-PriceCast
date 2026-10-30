"""Versioned snapshots of the compiled thesis PDF — scripts/snapshot_thesis_pdf.py

    python scripts/snapshot_thesis_pdf.py                 # snapshot the current build
    python scripts/snapshot_thesis_pdf.py --source X.pdf  # snapshot another file
    python scripts/snapshot_thesis_pdf.py --note "audit fixes M1-M5"

Copies the PDF into Thesis_wiring/versions/ as thesis_vNN_YYYY-MM-DD.pdf, where
NN is the next version number and the date is the day the PDF was BUILT (its
own CreationDate metadata; file mtime only as a fallback), not the day of the
snapshot. An identical file (same
sha256) is never stored twice. Every version gets a row in
Thesis_wiring/versions/VERSIONS.md: version, build date, pages, git HEAD at
snapshot time, sha256 and a note.

The versions folder is excluded from git (.git/info/exclude): the repo is
public and thesis builds carry unpublished results (CLAUDE.md, Publishing).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "thesis" / "latex" / "Latex template 2018" / "AUTthesis.pdf"
DEST = REPO / "Thesis_wiring" / "versions"
INDEX = DEST / "VERSIONS.md"
HEADER = (
    "# Thesis PDF versions\n\n"
    "Snapshots of the compiled thesis, oldest first. Named `thesis_vNN_YYYY-MM-DD.pdf`\n"
    "(build date = the PDF's own creation date). Add a version with\n"
    "`python scripts/snapshot_thesis_pdf.py --note \"...\"`. Not in git: the repo is public.\n\n"
    "| Version | File | Build date | Pages | git HEAD | sha256 (first 12) | Note |\n"
    "|---|---|---|---|---|---|---|\n"
)
NAME = re.compile(r"thesis_v(\d+)_\d{4}-\d{2}-\d{2}\.pdf$")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pages(path: Path) -> str:
    try:
        import pymupdf
        with pymupdf.open(path) as d:
            return str(d.page_count)
    except Exception:
        return "?"


def build_date(path: Path) -> str:
    """The PDF's own CreationDate (written by XeLaTeX at build time), falling
    back to the file's mtime. File times are unreliable: copying a PDF into
    another folder can restamp it with the day of the copy."""
    try:
        import pymupdf
        with pymupdf.open(path) as d:
            m = re.match(r"D:(\d{4})(\d{2})(\d{2})", d.metadata.get("creationDate") or "")
        if m:
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    except Exception:
        pass
    return dt.date.fromtimestamp(path.stat().st_mtime).isoformat()


def git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO,
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "?"


def snapshot(source: Path, note: str, head: str | None = None) -> Path | None:
    DEST.mkdir(parents=True, exist_ok=True)
    if not INDEX.exists():
        INDEX.write_text(HEADER, encoding="utf-8")
    digest = sha256(source)
    existing = sorted(DEST.glob("thesis_v*_*.pdf"))
    for p in existing:
        if sha256(p) == digest:
            print(f"unchanged: {source.name} is already stored as {p.name}")
            return None
    nums = [int(m.group(1)) for p in existing if (m := NAME.search(p.name))]
    version = max(nums, default=0) + 1
    built = build_date(source)
    target = DEST / f"thesis_v{version:02d}_{built}.pdf"
    shutil.copy2(source, target)  # copy2 keeps the build's modification time
    row = (f"| v{version:02d} | `{target.name}` | {built} | {pages(target)} | "
           f"`{head or git_head()}` | `{digest[:12]}` | {note} |\n")
    with open(INDEX, "a", encoding="utf-8") as f:
        f.write(row)
    print(f"stored {target.relative_to(REPO)}")
    return target


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=SOURCE)
    ap.add_argument("--note", default="")
    ap.add_argument("--head", default=None, help="git commit the build came from, if not HEAD")
    a = ap.parse_args()
    snapshot(a.source, a.note, a.head)

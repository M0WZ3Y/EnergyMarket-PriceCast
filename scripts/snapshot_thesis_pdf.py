"""Versioned snapshots of the thesis — scripts/snapshot_thesis_pdf.py

    python scripts/snapshot_thesis_pdf.py --note "what changed"   # snapshot the current build
    python scripts/snapshot_thesis_pdf.py --source X.pdf --head <commit> --note "..."   # backfill

Each version is a folder Thesis_wiring/versions/vNN_YYYY-MM-DD/ holding
  thesis_vNN_YYYY-MM-DD.pdf   the compiled thesis
  docs/                       the markdown and hand-off files as they stood at
                              that version (DOCS below), with their repo paths
  MANIFEST.md                 where each doc came from, and which were not
                              recoverable for this version
NN is the next version number; the date is the day the PDF was BUILT (its own
CreationDate metadata; file mtime only as a fallback), because copying a PDF
restamps its file time. A PDF identical (sha256) to a stored one is skipped.
Thesis_wiring/versions/VERSIONS.md gets one row per version.

Doc provenance. A git-tracked doc is extracted from the version's commit
(`git show <head>:<path>`), so it is exact. An untracked doc is copied only
if its last modification is not later than the version's cutoff (the later
of the PDF build time and the head commit time, plus SLACK); a newer one has
overwritten the state of that version and is listed as not recoverable rather
than copied, so a folder never shows a doc from a different version. A doc
created after the cutoff did not exist at that version and is left out.

Thesis_wiring/versions/ is in .git/info/exclude: the repo is public and these
files carry unpublished results (CLAUDE.md, Publishing).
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
# Markdown and hand-off files that describe the state of the thesis. Globs are
# expanded against the working tree and against the version's commit.
DOCS = [
    "Thesis_wiring/*.md",
    "Thesis_wiring/*.txt",
    "thesis/WRITING_HANDOFF.md",
    "thesis/APPROVALS.md",
    "thesis/CONVERSION_QUEUE.md",
    "thesis/outline.md",
    "thesis/page_ledger.csv",
    "THESIS-BRIEF.md",
    "CHECKLIST.md",
    "NEXT_SESSION.md",
]
HEADER = (
    "# Thesis versions\n\n"
    "One folder per version, oldest first: `vNN_YYYY-MM-DD/` with the compiled PDF, the\n"
    "markdown and hand-off files as they stood at that version (`docs/`), and a `MANIFEST.md`\n"
    "of where each doc came from. Build date = the PDF's own creation date. Add a version with\n"
    "`python scripts/snapshot_thesis_pdf.py --note \"...\"`. Not in git: the repo is public.\n\n"
    "| Version | Folder | Build date | Pages | git HEAD | Docs | sha256 (first 12) | Note |\n"
    "|---|---|---|---|---|---|---|---|\n"
)
NAME = re.compile(r"^v(\d+)_\d{4}-\d{2}-\d{2}$")
# A doc saved in the same few minutes as the build or the commit belongs to that
# version (e.g. an APPROVALS line written right before its commit).
SLACK = dt.timedelta(minutes=5)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pdf_info(path: Path) -> tuple[str, dt.datetime | None]:
    """(pages, build datetime) from the PDF itself."""
    try:
        import pymupdf
        with pymupdf.open(path) as d:
            pages = str(d.page_count)
            m = re.match(r"D:(\d{14})", d.metadata.get("creationDate") or "")
        return pages, (dt.datetime.strptime(m.group(1), "%Y%m%d%H%M%S") if m else None)
    except Exception:
        return "?", None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout


def git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, check=True).stdout


def tracked_at(head: str) -> set[str]:
    return set(git("ls-tree", "-r", "--name-only", head).splitlines())


def doc_candidates(head: str) -> list[str]:
    at_head = tracked_at(head)
    paths: set[str] = set()
    for pat in DOCS:
        paths |= {p.relative_to(REPO).as_posix() for p in REPO.glob(pat) if p.is_file()}
        rx = re.compile("^" + re.escape(pat).replace(r"\*", "[^/]*") + "$")
        paths |= {p for p in at_head if rx.match(p)}
    return sorted(paths)


def collect_docs(folder: Path, head: str, cutoff: dt.datetime) -> tuple[list[str], int]:
    at_head = tracked_at(head)
    tracked_now = set(git("ls-files").splitlines())
    lines, n = [], 0
    for rel in doc_candidates(head):
        target = folder / "docs" / rel
        work = REPO / rel
        if rel in at_head:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git_bytes("show", f"{head}:{rel}"))
            lines.append(f"| `{rel}` | git `{head}` (exact) |")
            n += 1
        elif rel in tracked_now:
            continue  # tracked later, did not exist at this version
        elif work.exists():
            st = work.stat()
            mtime = dt.datetime.fromtimestamp(st.st_mtime)
            # st_ctime is the CREATION time on Windows (the platform this repo
            # runs on); a doc created after the cutoff did not exist yet.
            created = dt.datetime.fromtimestamp(getattr(st, "st_birthtime", st.st_ctime))
            if created > cutoff + SLACK:
                continue
            if mtime <= cutoff + SLACK:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(work, target)
                when = "before the cutoff" if mtime <= cutoff else "within minutes of the cutoff"
                lines.append(f"| `{rel}` | working copy, last modified {mtime:%Y-%m-%d %H:%M} ({when}) |")
                n += 1
            else:
                lines.append(f"| `{rel}` | **not recoverable** — untracked, modified {mtime:%Y-%m-%d %H:%M}, after this version |")
    return lines, n


def snapshot(source: Path, note: str, head: str | None = None) -> Path | None:
    DEST.mkdir(parents=True, exist_ok=True)
    if not INDEX.exists():
        INDEX.write_text(HEADER, encoding="utf-8")
    digest = sha256(source)
    folders = sorted(p for p in DEST.iterdir() if p.is_dir() and NAME.match(p.name))
    for f in folders:
        for pdf in f.glob("thesis_v*.pdf"):
            if sha256(pdf) == digest:
                print(f"unchanged: {source.name} is already stored as {f.name}/{pdf.name}")
                return None
    version = max((int(NAME.match(f.name).group(1)) for f in folders), default=0) + 1
    head = head or git("rev-parse", "--short", "HEAD").strip()
    pages, built_at = pdf_info(source)
    built_at = built_at or dt.datetime.fromtimestamp(source.stat().st_mtime)
    head_time = dt.datetime.fromisoformat(git("log", "-1", "--format=%ad", "--date=iso-strict", head).strip()).replace(tzinfo=None)
    cutoff = max(built_at, head_time)
    tag = f"v{version:02d}_{built_at:%Y-%m-%d}"
    folder = DEST / tag
    folder.mkdir()
    pdf = folder / f"thesis_{tag}.pdf"
    shutil.copy2(source, pdf)
    lines, n_docs = collect_docs(folder, head, cutoff)
    (folder / "MANIFEST.md").write_text(
        f"# {tag}\n\n"
        f"- PDF: `{pdf.name}` — built {built_at:%Y-%m-%d %H:%M}, {pages} pages, sha256 `{digest}`\n"
        f"- git HEAD: `{head}` ({head_time:%Y-%m-%d %H:%M}); doc cutoff {cutoff:%Y-%m-%d %H:%M}\n"
        f"- Note: {note}\n\n"
        "## Docs\n\n| File | Source |\n|---|---|\n" + "\n".join(lines) + "\n",
        encoding="utf-8")
    with open(INDEX, "a", encoding="utf-8") as f:
        f.write(f"| {tag[:3]} | `{tag}/` | {built_at:%Y-%m-%d} | {pages} | `{head}` | {n_docs} | `{digest[:12]}` | {note} |\n")
    print(f"stored {folder.relative_to(REPO)} ({n_docs} docs)")
    return folder


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=SOURCE)
    ap.add_argument("--note", default="")
    ap.add_argument("--head", default=None, help="git commit the build came from (default: HEAD)")
    a = ap.parse_args()
    snapshot(a.source, a.note, a.head)

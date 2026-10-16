"""Build the code-only pricecast-live branch -- scripts/export_live_branch.py

The repo is public and thesis writing is never pushed (CLAUDE.md, 2026-08-30),
so the cloud runner gets an ORPHAN branch built from an allow-list: the import
closure of the live entry points plus the data they read. It shares no history
with the working branch. This script commits into a scratch worktree and never
pushes; pushing is the author's call each time.

    python scripts/export_live_branch.py --worktree <dir>
"""

from __future__ import annotations

import argparse
import ast
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ENTRY_POINTS = [Path("scripts/daily_run.py"), Path("scripts/run_health.py"), Path("scripts/refresh_live_model.py")]
DATA = [Path("configs"), Path("app/forecast_site"), Path("requirements-live.txt"), Path("constraints-live.txt"), Path("ci"),
        Path("pytest.ini")]  # markers resolve under --strict-markers
# private: shipped only inside the encrypted bundle (ci/bundle.py), never in the branch
BUNDLED = ("data/processed/live_v2/", "data/raw/live_v2/", "reports/tables/live_ladder.csv", "models/")
# The cloud runs `pytest -m "not network"` (test_loaders' benchmark download is the only network-marked test).
# The live pipeline's leakage coverage is the test files still listed in TESTS below.
# Excluded on purpose (they need thesis-era data or shap, neither of which ships to the cloud):
#   test_shap.py, test_run_shap.py: need shap (thesis interpretability), not part of the live run
#   test_regime_threshold.py: needs committed thesis validation predictions (data/processed/validation_preds)
#   test_suite_integrity.py: runs tests/test_regime_threshold.py in a subprocess (absent here)
TESTS = [Path("tests/test_no_network_in_features.py"), Path("tests/test_run_health.py"),
         # leakage tests (grep -li leakage tests/*.py), listed explicitly, no globbing
         Path("tests/conftest.py"), Path("tests/test_ensemble.py"), Path("tests/test_evaluation.py"),
         Path("tests/test_features.py"), Path("tests/test_ladder_inputs.py"), Path("tests/test_leakage_guard.py"),
         Path("tests/test_loaders.py"), Path("tests/test_models.py"), Path("tests/test_physical_exog.py"),
         Path("tests/test_physical_features.py")]
GENERATED = ".github/"
DENY = ("thesis/", "Thesis_wiring/", "defense/", "docs/", "logs/", "Thesis References/",
        "CHECKLIST.md", "NEXT_SESSION.md", "WRITING_HANDOFF.md", "APPROVALS.md", "THESIS-BRIEF.md")


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout
    return [Path(p) for p in out.splitlines()]


def assert_publishable(paths) -> None:
    for p in paths:
        s = Path(p).as_posix()
        if s.startswith(DENY) or s in DENY or s.startswith(BUNDLED):
            raise ValueError(f"refusing to export {s}: thesis/documentation is never pushed")


def _module_file(mod: str, root: Path = REPO_ROOT) -> Path | None:
    rel = Path(*mod.split("."))
    for cand in (rel.with_suffix(".py"), rel / "__init__.py"):
        if (root / cand).exists():
            return cand
    return None


def closure(entry_points, root: Path = REPO_ROOT) -> set[Path]:
    seen, todo = set(), list(entry_points)
    while todo:
        f = Path(todo.pop())
        if f in seen:
            continue
        seen.add(f)
        for node in ast.walk(ast.parse((root / f).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                # `from pkg import sub` may name a submodule: resolve pkg.sub too (non-modules yield None)
                names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            else:
                names = []
            for n in names:
                parts = n.split(".")
                for i in range(1, len(parts) + 1):  # package __init__ files too
                    m = _module_file(".".join(parts[:i]), root)
                    if m and m not in seen:
                        todo.append(m)
    return seen


def export_paths() -> list[Path]:
    tracked = tracked_files()
    keep = closure(ENTRY_POINTS + TESTS)  # TESTS are walked too: their imports must ship with them
    out = sorted(p for p in tracked if p in keep or any(p == d or d in p.parents for d in DATA))
    assert_publishable(out)
    return out


GITIGNORE = "\n".join(["__pycache__/", "*.pyc", ".pytest_cache/", "/models/", "data/processed/", "data/raw/",
                       "data/live_cache/", "/reports/", "health.txt", "*.tmp"]) + "\n"
GITATTRIBUTES = "*.enc binary\n"  # sealed state must never be line-ending converted
# written by the cloud runs: a re-export must never clobber or delete them
CLOUD_STATE = ("app/forecast_site/data/", "state/")


def is_cloud_state(p: Path) -> bool:
    return Path(p).as_posix().startswith(CLOUD_STATE)


def check_worktree(wt: Path) -> None:
    if not (Path(wt) / ".git").exists():
        raise SystemExit(f"{wt} is not a git repo: run `git init` there first (the export never creates one)")


def check_source_clean(root: Path = REPO_ROOT) -> None:
    """Closure reads the working copy but files ship from HEAD: they must agree."""
    out = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=True).stdout
    dirty = [ln for ln in out.splitlines() if not ln.startswith("??")]
    if dirty:
        raise SystemExit("source tree has uncommitted changes to tracked files; commit or stash first:\n" + "\n".join(dirty))


def check_bundle_release(paths) -> None:
    if Path("ci/BUNDLE_RELEASE") not in {Path(p) for p in paths}:
        raise SystemExit("ci/BUNDLE_RELEASE is not committed: the cloud run cannot fetch the private bundle without it")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worktree", required=True, type=Path)
    wt = ap.parse_args().worktree
    check_worktree(wt)
    check_source_clean()
    paths = export_paths()
    check_bundle_release(paths)
    for p in paths:  # from the committed HEAD blob, never the working copy
        if is_cloud_state(p) and (wt / p).exists():
            continue  # cloud-written state wins over the seed in HEAD
        blob = subprocess.run(["git", "show", f"HEAD:{p.as_posix()}"], cwd=REPO_ROOT, capture_output=True, check=True).stdout
        (wt / p).parent.mkdir(parents=True, exist_ok=True)
        (wt / p).write_bytes(blob)
    (wt / ".github/workflows").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO_ROOT / "ci/pricecast.yml", wt / ".github/workflows/pricecast.yml")
    (wt / ".gitignore").write_text(GITIGNORE, encoding="utf-8", newline="\n")
    (wt / ".gitattributes").write_text(GITATTRIBUTES, encoding="utf-8", newline="\n")
    subprocess.run(["git", "add", "-A"], cwd=wt, check=True)
    tracked = subprocess.run(["git", "ls-files"], cwd=wt, capture_output=True, text=True, check=True).stdout.splitlines()
    assert_publishable(Path(t) for t in tracked)  # what is about to be committed, not just what was copied
    lost = sorted(p.as_posix() for p in paths if p.as_posix() not in set(tracked))
    if lost:  # .gitignore must never swallow code (an unanchored `models/` once dropped src/models)
        raise SystemExit("export paths missing from the commit (ignored?): " + ", ".join(lost))
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout.strip()
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=wt).returncode == 0:
        print(f"nothing changed since the last export of {head}; NOT pushed")
        return 0
    subprocess.run(["git", "commit", "-m", f"pricecast-live: code export from {head}"], cwd=wt, check=True)
    print(f"exported {len(paths)} files to {wt}; NOT pushed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# PriceCast on GitHub Actions — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The daily PriceCast runs (ex-ante, shadow, scoring, Surge publish) happen on GitHub-hosted runners, so the site keeps updating with the author's PC off.

**Architecture:** A code-only **orphan branch `pricecast-live`** in the existing public repo, built by a local export script from an allow-list (the import closure of the three live entry points + their data). It carries no history from `live/entsoe-v2`, so nothing under `thesis/` can reach GitHub. A scheduled workflow on that branch runs `daily_run.py`, then health, then publishes to Surge, and commits the run's state (write-once forecasts, history, live cache) back to the branch. Served models (911 MB, mostly one SARIMAX pickle) travel as a GitHub Release asset uploaded from the PC after each refit; weekly refits stay local in phase 1.

**Tech Stack:** GitHub Actions (`windows-latest` runner, for numerical parity with the PC that fitted the pickles), Python 3.11.9, pinned libraries, surge@0.44.4 via `SURGE_LOGIN`/`SURGE_TOKEN`.

## Global Constraints

- **Never push `live/entsoe-v2`, `main` updates, or any commit whose history contains `thesis/`, `Thesis_wiring/`, `defense/`, `docs/`, `logs/`, `CHECKLIST.md`, `NEXT_SESSION.md`, `WRITING_HANDOFF.md`, `APPROVALS.md`, `Thesis References/`.** CLAUDE.md publishing rule, 2026-08-30. This plan file itself lives in `docs/` and is never exported.
- Every push needs the author's explicit go-ahead in chat at that moment (repo is public).
- ENTSO-E token: rotated before it becomes a GitHub secret (it leaked once, rotation unconfirmed). Never echoed, never on a command line, never in a committed file.
- Forecasts stay **write-once**: the workflow fails if any existing `forecasts/*.json` is modified.
- Forecast status stays clock-derived (`forecast_status`): a runner delayed past 12:00 Berlin labels the forecast shadow, honestly. No code change to that rule.
- No change to models, features, selection, or results. Leakage tests and `tests/test_no_network_in_features.py` keep passing and run in CI before every forecast.
- Pinned versions = the PC's venv today: pandas==3.0.3, numpy==2.4.6, scipy==1.17.1, scikit-learn==1.9.0, statsmodels==0.14.6, lightgbm==4.6.0, tensorflow==2.21.0, keras==3.15.0, holidays==0.99, requests==2.34.2, PyYAML==6.0.3, epftoolbox @ git+https://github.com/jeslago/epftoolbox.git@47d6e0629f65ebd19d3c12cb5689dbad0c2ea078.
- Third-party actions pinned to a release >= 2 weeks old (same rule as surge@0.44.4).

## Decision gates (author, before Task 6)

1. **Publishing results early.** The export includes `data/processed/live_v2/` (walk-forward frames, 31 MB) and `reports/tables/live_ladder.csv`: the daily run needs them for the rolling band and the model note. That publishes the v2 ladder results before the defense. The site already shows the served model's test rMAE, but not the full frames. Alternatives: (a) push them, (b) export only the served rungs' frames (R3, R3x), (c) ship them inside the private release asset instead of the branch. Recommendation: (c) if the author wants results kept private, otherwise (b).
2. **ENTSO-E data redistribution.** `data/raw/live_v2/` (10.8 MB snapshot) would become public. Check ENTSO-E Transparency terms of use for redistribution with attribution before export; if unclear, ship it in the release asset instead.
3. **Token rotation** done by the author on the ENTSO-E portal.

## File Structure

| File | Responsibility |
|---|---|
| `scripts/export_live_branch.py` (create) | Build the `pricecast-live` tree from an allow-list; refuse any denied path; commit it to the orphan branch in a scratch worktree. Never pushes. |
| `tests/test_export_live_branch.py` (create) | Denylist guard, closure completeness, no untracked files. |
| `requirements-live.txt` (create, exported) | Exact pins above, nothing else (no jupyter/streamlit/playwright). |
| `ci/pricecast.yml` (create; exported to `.github/workflows/pricecast.yml`) | Schedule, run, health, write-once check, state commit, Surge publish. |
| `ci/check_write_once.py` (create, exported) | Fails if a committed forecast file changed. |
| `ci/fetch_models.py` (create, exported) | Download + sha256-verify the model release asset into `models/live/`. |
| `scripts/upload_models.py` (create, local only) | Pack `models/live/` + sha256 manifest into one archive for the release. |
| `scripts/run_daily.ps1` (modify) | Add a `-NoDeploy` switch for the parallel-run phase; later the local tasks are disabled. |

---

### Task 1: Export script with an allow-list and a denylist guard

**Files:**
- Create: `scripts/export_live_branch.py`
- Test: `tests/test_export_live_branch.py`

**Interfaces:**
- Produces: `closure(entry_points: list[Path]) -> set[Path]` (repo-relative tracked .py files reachable by import), `export_paths() -> list[Path]`, `assert_publishable(paths) -> None` (raises `ValueError` naming the first denied path), CLI `python scripts/export_live_branch.py --worktree <dir>` that writes and commits but never pushes.

- [ ] **Step 1: Write the failing tests**

```python
from pathlib import Path

import pytest

from scripts import export_live_branch as X


def test_denied_paths_are_refused():
    for bad in ["thesis/drafts/a.md", "Thesis_wiring/x.md", "defense/p.md", "docs/superpowers/plans/p.md",
                "logs/decisions.md", "CHECKLIST.md", "NEXT_SESSION.md", "Thesis References/x.bib"]:
        with pytest.raises(ValueError, match="refusing"):
            X.assert_publishable([Path(bad)])


def test_export_is_publishable_and_tracked_only():
    paths = X.export_paths()
    X.assert_publishable(paths)
    tracked = set(X.tracked_files())
    assert all(p in tracked or p.as_posix().startswith(X.GENERATED) for p in paths)


def test_closure_covers_the_live_entry_points():
    c = {p.as_posix() for p in X.closure(X.ENTRY_POINTS)}
    for need in ["scripts/daily_run.py", "scripts/run_health.py", "app/live_service.py",
                 "src/evaluation/live_eval.py", "src/evaluation/live_ladder.py",
                 "scripts/run_ood_recalibration.py"]:
        assert need in c
    assert not any(p.startswith("scripts/defense/") for p in c)
```

- [ ] **Step 2: Run, expect FAIL** (`ModuleNotFoundError: scripts.export_live_branch`)

Run: `./.venv/Scripts/python.exe -m pytest tests/test_export_live_branch.py -v`

- [ ] **Step 3: Implement**

```python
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
DATA = [Path("configs"), Path("data/raw/live_v2"), Path("data/processed/live_v2"),
        Path("reports/tables/live_ladder.csv"), Path("app/forecast_site"), Path("requirements-live.txt"), Path("ci")]
TESTS = [Path("tests/test_no_network_in_features.py"), Path("tests/test_run_health.py")]  # + leakage tests, Task 1 step 5
GENERATED = ".github/"
DENY = ("thesis/", "Thesis_wiring/", "defense/", "docs/", "logs/", "Thesis References/",
        "CHECKLIST.md", "NEXT_SESSION.md", "WRITING_HANDOFF.md", "APPROVALS.md", "THESIS-BRIEF.md")


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout
    return [Path(p) for p in out.splitlines()]


def assert_publishable(paths) -> None:
    for p in paths:
        s = Path(p).as_posix()
        if s.startswith(DENY) or s in DENY:
            raise ValueError(f"refusing to export {s}: thesis/documentation is never pushed")


def _module_file(mod: str) -> Path | None:
    rel = Path(*mod.split("."))
    for cand in (rel.with_suffix(".py"), rel / "__init__.py"):
        if (REPO_ROOT / cand).exists():
            return cand
    return None


def closure(entry_points) -> set[Path]:
    seen, todo = set(), list(entry_points)
    while todo:
        f = Path(todo.pop())
        if f in seen:
            continue
        seen.add(f)
        for node in ast.walk(ast.parse((REPO_ROOT / f).read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else []
            for n in names:
                parts = n.split(".")
                for i in range(1, len(parts) + 1):  # package __init__ files too
                    m = _module_file(".".join(parts[:i]))
                    if m and m not in seen:
                        todo.append(m)
    return seen


def export_paths() -> list[Path]:
    tracked = tracked_files()
    keep = closure(ENTRY_POINTS) | set(TESTS)
    out = sorted(p for p in tracked if p in keep or any(p == d or d in p.parents for d in DATA))
    assert_publishable(out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worktree", required=True, type=Path)
    wt = ap.parse_args().worktree
    paths = export_paths()
    for p in paths:  # from the committed HEAD blob, never the working copy
        blob = subprocess.run(["git", "show", f"HEAD:{p.as_posix()}"], cwd=REPO_ROOT, capture_output=True, check=True).stdout
        (wt / p).parent.mkdir(parents=True, exist_ok=True)
        (wt / p).write_bytes(blob)
    (wt / ".github/workflows").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO_ROOT / "ci/pricecast.yml", wt / ".github/workflows/pricecast.yml")
    assert_publishable(Path(p).relative_to(wt) for p in wt.rglob("*") if p.is_file() and ".git" not in p.parts)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "add", "-A"], cwd=wt, check=True)
    subprocess.run(["git", "commit", "-m", f"pricecast-live: code export from {head}"], cwd=wt, check=True)
    print(f"exported {len(paths)} files to {wt}; NOT pushed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run, expect PASS.** If the closure test lists a missing module, the AST walk missed a dynamic import: add that file to `ENTRY_POINTS`, never widen to whole directories.
- [ ] **Step 5:** Add the leakage test files (`grep -l leakage tests/`) to `TESTS`; re-run.
- [ ] **Step 6: Commit** `scripts/export_live_branch.py tests/test_export_live_branch.py` (local only).

### Task 2: Pinned live requirements

**Files:** Create `requirements-live.txt`.

- [ ] **Step 1:** Write exactly the pins from Global Constraints, one per line.
- [ ] **Step 2:** In a fresh venv (`python -m venv %TEMP%\plv`), `pip install -r requirements-live.txt`, then from a scratch export (Task 1 CLI into a temp worktree) run `python -m pytest tests -q` and `python scripts/daily_run.py --offline --target 2026-10-17`. Expected: tests pass; the offline run refuses to overwrite the existing write-once forecast and exits 0.
- [ ] **Step 3:** Commit.

### Task 3: Model release asset (pack, verify, fetch)

**Files:** Create `scripts/upload_models.py` (local), `ci/fetch_models.py` (exported), test `tests/test_models_archive.py`.

**Interfaces:** `pack(src=models/live, out: Path) -> dict[str, str]` writes `models_live.zip` + `models_live.sha256.json` ({relative path: sha256}); `fetch(url, dest=models/live, manifest) -> None` raises on any hash mismatch.

- [ ] **Step 1: Failing test** — pack a tmp tree, unpack with `fetch` from a `file://` URL, assert identical bytes; corrupt one byte, assert `ValueError("sha256 mismatch")`.
- [ ] **Step 2:** Implement with `zipfile` (ZIP_DEFLATED) and `hashlib`; `fetch` uses `urllib.request` (the runner, not feature code: the no-network test does not cover `ci/`).
- [ ] **Step 3:** Measure: zip size of today's `models/live` (expect < 2 GiB, the release-asset limit). Optional saving, **only if predictions are bit-identical**: re-save SARIMAX with `remove_data=True` and compare `predict` on 10 fixed days; if not identical, leave it.
- [ ] **Step 4:** Commit. Upload is manual by the author: `gh release create models-<fit_end> models_live.zip models_live.sha256.json` (gh is not installed here; the author installs it or uses the web UI). The workflow reads the release tag from `models/RELEASE` in the branch.

### Task 4: Write-once guard

**Files:** Create `ci/check_write_once.py`, test `tests/test_check_write_once.py`.

- [ ] **Step 1: Failing test** — in a tmp git repo: commit `forecasts/2026-10-17.exante.json`; modify it; `check()` returns the path; adding a new file returns nothing.
- [ ] **Step 2: Implement** — `git diff --name-only --diff-filter=MD HEAD -- app/forecast_site/data/forecasts/`; non-empty -> print and exit 1.
- [ ] **Step 3:** Commit.

### Task 5: Workflow

**Files:** Create `ci/pricecast.yml`.

- [ ] **Step 1: Write it**

```yaml
name: PriceCast daily
on:
  schedule:
    # UTC, no DST. Berlin = UTC+2 (CEST) / UTC+1 (CET). Off the hour: GitHub
    # delays on-the-hour schedules most. Ex-ante runs all land before 10:00 UTC
    # (12:00 CEST); shadow runs after A69 (due 18:00 Berlin).
    - cron: "50 5 * * *"
    - cron: "50 6 * * *"
    - cron: "35 7 * * *"
    - cron: "20 8 * * *"
    - cron: "5 9 * * *"
    - cron: "50 16 * * *"
    - cron: "35 17 * * *"
    - cron: "20 18 * * *"
    - cron: "5 19 * * *"
  workflow_dispatch: {}
concurrency: { group: pricecast, cancel-in-progress: false }
permissions: { contents: write }
jobs:
  run:
    runs-on: windows-latest
    timeout-minutes: 60
    steps:
      - uses: actions/checkout@v4          # pin to a SHA >= 2 weeks old at implementation
        with: { ref: pricecast-live }
      - uses: actions/setup-python@v5      # same
        with: { python-version: "3.11.9", cache: pip, cache-dependency-path: requirements-live.txt }
      - run: pip install -r requirements-live.txt
      - name: models
        run: python ci/fetch_models.py
      - name: guard tests
        run: python -m pytest -q tests
      - name: daily run
        env: { ENTSOE_API_TOKEN: "${{ secrets.ENTSOE_API_TOKEN }}" }
        run: python scripts/daily_run.py
        continue-on-error: true
        id: daily
      - name: health
        shell: bash
        run: |
          code=$([ "${{ steps.daily.outcome }}" = success ] && echo 0 || echo 1)
          python scripts/run_health.py --exit-code $code | tee health.txt
      - run: python ci/check_write_once.py
      - name: commit state
        shell: bash
        run: |
          git config user.name pricecast-bot; git config user.email pricecast-bot@users.noreply.github.com
          git add -f app/forecast_site/data data/live_cache
          git diff --cached --quiet || git commit -m "state: run $(date -u +%FT%TZ)"
          git push origin pricecast-live
      - name: publish
        env: { SURGE_LOGIN: "${{ secrets.SURGE_LOGIN }}", SURGE_TOKEN: "${{ secrets.SURGE_TOKEN }}", DOMAIN: "${{ vars.SURGE_DOMAIN }}" }
        run: npx --yes surge@0.44.4 app/forecast_site $env:DOMAIN
      - name: alert
        shell: bash
        run: "! grep -q '^ALERT: ' health.txt"   # a failed job emails the author: the cloud's toast
```

- [ ] **Step 2:** `daily_run.log` is not committed (it is a local file); job logs replace it. Confirm with `grep -rn "daily_run.log" scripts app` that nothing in the run path requires it.
- [ ] **Step 3:** Lint with `actionlint` if available; otherwise a YAML parse (`python -c "import yaml,sys;yaml.safe_load(open(sys.argv[1]))" ci/pricecast.yml`).
- [ ] **Step 4:** Commit.

### Task 6: First push and dry run (author approval required, decision gates closed)

- [ ] **Step 1:** Seed state: copy today's `app/forecast_site/data/` and `data/live_cache/` into the export worktree (force-added; they are gitignored on the working branch, so they never touch its history).
- [ ] **Step 2:** Show the author `git -C <wt> ls-files` and the size; **ask before pushing**. On yes: `git -C <wt> push origin pricecast-live`.
- [ ] **Step 3:** Author adds secrets in repo Settings: `ENTSOE_API_TOKEN` (rotated), `SURGE_LOGIN`, `SURGE_TOKEN` (from `npx surge@0.44.4 token`, run by the author). Variable `SURGE_DOMAIN=pricecast-de-ci.surge.sh` (a second domain for the parallel phase).
- [ ] **Step 4:** Upload the model release (Task 3 step 4).
- [ ] **Step 5:** `workflow_dispatch` once. Expected: green job, no forecast file modified, site live at pricecast-de-ci.surge.sh.

### Task 7: Parallel run, then cutover

- [ ] **Step 1:** Three days in parallel: PC publishes pricecast-de, cloud publishes pricecast-de-ci. Compare each day's cloud vs PC forecast JSON; accept if max |Δ| <= 0.01 EUR/MWh per hour (same pickles, same versions, same OS). Larger -> stop, diagnose (library drift) before cutover.
- [ ] **Step 2:** Record measured runner delay (scheduled vs actual start) for each run; if any ex-ante run started after 09:30 UTC, add an earlier cron.
- [ ] **Step 3: Cutover (author consent per step):** sync the PC's state into the branch once more; set `SURGE_DOMAIN=pricecast-de.surge.sh`; disable the 11 local `PriceCast HHMM` tasks (`schtasks /Change /DISABLE`), keep `PriceCast refresh weekly`.
- [ ] **Step 4:** decisions.md entry (dated): hosting moved, parity numbers, delay numbers, what stays local.

### Task 8: Weekly refresh path (phase 1 = local)

- [ ] **Step 1:** After the Sunday local refresh, `run_daily.ps1 -Refresh` additionally packs models (Task 3) and prints the `gh release create` line for the author. Optional later phase 2: refit on the runner, only if a timed trial on `windows-latest` finishes in < 5 h (6 h job limit).

## Known risks

- **GitHub disables schedules after 60 days without repository activity** on public repos. The bot's state commits should count as activity; verify on the docs at implementation, and add a monthly reminder if not.
- **Scheduled runs are delayed** (often 5–30 min, worse at peak). The status rule keeps a late forecast honest; the five ex-ante crons give margin.
- **Two writers** to the forecast store during the parallel phase: avoided by separate domains and by the PC staying the source of truth until cutover.
- The repo's `main` already carries 14 `thesis/` files from before the 2026-08-30 rule; this plan does not touch `main`.

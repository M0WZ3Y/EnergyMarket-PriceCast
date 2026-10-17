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
    assert all(p in tracked for p in paths)
    assert not any(p.as_posix().startswith(".github/") for p in paths)  # the workflow lives on main only


def test_closure_covers_the_live_entry_points():
    c = {p.as_posix() for p in X.closure(X.ENTRY_POINTS)}
    for need in ["scripts/daily_run.py", "scripts/run_health.py", "app/live_service.py",
                 "src/evaluation/live_eval.py", "src/evaluation/live_ladder.py",
                 "scripts/run_ood_recalibration.py"]:
        assert need in c
    assert not any(p.startswith("scripts/defense/") for p in c)


def test_private_results_are_never_exported():
    for bad in ["data/processed/live_v2/R3/lightgbm.csv", "reports/tables/live_ladder.csv",
                "data/raw/live_v2/entsoe_de_2019_2026.csv", "models/live/shadow/served.json"]:
        with pytest.raises(ValueError, match="refusing"):
            X.assert_publishable([Path(bad)])


def test_closure_follows_from_package_import_of_a_submodule(tmp_path):
    # `from pkg import sub` names a submodule: the AST sees only `pkg`, so the walk must resolve `pkg.sub` too
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "pkg" / "sub.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "entry.py").write_text("from pkg import sub\n", encoding="utf-8")
    c = {p.as_posix() for p in X.closure([Path("entry.py")], root=tmp_path)}
    assert "pkg/sub.py" in c


def test_every_exported_module_has_its_imports_exported():
    # the export is the closure of ENTRY_POINTS + TESTS: any module a shipped file imports must also ship
    exported = X.export_paths()
    shipped = set(exported)
    for p in exported:
        if p.suffix == ".py":
            missing = X.closure([p]) - shipped
            assert not missing, f"{p.as_posix()} imports unexported {sorted(m.as_posix() for m in missing)}"


import subprocess


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout


def test_constraints_file_ships():
    assert Path("constraints-live.txt") in X.export_paths()


def test_generated_gitignore_content():
    assert X.GITIGNORE.splitlines() == ["__pycache__/", "*.pyc", ".pytest_cache/", "/models/", "data/processed/",
                                        "data/raw/", "data/live_cache/", "/reports/", "health.txt", "*.tmp"]


def test_refuses_worktree_that_is_not_a_git_repo(tmp_path):
    with pytest.raises(SystemExit, match="not a git repo"):
        X.check_worktree(tmp_path)
    _git(tmp_path, "init", "-q")
    X.check_worktree(tmp_path)


def test_refuses_dirty_tracked_source_but_ignores_untracked(tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "a.py").write_text("x = 1\n")
    _git(tmp_path, "add", "a.py")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c")
    (tmp_path / "scratch.txt").write_text("u")
    X.check_source_clean(tmp_path)  # untracked only: fine
    (tmp_path / "a.py").write_text("x = 2\n")
    with pytest.raises(SystemExit, match="uncommitted"):
        X.check_source_clean(tmp_path)


def test_refuses_without_bundle_release():
    with pytest.raises(SystemExit, match="BUNDLE_RELEASE"):
        X.check_bundle_release([Path("ci/bundle.py")])
    X.check_bundle_release([Path("ci/BUNDLE_RELEASE")])


def test_cloud_state_is_never_overwritten_from_head():
    assert X.is_cloud_state(Path("app/forecast_site/data/forecasts/2026-10-17.exante.json"))
    assert X.is_cloud_state(Path("state/entsoe_recent.csv.enc"))
    assert not X.is_cloud_state(Path("app/forecast_site/index.html"))


def test_gitignore_does_not_swallow_exported_code(tmp_path):
    # root-level private dirs are ignored; src/models (exported code) must not be
    _git(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_text(X.GITIGNORE)
    for rel in ["src/models/naive.py", "models/live/m.bin", "reports/t.csv", "data/processed/x.csv"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x")
    _git(tmp_path, "add", "-A")
    assert _git(tmp_path, "ls-files", "--", "src", "models", "reports", "data").split() == ["src/models/naive.py"]


def test_sealed_files_are_binary_for_git():
    assert "*.enc binary" in X.GITATTRIBUTES

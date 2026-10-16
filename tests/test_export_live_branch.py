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

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_write_once", ROOT / "ci" / "check_write_once.py")
cwo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cwo)

FORECAST = "app/forecast_site/data/forecasts/2026-10-17.exante.json"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.name", "test")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "commit.gpgsign", "false")
    f = tmp_path / FORECAST
    f.parent.mkdir(parents=True)
    f.write_text('{"issued": "2026-10-17", "p": [1.0]}\n')
    (tmp_path / "README.md").write_text("hello\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "seed")
    return tmp_path


def test_modified_forecast_is_reported(repo):
    (repo / FORECAST).write_text('{"issued": "2026-10-17", "p": [2.0]}\n')
    assert cwo.check(repo) == [FORECAST]


def test_deleted_forecast_is_reported(repo):
    (repo / FORECAST).unlink()
    assert cwo.check(repo) == [FORECAST]


def test_staged_rename_reports_old_path(repo):
    new = "app/forecast_site/data/forecasts/2026-10-17-renamed.exante.json"
    _git(repo, "mv", FORECAST, new)
    assert cwo.check(repo) == [FORECAST]


def test_new_untracked_forecast_is_allowed(repo):
    new = "app/forecast_site/data/forecasts/2026-10-18.exante.json"
    (repo / new).write_text('{"issued": "2026-10-18"}\n')
    assert cwo.check(repo) == []


def test_modified_file_outside_forecasts_is_ignored(repo):
    (repo / "README.md").write_text("changed\n")
    assert cwo.check(repo) == []


def test_main_returns_1_and_prints_path_when_violation(repo, monkeypatch, capsys):
    (repo / FORECAST).write_text("tampered\n")
    monkeypatch.setattr(cwo, "REPO_ROOT", repo)
    assert cwo.main() == 1
    assert FORECAST in capsys.readouterr().out


def test_main_returns_0_when_clean(repo, monkeypatch):
    monkeypatch.setattr(cwo, "REPO_ROOT", repo)
    assert cwo.main() == 0


def test_git_failure_raises_not_clean(tmp_path):
    # Not a git repository: must fail loudly, never report "clean".
    with pytest.raises(subprocess.CalledProcessError):
        cwo.check(tmp_path)

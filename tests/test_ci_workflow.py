"""The workflow lives on the thesis repo's default branch (schedules fire only there)
and runs the code-only orphan branch pricecast-live (decision: same repo, 2026-10-17)."""

from pathlib import Path

import yaml

WF = Path(__file__).resolve().parents[1] / "ci" / "pricecast.yml"


def steps():
    return yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["run"]["steps"]


def test_checks_out_the_export_branch():
    co = [s for s in steps() if str(s.get("uses", "")).startswith("actions/checkout@")]
    assert len(co) == 1 and co[0]["with"]["ref"] == "pricecast-live"


def test_state_is_pushed_to_the_export_branch_never_main():
    commit = next(s for s in steps() if s.get("name") == "commit state")["run"]
    assert "git push origin HEAD:pricecast-live" in commit
    assert "HEAD:main" not in WF.read_text(encoding="utf-8")


def test_drift_check_only_warns():
    s = next(s for s in steps() if s.get("name") == "workflow drift check")
    assert "::warning::" in s["run"] and "exit 1" not in s["run"]

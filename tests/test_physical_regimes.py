"""Pins the per-regime ablation export to logs/decisions.md 2026-08-29.

The 56-test family (7 variants x 8 regimes, vs baseline) and the coupling
re-encoding numbers are quoted in 4-8 / appendix ه. They are recomputed from
the exact pinned prediction files; a gate miss means a definitional divergence.
"""
from __future__ import annotations

import importlib.util
import socket
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
_spec = importlib.util.spec_from_file_location(
    "export_physical_regimes", REPO_ROOT / "scripts" / "export_physical_regimes.py")
reg = importlib.util.module_from_spec(_spec)
_real_socket = socket.socket
try:
    _spec.loader.exec_module(reg)
finally:
    # build_dashboard_data swaps socket.socket for an offline guard at import;
    # restore it so the guard does not leak into the rest of the test session.
    socket.socket = _real_socket


@pytest.fixture(scope="module")
def table():
    return reg.regime_table()


def test_family_is_56(table):
    fam = table[(table.reference == "baseline") & table.p_raw.notna()]
    assert len(fam) == 56


def test_holm_removes_6_of_11(table):
    fam = table[(table.reference == "baseline") & table.p_raw.notna()]
    assert (fam.p_raw < 0.05).sum() == 11
    assert (fam.p_holm < 0.05).sum() == 5


def test_coupling_reencoding_matches_record(table):
    cs = table[(table.regime == "coupling_stress")].set_index("variant")
    assert round(cs.loc["B1_ramp", "mae"], 3) == 14.288
    assert round(cs.loc["B1+B4", "mae"], 3) == 15.752
    assert round(cs.loc["B1+coupling_split", "mae"], 3) == 14.893
    assert round(cs.loc["B1+coupling_state", "mae"], 3) == 14.605


def test_generated_tex_rows_terminated_and_framed(table, monkeypatch, tmp_path):
    out = tmp_path / "app_physical_coupling.tex"
    monkeypatch.setattr(reg, "TEX", out)
    monkeypatch.setattr(reg, "CSV", tmp_path / "physical_regimes.csv")
    monkeypatch.setattr(reg, "regime_table", lambda: table)
    reg.main()
    text = out.read_text(encoding="utf-8")
    rows = [ln for ln in text.splitlines() if "&" in ln]
    assert len(rows) == 5          # header + 4 body rows
    DB = chr(92) * 2
    assert all(ln.rstrip().endswith(DB) or ln.rstrip().endswith(DB + ' ' + chr(92) + 'midrule') for ln in rows)
    for tok in (r"\lr{LassoLarsIC}", r"\lr{2017-10-13}", r"\lr{2017-12-31}"):
        assert tok in text
    # Rendering rules found by looking at the page (2026-10-24): U+066A has no
    # glyph in B Nazanin (tofu), and "\lr{B1} + \lr{B4}" prints as "B4 + B1".
    assert "٪" not in text
    assert r"\lr{B1} + \lr{B4}" not in text and r"\lr{B1 + B4}" in text
    assert "جهش" not in text

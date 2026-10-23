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

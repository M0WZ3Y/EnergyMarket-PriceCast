"""Tests for scripts/posthoc/b7_naive_standard.py (audit 2026-10-27, M1).

3-6 now says the project naive is a variant of the reference rule and quotes
the standard rule's MAE beside its own. Pinned here:

  * both rows of reports/posthoc/b7_naive_standard.csv, so the macro the prose
    prints cannot drift
  * the project row equal to the frozen results_canonical.csv naive row, so the
    comparison is against the number Table 4-1 prints
  * the rebuild itself, from the pinned raw prices, matching both
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

from conftest import require_thesis_data, thesis_data_path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

_spec = importlib.util.spec_from_file_location(
    "b7_naive_standard", REPO_ROOT / "scripts" / "posthoc" / "b7_naive_standard.py"
)
b7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b7)

TABLE = REPO_ROOT / "reports" / "posthoc" / "b7_naive_standard.csv"
PINNED = {
    "project (Mon D-3)": (3, 7.7501, 0.8491),
    "epftoolbox standard (Mon D-7)": (7, 8.0400, 0.8809),
}


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return pd.read_csv(TABLE).set_index("rule")


def test_both_rows_pinned(table):
    assert set(table.index) == set(PINNED)
    for rule, (lag, m, r) in PINNED.items():
        assert table.loc[rule, "monday_lag_days"] == lag
        assert table.loc[rule, "days"] == 728
        assert table.loc[rule, "MAE"] == pytest.approx(m, abs=1e-4)
        assert table.loc[rule, "rMAE"] == pytest.approx(r, abs=1e-4)


def test_project_row_is_the_frozen_naive(table):
    canon = pd.read_csv(REPO_ROOT / "reports" / "tables" / "results_canonical.csv")
    row = canon[(canon["model"] == "naive") & (canon["target"] == "hourly")].iloc[0]
    assert table.loc["project (Mon D-3)", "MAE"] == pytest.approx(row["MAE"], abs=1e-12)
    assert table.loc["project (Mon D-3)", "rMAE"] == pytest.approx(row["rMAE"], abs=1e-12)


def test_standard_rule_is_weaker_on_the_test_window(table):
    # The prose says the project variant is the stricter benchmark.
    assert table.loc["project (Mon D-3)", "MAE"] < table.loc["epftoolbox standard (Mon D-7)", "MAE"]


def test_rebuild_from_raw_prices_reproduces_the_table(table):
    raw_path = require_thesis_data(thesis_data_path("raw", "DE.csv"), "benchmark prices DE.csv")
    price = pd.read_csv(raw_path, index_col=0, parse_dates=True).iloc[:, 0].astype(float)
    frozen = pd.read_csv(b7.NAIVE, parse_dates=["origin"])
    origins = pd.DatetimeIndex(sorted(frozen["origin"].unique()))
    for rule, lags in b7.RULES.items():
        m = b7.metrics(b7.build(price, origins, lags))
        assert m["MAE"] == pytest.approx(table.loc[rule, "MAE"], abs=1e-12)
        assert m["rMAE"] == pytest.approx(table.loc[rule, "rMAE"], abs=1e-12)

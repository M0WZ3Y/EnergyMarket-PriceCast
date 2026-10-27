"""Tests for scripts/posthoc/b6_episode_concentration.py (audit 2026-10-27, M5).

4-5-1, 4-7, 5-2 and the abstracts now say the regime-aware gain is real on
the confirmatory test but sits almost entirely in one winter episode. Each
half of that sentence is pinned here, so neither can drift on its own:

  * the gate rows (all, stressed) equal the frozen dm_regime_split.csv
  * the episode rows that narrow the claim, to 1e-4
  * the daily series behind figure 19 sums to the table
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PH = REPO_ROOT / "reports" / "posthoc"

# subset: (days, stressed days, bandwidth, one-sided p, sum of d)
PINNED = {
    "all": (728, 77, 6, 0.0226, 12.6029),
    "stressed": (77, 77, 3, 0.0063, 13.0730),
    "Jan-Feb 2017": (59, 28, 3, 0.0017, 12.1704),
    "all excluding Jan-Feb 2017": (669, 49, 6, 0.3746, 0.4324),
    "stressed excluding Jan-Feb 2017": (49, 49, 3, 0.2145, 1.0629),
}


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return pd.read_csv(PH / "b6_episode_concentration.csv").set_index("subset")


def test_rows_pinned(table):
    assert set(table.index) == set(PINNED)
    for s, (n, ns, bw, p, sd) in PINNED.items():
        assert table.loc[s, "days"] == n
        assert table.loc[s, "stressed_days"] == ns
        assert table.loc[s, "bandwidth"] == bw
        assert table.loc[s, "p_one_sided"] == pytest.approx(p, abs=1e-4)
        assert table.loc[s, "sum_d"] == pytest.approx(sd, abs=1e-4)


def test_gate_rows_equal_the_frozen_confirmatory_test(table):
    split = pd.read_csv(REPO_ROOT / "reports" / "tables" / "dm_regime_split.csv").set_index("subset")
    for s in ("all", "stressed"):
        assert table.loc[s, "days"] == split.loc[s, "days"]
        assert table.loc[s, "p_one_sided"] == pytest.approx(split.loc[s, "DM p (HAC)"], abs=1e-12)


def test_the_claim_the_prose_makes(table):
    # "96.6 % of the gain accrues in Jan-Feb 2017, and without it nothing is significant"
    assert table.loc["Jan-Feb 2017", "share_of_total_gain"] == pytest.approx(0.966, abs=5e-4)
    assert table.loc["all excluding Jan-Feb 2017", "p_one_sided"] > 0.05
    assert table.loc["stressed excluding Jan-Feb 2017", "p_one_sided"] > 0.05


def test_daily_series_behind_figure_19_matches(table):
    d = pd.read_csv(PH / "b6_daily_differential.csv")
    assert len(d) == 728 and int(d["stressed"].sum()) == 77 and int(d["in_episode"].sum()) == 59
    assert d["d"].sum() == pytest.approx(table.loc["all", "sum_d"], abs=1e-9)
    assert d.loc[d["in_episode"], "d"].sum() == pytest.approx(table.loc["Jan-Feb 2017", "sum_d"], abs=1e-9)
    assert d["cum_d"].iloc[-1] == pytest.approx(d["d"].sum(), abs=1e-9)

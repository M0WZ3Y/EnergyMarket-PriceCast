"""Tests for scripts/posthoc/b9_economic_value.py (EV integration, section 4-10).

Section 4-10 rests on six post-hoc tables. Every gate value published in
docs/audit/thesis_economic_value_for_claude_code.md section 1 is pinned here
at its stated tolerance (V3's two regime-aware-vs-static p-values carry the
exact-optimum values, author decision 2026-11-01), together with the physical
checks of the battery MILP, re-solved here at the exact optimum
(mip_rel_gap = 0) for all five designs:

  - no hour both charges and discharges
  - state of charge stays in [0, E] and ends at 0
  - perfect foresight earns at least as much as every model on every day
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from conftest import require_thesis_data

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts" / "posthoc"))
PH = REPO_ROOT / "reports" / "posthoc"

_spec = importlib.util.spec_from_file_location("b9_economic_value", REPO_ROOT / "scripts" / "posthoc" / "b9_economic_value.py")
b9 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b9)

TOL = 1e-6


@pytest.fixture(scope="module")
def data():
    require_thesis_data(b9.BASE, "frozen test forecasts (data/processed/baselines)", non_empty_dir=True)
    return b9.load_matrices()


def csv(name: str, index: str | None = None) -> pd.DataFrame:
    path = require_thesis_data(PH / name, f"b9 output {name}")
    return pd.read_csv(path, index_col=index)


def test_v0_realised_price_identical(data):
    origins, y, preds = data
    assert y.shape == (728, 24) and len(origins) == 728 and set(preds) == set(b9.MODELS)


def test_v1_battery_base():
    v1 = csv("b9a_battery_base.csv", "model")
    for m, (eur, pct, loss) in b9.GATES["V1"].items():
        assert v1.loc[m, "profit_eur_2y"] == pytest.approx(eur, rel=0.005), m
        assert v1.loc[m, "pct_of_perfect"] == pytest.approx(pct, abs=0.2), m
        assert v1.loc[m, "loss_days"] == loss, m


def test_v2_battery_dm():
    v2 = csv("b9b_battery_dm.csv")
    assert list(zip(v2["model_a"], v2["model_b"])) == b9.BATTERY_DM
    for i, (eur, p2, ph) in enumerate(b9.GATES["V2"]):
        assert v2.loc[i, "delta_eur_2y"] == pytest.approx(eur, rel=0.005), i
        assert v2.loc[i, "p_two_sided"] == pytest.approx(p2, abs=0.003), i
        assert v2.loc[i, "p_holm"] == pytest.approx(ph, abs=0.003), i


def test_v3_battery_sensitivity():
    v3 = csv("b9c_battery_sensitivity.csv", "config")
    cols = ["perfect_eur"] + b9.SENS_MODELS + list(b9.SENS_DM)
    for name, vals in b9.GATES["V3"].items():
        for col, want in zip(cols, vals):
            if col == "perfect_eur":
                assert v3.loc[name, col] == pytest.approx(want, rel=0.005), (name, col)
            else:
                assert v3.loc[name, col] == pytest.approx(want, abs=0.01 if col.startswith("p2") else 0.2), (name, col)
    # the exact-optimum values that replaced the default-gap references
    assert round(v3.loc["1h, 90%", "p2 RA vs static"], 4) == 0.8015
    assert round(v3.loc["4h, 90%", "p2 RA vs static"], 4) == 0.5358


def test_v4_flex_load():
    v4 = csv("b9d_flex_load.csv", "model")
    assert v4["flat_cost_eur_2y"].iloc[0] == pytest.approx(b9.GATES["V4_flat"], rel=0.005)
    for m, (eur, pct) in b9.GATES["V4"].items():
        assert v4.loc[m, "cost_eur_2y"] == pytest.approx(eur, rel=0.005), m
        assert v4.loc[m, "pct_of_perfect_saving"] == pytest.approx(pct, abs=0.2), m


def test_v5_flex_dm():
    v5 = csv("b9e_flex_dm.csv")
    assert list(zip(v5["cheaper"], v5["than"])) == b9.FLEX_DM
    for i, (eur, p2, ph) in enumerate(b9.GATES["V5"]):
        assert v5.loc[i, "saving_eur_2y"] == pytest.approx(eur, rel=0.005), i
        assert v5.loc[i, "p_two_sided"] == pytest.approx(p2, abs=0.003), i
        assert v5.loc[i, "p_holm"] == pytest.approx(ph, abs=0.003), i


def test_v6_spread():
    v6 = csv("b9f_spread.csv", "model")
    assert v6["actual_spread_mean"].iloc[0] == pytest.approx(b9.GATES["V6_actual"], abs=0.01)
    for m, pct in b9.GATES["V6"].items():
        assert v6.loc[m, "pct_of_actual"] == pytest.approx(pct, abs=0.2), m


def test_solver_runs_at_exact_optimum():
    src = (REPO_ROOT / "scripts" / "posthoc" / "b9_economic_value.py").read_text(encoding="utf-8")
    assert 'options={"mip_rel_gap": 0}' in src


@pytest.mark.parametrize("design", [b9.BASE_DESIGN, *b9.SENS.values()],
                         ids=["2h, 90% (base)", *b9.SENS])
def test_battery_schedules_are_physical_and_perfect_foresight_never_beaten(data, design):
    _, y, preds = data
    bat = b9.Battery(*design)
    models = list(b9.MODELS) if design == b9.BASE_DESIGN else b9.SENS_MODELS
    pf = np.empty(len(y))
    for i in range(len(y)):
        pf[i] = bat.profit(bat.schedule(y[i]), y[i])
    for m in [b9.PF, *models]:
        f = y if m == b9.PF else preds[m]
        for i in range(len(y)):
            x = bat.schedule(f[i])
            c, d = x[:24], x[24:48]
            assert not (np.minimum(c, d) > TOL).any(), (m, i, "simultaneous charge and discharge")
            soc = bat.soc_matrix @ x
            assert soc.min() >= -TOL and soc.max() <= design[1] + TOL and abs(soc[-1]) <= TOL, (m, i, "SoC")
            assert bat.profit(x, y[i]) <= pf[i] + TOL, (m, i, "beats perfect foresight")


def test_ev_macros_print_the_csv_values():
    """The 4-10 macros (tables/posthoc_numbers.tex) as the checkpoint approved them, 2026-11-01."""
    import re
    tex = REPO_ROOT / "thesis" / "latex" / "Latex template 2018" / "tables"
    text = (tex / "posthoc_numbers.tex").read_text(encoding="utf-8")
    mac = dict(re.findall(r"\\newcommand\{\\(phEv\w+)\}\{\\fnum\{(.+)\}\}\s*$", text, flags=re.M))
    pinned = {"phEvPerfEur": "37,448", "phEvNaivePct": "75.5", "phEvLearPct": "89.0", "phEvLgbmPct": "87.9",
              "phEvLstmPct": "85.1", "phEvStaticPct": "90.3", "phEvRegimePct": "90.2", "phEvLearLstmEur": "1,441",
              "phEvLearLstmRel": "4.5", "phEvLearLgbmHolm": "0.0231", "phEvRaStaticP": "0.5941",
              "phEvEnsNaivePerMWyr": "2,755", "phEvNaiveDegPct": "50.1", "phEvLearDegPct": "80.6",
              "phEvStaticDegPct": "83.4", "phEvFlexStaticPct": "93.4", "phEvFlexLstmPct": "92.0",
              "phEvFlexLearPct": "91.0", "phEvFlexLstmLearHolm": "0.4429", "phEvFlexStaticLstmHolm": "0.0001",
              "phEvSpreadLear": "94.8", "phEvSpreadLgbm": "87.3", "phEvSpreadLstm": "89.9"}
    assert mac == pinned
    for name, label in [("posthoc_ev_battery.tex", "tab:ev-battery"), ("posthoc_ev_sensitivity.tex", "tab:ev-sensitivity"),
                        ("posthoc_ev_flex.tex", "tab:ev-flex")]:
        body = (tex / name).read_text(encoding="utf-8")
        assert rf"\label{{{label}}}" in body and "تحلیل تکمیلی پس از تثبیت" in body

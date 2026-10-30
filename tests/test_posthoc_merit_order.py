"""Tests for scripts/posthoc/b8_merit_order_diagnostics.py (PE integration).

Section 4-9 rests on five post-hoc tables. Every gate value published in
docs/audit/thesis_pe_integration_for_claude_code.md section 2 is pinned here
at its stated tolerance, together with the three structural gates the script
enforces before writing anything:

  J1  the snapshot price reproduces the benchmark price (the join is right)
  J2  17,472 test hours, residual load missing on exactly 2
  D0  the replicated HAC estimator reproduces the frozen confirmatory test
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from conftest import require_thesis_data, thesis_data_path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
PH = REPO_ROOT / "reports" / "posthoc"

_spec = importlib.util.spec_from_file_location(
    "b8_merit_order_diagnostics", REPO_ROOT / "scripts" / "posthoc" / "b8_merit_order_diagnostics.py"
)
b8 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b8)

RA, LEAR, LGBM = "Ensemble (regime-aware)", "LEAR-LASSO", "LightGBM"

# decile: (RL mean GW, price, slope, MAE regime-aware, MAE LEAR-LASSO, MAE LightGBM)
DECILES = {
    1: (22.29, 7.92, 2.50, 7.29, 8.06, 8.11),
    2: (30.87, 21.78, 1.08, 3.43, 4.13, 3.55),
    3: (35.52, 26.42, 0.78, 2.57, 3.02, 2.69),
    4: (38.92, 28.91, 0.50, 2.27, 2.67, 2.45),
    5: (41.76, 30.37, 0.81, 2.21, 2.62, 2.38),
    6: (44.62, 32.56, 0.59, 2.36, 2.67, 2.57),
    7: (47.88, 34.69, 0.65, 2.41, 2.78, 2.68),
    8: (51.48, 37.13, 0.45, 2.67, 3.03, 2.95),
    9: (55.82, 40.58, 1.03, 3.24, 3.56, 3.66),
    10: (63.67, 56.03, 3.39, 7.13, 6.44, 8.66),
}
# hypothesis: (days, MAE better, MAE other, one-sided p); None = not published
SEGMENTS = {
    "LEAR-LASSO better than LightGBM": (226, 5.08, 6.20, 0.0039),
    "LEAR-LASSO better than LSTM": (226, 5.08, 5.81, 0.0243),
    "LEAR-LASSO better than Ensemble (regime-aware)": (226, 5.08, 5.24, 0.2320),
    "LightGBM better than LEAR-LASSO": (218, None, None, 0.0061),
}
# variable: (Jan-Feb 2017, Jan-Feb 2016, rest of test)
EPISODE = {
    "price": (46.4, 26.0, 30.3),
    "load": (63.3, 61.8, 57.2),
    "residual_load": (49.1, 46.8, 42.8),
    "wind": (12.7, 13.6, 10.2),
    "solar": (1.6, 1.4, 4.2),
    "nuclear": (7.2, 10.4, 8.8),
    "lignite": (16.2, 16.2, 15.3),
    "hard_coal": (14.8, 12.8, 10.0),
    "gas": (8.3, 6.0, 4.7),
    "net_cross_border": (-8.3, -8.3, -6.3),
}


def _csv(name: str, index: str | None = None) -> pd.DataFrame:
    df = pd.read_csv(PH / name)
    return df.set_index(index) if index else df


def test_deciles_pinned():
    d = _csv("b8a_merit_order_deciles.csv", "decile")
    assert list(d.index) == list(range(1, 11)) and d["hours"].sum() == 17470
    for k, (rl, price, slope, ra, lear, lgbm) in DECILES.items():
        assert d.loc[k, "rl_mean_gw"] == pytest.approx(rl, abs=0.01)
        assert d.loc[k, "price_mean"] == pytest.approx(price, abs=0.01)
        assert d.loc[k, "slope_eur_mwh_per_gw"] == pytest.approx(slope, abs=0.02)
        assert d.loc[k, f"mae_{RA}"] == pytest.approx(ra, abs=0.01)
        assert d.loc[k, f"mae_{LEAR}"] == pytest.approx(lear, abs=0.01)
        assert d.loc[k, f"mae_{LGBM}"] == pytest.approx(lgbm, abs=0.01)
    # descriptive only (n = 10)
    assert d["r_mae_regime_vs_slope"].iloc[0] == pytest.approx(0.96, abs=0.01)


def test_segment_dm_pinned_and_holm_family():
    s = _csv("b8b_segment_dm.csv", "hypothesis")
    assert set(s.index) == set(SEGMENTS)
    for hyp, (days, mb, mo, p) in SEGMENTS.items():
        assert s.loc[hyp, "days"] == days
        assert s.loc[hyp, "bandwidth"] == b8.bandwidth(days)
        assert s.loc[hyp, "p_one_sided"] == pytest.approx(p, abs=0.002)
        if mb is not None:
            assert s.loc[hyp, "mae_better_daily"] == pytest.approx(mb, abs=0.01)
            assert s.loc[hyp, "mae_other_daily"] == pytest.approx(mo, abs=0.01)
    two = np.minimum(1.0, 2 * np.minimum(s["p_one_sided"], 1 - s["p_one_sided"]))
    assert np.allclose(two, s["p_two_sided"])
    from statsmodels.stats.multitest import multipletests
    assert np.allclose(multipletests(s["p_two_sided"], method="holm")[1], s["p_holm_two_sided"])


def test_episode_mix_pinned():
    m = _csv("b8c_episode_mix.csv", "window")
    cols = ["Jan-Feb 2017", "Jan-Feb 2016", "rest of test"]
    for var, vals in EPISODE.items():
        for w, v in zip(cols, vals):
            assert m.loc[w, var] == pytest.approx(v, abs=0.1), (var, w)
    assert m.loc["Jan-Feb 2017", "share_top_rl_decile"] == pytest.approx(0.26, abs=0.01)
    assert m.loc["rest of test", "share_top_rl_decile"] == pytest.approx(0.09, abs=0.01)


def test_negative_price_pinned():
    n = _csv("b8d_negative_price.csv", "set")
    neg, allh = n.loc["negative-price hours"], n.loc["all test hours"]
    assert neg["hours"] == 241 and allh["hours"] == 17472
    assert neg["rl_mean_gw"] == pytest.approx(15.2, abs=0.1)
    assert neg["wind_mean_gw"] == pytest.approx(26.8, abs=0.1)
    assert neg["inflexible_mean_gw"] == pytest.approx(14.3, abs=0.1)
    assert allh["inflexible_mean_gw"] == pytest.approx(24.0, abs=0.1)
    assert neg["inflexible_min_gw"] == pytest.approx(10.3, abs=0.1)
    assert neg[f"mae_{RA}"] == pytest.approx(25.68, abs=0.01)
    assert allh[f"mae_{RA}"] == pytest.approx(3.56, abs=0.01)


def test_hourly_profile_pinned():
    h = _csv("b8e_hourly_profile.csv")
    assert list(h["hour"]) == list(range(24))
    assert h["r_mae_vs_abs_d_rl"].iloc[0] == pytest.approx(0.05, abs=0.02)
    assert h["r_mae_vs_price_std"].iloc[0] == pytest.approx(0.93, abs=0.02)


def test_gate_d0_helper_reproduces_frozen_confirmatory_test():
    from src.evaluation.metrics import diebold_mariano_hac, loss_differential
    from src.evaluation.results import load_long_frame
    f = {m: load_long_frame(b8.BASE / b8.MODELS[m]) for m in (RA, "Ensemble (static)")}
    piv = {m: x.pivot(index="origin", columns="hour", values="y_pred").sort_index() for m, x in f.items()}
    truth = f[RA].pivot(index="origin", columns="hour", values="y_true").sort_index()
    d = loss_differential(truth.values, piv["Ensemble (static)"].values, piv[RA].values)
    frozen = pd.read_csv(REPO_ROOT / "reports" / "tables" / "dm_regime_split.csv").set_index("subset")
    assert b8.hac_p(d) == pytest.approx(frozen.loc["all", "DM p (HAC)"], abs=1e-12)
    assert b8.hac_p(d) == pytest.approx(diebold_mariano_hac(truth.values, piv["Ensemble (static)"].values, piv[RA].values), abs=1e-12)


def test_gates_j1_j2_on_the_pinned_data():
    require_thesis_data(thesis_data_path("raw", "DE.csv"), "benchmark prices DE.csv")
    n, share = b8.gate_j1()
    assert n == 26300 and share >= 0.9998
    df = b8.load_join()
    assert len(df) == 17472 and int(df["residual_load"].isna().sum()) == 2

"""Rung information sets: D = realized inputs (diagnostic), R5 = national load + residual load."""
import numpy as np
import pandas as pd

import scripts.run_live_ladder as RL
from src.evaluation import live_ladder as LL
from src.features.pipeline import build_features


def _frames():
    idx = pd.date_range("2026-01-01", periods=24 * 20, freq="h", name="timestamp")
    rng = np.random.default_rng(0)
    base = pd.DataFrame({"price": 80 + rng.standard_normal(len(idx)), "exog_1": 2e4, "exog_2": 1e4}, index=idx)
    extra = pd.DataFrame({"load_fc_national": 5.5e4, "load_act_amprion": 2.1e4, "load_act_national": 5.6e4,
                          "ws_act": 1.2e4}, index=idx)
    return base, extra


def test_rung_D_uses_realized_inputs(monkeypatch):
    base, extra = _frames()
    monkeypatch.setattr(RL, "load_entsoe", lambda: base.copy())
    monkeypatch.setattr(RL, "load_extra", lambda: extra.copy())
    df, cfg = RL.rung_inputs("D")
    assert (df["exog_1"] == 2.1e4).all() and (df["exog_2"] == 1.2e4).all() and cfg is None


def test_rung_R5_uses_national_load_and_residual_load(monkeypatch):
    base, extra = _frames()
    monkeypatch.setattr(RL, "load_entsoe", lambda: base.copy())
    monkeypatch.setattr(RL, "load_extra", lambda: extra.copy())
    df, cfg = RL.rung_inputs("R5")
    assert (df["exog_1"] == 5.5e4).all()
    X, _ = build_features(df, cfg=cfg)
    assert X["resload_D0_h00"].iloc[-1] == 5.5e4 - 1e4
    assert list(X.columns[-7:]) == [f"dow_{i}" for i in range(7)]  # LEAR ordering contract
    assert not [c for c in LL.exante(X).columns if c.startswith(("exog_2_D0_", "resload_D0_"))]


def test_D_is_never_a_selection_candidate():
    src = open(RL.__file__, encoding="utf-8").read()
    for line in src.splitlines():
        if "select_served(" in line or "exante_scores = " in line:
            assert '"D"' not in line

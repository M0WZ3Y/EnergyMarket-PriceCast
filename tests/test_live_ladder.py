import numpy as np
import pandas as pd
import pytest

from src.evaluation import live_ladder as LL


def _frame(start, n_days, bias=0.0, noise=1.0, seed=0, name="m"):
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, periods=n_days, freq="D")
    y = 50 + 10 * rng.standard_normal((n_days, 24))
    pred = y - bias + noise * rng.standard_normal((n_days, 24))
    return pd.DataFrame({
        "origin": np.repeat(days, 24), "hour": np.tile(np.arange(24), n_days),
        "y_true": y.ravel(), "y_pred": pred.ravel(), "model": name,
    })


def test_selection_functions_refuse_test_window_frames():
    leaky = _frame("2025-12-01", 60)  # crosses 2026-01-01
    with pytest.raises(AssertionError):
        LL.select_bias_window(leaky)
    with pytest.raises(AssertionError):
        LL.fit_ensembles({"a": leaky, "b": leaky}, threshold=60.0)


def test_bias_window_recovers_constant_offset():
    val = _frame("2025-07-01", 120, bias=20.0)
    w, scores = LL.select_bias_window(val)
    assert scores[w] < LL.mae_of(val) / 3


def test_regime_threshold_history_must_precede_validation():
    val = _frame("2025-07-01", 120)
    bad_hist = pd.Series(np.ones(100), index=pd.date_range("2025-06-01", periods=100, freq="h"))
    bad_hist.index = pd.date_range("2025-06-28", periods=100, freq="h")
    with pytest.raises(AssertionError):
        LL.regime_threshold(bad_hist, val)


def test_regime_threshold_picks_largest_feasible_k():
    val = _frame("2025-07-01", 180)
    hist = pd.Series(50 + 10 * np.random.default_rng(1).standard_normal(5000),
                     index=pd.date_range("2024-01-01", periods=5000, freq="h"))
    k, thr = LL.regime_threshold(hist, val)
    assert k in LL.REGIME_KS
    assert thr == pytest.approx(hist.mean() + k * hist.std())


def test_select_served_uses_full_coverage_and_lowest_mae():
    scores = pd.DataFrame([
        {"rung": "R3", "model": "LightGBM", "val_mae": 10.0, "n_days": 184},
        {"rung": "R4", "model": "LightGBM", "val_mae": 9.0, "n_days": 184},
        {"rung": "R2", "model": "LSTM", "val_mae": 5.0, "n_days": 120},  # partial coverage
    ])
    assert LL.select_served(scores) == {"rung": "R4", "model": "LightGBM", "val_mae": 9.0, "n_val_days": 184}


def test_long_frame_shape():
    days = pd.date_range("2026-01-01", periods=3, freq="D")
    Y = pd.DataFrame(np.arange(72).reshape(3, 24), index=days)
    out = LL.long_frame("x", Y, Y + 1, days)
    assert len(out) == 72 and (out.y_pred - out.y_true == 1).all()


def test_exante_features_contain_no_target_day_wind_solar():
    idx = pd.date_range("2026-01-01", periods=24 * 20, freq="h")
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"price": 80 + rng.standard_normal(len(idx)), "exog_1": 2e4 + rng.standard_normal(len(idx)),
                       "exog_2": 2e4 + rng.standard_normal(len(idx))}, index=idx)
    from src.features.pipeline import build_features

    X, _ = build_features(df)
    Xe = LL.exante(X)
    assert not [c for c in Xe.columns if c.startswith("exog_2_D0_")]
    assert len(X.columns) - len(Xe.columns) == 24
    assert [c for c in Xe.columns if c.startswith("exog_2_D-1_")]  # yesterday's renewables stay
    assert list(Xe.columns[-7:]) == [f"dow_{i}" for i in range(7)]  # LEAR's ordering contract holds
    # changing tomorrow's renewables must not change any ex-ante feature of tomorrow's row
    df2 = df.copy(); df2.loc[df.index.normalize() == idx[-1].normalize(), "exog_2"] = -999.0
    X2, _ = build_features(df2)
    pd.testing.assert_frame_equal(LL.exante(X2).iloc[[-1]], Xe.iloc[[-1]])


def test_mixed_origin_formats_parse_to_the_same_midnight(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text("origin,hour,y_true,y_pred,model\n2025-07-01,0,1,1,m\n2025-07-02 00:00:00,0,1,1,m\n")
    f = LL.read_frame(p)
    assert list(f["origin"]) == [pd.Timestamp("2025-07-01"), pd.Timestamp("2025-07-02")]


def test_exante_also_drops_residual_load_of_the_target_day():
    X = pd.DataFrame([[1.0] * 5], columns=["exog_2_D0_h00", "resload_D0_h00", "resload_D-1_h00", "exog_2_D-1_h00", "dow_0"])
    assert list(LL.exante(X).columns) == ["resload_D-1_h00", "exog_2_D-1_h00", "dow_0"]


def test_mean_ensemble_is_unweighted_average():
    a = _frame("2025-07-01", 5, seed=1, name="A"); b = _frame("2025-07-01", 5, seed=2, name="B")
    b["y_true"] = a["y_true"]
    spec = {"static": {"A": 1.0, "B": 0.0}, "regime": {"calm": {"A": 1, "B": 0}, "stressed": {"A": 1, "B": 0}}, "threshold": 1e9}
    out = LL.apply_ensembles({"A": a, "B": b}, spec)["Ensemble (mean)"]
    np.testing.assert_allclose(out["y_pred"].to_numpy(), ((a.y_pred + b.y_pred) / 2).to_numpy())


def _origins_frame(days):
    return pd.DataFrame({"origin": np.repeat(days, 24), "hour": np.tile(np.arange(24), len(days)),
                         "y_true": 1.0, "y_pred": 1.0})


def test_in_progress_walk_forward_is_not_scored(monkeypatch):
    # a run written in date order lacks its TAIL: 96% of days but stops before TEST_END
    from scripts import run_live_ladder as R

    full = pd.date_range(LL.VAL_START, LL.TEST_END, freq="D")
    monkeypatch.setattr(R, "FULL_ORIGINS", len(full))
    assert R._complete(_origins_frame(full), "full")
    assert not R._complete(_origins_frame(full[: int(len(full) * 0.96)]), "running")
    # scattered gaps (e.g. 3 missing input days) are still fine
    assert R._complete(_origins_frame(full.delete([5, 6, 40])), "gappy")


def _val_members(seed=0):
    rng = np.random.default_rng(seed)
    days = pd.date_range(LL.VAL_START, LL.VAL_END, freq="D")
    y = rng.normal(100, 30, len(days) * 24)
    base = pd.DataFrame({"origin": np.repeat(days, 24), "hour": np.tile(np.arange(24), len(days)), "y_true": y})
    return {m: base.assign(y_pred=y + rng.normal(0, s, y.size)) for m, s in zip(LL.MEMBERS, (5, 8, 12, 20))}


def test_crossfit_ensemble_scores_a_half_with_weights_fitted_on_the_other():
    # F1: the cross-fitted prediction for an Oct-Dec day may not depend on Oct-Dec actuals
    m = _val_members()
    cv0 = LL.crossfit_ensembles(m, threshold=1e9)
    hit = {k: f.assign(y_true=np.where(LL.origins(f) >= LL.CV_SPLIT, f["y_true"] * 3 + 50, f["y_true"])) for k, f in m.items()}
    cv1 = LL.crossfit_ensembles(hit, threshold=1e9)
    for n in cv0:
        late0 = cv0[n][LL.origins(cv0[n]) >= LL.CV_SPLIT]["y_pred"].to_numpy()
        late1 = cv1[n][LL.origins(cv1[n]) >= LL.CV_SPLIT]["y_pred"].to_numpy()
        np.testing.assert_allclose(late0, late1)
        assert len(cv0[n]) == len(m["LEAR-LASSO"])  # every validation row scored exactly once


def test_crossfit_bias_window_chosen_on_the_other_half():
    m = _val_members(1)["LightGBM"]
    cv = LL.crossfit_bias(m)
    # the causal correction needs one warm-up day, exactly as the R2 frames do
    assert len(cv) == len(m) - 24 and LL.origins(cv).max() <= LL.VAL_END

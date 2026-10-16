import numpy as np
import pandas as pd
import pytest

from src.evaluation import live_eval as E


def _frame(y, p, start="2026-01-05"):
    y, p = np.asarray(y, float), np.asarray(p, float)
    n = len(y) // 24
    days = pd.date_range(start, periods=n, freq="D")
    return pd.DataFrame({"origin": np.repeat(days, 24), "hour": np.tile(np.arange(24), n), "y_true": y, "y_pred": p})


def test_perfect_forecast_captures_all_value_and_hits_windows():
    rng = np.random.default_rng(0)
    y = rng.normal(100, 30, 24 * 10)
    w = E.window_value(_frame(y, y))
    assert w["value_capture"] == pytest.approx(1.0)
    assert w["cheapest_hit_rate"] == 1.0 and w["dearest_hit_rate"] == 1.0


def test_flat_forecast_captures_nothing_systematic():
    y = np.tile(np.r_[np.full(12, 50.0), np.full(12, 150.0)], 5)
    w = E.window_value(_frame(y, np.full_like(y, 100.0)))
    assert w["value_capture"] < 0.5  # flat forecast picks hour 0 for both windows -> no spread


def test_bias_sign_and_baseload():
    y = np.full(48, 100.0)
    f = _frame(y, y - 5)
    assert E.bias(f) == pytest.approx(-5.0)
    assert E.baseload_error(f) == {"mae": pytest.approx(5.0), "bias": pytest.approx(-5.0)}


def test_negative_hours_detection():
    y = np.full(24, 50.0); y[10:14] = -10.0
    p = np.full(24, 50.0); p[10:12] = -5.0; p[20] = -1.0
    r = E.negative_hours(_frame(y, p))
    assert r["n_negative_hours"] == 4 and r["detected_share"] == 0.5
    assert r["false_alarm_share"] == pytest.approx(1 / 3)


def test_band_is_fitted_on_validation_and_scored_on_test():
    rng = np.random.default_rng(1)
    yv = rng.normal(100, 10, 24 * 200); val = _frame(yv, yv + rng.normal(0, 5, yv.size))
    yt = rng.normal(100, 10, 24 * 200); test = _frame(yt, yt + rng.normal(0, 5, yt.size), start="2026-08-01")
    b = E.band_coverage(val, test)
    assert 0.75 < b["coverage"] < 0.85  # same error distribution -> ~nominal 80%
    wide = _frame(yt, yt + rng.normal(0, 20, yt.size), start="2026-08-01")
    assert E.band_coverage(val, wide)["coverage"] < 0.5  # errors grew -> band is overconfident, and says so


def test_rolling_band_uses_only_earlier_origins():
    rng = np.random.default_rng(2)
    y = rng.normal(100, 10, 24 * 40)
    p = y + rng.normal(0, 5, y.size)
    f = _frame(y, p)
    b = E.rolling_band(f, 28)
    assert b["origin"].min() == f["origin"].unique()[28]  # first 28 days have no full history
    # perturbing a day's error must not change its own band (or any earlier one)
    day = f["origin"].unique()[30]
    g = f.copy(); g.loc[g["origin"] == day, "y_true"] += 1000
    b2 = E.rolling_band(g, 28)
    upto = b["origin"] <= day
    pd.testing.assert_frame_equal(b[upto].reset_index(drop=True), b2[b2["origin"] <= day].reset_index(drop=True))


def test_rolling_band_tracks_growing_errors():
    rng = np.random.default_rng(3)
    y = rng.normal(100, 10, 24 * 200)
    scale = np.repeat(np.linspace(2, 20, 200), 24)  # errors grow steadily
    f = _frame(y, y + rng.normal(0, 1, y.size) * scale)
    late = f[f["origin"] >= f["origin"].unique()[120]]
    static = E.band_coverage(f[f["origin"] < f["origin"].unique()[100]], late)["coverage"]
    rolling = E.band_score(late, E.rolling_band(f, 28))["coverage"]
    assert static < 0.6 and abs(rolling - 0.8) < abs(static - 0.8)


def test_select_band_is_a_candidate():
    rng = np.random.default_rng(4)
    y = rng.normal(100, 10, 24 * 150)
    f = _frame(y, y + rng.normal(0, 5, y.size), start="2025-07-01")  # validation window
    assert E.select_band(f) in E.BAND_CANDIDATES


def test_select_band_refuses_test_window_frames():
    rng = np.random.default_rng(5)
    y = rng.normal(100, 10, 24 * 150)
    with pytest.raises((AssertionError, ValueError)):
        E.select_band(_frame(y, y + rng.normal(0, 5, y.size), start="2026-01-01"))

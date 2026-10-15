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

import numpy as np
import pandas as pd
import pytest

from src.evaluation.definition_gate import compare, exog_passes, price_passes


def _series(n=24 * 60, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n, freq="h")
    daily = 1000 * np.sin(np.arange(n) * 2 * np.pi / 24)
    return pd.Series(20000 + daily + rng.normal(0, 200, n), index=idx)


def test_identical_series_pass():
    s = _series()
    st = compare(s, s.copy())
    assert st["r"] == pytest.approx(1.0)
    assert st["ratio"] == pytest.approx(1.0)
    assert st["best_lag"] == 0
    assert exog_passes(st)


def test_shifted_series_reports_lag_and_fails():
    s = _series()
    st = compare(s, s.shift(2))
    assert st["best_lag"] == -2 or st["best_lag"] == 2
    assert not exog_passes(st)


def test_scaled_series_fails_on_ratio():
    s = _series()
    st = compare(s, s * 2.553)
    assert st["r"] == pytest.approx(1.0)
    assert not exog_passes(st)


def test_price_share_within_tolerance():
    s = _series()
    noisy = s.copy()
    noisy.iloc[:5] += 1.0
    st = compare(s, noisy)
    assert st["share_within_0_01"] == pytest.approx(1 - 5 / len(s))
    assert price_passes(st)
    noisy.iloc[: len(s) // 50] += 1.0
    assert not price_passes(compare(s, noisy))


def test_compare_uses_overlap_only():
    s = _series()
    st = compare(s, s.iloc[: len(s) // 2])
    assert st["n"] == len(s) // 2

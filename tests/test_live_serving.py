"""Offline tests for app/live_service.py and the served-model plan."""

import numpy as np
import pandas as pd
import pytest

from app.forecast_service import forecast_for_day
from app.live_service import PREV_DAY_PRICE, ServedModel, is_in_sample, staleness_days

Y_COLS = [f"y_h{h:02d}" for h in range(24)]


class _Const:
    """Fake member: predicts a constant, and records what it was shown."""

    def __init__(self, value):
        self.value = value

    def predict(self, X):
        return pd.DataFrame(np.full((len(X), 24), self.value), index=X.index, columns=Y_COLS)


class _EchoPrevDayMean:
    """Fake member whose forecast depends on yesterday's prices (as real ones do)."""

    def predict(self, X):
        v = float(X[PREV_DAY_PRICE].to_numpy().mean())
        return pd.DataFrame(np.full((1, 24), v), index=X.index, columns=Y_COLS)


def _row(prev_day_max: float) -> pd.DataFrame:
    row = pd.DataFrame([np.zeros(24)], columns=PREV_DAY_PRICE, index=[pd.Timestamp("2026-10-16")])
    row.iloc[0, 5] = prev_day_max
    return row


def test_static_ensemble_is_normalised_weighted_sum():
    served = ServedModel(rung="R3", model="Ensemble (static)", kind="static",
                         members={"A": [_Const(10.0)], "B": [_Const(20.0)]}, weights={"A": 3.0, "B": 1.0})
    out = served.predict(_row(0.0))
    assert out.shape == (1, 24)
    assert out.iloc[0, 0] == pytest.approx(0.75 * 10 + 0.25 * 20)


def test_lear_window_arms_are_averaged():
    served = ServedModel(rung="R3", model="LEAR-LASSO", kind="single",
                         members={"LEAR-LASSO": [_Const(1.0), _Const(2.0), _Const(3.0), _Const(6.0)]})
    assert served.predict(_row(0.0)).iloc[0, 3] == pytest.approx(3.0)


def test_regime_weights_switch_on_previous_day_only():
    served = ServedModel(rung="R3", model="Ensemble (regime-aware)", kind="regime",
                         members={"A": [_Const(10.0)], "B": [_Const(20.0)]},
                         weights={"calm": {"A": 1.0, "B": 0.0}, "stressed": {"A": 0.0, "B": 1.0}},
                         threshold=100.0)
    assert served.predict(_row(50.0)).iloc[0, 0] == pytest.approx(10.0)
    assert served.predict(_row(150.0)).iloc[0, 0] == pytest.approx(20.0)


def test_predict_rejects_multiple_rows():
    served = ServedModel(rung="R3", model="X", kind="single", members={"X": [_Const(1.0)]})
    with pytest.raises(ValueError):
        served.predict(pd.concat([_row(0), _row(0)]))


def _history(n_days=12):
    idx = pd.date_range("2026-10-05", periods=24 * n_days, freq="h")
    rng = np.random.default_rng(0)
    return pd.DataFrame({"price": 80 + 20 * rng.standard_normal(len(idx)),
                         "exog_1": 18000 + 1000 * rng.standard_normal(len(idx)),
                         "exog_2": 20000 + 5000 * rng.standard_normal(len(idx))}, index=idx)


def test_target_day_price_never_read_through_served_model():
    df = _history()
    target = df.index.normalize().max()
    df.loc[str(target.date()), "price"] = np.nan  # the live case: not yet auctioned
    served = ServedModel(rung="R3", model="E", kind="single", members={"E": [_EchoPrevDayMean()]})
    a = forecast_for_day(df, target, served, price_placeholder=-500.0).forecast
    b = forecast_for_day(df, target, served, price_placeholder=5000.0).forecast
    pd.testing.assert_series_equal(a, b)
    assert a.iloc[0] == pytest.approx(df.loc[str((target - pd.Timedelta(days=1)).date()), "price"].mean())


def test_staleness():
    served = ServedModel(rung="R3", model="X", kind="single", members={}, fit_end="2026-10-01")
    assert staleness_days(served, today=pd.Timestamp("2026-10-15")) == 14


class _EchoAllFeatures:
    """Fake member that reacts to EVERY column it is shown."""

    def predict(self, X):
        return pd.DataFrame(np.full((1, 24), float(X.to_numpy().sum())), index=X.index, columns=Y_COLS)


def test_exante_forecast_ignores_target_day_wind_solar():
    from app.live_service import forecast_day

    df = _history()
    target = df.index.normalize().max()
    rows = df.index.normalize() == target
    df.loc[rows, "price"] = np.nan
    served = ServedModel(rung="R3x", model="E", kind="single", members={"E": [_EchoAllFeatures()]}, variant="exante")
    unpublished = df.copy(); unpublished.loc[rows, "exog_2"] = np.nan      # the 11:00 reality
    published = df.copy(); published.loc[rows, "exog_2"] = 5000.0         # what arrives at 18:15
    a = forecast_day(unpublished, target, served).forecast
    b = forecast_day(published, target, served).forecast
    pd.testing.assert_series_equal(a, b)
    # and the same member on the shadow variant DOES see it (the test can fail)
    shadow = ServedModel(rung="R3", model="E", kind="single", members={"E": [_EchoAllFeatures()]})
    assert not forecast_day(published, target, shadow).forecast.equals(a)


def _fitted_through(fit_end: str) -> ServedModel:
    return ServedModel(rung="R3", model="LEAR-LASSO", kind="single", members={}, fit_end=fit_end)


@pytest.mark.parametrize("day,expected", [
    ("2026-11-26", True),   # inside the calibration window
    ("2026-11-27", True),   # the last fitted day itself: the refit saw its prices
    ("2026-11-28", False),  # the first day after the fit: a genuine forecast
])
def test_in_sample_is_any_day_up_to_and_including_fit_end(day, expected):
    assert is_in_sample(pd.Timestamp(day), _fitted_through("2026-11-27")) is expected


def test_in_sample_ignores_the_hour_and_timezone_of_the_target_day():
    served = _fitted_through("2026-11-27")
    assert is_in_sample(pd.Timestamp("2026-11-27 23:00"), served) is True
    assert is_in_sample(pd.Timestamp("2026-11-27", tz="UTC"), served) is True
    assert is_in_sample(pd.Timestamp("2026-11-28", tz="UTC"), served) is False


def test_in_sample_is_false_when_the_fit_end_is_unknown():
    assert is_in_sample(pd.Timestamp("2026-11-27"), _fitted_through("")) is False

"""scripts/refresh_live_model.compact: a smaller SARIMAX pickle, the same forecast."""
import pickle

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from scripts import refresh_live_model as R
from src.models import SARIMAXModel, load_models_config


def _fitted():
    rng = np.random.default_rng(42)
    n = 300
    exog = pd.DataFrame(rng.normal(size=(n, 2)), columns=["a", "b"])
    y = pd.Series(np.cumsum(rng.normal(size=n)) + exog @ [2.0, -1.0])
    m = SARIMAXModel(load_models_config()["sarimax"])
    m._results = {h: SARIMAX(y, exog=exog, order=(1, 1, 1), seasonal_order=(1, 0, 1, 7)).fit(disp=False)
                  for h in range(2)}
    return m, pd.DataFrame(rng.normal(size=(1, 2)), columns=["a", "b"]).to_numpy()


def test_compact_keeps_the_forecast_and_shrinks_the_pickle():
    m, x = _fitted()
    before = [m._results[h].forecast(steps=1, exog=x).iloc[0] for h in m._results]
    size0 = len(pickle.dumps(m._results))
    lean = pickle.loads(pickle.dumps(R.compact(m)._results))
    after = [lean[h].forecast(steps=1, exog=x).iloc[0] for h in lean]
    assert np.array_equal(before, after)
    assert len(pickle.dumps(lean)) < size0 / 3


def test_compact_leaves_other_models_alone():
    sentinel = object()
    assert R.compact(sentinel) is sentinel

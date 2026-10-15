"""SARIMAX incremental append must survive a calendar gap (v2 ENTSO-E data has
days dropped for missing input hours). Regression for the R3 crash, 2026-10-15:
'Given `endog` does not have an index that extends the index of the model.'"""

import numpy as np
import pandas as pd

from src.models.sarimax import SARIMAXModel

HOURS = [f"h{h:02d}" for h in range(24)]


def _frame(days):
    rng = np.random.default_rng(0)
    Y = pd.DataFrame(50 + rng.standard_normal((len(days), 24)), index=days, columns=[f"y_{h}" for h in HOURS])
    X = pd.DataFrame({f"exog_{k}_D0_{h}": rng.standard_normal(len(days)) for k in (1, 2) for h in HOURS}, index=days)
    return X, Y


def test_append_across_a_gap_refits_instead_of_crashing():
    days = pd.date_range("2026-01-01", periods=60, freq="D").delete(45)  # one dropped day
    X, Y = _frame(days)
    m = SARIMAXModel({"order": (1, 0, 0), "seasonal_order": (0, 0, 0, 0), "refit_every_n_days": 30})
    m.fit(X.loc[: "2026-02-13"], Y.loc[: "2026-02-13"])           # ends the day before the gap
    m.fit(X.loc["2026-01-02": "2026-02-16"], Y.loc["2026-01-02": "2026-02-16"])  # spans the gap -> must not raise
    assert m._last_refit_end == pd.Timestamp("2026-02-16")       # the gap forced a full refit
    pred = m.predict(X.loc[["2026-02-17"]])
    assert pred.shape == (1, 24) and np.isfinite(pred.to_numpy()).all()


def test_contiguous_append_path_unchanged():
    days = pd.date_range("2026-01-01", periods=50, freq="D")
    X, Y = _frame(days)
    m = SARIMAXModel({"order": (1, 0, 0), "seasonal_order": (0, 0, 0, 0), "refit_every_n_days": 30})
    m.fit(X.iloc[:40], Y.iloc[:40])
    first_refit = m._last_refit_end
    m.fit(X.iloc[1:41], Y.iloc[1:41])                            # contiguous: append, no refit
    assert m._last_refit_end == first_refit


def test_sliding_window_that_contains_a_gap_appends_positionally():
    # the real R3 failure: the gap sits INSIDE every window, not at its edge
    days = pd.date_range("2026-01-01", periods=60, freq="D").delete(10)
    X, Y = _frame(days)
    m = SARIMAXModel({"order": (1, 0, 0), "seasonal_order": (0, 0, 0, 0), "refit_every_n_days": 30})
    m.fit(X.iloc[0:40], Y.iloc[0:40])
    refit_at = m._last_refit_end
    m.fit(X.iloc[1:41], Y.iloc[1:41])  # slides one day, gap still inside -> append, must not raise
    assert m._last_refit_end == refit_at  # appended, not refitted
    pred = m.predict(X.iloc[[41]])
    assert pred.shape == (1, 24) and np.isfinite(pred.to_numpy()).all()

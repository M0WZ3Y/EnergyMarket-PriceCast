import numpy as np
import pandas as pd
import pytest

from scripts.fetch_entsoe_snapshot import with_price


def _old():
    idx = pd.date_range("2026-01-01", periods=48, freq="h", name="timestamp")
    return pd.DataFrame({"price": np.arange(48.0), "exog_1": np.arange(48.0) + 1000, "exog_2": np.arange(48.0) + 5000}, index=idx)


def test_with_price_replaces_only_price():
    old = _old()
    new = pd.Series(old["price"].to_numpy() + 7.0, index=old.index)
    out = with_price(old, new)
    assert (out["price"] == old["price"] + 7.0).all()
    pd.testing.assert_frame_equal(out[["exog_1", "exog_2"]], old[["exog_1", "exog_2"]])
    assert out.index.equals(old.index)


def test_with_price_refuses_new_gaps():
    old = _old()
    new = pd.Series(old["price"].to_numpy(), index=old.index).iloc[:40]  # 8 hours missing
    with pytest.raises(SystemExit):
        with_price(old, new)

"""Gate V1: is a served series the SAME definition the models were trained on?

The v1.1-ood failure was substantially a serving-path defect: models trained
on one definition (Amprion zonal load, local time) were served another
(national load, UTC). This gate makes that class of error checkable before
any training on a new source: over the benchmark era, the candidate series
must track the benchmark series in shape (r), level (ratio) and clock
(best_lag == 0). Thresholds are fixed here, before the comparison is run.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

R_MIN = 0.98
RATIO_TOL = 0.05
PRICE_ABS_TOL = 0.01
PRICE_SHARE_MIN = 0.99


def compare(reference: pd.Series, candidate: pd.Series, max_lag: int = 3) -> dict:
    """Shape, level and clock agreement over the overlap of two hourly series.

    best_lag is the shift k (hours) maximising corr(reference, candidate.shift(k)).
    """
    joined = pd.concat([reference.rename("ref"), candidate.rename("cand")], axis=1).dropna()
    ref, cand = joined["ref"], joined["cand"]
    lags = {}
    for k in range(-max_lag, max_lag + 1):
        pair = pd.concat([reference, candidate.shift(k)], axis=1).dropna()
        lags[k] = float(pair.iloc[:, 0].corr(pair.iloc[:, 1])) if len(pair) > 2 else np.nan
    best_lag = max(lags, key=lambda k: -np.inf if np.isnan(lags[k]) else lags[k])
    return {
        "n": int(len(joined)),
        "r": float(ref.corr(cand)),
        "ratio": float(cand.mean() / ref.mean()),
        "best_lag": int(best_lag),
        "mae": float((cand - ref).abs().mean()),
        "share_within_0_01": float(((cand - ref).abs() <= PRICE_ABS_TOL).mean()),
    }


def exog_passes(stats: dict, r_min: float = R_MIN, ratio_tol: float = RATIO_TOL) -> bool:
    return stats["r"] >= r_min and abs(stats["ratio"] - 1) <= ratio_tol and stats["best_lag"] == 0


def price_passes(stats: dict, share_min: float = PRICE_SHARE_MIN) -> bool:
    return stats["share_within_0_01"] >= share_min and stats["best_lag"] == 0

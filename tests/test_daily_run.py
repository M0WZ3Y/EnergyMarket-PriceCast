import json

import numpy as np
import pandas as pd
import pytest

from scripts import daily_run as DR


def test_status_ex_ante_before_noon_berlin_on_previous_day():
    target = pd.Timestamp("2026-10-16")
    assert DR.forecast_status(pd.Timestamp("2026-10-15 11:59", tz="Europe/Berlin"), target) == "ex-ante"
    assert DR.forecast_status(pd.Timestamp("2026-10-15 12:00", tz="Europe/Berlin"), target) == "shadow"
    assert DR.forecast_status(pd.Timestamp("2026-10-15 09:59", tz="UTC"), target) == "ex-ante"  # 11:59 CEST
    assert DR.forecast_status(pd.Timestamp("2026-10-15 10:30", tz="UTC"), target) == "shadow"


def test_write_once_never_overwrites(tmp_path):
    p = tmp_path / "f.json"
    assert DR.write_once(p, {"a": 1})
    assert not DR.write_once(p, {"a": 2})
    assert json.loads(p.read_text()) == {"a": 1}


def test_summary_peak_offpeak_and_negative_hours():
    v = np.arange(24, dtype=float) - 2  # hours 0,1 negative
    s = DR.summarise(v)
    assert s["peak"] == pytest.approx(np.mean(v[8:20]))
    assert s["offpeak"] == pytest.approx(np.mean(np.r_[v[:8], v[20:]]))
    assert s["negative_hours"] == [0, 1]
    assert s["min_hour"] == 0 and s["max_hour"] == 23


def test_band_uses_only_days_before_the_target(tmp_path, monkeypatch):
    from types import SimpleNamespace

    target = pd.Timestamp("2026-01-15")
    days = pd.date_range("2025-07-01", "2026-01-31", freq="D")
    rng = np.random.default_rng(0)
    rows = []
    for d in days:
        big = d >= target  # errors on/after the target are huge: they must never enter
        for h in range(24):
            e = 1000.0 if big else float(rng.normal(0, 1))
            rows.append({"origin": d, "hour": h, "y_true": 50 + e, "y_pred": 50.0, "model": "LightGBM"})
    d = tmp_path / "data" / "processed" / "live_v2" / "R3"
    d.mkdir(parents=True)
    pd.DataFrame(rows).to_csv(d / "lightgbm.csv", index=False)
    monkeypatch.setattr(DR, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(DR, "FORECASTS", tmp_path / "forecasts")
    served = SimpleNamespace(rung="R3", model="LightGBM", variant="shadow")
    lo, hi, meta = DR.band_quantiles(served, pd.DataFrame(columns=["price"]), target)
    assert max(hi) < 5 and min(lo) > -5
    assert pd.Timestamp(meta["through"]) == target - pd.Timedelta(days=1)


def test_score_row_requires_complete_published_day():
    idx = pd.date_range("2026-10-08", "2026-10-15 23:00", freq="h")
    df = pd.DataFrame({"price": 100.0, "exog_1": 1.0, "exog_2": 1.0}, index=idx)
    fc = {"target_day": "2026-10-15", "status": "shadow", "hourly": [{"forecast": 90.0}] * 24}
    r = DR.score_row(fc, df, "live")
    assert r["mae"] == pytest.approx(10.0) and r["naive_mae"] == pytest.approx(0.0)
    df.loc["2026-10-15 05:00", "price"] = np.nan
    assert DR.score_row(fc, df, "live") is None


def test_best_windows_cheapest_and_dearest():
    v = np.array([50.0] * 24)
    v[3:5] = [10.0, 12.0]  # cheapest 2-h window starts at 03
    v[18:20] = [200.0, 210.0]  # dearest 2-h window starts at 18
    w = DR.opportunities(v)
    assert w["cheapest_hour"] == {"hour": 3, "price": 10.0}
    assert w["cheapest_2h"]["start"] == 3 and w["cheapest_2h"]["mean"] == pytest.approx(11.0)
    assert w["dearest_2h"]["start"] == 18 and w["dearest_2h"]["mean"] == pytest.approx(205.0)
    assert w["cheapest_4h"]["mean"] == pytest.approx(30.5)  # starts 1, 2 and 3 tie; the first wins
    assert w["spread_2h"] == pytest.approx(194.0)  # dearest 2h minus cheapest 2h: a battery's gross margin


def test_recent_hours_span_three_days_before_target():
    idx = pd.date_range("2026-10-10", "2026-10-16 23:00", freq="h")
    df = pd.DataFrame({"price": np.arange(len(idx), dtype=float), "exog_1": 1.0, "exog_2": 1.0}, index=idx)
    rec = DR.recent_hours(df, pd.Timestamp("2026-10-16"), days=3)
    assert len(rec) == 72
    assert rec[0]["ts"] == "2026-10-13 00:00" and rec[-1]["ts"] == "2026-10-15 23:00"


def test_model_never_forecasts_a_day_it_was_trained_on():
    from app.live_service import ServedModel

    idx = pd.date_range("2026-10-01", "2026-10-16 23:00", freq="h")
    df = pd.DataFrame({"price": 100.0, "exog_1": 1.0, "exog_2": 1.0}, index=idx)
    trained_through_target = ServedModel(rung="R3x", model="X", kind="single", members={}, fit_end="2026-10-16", variant="exante")
    assert DR.issue_forecast(df, trained_through_target, pd.Timestamp("2026-10-16"), provisional=True) is None


def test_forecast_refused_when_fit_end_unknown():
    from types import SimpleNamespace

    served = SimpleNamespace(fit_end="", variant="exante", rung="R3x", model="LEAR-LASSO")
    idx = pd.date_range("2026-10-10", "2026-10-17 23:00", freq="h")
    df = pd.DataFrame({"price": 100.0, "exog_1": 1.0, "exog_2": 1.0}, index=idx)
    assert DR.issue_forecast(df, served, pd.Timestamp("2026-10-17"), False) is None


def test_refresh_refuses_r5_until_it_has_a_serving_path():
    from scripts import refresh_live_model as RM

    sel = {"served": {"rung": "R5", "model": "SARIMAX"}, "served_exante": {"rung": "R5x", "model": "LSTM"}}
    for v in ("shadow", "exante"):
        with pytest.raises(SystemExit, match="no serving path"):
            RM.plan(sel, v)


def test_prices_published_only_after_the_auction():
    # SDAC results publish ~12:45 Berlin on D-1; a 10-18 "actual" at 08:48 on 10-17 was a wrong series (2026-10-17 c)
    day = pd.Timestamp("2026-10-18")
    assert not DR.prices_published(day, pd.Timestamp("2026-10-17 08:48", tz="Europe/Berlin"))
    assert not DR.prices_published(day, pd.Timestamp("2026-10-17 12:59", tz="Europe/Berlin"))
    assert DR.prices_published(day, pd.Timestamp("2026-10-17 13:00", tz="Europe/Berlin"))
    assert DR.prices_published(pd.Timestamp("2026-10-16"), pd.Timestamp("2026-10-17 08:48", tz="Europe/Berlin"))


def _prices(day, values):
    idx = pd.date_range(day, periods=24, freq="h")
    return pd.DataFrame({"price": values, "exog_1": 1.0, "exog_2": 1.0}, index=idx)


def test_price_crosscheck_passes_when_sources_agree():
    df = pd.concat([_prices("2026-10-15", np.arange(24.0)), _prices("2026-10-16", np.arange(24.0) + 50)])
    ref = df["price"].copy()
    assert DR.price_crosscheck(df, pd.Timestamp("2026-10-17"), lambda a, b: ref) == []


def test_price_crosscheck_flags_a_different_series():
    # the 2026-10-17 (c) defect: ENTSO-E sequence 2 stored instead of the SDAC price
    df = pd.concat([_prices("2026-10-15", np.arange(24.0)), _prices("2026-10-16", np.arange(24.0) + 50)])
    ref = df["price"] + 9.0
    out = DR.price_crosscheck(df, pd.Timestamp("2026-10-17"), lambda a, b: ref)
    assert len(out) == 2 and all("cross-check" in x for x in out) and "2026-10-16" in out[1]


def test_price_crosscheck_is_silent_when_energy_charts_is_down():
    df = _prices("2026-10-16", np.arange(24.0))

    def down(a, b):
        raise RuntimeError("GET failed")

    assert DR.price_crosscheck(df, pd.Timestamp("2026-10-17"), down) == []

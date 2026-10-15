"""Daily forecast product run — scripts/daily_run.py

Writes the data the static dashboard (app/forecast_site/index.html) renders:

  data/latest.json               tomorrow's forecast + status + recent track record
  data/history.json              one row per scored day (append/upsert by date)
  data/forecasts/YYYY-MM-DD.json every issued forecast, WRITE-ONCE: the track
                                 record cannot be quietly rewritten after the fact

Steps, each failing independently so the page always shows the last good data:
  1. score every issued forecast whose prices have since been published
  2. fetch the latest ENTSO-E days (prices, Amprion load, wind+solar)
  3. forecast the target day if its inputs are published, else mark it pending

STATUS of a forecast (shown on the page, never inferred later):
  ex-ante  generated before 12:00 Europe/Berlin on the day before delivery,
           i.e. before the day-ahead auction -- a genuine forecast
  shadow   generated after the auction: honest as a model test, but the
           prices already existed (A69 wind/solar is only due by 18:00 D-1)

The 80% band is per-hour empirical quantiles (10%, 90%) of the served
model's VALIDATION-window errors (2025-07..12). It is never fitted on test.

    ./.venv/Scripts/python.exe scripts/daily_run.py [--target YYYY-MM-DD] [--offline] [--backfill]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from app.live_service import (  # noqa: E402
    STALE_AFTER_DAYS,
    fetch_recent,
    forecast_day,
    history_frame,
    load_served,
    staleness_days,
    v2_context,
)
from src.evaluation import live_ladder as LL  # noqa: E402

SITE = REPO_ROOT / "app" / "forecast_site"
DATA = SITE / "data"
FORECASTS = DATA / "forecasts"
LOCAL_TZ = "Europe/Berlin"


def now_local() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC").tz_convert(LOCAL_TZ)


def forecast_status(generated_local: pd.Timestamp, target_day: pd.Timestamp) -> str:
    auction = (pd.Timestamp(target_day).normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=12)).tz_localize(LOCAL_TZ)
    return "ex-ante" if generated_local < auction else "shadow"


def band_quantiles(rung: str, model: str) -> tuple[list[float], list[float]] | None:
    """Per-hour 10%/90% quantiles of validation errors (y_true - y_pred)."""
    p = REPO_ROOT / "data" / "processed" / "live_v2" / rung / f"{LL.slug(model)}.csv"
    if not p.exists():
        return None
    f = LL.validation(pd.read_csv(p, parse_dates=["origin"]))
    if f.empty:
        return None
    err = (f["y_true"] - f["y_pred"]).groupby(f["hour"])
    return err.quantile(0.10).tolist(), err.quantile(0.90).tolist()


def summarise(values: np.ndarray) -> dict:
    v = np.asarray(values, dtype=float)
    return {
        "baseload": round(float(v.mean()), 2),
        "peak": round(float(v[8:20].mean()), 2),
        "offpeak": round(float(np.r_[v[:8], v[20:]].mean()), 2),
        "min_hour": int(v.argmin()), "min": round(float(v.min()), 2),
        "max_hour": int(v.argmax()), "max": round(float(v.max()), 2),
        "negative_hours": [int(h) for h in np.where(v < 0)[0]],
    }


def opportunities(values) -> dict:
    """Tomorrow's actionable windows from the forecast: when to run flexible load, when to avoid it."""
    v = np.asarray(values, dtype=float)

    def window(k: int, cheapest: bool) -> dict:
        means = np.convolve(v, np.ones(k) / k, mode="valid")
        i = int(means.argmin() if cheapest else means.argmax())
        return {"start": i, "end": i + k, "mean": round(float(means[i]), 2)}

    out = {
        "cheapest_hour": {"hour": int(v.argmin()), "price": round(float(v.min()), 2)},
        "cheapest_2h": window(2, True), "cheapest_4h": window(4, True), "dearest_2h": window(2, False),
    }
    out["spread_2h"] = round(out["dearest_2h"]["mean"] - out["cheapest_2h"]["mean"], 2)
    return out


def recent_hours(df: pd.DataFrame, target: pd.Timestamp, days: int = 3) -> list[dict]:
    """Published hourly prices for the `days` days before the target day (the chart's context)."""
    lo = pd.Timestamp(target).normalize() - pd.Timedelta(days=days)
    hi = pd.Timestamp(target).normalize() - pd.Timedelta(hours=1)
    s = df.loc[lo:hi, "price"]
    return [{"ts": t.strftime("%Y-%m-%d %H:00"), "price": None if pd.isna(p) else round(float(p), 2)} for t, p in s.items()]


def _day(df: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    return df[df.index.normalize() == pd.Timestamp(day).normalize()]


def write_once(path: Path, payload: dict) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=1))
    tmp.replace(path)
    return True


def issue_forecast(df: pd.DataFrame, served, target: pd.Timestamp, provisional: bool) -> dict | None:
    day = _day(df, target)
    if len(day) < 24 or day[["exog_1", "exog_2"]].isna().any().any():
        return None
    result = forecast_day(df, target, served)
    fc = result.forecast.to_numpy(dtype=float)
    q = band_quantiles(served.rung, served.model)
    generated = now_local()
    return {
        "target_day": str(target.date()),
        "generated_at": generated.strftime("%Y-%m-%d %H:%M %Z"),
        "status": forecast_status(generated, target),
        "provisional": provisional,
        "model": {"rung": served.rung, "name": served.model, "fit_end": served.fit_end},
        "hourly": [
            {"hour": h, "forecast": round(float(fc[h]), 2),
             "lo": round(float(fc[h] + q[0][h]), 2) if q else None,
             "hi": round(float(fc[h] + q[1][h]), 2) if q else None}
            for h in range(24)
        ],
        "summary": summarise(fc),
        "opportunities": opportunities(fc),
        "inputs": {"load_mw": [round(float(x), 1) for x in day["exog_1"]],
                   "wind_solar_mw": [round(float(x), 1) for x in day["exog_2"]]},
    }


def score_row(fc: dict, df: pd.DataFrame, source: str) -> dict | None:
    day = pd.Timestamp(fc["target_day"])
    actual = _day(df, day)["price"]
    last_week = _day(df, day - pd.Timedelta(days=7))["price"]
    if len(actual) < 24 or actual.isna().any():
        return None
    a = actual.to_numpy(dtype=float)
    f = np.array([h["forecast"] for h in fc["hourly"]])
    row = {"day": fc["target_day"], "source": source, "status": fc.get("status", "backtest"),
           "forecast_baseload": round(float(f.mean()), 2), "actual_baseload": round(float(a.mean()), 2),
           "mae": round(float(np.abs(a - f).mean()), 3), "actual": [round(float(x), 2) for x in a]}
    if len(last_week) == 24 and not last_week.isna().any():
        row["naive_mae"] = round(float(np.abs(a - last_week.to_numpy(dtype=float)).mean()), 3)
    return row


def load_history() -> dict:
    p = DATA / "history.json"
    return {r["day"]: r for r in json.loads(p.read_text())} if p.exists() else {}


def save_history(rows: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    out = sorted(rows.values(), key=lambda r: r["day"])
    (DATA / "history.json").write_text(json.dumps(out, indent=1))


def backfill(served, df: pd.DataFrame, rows: dict) -> int:
    """Test-window backtest of the served rung/model, labelled 'backtest' (never 'live')."""
    p = REPO_ROOT / "data" / "processed" / "live_v2" / served.rung / f"{LL.slug(served.model)}.csv"
    if not p.exists():
        return 0
    f = LL.test_window(pd.read_csv(p, parse_dates=["origin"]))
    n = 0
    for day, g in f.groupby("origin"):
        key = str(pd.Timestamp(day).date())
        if key in rows and rows[key]["source"] == "live":
            continue
        fc = {"target_day": key, "status": "backtest",
              "hourly": [{"forecast": float(x)} for x in g.sort_values("hour")["y_pred"]]}
        r = score_row(fc, df, "backtest")
        if r:
            rows[key] = r
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=pd.Timestamp, default=None)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--backfill", action="store_true", help="add the served model's 2026 backtest to the track record")
    args = ap.parse_args()
    target = (now_local().tz_localize(None).normalize() + pd.Timedelta(days=1)) if args.target is None else args.target.normalize()

    served = load_served()
    meta = json.loads((REPO_ROOT / "models" / "live" / "served.json").read_text())
    provisional = bool(meta.get("provisional"))
    recent = None
    errors = []
    if not args.offline:
        try:
            recent = fetch_recent(days_back=10, through=target)
        except Exception as exc:  # noqa: BLE001 -- already token-redacted; page shows it
            errors.append(f"fetch failed: {exc}")
    df = history_frame(recent)

    rows = load_history()
    if args.backfill:
        print(f"backfilled {backfill(served, df, rows)} backtest days")

    # 1. score issued forecasts whose prices are now known
    for p in sorted(FORECASTS.glob("*.json")):
        fc = json.loads(p.read_text())
        if fc["target_day"] in rows and rows[fc["target_day"]]["source"] == "live":
            continue
        r = score_row(fc, df, "live")
        if r:
            rows[fc["target_day"]] = r
            print(f"scored {fc['target_day']}: MAE {r['mae']:.2f}")
    save_history(rows)

    # 2-3. forecast the target day (write-once)
    path = FORECASTS / f"{target.date()}.json"
    fc = json.loads(path.read_text()) if path.exists() else issue_forecast(df, served, target, provisional)
    if fc and write_once(path, fc):
        print(f"issued {fc['status']} forecast for {target.date()}: baseload {fc['summary']['baseload']:.2f} EUR/MWh")

    yesterday_actual = _day(df, target - pd.Timedelta(days=1))["price"]
    target_actual = _day(df, target)["price"]
    latest = {
        "generated_at": now_local().strftime("%Y-%m-%d %H:%M %Z"),
        "target_day": str(target.date()),
        "forecast": fc,
        "pending_reason": None if fc else "Tomorrow's wind+solar (A69) or load (A65) forecast is not published yet; "
                                          "ENTSO-E only requires A69 by 18:00 the day before delivery.",
        "stale": staleness_days(served) > STALE_AFTER_DAYS,
        "model_age_days": staleness_days(served),
        "recent": recent_hours(df, target, days=3),
        "yesterday_actual": [round(float(x), 2) for x in yesterday_actual] if yesterday_actual.notna().sum() == 24 else None,
        "target_actual": [round(float(x), 2) for x in target_actual] if target_actual.notna().sum() == 24 else None,
        "accuracy": v2_context(served),
        "history": sorted(rows.values(), key=lambda r: r["day"])[-60:],
        "errors": errors,
        "attribution": "Data: ENTSO-E Transparency Platform (transparency.entsoe.eu)",
    }
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "latest.json").write_text(json.dumps(latest, indent=1))
    print(f"wrote {DATA / 'latest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

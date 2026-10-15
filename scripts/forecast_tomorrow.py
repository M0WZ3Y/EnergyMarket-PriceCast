"""Tomorrow's DE-LU day-ahead prices, hourly + baseload — scripts/forecast_tomorrow.py

Uses the validation-selected v2 model (models/live/, from
scripts/refresh_live_model.py) and live ENTSO-E inputs:
  - prices through today (known since yesterday's auction),
  - tomorrow's day-ahead Amprion load forecast (A65) and DE-LU wind+solar
    forecast (A69).

TIMING. A genuinely ex-ante forecast must run before the 12:00 CET auction.
A65 is due two hours before gate closure, but EU Regulation 543/2013 only
obliges A69 (wind/solar) by 18:00 D-1, so before noon tomorrow's A69 may
be absent. The script then exits 2 and says so, rather than inventing the
renewables input. If the auction has already cleared, the published prices
are shown next to the forecast.

    ./.venv/Scripts/python.exe scripts/forecast_tomorrow.py [--day YYYY-MM-DD] [--csv out.csv]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from app.live_service import STALE_AFTER_DAYS, fetch_recent, forecast_day, history_frame, load_served, staleness_days  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", type=pd.Timestamp, default=None, help="target day (default: tomorrow)")
    ap.add_argument("--csv", type=Path, default=None)
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()
    target = (pd.Timestamp.now().normalize() + pd.Timedelta(days=1)) if args.day is None else args.day.normalize()

    served = load_served()
    age = staleness_days(served)
    print(f"model: {served.rung} / {served.model}, fitted through {served.fit_end} ({age} days old)")
    if age > STALE_AFTER_DAYS:
        print(f"WARNING: model older than {STALE_AFTER_DAYS} days -- run scripts/refresh_live_model.py")

    recent = None if args.offline else fetch_recent(days_back=10, through=target)
    df = history_frame(recent)
    day = df.loc[str(target.date())] if str(target.date()) in df.index.strftime("%Y-%m-%d") else pd.DataFrame()
    missing = [c for c in ("exog_1", "exog_2") if len(day) < 24 or day[c].isna().any()]
    if missing:
        names = {"exog_1": "Amprion load forecast (A65)", "exog_2": "wind+solar forecast (A69)"}
        print(f"\nCannot forecast {target.date()} yet: {', '.join(names[m] for m in missing)} not published "
              "for that day. A69 is only required by 18:00 the day before delivery (EU 543/2013).")
        return 2

    result = forecast_day(df, target, served)
    table = pd.DataFrame({"hour": range(24), "forecast_eur_mwh": result.forecast.to_numpy().round(2)})
    if result.actual is not None:
        table["published_eur_mwh"] = result.actual.to_numpy().round(2)
        table["error"] = (table["forecast_eur_mwh"] - table["published_eur_mwh"]).round(2)
    print(f"\nDE-LU day-ahead forecast for {target.date()} ({target.day_name()})")
    print(table.to_string(index=False))
    print(f"\nbaseload (mean of 24 h): {result.forecast.mean():.2f} EUR/MWh")
    print(f"peak (08-20h mean):      {result.forecast.iloc[8:20].mean():.2f} EUR/MWh")
    if result.actual is not None:
        print(f"published baseload:      {result.actual.mean():.2f} EUR/MWh   "
              f"MAE {abs(result.forecast - result.actual).mean():.2f}")
    if args.csv:
        table.to_csv(args.csv, index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())

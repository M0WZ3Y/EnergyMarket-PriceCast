"""Figures for the beginner's guide page — scripts/build_guide_data.py

Reads ONLY the pinned ENTSO-E snapshot (data/raw/live_v2/, hash-verified)
and writes app/forecast_site/data/guide.json. No network, no model: every
number on the guide page is a published market value, and each example day
is chosen by a rule written here, never by hand.

  week     the last 7 complete days of the snapshot: hourly price, showing the
           daily shape and any negative hours
  extremes the 2026 day with the LOWEST and the HIGHEST daily mean price, each
           with its wind+solar and Amprion load profile
  seasons  mean hourly price profile, January vs July 2025 (the solar dip)
  stats    2026 share of negative hours, min/max hourly price, mean price
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.sources.provenance import verify_snapshot  # noqa: E402

RAW = REPO_ROOT / "data" / "raw" / "live_v2"
OUT = REPO_ROOT / "app" / "forecast_site" / "data" / "guide.json"


def _r(xs, d=1):
    return [None if pd.isna(x) else round(float(x), d) for x in xs]


def main() -> None:
    rec = verify_snapshot("entsoe_de_2019_2026_sdac", snapshot_dir=RAW)
    df = pd.read_csv(RAW / rec.filename, index_col=0, parse_dates=True)
    day = df.index.normalize()
    complete = df.groupby(day).apply(lambda g: len(g) == 24 and not g.isna().any().any())
    complete = complete[complete].index

    week_days = complete[-7:]
    week = df[day.isin(week_days)]

    y26 = df[(df.index >= "2026-01-01")]
    d26 = y26.groupby(y26.index.normalize())["price"].mean()
    d26 = d26[d26.index.isin(complete)]
    lo_day, hi_day = d26.idxmin(), d26.idxmax()

    def profile(d):
        g = df[day == d]
        return {"day": str(d.date()), "price": _r(g["price"], 2), "wind_solar": _r(g["exog_2"]),
                "load": _r(g["exog_1"]), "mean_price": round(float(g["price"].mean()), 2)}

    def season(month):
        g = df[(df.index.year == 2025) & (df.index.month == month)]
        return _r(g.groupby(g.index.hour)["price"].mean(), 2)

    out = {
        "source": "ENTSO-E Transparency Platform, pinned snapshot sha256 " + rec.sha256[:12],
        "week": {"start": str(week_days[0].date()), "end": str(week_days[-1].date()),
                 "timestamps": [t.strftime("%Y-%m-%d %H:00") for t in week.index], "price": _r(week["price"], 2)},
        "extremes": {"low": profile(lo_day), "high": profile(hi_day)},
        "seasons": {"january_2025": season(1), "july_2025": season(7)},
        "stats_2026": {
            "through": str(y26.index.max().date()),
            "mean": round(float(y26["price"].mean()), 2),
            "min": round(float(y26["price"].min()), 2), "max": round(float(y26["price"].max()), 2),
            "negative_hours": int((y26["price"] < 0).sum()), "hours": int(y26["price"].notna().sum()),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    s = out["stats_2026"]
    print(f"wrote {OUT}: week {out['week']['start']}..{out['week']['end']}, low day {lo_day.date()} "
          f"({out['extremes']['low']['mean_price']}), high day {hi_day.date()} ({out['extremes']['high']['mean_price']}), "
          f"2026 negative hours {s['negative_hours']}/{s['hours']}")


if __name__ == "__main__":
    main()

"""Pin the v2 live-forecasting inputs ONCE — scripts/fetch_entsoe_snapshot.py

Writes into data/raw/live_v2/ (committed), with a sha256 provenance record per
file in data/raw/live_v2/provenance.json:

  entsoe_de_2019_2026      price / exog_1 (Amprion A65) / exog_2 (DE-LU A69),
                           local dates 2019-01-01 .. 2026-09-30. Training
                           history, validation and test for every v2 rung.
                           SUPERSEDED for `price` by the file below: its A44
                           price is classification sequence 2, not SDAC
                           (logs/decisions.md 2026-10-17 c). Kept as the record.
  entsoe_de_2019_2026_sdac the same rows, exog_1/exog_2 copied byte-for-byte from
                           the file above (sha256 verified first; float round-trip only),
                           price re-fetched as A44 sequence 1 (SDAC). Only the
                           price changes, so a re-run isolates the price fix.
  entsoe_check_2015_2017   the same series over the benchmark era, with exog_2
                           fetched for three candidate domains, for gate V1
                           (scripts/check_entsoe_definitions.py).
  ec_as_served_ext         Energy-Charts exactly as the v1.1-ood path serves
                           it (UTC, national), 2026-06-20 .. 2026-10-01, so
                           rungs R0/R1a cover the whole v2 test window. The
                           committed data/raw/live_ood_de.csv is NOT touched.

Why a snapshot and not a live call: the Transparency Platform revises and
backfills, so the same query answers differently next month. Every v2 number
is computed from these bytes, and a hash mismatch fails loudly.

Token: read from ENTSOE_API_TOKEN by EntsoeClient. Never pass it as an
argument (the approval cache records command lines).

    ./.venv/Scripts/python.exe scripts/fetch_entsoe_snapshot.py [--only KEY] [--force]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.entsoe import AMPRION, DE, DE_AT_LU, DE_LU, EntsoeLoader  # noqa: E402
from src.data.sources.provenance import (  # noqa: E402
    ProvenanceRecord,
    load_manifest,
    sha256_file,
    utc_now,
    write_manifest,
)

LIVE_V2_DIR = REPO_ROOT / "data" / "raw" / "live_v2"
MANIFEST = LIVE_V2_DIR / "provenance.json"

MAIN = ("entsoe_de_2019_2026", "2019-01-01", "2026-09-30")
CHECK = ("entsoe_check_2015_2017", "2015-01-01", "2017-12-31")
EC_EXT = ("ec_as_served_ext", "2026-06-20", "2026-10-01")
EXTRA = ("entsoe_extra_2019_2026", "2019-01-01", "2026-09-30")
SDAC = ("entsoe_de_2019_2026_sdac", "2019-01-01", "2026-09-30")
# b12 analysis B (post hoc, docs/audit/sensitivity_b12_phase1.md): national load
# forecast and actual load over the benchmark era. Diagnostic only, never an input.
LOAD_DE = ("entsoe_load_de_2015_2017", "2015-01-01", "2017-12-31")

ENTSOE_URL = "https://web-api.tp.entsoe.eu/api"
ENTSOE_LICENCE = "ENTSO-E Transparency Platform terms of use (attribution required)"


def _report(df: pd.DataFrame) -> None:
    days = df.groupby(df.index.normalize()).size()
    print(f"    {len(df)} rows, {df.index.min()} .. {df.index.max()}, "
          f"hours/day {days.value_counts().to_dict()}")
    print(f"    NaN per column: {df.isna().sum().to_dict()}")


def _pin(key: str, df: pd.DataFrame, source: str, url: str, licence: str, notes: str, force: bool) -> None:
    path = LIVE_V2_DIR / f"{key}.csv"
    if path.exists() and not force:
        raise SystemExit(f"{path} is already pinned; refusing to overwrite without --force")
    LIVE_V2_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.to_csv(tmp)
    tmp.replace(path)
    rec = ProvenanceRecord(
        key=key, source=source, url=url, licence=licence, fetched_at_utc=utc_now(),
        date_start=str(df.index.min()), date_end=str(df.index.max()),
        n_rows=len(df), n_cols=df.shape[1], sha256=sha256_file(path),
        filename=path.name, notes=notes,
    )
    write_manifest({key: rec}, path=MANIFEST)
    print(f"  pinned {key} -> {path.relative_to(REPO_ROOT)} sha256={rec.sha256[:12]}")


def fetch_main(force: bool) -> None:
    key, start, end = MAIN
    print(f"[{key}] {start} .. {end}")
    df = EntsoeLoader().fetch_exog(start, end)
    _report(df)
    _pin(key, df, "ENTSO-E Transparency Platform", ENTSOE_URL, ENTSOE_LICENCE,
         f"A44 price {DE_LU}; A65 processType A01 outBiddingZone {AMPRION} (exog_1); "
         f"A69 processType A01 in_Domain {DE_LU}, B16+B18+B19 (exog_2). "
         "Local Europe/Berlin naive, benchmark DST rule (src/data/entsoe.py).", force)


def fetch_check(force: bool) -> None:
    key, start, end = CHECK
    print(f"[{key}] {start} .. {end}")
    loader = EntsoeLoader()
    cols = {
        "price": loader.fetch_prices(start, end),
        "exog_1": loader.fetch_load_forecast(start, end),
    }
    for name, dom in [("DE_AT_LU", DE_AT_LU), ("DE_LU", DE_LU), ("DE", DE)]:
        try:
            cols[f"exog_2_{name}"] = loader.fetch_wind_solar_forecast(start, end, domain=dom)
        except Exception as exc:  # noqa: BLE001 -- a domain with no data is a result
            print(f"    exog_2 domain {name}: {exc}")
    df = pd.DataFrame(cols)
    df.index.name = "timestamp"
    _report(df)
    _pin(key, df, "ENTSO-E Transparency Platform", ENTSOE_URL, ENTSOE_LICENCE,
         f"Gate V1 input. price A44 {DE_AT_LU}; exog_1 A65 {AMPRION}; exog_2 A69 for "
         "candidate domains DE-AT-LU / DE-LU / DE.", force)


def fetch_extra(force: bool) -> None:
    """National load forecast (R5 input) + REALIZED load and wind/solar (test D only).

    Realized values are unknown at the forecast origin. They exist here solely
    for the perfect-input ceiling and must never reach a served model.
    """
    key, start, end = EXTRA
    print(f"[{key}] {start} .. {end}")
    L = EntsoeLoader()
    df = pd.DataFrame({
        "load_fc_national": L.fetch_load_forecast(start, end, domain=DE_LU),
        "load_act_amprion": L.fetch_load_actual(start, end, domain=AMPRION),
        "load_act_national": L.fetch_load_actual(start, end, domain=DE_LU),
        "ws_act": L.fetch_wind_solar_actual(start, end, domain=DE_LU),
    })
    df.index.name = "timestamp"
    _report(df)
    _pin(key, df, "ENTSO-E Transparency Platform", ENTSOE_URL, ENTSOE_LICENCE,
         f"load_fc_national A65/A01 {DE_LU} (legal R5 input); load_act_* A65/A16 and ws_act "
         f"A75/A16 B16+B18+B19 {DE_LU} are REALIZED values: diagnostic (test D) only.", force)


def fetch_load_de(force: bool) -> None:
    """A65 day-ahead total load forecast (A01) and actual total load (A16), Germany.

    Country area first (10Y1001A1001A83F). Only if it returns no data, the
    DE-AT-LU bidding zone, recorded in the notes and the column names; the two
    areas are never mixed.
    """
    key, start, end = LOAD_DE
    print(f"[{key}] {start} .. {end}")
    L = EntsoeLoader()
    area, used = DE, "DE country area"
    try:
        fc = L.fetch_load_forecast(start, end, domain=DE)
        act = L.fetch_load_actual(start, end, domain=DE)
        if fc.notna().sum() == 0 or act.notna().sum() == 0:
            raise ValueError("country area returned no data")
    except Exception as exc:  # noqa: BLE001 -- an empty area is a result, reported
        print(f"    country area {DE}: {exc}; falling back to bidding zone {DE_AT_LU}")
        area, used = DE_AT_LU, "DE-AT-LU bidding zone (country area returned no data)"
        fc = L.fetch_load_forecast(start, end, domain=DE_AT_LU)
        act = L.fetch_load_actual(start, end, domain=DE_AT_LU)
    df = pd.DataFrame({"load_fc": fc, "load_act": act})
    df.index.name = "timestamp"
    _report(df)
    _pin(key, df, "ENTSO-E Transparency Platform", ENTSOE_URL, ENTSOE_LICENCE,
         f"A65 processType A01 (day-ahead total load forecast) and A16 (actual total load), "
         f"outBiddingZone {area} = {used}. MW, local Europe/Berlin naive, benchmark DST rule "
         "(src/data/entsoe.py). Post hoc diagnostic (b12 analysis B); never a model input.", force)


def with_price(old: pd.DataFrame, price: pd.Series) -> pd.DataFrame:
    """`old` with only its price column replaced; same index, exog untouched."""
    price = price.reindex(old.index)
    if price.isna().sum() > old["price"].isna().sum():
        raise SystemExit(f"re-fetched price has {int(price.isna().sum())} NaN vs {int(old['price'].isna().sum())} before")
    out = old.copy()
    out["price"] = price.to_numpy()
    return out


def fetch_sdac(force: bool) -> None:
    key, start, end = SDAC
    print(f"[{key}] {start} .. {end}")
    from src.data.sources.provenance import verify_snapshot

    verify_snapshot(MAIN[0], manifest=load_manifest(MANIFEST), snapshot_dir=LIVE_V2_DIR)  # copy only verified bytes
    old = pd.read_csv(LIVE_V2_DIR / f"{MAIN[0]}.csv", index_col=0, parse_dates=True)
    df = with_price(old, EntsoeLoader().fetch_prices(start, end))
    d = (df["price"] - old["price"]).abs()
    print(f"    price change vs {MAIN[0]}: MAE {d.mean():.3f}, max {d.max():.2f}, unchanged hours {(d < 0.005).mean():.1%}")
    _report(df)
    _pin(key, df, "ENTSO-E Transparency Platform", ENTSOE_URL, ENTSOE_LICENCE,
         f"price: A44 {DE_LU}, classification sequence 1 (SDAC) only, re-fetched 2026-10-17. "
         f"exog_1/exog_2: copied from {MAIN[0]} (sha256 verified before copying); CSV float round-trip: "
         "exog_1 exact, exog_2 differs in 56 hours by at most 3.6e-12 MW. "
         "Supersedes the price of that file (logs/decisions.md 2026-10-17 c).", force)


def fetch_ec_ext(force: bool) -> None:
    key, start, end = EC_EXT
    print(f"[{key}] {start} .. {end}")
    from scripts.run_ood_stress import fetch_live

    path = LIVE_V2_DIR / f"{key}.csv"
    if path.exists() and not force:
        raise SystemExit(f"{path} is already pinned; refusing to overwrite without --force")
    tmp = LIVE_V2_DIR / f"{key}.fetching.csv"
    LIVE_V2_DIR.mkdir(parents=True, exist_ok=True)
    fetch_live(start, end, cache=tmp)
    df = pd.read_csv(tmp, index_col=0, parse_dates=True)
    tmp.unlink()
    _report(df)
    from src.data.loader import load_config

    _pin(key, df, "Energy-Charts (Fraunhofer ISE)", load_config()["live"]["base_url"],
         "CC BY 4.0", "Exactly as served to the v1.1-ood path: UTC index, national load. "
         "Extends data/raw/live_ood_de.csv (untouched) for rungs R0/R1a.", force)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=[MAIN[0], CHECK[0], EC_EXT[0], EXTRA[0], SDAC[0], LOAD_DE[0]])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    jobs = {MAIN[0]: fetch_main, CHECK[0]: fetch_check, EC_EXT[0]: fetch_ec_ext, EXTRA[0]: fetch_extra,
            SDAC[0]: fetch_sdac, LOAD_DE[0]: fetch_load_de}
    for key, job in jobs.items():
        if args.only and key != args.only:
            continue
        if key in load_manifest(MANIFEST) and not args.force:
            print(f"[{key}] already pinned, skipping")
            continue
        job(args.force)


if __name__ == "__main__":
    main()

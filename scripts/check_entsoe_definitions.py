"""Gate V1 — do ENTSO-E series match the benchmark's definitions? (blocking)

Compares the pinned 2015-2017 ENTSO-E check snapshot with data/raw/DE.csv
(the epftoolbox DE benchmark), hour by hour in local time:

  exog_1  Amprion A65 load forecast  vs  'Ampirion Load Forecast'
  exog_2  A69 wind+solar, per candidate domain  vs  'PV+Wind Forecast'
  price   A44 DE-AT-LU  vs  'Price'

Pass rules (src/evaluation/definition_gate.py, fixed before running):
exog r >= 0.98, |mean ratio - 1| <= 5%, best lag 0 h; price within
0.01 EUR/MWh on >= 99% of hours, lag 0. Exit 1 on failure: nothing may be
trained on a series that is not the trained definition.

Writes reports/tables/entsoe_definition_gate.csv.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.sources.provenance import verify_snapshot  # noqa: E402
from src.evaluation.definition_gate import compare, exog_passes, price_passes  # noqa: E402

LIVE_V2_DIR = REPO_ROOT / "data" / "raw" / "live_v2"
OUT = REPO_ROOT / "reports" / "tables" / "entsoe_definition_gate.csv"


def main() -> int:
    rec = verify_snapshot("entsoe_check_2015_2017", snapshot_dir=LIVE_V2_DIR)
    ent = pd.read_csv(LIVE_V2_DIR / rec.filename, index_col=0, parse_dates=True)
    bench = pd.read_csv(REPO_ROOT / "data" / "raw" / "DE.csv", index_col=0, parse_dates=True)
    bench = bench.loc["2015-01-01":"2017-12-31"]
    bench.columns = ["price", "exog_1", "exog_2"]

    rows = []
    rows.append({"series": "price", "candidate": "A44 DE-AT-LU",
                 **compare(bench["price"], ent["price"])})
    rows[-1]["pass"] = price_passes(rows[-1])
    rows.append({"series": "exog_1", "candidate": "A65 Amprion CA",
                 **compare(bench["exog_1"], ent["exog_1"])})
    rows[-1]["pass"] = exog_passes(rows[-1])
    for col in [c for c in ent.columns if c.startswith("exog_2_")]:
        if ent[col].notna().sum() == 0:
            continue
        rows.append({"series": "exog_2", "candidate": f"A69 {col.removeprefix('exog_2_')}",
                     **compare(bench["exog_2"], ent[col])})
        rows[-1]["pass"] = exog_passes(rows[-1])

    table = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    with pd.option_context("display.width", 160, "display.max_columns", 20):
        print(table.round(4).to_string(index=False))

    ok_price = bool(table.loc[table.series == "price", "pass"].all())
    ok_e1 = bool(table.loc[table.series == "exog_1", "pass"].all())
    e2 = table[(table.series == "exog_2") & table["pass"]]
    if ok_price and ok_e1 and len(e2):
        best = e2.sort_values("r", ascending=False).iloc[0]["candidate"]
        print(f"\nGATE V1 PASSED. exog_2 domain: {best}")
        return 0
    print("\nGATE V1 FAILED -- do not train on these series. See the table above.")
    return 1


if __name__ == "__main__":
    sys.exit(main())

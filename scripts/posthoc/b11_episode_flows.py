"""B11 (post-hoc, v12 polish 2026-11-04): France -> Germany physical flow in the b8c episodes.

Examiner minor 3 (docs/audit/pe_polish_v12_for_claude_code.md, P4). Mean realised
cross-border PHYSICAL flow on the France border (Energy-Charts `cbpf`, GW,
positive = into Germany) over the two b8c windows:

  EP16 = 2016-01-04 .. 2016-02-29 23:00   (reference, same season)
  EP17 = 2017-01-01 .. 2017-02-28 23:00   (the Jan-Feb 2017 episode)

The file is read exactly as b8_merit_order_diagnostics.py reads Energy-Charts
snapshots: src.data.sources.snapshot.load_series (sha256-verified against the
provenance record, tz-naive index, sorted), duplicate DST hours dropped with
keep='first'. Ex-post data, used only to describe context; nothing is refitted.

Output: reports/posthoc/b11a_france_flow.csv

GATE N2: within 0.01 GW of docs/audit/pe_depth_gates/b11a_france_flow_reference.csv
(computed on raw file timestamps). The raw-timestamp means are also printed so
any difference from the reference is visible.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from src.data.sources.snapshot import SNAPSHOT_DIR, load_series  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from b8_merit_order_diagnostics import EP16, EP17  # noqa: E402

OUT = REPO_ROOT / "reports" / "posthoc"
REF = REPO_ROOT / "docs" / "audit" / "pe_depth_gates" / "b11a_france_flow_reference.csv"
TOL = 0.01


def window_mean(s: pd.Series, win: tuple[pd.Timestamp, pd.Timestamp]) -> tuple[float, int]:
    w = s[(s.index >= win[0]) & (s.index <= win[1])].dropna()
    return float(w.mean()), int(len(w))


def main() -> None:
    cb = load_series("ec_cross_border")
    fr = cb["France"].astype(float)
    fr = fr[~fr.index.duplicated(keep="first")]

    raw = pd.read_csv(SNAPSHOT_DIR / "ec_cross_border.csv", index_col=0)
    raw.index = pd.to_datetime(raw.index)
    raw_fr = raw["France"].astype(float)

    rows = []
    for label, win in (("Jan-Feb 2016 (2016-01-04..2016-02-29)", EP16),
                       ("Jan-Feb 2017 (2017-01-01..2017-02-28)", EP17)):
        m, n = window_mean(fr, win)
        m_raw, n_raw = window_mean(raw_fr, win)
        rows.append({"window": label, "france_to_de_gw": m, "hours": n,
                     "france_to_de_gw_raw_ts": m_raw, "hours_raw_ts": n_raw})
    out = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "b11a_france_flow.csv", index=False)
    print(out.to_string(index=False))

    ref = pd.read_csv(REF).set_index("window")["france_to_de_gw"]
    for _, r in out.iterrows():
        d = r["france_to_de_gw"] - ref.loc[r["window"]]
        d_raw = r["france_to_de_gw_raw_ts"] - ref.loc[r["window"]]
        print(f"  {r['window']}: diff vs reference {d:+.6f} GW (raw ts {d_raw:+.6f})")
        if abs(d) > TOL:
            raise SystemExit(f"GATE N2 FAIL: {r['window']} differs by {d:+.4f} GW")
    print("GATE N2 pass")


if __name__ == "__main__":
    main()

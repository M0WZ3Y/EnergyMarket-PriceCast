"""B5 (post-hoc, v1.2-posthoc): two-sided equivalents of the reported DM tests.

Examiner-prep brief, Phase B5. Derived, not new tests: for every one-sided
p-value the thesis states, the two-sided equivalent is
p2 = min(1, 2 * min(p, 1 - p)), i.e. twice the smaller of the two one-sided
p-values (the frozen tables carry both directions).

Covered:
  * confirmatory test, regime-aware vs static, all / stressed / calm
    (reports/tables/dm_regime_split.csv)
  * the 21-cell exploratory family of Table 4-5 (reports/tables/dm_tests.csv):
    the one-sided Holm values are first REPRODUCED from the matrix (the check
    fails loudly if they differ from the printed table), then the two-sided
    family is Holm-corrected the same way
  * every row of the Lago et al. comparison (reports/tables/dm_vs_lago.csv)

Reads frozen tables only. Writes reports/posthoc/b5_two_sided.csv.
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

REPO_ROOT = Path(__file__).resolve().parents[2]
TABLES = REPO_ROOT / "reports" / "tables"
OUT = REPO_ROOT / "reports" / "posthoc"
ALPHA = 0.05


def two_sided(p: float) -> float:
    return float(min(1.0, 2.0 * min(p, 1.0 - p)))


def main() -> None:
    rows = []

    split = pd.read_csv(TABLES / "dm_regime_split.csv")
    for _, r in split.iterrows():
        p = float(r["DM p (HAC)"])
        rows.append({"family": "confirmatory (regime-aware vs static)", "comparison": r["subset"],
                     "p_one_sided": p, "p_two_sided": two_sided(p)})

    m = pd.read_csv(TABLES / "dm_tests.csv", index_col=0)
    pairs = []
    for a, b in itertools.combinations(m.index, 2):
        # cell [row, col] = one-sided p that the ROW model is better
        p_a, p_b = float(m.loc[a, b]), float(m.loc[b, a])
        better, worse, p = (a, b, p_a) if p_a <= p_b else (b, a, p_b)
        pairs.append({"comparison": f"{better} vs {worse}", "p_one_sided": p})
    fam = pd.DataFrame(pairs)
    fam["p_holm_one_sided"] = multipletests(fam["p_one_sided"], method="holm")[1]
    fam["p_two_sided"] = fam["p_one_sided"].map(two_sided)
    fam["p_holm_two_sided"] = multipletests(fam["p_two_sided"], method="holm")[1]

    # Reproduce the printed Table 4-5 rows before trusting anything derived.
    printed = {
        "Ensemble (regime-aware) vs Ensemble (static)": 0.0903,
        "LSTM vs LightGBM": 0.1215,
        "LEAR-LASSO vs LightGBM": 0.5329,
        "LSTM vs LEAR-LASSO": 0.5329,
    }
    for comp, val in printed.items():
        got = fam.loc[fam["comparison"] == comp, "p_holm_one_sided"].item()
        if round(got, 4) != val:
            raise SystemExit(f"Table 4-5 not reproduced: {comp} Holm {got} vs printed {val}")
    struct = fam[~fam["comparison"].isin(printed)]
    if struct["p_holm_one_sided"].max() > 5.1e-4 + 5e-6:
        raise SystemExit("Table 4-5 structural rows not reproduced (max Holm > 5.1e-4)")
    print("Table 4-5 Holm values reproduced from reports/tables/dm_tests.csv")
    for _, r in fam.iterrows():
        rows.append({"family": "exploratory 21 (Table 4-5)", "comparison": r["comparison"],
                     "p_one_sided": r["p_one_sided"], "p_two_sided": r["p_two_sided"],
                     "p_holm_one_sided": r["p_holm_one_sided"],
                     "p_holm_two_sided": r["p_holm_two_sided"]})

    lago = pd.read_csv(TABLES / "dm_vs_lago.csv")
    for _, r in lago.iterrows():
        p = min(float(r["DM p (ours better)"]), float(r["DM p (theirs better)"]))
        rows.append({"family": "vs Lago et al. (Table 4-9 and text)",
                     "comparison": f"{r['ours']} vs {r['theirs']}",
                     "p_one_sided": p, "p_two_sided": two_sided(p), "verdict_frozen": r["verdict"]})

    table = pd.DataFrame(rows)
    sig1 = np.where(table["family"].str.startswith("exploratory"),
                    table["p_holm_one_sided"] < ALPHA, table["p_one_sided"] < ALPHA)
    sig2 = np.where(table["family"].str.startswith("exploratory"),
                    table["p_holm_two_sided"] < ALPHA, table["p_two_sided"] < ALPHA)
    table["significant_one_sided"] = sig1
    table["significant_two_sided"] = sig2
    table["conclusion_changes"] = table["significant_one_sided"] != table["significant_two_sided"]

    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "b5_two_sided.csv", index=False)
    pd.set_option("display.width", 220)
    pd.set_option("display.max_rows", 100)
    print(table.drop(columns=["verdict_frozen"]).round(5).to_string(index=False))
    print("\nconclusions that change at 5%:")
    print(table[table["conclusion_changes"]][["family", "comparison", "p_one_sided", "p_two_sided"]]
          .to_string(index=False) or "  none")


if __name__ == "__main__":
    main()

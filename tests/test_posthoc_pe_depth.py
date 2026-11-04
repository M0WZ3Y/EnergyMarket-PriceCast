"""Tests for scripts/posthoc/b10_pe_depth.py (PE-depth package, 2026-11-04).

The script itself aborts unless every b10a-b10f output equals its reference in
docs/audit/pe_depth_gates/ to 1e-6 (gate N). These tests pin the values the
package names explicitly, the structural facts the 4-9 prose rests on, and the
new macros in tables/posthoc_numbers.tex, so a regenerated CSV and a stale .tex
(or the reverse) cannot coexist silently.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PH = REPO_ROOT / "reports" / "posthoc"
TEX = REPO_ROOT / "thesis" / "latex" / "Latex template 2018" / "tables"


@pytest.fixture(scope="module")
def b10():
    return {
        "a": pd.read_csv(PH / "b10a_re_error_propagation.csv").set_index("bin"),
        "b": pd.read_csv(PH / "b10b_merit_order_by_year.csv").set_index(["year", "decile"]),
        "d": pd.read_csv(PH / "b10d_negative_price_forecasts.csv").set_index("model"),
        "e": pd.read_csv(PH / "b10e_summary.csv", index_col=0)["value"],
        "g": pd.read_csv(PH / "b10g_negative_price_mix.csv").set_index("set"),
    }


def test_named_reproduction_values(b10):
    a, b, e = b10["a"], b10["b"], b10["e"]
    assert e["n_hours"] == 17470
    assert e["e_re_mae_gw"] == pytest.approx(1.5609, abs=1e-4)
    assert e["e_re_bias_gw"] == pytest.approx(1.0176, abs=1e-4)
    assert a.loc[10, "beta_regime"] == pytest.approx(1.138, abs=1e-3)
    assert a.loc[10, "se_regime"] == pytest.approx(0.428, abs=1e-3)
    assert a.loc[1, "beta_regime"] == pytest.approx(-0.914, abs=1e-3)
    assert a.loc[1, "se_regime"] == pytest.approx(0.761, abs=1e-3)
    assert e["within_bin_var_share_regime"] == pytest.approx(0.0207, abs=1e-4)
    assert e["within_bin_var_share_LEAR"] == pytest.approx(0.0107, abs=1e-4)
    assert e["b1_grad_corr_neg_dexog2"] == pytest.approx(0.8125, abs=1e-4)
    assert e["b1_grad_corr_dexog1"] == pytest.approx(0.3289, abs=1e-4)
    assert b.loc[(2016, 10), "slope"] == pytest.approx(2.29, abs=5e-3)
    assert b.loc[(2017, 10), "slope"] == pytest.approx(4.07, abs=5e-3)
    assert b.loc[(2016, 10), "mae_regime"] == pytest.approx(4.82, abs=5e-3)
    assert b.loc[(2017, 10), "mae_regime"] == pytest.approx(9.90, abs=5e-3)


def test_negative_price_hours(b10):
    d, g = b10["d"], b10["g"]
    assert g.loc["negative-price hours", "hours"] == 241
    assert (d["mean_fc"] > g.loc["negative-price hours", "price"]).all()  # depth under-predicted
    assert d["n_fc_below0"].idxmax() == "LEAR" and d["n_fc_below0"].idxmin() == "LGBM"


def test_pe_depth_macros_resolve():
    text = (TEX / "posthoc_numbers.tex").read_text(encoding="utf-8")
    names = set(re.findall(r"\\newcommand\{\\(\w+)\}", text))
    needed = {
        "phReErrMae", "phReErrBias", "phReActFcRatio", "phReBetaUpMin", "phReBetaUpMax", "phReBetaTop",
        "phReBetaTopSe", "phReBetaBot", "phReBetaBotSe", "phReBetaTwo", "phReBetaTwoSe", "phReBetaMidMax",
        "phReBetaTopScaled", "phReBetaTopScaledSe", "phReVarShareRegime", "phReVarShareLear",
        "phBoneGradCorrRe", "phBoneGradCorrLoad", "phPeMaeSdMin", "phPeMaeSdMax", "phPeMaeSdTop",
        "phMyTopSlopeA", "phMyTopSlopeB", "phMyTopMaeA", "phMyTopMaeB", "phMyMinMaeA", "phMyMinMaeB",
        "phGmGasBot", "phGmGasTop", "phGmCoalBot", "phGmCoalTop", "phNegCoal", "phNegGas", "phNegExport",
        "phAllExport", "phNegActMean", "phNegRegN", "phNegRegMean", "phNegLearN", "phNegLearMean",
        "phNegLgbmN", "phNegLgbmMean",
    }
    assert needed <= names, sorted(needed - names)
    pinned = {"phReErrMae": "1.56", "phReBetaTop": "1.14", "phReBetaTopSe": "0.43", "phReVarShareRegime": "2.1",
              "phMyTopSlopeA": "2.29", "phMyTopSlopeB": "4.07", "phMyTopMaeB": "9.90", "phNegActMean": "-22.86"}
    for k, v in pinned.items():
        assert rf"\newcommand{{\{k}}}{{\fnum{{{v}}}}}" in text, k


def test_generated_tables_exist_with_labels():
    for name, label in [("posthoc_re_propagation.tex", "tab:pe-re-propagation"),
                        ("posthoc_negative_forecasts.tex", "tab:pe-negative-forecasts"),
                        ("app_posthoc_merit_by_year.tex", "tab:app-merit-by-year"),
                        ("app_posthoc_genmix.tex", "tab:app-genmix")]:
        body = (TEX / name).read_text(encoding="utf-8")
        assert rf"\label{{{label}}}" in body and "تحلیل تکمیلی پس از تثبیت" in body

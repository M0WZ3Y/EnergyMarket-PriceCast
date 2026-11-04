"""The 4-9 macros and generated tables must say what the b8 CSVs say.

Section 4-9 prints every number through a macro in tables/posthoc_numbers.tex
(written by scripts/posthoc/make_posthoc_tex.py). These tests parse that file
and compare each \\phPe* macro with the CSV value it claims to print, at the
precision it prints, so a regenerated CSV and a stale .tex (or the reverse)
cannot coexist silently. Also pinned: the b8f weight recovery behind
\\phPeWCalmLear / \\phPeWStrLear, and that both generated tables exist with
their labels.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PH = REPO_ROOT / "reports" / "posthoc"
TEX = REPO_ROOT / "thesis" / "latex" / "Latex template 2018" / "tables"
FA = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
RA = "mae_Ensemble (regime-aware)"


def macros() -> dict[str, str]:
    text = (TEX / "posthoc_numbers.tex").read_text(encoding="utf-8")
    out = {}
    for name, body in re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*$", text, flags=re.M):
        m = re.fullmatch(r"\\fnum\{(.+)\}", body)
        out[name] = m.group(1) if m else body.translate(FA)
    return out


@pytest.fixture(scope="module")
def mac() -> dict[str, str]:
    return macros()


def expected() -> dict[str, str]:
    a = pd.read_csv(PH / "b8a_merit_order_deciles.csv").set_index("decile")
    b = pd.read_csv(PH / "b8b_segment_dm.csv").set_index("hypothesis")
    c = pd.read_csv(PH / "b8c_episode_mix.csv").set_index("window")
    d = pd.read_csv(PH / "b8d_negative_price.csv").set_index("set")
    e = pd.read_csv(PH / "b8e_hourly_profile.csv")
    w = pd.read_csv(PH / "b8f_regime_weights.csv").set_index(["regime", "member"])["weight"]
    sd = pd.read_csv(PH / "b10f_mae_over_sd.csv").set_index("decile")
    s, mid = a["slope_eur_mwh_per_gw"], a.loc[3:8]
    tl, tm, bt = b.loc["LEAR-LASSO better than LightGBM"], b.loc["LEAR-LASSO better than LSTM"], b.loc["LightGBM better than LEAR-LASSO"]
    e17, e16, rest = c.loc["Jan-Feb 2017"], c.loc["Jan-Feb 2016"], c.loc["rest of test"]
    neg, allh = d.loc["negative-price hours"], d.loc["all test hours"]
    return {
        "phPeSlopeBot": f"{s.loc[1]:.2f}", "phPeSlopeTop": f"{s.loc[10]:.2f}",
        "phPeSlopeMidMin": f"{mid['slope_eur_mwh_per_gw'].min():.2f}", "phPeSlopeMidMax": f"{mid['slope_eur_mwh_per_gw'].max():.2f}",
        "phPeMaeBot": f"{a.loc[1, RA]:.2f}", "phPeMaeTop": f"{a.loc[10, RA]:.2f}",
        "phPeMaeMidMin": f"{mid[RA].min():.2f}", "phPeMaeMidMax": f"{mid[RA].max():.2f}",
        "phPeDecCorr": f"{a['r_mae_regime_vs_slope'].iloc[0]:.2f}",
        "phPeTopDays": str(int(tl["days"])), "phPeTopLearMae": f"{tl['mae_better_daily']:.2f}",
        "phPeTopLgbmMae": f"{tl['mae_other_daily']:.2f}", "phPeTopP": f"{tl['p_one_sided']:.4f}",
        "phPeTopPHolm": f"{tl['p_holm_two_sided']:.4f}", "phPeTopLstmPHolm": f"{tm['p_holm_two_sided']:.4f}",
        "phPeBotDays": str(int(bt["days"])), "phPeBotLgbmMae": f"{bt['mae_better_daily']:.2f}",
        "phPeBotLearMae": f"{bt['mae_other_daily']:.2f}", "phPeBotP": f"{bt['p_one_sided']:.4f}",
        "phPeBotPHolm": f"{bt['p_holm_two_sided']:.4f}",
        "phPeEpRL": f"{e17['residual_load']:.1f}", "phPeEpRLref": f"{e16['residual_load']:.1f}",
        "phPeEpNuc": f"{e17['nuclear']:.1f}", "phPeEpNucRef": f"{e16['nuclear']:.1f}",
        "phPeEpGas": f"{e17['gas']:.1f}", "phPeEpGasRef": f"{e16['gas']:.1f}",
        "phPeEpCoal": f"{e17['hard_coal']:.1f}", "phPeEpCoalRef": f"{e16['hard_coal']:.1f}",
        "phPeEpTopShare": f"{100 * e17['share_top_rl_decile']:.1f}",
        "phPeEpTopShareRef": f"{100 * e16['share_top_rl_decile']:.1f}",
        "phPeRestTopShare": f"{100 * rest['share_top_rl_decile']:.1f}",
        "phPeNegHours": str(int(neg["hours"])), "phPeNegRL": f"{neg['rl_mean_gw']:.1f}",
        "phPeNegInflex": f"{neg['inflexible_mean_gw']:.1f}", "phPeNegInflexMin": f"{neg['inflexible_min_gw']:.1f}",
        "phPeNegMae": f"{neg[RA]:.2f}", "phPeAllMae": f"{allh[RA]:.2f}",
        "phPeRampCorr": f"{e['r_mae_vs_abs_d_rl'].iloc[0]:.2f}", "phPeSdCorr": f"{e['r_mae_vs_price_std'].iloc[0]:.2f}",
        "phPeWCalmLear": f"{w.loc[('calm', 'LEAR-LASSO')]:.3f}", "phPeWStrLear": f"{w.loc[('stressed', 'LEAR-LASSO')]:.3f}",
        # PE depth (b10f, 2026-11-04): MAE / sd(price) per realised-RL decile
        "phPeMaeSdMin": f"{sd['mae_over_sd'].min():.2f}", "phPeMaeSdMax": f"{sd['mae_over_sd'].max():.2f}",
        "phPeMaeSdTop": f"{sd.loc[10, 'mae_over_sd']:.2f}",
    }


def test_every_pe_macro_equals_its_csv_value(mac):
    exp = expected()
    pe = {k for k in mac if k.startswith("phPe")}
    assert pe == set(exp), sorted(pe ^ set(exp))
    for k, v in exp.items():
        assert mac[k] == v, (k, mac[k], v)


def test_published_macro_values(mac):
    # the values the remaining-work file lists (docs/audit, section 2)
    pinned = {"phPeSlopeBot": "2.50", "phPeSlopeTop": "3.39", "phPeSlopeMidMin": "0.45", "phPeSlopeMidMax": "0.81",
              "phPeMaeBot": "7.29", "phPeMaeTop": "7.13", "phPeMaeMidMin": "2.21", "phPeMaeMidMax": "2.67",
              "phPeDecCorr": "0.96", "phPeTopDays": "226", "phPeTopLearMae": "5.08", "phPeTopLgbmMae": "6.20",
              "phPeTopP": "0.0039", "phPeTopPHolm": "0.0316", "phPeTopLstmPHolm": "0.0972", "phPeBotDays": "218",
              "phPeBotLgbmMae": "5.88", "phPeBotLearMae": "6.57", "phPeBotP": "0.0061", "phPeBotPHolm": "0.0368",
              "phPeEpRL": "49.1", "phPeEpRLref": "46.8", "phPeEpNuc": "7.2", "phPeEpNucRef": "10.4",
              "phPeEpGas": "8.3", "phPeEpGasRef": "6.0", "phPeEpCoal": "14.8", "phPeEpCoalRef": "12.8",
              "phPeEpTopShare": "25.7", "phPeEpTopShareRef": "19.4", "phPeRestTopShare": "8.6",
              "phPeNegHours": "241", "phPeNegRL": "15.2", "phPeNegInflex": "14.3", "phPeNegInflexMin": "10.4",
              "phPeNegMae": "25.68", "phPeAllMae": "3.56", "phPeRampCorr": "0.05", "phPeSdCorr": "0.93",
              "phPeWCalmLear": "0.237", "phPeWStrLear": "0.375"}
    for k, v in pinned.items():
        assert mac[k] == v, (k, mac[k], v)


def test_regime_weights_are_an_exact_convex_decomposition():
    w = pd.read_csv(PH / "b8f_regime_weights.csv")
    assert (w["max_abs_residual"] < 1e-9).all()
    for regime, g in w.groupby("regime"):
        assert g["weight"].sum() == pytest.approx(1.0, abs=1e-9) and (g["weight"] >= -1e-9).all()
    days = w.groupby("regime")["days"].first()
    assert days["calm"] == 651 and days["stressed"] == 77


def test_generated_tables_exist_with_labels():
    seg = (TEX / "posthoc_segment_dm.tex").read_text(encoding="utf-8")
    mix = (TEX / "posthoc_episode_mix.tex").read_text(encoding="utf-8")
    assert r"\label{tab:pe-segment-dm}" in seg and seg.count(r"\\") >= 5
    assert r"\label{tab:pe-episode-mix}" in mix and r"\lr{Energy-Charts}" in mix
    assert "تحلیل تکمیلی پس از تثبیت" in seg and "تحلیل تکمیلی پس از تثبیت" in mix

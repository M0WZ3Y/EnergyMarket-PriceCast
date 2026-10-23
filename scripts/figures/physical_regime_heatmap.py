"""Figure 18 -- per-regime physical-ablation heatmap (Delta MAE vs baseline).

Feeds thesis section 4-8. Source: reports/tables/physical_regimes.csv
(scripts/export_physical_regimes.py), rows with reference == "baseline".
delta = MAE(variant) - MAE(baseline): negative (blue) = variant better.
Bullet = Holm-adjusted p < 0.05 in the one-sided "variant better than baseline"
DM test, so a bullet can only mark a significant IMPROVEMENT.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _fa_style as S  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

VARIANTS = ["B1_ramp", "B2_merit", "B3_carbon", "B4_coupling", "B5_reserve", "B6_storage", "ALL"]
# no \lr{} markup: matplotlib is not LaTeX. Wording from make_physical_ablation_tex.FA_VARIANT.
FA_VARIANT = {
    "B1_ramp": "B1: بار خالص و گرادیان آن",
    "B2_merit": "B2: موقعیت در منحنی ترتیب شایستگی",
    "B3_carbon": "B3: کربن و جابه‌جایی سوخت",
    "B4_coupling": "B4: جفت‌شدگی بازار",
    "B5_reserve": "B5: حاشیه ذخیره (جانشین)",
    "B6_storage": "B6: ذخیره‌سازی و نیروگاه آبی",
    "ALL": "همه بلوک‌ها",
}
REGIMES = ["negative_price", "spike", "steep_ramp", "high_res", "low_residual",
           "gas_marginal", "coupling_stress", "high_hydro"]
# names from build_dashboard_data REGIME_META / DEFERRED_REGIMES; gas_marginal added here
FA_REGIME = {
    "negative_price": "قیمت منفی", "spike": "جهش قیمت\n(جانشین دُم)",
    "steep_ramp": "شیب تند\nتغییر", "high_res": "نفوذ بالای\nتجدیدپذیر",
    "low_residual": "بار پسماند\nپایین", "gas_marginal": "گاز نهایی",
    "coupling_stress": "تنش\nجفت‌شدگی", "high_hydro": "تولید آبی\nبالا",
}
# diverging: blue (better) - neutral grey - vermilion (worse); colour-blind safe pair
CMAP = LinearSegmentedColormap.from_list("div", ["#1F5FA8", "#F0F0F0", "#C8541B"])


def main() -> None:
    d = pd.read_csv(S.REPO_ROOT / "reports" / "tables" / "physical_regimes.csv")
    d = d[d.reference == "baseline"]
    delta = d.pivot(index="variant", columns="regime", values="delta").loc[VARIANTS, REGIMES]
    ph = d.pivot(index="variant", columns="regime", values="p_holm").loc[VARIANTS, REGIMES]
    n = d.groupby("regime").n.first()[REGIMES]
    assert delta.notna().all().all() and ph.notna().all().all()

    S.setup(9)
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    vmax = float(np.abs(delta.values).max())
    norm = TwoSlopeNorm(0, -vmax, vmax)
    ax.imshow(delta.values, cmap=CMAP, norm=norm, aspect="auto")
    ax.set_xlim(-0.5, len(REGIMES) - 0.5)
    ax.invert_xaxis()  # RTL: first regime at the right
    for i in range(len(VARIANTS)):
        for j in range(len(REGIMES)):
            v, sig = delta.values[i, j], ph.values[i, j] < 0.05
            ax.text(j, i, S.fa_num(v, 1, sign=True) + "",
                    ha="center", va="center", fontsize=8.5,
                    weight="bold" if sig else "normal", color=S.INK)
            if sig:
                ax.add_patch(plt.Rectangle((j - .47, i - .47), .94, .94, fill=False, ec=S.INK, lw=1.8, zorder=6))
                ax.plot([j + .36], [i - .36], "o", color=S.INK, ms=4.5, zorder=7)
    ax.set_xticks(range(len(REGIMES)))
    ax.set_xticklabels([f"{FA_REGIME[r]}\nساعت: {S.fa_num(n[r], 0)}" for r in REGIMES], fontsize=8)
    ax.set_yticks(range(len(VARIANTS)))
    ax.set_yticklabels([FA_VARIANT[v] for v in VARIANTS], fontsize=8.5)
    ax.yaxis.tick_right()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(REGIMES)), minor=True)
    ax.set_yticks(np.arange(-.5, len(VARIANTS)), minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="minor", length=0)
    ax.set_xlabel("رژیم بازار (تعداد ساعت‌های هر رژیم)", fontsize=9)
    ax.text(0.5, -0.24, "نقطه و کادر پررنگ: p تعدیل‌شده هولم < ۰٫۰۵ (آزمون یک‌طرفه «بهتر از مدل مبنا»؛ تنها بهبودِ معنادار را نشان می‌دهد)",
            transform=ax.transAxes, ha="center", fontsize=8, color=S.MUTED)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=CMAP),
                      ax=ax, location="left", fraction=0.03, pad=0.02)
    cb.set_label("تغییر MAE نسبت به مبنا (یورو/مگاوات‌ساعت)\nآبی: بهتر؛ نارنجی: بدتر", fontsize=8.5)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8)
    cb.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: S.fa_num(v, 0)))
    S.save(fig, "18_physical_regime_heatmap")


if __name__ == "__main__":
    main()

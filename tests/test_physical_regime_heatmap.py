"""Label ruling for figure 18 (scripts/figures/physical_regime_heatmap.py).

The ablation's "spike" regime id is the top 5% of realized prices. The tick
label must read "Upper tail (top 5%)" and never contain "spike" (thesis-fa-latex
RULE 3; controller ruling 2026-10-24, task 7).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "physical_regime_heatmap", REPO_ROOT / "scripts" / "figures" / "physical_regime_heatmap.py")
fig = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fig)


def test_upper_tail_tick_label():
    assert fig.LABEL_REGIME["spike"].replace("\n", " ") == "Upper tail (top 5%)"


def test_no_spike_wording_in_any_label():
    labels = list(fig.LABEL_REGIME.values()) + list(fig.LABEL_VARIANT.values()) + [fig.FOOTNOTE]
    for text in labels:
        assert "spike" not in text.lower(), text

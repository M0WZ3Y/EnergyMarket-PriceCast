"""Print-size conventions for thesis figures (v08 re-draw, 2026-11-02).

Figures 19-22 were drawn at the size they print, with 8-9.5 pt text, and carry
those conventions inline. This module codifies the same conventions for the
v08 re-draw of the EDA (3-3-3) and SHAP (4-6) figures, plus the two helpers
the v08 gates need (docs/audit/figure_redraw_v08_for_claude_code.md):

  plotted_sha256(fig)   G1: sha256 of every data array drawn on the figure's
                        axes (lines, collections, patches, images) -- no text,
                        no styling -- so an old and a new drawing of the same
                        data hash equal whatever their size or fonts
  min_font_pt(fig)      G2: smallest font size of any visible, non-empty text

Appearance only: nothing here reads or changes data.
"""
from __future__ import annotations

import hashlib

import numpy as np

# \textwidth of the thesis, from the build log: 441.01773pt (TeX points, 72.27/in)
TEXTWIDTH_IN = 441.01773 / 72.27

# On-paper font sizes (rule 3 of the v08 instruction file): ticks >= 8,
# labels and legend 8.5-9.5, titles <= 10, nothing below 7.5.
TICK_PT = 8.0
LABEL_PT = 9.0
LEGEND_PT = 8.5
TITLE_PT = 9.5

RC = {
    "font.size": LABEL_PT,
    "axes.labelsize": LABEL_PT,
    "axes.titlesize": TITLE_PT,
    "xtick.labelsize": TICK_PT,
    "ytick.labelsize": TICK_PT,
    "legend.fontsize": LEGEND_PT,
    "figure.titlesize": TITLE_PT,
}


def printed_width_in(fraction: float) -> float:
    """Width in inches of a figure placed at `fraction`\\textwidth."""
    return fraction * TEXTWIDTH_IN


def _arrays(fig) -> list[np.ndarray]:
    out: list[np.ndarray] = []

    def add(a) -> None:
        if a is None:
            return
        a = np.ma.filled(np.ma.asarray(a, dtype=float), np.nan)
        out.append(np.ascontiguousarray(a, dtype=np.float64))

    for ax in fig.axes:
        for line in ax.get_lines():
            add(line.get_xydata())
        for coll in ax.collections:
            add(coll.get_offsets())
            add(coll.get_array())
            segs = getattr(coll, "get_segments", None)
            if segs is not None:
                for s in segs():
                    add(s)
            else:
                for p in coll.get_paths():
                    add(p.vertices)
        for patch in ax.patches:
            if hasattr(patch, "get_width") and hasattr(patch, "get_xy"):
                x, y = patch.get_xy()
                add([x, y, patch.get_width(), patch.get_height()])
            elif hasattr(patch, "get_xy"):
                add(patch.get_xy())
        for im in ax.images:
            add(im.get_array())
            add(im.get_clim())
    return out


def plotted_sha256(fig) -> str:
    h = hashlib.sha256()
    for a in _arrays(fig):
        h.update(str(a.shape).encode())
        h.update(np.round(a, 12).tobytes())
    return h.hexdigest()


def min_font_pt(fig) -> float:
    """Smallest font size (in the figure's own points) of any visible text."""
    sizes = [t.get_fontsize() for t in fig.findobj(lambda o: hasattr(o, "get_text") and hasattr(o, "get_fontsize"))
             if t.get_visible() and t.get_text().strip()]
    return float(min(sizes))


def despine(ax) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

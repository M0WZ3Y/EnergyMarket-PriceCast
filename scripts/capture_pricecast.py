"""Capture thesis Figure 5-1 from a running PriceCast app (Persian view).

    streamlit run app/pricecast.py --server.port 8599
    python scripts/capture_pricecast.py [--url http://localhost:8599] [--lang fa]

Writes reports/figures/16_pricecast_screenshot.pdf (vector, via Chrome's
print-to-PDF, then pdfcrop) and a PNG at device scale 3 alongside it in
reports/figures/_review/ for visual checking. The captured view is the one the
thesis shows: the default (last) demo day, sidebar hidden, from the title down
to the metrics row. The expander and footer are hidden, not cropped.

Uses the installed Google Chrome (channel="chrome"), so no browser download.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_PDF = REPO_ROOT / "reports" / "figures" / "16_pricecast_screenshot.pdf"
OUT_PNG = REPO_ROOT / "reports" / "figures" / "_review" / "16_pricecast_fa.png"
VIEW_WIDTH = 1000

HIDE_CSS = """
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
.modebar-container { display: none !important; }
.block-container { padding-top: 1.5rem !important; padding-bottom: 0.5rem !important; }
"""

# Hide everything after the metrics row (expander, divider, footer captions).
HIDE_AFTER_METRICS = """
() => {
  const row = document.querySelector('[data-testid="stHorizontalBlock"]');
  let node = row;
  while (node.parentElement && node.parentElement.getAttribute('data-testid') !== 'stVerticalBlock') {
    node = node.parentElement;
  }
  for (let s = node.nextElementSibling; s; s = s.nextElementSibling) s.style.display = 'none';
  const box = document.querySelector('.block-container').getBoundingClientRect();
  return {width: Math.ceil(box.right), height: Math.ceil(box.bottom)};
}
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8599")
    ap.add_argument("--lang", default="fa")
    args = ap.parse_args()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(
            viewport={"width": VIEW_WIDTH, "height": 1400}, device_scale_factor=3
        )
        page.goto(f"{args.url}/?lang={args.lang}", wait_until="networkidle")
        page.wait_for_selector(".js-plotly-plot .scatterlayer", timeout=120_000)
        page.wait_for_selector('[data-testid="stMetricValue"]', timeout=120_000)
        page.add_style_tag(content=HIDE_CSS)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(1500)
        size = page.evaluate(HIDE_AFTER_METRICS)
        page.wait_for_timeout(500)

        OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
        page.locator(".block-container").screenshot(path=str(OUT_PNG))

        page.emulate_media(media="screen")
        raw = OUT_PDF.with_suffix(".raw.pdf")
        page.pdf(
            path=str(raw),
            width=f"{VIEW_WIDTH}px",
            height=f"{size['height'] + 40}px",
            print_background=True,
            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
            page_ranges="1",
        )
        browser.close()

    pdfcrop = shutil.which("pdfcrop")
    subprocess.run([pdfcrop, "--margins", "4", str(raw), str(OUT_PDF)], check=True,
                   capture_output=True)
    raw.unlink()
    print("wrote", OUT_PDF.relative_to(REPO_ROOT), "and", OUT_PNG.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()

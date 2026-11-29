#!/usr/bin/env python3
"""Teaser: four panels of the recorded session, in one row, cut from workflow.pdf.

    python paper/figures/make_fig_teaser.py            # writes paper/figures/teaser.pdf

The panels are the vector content of workflow.pdf (make_fig_workflow.py, real session of
the platform), clipped and placed side by side: nothing is redrawn, so the teaser shows
the same warnings, clauses, scores and mockups as the case study of Section 5.1.
B Avoid, C Control, E the deletion flagged, F the Fix correction.
"""
from pathlib import Path

import pymupdf

HERE = Path(__file__).parent
SRC = HERE / "workflow.pdf"
OUT = HERE / "teaser.pdf"

# clip rectangles in workflow.pdf points (page 504 x 259.2), title and caption included,
# and the box of the panel letter of workflow.pdf, which the teaser relabels A to D
PANELS = [
    ((170, 8, 336, 128), (175, 11, 184, 22)),     # B  Avoid: the wording is caught
    ((340, 8, 500, 128), (345, 11, 354, 22)),     # C  Control: the request is bounded
    ((170, 134, 336, 257), (188, 137, 197, 149)),  # E  Next request: a deletion, flagged
    ((340, 134, 500, 257), (358, 137, 367, 149)),  # F  Fix: one correction, then accept
]
LABELS = "ABCD"
WIDTH = 504.0
GAP = 6.0


def main() -> int:
    src = pymupdf.open(SRC)
    clips = [c for c, _ in PANELS]
    widths = [r[2] - r[0] for r in clips]
    heights = [r[3] - r[1] for r in clips]
    scale = (WIDTH - GAP * (len(PANELS) - 1)) / sum(widths)
    height = max(heights) * scale
    out = pymupdf.open()
    page = out.new_page(width=WIDTH, height=height)
    x = 0.0
    for (clip, letter), w, h, label in zip(PANELS, widths, heights, LABELS):
        target = pymupdf.Rect(x, 0, x + w * scale, h * scale)
        page.show_pdf_page(target, src, 0, clip=pymupdf.Rect(*clip))
        # the letters of workflow.pdf (B, C, E, F) would read as a gap: cover and relabel
        box = pymupdf.Rect(x + (letter[0] - clip[0]) * scale, (letter[1] - clip[1]) * scale,
                           x + (letter[2] - clip[0]) * scale, (letter[3] - clip[1]) * scale)
        page.draw_rect(box, color=None, fill=(1, 1, 1), overlay=True)
        page.insert_text((box.x0, box.y1 - 1.6), label, fontname="hebo",
                         fontsize=6.3, color=(0, 0, 0))
        x += w * scale + GAP
    out.save(OUT)
    print(f"{OUT.name}: {WIDTH:.0f} x {height:.1f} pt, scale {scale:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

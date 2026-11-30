#!/usr/bin/env python3
"""Teaser: one review cycle on CAFE, from the stakeholder's words to an accepted variant.

    python paper/figures/make_fig_teaser.py  ->  paper/figures/teaser.pdf

Five steps, left to right, every one of them an output of the platform on the session
recorded in analisi/workflow_figura/ (session.json and the project state with its
images, copied from the running app):

  1 Request   the uploaded mockup and the stakeholder's comment
  2 Avoid     the three warnings raised while the comment is typed, and the request
              the designer writes after reading them
  3 Control   the bounded prompt: the request plus one clause per active rule
  4 Check     the deletion of the next cycle: two variants, each graded on the 1 to 4
              rubric and flagged with the error families of the taxonomy
  5 Fix       the one correction proposed for the flagged family, applied

Color in this figure means error family only (the palette of taxonomy_tree.pdf); the
three CAF modes are dark labels. The script prints the values it draws.
"""
import json
import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch  # noqa: E402
from PIL import Image                                              # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SES = os.path.join(ROOT, "analisi", "workflow_figura")
PROJ = os.path.join(SES, "data", "projects", "p69332e3d")
OUT = os.path.join(HERE, "teaser.pdf")

FAM_COLOR = {"NOACT": "#2a78d6", "OVERGEN": "#eb6834", "UNREQ": "#1baf7a",
             "COLOR": "#eda100", "LAYOUT": "#e87ba4", "LGND": "#008300",
             "TEXT": "#6250d6", "QUALITY": "#e34948"}
INK, MUTED, MODE, CARD, EDGE = "#1f2328", "#5b6470", "#2f3640", "#f6f7f9", "#c9ced6"


def load():
    s = json.load(open(os.path.join(SES, "session.json"), encoding="utf-8"))
    st = json.load(open(os.path.join(PROJ, "state.json"), encoding="utf-8"))
    v = st["versions"]
    fix = v["vcc16963d"]
    info = {
        "vague": s["vague"], "request": s["request"],
        "warnings": [w["message"] for w in s["warnings"]],
        "clauses": [(c["rule"], c["text"]) for c in s["clauses"]],
        "delete": s["delete"]["request"],
        "A": (v["vbb5feef8"]["checks"]["accuracy"],
              [f for f, x in v["vbb5feef8"]["checks"]["flags"].items() if x["flag"]]),
        "B": (v["vc767c99a"]["checks"]["accuracy"],
              [f for f, x in v["vc767c99a"]["checks"]["flags"].items() if x["flag"]]),
        "fix_rule": fix["fix"]["rule"], "fix_label": fix["fix"]["label"],
        "fixed": (fix["checks"]["accuracy"],
                  [f for f, x in fix["checks"]["flags"].items() if x["flag"]]),
        "recolor": [x["accuracy"] for x in s["variants"]],
    }
    for k, val in info.items():
        print(f"{k}: {val}")
    return info


def img(name):
    return Image.open(os.path.join(PROJ, "images", name)).convert("RGB")


def main():
    info = load()
    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "pdf.fonttype": 42})
    W, H = 504.0, 100.0
    fig = plt.figure(figsize=(W / 72, H / 72), dpi=72)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.set_aspect("auto")

    widths = [78.0, 86.0, 101.0, 131.0, 84.0]
    gap = (W - sum(widths)) / (len(widths) - 1)
    xs = []
    x = 0.0
    for w in widths:
        xs.append(x)
        x += w + gap
    HEAD_Y, TOP = H - 7.0, H - 16.0
    CARD_B = TOP - 78.0 * 576 / 768 - 1.0

    heads = [("1", "Request", False), ("2", "Avoid", True), ("3", "Control", True),
             ("4", "Check", False), ("5", "Fix", True)]
    for (num, lbl, mode), x0, w in zip(heads, xs, widths):
        fc = MODE if mode else "#e4e7eb"
        tc = "white" if mode else INK
        ax.add_patch(FancyBboxPatch((x0, HEAD_Y - 5.2), w, 10.4,
                                    boxstyle="round,pad=0,rounding_size=2", lw=0, fc=fc))
        ax.text(x0 + 4, HEAD_Y, num, fontsize=7.2, fontweight="bold", color=tc,
                va="center")
        ax.text(x0 + 12, HEAD_Y, lbl, fontsize=7.2, fontweight="bold", color=tc,
                va="center")

    def show(im, x0, y_top, w):
        h = w * im.height / im.width
        ax.imshow(im, extent=(x0, x0 + w, y_top - h, y_top), interpolation="lanczos",
                  zorder=1)
        ax.add_patch(Rectangle((x0, y_top - h), w, h, lw=0.4, ec=EDGE, fc="none",
                               zorder=2))
        return h

    def chip(x0, y, text, fc, tc="white", size=5.8):
        t = ax.text(x0 + 2.0, y, text, fontsize=size, fontweight="bold", color=tc,
                    va="center", zorder=4)
        bb = t.get_window_extent(renderer=fig.canvas.get_renderer())
        wdt = bb.width + 4.0
        ax.add_patch(FancyBboxPatch((x0, y - 3.6), wdt, 7.2,
                                    boxstyle="round,pad=0,rounding_size=1.5", lw=0,
                                    fc=fc, zorder=3))
        return wdt

    # 1 Request: the uploaded mockup and the stakeholder's comment
    x0, w = xs[0], widths[0]
    before = img("v586b077d.png")
    h = show(before, x0, TOP, w)
    sx = w / before.width
    # the weakest region, West, outlined as the stakeholder's area
    ax.add_patch(Rectangle((x0 + 583 * sx, TOP - 532 * sx), 142 * sx, 205 * sx,
                           lw=0.9, ec="#c62828", fc="none", ls=(0, (2.2, 1.4)),
                           zorder=3))
    quote = "“" + info["vague"] + "”"
    ax.text(x0 + 1, TOP - h - 4.5, "\n".join(textwrap.wrap(quote, 34)), fontsize=6.0,
            style="italic", color=INK, va="top", linespacing=1.15)

    # 2 Avoid: warnings, then the rewritten request
    x0, w = xs[1], widths[1]
    ax.add_patch(FancyBboxPatch((x0, CARD_B), w, TOP - CARD_B,
                                boxstyle="round,pad=0,rounding_size=2",
                                lw=0.4, ec=EDGE, fc=CARD))
    y = TOP - 6
    for msg in info["warnings"]:
        cw = chip(x0 + 3, y, "AVA-001", MODE)
        ax.text(x0 + 5 + cw, y, msg.replace("Vague term ", "vague: ").rstrip("."),
                fontsize=5.9, color=INK, va="center")
        y -= 9.0
    y -= 2
    ax.text(x0 + 3, y, "Rewritten by the designer:", fontsize=5.8, color=MUTED,
            va="center")
    y -= 4.5
    ax.text(x0 + 3, y, "\n".join(textwrap.wrap(info["request"], 30)), fontsize=6.0,
            color=INK, va="top", linespacing=1.2)

    # 3 Control: the bounded prompt, one clause per rule
    x0, w = xs[2], widths[2]
    ax.add_patch(FancyBboxPatch((x0, CARD_B), w, TOP - CARD_B,
                                boxstyle="round,pad=0,rounding_size=2",
                                lw=0.4, ec=EDGE, fc=CARD))
    short = {"SPC-001": "only the target: West (E6)",
             "SPC-003": "everything else unchanged",
             "SPC-004": "exact quantities, no extras",
             "CNA-002": "match the existing style",
             "CAP-001": "only the requested change",
             "CAP-005": "the change must be visible"}
    shown = [r for r, _ in info["clauses"] if r in short and r != "SPC-004"][:5]
    y = TOP - 5.5
    for rule in shown:
        cw = chip(x0 + 3, y, rule, MODE)
        ax.text(x0 + 5 + cw, y, short[rule], fontsize=5.8, color=INK, va="center")
        y -= 8.2
    ax.text(x0 + 3, y - 0.5, f"{len(info['clauses'])} clauses in all; the two variants",
            fontsize=5.8, color=MUTED, va="center")
    ax.text(x0 + 3, y - 7.5, f"come back graded {info['recolor'][0]}/4 and "
            f"{info['recolor'][1]}/4", fontsize=5.8, color=MUTED, va="center")

    # 4 Check: the deletion of the next cycle, two variants with grade and families
    x0, w = xs[3], widths[3]
    ax.text(x0 + 1, TOP - 3.5, "“" + info["delete"].replace(" and update the legend "
            "accordingly.", "”"), fontsize=6.0, style="italic", color=INK, va="center")
    tw = (w - 4) / 2
    for k, (key, name) in enumerate([("A", "vbb5feef8.png"), ("B", "vc767c99a.png")]):
        xx = x0 + k * (tw + 4)
        hh = show(img(name), xx, TOP - 9, tw)
        acc, fams = info[key]
        yy = TOP - 9 - hh - 6
        cx = xx
        cx += chip(cx, yy, f"{acc}/4", "#e4e7eb", tc=INK) + 2
        for f in fams:
            cx += chip(cx, yy, f, FAM_COLOR[f], tc=INK if f == "COLOR" else "white") + 2

    # 5 Fix: one correction for the flagged family, applied to variant A
    x0, w = xs[4], widths[4]
    hh = show(img("vcc16963d.png"), x0, TOP, w)
    yy = TOP - hh - 6
    cx = x0
    cx += chip(cx, yy, info["fix_rule"], MODE) + 2
    acc, fams = info["fixed"]
    cx += chip(cx, yy, f"{acc}/4", "#e4e7eb", tc=INK) + 2
    for f in fams:
        cx += chip(cx, yy, f, FAM_COLOR[f]) + 2
    ax.text(x0 + 1, yy - 8.5, info["fix_label"].lower(),
            fontsize=5.8, color=MUTED, va="center")

    # arrows between the steps
    for i in range(4):
        xa = xs[i] + widths[i] + 0.6
        xb = xs[i + 1] - 0.6
        ax.add_patch(FancyArrowPatch((xa, TOP - 30), (xb, TOP - 30),
                                     arrowstyle="-|>", mutation_scale=6, lw=0.8,
                                     color=MUTED, zorder=5))
    fig.savefig(OUT)
    print("written", OUT)


if __name__ == "__main__":
    main()

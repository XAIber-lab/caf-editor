#!/usr/bin/env python3
"""Figure: mean Accuracy (1-4) of the preliminary study, encoding x operation.

    python paper/figures/make_fig_gemini.py      # -> paper/figures/gemini_accuracy.pdf

Source: fewshot_pack/annotations_items.csv (33 items = 11 stimuli x 3 operations, each
graded in both prompting regimes; extracted from the workbook of the preliminary study by
extract_thesis_annotations.py). The script prints every number quoted in
paper/sections/03_design_process.tex, so the prose is written from this output.
"""
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.colors import LinearSegmentedColormap             # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "fewshot_pack", "annotations_items.csv")
OUT = os.path.join(HERE, "gemini_accuracy.pdf")

ENCODINGS = [("bar", "Bar"), ("line", "Line"), ("pie", "Pie"), ("scatter", "Scatter")]
OPERATIONS = [("Generate", "Generate"), ("Color Change", "Edit (color)"), ("Delete", "Delete")]
# Sequential ramp, one hue, light to dark (magnitude: darker = higher Accuracy).
RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
INK, MUTED = "#1f2328", "#5b6470"


def mean(xs):
    return sum(xs) / len(xs)


def main():
    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    cell, by_op, by_enc = defaultdict(list), defaultdict(list), defaultdict(list)
    zero, three, plain, fixed = [], [], [], []
    for r in rows:
        enc = r["image_id"].split("_")[0]
        z, t = float(r["acc_0shot"]), float(r["acc_3shot"])
        cell[(enc, r["operation"])] += [z, t]
        by_op[r["operation"]] += [z, t]
        by_enc[enc] += [z, t]
        zero.append(z); three.append(t)
        plain.append(float(r["acc_avg"])); fixed.append(float(r["acc_avg_with_fix"]))

    print(f"items: {len(rows)} ({len({r['image_id'] for r in rows})} stimuli x 3 operations), "
          f"gradings: {len(zero) + len(three)}")
    for op, _ in OPERATIONS:
        print(f"  {op:13} mean {mean(by_op[op]):.2f}  (n = {len(by_op[op])} gradings)")
    for enc, _ in ENCODINGS:
        print(f"  {enc:13} mean {mean(by_enc[enc]):.2f}  (n = {len(by_enc[enc])} gradings)")
    print(f"  zero-shot {mean(zero):.2f}  three-shot {mean(three):.2f}  (n = {len(zero)} each)")
    gz = [float(r["acc_0shot"]) for r in rows if r["operation"] == "Generate"]
    gt = [float(r["acc_3shot"]) for r in rows if r["operation"] == "Generate"]
    print(f"  Generate: zero-shot {mean(gz):.2f}  three-shot {mean(gt):.2f}")
    up = sum(f > p for p, f in zip(plain, fixed))
    down = sum(f < p for p, f in zip(plain, fixed))
    print(f"  Fix: {mean(plain):.2f} -> {mean(fixed):.2f} ({mean(fixed) - mean(plain):+.2f}), "
          f"{up}/{len(rows)} improved, {down} regressed")

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "font.size": 8, "pdf.fonttype": 42})
    cmap = LinearSegmentedColormap.from_list("seq_blue", RAMP)
    grid = [[mean(cell[(e, o)]) for o, _ in OPERATIONS] for e, _ in ENCODINGS]
    fig, ax = plt.subplots(figsize=(3.3, 1.75))
    im = ax.imshow(grid, cmap=cmap, vmin=1, vmax=4, aspect="auto")
    ax.set_xticks(range(len(OPERATIONS)), [lbl for _, lbl in OPERATIONS])
    ax.set_yticks(range(len(ENCODINGS)), [lbl for _, lbl in ENCODINGS])
    ax.tick_params(length=0, colors=INK)
    ax.xaxis.tick_top()
    for i, (e, _) in enumerate(ENCODINGS):
        for j, (o, _) in enumerate(OPERATIONS):
            v = grid[i][j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                    color="white" if v >= 2.3 else INK, fontsize=8.5)
            print(f"  cell {e:8} x {o:13} {v:.2f}  (n = {len(cell[(e, o)])} gradings)")
    # 2 pt white gaps between cells, no frame
    ax.set_xticks([x - 0.5 for x in range(1, len(OPERATIONS))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(ENCODINGS))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03, ticks=[1, 2, 3, 4])
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, colors=MUTED, labelsize=7)
    cb.set_label("mean Accuracy (1 to 4)", color=MUTED, fontsize=7)
    fig.savefig(OUT, bbox_inches="tight", pad_inches=0.02)
    print(f"written {OUT}")


if __name__ == "__main__":
    main()

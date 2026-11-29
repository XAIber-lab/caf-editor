#!/usr/bin/env python3
"""Figure: what a second instrument says about the arms, cell by cell.

    python paper/figures/make_fig_coppie.py \
        --jsonl analisi/giudice_coppie/caf_v2_EDIT.jsonl \
        --jsonl analisi/giudice_coppie/caf_v2_GENERATE.jsonl \
        --jsonl analisi/giudice_coppie/caf_delete_DELETE.jsonl \
        --out paper/figures/coppie.pdf

Each cell shows the share of decided pairs the CAF arm wins against the bare
request, on a diverging scale centred on 0.5, which is the value where the two
arms are indistinguishable. Bold prints the cells whose 95% Wilson interval
excludes 0.5. The count of ties is printed under each cell, because an
instrument that abstains a lot says less than its share suggests.

The instrument is the pairwise judge of `giudice_coppie.py`: two orders per
pair, a tie whenever the two orders disagree. Its agreement with the designers'
own ordering is measured in `valida_coppie.py` and reported in the paper, so
this figure is read against that number and not as ground truth.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                     # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENCODINGS = [("bar", "Bar"), ("line", "Line"), ("pie", "Pie"), ("scatter", "Scatter")]
OPERATIONS = [("GENERATE", "Gen."), ("EDIT", "Edit"), ("DELETE", "Del.")]
DIV = ["#8c3a2b", "#c0714f", "#e3b392", "#f4f1ec", "#a9c9b4", "#5f9c7a", "#2c6b4f"]
INK, MUTED = "#1f2328", "#5b6470"
CLIP = 0.30


def wilson(k, n):
    if not n:
        return (0.0, 1.0)
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def unisci(v_ab, v_ba):
    if v_ab == "SECOND" and v_ba == "THIRD":
        return "A"
    if v_ab == "THIRD" and v_ba == "SECOND":
        return "B"
    return "PARI"


def leggi(paths):
    per_coppia = defaultdict(dict)
    meta = {}
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            for riga in fh:
                try:
                    d = json.loads(riga)
                except Exception:                                   # noqa: BLE001
                    continue
                per_coppia[d["pair_id"]][d["ordine"]] = d
                meta[d["pair_id"]] = d
    cells = defaultdict(lambda: {"a": 0, "b": 0, "pari": 0})
    for pid, ordini in per_coppia.items():
        if len(ordini) < 2:
            continue
        d = meta[pid]
        k = (d["chart_type"], d["category"])
        v = unisci(ordini["AB"]["verdetto"], ordini["BA"]["verdetto"])
        cells[k]["a" if v == "A" else "b" if v == "B" else "pari"] += 1
    return cells


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jsonl", action="append", required=True)
    ap.add_argument("--out", default=os.path.join(HERE, "coppie.pdf"))
    a = ap.parse_args()

    cells = leggi([os.path.join(ROOT, p) if not os.path.isabs(p) else p
                   for p in a.jsonl])
    cmap = LinearSegmentedColormap.from_list("div", DIV)
    norm = TwoSlopeNorm(vmin=0.5 - CLIP, vcenter=0.5, vmax=0.5 + CLIP)

    grid = [[float("nan")] * len(ENCODINGS) for _ in OPERATIONS]
    testi = [[""] * len(ENCODINGS) for _ in OPERATIONS]
    grasso = [[False] * len(ENCODINGS) for _ in OPERATIONS]
    for i, (op, _) in enumerate(OPERATIONS):
        for j, (enc, _) in enumerate(ENCODINGS):
            c = cells.get((enc, op))
            if not c:
                continue
            dec = c["a"] + c["b"]
            if not dec:
                continue
            q = c["b"] / dec
            lo, hi = wilson(c["b"], dec)
            grid[i][j] = min(max(q, 0.5 - CLIP), 0.5 + CLIP)
            testi[i][j] = f"{q:.2f}\n{c['pari']} tie"
            grasso[i][j] = lo > 0.5 or hi < 0.5
            print(f"{enc:<8}{op:<10} CAF {c['b']:>4}  bare {c['a']:>4}  "
                  f"tie {c['pari']:>3}  share {q:.3f} [{lo:.3f}, {hi:.3f}]"
                  + ("  excludes 0.5" if grasso[i][j] else ""))

    fig, ax = plt.subplots(figsize=(3.4, 2.0))
    im = ax.imshow(grid, cmap=cmap, norm=norm, aspect="auto")
    ax.set_xticks(range(len(ENCODINGS)), [l for _, l in ENCODINGS], fontsize=7)
    ax.set_yticks(range(len(OPERATIONS)), [l for _, l in OPERATIONS], fontsize=7)
    ax.tick_params(length=0, colors=MUTED)
    for i in range(len(OPERATIONS)):
        for j in range(len(ENCODINGS)):
            if not testi[i][j]:
                continue
            ax.text(j, i, testi[i][j], ha="center", va="center", fontsize=6,
                    color=INK, linespacing=1.15,
                    fontweight="bold" if grasso[i][j] else "normal")
    ax.set_xticks([x - 0.5 for x in range(1, len(ENCODINGS))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(OPERATIONS))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03, extend="both",
                      ticks=[0.5 - CLIP, 0.5, 0.5 + CLIP])
    cb.set_label("share won by CAF", color=MUTED, fontsize=6)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, colors=MUTED, labelsize=6)
    fig.savefig(a.out, bbox_inches="tight", pad_inches=0.02)
    print(f"written {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Figure: the CAF arm against the bare request on the zero-shot corpus, cell by cell.

    python paper/figures/make_fig_ablation_heatmap.py
        -> paper/figures/caf_heatmap.pdf

Three panels on the twelve zero-shot design cells, four encodings by three operations:
the bare request, the same request with the Control clauses and CAP-005, and the paired
difference between them. The first two panels share the ramp and the limits of
gemini_accuracy.pdf, which carries the same quantity on the preliminary study, so the
three figures of the paper read on one scale.

Source: analisi/ablation_corpus/per_cella.csv, written by analisi_corpus_caf.py from the
verdicts of the two arms. Both arms are judged by the same configuration on the same
BEFORE images and the same requests, and every cell holds about 1,758 pairs matched by
identifier, so a cell difference is a difference in the generated image.

The difference panel is drawn on a symmetric scale clipped at 0.25 with open ends, and
every cell prints its own value, so the one cell outside that range keeps its number.
Bold marks the cells whose 95% interval excludes zero. The script prints every number
quoted in paper/sections/06_evaluation.tex.
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "analisi", "ablation_corpus_corretto", "per_cella.csv")
OUT = os.path.join(HERE, "caf_heatmap.pdf")

ENCODINGS = [("bar", "Bar"), ("line", "Line"), ("pie", "Pie"), ("scatter", "Scatter")]
OPERATIONS = [("GENERATE", "Gen."), ("EDIT", "Edit"), ("DELETE", "Del.")]
RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
DIV = ["#8c3a2b", "#c0714f", "#e3b392", "#f4f1ec", "#a9c9b4", "#5f9c7a", "#2c6b4f"]
INK, MUTED = "#1f2328", "#5b6470"
CLIP = 0.25


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC,
                    help="per_cella.csv di analisi_corpus_caf.py; il braccio col "
                         "costruttore corretto sta sotto analisi/ablation_corpus_v2/")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.src, encoding="utf-8")))
    cell = {(r["chart_type"], r["category"]): r for r in rows}
    if len(cell) != 12:
        raise SystemExit(f"attese 12 celle, trovate {len(cell)}")

    n_tot = sum(int(r["n"]) for r in rows)
    base = sum(float(r["acc_baseline"]) * int(r["n"]) for r in rows) / n_tot
    caf = sum(float(r["acc_caf"]) * int(r["n"]) for r in rows) / n_tot
    su = [r for r in rows if float(r["diff"]) > float(r["ic95"])]
    giu = [r for r in rows if -float(r["diff"]) > float(r["ic95"])]
    print(f"coppie appaiate: {n_tot}, celle 12")
    print(f"nuda {base:.3f}  CAF {caf:.3f}  differenza media per coppia {caf - base:+.3f}")
    print(f"celle con intervallo sopra lo zero: {len(su)}, sotto: {len(giu)}, "
          f"compatibili: {12 - len(su) - len(giu)}")
    for r in sorted(rows, key=lambda x: -float(x["diff"])):
        segno = "esclude lo zero" if abs(float(r["diff"])) > float(r["ic95"]) else ""
        print(f"  {r['category']:9s} x {r['chart_type']:8s} n={r['n']:>5s}  "
              f"{float(r['acc_baseline']):.3f} -> {float(r['acc_caf']):.3f}  "
              f"{float(r['diff']):+.3f} +/- {float(r['ic95']):.3f}  "
              f"esec {float(r['esec_diff_pp']):+.2f} pp  {segno}")

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "font.size": 8, "pdf.fonttype": 42})
    seq = LinearSegmentedColormap.from_list("seq_blue", RAMP)
    div = LinearSegmentedColormap.from_list("div_bg", DIV)

    # The bare panel is panel (b) of corpus_accuracy.pdf, cell for cell: drawing it twice
    # would spend a column of the page on a repetition. Panel (c) is the share of pairs
    # the judge marks as executed, CAF minus bare, in percentage points.
    CLIP_E = 10.0
    griglie = [
        [[float(cell[(e, o)]["acc_caf"]) for o, _ in OPERATIONS] for e, _ in ENCODINGS],
        [[float(cell[(e, o)]["diff"]) for o, _ in OPERATIONS] for e, _ in ENCODINGS],
        [[float(cell[(e, o)]["esec_diff_pp"]) for o, _ in OPERATIONS] for e, _ in ENCODINGS],
    ]
    ic = [None,
          [[float(cell[(e, o)]["ic95"]) for o, _ in OPERATIONS] for e, _ in ENCODINGS],
          [[float(cell[(e, o)]["esec_ic95_pp"]) for o, _ in OPERATIONS] for e, _ in ENCODINGS]]
    titoli = ["(a) Accuracy, CAF", "(b) Δ Accuracy", "(c) Δ Executed, pp"]
    for r in rows:
        if abs(float(r["esec_diff_pp"])) > float(r["esec_ic95_pp"]):
            print(f"  esecuzione esclude lo zero: {r['category']} x {r['chart_type']} "
                  f"{float(r['esec_diff_pp']):+.2f} +/- {float(r['esec_ic95_pp']):.2f} pp")

    fig, axes = plt.subplots(1, 3, figsize=(3.36, 1.42),
                             gridspec_kw={"wspace": 0.08})
    for k, (ax, grid, titolo) in enumerate(zip(axes, griglie, titoli)):
        if k == 0:
            ax.imshow(grid, cmap=seq, vmin=1, vmax=4, aspect="auto")
        elif k == 1:
            ax.imshow(grid, cmap=div, norm=TwoSlopeNorm(vmin=-CLIP, vcenter=0.0, vmax=CLIP),
                      aspect="auto")
        else:
            ax.imshow(grid, cmap=div, norm=TwoSlopeNorm(vmin=-CLIP_E, vcenter=0.0,
                                                         vmax=CLIP_E), aspect="auto")
        ax.set_title(titolo, color=INK, fontsize=6.6, pad=11)
        ax.set_xticks(range(len(OPERATIONS)), [lbl for _, lbl in OPERATIONS])
        ax.set_yticks(range(len(ENCODINGS)),
                      [lbl for _, lbl in ENCODINGS] if k == 0 else [""] * len(ENCODINGS))
        ax.tick_params(length=0, colors=INK, labelsize=6.3, pad=1.5)
        ax.xaxis.tick_top()
        ax.xaxis.set_label_position("top")
        for i, (e, _) in enumerate(ENCODINGS):
            for j, (o, _) in enumerate(OPERATIONS):
                v = grid[i][j]
                if k == 0:
                    testo, scuro, peso = f"{v:.2f}", v >= 2.3, "normal"
                elif k == 1:
                    testo = f"{v:+.2f}"
                    scuro = abs(v) >= 0.17
                    peso = "bold" if abs(v) > ic[1][i][j] else "normal"
                else:
                    testo = f"{v:+.1f}"
                    scuro = abs(v) >= 6.5
                    peso = "bold" if abs(v) > ic[2][i][j] else "normal"
                ax.text(j, i, testo, ha="center", va="center", fontweight=peso,
                        color="white" if scuro else INK, fontsize=6.3)
        ax.set_xticks([x - 0.5 for x in range(1, len(OPERATIONS))], minor=True)
        ax.set_yticks([y - 0.5 for y in range(1, len(ENCODINGS))], minor=True)
        ax.grid(which="minor", color="white", linewidth=1.6)
        ax.tick_params(which="minor", length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)

    fig.savefig(a.out, bbox_inches="tight", pad_inches=0.02)
    print(f"written {a.out}  <- {a.src}")


if __name__ == "__main__":
    main()

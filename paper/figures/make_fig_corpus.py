#!/usr/bin/env python3
"""Figure: mean Accuracy of gpt-image-1.5 over the analysis corpus, by design cell.

    python paper/figures/make_fig_corpus.py      # -> paper/figures/corpus_accuracy.pdf

Source: the judge verdicts of the two sequential production runs, 42,190 pairs in all.
Twenty-four cells, four encodings by three operations by two prompting regimes. The
companion of gemini_accuracy.pdf, which carries the same quantity graded by a person on
the preliminary study, so the two read on the same scale and the same ramp.

The scores are the judge's. Section 6.1 reports how far they sit from the human
consensus, and the figure is read for the ordering of the cells rather than for the
value in any one of them. The script prints every number the prose quotes.
"""
import argparse
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.colors import LinearSegmentedColormap             # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "corpus_accuracy.pdf")
DEFAULT = [os.path.join(ROOT, "bulk_runs", "bulk_seq_000200", "_eval_v3", "eval_report.csv"),
           os.path.join(ROOT, "bulk_runs", "bulk_seq_001200", "_eval_v3", "eval_report.csv")]
N_ANALISI = 42190

ENCODINGS = [("bar", "Bar"), ("line", "Line"), ("pie", "Pie"), ("scatter", "Scatter")]
OPERATIONS = [("GENERATE", "Generate"), ("EDIT", "Edit (color)"), ("DELETE", "Delete")]
REGIMES = [("zero", "Zero-shot"), ("three", "Three-shot")]
RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
INK, MUTED = "#1f2328", "#5b6470"


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def leggi(paths):
    rows = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    r["acc"] = float(r["accuracy"])
                except (TypeError, ValueError):
                    continue
                r["cat"] = (r.get("category") or "").strip().upper()
                r["enc"] = (r.get("chart_type") or "").strip().lower()
                m = (r.get("method") or "").strip().lower()
                r["reg"] = "three" if "three" in m or m in {"3", "3shot"} else "zero"
                rows.append(r)
    return rows


def pannello_preliminare():
    """The preliminary study on the same grid, or None when its CSV is absent.

    Source: fewshot_pack/annotations_items.csv, the same file make_fig_gemini.py reads,
    with the two prompting regimes pooled as in that figure.
    """
    src = os.path.join(ROOT, "fewshot_pack", "annotations_items.csv")
    if not os.path.exists(src):
        return None
    mappa = {"Generate": "GENERATE", "Color Change": "EDIT", "Delete": "DELETE"}
    cella = defaultdict(list)
    with open(src, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            enc = r["image_id"].split("_")[0]
            op = mappa.get(r["operation"])
            if op:
                cella[(enc, op)] += [float(r["acc_0shot"]), float(r["acc_3shot"])]
    if len(cella) != 12:
        return None
    return [[mean(cella[(e, o)]) for o, _ in OPERATIONS] for e, _ in ENCODINGS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="append", default=[], help="eval_report.csv, ripetibile")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    paths = a.report or DEFAULT

    rows = leggi(paths)
    print(f"verdetti letti: {len(rows)} da {len(paths)} report")
    manca = N_ANALISI - len(rows)
    if manca == 7:
        print("7 coppie senza verdetto: sono quelle che il judge non chiude, "
              "gia' censite al labeling del 23 novembre.")
    elif manca:
        print(f"ATTENZIONE: il set di analisi e' {N_ANALISI} e qui ce ne sono {len(rows)}. "
              "Il charter lo fissa: controlla i report prima di citare questi numeri.")

    cell = defaultdict(list)
    by_op, by_enc, by_reg = defaultdict(list), defaultdict(list), defaultdict(list)
    esec, route = defaultdict(list), defaultdict(int)
    for r in rows:
        cell[(r["enc"], r["cat"], r["reg"])].append(r["acc"])
        by_op[r["cat"]].append(r["acc"])
        by_enc[r["enc"]].append(r["acc"])
        by_reg[r["reg"]].append(r["acc"])
        ex = str(r.get("executed", "")).strip().lower()
        esec[r["cat"]].append(1.0 if ex in {"true", "1", "yes", "si"} else 0.0)
        route[(r.get("route") or "").strip()] += 1

    print(f"media generale {mean([r['acc'] for r in rows]):.3f}")
    for op, lbl in OPERATIONS:
        print(f"  {lbl:13} acc {mean(by_op[op]):.3f}  esecuzione {100 * mean(esec[op]):.1f}%  "
              f"(n = {len(by_op[op])})")
    for enc, lbl in ENCODINGS:
        print(f"  {lbl:13} acc {mean(by_enc[enc]):.3f}  (n = {len(by_enc[enc])})")
    for reg, lbl in REGIMES:
        print(f"  {lbl:13} acc {mean(by_reg[reg]):.3f}  (n = {len(by_reg[reg])})")
    tot = sum(route.values())
    for k in sorted(route, key=lambda x: -route[x]):
        print(f"  route {k:16} {route[k]:6d}  {100 * route[k] / tot:.1f}%")

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "font.size": 8, "pdf.fonttype": 42})
    cmap = LinearSegmentedColormap.from_list("seq_blue", RAMP)
    # Panel (a) is the preliminary study, graded by hand, on the same quantity and the
    # same ramp: the three panels carry two models and the two regimes in one picture.
    prelim = pannello_preliminare()
    pannelli = ([("prelim", "(a) Gemini 2.0 Flash, by hand")] if prelim else []) \
        + [(reg, f"({chr(98 + k)}) gpt-image-1.5, {lbl}")
           for k, (reg, lbl) in enumerate(REGIMES)]
    fig, axes = plt.subplots(1, len(pannelli), figsize=(7.0, 1.95),
                             constrained_layout=False)
    im = None
    for k, (reg, reg_lbl) in enumerate(pannelli):
        ax = axes[k]
        grid = prelim if reg == "prelim" else \
            [[mean(cell[(e, o, reg)]) for o, _ in OPERATIONS] for e, _ in ENCODINGS]
        im = ax.imshow(grid, cmap=cmap, vmin=1, vmax=4, aspect="auto")
        ax.set_xticks(range(len(OPERATIONS)), [lbl for _, lbl in OPERATIONS])
        ax.set_yticks(range(len(ENCODINGS)),
                      [lbl for _, lbl in ENCODINGS] if k == 0 else [""] * len(ENCODINGS))
        ax.tick_params(length=0, colors=INK)
        ax.xaxis.tick_top()
        ax.set_xlabel(reg_lbl, color=MUTED, fontsize=8, labelpad=4)
        for i, (e, _) in enumerate(ENCODINGS):
            for j, (o, _) in enumerate(OPERATIONS):
                v = grid[i][j]
                ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                        color="white" if v >= 2.3 else INK, fontsize=8)
                n = "" if reg == "prelim" else f"  (n = {len(cell[(e, o, reg)])})"
                print(f"  cella {reg:6} {e:8} x {o:9} {v:.3f}{n}")
        ax.set_xticks([x - 0.5 for x in range(1, len(OPERATIONS))], minor=True)
        ax.set_yticks([y - 0.5 for y in range(1, len(ENCODINGS))], minor=True)
        ax.grid(which="minor", color="white", linewidth=2)
        ax.tick_params(which="minor", length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    cb = fig.colorbar(im, ax=axes, fraction=0.03, pad=0.02, ticks=[1, 2, 3, 4])
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, colors=MUTED, labelsize=7)
    cb.set_label("mean Accuracy (1 to 4)", color=MUTED, fontsize=7)
    fig.savefig(a.out, bbox_inches="tight", pad_inches=0.02)
    print(f"written {a.out}")


if __name__ == "__main__":
    main()

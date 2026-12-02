#!/usr/bin/env python3
"""Figure: CAF against the bare request, family by family and cell by cell.

    python analisi_famiglie_caf.py                       # writes the two CSVs
    python paper/figures/make_fig_caf_families.py        # -> paper/figures/caf_families.pdf

Rows are the judge's verdict on execution and the eight error families of the taxonomy;
columns are the twelve zero-shot cells grouped by operation, each group followed by its
pooled column. A family cell holds the share of pairs flagged with that family on the
bare output minus the share on the CAF output, in percentage points, so green means
fewer defects with the clauses. The execution row holds CAF minus bare, so green means
more requests executed. Bold marks the cells whose Benjamini-Hochberg q is below 0.05
over the tests of the same table, execution included; a dot marks a family that both
arms flag on fewer than 2% of the pairs of that cell. Operations absent from the input
are drawn empty.

Sources: famiglie_per_cella.csv and famiglie_per_operazione.csv from
analisi_famiglie_caf.py (execution is the row UNEXEC, the judge's own verdict).
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DIR = os.path.join(ROOT, "analisi", "ablation_corpus_corretto")
OUT = os.path.join(HERE, "caf_families.pdf")

FAMIGLIE = ("NOACT", "OVERGEN", "UNREQ", "COLOR", "LAYOUT", "LGND", "TEXT", "QUALITY")
OPERAZIONI = (("GENERATE", "Generate"), ("EDIT", "Edit (color)"), ("DELETE", "Delete"))
ENCODING = (("bar", "Bar"), ("line", "Line"), ("pie", "Pie"), ("scatter", "Scat."))
FAM_COLOR = {"NOACT": "#2A78D6", "OVERGEN": "#EB6834", "UNREQ": "#1BAF7A",
             "COLOR": "#EDA100", "LAYOUT": "#E87BA4", "LGND": "#008300",
             "TEXT": "#6250D6", "QUALITY": "#E34948"}
DIV = ["#8c3a2b", "#c0714f", "#e3b392", "#f4f1ec", "#a9c9b4", "#5f9c7a", "#2c6b4f"]
INK, MUTED, EMPTY = "#1f2328", "#5b6470", "#e6e6e6"
CLIP = 10.0


def leggi(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=DIR)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--ancora", default=None,
                    help="cartella con i CSV di GENERATE col bersaglio di ancoraggio "
                         "(analisi/ablation_generate_ancora): aggiunge un gruppo di colonne")
    a = ap.parse_args()
    cella = {(r["category"], r["chart_type"], r["family"]): r
             for r in leggi(os.path.join(a.dir, "famiglie_per_cella.csv"))}
    oper = {(r["category"], r["family"]): r
            for r in leggi(os.path.join(a.dir, "famiglie_per_operazione.csv"))}
    gruppi = list(OPERAZIONI)
    if a.ancora:
        for r in leggi(os.path.join(a.ancora, "famiglie_per_cella.csv")):
            if r["category"] == "GENERATE":
                cella[("GENERATE_A", r["chart_type"], r["family"])] = r
        for r in leggi(os.path.join(a.ancora, "famiglie_per_operazione.csv")):
            if r["category"] == "GENERATE":
                oper[("GENERATE_A", r["family"])] = r
        gruppi = [OPERAZIONI[0], ("GENERATE_A", "Generate, anchor")] + list(OPERAZIONI[1:])
        gruppi[0] = ("GENERATE", "Generate, no target")
    ops = tuple(o for o, _ in gruppi if any(k[0] == o for k in cella))

    colonne = []
    for o, _ in gruppi:
        for e, _ in ENCODING:
            colonne.append((o, e))
        colonne.append((o, "ALL"))
    righe_fig = ["EXEC"] + list(FAMIGLIE)

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "font.size": 7, "pdf.fonttype": 42})
    div = LinearSegmentedColormap.from_list("div_bg", DIV)
    norm = TwoSlopeNorm(vmin=-CLIP, vcenter=0.0, vmax=CLIP)
    fig, ax = plt.subplots(figsize=(7.0 if len(gruppi) == 3 else 7.0, 2.35 if len(gruppi) == 3 else 2.2))
    ax.set_xlim(-0.5, len(colonne) - 0.5)
    ax.set_ylim(len(righe_fig) - 0.5, -0.5)

    for i, fam in enumerate(righe_fig):
        for j, (o, e) in enumerate(colonne):
            if o not in ops:
                ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=EMPTY, lw=0))
                continue
            chiave = "UNEXEC" if fam == "EXEC" else fam
            r = oper[(o, chiave)] if e == "ALL" else cella[(o, e, chiave)]
            v = -float(r["diff_pp"])
            forte = r["esito"] in ("improves", "worsens")
            rara = r["esito"] == "rare"
            colore = div(norm(max(-CLIP, min(CLIP, v))))
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=colore, lw=0))
            testo = "·" if rara else f"{v:+.1f}"
            scuro = abs(v) >= 6.5 and not rara
            ax.text(j, i, testo, ha="center", va="center", fontsize=5.8,
                    fontweight="bold" if forte else "normal",
                    color="white" if scuro else (MUTED if rara else INK))

    for j in range(len(colonne) + 1):
        lw = 2.2 if j % 5 == 0 else (1.0 if (j - 4) % 5 == 0 else 0.8)
        ax.axvline(j - 0.5, color="white", lw=lw)
    for i in range(len(righe_fig) + 1):
        ax.axhline(i - 0.5, color="white", lw=2.2 if i == 1 else 0.8)

    ax.set_xticks(range(len(colonne)),
                  [("All" if e == "ALL" else dict(ENCODING)[e]) for _, e in colonne])
    ax.xaxis.tick_top()
    ax.tick_params(length=0, colors=INK, labelsize=6.2, pad=1.5)
    for j, (o, e) in enumerate(colonne):
        if e == "ALL":
            ax.get_xticklabels()[j].set_fontweight("bold")
    for k, (o, lbl) in enumerate(gruppi):
        ax.text(5 * k + 2, -1.35, lbl, ha="center", va="bottom", fontsize=6.8, color=INK)
    ax.set_yticks([])
    ax.text(-0.62, 0, "Executed", ha="right", va="center", fontsize=6.4, color=INK)
    for i, fam in enumerate(FAMIGLIE, start=1):
        ax.add_patch(plt.Rectangle((-0.9, i - 0.16), 0.2, 0.32, color=FAM_COLOR[fam],
                                   lw=0, clip_on=False))
        ax.text(-0.98, i, fam, ha="right", va="center", fontsize=5.8, color=INK,
                fontfamily="sans-serif")
    for sp in ax.spines.values():
        sp.set_visible(False)

    fig.savefig(a.out, bbox_inches="tight", pad_inches=0.02)
    png = os.path.splitext(a.out)[0] + ".png"
    fig.savefig(png, bbox_inches="tight", pad_inches=0.02, dpi=200)
    print(f"written {a.out} and {png}  <- {a.dir} (operazioni {', '.join(ops)})")


if __name__ == "__main__":
    main()

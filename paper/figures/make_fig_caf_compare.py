#!/usr/bin/env python3
"""Figure 6: without and with CAF, side by side, by error and intervention.

    python analisi_famiglie_caf.py
    python analisi_famiglie_caf.py --dir analisi/ablation_corpus --solo GENERATE \
        --out analisi/ablation_generate_ancora
    python paper/figures/make_fig_caf_compare.py      # -> paper/figures/caf_compare.pdf

The form of the before/after heatmaps in the thesis that introduced CAF (Sec. 7.3.4),
on the corpus: (a) the bare request, (b) the same request with the Control clauses and
CAP-005, (c) the generation cells with an existing element as anchor of the target rule.
The three panels share one sequential scale, the share of pairs that carry the defect,
so the reader compares a cell across panels. Each row is an error paired with the
Control interventions mapped to it in Table 1; the first row is the share of requests
the judge marks as not executed, paired with the execution mandate CAP-005.

In (b) and (c) a green frame marks a defect that falls with the clauses and a black
frame one that rises, when the change holds after the Benjamini-Hochberg correction of
analisi_famiglie_caf.py (q < 0.05, corrected within each arm). Values are percentages,
rounded to the unit; the text of the paper quotes them to one decimal from the CSV.
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CORR = os.path.join(ROOT, "analisi", "ablation_corpus_corretto")
ANCORA = os.path.join(ROOT, "analisi", "ablation_generate_ancora")
OUT = os.path.join(HERE, "caf_compare.pdf")

RIGHE = [("UNEXEC", "Not executed", "CAP-005"),
         ("NOACT", "NOACT", "CAP-005"),
         ("OVERGEN", "OVERGEN", "SPC-004"),
         ("UNREQ", "UNREQ", "SPC-001/2/3, CAP-001"),
         ("COLOR", "COLOR", "CNA-001, CNA-002"),
         ("LAYOUT", "LAYOUT", "SPC-003, CAP-002"),
         ("LGND", "LGND", "CAP-004"),
         ("TEXT", "TEXT", "CAP-003"),
         ("QUALITY", "QUALITY", "CNA-002, QOT-001")]
OPERAZIONI = (("GENERATE", "Generate"), ("EDIT", "Edit (color)"), ("DELETE", "Delete"))
ENCODING = (("bar", "Bar"), ("line", "Line"), ("pie", "Pie"), ("scatter", "Scat."))
FAM_COLOR = {"NOACT": "#2A78D6", "OVERGEN": "#EB6834", "UNREQ": "#1BAF7A",
             "COLOR": "#EDA100", "LAYOUT": "#E87BA4", "LGND": "#008300",
             "TEXT": "#6250D6", "QUALITY": "#E34948"}
SEQ = ["#f7f2ed", "#f0dccd", "#e6c0a6", "#d99d7c", "#c97b58", "#ad5a3d", "#8c3a2b"]
GOOD, BAD = "#1f7a52", "#111111"
INK, MUTED = "#1f2328", "#5b6470"
VMAX = 90.0


def leggi(cartella):
    return {(r["category"], r["chart_type"], r["family"]): r for r in
            csv.DictReader(open(os.path.join(cartella, "famiglie_per_cella.csv"),
                                encoding="utf-8"))}


def pannello(ax, dati, colonne, chiave, segna, titolo, gruppi):
    seq = LinearSegmentedColormap.from_list("seq_brown", SEQ)
    for i, (fam, _, _) in enumerate(RIGHE):
        for j, (o, e) in enumerate(colonne):
            r = dati[(o, e, fam)]
            v = float(r[chiave])
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, lw=0,
                                       color=seq(min(v, VMAX) / VMAX)))
            forte = segna and r["esito"] in ("improves", "worsens")
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=5.9,
                    fontweight="bold" if forte else "normal",
                    color="white" if v >= 48 else INK)
            if forte:
                ax.add_patch(plt.Rectangle((j - 0.44, i - 0.42), 0.88, 0.84, fill=False,
                                           lw=1.3, ec=GOOD if r["esito"] == "improves" else BAD))
    ax.set_xlim(-0.5, len(colonne) - 0.5)
    ax.set_ylim(len(RIGHE) - 0.5, -0.5)
    for j in range(len(colonne) + 1):
        ax.axvline(j - 0.5, color="white", lw=1.8 if j % 4 == 0 else 0.6)
    for i in range(len(RIGHE) + 1):
        ax.axhline(i - 0.5, color="white", lw=1.8 if i == 1 else 0.6)
    ax.set_xticks(range(len(colonne)), [dict(ENCODING)[e] for _, e in colonne])
    ax.xaxis.tick_top()
    ax.tick_params(length=0, colors=INK, labelsize=5.4, pad=1.2)
    ax.set_yticks([])
    for k, lbl in enumerate(gruppi):
        ax.text(4 * k + 1.5, -1.25, lbl, ha="center", va="bottom", fontsize=6.0, color=INK)
    ax.text((len(colonne) - 1) / 2, -2.05, titolo, ha="center", va="bottom",
            fontsize=6.8, color=INK, fontweight="bold")
    for sp in ax.spines.values():
        sp.set_visible(False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corretto", default=CORR)
    ap.add_argument("--ancora", default=ANCORA)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    corr = leggi(a.corretto)
    anc = leggi(a.ancora)

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "font.size": 6, "pdf.fonttype": 42})
    colonne = [(o, e) for o, _ in OPERAZIONI for e, _ in ENCODING]
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.05),
                             gridspec_kw={"width_ratios": [12, 12, 4], "wspace": 0.04})
    pannello(axes[0], corr, colonne, "bare_pct", False, "(a) Without CAF",
             [lbl for _, lbl in OPERAZIONI])
    pannello(axes[1], corr, colonne, "caf_pct", True, "(b) With CAF",
             [lbl for _, lbl in OPERAZIONI])
    pannello(axes[2], anc, [("GENERATE", e) for e, _ in ENCODING], "caf_pct", True,
             "(c) With CAF, anchor", ["Generate"])

    ax = axes[0]
    for i, (fam, nome, regole) in enumerate(RIGHE):
        if fam in FAM_COLOR:
            ax.add_patch(plt.Rectangle((-0.95, i - 0.17), 0.3, 0.34, color=FAM_COLOR[fam],
                                       lw=0, clip_on=False))
        ax.text(-1.05, i - 0.02, nome, ha="right", va="bottom", fontsize=5.6, color=INK,
                fontfamily="sans-serif" if fam in FAM_COLOR else "serif")
        ax.text(-1.05, i + 0.02, regole, ha="right", va="top", fontsize=5.0, color=MUTED)

    fig.savefig(a.out, bbox_inches="tight", pad_inches=0.02)
    png = os.path.splitext(a.out)[0] + ".png"
    fig.savefig(png, bbox_inches="tight", pad_inches=0.02, dpi=220)

    print(f"written {a.out} and {png}")
    for nome, dati, ops in (("CAF", corr, [o for o, _ in OPERAZIONI]),
                            ("anchor", anc, ["GENERATE"])):
        esiti = [r["esito"] for k, r in dati.items() if k[0] in ops]
        print(f"  {nome}: " + ", ".join(f"{x} {esiti.count(x)}" for x in
                                         ("improves", "unchanged", "worsens", "rare")))


if __name__ == "__main__":
    main()

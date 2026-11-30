#!/usr/bin/env python3
"""Figure: the error taxonomy, its structure and how people used it.

    python paper/figures/make_fig_taxonomy_tree.py
        -> paper/figures/taxonomy_tree.pdf

Left, the eight families and their 29 subtypes, read from crowd_app/taxonomy.py (the
single source of the instrument, the export and the judge prompt): for each subtype the
grains it admits (whole image, single element, some components), a diamond when it
belongs to the data-integrity index, and a bar with the number of times people coded it.
Right, for each family and operation, the share of human judgments that flagged it.

Human data: the crowd closing of 27 Nov 2026, filtered exactly as the primary agreement
analysis (analisi_agreement.load_crowd: same cutoff, attention-check rule "largo", failed
checks dropped), so the judgments counted here are the ones the paper reports.
Attention-check rows (AFTER identical to BEFORE) are excluded: they carry no edit.

The script prints every number quoted in the paper next to this figure.
"""
import collections
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.patches import Rectangle, FancyBboxPatch          # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from crowd_app import taxonomy as T                                # noqa: E402
from analisi_agreement import load_crowd                           # noqa: E402

CROWD = os.path.join(ROOT, "risultati_crowd", "2026-11-27_chiusura", "export.csv")
CUTOFF = "2026-11-27 22:59:59"
OUT = os.path.join(HERE, "taxonomy_tree.pdf")

# One hue per family, fixed order (validated categorical palette, light mode).
FAM_COLOR = {"NOACT": "#2a78d6", "OVERGEN": "#eb6834", "UNREQ": "#1baf7a",
             "COLOR": "#eda100", "LAYOUT": "#e87ba4", "LGND": "#008300",
             "TEXT": "#6250d6", "QUALITY": "#e34948"}
FAM_NAME = {"NOACT": "No action", "OVERGEN": "Overgeneration",
            "UNREQ": "Unrequested additions", "COLOR": "Color errors",
            "LAYOUT": "Layout and geometry", "LGND": "Legend", "TEXT": "Text",
            "QUALITY": "Image quality"}
SHORT = {
    "NOACT_NMA": "Nothing changed", "NOACT_IGN": "Target left unchanged",
    "OVERGEN_TME": "More marks than asked",
    "UNREQ_NCE": "New chart elements", "UNREQ_NTA": "New text or labels",
    "UNREQ_NDE": "New decorations",
    "COLOR_WHP": "Wrong hue or palette", "COLOR_ICA": "Applied only in part",
    "COLOR_ECE": "Off-target recolored", "COLOR_IND": "Categories indistinct",
    "LAYOUT_SIZ": "Size or proportions", "LAYOUT_TRN": "Shifted or rotated",
    "LAYOUT_CRP": "Cropped at the border", "LAYOUT_OVL": "Elements overlap",
    "LAYOUT_SCH": "Mark shape changed", "LAYOUT_WOB": "Distorted geometry",
    "LAYOUT_VAL": "Plotted values altered", "LAYOUT_MRM": "Data marks missing",
    "LAYOUT_GFR": "Axes or grid removed",
    "LGND_MIS": "Legend missing", "LGND_OUT": "Legend not updated",
    "LGND_ALT": "Legend altered",
    "TEXT_MIS": "Text missing", "TEXT_MOV": "Text moved or detached",
    "TEXT_COR": "Text garbled", "TEXT_VAL": "Text content changed",
    "TEXT_FCH": "Font changed",
    "QUALITY_LOL": "Overall quality loss", "QUALITY_ART": "Local artifacts",
}
SUBGROUP_EN = {c: lbl["en"] for lbl, codes in T.SUBGROUPS["LAYOUT"] for c in codes}
COLUMNS = [["NOACT", "OVERGEN", "UNREQ", "QUALITY"],
           ["COLOR", "LGND", "TEXT"],
           ["LAYOUT"]]
OPS = [("GENERATE", "Gen."), ("EDIT", "Edit"), ("DELETE", "Del.")]
INK, MUTED, RULE = "#1f2328", "#5b6470", "#d0d4d9"
RAMP = ["#f4f6f8", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95"]


def counts():
    gold, info = load_crowd(CROWD, cutoff=CUTOFF, check_rule="largo")
    occ, other = collections.Counter(), collections.Counter()
    for s in gold["subtypes"].fillna(""):
        for t in str(s).split("|"):
            if not t:
                continue
            if t.endswith("_OTHER"):
                other[t.split("_")[0]] += 1
            else:
                occ[t] += 1
    share = {}
    for op, _ in OPS:
        g = gold[gold["category"] == op]
        for f in T.FAMILY_CODES:
            share[(f, op)] = 100.0 * g[f].sum() / len(g)
    return gold, info, occ, other, share


def report(gold, info, occ, other, share):
    tot_c, tot_o = sum(occ.values()), sum(other.values())
    used = [c for c in T.SUBTYPE_CODES if occ[c] > 0]
    print(f"judgments {len(gold)}, raters {gold['token'].nunique()}, "
          f"pairs {gold['pair_id'].nunique()}  (load_crowd info: {info['judgments_used']})")
    print(f"occurrences {tot_c + tot_o}: canonical {tot_c}, Other {tot_o} "
          f"({100 * tot_o / (tot_c + tot_o):.1f}%)")
    print(f"subtypes used {len(used)} of {len(T.SUBTYPE_CODES)}; unused: "
          f"{[c for c in T.SUBTYPE_CODES if occ[c] == 0]}")
    fam_tot = collections.Counter()
    for c, n in occ.items():
        fam_tot[T.SUBTYPE_FAMILY[c]] += n
    print("occurrences per family:", dict(fam_tot.most_common()))
    print("top subtypes:", occ.most_common(8))
    di = sum(occ[c] for c in T.DATA_INTEGRITY)
    print(f"data-integrity occurrences {di} ({100 * di / tot_c:.1f}% of canonical)")
    allj = {f: 100.0 * gold[f].sum() / len(gold) for f in T.FAMILY_CODES}
    print("share of judgments flagging each family, all operations:",
          {f: round(v, 1) for f, v in allj.items()})
    for op, _ in OPS:
        print(f"  {op:8s}", {f: round(share[(f, op)], 1) for f in T.FAMILY_CODES},
              f"n={int((gold['category'] == op).sum())}")


def draw(occ, other, share):
    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "pdf.fonttype": 42})
    W, H = 504.0, 178.0                       # points: full CGF text width
    fig = plt.figure(figsize=(W / 72, H / 72), dpi=72)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    rend = fig.canvas.get_renderer()

    def width(t):
        return t.get_window_extent(renderer=rend).width

    LINE, TOP = 9.4, H - 6.5
    COLW, GAP, X0 = 129.0, 4.0, 0.5
    vmax = max(occ.values())
    BARMAX = 12.5
    X_DIA, X_GR, X_BAR = 89.0, 92.5, 105.0

    def grain_glyph(x, y, code):
        for k, g in enumerate(T.GRAIN_CODES):
            on = g in T.SUBTYPE_GRAINS[code]
            ax.add_patch(Rectangle((x + k * 3.5, y - 1.3), 2.7, 2.7, lw=0.35,
                                   ec=MUTED, fc=MUTED if on else "white"))

    for ci, fams in enumerate(COLUMNS):
        x = X0 + ci * (COLW + GAP)
        y = TOP
        for f in fams:
            col = FAM_COLOR[f]
            ax.add_patch(FancyBboxPatch((x, y - 4.8), COLW, 9.0,
                                        boxstyle="round,pad=0,rounding_size=1.6",
                                        lw=0, fc=col))
            t = ax.text(x + 3, y - 0.3, f, fontsize=7.2, fontweight="bold",
                        color="white", va="center")
            ax.text(x + 3 + width(t) + 3.5, y - 0.3, FAM_NAME[f], fontsize=7.0,
                    color="white", va="center")
            y -= LINE + 1.4
            sub = [s[0] for s in T.FAMILY_BY_CODE[f]["subtypes"]]
            last_group = None
            for code in sub:
                grp = SUBGROUP_EN.get(code)
                if grp and grp != last_group:
                    ax.text(x + 3, y, grp, fontsize=6.4, style="italic", color=MUTED,
                            va="center")
                    y -= LINE - 1.2
                    last_group = grp
                ind = 4.0 if grp else 0.0
                ax.text(x + 3 + ind, y, code.split("_")[1], fontsize=6.4,
                        fontweight="bold", color=INK, va="center")
                lab = ax.text(x + 21.5 + ind, y, SHORT[code], fontsize=6.5, color=INK,
                              va="center")
                room = X_DIA - 3 - (21.5 + ind)
                if width(lab) > room:
                    raise SystemExit(f"label too long for its slot: {code} "
                                     f"({width(lab):.1f} > {room:.1f} pt)")
                if code in T.DATA_INTEGRITY:
                    ax.text(x + X_DIA, y - 0.2, "◆", fontsize=5.0, color=INK,
                            va="center", ha="center", family="DejaVu Sans")
                grain_glyph(x + X_GR, y, code)
                n = occ.get(code, 0)
                L = BARMAX * n / vmax
                if n:
                    ax.add_patch(Rectangle((x + X_BAR, y - 2.1), max(L, 0.6), 4.2, lw=0,
                                           fc=col))
                ax.text(x + X_BAR + L + 1.3, y, str(n), fontsize=6.0,
                        color=INK if n else MUTED, va="center")
                y -= LINE
            y -= 2.4

    # key under the third column
    kx, ky = X0 + 2 * (COLW + GAP) + 3, 33.0
    ax.text(kx, ky, "Grain admitted", fontsize=5.9, color=MUTED, va="center")
    for k, lbl in enumerate(["whole image", "single element", "some components"]):
        yy = ky - 7.2 * (k + 1)
        for j in range(3):
            ax.add_patch(Rectangle((kx + j * 3.5, yy - 1.3), 2.7, 2.7, lw=0.35,
                                   ec=MUTED, fc=MUTED if j == k else "white"))
        ax.text(kx + 13.0, yy, lbl, fontsize=5.9, color=MUTED, va="center")
    ax.text(kx + 68, ky, "◆", fontsize=5.0, color=INK, va="center",
            family="DejaVu Sans")
    ax.text(kx + 73, ky, "data integrity", fontsize=5.9, color=MUTED, va="center")
    ax.add_patch(Rectangle((kx + 68, ky - 9.3), 8, 4.2, lw=0, fc="#9aa3ad"))
    ax.text(kx + 78, ky - 7.2, "times coded", fontsize=5.9, color=MUTED, va="center")
    ax.text(kx + 78, ky - 14.4, "by people", fontsize=5.9, color=MUTED, va="center")

    # right: share of human judgments flagging each family, by operation
    mx = X0 + 3 * (COLW + GAP) + 3
    cw, ch = 18.5, 14.6
    lab_w = 39.0
    ax.text(mx, TOP, "Judgments flagging", fontsize=6.4, fontweight="bold", color=INK,
            va="center")
    ax.text(mx, TOP - 7.4, "the family (%)", fontsize=6.4, fontweight="bold", color=INK,
            va="center")
    yh = TOP - 17.5
    for j, (_, lbl) in enumerate(OPS):
        ax.text(mx + lab_w + j * cw + cw / 2, yh, lbl, fontsize=6.0, color=MUTED,
                ha="center", va="center")
    for i, f in enumerate(T.FAMILY_CODES):
        yy = yh - 5.5 - (i + 0.5) * ch
        ax.add_patch(Rectangle((mx, yy - 2.1), 4.2, 4.2, lw=0, fc=FAM_COLOR[f]))
        ax.text(mx + 6.0, yy, f, fontsize=5.9, fontweight="bold", color=INK,
                va="center")
        for j, (op, _) in enumerate(OPS):
            v = share[(f, op)]
            k = min(len(RAMP) - 1, int(v / 100 * (len(RAMP) - 1) + 0.5)) if v > 0 else 0
            ax.add_patch(Rectangle((mx + lab_w + j * cw + 0.6, yy - ch / 2 + 0.6),
                                   cw - 1.2, ch - 1.2, lw=0, fc=RAMP[k]))
            ax.text(mx + lab_w + j * cw + cw / 2, yy, f"{v:.0f}", fontsize=6.0,
                    color="white" if k >= 4 else INK, ha="center", va="center")
    fig.savefig(OUT)
    print("written", OUT)


def main():
    gold, info, occ, other, share = counts()
    report(gold, info, occ, other, share)
    draw(occ, other, share)


if __name__ == "__main__":
    main()

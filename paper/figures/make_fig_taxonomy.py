#!/usr/bin/env python3
"""Figure: the eight error families, one annotated failure each (BEFORE | AFTER).

    python paper/figures/make_fig_taxonomy.py    # -> paper/figures/taxonomy_examples.pdf

Source: fewshot_pack/fewshot_examples.json, the "BAD" exemplar of each family (outputs of
Gemini 2.0 Flash from the preliminary study, labels from the expert annotations; the
`_provenance` field of each exemplar says who chose it). Family codes, names and order
come from crowd_app/taxonomy.py, the single source of truth of instrument, export and
judge. The script prints what each panel shows, with the request and the annotated
families, so the caption is written from this output and from the rendered figure.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from PIL import Image                                              # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from crowd_app import taxonomy as tx                               # noqa: E402

SRC = os.path.join(ROOT, "fewshot_pack", "fewshot_examples.json")
OUT = os.path.join(HERE, "taxonomy_examples.pdf")
THUMB = (900, 640)                 # box of each image, pixels (20 nov: era 380x270,
                                   # troppo pochi pixel per il testo dentro i chart)
GAP = 24                           # white gap between BEFORE and AFTER
INK, MUTED, RULE = "#1f2328", "#5b6470", "#c9ced6"
US = {"Colour": "Color", "colour": "color"}     # the paper is in US English


def fit(path):
    """The image scaled into the THUMB box on white, aspect ratio preserved."""
    im = Image.open(path).convert("RGB")
    im.thumbnail(THUMB, Image.LANCZOS)
    box = Image.new("RGB", THUMB, "white")
    box.paste(im, ((THUMB[0] - im.width) // 2, (THUMB[1] - im.height) // 2))
    return box


def pair(before, after):
    canvas = Image.new("RGB", (THUMB[0] * 2 + GAP, THUMB[1]), "white")
    canvas.paste(fit(before), (0, 0))
    canvas.paste(fit(after), (THUMB[0] + GAP, 0))
    return canvas


def main():
    examples = json.load(open(SRC, encoding="utf-8"))
    bad = {tx.LEGACY_FAMILY_MAP[e["family"]]: e for e in examples if e["role"] == "BAD"}
    names = {f["code"]: f["name_en"] for f in tx.FAMILIES}

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                         "font.size": 8, "pdf.fonttype": 42})
    fig, axes = plt.subplots(2, 4, figsize=(7.0, 2.10))
    for ax, code in zip(axes.flat, tx.FAMILY_CODES):
        e = bad[code]
        name = names[code]
        for k, v in US.items():
            name = name.replace(k, v)
        ax.imshow(pair(os.path.join(ROOT, e["before"]), os.path.join(ROOT, e["after"])))
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(RULE); s.set_linewidth(0.5)
        ax.set_title(f"{code}  {name}", fontsize=8, color=INK, loc="left", pad=3,
                     fontweight="bold")
        w = THUMB[0] * 2 + GAP
        ax.text(THUMB[0] / 2 / w, -0.03, "before", transform=ax.transAxes, ha="center",
                va="top", fontsize=6.5, color=MUTED)
        ax.text((THUMB[0] * 1.5 + GAP) / w, -0.03, "after", transform=ax.transAxes,
                ha="center", va="top", fontsize=6.5, color=MUTED)
        fams = sorted(tx.LEGACY_FAMILY_MAP[k] for k, v in e["expected"]["families"].items() if v)
        print(f"{code:8} {name}")
        print(f"   request : {e['request'][:110]}")
        print(f"   labels  : Accuracy {e['expected']['accuracy']}, families {', '.join(fams)}")
        print(f"   shows   : {e['expected'].get('rationale', '')[:150]}")
        print(f"   chosen  : {e['_provenance'][:70]}")
    fig.subplots_adjust(left=0.004, right=0.996, top=0.91, bottom=0.075, wspace=0.05, hspace=0.62)
    fig.savefig(OUT, dpi=600)
    print(f"written {OUT} ({os.path.getsize(OUT) // 1024} KB)")


if __name__ == "__main__":
    main()

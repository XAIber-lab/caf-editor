#!/usr/bin/env python3
"""Figure: judge-vs-crowd agreement (judge validation, Sec. 6a).

    python paper/figures/make_fig_agreement.py            # -> paper/figures/agreement.pdf
    python paper/figures/make_fig_agreement.py --src <analysis dir> --out <pdf>

Source: the primary analysis written by `python analisi_chiusura.py` (default
analisi/agreement/primaria/: summary.json, by_family.csv), with the rules frozen in
docs/PIANO_ANALISI_CROWD.md. Two panels:
  (a) Accuracy 1-4: QWK of every judge configuration against the crowd consensus,
      95% bootstrap CI, with the human ceiling (paired leave-one-out) and the 0.70
      adequacy threshold as reference lines; the chosen configuration in bold.
  (b) error families: kappa of the chosen judge and of a single human against the
      same leave-one-out targets; families the plan reports only descriptively
      (fewer than 10 human positives, or flagged constantly by the judge) are hollow.
The script prints every number it draws, so the prose is written from this output.
"""
import argparse
import csv
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.lines import Line2D                               # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "analisi", "agreement", "primaria")
OUT = os.path.join(HERE, "agreement.pdf")

# Categorical slots 1-2 of the validated palette (validate_palette.js, light: all pass).
JUDGE, HUMAN = "#2a78d6", "#eb6834"
INK, MUTED, GRID = "#1f2328", "#5b6470", "#d9dce1"
LABELS = {"box_zero": "Qwen3-VL (local), zero-shot",
          "box_few": "Qwen3-VL (local), few-shot",
          "luna_zero": "gpt-5.6-luna, zero-shot", "luna_few": "gpt-5.6-luna, few-shot",
          "terra_zero": "gpt-5.6-terra, zero-shot", "terra_few": "gpt-5.6-terra, few-shot"}
FAMILY_ORDER = ["NOACT", "OVERGEN", "UNREQ", "COLOR", "LAYOUT", "LGND", "TEXT", "QUALITY"]
QWK_MIN = 0.70


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return math.nan
    return v


def style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=7, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()

    s = json.load(open(os.path.join(a.src, "summary.json"), encoding="utf-8"))
    meta, judges = s["meta"], s["judges"]
    chosen = meta.get("chosen_judge")
    fam = [r for r in csv.DictReader(open(os.path.join(a.src, "by_family.csv"),
                                          encoding="utf-8")) if r["judge"] == chosen]
    fam = sorted(fam, key=lambda r: FAMILY_ORDER.index(r["family"]))

    print(f"{meta['pairs']} pairs (k >= {meta['min_k']}, {meta.get('min_k_rule')}), "
          f"{meta['raters_used']} raters, {meta['judgments_used']} judgments"
          f"{'  [SIMULATED DATA]' if meta.get('simulated') else ''}")
    ceiling = num(judges[0]["loo"]["human_vs_rest_acc"].get("qwk"))
    print(f"human ceiling (LOO QWK): {ceiling:.2f}")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.7),
                                   gridspec_kw={"width_ratios": [1.05, 1]})
    fig.subplots_adjust(left=0.235, right=0.975, top=0.86, bottom=0.27, wspace=0.55)

    # (a) QWK per configuration, best on top.
    rows = sorted(judges, key=lambda r: num(r["accuracy"].get("qwk")))
    for i, r in enumerate(rows):
        q = num(r["accuracy"].get("qwk"))
        lo, hi = (num(v) for v in (r["accuracy"].get("qwk_ci") or [None, None]))
        if math.isfinite(lo):
            ax1.plot([lo, hi], [i, i], color=JUDGE, linewidth=2, solid_capstyle="round")
        ax1.plot(q, i, "o", color=JUDGE, markersize=6, markeredgecolor="white",
                 markeredgewidth=1.2, zorder=3)
        ok = r["adequacy"]["adequate"]
        print(f"  {r['judge']:11} QWK {q:.2f} [{lo:.2f}, {hi:.2f}]  "
              f"degradation {num(r['adequacy']['degradation']):.2f}  "
              f"smd {num(r['adequacy']['smd']):.2f}  "
              f"adequate {'yes' if ok else 'no'}{'  <- chosen' if r['judge'] == chosen else ''}")
    ax1.set_yticks(range(len(rows)))
    ax1.set_yticklabels([LABELS.get(r["judge"], r["judge"]) for r in rows], color=INK)
    for t, r in zip(ax1.get_yticklabels(), rows):
        if r["judge"] == chosen:
            t.set_fontweight("bold")
    ymax = len(rows) - 0.5
    if math.isfinite(ceiling):
        ax1.axvline(ceiling, color=HUMAN, linewidth=1.5)
        ax1.text(ceiling - 0.02, ymax + 0.1, "human ceiling", color=INK, fontsize=6.5,
                 ha="right", va="bottom")
    ax1.axvline(QWK_MIN, color=MUTED, linewidth=1, linestyle=(0, (3, 2)))
    ax1.text(QWK_MIN + 0.02, ymax + 0.1, "adequacy 0.70", color=MUTED, fontsize=6.5,
             ha="left", va="bottom")
    lows = [num((r["accuracy"].get("qwk_ci") or [None])[0]) for r in rows] \
        + [num(r["accuracy"].get("qwk")) for r in rows]
    ax1.set_xlim(min([-0.1] + [v for v in lows if math.isfinite(v)]) - 0.02, 1.05)
    ax1.set_ylim(-0.6, ymax + 0.9)
    ax1.set_xlabel("QWK, Accuracy 1-4 vs crowd consensus", fontsize=7, color=INK)
    ax1.set_title("(a) Judge configurations", fontsize=8, color=INK, loc="left")
    style(ax1)

    # (b) families: chosen judge vs single human, same LOO targets.
    for i, r in enumerate(reversed(fam)):
        kj, kh = num(r["loo_kappa_judge"]), num(r["loo_kappa_human"])
        hollow = r["descriptive_only"] in ("True", "true", "1")
        if math.isfinite(kj) and math.isfinite(kh):
            ax2.plot([kj, kh], [i, i], color=GRID, linewidth=2, zorder=1)
        for v, c in ((kh, HUMAN), (kj, JUDGE)):
            if math.isfinite(v):
                ax2.plot(v, i, "o", markersize=6, zorder=3,
                         color="white" if hollow else c, markeredgecolor=c,
                         markeredgewidth=1.4)
        print(f"  {r['family']:8} kappa judge {kj:.2f}  human {kh:.2f}  "
              f"PABAK {num(r['pabak']):.2f}  human positives {r['human_positives']}"
              f"{'  (descriptive only)' if hollow else ''}")
    ax2.set_yticks(range(len(fam)))
    ax2.set_yticklabels([r["family"] for r in reversed(fam)], color=INK,
                        fontfamily="monospace", fontsize=7)
    ax2.axvline(0, color=MUTED, linewidth=0.8)
    ax2.set_xlim(-0.2, 1.05)
    ax2.set_ylim(-0.6, len(fam) - 0.4)
    ax2.set_xlabel("Cohen's kappa vs leave-one-out consensus", fontsize=7, color=INK)
    ax2.set_title("(b) Error families, chosen judge", fontsize=8, color=INK, loc="left")
    style(ax2)
    handles = [Line2D([], [], marker="o", linestyle="", color=JUDGE, markersize=5,
                      label="judge"),
               Line2D([], [], marker="o", linestyle="", color=HUMAN, markersize=5,
                      label="single human"),
               Line2D([], [], marker="o", linestyle="", color="white",
                      markeredgecolor=MUTED, markersize=5, label="descriptive only")]
    ax2.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=3,
               fontsize=6.5, frameon=False, handletextpad=0.2, columnspacing=1.2)

    fig.savefig(a.out)
    print(f"-> {os.path.relpath(a.out, ROOT)}")


if __name__ == "__main__":
    main()

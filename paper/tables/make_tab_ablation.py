#!/usr/bin/env python3
"""Table: the CAF ablation on the 216 zero-shot gold pairs, read per operation.

    python paper/tables/make_tab_ablation.py
        -> paper/tables/ablation.tex   (tabular body: one block per arm)

Why this form. The previous version of the table split the arms by the presence of the
safeguard clause in the generated request. After the correction of PROTOCOLLO sez. 14
that stratum holds 7 items of 216, so its two columns were noise with the look of a
measurement. The quantity that carries the result is the Accuracy difference paired by
item and read per operation: the clauses gain on GENERATE and lose on EDIT, and the
aggregate is compatible with zero because it averages a gain and a loss.

Arms. baseline is the corpus prompt alone, judged with the configuration of the corpus
(fewshot null, temperature 0, seed 42); control adds the eleven Control clauses; exec
adds CAP-005 to control and differs from it by that clause alone; drift regenerates 36
baseline items with the bare prompt months later. Every arm is judged by the same
configuration, so a difference between arms is a difference in the generated image and
not in the question put to the judge.

Pairing. Items are matched by pair_id and an item enters a comparison only when both
arms carry an Accuracy, which is why the exec comparison stands on 215 items: one judge
error remains in that arm. Half widths are the normal 95% interval over the paired
differences, the same estimator used elsewhere in the project (analisi_fix.intervallo).
The script prints every number it writes.
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from analisi_fix import acc, eseguito, intervallo, leggi  # noqa: E402

OPS = ("GENERATE", "EDIT", "DELETE")
OUTCOME_T = 3.0  # decision 5 of docs/PIANO_ANALISI_CROWD.md, frozen

ARMS = [
    ("baseline", "Baseline (corpus prompt)", "gold_eval_v3_nofewshot/eval_report.csv"),
    ("control", "Control clauses", "analisi/ablation/eval_control/eval_report.csv"),
    ("exec", "Control $+$ CAP-005", "analisi/ablation/eval_exec/eval_report.csv"),
    ("drift", "Drift control", "analisi/ablation/eval_drift/eval_report.csv"),
]


def descrittive(righe):
    """n, execution share, mean Accuracy, share at or above the positive threshold.

    Every share takes as its denominator the items the judge closed, so execution and
    Accuracy are read on the same items: an arm with a judge error carries 215 of 216.
    """
    chiuse = [r for r in righe if acc(r) is not None]
    if not chiuse:
        return (0, float("nan"), float("nan"), float("nan"))
    accs = [acc(r) for r in chiuse]
    ex = 100.0 * sum(1 for r in chiuse if eseguito(r)) / len(chiuse)
    pass_ = 100.0 * sum(1 for a in accs if a >= OUTCOME_T) / len(accs)
    return (len(accs), ex, sum(accs) / len(accs), pass_)


def appaiato(arm, base, ids):
    """Paired Accuracy differences arm minus base over the given pair_ids."""
    out = []
    for pid in ids:
        a, b = acc(arm.get(pid)), acc(base.get(pid))
        if a is not None and b is not None:
            out.append(a - b)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "paper", "tables", "ablation.tex"))
    a = ap.parse_args()

    dati = {}
    for key, _, rel in ARMS:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            sys.exit(f"manca {rel}: la tabella non viene scritta")
        dati[key] = leggi(path)

    # The baseline report also carries the three-shot half of the gold set: the arms
    # define which items are in play.
    ids_arm = set(dati["control"]) | set(dati["exec"])
    base = {k: v for k, v in dati["baseline"].items() if k in ids_arm}
    print(f"baseline letto: {len(dati['baseline'])} coppie, {len(base)} nei bracci")

    per_op = {}
    for key in ("baseline", "control", "exec", "drift"):
        src = base if key == "baseline" else dati[key]
        per_op[(key, "all")] = list(src.values())
        for op in OPS:
            per_op[(key, op)] = [r for r in src.values() if r.get("category") == op]

    righe = []
    for key, etichetta, _ in ARMS:
        strati = ["all"] if key == "drift" else ["all"] + list(OPS)
        for i, strato in enumerate(strati):
            n, ex, mean, pass_ = descrittive(per_op[(key, strato)])
            diff = ""
            if key in ("control", "exec"):
                ids = [r["pair_id"] for r in per_op[(key, strato)]]
                xs = appaiato(dati[key], base, ids)
                m, h, nd = intervallo(xs)
                grassetto = abs(m) > h
                segno = "+" if m >= 0 else "-"
                corpo = f"{segno}{abs(m):.3f} \\pm {h:.3f}"
                diff = f"$\\mathbf{{{corpo}}}$" if grassetto else f"${corpo}$"
                n = nd
            elif key == "drift":
                ids = [r["pair_id"] for r in per_op[(key, strato)]]
                xs = appaiato(dati[key], base, ids)
                m, h, nd = intervallo(xs)
                diff = f"$+{m:.3f} \\pm {h:.3f}$"
                n = nd
            nome = etichetta if i == 0 else ""
            strato_tex = "all" if strato == "all" else f"\\textsc{{{strato.lower()}}}"
            righe.append((nome, strato_tex, n, ex, mean, pass_, diff))
            print(f"  {key:9s} {strato:9s} n={n:4d}  exec {ex:5.1f}  acc {mean:.3f}  "
                  f"pass {pass_:5.1f}  diff {diff or 'reference'}")

    out = ["\\begin{tabular}{llrrrrr}", "\\toprule",
           "Arm & Operation & $n$ & Exec. & Acc. & Pass & $\\Delta$ Acc.\\ paired \\\\",
           "\\midrule"]
    prev = None
    for nome, strato, n, ex, mean, pass_, diff in righe:
        if prev is not None and nome:
            out.append("\\midrule")
        prev = nome
        out.append(f"{nome} & {strato} & {n} & {ex:.1f} & {mean:.2f} & {pass_:.1f} & "
                   f"{diff if diff else '--'} \\\\")
    out += ["\\bottomrule", "\\end{tabular}", ""]

    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("% rigenerata da paper/tables/make_tab_ablation.py, non modificare a mano\n")
        fh.write("\n".join(out))
    print(f"\nscritta {os.path.relpath(a.out, ROOT)}")


if __name__ == "__main__":
    main()

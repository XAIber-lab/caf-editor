#!/usr/bin/env python3
"""Table: agreement of each judge configuration with the crowd consensus.

    python paper/tables/make_tab_agreement.py
        -> paper/tables/agreement.tex   (tabular body, one row per target)

Source: the frozen primary analysis of the closing, analisi/chiusura_27nov/primaria/,
written by analisi_chiusura.py on 27 November from the crowd export. This script only
reshapes it for the page: it reads overall.csv and by_family.csv, gives the
configurations the names the prose uses, and escapes what LaTeX would read as math.
Nothing is recomputed here, and the numbers match the analysis directory cell by cell.

Rows. Accuracy carries the quadratic weighted kappa with its bootstrap interval, the
binary outcome its Cohen kappa, and SMD the standardized mean difference between the
grades of the judge and those of the raters, whose sign says which way the judge is
biased. The family rows carry Cohen kappa against the same leave-one-out target as the
human column, so judge and rater are read on one scale.

Columns. Alpha is Krippendorff's alpha over the raters of each pair, Human (LOO) is a
single held-out rater scored against the consensus of the others.
"""
import argparse
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "analisi", "chiusura_27nov", "primaria")

# Order and names of the six configurations, as the prose names them.
GIUDICI = [
    ("box_zero", "Local"),
    ("box_few", "Local, 16-shot"),
    ("luna_zero", "Luna, zero"),
    ("luna_few", "Luna, 16-shot"),
    ("terra_zero", "Terra"),
    ("terra_few", "Terra, 16-shot"),
]
# Body of the paper: the configuration that labeled the corpus and the best of the six.
# The other four stay in the supplemental version, which --full writes.
COMPATTA = ("box_zero", "terra_zero")
FAMIGLIE = ("NOACT", "OVERGEN", "UNREQ", "COLOR", "LAYOUT", "LGND", "TEXT", "QUALITY")


def num(v, dec=2):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "--"
    testo = f"{x:.{dec}f}"
    return testo.replace("-", "$-$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=os.path.join(ROOT, "paper", "tables", "agreement.tex"))
    ap.add_argument("--full", action="store_true",
                    help="tutte e sei le configurazioni, per i supplementari")
    a = ap.parse_args()

    giudici = list(GIUDICI) if a.full else [g for g in GIUDICI if g[0] in COMPATTA]
    overall, famiglie = {}, {}
    with open(os.path.join(a.src, "overall.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            overall[(r["judge"], r["metric"])] = r
    with open(os.path.join(a.src, "by_family.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            famiglie[(r["judge"], r["family"])] = r
    if not overall:
        sys.exit("overall.csv vuoto: la tabella non viene scritta")
    with open(os.path.join(a.src, "summary.json"), encoding="utf-8") as fh:
        loo = {j["judge"]: j["loo"] for j in json.load(fh)["judges"]}
    with open(os.path.join(a.src, "selection.csv"), encoding="utf-8") as fh:
        scelta = {r["judge"]: r for r in csv.DictReader(fh)}

    primo = GIUDICI[0][0]
    tetto = overall[(primo, "loo_qwk_human")]["value"]
    print(f"tetto umano (LOO QWK): {float(tetto):.3f}")

    righe = []

    # Accuracy, with the bootstrap interval on each judge.
    cella = []
    for chiave, _ in giudici:
        r = overall[(chiave, "accuracy_qwk")]
        cella.append(f"{num(r['value'])} [{num(r['ci_low'])}, {num(r['ci_high'])}]")
    righe.append(("Accuracy (QWK)", "0.35", num(tetto), cella))

    cella = [num(loo[k]["judge_vs_rest_outcome"]["kappa"]) for k, _ in giudici]
    umano_esito = loo[primo]["human_vs_rest_outcome"]["kappa"]
    righe.append(("Outcome $\\geq 3$ ($\\kappa$)", "0.31", num(umano_esito), cella))

    cella = [num(scelta[k]["smd"]) for k, _ in giudici]
    righe.append(("SMD", "--", "--", cella))

    righe.append((None, None, None, None))  # midrule

    # The body of the paper carries the two families whose kappa reaches the level of a
    # single rater; the other six are flat for every configuration and go to the
    # supplemental, which --full writes.
    famiglie_scelte = FAMIGLIE if a.full else ("NOACT", "LGND")
    for fam in famiglie_scelte:
        r0 = famiglie[(primo, fam)]
        cella = [num(famiglie[(k, fam)]["loo_kappa_judge"]) for k, _ in giudici]
        etichetta = f"\\texttt{{{fam}}} ($\\kappa$)"
        if int(r0["human_positives"]) < 10:
            etichetta += "$^{\\dagger}$"
        righe.append((etichetta, num(r0["alpha_humans"]), num(r0["loo_kappa_human"]), cella))
        print(f"  {fam:9s} alpha {float(r0['alpha_humans']):.2f}  human {float(r0['loo_kappa_human']):+.2f}  "
              f"positivi umani {r0['human_positives']}")

    testate = " & ".join(nome for _, nome in giudici)
    out = ["\\begin{tabular}{lrr" + "r" * len(giudici) + "}", "\\toprule",
           f"Target & $\\alpha$ & Human & {testate} \\\\",
           "\\midrule"]
    for etichetta, alpha, umano, cella in righe:
        if etichetta is None:
            out.append("\\midrule")
            continue
        out.append(f"{etichetta} & {alpha} & {umano} & " + " & ".join(cella) + " \\\\")
    out += ["\\bottomrule", "\\end{tabular}", ""]

    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("% rigenerata da paper/tables/make_tab_agreement.py, non modificare a mano\n")
        fh.write(f"% fonte: {os.path.relpath(a.src, ROOT)}\n")
        fh.write("\n".join(out))
    print(f"\nscritta {os.path.relpath(a.out, ROOT)}")


if __name__ == "__main__":
    main()

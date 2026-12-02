#!/usr/bin/env python3
"""Pair-level transitions between the bare output and the CAF output.

    python analisi_transizioni_caf.py                 # corrected arm
    python analisi_transizioni_caf.py --dir analisi/ablation_corpus --solo GENERATE

The family breakdown (analisi_famiglie_caf.py) counts, family by family, how often the
judge flags the bare and the CAF output. A pair that gains a flag in one family can
lose one in another family, or move from unexecuted to executed, in the same output.
This script reads each pair as a whole. The issues of an output are its flagged
families plus UNEXEC when the judge marks the request as not executed. Each pair falls
in one of four classes:

    unchanged   same issues in both outputs
    fixed       CAF removes at least one issue and adds none
    traded      CAF removes at least one issue and adds at least one new one
    worse       CAF adds at least one issue and removes none

For every family x cell that analisi_famiglie_caf.py classifies as worsening, the pairs
that introduce that family are split the same way: introduced with a fix (the CAF
output also removes another issue of the bare output, execution included) or
introduced without one.

With --nullo, the same classes between two bare outputs of the same request give the
reference the CAF transitions are read against.

Writes transizioni_per_cella.csv, peggioramenti_scomposti.csv and transizioni_nullo.csv
next to the input.
"""
import argparse
import csv
import os
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
OPERAZIONI = ("GENERATE", "EDIT", "DELETE")
ENCODING = ("bar", "line", "pie", "scatter")
CLASSI = ("unchanged", "fixed", "traded", "worse")


def problemi(r, braccio):
    fam = {f for f in (r["fam_" + braccio] or "").split("|") if f}
    if r["esec_" + braccio] == "0":
        fam.add("UNEXEC")
    return fam


def classe(r):
    return classe_di(problemi(r, "baseline"), problemi(r, "caf"))


def problemi_report(r):
    fam = {f for f in (r.get("families") or "").split("|") if f}
    if str(r.get("executed", "")).strip().lower() in ("false", "0"):
        fam.add("UNEXEC")
    return fam


def nullo(righe, report):
    """Two bare outputs of the same request: the archive one and the one regenerated on
    the day of the arm (analisi_deriva.py). Their transitions are what the classes look
    like without any clause, the reference the CAF transitions must be read against."""
    csv.field_size_limit(10 ** 9)
    giorno = {r["pair_id"]: r for r in csv.DictReader(open(report, encoding="utf-8"))}
    per_id = {r["pair_id"]: r for r in righe}
    comuni = [k for k in giorno if k in per_id]
    if not comuni:
        return
    k_nullo = Counter(classe_di(problemi(per_id[k], "baseline"), problemi_report(giorno[k]))
                      for k in comuni)
    k_caf = Counter(classe(per_id[k]) for k in comuni)
    n = len(comuni)
    print(f"\nRiferimento nullo su {n} coppie (bare d'archivio contro bare dello stesso giorno),"
          f" contro CAF sulle stesse coppie:")
    for c in CLASSI:
        print(f"  {c:9s} bare-bare {100 * k_nullo[c] / n:5.1f}%   bare-CAF {100 * k_caf[c] / n:5.1f}%")
    return {"n": n, **{"nullo_" + c: k_nullo[c] for c in CLASSI},
            **{"caf_" + c: k_caf[c] for c in CLASSI}}


def classe_di(b, c):
    tolti, aggiunti = b - c, c - b
    if not tolti and not aggiunti:
        return "unchanged"
    if tolti and not aggiunti:
        return "fixed"
    if tolti and aggiunti:
        return "traded"
    return "worse"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join("analisi", "ablation_corpus_corretto"))
    ap.add_argument("--solo", nargs="*", default=None)
    ap.add_argument("--nullo", default=os.path.join("analisi", "deriva_29nov", "eval_drift",
                                                    "eval_report.csv"),
                    help="bare outputs regenerated on the day of the arm")
    a = ap.parse_args()
    base = os.path.join(ROOT, a.dir)
    righe = list(csv.DictReader(open(os.path.join(base, "risultati_caf.csv"), encoding="utf-8")))
    ops = tuple(a.solo) if a.solo else OPERAZIONI
    righe = [r for r in righe if r["category"] in ops]
    print(f"{len(righe)} coppie appaiate")

    out = []
    gruppi = [(o, e) for o in ops for e in ENCODING] + [(o, "ALL") for o in ops] + [("ALL", "ALL")]
    for o, e in gruppi:
        sub = [r for r in righe if (o == "ALL" or r["category"] == o)
               and (e == "ALL" or r["chart_type"] == e)]
        if not sub:
            continue
        k = Counter(classe(r) for r in sub)
        n = len(sub)
        out.append({"category": o, "chart_type": e, "n": n,
                    **{c: k[c] for c in CLASSI},
                    **{c + "_pct": round(100 * k[c] / n, 2) for c in CLASSI}})
    with open(os.path.join(base, "transizioni_per_cella.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    for r in out:
        if r["chart_type"] == "ALL":
            print(f"{r['category']:9s} n={r['n']:6d}  " + "  ".join(
                f"{c} {r[c + '_pct']:5.1f}%" for c in CLASSI))

    fam_csv = os.path.join(base, "famiglie_per_cella.csv")
    peggiori = [r for r in csv.DictReader(open(fam_csv, encoding="utf-8"))
                if r["esito"] == "worsens"]
    scomp = []
    for p in peggiori:
        sub = [r for r in righe if r["category"] == p["category"]
               and r["chart_type"] == p["chart_type"]]
        intro = [r for r in sub if p["family"] in problemi(r, "caf")
                 and p["family"] not in problemi(r, "baseline")]
        con_fix = [r for r in intro if (problemi(r, "baseline") - problemi(r, "caf"))]
        con_esec = [r for r in intro if r["esec_baseline"] == "0" and r["esec_caf"] == "1"]
        scomp.append({"category": p["category"], "chart_type": p["chart_type"],
                      "family": p["family"], "introdotti": len(intro),
                      "con_fix": len(con_fix), "con_esecuzione": len(con_esec),
                      "senza_fix": len(intro) - len(con_fix),
                      "con_fix_pct": round(100 * len(con_fix) / len(intro), 1) if intro else 0.0})
    with open(os.path.join(base, "peggioramenti_scomposti.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(scomp[0].keys()) if scomp else ["category"])
        w.writeheader()
        w.writerows(scomp)
    tot_i = sum(s["introdotti"] for s in scomp)
    tot_f = sum(s["con_fix"] for s in scomp)
    tot_e = sum(s["con_esecuzione"] for s in scomp)
    print(f"\n{len(scomp)} combinazioni che peggiorano: {tot_i} coppie introducono la famiglia, "
          f"{tot_f} ({100 * tot_f / tot_i:.1f}%) togliendo un altro problema, "
          f"{tot_e} ({100 * tot_e / tot_i:.1f}%) passando da non eseguita a eseguita")
    for s in scomp:
        print(f"  {s['category']:8s} {s['chart_type']:7s} {s['family']:8s} introdotti {s['introdotti']:4d}"
              f"  con fix {s['con_fix_pct']:5.1f}%  con esecuzione {s['con_esecuzione']:4d}")

    if os.path.exists(os.path.join(ROOT, a.nullo)):
        ris = nullo(righe, os.path.join(ROOT, a.nullo))
        if ris:
            with open(os.path.join(base, "transizioni_nullo.csv"), "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(ris.keys()))
                w.writeheader()
                w.writerow(ris)


if __name__ == "__main__":
    main()

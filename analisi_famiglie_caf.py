#!/usr/bin/env python3
"""Breakdown of the CAF arm by error family, cell by cell.

    python analisi_famiglie_caf.py                                   # corrected arm
    python analisi_famiglie_caf.py --dir analisi/ablation_corpus --solo GENERATE \
        --out analisi/ablation_generate_ancora     # generation with an anchor element

Reads risultati_caf.csv written by analisi_corpus_caf.py (one row per pair matched by
identifier, with the families the judge flagged on the bare output and on the CAF
output) and asks, for each of the eight families of the taxonomy and each design cell,
whether the clauses change how often the judge flags that family.

For every family x cell: rate on the bare output, rate on the CAF output, paired
difference in percentage points with a 95% normal interval, the discordant pairs
(fixed: flagged bare and clean with CAF; introduced: the reverse), and an exact McNemar
p-value. The 96 family x cell tests are corrected together with Benjamini-Hochberg, and
each cell is classified:

    improves   q < 0.05 and fewer flags with CAF
    worsens    q < 0.05 and more flags with CAF
    unchanged  otherwise (interval compatible with no change at this sample size)

The same is done by operation (four encodings pooled) and over all cells. A family is
marked rare where both arms flag it on fewer than 2% of the pairs of that cell.

Writes famiglie_per_cella.csv and famiglie_per_operazione.csv next to the input, and
prints every number that the paper quotes from them.
"""
import argparse
import csv
import math
import os
from math import comb

ROOT = os.path.dirname(os.path.abspath(__file__))
FAMIGLIE = ("NOACT", "OVERGEN", "UNREQ", "COLOR", "LAYOUT", "LGND", "TEXT", "QUALITY")
OPERAZIONI = ("GENERATE", "EDIT", "DELETE")
ENCODING = ("bar", "line", "pie", "scatter")
Q = 0.05
RARA = 0.02


def famiglie(s):
    return {f for f in (s or "").split("|") if f}


def mcnemar_exatto(fissati, introdotti):
    n = fissati + introdotti
    if n == 0:
        return 1.0
    k = min(fissati, introdotti)
    coda = sum(comb(n, i) for i in range(k + 1))
    return min(1.0, 2 * coda / 2 ** n)


def segnato(r, braccio, fam):
    """UNEXEC is the judge's own verdict that the request was not executed, counted with
    the families so that one correction and one sign convention cover the whole table."""
    if fam == "UNEXEC":
        return r["esec_" + braccio] == "0"
    return fam in famiglie(r["fam_" + braccio])


def misura(righe, fam):
    n = len(righe)
    b = [segnato(r, "baseline", fam) for r in righe]
    c = [segnato(r, "caf", fam) for r in righe]
    fissati = sum(1 for x, y in zip(b, c) if x and not y)
    introdotti = sum(1 for x, y in zip(b, c) if y and not x)
    d = [int(y) - int(x) for x, y in zip(b, c)]
    media = sum(d) / n
    var = sum((v - media) ** 2 for v in d) / (n - 1) if n > 1 else 0.0
    ic = 1.96 * math.sqrt(var / n) if n > 1 else float("nan")
    return {"n": n, "bare_pct": 100 * sum(b) / n, "caf_pct": 100 * sum(c) / n,
            "diff_pp": 100 * media, "ic95_pp": 100 * ic,
            "fissati": fissati, "introdotti": introdotti,
            "p": mcnemar_exatto(fissati, introdotti)}


def bh(pvals):
    m = len(pvals)
    ordine = sorted(range(m), key=lambda i: pvals[i])
    q = [0.0] * m
    prec = 1.0
    for rango, i in reversed(list(enumerate(ordine, start=1))):
        prec = min(prec, pvals[i] * m / rango)
        q[i] = prec
    return q


def classifica(r):
    if r["family"] != "UNEXEC" and max(r["bare_pct"], r["caf_pct"]) < 100 * RARA:
        return "rare"
    if r["q"] < Q:
        return "improves" if r["diff_pp"] < 0 else "worsens"
    return "unchanged"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join("analisi", "ablation_corpus_corretto"))
    ap.add_argument("--solo", nargs="*", default=None,
                    help="operazioni da tenere (per un braccio parziale)")
    ap.add_argument("--out", default=None,
                    help="cartella dei due CSV (default: la stessa di --dir)")
    a = ap.parse_args()
    src = os.path.join(ROOT, a.dir, "risultati_caf.csv")
    out_dir = os.path.join(ROOT, a.out or a.dir)
    os.makedirs(out_dir, exist_ok=True)
    righe = list(csv.DictReader(open(src, encoding="utf-8")))
    ops = tuple(a.solo) if a.solo else OPERAZIONI
    righe = [r for r in righe if r["category"] in ops]
    print(f"{src}: {len(righe)} coppie appaiate, operazioni {', '.join(ops)}")

    per_cella = []
    for o in ops:
        for e in ENCODING:
            sub = [r for r in righe if r["category"] == o and r["chart_type"] == e]
            if not sub:
                continue
            for f in ("UNEXEC",) + FAMIGLIE:
                per_cella.append({"category": o, "chart_type": e, "family": f,
                                  **misura(sub, f)})
    for r, q in zip(per_cella, bh([r["p"] for r in per_cella])):
        r["q"] = q
        r["esito"] = classifica(r)

    per_op = []
    for o in ops + ("ALL",):
        sub = righe if o == "ALL" else [r for r in righe if r["category"] == o]
        for f in ("UNEXEC",) + FAMIGLIE:
            per_op.append({"category": o, "family": f, **misura(sub, f)})
    for r, q in zip(per_op, bh([r["p"] for r in per_op])):
        r["q"] = q
        r["esito"] = classifica(r)

    campi = ["category", "chart_type", "family", "n", "bare_pct", "caf_pct", "diff_pp",
             "ic95_pp", "fissati", "introdotti", "p", "q", "esito"]
    for nome, dati, cc in (("famiglie_per_cella.csv", per_cella, campi),
                           ("famiglie_per_operazione.csv", per_op,
                            [c for c in campi if c != "chart_type"])):
        with open(os.path.join(out_dir, nome), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cc, extrasaction="ignore")
            w.writeheader()
            for r in dati:
                w.writerow({k: (f"{v:.4g}" if isinstance(v, float) else v)
                            for k, v in r.items()})

    print(f"\nper cella: {len(per_cella)} test, BH a q < {Q}")
    conta = {}
    for r in per_cella:
        conta[r["esito"]] = conta.get(r["esito"], 0) + 1
    print("  " + ", ".join(f"{k} {v}" for k, v in sorted(conta.items())))
    for esito in ("improves", "worsens"):
        print(f"\n  {esito}:")
        for r in sorted((r for r in per_cella if r["esito"] == esito),
                        key=lambda r: r["diff_pp"]):
            print(f"    {r['family']:8s} {r['category']:8s} {r['chart_type']:8s} "
                  f"{r['bare_pct']:5.1f}% -> {r['caf_pct']:5.1f}%  "
                  f"{r['diff_pp']:+6.1f} +/- {r['ic95_pp']:.1f} pp  "
                  f"fissati {r['fissati']}, introdotti {r['introdotti']}, q {r['q']:.2g}")

    print("\nper operazione (quattro encoding insieme):")
    print(f"  {'famiglia':8s} " + "".join(f"{o:>24s}" for o in ops + ('ALL',)))
    for f in ("UNEXEC",) + FAMIGLIE:
        riga = []
        for o in ops + ("ALL",):
            r = next(x for x in per_op if x["category"] == o and x["family"] == f)
            sigla = {"improves": "+", "worsens": "-", "unchanged": "=", "rare": "."}[r["esito"]]
            riga.append(f"{r['bare_pct']:5.1f}->{r['caf_pct']:5.1f} {r['diff_pp']:+5.1f} {sigla}")
        print(f"  {f:8s} " + "".join(f"{x:>24s}" for x in riga))
    print("  legenda: + migliora, - peggiora, = invariata, . rara (q BH < 0.05)")


if __name__ == "__main__":
    main()

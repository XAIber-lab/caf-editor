#!/usr/bin/env python3
"""Quanto e' cambiato il generatore fra l'archivio e il giorno della rigenerazione.

    python analisi_deriva.py

Non spende e non chiama nessuna API: legge verdetti gia' scritti.

Il problema. Il pannello nudo del corpus e' stato generato mesi prima del braccio
CAF, e `gpt-image-1.5` e' un modello ospitato che cambia sotto il suo nome.
Confrontare il braccio col pannello d'archivio mescola percio' due cose: quanto
valgono le clausole, e quanto e' cambiato il modello.

Il controllo. Si rigenera un campione di coppie **nude** nel giorno in cui e'
stato generato il braccio, con la stessa richiesta e la stessa immagine di
partenza, e si giudica con lo stesso strumento. La differenza fra quelle e le
stesse coppie d'archivio e' la deriva, appaiata per item.

Esce la deriva complessiva, per operazione e per cella, con intervallo al 95%.
Un intervallo che contiene lo zero dice che per quel taglio l'archivio e il
giorno della rigenerazione non si distinguono, cioe' il confronto col braccio
regge; uno che lo esclude dice di quanto il confronto e' gonfiato o sgonfiato.
"""
from __future__ import annotations

import argparse
import collections
import csv
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10 ** 9)


def leggi(p):
    out = {}
    with open(os.path.join(ROOT, p), encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            k = (r.get("pair_id") or "").strip()
            if k:
                out[k] = r
    return out


def acc(r):
    try:
        v = int(float(r.get("accuracy") or 0))
    except (TypeError, ValueError):
        return None
    return v if v in (1, 2, 3, 4) else None


def intervallo(xs):
    n = len(xs)
    if n < 2:
        return float("nan"), float("nan")
    m = sum(xs) / n
    var = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m, 1.96 * math.sqrt(var / n)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nuovo", default="analisi/deriva_29nov/eval_drift/eval_report.csv",
                    help="le coppie nude rigenerate nel giorno del braccio")
    ap.add_argument("--archivio", default="analisi/ablation_corpus/eval_baseline/eval_report.csv")
    ap.add_argument("--manifest", default="analisi/deriva_29nov/manifest_drift.csv")
    ap.add_argument("--out", default="analisi/deriva_29nov/deriva_per_cella.csv")
    a = ap.parse_args()

    for p in (a.nuovo, a.archivio, a.manifest):
        if not os.path.exists(os.path.join(ROOT, p)):
            print("manca: " + p)
            return 2
    nuovo, arch, man = leggi(a.nuovo), leggi(a.archivio), leggi(a.manifest)
    print("verdetti: nuovo %d, archivio %d, manifest %d" % (len(nuovo), len(arch), len(man)))

    coppie, senza = [], collections.Counter()
    for pid, m in man.items():
        rn, ra = nuovo.get(pid), arch.get(pid)
        an = acc(rn) if rn else None
        aa = acc(ra) if ra else None
        if an is None or aa is None:
            senza["nuovo" if an is None else "archivio"] += 1
            continue
        coppie.append((((m.get("chart_type") or "").lower(),
                        (m.get("category") or "").upper()), an - aa))
    print("appaiate: %d su %d  (senza verdetto: %s)"
          % (len(coppie), len(man), dict(senza) or "nessuna"))
    if not coppie:
        return 1

    tutte = [d for _, d in coppie]
    m, e = intervallo(tutte)
    segno = "  <-- esclude lo zero" if abs(m) > e else ""
    print("\n=== Deriva, giorno della rigenerazione meno archivio ===")
    print("  tutte            n=%5d  %+.3f +/- %.3f%s" % (len(tutte), m, e, segno))
    for op in ("GENERATE", "EDIT", "DELETE"):
        xs = [d for (c, o), d in coppie if o == op]
        if len(xs) < 2:
            continue
        m2, e2 = intervallo(xs)
        print("  %-16s n=%5d  %+.3f +/- %.3f%s"
              % (op, len(xs), m2, e2, "  <-- esclude lo zero" if abs(m2) > e2 else ""))

    print("\n=== Per cella ===")
    righe = []
    per = collections.defaultdict(list)
    for k, d in coppie:
        per[k].append(d)
    for k in sorted(per):
        m3, e3 = intervallo(per[k])
        righe.append((k[0], k[1], len(per[k]), m3, e3))
        print("  %-8s %-9s n=%4d  %+.3f +/- %.3f%s"
              % (k[0], k[1], len(per[k]), m3, e3,
                 "  <-- esclude lo zero" if abs(m3) > e3 else ""))

    out = os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chart_type", "category", "n", "deriva", "ic95"])
        for r in righe:
            w.writerow([r[0], r[1], r[2], round(r[3], 4), round(r[4], 4)])
    print("\nper cella: " + a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

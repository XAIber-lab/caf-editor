#!/usr/bin/env python3
"""Vecchie etichette del corpus contro le nuove, appaiate sulla stessa coppia.

    python confronta_etichette_corpus.py

Non spende e non chiama nessuna API: legge verdetti gia' scritti.

Perche' appaiato. Le due etichettature usano lo stesso stimolo (le stesse coppie
before/after, le stesse richieste) e cambiano una cosa sola, il prompt del judge:
`v3` senza ancoraggio contro `v3a`, che aggiunge un blocco che dice a che cosa
serve il voto e dove sta il 3. Confrontare le due distribuzioni marginali non
basterebbe, perche' le nuove coprono un prefisso del corpus: si confrontano
quindi solo le coppie presenti in entrambe.

Il report vecchio non ha `pair_id` popolato, quindi la chiave e' la coppia
(run, nome del file di uscita), unica dentro un run.

Esce anche la copertura per cella del prefisso nuovo: il manifest e'
interlacciato, quindi un'interruzione lascia le 24 celle coperte in parti uguali
e il prefisso resta leggibile come campione bilanciato.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10 ** 9)

VECCHIE = [("bulk_seq_000200", "bulk_runs/bulk_seq_000200/_eval_v3/eval_report.csv"),
           ("bulk_seq_001200", "bulk_runs/bulk_seq_001200/_eval_v3/eval_report.csv")]


def base(p):
    return os.path.basename((p or "").strip().replace("\\", "/"))


def cella(r):
    return ((r.get("chart_type") or "").lower(),
            (r.get("category") or "").upper(),
            (r.get("method") or "").lower())


def leggi_nuove(manifest, jdir):
    with open(os.path.join(ROOT, manifest), encoding="utf-8", newline="") as fh:
        man = list(csv.DictReader(fh))
    nuove, celle = {}, {}
    for i, r in enumerate(man):
        p = os.path.join(ROOT, jdir, "%06d.json" % i)
        if not os.path.exists(p):
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                v = json.load(fh)
        except (OSError, json.JSONDecodeError):
            continue
        if "judge error" in (v.get("rationale") or ""):
            continue
        k = (r["pair_id"].split("__")[0], base(r.get("after_path")))
        nuove[k] = (v.get("accuracy"), v.get("route"))
        celle[k] = cella(r)
    return man, nuove, celle


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="analisi/corpus_manifest_all.csv")
    ap.add_argument("--json", default="analisi/labeling_v3a/json")
    ap.add_argument("--out", default="analisi/labeling_v3a/confronto_etichette.csv")
    a = ap.parse_args()

    man, nuove, celle = leggi_nuove(a.manifest, a.json)
    vecchie = {}
    for run, path in VECCHIE:
        p = os.path.join(ROOT, path)
        if not os.path.exists(p):
            print("manca il report vecchio: " + path)
            return 2
        with open(p, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                try:
                    g = int(float(r.get("accuracy") or 0))
                except ValueError:
                    g = None
                vecchie[(run, base(r.get("output_path")))] = (g, (r.get("route") or "").strip())

    com = [k for k in nuove if k in vecchie]
    n = len(com)
    print("manifest %d, etichette nuove %d, vecchie %d, appaiate %d"
          % (len(man), len(nuove), len(vecchie), n))
    if not n:
        print("nessuna coppia in comune")
        return 1

    rv = collections.Counter(vecchie[k][1] for k in com)
    rn = collections.Counter(nuove[k][1] for k in com)
    print("\n=== Routing, sulle stesse %d coppie ===" % n)
    for k in sorted(set(list(rv) + list(rn))):
        print("  %-14s v3 %5.1f%%   v3a %5.1f%%   %+5.1f pp"
              % (k, 100 * rv[k] / n, 100 * rn[k] / n, 100 * (rn[k] - rv[k]) / n))

    mv = sum(vecchie[k][0] or 0 for k in com) / n
    mn = sum(nuove[k][0] or 0 for k in com) / n
    print("\n=== Voto ===")
    av = collections.Counter(vecchie[k][0] for k in com)
    an = collections.Counter(nuove[k][0] for k in com)
    for g in (1, 2, 3, 4):
        print("  voto %d        v3 %5.1f%%   v3a %5.1f%%" % (g, 100 * av[g] / n, 100 * an[g] / n))
    print("  media         v3 %.3f   v3a %.3f   differenza %+.3f" % (mv, mn, mn - mv))
    su = sum(1 for k in com if (nuove[k][0] or 0) > (vecchie[k][0] or 0))
    giu = sum(1 for k in com if (nuove[k][0] or 0) < (vecchie[k][0] or 0))
    print("  alza %d (%.1f%%), abbassa %d (%.1f%%), lascia %d (%.1f%%)"
          % (su, 100 * su / n, giu, 100 * giu / n, n - su - giu, 100 * (n - su - giu) / n))

    tot = collections.Counter(cella(r) for r in man)
    fatte = collections.Counter(celle[k] for k in nuove)
    q = sorted(fatte[c] / tot[c] for c in tot)
    print("\n=== Prefisso ===")
    print("  %d celle, copertura da %.4f a %.4f" % (len(tot), q[0], q[-1]))

    out = os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chart_type", "category", "method", "n",
                    "voto_v3", "voto_v3a", "reject_v3", "reject_v3a"])
        per = collections.defaultdict(list)
        for k in com:
            per[celle[k]].append(k)
        for c in sorted(per):
            ks = per[c]
            m = len(ks)
            w.writerow(list(c) + [m,
                                  round(sum(vecchie[k][0] or 0 for k in ks) / m, 4),
                                  round(sum(nuove[k][0] or 0 for k in ks) / m, 4),
                                  round(sum(vecchie[k][1] == "auto_reject" for k in ks) / m, 4),
                                  round(sum(nuove[k][1] == "auto_reject" for k in ks) / m, 4)])
    print("  per cella: " + a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

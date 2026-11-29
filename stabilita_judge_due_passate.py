#!/usr/bin/env python3
"""Quanto si somiglia il judge a se' stesso, da due passate indipendenti.

    python stabilita_judge_due_passate.py

Non spende e non chiama nessuna API: legge un log.

Da dove viene il materiale. Il 29 novembre 2026 due processi hanno etichettato
lo stesso manifest nella stessa cartella di uscita (vedi la nota nelle righe
delle 20:44 e 20:51 di `docs/registro_run.csv`). I verdetti per coppia si sono
sovrascritti e il doppione e' perso, ma i due processi scrivevano sullo stesso
log una riga di avanzamento ogni 25 coppie, con i conteggi per tier accumulati:
quelle righe sono due misure indipendenti della stessa configurazione del
giudice sullo stesso prefisso del corpus. La spesa non si recupera, il dato si'.

Perche' e' un dato e non un artefatto. La configurazione fissa temperature 0 e
seed 42, quindi due passate dovrebbero coincidere. Non coincidono: il modello
di reasoning dietro non e' riproducibile a temperatura zero. La differenza che
esce e' la **variabilita' fra due esecuzioni identiche**, cioe' il rumore che
sta sotto a qualunque numero letto da una sola passata.

Tre cautele, dichiarate qui.
  1. **La sovrapposizione e' piccola e misurata.** I due processi avevano
     `--resume`, quindi in principio ciascuno poteva riusare i verdetti
     dell'altro, e la parte condivisa sarebbe identica per costruzione. Il
     registro dice quanto e' accaduto: il secondo processo ha fatto 31.489
     chiamate vere per circa 32.300 coppie chiuse, cioe' ha rigiudicato da zero
     il **97,5%**. La differenza che segue e' quindi quasi un test-retest
     pulito, non un limite inferiore lontano.
  2. **E' al livello della distribuzione, non della coppia.** I verdetti
     appaiati non esistono piu', quindi non si puo' calcolare un accordo per
     coppia ne' un kappa.
  3. Le altre passate del log (i giri a vuoto del supervisore) rileggono i
     verdetti dal disco e riproducono una delle due: si scartano tenendo, per
     ogni punto, le versioni distinte.
"""
from __future__ import annotations

import argparse
import ast
import collections
import io
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
RIGA = re.compile(r"^\s+(\d+)/(\d+)\s+tiers=(\{.*?\})\s+judge errors=(\d+)")
TIER = ["PASS_CONFIRMED", "PASS_LIKELY", "UNCERTAIN", "FAIL_LIKELY", "FAIL_CONFIRMED"]


def leggi(path):
    """{N: [ (tiers, errori), ... ]} con le versioni distinte di ogni punto."""
    per_n = collections.defaultdict(list)
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for riga in fh:
            m = RIGA.match(riga.rstrip("\n"))
            if not m:
                continue
            per_n[int(m.group(1))].append((ast.literal_eval(m.group(3)), int(m.group(4))))
    distinte = {}
    for n, v in per_n.items():
        viste, uniche = set(), []
        for t, e in v:
            k = tuple(sorted(t.items())) + (e,)
            if k not in viste:
                viste.add(k)
                uniche.append((t, e))
        distinte[n] = uniche
    return distinte


def quota(t, n):
    return {k: t.get(k, 0) / n for k in TIER}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default="logs_relabel_42k.log")
    ap.add_argument("--out", default="analisi/labeling_v3a/stabilita_due_passate.csv")
    a = ap.parse_args()

    path = os.path.join(ROOT, a.log)
    if not os.path.exists(path):
        print("manca il log: " + a.log)
        return 2
    distinte = leggi(path)
    doppi = sorted(n for n, v in distinte.items() if len(v) == 2)
    print("punti di stampa %d, con due passate %d" % (len(distinte), len(doppi)))
    if not doppi:
        print("nessun punto con due versioni: niente da confrontare")
        return 1

    # il punto piu' avanzato e' la misura principale: la coda ha meno rumore
    n = doppi[-1]
    (t1, e1), (t2, e2) = distinte[n][0], distinte[n][1]
    q1, q2 = quota(t1, n), quota(t2, n)
    print("\n=== Le due passate al punto piu' avanzato, N = %d ===" % n)
    print("  tier              passata A   passata B   differenza")
    for k in TIER:
        print("  %-16s %8.1f%%   %8.1f%%   %+7.1f pp"
              % (k, 100 * q1[k], 100 * q2[k], 100 * (q2[k] - q1[k])))
    tvd = sum(abs(q2[k] - q1[k]) for k in TIER) / 2
    print("  distanza in variazione totale: %.3f  (0 = identiche)" % tvd)
    print("  errori del giudice: A %d, B %d" % (e1, e2))

    # la parte che conta per il paper: quanto cambia la quota di rifiuto
    rif1 = q1["FAIL_CONFIRMED"]
    rif2 = q2["FAIL_CONFIRMED"]
    print("\n=== Quota auto_reject, cioe' FAIL_CONFIRMED ===")
    print("  A %.1f%%   B %.1f%%   differenza %+.1f pp"
          % (100 * rif1, 100 * rif2, 100 * (rif2 - rif1)))

    # andamento: la differenza si stabilizza o resta rumore?
    righe = []
    for m in doppi:
        (x, _), (y, _) = distinte[m][0], distinte[m][1]
        a1, a2 = quota(x, m), quota(y, m)
        righe.append((m, sum(abs(a2[k] - a1[k]) for k in TIER) / 2,
                      a1["FAIL_CONFIRMED"], a2["FAIL_CONFIRMED"]))
    coda = [r[1] for r in righe if r[0] >= n // 2]
    print("\n=== Stabilita' della differenza ===")
    print("  distanza media sulla seconda meta' dei punti (%d punti): %.3f"
          % (len(coda), sum(coda) / len(coda)))
    print("  minima %.3f, massima %.3f" % (min(coda), max(coda)))

    out = os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with io.open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write("n,distanza_variazione_totale,reject_A,reject_B\n")
        for m, d, r1, r2 in righe:
            fh.write("%d,%.5f,%.5f,%.5f\n" % (m, d, r1, r2))
    print("  per punto: " + a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

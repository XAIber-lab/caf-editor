#!/usr/bin/env python3
"""Ricompone un braccio col costruttore corretto, da due pezzi.

    # i 216 item del gold
    python componi_braccio_corretto.py --vecchio analisi/ablation \
        --nuovo analisi/ablation_v2 --out analisi/ablation_216_corretto \
        --bracci control,exec --totale 216 --write

    # il corpus intero
    python componi_braccio_corretto.py --vecchio analisi/ablation_corpus \
        --nuovo analisi/ablation_corpus_v2 --out analisi/ablation_corpus_corretto \
        --bracci exec --totale 21100 --write

Non spende e non chiama nessuna API: ricompone report di verdetti gia' scritti.

Perche' due pezzi. Il costruttore corretto cambia il bersaglio solo per EDIT
(la categoria che la richiesta nomina, invece di un elemento) e per GENERATE
(nessun bersaglio, perche' un grafico che non esiste ancora non ha niente da
selezionare). Su DELETE i prompt restano identici byte per byte, come dimostra
`ablation_selftest.py`, quindi quelle coppie non sono state rigenerate: rifarle
avrebbe pagato per riprodurre lo stesso prompt. Il braccio completo e' percio'
le operazioni rigenerate dal pezzo nuovo piu' le altre dal pezzo vecchio.

La regola che non si piega: **lo stesso strumento nei due pezzi**. Lo script
confronta i `judge_config.json` e si rifiuta di scrivere se versione, impronta
del prompt, modello o temperatura differiscono, perche' un report meta' di uno
strumento e meta' di un altro non misura niente. Scrive anche, nel config
composto, da dove viene ogni pezzo.
"""
from __future__ import annotations

import argparse
import csv
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10 ** 9)

CHIAVI_STRUMENTO = ("version", "template_fingerprint", "model", "temperature")


def config(d):
    p = os.path.join(ROOT, d, "judge_config.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def stesso_strumento(a, b):
    if a is None or b is None:
        return True, "un judge_config.json manca, controllo saltato"
    for k in CHIAVI_STRUMENTO:
        if a.get(k) != b.get(k):
            return False, "%s: %r contro %r" % (k, a.get(k), b.get(k))
    return True, "version=%s fingerprint=%s model=%s" % (
        a.get("version"), a.get("template_fingerprint"), a.get("model"))


def leggi(p):
    with open(os.path.join(ROOT, p), encoding="utf-8", newline="") as fh:
        r = csv.DictReader(fh)
        return r.fieldnames, list(r)


def op(r):
    return (r.get("category") or "").upper()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vecchio", default="analisi/ablation")
    ap.add_argument("--nuovo", default="analisi/ablation_v2")
    ap.add_argument("--out", default="analisi/ablation_216_corretto")
    ap.add_argument("--bracci", default="control,exec",
                    help="sottocartelle eval_<nome>, separate da virgola")
    ap.add_argument("--totale", type=int, default=0,
                    help="righe attese nel report composto; 0 = nessun controllo")
    ap.add_argument("--write", action="store_true", help="senza questo, solo il controllo")
    a = ap.parse_args()

    uscite = []
    for nome in [x.strip() for x in a.bracci.split(",") if x.strip()]:
        sub = "eval_" + nome
        dv, dn = os.path.join(a.vecchio, sub), os.path.join(a.nuovo, sub)
        for d in (dv, dn):
            if not os.path.exists(os.path.join(ROOT, d, "eval_report.csv")):
                print("manca il report: " + os.path.join(d, "eval_report.csv"))
                return 2
        ok, perche = stesso_strumento(config(dv), config(dn))
        print("%-8s strumento: %s" % (nome, perche))
        if not ok:
            print("  i due pezzi non vengono dallo stesso giudice: non scrivo niente.")
            return 1
        campi_v, righe_v = leggi(os.path.join(dv, "eval_report.csv"))
        campi_n, righe_n = leggi(os.path.join(dn, "eval_report.csv"))
        if campi_v != campi_n:
            print("  le colonne dei due report differiscono: non scrivo niente.")
            return 1

        # le operazioni rigenerate le porta il pezzo nuovo, le altre il vecchio
        ops_nuove = sorted({op(r) for r in righe_n})
        nuove = [r for r in righe_n if op(r) in ops_nuove]
        resto = [r for r in righe_v if op(r) not in ops_nuove]
        composto = nuove + resto
        print("  dal nuovo %d (%s) + dal vecchio %d (%s) = %d"
              % (len(nuove), ", ".join(ops_nuove), len(resto),
                 ", ".join(sorted({op(r) for r in resto})) or "niente", len(composto)))
        if a.totale and len(composto) != a.totale:
            print("  attese %d righe: non scrivo niente." % a.totale)
            return 1
        uscite.append((nome, campi_v, composto, ops_nuove))

    if not a.write:
        print("\ncontrollo passato. Rilancia con --write per scrivere i report.")
        return 0

    for nome, campi, righe, ops_nuove in uscite:
        d = os.path.join(ROOT, a.out, "eval_" + nome)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "eval_report.csv")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=campi)
            w.writeheader()
            w.writerows(righe)
        c = config(os.path.join(a.nuovo, "eval_" + nome)) or {}
        c["composto_da"] = {
            "operazioni_rigenerate": ops_nuove, "da": a.nuovo, "resto_da": a.vecchio,
            "perche": "i prompt delle operazioni non rigenerate sono identici byte per "
                      "byte fra i due costruttori (ablation_selftest.py)"}
        with open(os.path.join(d, "judge_config.json"), "w", encoding="utf-8") as fh:
            json.dump(c, fh, indent=2)
        print("scritto " + os.path.relpath(p, ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

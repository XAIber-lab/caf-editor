#!/usr/bin/env python3
"""Manifest del corpus nella forma di `gold_manifest.csv`. Non spende niente.

    python corpus_manifest.py                     # scrive corpus_manifest.csv
    python corpus_manifest.py --method zero       # solo zero-shot
    python corpus_manifest.py --check             # conta e basta, non scrive

Serve a portare i bracci dell'ablation dal gold (216 item) al corpus intero. I bracci
Control nascono da `ablation_caf.py --manifest corpus_manifest.csv`, che legge le stesse
colonne del gold: `chart_type`, `category`, `target_id`, `total_elements`, `prompt_text`.

Il set di analisi e' quello deciso dal charter il 10 luglio 2026: le due run sequenziali
`bulk_seq_000200` e `bulk_seq_001200`, bilanciate per cella, **42.190 coppie**. Le run
pilota restano fuori.

Chiave di join. Nei verdetti del corpus (`_eval_v3/eval_report.csv`) la colonna `pair_id`
e' vuota e l'unica chiave stabile e' il nome del PNG, che porta round, cella, immagine
sorgente e regime. Qui `pair_id` e' `<run_name>__<stem del PNG>`, unica anche fra le due
run, e `baseline_output` tiene il percorso dell'AFTER gia' giudicato: il braccio CAF si
appaia al baseline su quella colonna, coppia per coppia.

Ordine. Le righe escono a celle interlacciate con seme dichiarato: si prende una riga per
cella a giro, mescolando dentro la cella. Una run fermata a meta' lascia quindi un
prefisso bilanciato, che e' quello che rende leggibile una heatmap su una run interrotta.
"""
from __future__ import annotations

import argparse
import csv
import os
import random
import sys
from collections import Counter, defaultdict

csv.field_size_limit(10 ** 9)

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = ["bulk_seq_000200", "bulk_seq_001200"]
SEED = 20261125

CAMPI = ["pair_id", "chart_type", "category", "method", "run_name", "round_index",
         "cell_index", "source_image_name", "total_elements", "target_id",
         "before_path", "after_path", "prompt_text", "seed", "baseline_output"]


def _riancora(path: str) -> str:
    """Path assoluto scritto da un'altra macchina, riportato sotto questa radice."""
    if not path:
        return ""
    if os.path.exists(path):
        return path
    norm = path.replace("\\", "/")
    for segmento in ("bulk_runs/", "filtered_dataset/"):
        if segmento in norm:
            coda = norm[norm.index(segmento):]
            locale = os.path.join(ROOT, *coda.split("/"))
            if os.path.exists(locale):
                return locale
    return path


def leggi_run(run: str, method: str):
    files = {"zero": "zero_results.csv", "three": "three_results.csv"}
    for m, nome in files.items():
        if method not in ("all", m):
            continue
        path = os.path.join(ROOT, "bulk_runs", run, nome)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                if (r.get("status") or "").lower() not in ("ok", "success", "done", ""):
                    continue
                out = r.get("output_path") or ""
                if not out:
                    continue
                stem = os.path.splitext(os.path.basename(out.replace("\\", "/")))[0]
                yield {
                    "pair_id": f"{run}__{stem}",
                    "chart_type": r.get("chart_type", ""),
                    "category": r.get("category", ""),
                    "method": m,
                    "run_name": run,
                    "round_index": r.get("round_index", ""),
                    "cell_index": r.get("cell_index", ""),
                    "source_image_name": r.get("source_image_name", ""),
                    "total_elements": r.get("total_elements", ""),
                    "target_id": r.get("target_id", ""),
                    "before_path": _riancora(r.get("original_image_path")
                                             or r.get("source_image_path") or ""),
                    "after_path": _riancora(out),
                    "prompt_text": r.get("prompt_text", ""),
                    "seed": "",
                    "baseline_output": out,
                }


def interlaccia(righe, seme: int):
    """Una riga per cella a giro, mescolate dentro la cella: ogni prefisso e' bilanciato."""
    per_cella = defaultdict(list)
    for r in righe:
        per_cella[(r["chart_type"], r["category"], r["method"])].append(r)
    rng = random.Random(seme)
    for chiave in sorted(per_cella):
        per_cella[chiave].sort(key=lambda x: x["pair_id"])
        rng.shuffle(per_cella[chiave])
    ordine, giro = [], 0
    while True:
        presi = 0
        for chiave in sorted(per_cella):
            if giro < len(per_cella[chiave]):
                ordine.append(per_cella[chiave][giro])
                presi += 1
        if not presi:
            return ordine
        giro += 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["zero", "three", "all"], default="all")
    ap.add_argument("--out", default=os.path.join(ROOT, "corpus_manifest.csv"))
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--check", action="store_true", help="conta e basta, non scrive")
    a = ap.parse_args()

    righe = []
    for run in RUNS:
        n0 = len(righe)
        righe.extend(leggi_run(run, a.method))
        print(f"{run}: {len(righe) - n0} coppie")

    visti, unici = set(), []
    for r in righe:
        if r["pair_id"] in visti:
            continue
        visti.add(r["pair_id"])
        unici.append(r)
    if len(unici) != len(righe):
        print(f"ATTENZIONE: {len(righe) - len(unici)} pair_id doppi, tenuto il primo")

    celle = Counter((r["chart_type"], r["category"], r["method"]) for r in unici)
    dim = sorted(celle.values())
    print(f"totale: {len(unici)} coppie, {len(celle)} celle, "
          f"per cella da {dim[0]} a {dim[-1]} (ratio {dim[-1] / max(dim[0], 1):.2f})")
    senza_before = sum(1 for r in unici if not os.path.exists(r["before_path"]))
    print(f"BEFORE non trovati su questo disco: {senza_before}")

    if a.check:
        print("\nniente scritto.")
        return 0

    ordine = interlaccia(unici, a.seed)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPI)
        w.writeheader()
        for r in ordine:
            w.writerow(r)
    print(f"\nscritto {os.path.relpath(a.out, ROOT)}: {len(ordine)} righe, "
          f"celle interlacciate con seme {a.seed}")
    primo = Counter((r["chart_type"], r["category"], r["method"])
                    for r in ordine[:len(celle) * 10])
    print(f"controllo del prefisso: le prime {len(celle) * 10} righe danno "
          f"{sorted(set(primo.values()))} per cella")
    return 0


if __name__ == "__main__":
    sys.exit(main())

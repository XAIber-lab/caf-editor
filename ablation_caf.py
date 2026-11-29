"""Prompt dei bracci Control dell'ablation, costruiti col motore CAF senza spendere.

  python ablation_caf.py --arm control    # le clausole della tesi, 11 regole
  python ablation_caf.py --arm exec       # le stesse piu' CAP-005 (esecuzione)
  python ablation_caf.py --out <cartella>

I due bracci differiscono per una sola clausola, CAP-005, che manca alla tesi e che
l'audit del 16 nov ha indicato come il buco su NOACT: il braccio `control`, generato
il 19 nov, fa da controllo del braccio `exec`.

Materiale e disegno: `docs/PROTOCOLLO_ABLATION_CAF.md`. I prompt del braccio Control
nascono da `caf_engine.control`, lo stesso modulo che usa la GUI: cosi' quello che
l'ablation misura e' quello che la piattaforma applica.

Che cosa fa: legge i 216 item zero-shot di `gold_manifest.csv`, riempie dal manifest i
tre parametri delle clausole (SPC-001 e SPC-002 da `target_id`, `chart_type` e
`total_elements`; CNA-001 solo se la richiesta nomina un colore) e scrive un CSV con il
prompt esatto e gli id delle clausole applicate, piu' un riepilogo di quante volte ogni
clausola e' entrata.

Che cosa NON fa: non chiama nessuna API e non genera immagini. La generazione costa
(preventivo nel protocollo, 38 $ per i tre bracci) e parte solo con il si' dell'autore.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from caf_engine import control  # noqa: E402
from caf_engine.rules import DEFAULT_CONTROL  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(ROOT, "gold_manifest.csv")
OUT_DEFAULT = os.path.join(ROOT, "analisi", "ablation")
# costo misurato per generazione gpt-image-1.5 medium, docs/PIANO_CREDITI_API.md
COST_PER_IMAGE = 0.0645

ELEMENT_WORD = {"bar": "bar", "pie": "slice", "line": "line", "scatter": "point"}
# Bersaglio di categoria delle celle EDIT. La richiesta del corpus e' di categoria
# ("Change only the colour of all bars", "the colour palette of the pie chart"):
# passare un id singolo mette SPC-001 contro la richiesta e lascia SPC-003 a vietare
# tutto il resto. Le etichette ricalcano la richiesta parola per parola.
CATEGORY_LABEL = {"bar": "all bars",
                  "line": "all lines and their points",
                  "pie": "all slices of the pie chart",
                  "scatter": "all points"}
CATEGORY_ID = "ALL"


def element_of(row):
    """Bersaglio e contesto dal manifest, per operazione. Nessun parse semantico.

    DELETE   un solo elemento, l'id del manifest: la richiesta ne nomina uno.
    EDIT     bersaglio di categoria: la richiesta vale per tutti gli elementi.
    GENERATE nessun bersaglio: la richiesta aggiunge elementi che non esistono,
             quindi SPC-001 e SPC-002 non hanno niente da indicare.
    """
    chart = (row.get("chart_type") or "").lower()
    cat = (row.get("category") or "").strip().upper()
    word = ELEMENT_WORD.get(chart, "element")
    tid = (row.get("target_id") or "").strip()
    total = (row.get("total_elements") or "").strip()
    if cat == "GENERATE":
        return [], []
    if cat == "EDIT":
        return ([{"id": CATEGORY_ID, "type": f"all {word}s",
                  "label": CATEGORY_LABEL.get(chart, f"all {word}s"),
                  "position": (f"every {word} in the chart, {total} in total"
                               if total else f"every {word} in the chart"),
                  "attributes": {"chart": row.get("chart_type", ""),
                                 "elements_in_chart": total}}], [CATEGORY_ID])
    if not tid:
        return [], []
    return ([{"id": tid, "type": word, "label": f"the {word} with id {tid}",
              "position": f"{word} {tid} of {total}" if total else f"{word} {tid}",
              "attributes": {"chart": row.get("chart_type", ""),
                             "elements_in_chart": total}}], [tid])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["control", "exec"], default="control")
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--manifest", default=MANIFEST)
    ap.add_argument("--method", choices=["zero", "three", "all"], default="zero")
    a = ap.parse_args()

    csv.field_size_limit(10 ** 9)
    with open(a.manifest, encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if a.method == "all" or (r.get("method") or "").lower() == a.method]
    if not rows:
        return int(bool(print(f"nessun item con method={a.method} nel manifest")))

    os.makedirs(a.out, exist_ok=True)
    # Il braccio `control` resta quello generato il 19 nov: le 11 regole della tesi,
    # senza CAP-005. Togliere la clausola per id, non per posizione, tiene il CSV
    # rigenerabile byte per byte anche se il catalogo cresce di nuovo.
    regole = (DEFAULT_CONTROL if a.arm == "exec"
              else [r for r in DEFAULT_CONTROL if r != "CAP-005"])
    path = os.path.join(a.out, f"{a.arm}_prompts.csv")
    clause_counts, cells = Counter(), Counter()
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pair_id", "chart_type", "category", "target_id", "n_clauses",
                    "clauses", "base_request", "control_prompt"])
        for r in rows:
            elements, targets = element_of(r)
            out = control.build(r.get("prompt_text", ""), targets=targets,
                                elements=elements, rules=regole)
            ids = [c["rule"] for c in out["clauses"]]
            clause_counts.update(ids)
            cells[(r.get("chart_type"), r.get("category"))] += 1
            w.writerow([r.get("pair_id"), r.get("chart_type"), r.get("category"),
                        r.get("target_id"), len(ids), " ".join(ids),
                        out["base"], out["prompt"]])

    print(f"item ({a.method}): {len(rows)}  celle: {len(cells)}")
    sizes = sorted(set(cells.values()))
    print(f"item per cella: {sizes if len(sizes) > 1 else sizes[0]}"
          + ("  (bilanciate)" if len(sizes) == 1 else "  (NON bilanciate)"))
    print("clausole applicate:")
    for rid, n in sorted(clause_counts.items()):
        print(f"  {rid}: {n}/{len(rows)}"
              + ("  (sottoinsieme, solo dove la richiesta nomina un colore)"
                 if rid == "CNA-001" else ""))
    print(f"\nprompt scritti in {os.path.relpath(path, ROOT)}")
    print(f"preventivo del braccio {a.arm}: {len(rows)} generazioni x "
          f"{COST_PER_IMAGE:.4f} $ = {len(rows) * COST_PER_IMAGE:.2f} $")
    print("nessuna chiamata API fatta. La generazione parte solo col si' dell'autore,\n"
          "e il braccio Fix aspetta la validazione del judge (piano 13, decisione 4).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

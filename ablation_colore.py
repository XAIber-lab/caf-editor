#!/usr/bin/env python3
"""Sotto-braccio CNA-001: richieste che nominano un colore. Non spende niente.

    python ablation_colore.py                  # scrive manifest e i due bracci
    python ablation_colore.py --per-encoding 75

Perche' esiste. CNA-001 (Attribute Precision) trasforma il nome di un colore nel suo HEX
esatto, e si attiva solo se la richiesta nomina un colore. Le EDIT del corpus chiedono di
cambiare la palette lasciando la scelta al modello ("Choose colours that are clearly
different"), quindi sui 21.100 item del braccio principale CNA-001 non entra mai e la
precisione sugli attributi di colore resta non misurata. COLOR e' pero' la seconda famiglia
del corpus (35,4% delle coppie zero-shot, 61,3% delle EDIT), quindi vale la pena misurarla.

Il disegno. Due bracci sullo stesso materiale e sulla stessa richiesta riscritta, che
differiscono per **una clausola sola**, come il braccio esecuzione isola CAP-005:

    control   le 11 clausole che entrano anche nel braccio principale, senza CNA-001
    exec      le stesse piu' CNA-001, che qui si attiva perche' il colore e' nominato

La differenza fra i due bracci e' quindi l'effetto di CNA-001 e di nient'altro. Non c'e' un
braccio a richiesta nuda: il confronto nudo contro Control sta gia' nel braccio principale,
su quel materiale.

La riscrittura della richiesta. Dalla richiesta del corpus si toglie la frase che lascia la
scelta al modello e si nomina un colore; tutto il resto, le righe "Do not ...", resta parola
per parola. Il colore viene da una tavolozza fissa, assegnata per cella e per indice con seme
dichiarato, quindi la riscrittura e' rigenerabile.

Limite da dichiarare: la richiesta riscritta e' uno stimolo nuovo, quindi il tasso di errore
COLOR di questi bracci non si confronta con quello del corpus. Qui si misura l'effetto
marginale di CNA-001 su richieste che nominano un colore, non il colore del corpus.
"""
from __future__ import annotations

import argparse
import csv
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from caf_engine import control  # noqa: E402
from caf_engine.rules import DEFAULT_CONTROL  # noqa: E402

csv.field_size_limit(10 ** 9)

ROOT = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(ROOT, "corpus_manifest.csv")
OUT_DEFAULT = os.path.join(ROOT, "analisi", "ablation_colore")
COST_PER_IMAGE = 0.0645
SEED = 20261126

# Tavolozza: nomi che `control.find_colors` riconosce, scelti distanti fra loro e lontani
# dai default di matplotlib, per non chiedere al modello un colore che il chart ha gia'.
TAVOLOZZA = ["magenta", "teal", "gold", "navy", "brown", "violet"]

ELEMENTO = {"bar": "bars", "line": "lines and their points",
            "pie": "slices of the pie chart", "scatter": "points"}

# La frase che lascia la scelta al modello: e' quella che CNA-001 sostituisce.
LIBERA = re.compile(r"^Choose (a )?clearly different.*$|^Choose colours that are clearly "
                    r"different.*$|^Choose a clearly different palette.*$",
                    re.MULTILINE | re.IGNORECASE)


def riscrivi(prompt, chart_type, colore):
    """Nomina il colore e toglie la frase che lasciava la scelta. Il resto resta identico."""
    righe = prompt.split("\n")
    elemento = ELEMENTO.get((chart_type or "").lower(), "elements")
    if righe and righe[0].strip():
        righe[0] = f"Change only the colour of all {elemento} to {colore}."
    testo = "\n".join(righe)
    testo = LIBERA.sub("", testo)
    return re.sub(r"\n{3,}", "\n\n", testo).strip()


def scegli(righe, per_encoding, seme):
    """Campione per encoding, mescolato con seme dichiarato."""
    per_cella = defaultdict(list)
    for r in righe:
        per_cella[r["chart_type"]].append(r)
    rng = random.Random(seme)
    fuori = []
    for chart in sorted(per_cella):
        gruppo = sorted(per_cella[chart], key=lambda x: x["pair_id"])
        rng.shuffle(gruppo)
        fuori.extend(gruppo[:per_encoding])
    return fuori


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=MANIFEST)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--per-encoding", type=int, default=75)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args()

    with open(a.manifest, encoding="utf-8", newline="") as fh:
        righe = [r for r in csv.DictReader(fh)
                 if r.get("category") == "EDIT" and (r.get("method") or "") == "zero"]
    if not righe:
        return int(bool(print("nessuna EDIT zero-shot nel manifest")))
    print(f"EDIT zero-shot nel manifest: {len(righe)}")

    scelte = scegli(righe, a.per_encoding, a.seed)
    os.makedirs(a.out, exist_ok=True)

    # Colore assegnato per posizione dentro l'encoding: rigenerabile, e ogni encoding vede
    # tutta la tavolozza invece di un colore solo.
    contatore = Counter()
    for r in scelte:
        i = contatore[r["chart_type"]]
        contatore[r["chart_type"]] += 1
        r["_colore"] = TAVOLOZZA[i % len(TAVOLOZZA)]
        r["_richiesta"] = riscrivi(r.get("prompt_text", ""), r["chart_type"], r["_colore"])

    # manifest del sotto-braccio: prompt_text e' la richiesta riscritta, che e' quella che
    # il giudice deve vedere.
    campi = ["pair_id", "chart_type", "category", "method", "run_name", "source_image_name",
             "total_elements", "target_id", "before_path", "after_path", "prompt_text",
             "colore", "baseline_output"]
    man = os.path.join(a.out, "colore_manifest.csv")
    with open(man, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campi, extrasaction="ignore")
        w.writeheader()
        for r in scelte:
            fila = dict(r)
            fila["prompt_text"] = r["_richiesta"]
            fila["colore"] = r["_colore"]
            w.writerow(fila)

    for arm, regole in (("control", [x for x in DEFAULT_CONTROL if x != "CNA-001"]),
                        ("exec", list(DEFAULT_CONTROL))):
        path = os.path.join(a.out, f"{arm}_prompts.csv")
        conta = Counter()
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["pair_id", "chart_type", "category", "target_id", "n_clauses",
                        "clauses", "base_request", "control_prompt"])
            for r in scelte:
                word = {"bar": "bar", "pie": "slice", "line": "line",
                        "scatter": "point"}.get(r["chart_type"], "element")
                tid = (r.get("target_id") or "").strip()
                tot = (r.get("total_elements") or "").strip()
                elements, targets = ([], [])
                if tid:
                    elements = [{"id": tid, "type": word,
                                 "label": f"the {word} with id {tid}",
                                 "position": f"{word} {tid} of {tot}" if tot else f"{word} {tid}",
                                 "attributes": {"chart": r["chart_type"],
                                                "elements_in_chart": tot}}]
                    targets = [tid]
                out = control.build(r["_richiesta"], targets=targets, elements=elements,
                                    rules=regole)
                ids = [c["rule"] for c in out["clauses"]]
                conta.update(ids)
                w.writerow([r["pair_id"], r["chart_type"], r["category"], tid, len(ids),
                            " ".join(ids), out["base"], out["prompt"]])
        print(f"\nbraccio {arm}: {len(scelte)} item -> {os.path.relpath(path, ROOT)}")
        for rid, n in sorted(conta.items()):
            print(f"  {rid}: {n}/{len(scelte)}")
        if arm == "exec" and conta.get("CNA-001", 0) != len(scelte):
            print("  ATTENZIONE: CNA-001 non entra su tutti gli item, il disegno non tiene")

    per_chart = Counter(r["chart_type"] for r in scelte)
    print(f"\nmanifest: {os.path.relpath(man, ROOT)}  "
          f"{len(scelte)} item, per encoding {dict(per_chart)}")
    print(f"colori: {dict(Counter(r['_colore'] for r in scelte))}")
    print(f"preventivo dei due bracci: {2 * len(scelte)} generazioni x {COST_PER_IMAGE:.4f} $ "
          f"= {2 * len(scelte) * COST_PER_IMAGE:.2f} $")
    print("\nesempio di richiesta riscritta:")
    print("  " + scelte[0]["_richiesta"][:320].replace("\n", "\n  "))
    print("\nnessuna chiamata API fatta.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Controllo automatico dei prompt composti del braccio CAF. Zero chiamate API.

    python ablation_selftest.py analisi/ablation_corpus/exec_prompts.csv
    python ablation_selftest.py analisi/ablation/exec_prompts.csv analisi/ablation/control_prompts.csv
    python ablation_selftest.py --csv analisi/ablation_corpus_v2/exec_prompts.csv --json fuori.json

Nasce dal difetto trovato il 29 novembre 2026: `element_of` passava il `target_id`
del manifest come unico bersaglio a ogni cella, quindi sulle celle EDIT, dove la
richiesta e' di categoria ("Change only the colour of all bars"), SPC-001 diceva
"the bar with id 1" e SPC-003 vietava di toccare il resto. Il modello riceveva due
ordini incompatibili. Su GENERATE il bersaglio era un elemento esistente mentre la
richiesta ne aggiunge di nuovi.

Quattro controlli, tutti sul prompt composto, nessuno sul giudizio delle immagini:

  C1  richiesta di categoria con bersaglio legato a un id       -> deve essere 0
  C2  GENERATE con un bersaglio                                  -> deve essere 0
  C3  DELETE: l'id di SPC-001 e' quello della richiesta          -> deve coprire tutto
  C4  EDIT: SPC-001 nomina la categoria                          -> deve coprire tutto
  I5  GENERATE con SPC-003 e nessun bersaglio                    -> solo contato

C1 e C2 sono i difetti; C3 e C4 sono controlli positivi, cioe' dicono che la
correzione non ha spento le clausole invece di ripararle. Esce 1 se un controllo
fallisce, cosi' entra in una pipeline.

I5 non fa fallire niente: conta un residuo dichiarato. Senza bersagli, SPC-003
("everything outside the target(s) must remain exactly as in the input image")
resta nel prompt con un insieme di bersagli vuoto. E' quello che la GUI applica
quando il designer non seleziona nulla, quindi il braccio lo tiene; la via per
togliere anche questo e' una regola Avoid sul prompt composto, non una modifica
al motore, e la decide un autore (riquadro T29).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))

# Marche di categoria nella richiesta del designer: "all bars", "every point",
# "the colour palette of the pie chart". Cercate sulla richiesta nuda, non sul
# prompt composto, cosi' le clausole non possono influenzare il verdetto.
CATEGORY_RE = re.compile(r"\b(all|every|each)\b|\bpalette\b", re.I)
# Il bersaglio nominato da SPC-001 e' legato a un id quando lo scrive: "the bar
# with id 1", oppure quando la parentesi di describe_targets contiene un numero.
ID_BOUND_RE = re.compile(r"\bwith id\s+\d+\b|\(\s*\d+\s*\)", re.I)
SPC001_RE = re.compile(
    r"^- Apply the change only to the following target\(s\):\s*(.+?)\.?$",
    re.M)
# L'id che la richiesta nomina, per il controllo positivo di DELETE.
REQ_ID_RE = re.compile(r"\bid\s*=\s*(\d+)", re.I)


def spc001_target(prompt: str) -> str | None:
    """Il testo del bersaglio dentro la clausola SPC-001, se la clausola c'e'."""
    m = SPC001_RE.search(prompt or "")
    return m.group(1).strip() if m else None


def controlla(row: dict) -> list[str]:
    """Gli id dei controlli falliti da questa riga."""
    cat = (row.get("category") or "").strip().upper()
    base = row.get("base_request") or ""
    prompt = row.get("control_prompt") or ""
    clauses = (row.get("clauses") or "").split()
    target = spc001_target(prompt)
    falliti = []

    # C1: la richiesta vale per una categoria, la clausola per un solo id.
    if CATEGORY_RE.search(base) and target and ID_BOUND_RE.search(target):
        falliti.append("C1")
    # C2: non si indica un elemento quando la richiesta ne crea di nuovi.
    if cat == "GENERATE" and ("SPC-001" in clauses or "SPC-002" in clauses):
        falliti.append("C2")
    # C3: su DELETE la clausola deve nominare l'id della richiesta.
    if cat == "DELETE":
        want = REQ_ID_RE.search(base)
        got = re.search(r"\bwith id\s+(\d+)", target or "")
        if not (want and got and want.group(1) == got.group(1)):
            falliti.append("C3")
    # C4: su EDIT la clausola deve nominare la categoria.
    if cat == "EDIT":
        if not (target and CATEGORY_RE.search(target)):
            falliti.append("C4")
    return falliti


def conta_residui(row: dict) -> list[str]:
    """Residui dichiarati: si contano e si riportano, non fanno fallire la passata."""
    cat = (row.get("category") or "").strip().upper()
    clauses = (row.get("clauses") or "").split()
    if cat == "GENERATE" and "SPC-003" in clauses and "SPC-001" not in clauses:
        return ["I5"]
    return []


def passata(path: str) -> dict:
    csv.field_size_limit(10 ** 9)
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    per_check = Counter()
    per_cella = defaultdict(Counter)
    esempi = {}
    for r in rows:
        cella = (r.get("chart_type"), (r.get("category") or "").upper())
        per_cella[cella]["n"] += 1
        for c in controlla(r):
            per_check[c] += 1
            per_cella[cella][c] += 1
            esempi.setdefault(c, r)
        for c in conta_residui(r):
            per_check[c] += 1
    return {"path": path, "righe": len(rows), "per_check": dict(per_check),
            "per_cella": {f"{k[0]}/{k[1]}": dict(v) for k, v in sorted(per_cella.items())},
            "esempi": {c: {"pair_id": r.get("pair_id"),
                           "base": (r.get("base_request") or "")[:120],
                           "spc001": spc001_target(r.get("control_prompt") or "")}
                       for c, r in esempi.items()}}


def stampa(res: dict) -> bool:
    print(f"\n=== {os.path.relpath(res['path'], ROOT)}  ({res['righe']} prompt)")
    ok = True
    for c, testo in (("C1", "richiesta di categoria con bersaglio di un id"),
                     ("C2", "GENERATE con un bersaglio"),
                     ("C3", "DELETE: id di SPC-001 diverso dalla richiesta"),
                     ("C4", "EDIT: SPC-001 non nomina la categoria")):
        n = res["per_check"].get(c, 0)
        print(f"  {c} {testo:<52} {n:>6}" + ("" if n == 0 else "   FALLITO"))
        if n:
            ok = False
            e = res["esempi"][c]
            print(f"       es. {e['pair_id']}")
            print(f"       richiesta: {e['base'].splitlines()[0][:100]}")
            print(f"       SPC-001:   {e['spc001']}")
    i5 = res["per_check"].get("I5", 0)
    print(f"  I5 {'GENERATE con SPC-003 e nessun bersaglio':<52} {i5:>6}"
          + ("   (residuo dichiarato, non un fallimento)" if i5 else ""))
    guasti = {k: v for k, v in res["per_cella"].items() if len(v) > 1}
    if guasti:
        print("  celle con almeno un controllo fallito:")
        for k, v in sorted(guasti.items()):
            print(f"    {k:<18} " + "  ".join(f"{c}={n}" for c, n in sorted(v.items())
                                              if c != "n") + f"   (su {v['n']})")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_pos", nargs="*", help="uno o piu' *_prompts.csv")
    ap.add_argument("--csv", action="append", default=[])
    ap.add_argument("--json", default="", help="scrive il verdetto in JSON")
    a = ap.parse_args()
    paths = list(a.csv_pos) + list(a.csv)
    if not paths:
        print("nessun CSV: passa almeno un *_prompts.csv")
        return 2
    out, ok = [], True
    for p in paths:
        if not os.path.exists(p):
            print(f"manca {p}")
            return 2
        res = passata(p)
        out.append(res)
        ok = stampa(res) and ok
    print("\nverdetto: " + ("tutti i controlli passano" if ok
                            else "almeno un controllo FALLITO"))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=2, ensure_ascii=False)
        print(f"verdetto scritto in {os.path.relpath(a.json, ROOT)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

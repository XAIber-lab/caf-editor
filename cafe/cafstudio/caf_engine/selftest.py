# COPIA GENERATA da caf_engine/ sul branch main: non modificarla qui.
# Si rigenera con `python sync_caf_engine.py --write` dalla repo di lavoro.
# La fonte di verita' del motore CAF, e dei suoi test, sta su main.


"""Controlli del motore CAF: python -m caf_engine.selftest

Verifica quello che deve restare vero perche' GUI e ablation misurino la stessa cosa:
la tassonomia coincide con `crowd_app`, il catalogo ha le 23 regole (le 22 della tesi
piu' CAP-005, aggiunta il 20 nov 2026 dall'audit), ogni
famiglia ha una correzione, Control aggiunge le clausole attese e Avoid alza l'avviso
sulla frase che il form dello studio utente detta ai partecipanti.

Esce con 1 al primo controllo che fallisce.
"""
from __future__ import annotations

import sys

from . import avoid, control, rules, taxonomy
from .fix import FIX_MAP

PASS, FAIL = [], []


def check(name, condition, detail=""):
    (PASS if condition else FAIL).append(name)
    print(f"  {'ok  ' if condition else 'NO  '}{name}" + (f": {detail}" if detail else ""))


def main() -> int:
    print("tassonomia")
    check("otto famiglie", len(taxonomy.CODES) == 8, f"{len(taxonomy.CODES)}")
    check("una etichetta per codice",
          all(c in taxonomy.LABEL for c in taxonomy.CODES))
    check("una domanda per codice",
          all(taxonomy.QUESTION.get(c) for c in taxonomy.CODES))
    try:
        from crowd_app.taxonomy import FAMILIES as crowd
        check("fonte = crowd_app", taxonomy.SOURCE == "crowd_app", taxonomy.SOURCE)
        check("codici identici a crowd_app",
              [f["code"] for f in crowd] == taxonomy.CODES)
        check("domande identiche a crowd_app",
              all(f["question_en"] == taxonomy.QUESTION[f["code"]] for f in crowd))
        from .taxonomy import _FALLBACK_QUESTIONS as fb
        drift = [c for c in taxonomy.CODES if fb.get(c) != taxonomy.QUESTION[c]]
        check("copia di riserva allineata", not drift, ", ".join(drift))
    except ImportError:
        print("  --  crowd_app non importabile: confronto saltato")

    print("\ncatalogo delle regole")
    check("23 regole", len(rules.ALL) == 23, str(len(rules.ALL)))
    check("12 Control, 6 Avoid, 5 Fix",
          (len(rules.CONTROL), len(rules.AVOID), len(rules.FIX)) == (12, 6, 5),
          f"{len(rules.CONTROL)}, {len(rules.AVOID)}, {len(rules.FIX)}")
    check("CAP-005 e' la clausola di esecuzione, assente dalla tesi",
          rules.ALL.get("CAP-005", {}).get("name") == "Execution Mandate")
    check("ogni Control ha una clausola",
          all(r.get("clause") for r in rules.CONTROL))
    check("id unici", len(rules.ALL) == len(rules.CONTROL) + len(rules.AVOID)
          + len(rules.FIX))

    print("\nfix")
    check("una correzione per ogni famiglia",
          all(FIX_MAP.get(c) for c in taxonomy.CODES),
          ", ".join(c for c in taxonomy.CODES if not FIX_MAP.get(c)))
    check("NOACT ha la sua correzione", bool(FIX_MAP.get("NOACT")))
    check("NOACT ha anche una prevenzione (CAP-005)",
          "CAP-005" in rules.DEFAULT_CONTROL)
    senza = [c for c in taxonomy.CODES
             if not rules.PREVENT.get(c, {}).get("control")]
    check("ogni famiglia ha una prevenzione Control", not senza, ", ".join(senza))
    ignoti = [r for c in rules.PREVENT.values()
              for r in c["control"] + c["avoid"] if r not in rules.ALL]
    check("le regole citate nella prevenzione esistono", not ignoti,
          ", ".join(ignoti))

    print("\ncontrol")
    plain = control.build("make the first bar red", rules=[])
    check("senza regole il prompt e' la richiesta", plain["prompt"] == plain["base"])
    full = control.build("make the first bar red")
    ids = [c["rule"] for c in full["clauses"]]
    check("SPC-003 vincola cio' che non va toccato", "SPC-003" in ids, ", ".join(ids))
    check("CNA-001 traduce il colore in HEX",
          any("#E53935" in c["text"] for c in full["clauses"]))
    one_off = control.build("make the first bar red",
                            rules=[r for r in rules.DEFAULT_CONTROL if r != "SPC-003"])
    check("spegnere SPC-003 toglie la clausola",
          "SPC-003" not in [c["rule"] for c in one_off["clauses"]])
    with_target = control.build(
        "make it red", targets=["e1"],
        elements=[{"id": "e1", "type": "bar", "label": "January", "position": "left"}])
    check("SPC-001 nomina il bersaglio",
          any("January" in c["text"] for c in with_target["clauses"]))

    print("\navoid")
    # la frase che il form dello studio utente detta nel Task 3
    study = avoid.lint("make it pop a bit and highlight the important part")
    codes = sorted({w["rule"] for w in study})
    check("la frase del Task 3 alza almeno un avviso", bool(study), ", ".join(codes))
    check("e' AVA-001", "AVA-001" in codes, ", ".join(codes))
    check("una richiesta precisa non alza avvisi",
          not avoid.lint("Change the color of bar January to #E53935"),
          ", ".join(w["rule"] for w in
                    avoid.lint("Change the color of bar January to #E53935")))
    check("il riferimento senza limite e' CBE-001",
          "CBE-001" in {w["rule"] for w in avoid.lint("make it like the other one")})

    print(f"\n{len(PASS)}/{len(PASS) + len(FAIL)} controlli passati")
    if FAIL:
        print("da sistemare: " + ", ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Run ledger: every experiment leaves one row, so the paper cites measurements.

    python registro.py                 # stampa il registro
    python registro.py --totali        # spesa per blocco e totale

Gli script non chiedono niente a nessuno: `evaluate_outputs.py`, `tenuta_judge.py` e
`probe_costi_api.py` chiamano `registro.append(...)` a fine run e la riga finisce in
`docs/registro_run.csv`, che sta in git. Serve a due cose che a tre settimane dalla
submission non si possono improvvisare: sapere quanto si e' speso, e poter scrivere nel
paper "N coppie, modello M, QWK X" sapendo da quale run e da quale CSV vengono.

Una riga = una run. Le metriche di merito (QWK, alfa, accordo) NON stanno qui: stanno
nei CSV delle analisi, e qui c'e' la colonna `uscita` che dice dove. Qui stanno il
quando, il cosa, il quanto e il commit, cioe' le coordinate per ritrovare il resto.
"""
import argparse
import csv
import os
import subprocess
import time
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "docs", "registro_run.csv")
CAMPI = ["quando", "blocco", "script", "backend", "modello", "shot", "prompt_version",
         "n_item", "chiamate", "tok_in", "tok_cached", "tok_out", "costo_usd",
         "secondi", "uscita", "fingerprint", "commit", "note"]


def commit_corrente():
    try:
        out = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        sha = out.stdout.strip()
        dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain"],
                               capture_output=True, text=True, timeout=20).stdout.strip()
        return f"{sha}{'+modifiche' if dirty else ''}" if sha else ""
    except Exception:
        return ""


def append(blocco, script, uscita, **kw):
    """Aggiunge una riga. Non solleva mai: una run non deve morire per il registro."""
    try:
        row = {c: "" for c in CAMPI}
        row.update(quando=datetime.now().strftime("%Y-%m-%d %H:%M"), blocco=blocco,
                   script=script, uscita=uscita, commit=commit_corrente())
        for k, v in kw.items():
            if k in row and v is not None:
                row[k] = round(v, 5) if isinstance(v, float) else v
        os.makedirs(os.path.dirname(PATH), exist_ok=True)
        nuovo = not os.path.exists(PATH)
        with open(PATH, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=CAMPI)
            if nuovo:
                w.writeheader()
            w.writerow(row)
        return PATH
    except Exception as e:                                  # pragma: no cover
        print(f"[registro] riga non scritta: {type(e).__name__}: {e}")
        return None


def da_spend(blocco, script, uscita, spend, secondi=None, **kw):
    """Scorciatoia per chi usa `evaluate_outputs.SPEND`."""
    return append(blocco, script, uscita, chiamate=spend.get("calls"),
                  tok_in=spend.get("tok_in"), tok_cached=spend.get("cached"),
                  tok_out=spend.get("tok_out"), costo_usd=spend.get("cost"),
                  secondi=None if secondi is None else round(secondi), **kw)


def leggi():
    if not os.path.exists(PATH):
        return []
    with open(PATH, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--totali", action="store_true")
    args = ap.parse_args()
    rows = leggi()
    if not rows:
        print(f"registro vuoto ({PATH})")
        return
    if args.totali:
        tot = {}
        for r in rows:
            tot.setdefault(r["blocco"] or "(senza blocco)", [0, 0.0])
            tot[r["blocco"] or "(senza blocco)"][0] += 1
            tot[r["blocco"] or "(senza blocco)"][1] += float(r["costo_usd"] or 0)
        print(f"{'blocco':28} {'run':>4} {'$':>9}")
        for b, (n, c) in sorted(tot.items()):
            print(f"{b:28} {n:4} {c:9.2f}")
        print(f"{'TOTALE':28} {len(rows):4} "
              f"{sum(float(r['costo_usd'] or 0) for r in rows):9.2f}")
        return
    cols = ["quando", "blocco", "modello", "shot", "n_item", "chiamate", "costo_usd",
            "uscita"]
    print(" ".join(f"{c:<16}" for c in cols))
    for r in rows:
        print(" ".join(f"{str(r.get(c, ''))[:15]:<16}" for c in cols))
    print(f"\n{len(rows)} run, "
          f"${sum(float(r['costo_usd'] or 0) for r in rows):.2f} in tutto. {PATH}")


if __name__ == "__main__":
    main()

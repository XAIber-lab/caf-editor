"""Ristampa i link delle sessioni, o li riscrive su un indirizzo nuovo.

    python link_sessioni.py                                  # i link come stanno nel CSV
    python link_sessioni.py --base-url https://xxx.lhr.life  # cambia l'indirizzo e li riscrive
    python link_sessioni.py --only P02,P03                   # solo questi codici

Serve quando il tunnel cade in mezzo a una seduta: l'indirizzo pubblico e' effimero, i
progetti no. `prepara_studio.py` ricreerebbe i progetti (e ripagherebbe il parse del
mockup); questo script tocca solo la colonna `link` di `data/studio_assegnazioni.csv`, che
resta l'unica mappa fra codice partecipante, sessione, condizione e progetto.

La chiave dello studio arriva da `config.STUDY_KEY`, come in `prepara_studio.py`: i link la
portano in coda, quindi non si pubblicano e non si mettono nel questionario.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from cafstudio import config  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="", help="il nuovo indirizzo; vuoto = non cambiare")
    ap.add_argument("--only", default="", help="solo questi codici, per esempio P02,P03")
    a = ap.parse_args()

    path = config.DATA_DIR / "studio_assegnazioni.csv"
    if not path.exists():
        print(f"manca {path}: lancia prima prepara_studio.py")
        return 1
    with open(path, encoding="utf-8", newline="") as fh:
        righe = list(csv.DictReader(fh))

    solo = {c.strip().upper() for c in a.only.split(",") if c.strip()}
    base = a.base_url.rstrip("/")
    coda = f"?k={config.STUDY_KEY}" if config.STUDY_KEY else ""
    cambiate = 0
    for r in righe:
        if solo and r["partecipante"].upper() not in solo:
            continue
        if base and r["progetto"]:
            r["link"] = f"{base}/p/{r['progetto']}{coda}"
            cambiate += 1

    if cambiate:
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(righe[0]))
            w.writeheader()
            w.writerows(righe)

    for r in righe:
        if solo and r["partecipante"].upper() not in solo:
            continue
        print(f"{r['partecipante']:5} sessione {r['sessione']}  {r['condizione']:9} "
              f"{r['mockup']:6} {r['link']}")
    if cambiate:
        print(f"\nlink riscritti: {cambiate} in {path}")
    if not config.STUDY_KEY:
        print("ATTENZIONE: STUDY_KEY non impostata, chiunque abbia l'indirizzo entra.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

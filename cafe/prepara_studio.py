"""Prepara le sessioni dello studio utente: due progetti per partecipante e i link.

    python prepara_studio.py --dry-run                 # mostra l'assegnazione, non crea niente
    python prepara_studio.py --participants 4          # crea gli 8 progetti e stampa i link
    python prepara_studio.py --base-url https://xxx.trycloudflare.com
    python prepara_studio.py --participants 3 --only P02,P03   # senza ricreare P01

Disegno: `docs/PROTOCOLLO_USER_STUDY.md` sezioni 2 e 9. Ogni partecipante fa entrambe le
condizioni, su due mockup diversi, e le quattro combinazioni di ordine e mockup escono una
per partecipante:

    P01  sessione 1 caf/bar       sessione 2 baseline/pie
    P02  sessione 1 baseline/bar  sessione 2 caf/pie
    P03  sessione 1 caf/pie       sessione 2 baseline/bar
    P04  sessione 1 baseline/pie  sessione 2 caf/bar

Il codice dispari comincia con `caf`, il pari con `baseline`, come dice il protocollo, e il
mockup si incrocia con l'ordine, cosi' la condizione non si confonde col grafico. Oltre il
quarto partecipante le combinazioni si ripetono in ordine, e il CSV dice quale.

Scrive `data/studio_assegnazioni.csv` (partecipante, sessione, condizione, mockup, id del
progetto, link) e lo ristampa a video: e' il foglio da tenere aperto durante le sessioni.
L'ordine delle sessioni non si legge dai log, quindi questo file e' l'unica fonte. Senza
`--only` il file si riscrive da zero e i progetti di tutti i codici nascono di nuovo: a
studio aperto si usa `--only`, che lascia intatte le righe di chi ha gia' fatto la sua
sessione.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from cafstudio import config, service, store  # noqa: E402

MOCKUPS = {"bar": ROOT / "samples" / "bar.png", "pie": ROOT / "samples" / "pie.png"}


def assegnazione(indice):
    """(condizione, mockup) delle due sessioni del partecipante `indice`, da 1."""
    i = (indice - 1) % 4
    prima_caf = i % 2 == 0                      # codice dispari: caf per primo
    mockup_1 = "bar" if i < 2 else "pie"
    mockup_2 = "pie" if mockup_1 == "bar" else "bar"
    c1 = "caf" if prima_caf else "baseline"
    c2 = "baseline" if prima_caf else "caf"
    return [(1, c1, mockup_1), (2, c2, mockup_2)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--participants", type=int, default=4)
    ap.add_argument("--only", default="",
                    help="solo questi codici, per esempio P02,P03: gli altri non si "
                         "ricreano e le loro righe del CSV restano come sono")
    ap.add_argument("--base-url", default="http://127.0.0.1:5000",
                    help="l'indirizzo che vede il partecipante (il tunnel, non localhost)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    mancanti = [m for m, p in MOCKUPS.items() if not p.exists()]
    if mancanti:
        print("manca il mockup: " + ", ".join(mancanti)
              + "\nlancia prima `python samples/make_samples.py`")
        return 1

    base = a.base_url.rstrip("/")
    chiave = config.STUDY_KEY
    coda = f"?k={chiave}" if chiave else ""
    solo = {c.strip().upper() for c in a.only.split(",") if c.strip()}
    righe = []
    for n in range(1, a.participants + 1):
        codice = f"P{n:02d}"
        if solo and codice not in solo:
            continue
        for sessione, condizione, mockup in assegnazione(n):
            pid = ""
            if not a.dry_run:
                st = service.create_project(MOCKUPS[mockup].read_bytes(),
                                            f"{codice} session {sessione} ({mockup})",
                                            condizione, codice)
                pid = st["id"]
                store.log(pid, "study_prepared", participant=codice, session=sessione,
                          condition=condizione, mockup=mockup)
            righe.append({"partecipante": codice, "sessione": sessione,
                          "condizione": condizione, "mockup": mockup, "progetto": pid,
                          "link": f"{base}/p/{pid}{coda}" if pid else ""})

    print(f"{'cod':5} {'ses':3} {'condizione':10} {'mockup':6} link")
    for r in righe:
        print(f"{r['partecipante']:5} {r['sessione']:<3} {r['condizione']:10} "
              f"{r['mockup']:6} {r['link'] or '(dry run)'}")

    # Le quattro combinazioni del protocollo: quale condizione viene per prima, e su
    # quale mockup cade la condizione caf.
    per_persona = {}
    for r in righe:
        v = per_persona.setdefault(r["partecipante"], {})
        if r["sessione"] == 1:
            v["prima"] = r["condizione"]
        if r["condizione"] == "caf":
            v["mockup_caf"] = r["mockup"]
    coperte = {(v.get("prima"), v.get("mockup_caf")) for v in per_persona.values()}
    print(f"\ncombinazioni ordine-mockup distinte: {len(coperte)} su 4, "
          f"con {len(per_persona)} partecipanti")
    if a.dry_run:
        print("dry run: nessun progetto creato.")
        return 0

    out = config.DATA_DIR / "studio_assegnazioni.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    # Il CSV e' l'unica mappa fra codice, sessione, condizione e progetto: le righe dei
    # partecipanti che questo lancio non ha ricreato si tengono come sono.
    tenute = []
    if solo and out.exists():
        with open(out, encoding="utf-8", newline="") as fh:
            tenute = [r for r in csv.DictReader(fh)
                      if (r.get("partecipante") or "").upper() not in solo]
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(righe[0]))
        w.writeheader()
        w.writerows(tenute + righe)
    if tenute:
        print(f"righe tenute dai lanci precedenti: {len(tenute)}")
    print(f"\nassegnazione scritta in {out}")
    modo = "MOCK, nessun costo" if config.MOCK else "API vera, ogni generazione costa"
    print(f"modalita': {modo}   cap per progetto: "
          f"{config.MAX_IMAGES_PER_PROJECT} generazioni")
    if not chiave:
        print("ATTENZIONE: STUDY_KEY non impostata, chiunque abbia l'indirizzo entra.")
    print(f"progetti creati: {len(righe)}, {len(per_persona)} partecipanti x 2")
    return 0


if __name__ == "__main__":
    sys.exit(main())

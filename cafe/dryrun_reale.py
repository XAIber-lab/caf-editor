"""Dry run col modello VERO, su un progetto a parte e con un tetto basso di spesa.

    python dryrun_reale.py            # circa 0,13 $: tetto di 4 generazioni

`run_dryrun.py` forza la modalita' mock, quindi non dice niente sui tempi veri, sul
parse degli Elements e sulle famiglie che il controllo trova davvero. Questo invece
chiama l'API, ma su `data_dryrun_reale/` e con `MAX_IMAGES_PER_PROJECT` basso, cosi' la
spesa e' limitata dal codice e non dalla mia attenzione. I progetti dello studio in
`data/` non vengono toccati.

Che cosa verifica, nell'ordine del protocollo sez. 8:
  - il mockup si carica e gli Elements si contano;
  - Avoid alza gli avvisi attesi su una richiesta vaga, e nessuno su una precisa;
  - una generazione vera funziona, e si misura **quanto tempo** prende;
  - il controllo restituisce un punteggio e le famiglie vere;
  - Fix propone una correzione e la applica;
  - stato ed eventi finiscono su disco, che e' da dove viene l'analisi.

Dove si leggono le cose, perche' al primo giro le ho cercate nei posti sbagliati e lo
script ha detto "accuracy None" mentre `events.jsonl` registrava regolarmente accuracy 3
e famiglia COLOR: le varianti stanno in `state["versions"]` (non "variants"), il
punteggio in `versions[vid]["checks"]`, le immagini pagate in `state["paid_images"]`, e
la cartella del progetto e' `DATA_DIR/projects/<pid>` (non `DATA_DIR/<pid>`).
"""
import io
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ["DATA_DIR"] = str(ROOT / "data_dryrun_reale")
os.environ["MAX_IMAGES_PER_PROJECT"] = os.environ.get("TETTO", "4")

from cafstudio import config, service, store                       # noqa: E402

RICHIESTA_VAGA = "make the chart look better and more modern"
RICHIESTA_VERA = "Change the color of the bar with id=2 to #1f77b4."


def riga(ok, testo):
    print(f"  {'ok ' if ok else 'NO '} {testo}")
    return bool(ok)


def main():
    assert not config.MOCK, "MOCK attivo: manca OPENAI_API_KEY in .env"
    print(f"modello {config.IMAGE_MODEL}, tetto {config.MAX_IMAGES_PER_PROJECT} "
          f"generazioni, dati in {config.DATA_DIR.name}")
    esiti = []

    raw = (ROOT / "samples" / "bar.png").read_bytes()
    t0 = time.time()
    st = service.create_project(raw, "dry run reale", "caf", "DRYRUN")
    n_el = len(st.get("elements") or [])
    esiti.append(riga(n_el > 0, f"mockup caricato e Elements contati: {n_el} "
                                f"({time.time() - t0:.1f} s)"))

    avvisi = service.lint(st, RICHIESTA_VAGA)
    codici = [a.get("rule") if isinstance(a, dict) else a for a in avvisi]
    esiti.append(riga(len(avvisi) > 0, f"Avoid sulla richiesta vaga: {codici}"))
    esiti.append(riga(len(service.lint(st, RICHIESTA_VERA)) == 0,
                      "nessun avviso sulla richiesta precisa"))

    t0 = time.time()
    vids = service.generate(st, RICHIESTA_VERA, targets=[2], n=1)
    dt = time.time() - t0
    esiti.append(riga(len(vids) == 1, f"generazione vera: {len(vids)} variante in "
                                      f"{dt:.1f} s"))

    st = service.get(st["id"])
    var = (st.get("versions") or {}).get(vids[0], {})
    chk = var.get("checks") or {}
    acc = chk.get("accuracy")
    fam = chk.get("flags") or chk.get("families") or []
    esiti.append(riga(acc is not None, f"controllo: accuracy {acc} di 4, famiglie {fam}"))

    prop = var.get("proposals") or []
    if prop:
        pid0 = prop[0].get("id") if isinstance(prop[0], dict) else prop[0]
        t0 = time.time()
        try:
            nuovo = service.apply_fix(st, vids[0], pid0)
            esiti.append(riga(bool(nuovo), f"Fix applicato ({time.time() - t0:.1f} s)"))
        except Exception as exc:                                   # noqa: BLE001
            esiti.append(riga(False, f"Fix fallito: {exc}"))
    else:
        esiti.append(riga(acc == 4, "nessuna proposta di Fix: atteso solo se accuracy e' 4"))

    st = service.get(st["id"])
    ev = store.project_dir(st["id"]) / "events.jsonl"
    tipi = []
    if ev.exists():
        import json
        tipi = [json.loads(l).get("type") for l in io.open(ev, encoding="utf-8")]
    esiti.append(riga("checked" in tipi,
                      f"events.jsonl: {len(tipi)} righe, tipi {tipi}"))

    usate = int(st.get("paid_images") or 0)
    print(f"\nimmagini pagate: {usate}, costo {usate * 0.0642:.2f} $")
    print(f"{sum(esiti)}/{len(esiti)} controlli passati")
    return 0 if all(esiti) else 1


if __name__ == "__main__":
    raise SystemExit(main())

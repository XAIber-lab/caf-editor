#!/usr/bin/env python3
"""Generazione dei bracci dell'ablation CAF. Questo script spende.

    python ablation_run.py --arm control --dry-run     # niente API, verifica tutto
    python ablation_run.py --arm control --limit 2     # prova dal vivo, 0,13 $
    python ablation_run.py --arm control               # 216 generazioni, 13,93 $
    python ablation_run.py --arm exec                  # 216 generazioni, 13,93 $
    python ablation_run.py --arm drift                 # 36 generazioni, 2,32 $

Sul corpus intero, non sul solo gold:

    python corpus_manifest.py                           # 42.190 righe, celle interlacciate
    python ablation_caf.py --arm exec --manifest corpus_manifest.csv         --method zero --out analisi/ablation_corpus     # prompt, zero chiamate
    python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero         --out analisi/ablation_corpus --workers 12 --budget 1500 --stop-at "2026-12-01 09:00"

Tre condizioni di arresto, dichiarate prima della run e scritte nel CSV: il tetto di spesa
(`--budget`), l'ora (`--stop-at`) e il tasso di errore (`--max-error-rate`). Chi si ferma
lascia un prefisso bilanciato per cella, perche' il manifest e' interlacciato, e riparte
con lo stesso comando: un item con il PNG gia' scritto viene saltato.

Disegno e preventivi: `docs/PROTOCOLLO_ABLATION_CAF.md`. I prompt del braccio Control
li costruisce `ablation_caf.py` col motore di `caf_engine/`, lo stesso che usa la GUI.

Bracci:
  control  richiesta del corpus piu' le clausole Control, sui 216 item zero-shot del gold.
  drift    richiesta nuda su 36 item (3 per cella), per misurare se il modello e' cambiato
           dal marzo 2026, quando furono generati gli AFTER che fanno da baseline. Senza
           questo controllo una differenza fra bracci puo' essere deriva del modello.

Percorso di generazione identico al corpus (`bulk_runs/*/run_config.json`): gpt-image-1.5,
1024x1024, quality medium, tool image_generation guidato da gpt-4.1-mini, padding e
ripristino dell'aspetto originale. Cambiarlo romperebbe il confronto.

La run e' resumabile: un item con il PNG gia' scritto e non vuoto viene saltato.
"""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import os
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import registro  # noqa: E402
from bulk_zero_three_safe import (  # noqa: E402
    build_client,
    call_with_retry,
    edit_with_responses_tool,
    prepare_padded_input,
    restore_original_aspect,
)

ROOT = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(ROOT, "gold_manifest.csv")
OUT_DEFAULT = os.path.join(ROOT, "analisi", "ablation")

# configurazione del corpus, da bulk_runs/bulk_seq_000200/run_config.json
MODEL_IMAGE = "gpt-image-1.5"
MODEL_TOOL = "gpt-4.1-mini"
IMAGE_SIZE = "1024x1024"
IMAGE_QUALITY = "medium"
MAX_RETRIES = 4
RETRY_BASE = 2.0
COST_PER_IMAGE = 0.0645          # misurato, docs/costi_api.csv
DRIFT_PER_CELL = 3               # protocollo 6

CAMPI = ["pair_id", "arm", "chart_type", "category", "method", "target_id",
         "clauses", "prompt", "out_path", "seconds", "error"]


def leggi_manifest(path, method="zero"):
    csv.field_size_limit(10 ** 9)
    with open(path, encoding="utf-8", newline="") as fh:
        return [r for r in csv.DictReader(fh)
                if method == "all" or (r.get("method") or "").lower() == method]


def item_control(out_dir, arm="control", manifest=None, method="zero"):
    """Item di un braccio Control: prompt dal CSV di ablation_caf.py, BEFORE dal manifest."""
    path = os.path.join(out_dir, f"{arm}_prompts.csv")
    if not os.path.exists(path):
        raise SystemExit(f"manca {path}: lancia prima "
                         f"`python ablation_caf.py --arm {arm}`")
    csv.field_size_limit(10 ** 9)
    with open(path, encoding="utf-8", newline="") as fh:
        prompts = {r["pair_id"]: r for r in csv.DictReader(fh)}
    out = []
    for r in leggi_manifest(manifest or MANIFEST, method):
        p = prompts.get(r["pair_id"])
        if not p:
            continue
        out.append({"row": r, "prompt": p["control_prompt"], "clauses": p["clauses"]})
    return out


def item_drift(manifest=None, method="zero", n_cella=None):
    """Item del controllo di deriva: per_cella per cella, scelta deterministica.

    Il controllo del 20 novembre usa DRIFT_PER_CELL = 3. Il controllo del 27
    novembre ne vuole di piu' per stringere l'intervallo, quindi il numero si
    passa; il default non cambia, cosi' il vecchio comando resta riproducibile.
    """
    n_cella = DRIFT_PER_CELL if n_cella is None else n_cella
    per_cella = defaultdict(list)
    for r in sorted(leggi_manifest(manifest or MANIFEST, method),
                    key=lambda x: x["pair_id"]):
        per_cella[(r["chart_type"], r["category"])].append(r)
    out = []
    for _, righe in sorted(per_cella.items()):
        for r in righe[:n_cella]:
            out.append({"row": r, "prompt": r.get("prompt_text", ""), "clauses": ""})
    return out


def percorso_png(out_dir, arm, row):
    d = os.path.join(out_dir, arm, (row.get("method") or "zero"),
                     row["chart_type"], row["category"])
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{row['pair_id']}.png")


def fatto(path):
    return os.path.exists(path) and os.path.getsize(path) > 32


def genera(client, before_path, prompt, out_path):
    """Genera e ripristina l'aspetto originale. I byte pagati si scrivono su disco
    prima del ritaglio: se il ritaglio fallisce, la generazione non e' persa."""
    padded, meta = prepare_padded_input(Path(before_path), (1024, 1024))
    try:
        def _chiama():
            return edit_with_responses_tool(
                client=client, image_path=padded, prompt=prompt,
                image_model=MODEL_IMAGE, image_size=IMAGE_SIZE,
                image_tool_model=MODEL_TOOL, image_quality=IMAGE_QUALITY)
        b64 = call_with_retry(_chiama, MAX_RETRIES, RETRY_BASE)
        raw = base64.b64decode(b64)
        grezzo = Path(str(out_path) + ".1024.png")
        grezzo.write_bytes(raw)
        restore_original_aspect(raw, meta, Path(out_path))
    finally:
        try:
            os.unlink(padded)
        except OSError:
            pass


def _ora(s):
    """Orario di arresto, come `2026-12-01 09:00`."""
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M") if s else None


def _attendi_uno(futuri):
    """Aspetta che uno dei futuri finisca e restituisce (finito, ancora in volo)."""
    for f in as_completed(futuri):
        f.result()
        return f, futuri - {f}
    return None, set()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["control", "exec", "drift", "fix"],
                    required=True)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--manifest", default=MANIFEST,
                    help="gold_manifest.csv (default) oppure corpus_manifest.csv")
    ap.add_argument("--method", choices=["zero", "three", "all"], default="zero")
    ap.add_argument("--limit", type=int, default=0, help="solo i primi N item")
    ap.add_argument("--category", default="",
                    help="una o piu' operazioni separate da virgola (EDIT,GENERATE): "
                         "serve a rigenerare solo le celle che lo richiedono, "
                         "tenendo le altre dal braccio precedente")
    ap.add_argument("--workers", type=int, default=1,
                    help="richieste in parallelo; 1 e' il comportamento storico")
    ap.add_argument("--budget", type=float, default=0.0,
                    help="tetto di spesa in dollari: la run si ferma sopra")
    ap.add_argument("--stop-at", default="",
                    help="orario di arresto, formato 2026-12-01 09:00")
    ap.add_argument("--max-error-rate", type=float, default=10.0,
                    help="percentuale di errori oltre la quale la run si ferma")
    ap.add_argument("--input-col", default="before_path",
                    help="colonna del manifest con l'immagine di partenza; il "
                         "braccio fix corregge l'output del braccio CAF, quindi "
                         "passa input_path")
    ap.add_argument("--drift-per-cell", type=int, default=None,
                    help=f"braccio drift: quanti item per cella, default {DRIFT_PER_CELL}")
    ap.add_argument("--blocco", default="P2 ablation",
                    help="blocco del registro delle run; le run del rinforzo del "
                         "30 novembre vanno in 'P3 rinforzo', cosi' il tetto di "
                         "spesa di quella fase si legge da solo")
    ap.add_argument("--dry-run", action="store_true",
                    help="verifica item, prompt e percorsi senza chiamare l'API")
    a = ap.parse_args()

    stop_at = _ora(a.stop_at)
    items = (item_drift(a.manifest, a.method, a.drift_per_cell) if a.arm == "drift"
             else item_control(a.out, a.arm, a.manifest, a.method))
    if a.category:
        voluti = {c.strip().upper() for c in a.category.split(",") if c.strip()}
        items = [i for i in items
                 if (i["row"].get("category") or "").upper() in voluti]
    if a.limit:
        items = items[:a.limit]
    celle = Counter((i["row"]["chart_type"], i["row"]["category"],
                     i["row"].get("method", "")) for i in items)
    def _ingresso(r):
        return r.get(a.input_col) or r["before_path"]

    mancanti = [i for i in items if not os.path.exists(_ingresso(i["row"]))]
    da_fare = [i for i in items
               if not fatto(percorso_png(a.out, a.arm, i["row"]))]

    dim = sorted(set(celle.values()))
    print(f"braccio {a.arm}: {len(items)} item, {len(celle)} celle, "
          f"{dim if len(dim) > 1 else dim[0]} per cella")
    print(f"manifest: {os.path.relpath(a.manifest, ROOT)}  regime: {a.method}"
          + (f"  operazioni: {a.category.upper()}" if a.category else ""))
    print(f"immagini di partenza mancanti ({a.input_col}): {len(mancanti)}")
    print(f"gia' generati: {len(items) - len(da_fare)}  da generare: {len(da_fare)}")
    preventivo = len(da_fare) * COST_PER_IMAGE
    print(f"preventivo: {len(da_fare)} x {COST_PER_IMAGE:.4f} $ = {preventivo:.2f} $")
    if a.budget:
        print(f"tetto di spesa: {a.budget:.2f} $ "
              f"({int(a.budget / COST_PER_IMAGE)} immagini)")
    if stop_at:
        print(f"arresto all'ora: {stop_at:%Y-%m-%d %H:%M}")
    print(f"paralleli: {a.workers}")
    if mancanti:
        print("manca il BEFORE di: " + ", ".join(i["row"]["pair_id"] for i in mancanti[:5]))
        return 1
    if a.dry_run:
        if items:
            i = items[0]
            print(f"\nesempio, {i['row']['pair_id']} ({i['clauses'] or 'nessuna clausola'}):")
            print("  " + i["prompt"][:400].replace("\n", "\n  "))
        print("\nnessuna chiamata API fatta.")
        return 0
    if not da_fare:
        print("niente da fare.")
        return 0

    load = __import__("dotenv").load_dotenv
    load(os.path.join(ROOT, ".env"))
    if not os.getenv("OPENAI_API_KEY"):
        print("manca OPENAI_API_KEY in .env")
        return 1
    client = build_client()

    res_path = os.path.join(a.out, f"{a.arm}_results.csv")
    os.makedirs(a.out, exist_ok=True)
    nuovo = not os.path.exists(res_path)
    t0 = time.time()
    stato = {"fatti": 0, "errori": 0, "fermato": ""}
    lock = threading.Lock()

    def _ferma_se_serve():
        """Le tre condizioni, lette prima di mandare la richiesta successiva."""
        if a.budget and stato["fatti"] * COST_PER_IMAGE >= a.budget:
            return f"tetto di spesa: {stato['fatti'] * COST_PER_IMAGE:.2f} $"
        if stop_at and dt.datetime.now() >= stop_at:
            return f"ora di arresto: {stop_at:%Y-%m-%d %H:%M}"
        visti = stato["fatti"] + stato["errori"]
        if visti >= 50 and 100.0 * stato["errori"] / visti > a.max_error_rate:
            return (f"errori al {100.0 * stato['errori'] / visti:.1f}% "
                    f"su {visti}, sopra il {a.max_error_rate:.0f}%")
        return ""

    with open(res_path, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPI)
        if nuovo:
            w.writeheader()

        def _lavora(i):
            r = i["row"]
            with lock:
                if stato["fermato"]:
                    return None
            out_path = percorso_png(a.out, a.arm, r)
            t = time.time()
            err = ""
            try:
                genera(client, _ingresso(r), i["prompt"], out_path)
            except Exception as exc:          # noqa: BLE001
                err = f"{type(exc).__name__}: {exc}"[:300]
            riga = {"pair_id": r["pair_id"], "arm": a.arm,
                    "chart_type": r["chart_type"], "category": r["category"],
                    "method": r.get("method", a.method),
                    "target_id": r.get("target_id", ""),
                    "clauses": i["clauses"], "prompt": i["prompt"],
                    "out_path": os.path.relpath(out_path, ROOT),
                    "seconds": round(time.time() - t, 2), "error": err}
            with lock:
                if err:
                    stato["errori"] += 1
                else:
                    stato["fatti"] += 1
                w.writerow(riga)
                fh.flush()
                n = stato["fatti"] + stato["errori"]
                print(f"[{n}/{len(da_fare)}] {r['pair_id']} "
                      f"{r['chart_type']}/{r['category']} {riga['seconds']}s"
                      f"{' ERRORE ' + err if err else ''}", flush=True)
                if not stato["fermato"]:
                    stato["fermato"] = _ferma_se_serve()
            return riga

        if a.workers <= 1:
            for i in da_fare:
                if stato["fermato"]:
                    break
                _lavora(i)
        else:
            with ThreadPoolExecutor(max_workers=a.workers) as pool:
                futuri = set()
                for i in da_fare:
                    futuri.add(pool.submit(_lavora, i))
                    if len(futuri) < a.workers:
                        continue
                    _, futuri = _attendi_uno(futuri)
                    if stato["fermato"]:
                        break
                for f in futuri:
                    f.result()

    secondi = time.time() - t0
    costo = stato["fatti"] * COST_PER_IMAGE
    ritmo = stato["fatti"] / (secondi / 60.0) if secondi else 0.0
    print(f"\nfatti {stato['fatti']}, errori {stato['errori']}, {secondi / 60:.1f} min, "
          f"{ritmo:.1f} immagini al minuto, costo stimato {costo:.2f} $")
    if stato["fermato"]:
        print(f"FERMATA: {stato['fermato']}. Riparte con lo stesso comando.")
    note = (f"braccio {a.arm}, quality {IMAGE_QUALITY}, {IMAGE_SIZE}, "
            f"regime {a.method}, {a.workers} paralleli, {ritmo:.1f} img/min, "
            f"errori {stato['errori']}")
    if stato["fermato"]:
        note += f", fermata per {stato['fermato']}"
    registro.append(a.blocco, f"ablation_run.py --arm {a.arm}"
                    + (f" --category {a.category.upper()}" if a.category else ""),
                    os.path.relpath(res_path, ROOT), backend="openai",
                    modello=MODEL_IMAGE, shot=a.method, n_item=stato["fatti"],
                    chiamate=stato["fatti"] + stato["errori"], costo_usd=round(costo, 4),
                    secondi=round(secondi, 1), note=note)
    return 1 if stato["errori"] and not stato["fatti"] else 0


if __name__ == "__main__":
    sys.exit(main())

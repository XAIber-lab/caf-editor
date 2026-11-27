#!/usr/bin/env python3
"""E1: il loop Fix iterato, una correzione per giro. Questo script non spende.

    python ablation_fix_loop.py --prepara 1      # legge il giro 0, scrive il giro 1
    python ablation_fix_loop.py --stato          # la curva per giro, H8, H9, H10

Disegno preregistrato in `docs/PREREGISTRAZIONE_FINALE.md` sez. 1. Materiale: le 216
coppie zero-shot del gold dell'ablation, 18 per cella. Giro 0 = uscita del braccio
Control, generata il 20 novembre e congelata, giudicata in `analisi/ablation/eval_control`.

A ogni giro:

    Accuracy >= 3        l'item esce e non riceve altre correzioni
    Accuracy < 3         la mappa famiglia-correzione di `caf_engine.fix` propone, e
                         l'ordine di priorita' qui sotto ne tiene UNA SOLA
    massimo 3 giri

L'ordine di priorita' e' fissato prima dei dati: NOACT, OVERGEN, UNREQ, LAYOUT, COLOR,
LGND, TEXT, QUALITY. Prima quello che manca, poi quello che c'e' in eccesso, poi la
forma, poi il testo.

Una nota sulla sola correzione. La normalizzazione della tela (VVC-001) e' locale,
gratuita e idempotente: si applica quando la tela non torna e **non consuma il giro**,
perche' non e' una correzione semantica. E' la stessa scelta del braccio Fix a passata
unica (sez. 17), e tenerla uguale e' quello che rende i due bracci confrontabili.

Il giudizio e' sul box e non costa. La generazione sta in `ablation_run.py --arm fix`,
che il comando stampato a fine preparazione riporta per intero.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ablation_fix import COST_PER_IMAGE, sola_richiesta, verdetto_come_check  # noqa: E402
from caf_engine import fix as caf_fix  # noqa: E402

csv.field_size_limit(10 ** 9)

ROOT = os.path.dirname(os.path.abspath(__file__))
PRIORITA = ("NOACT", "OVERGEN", "UNREQ", "LAYOUT", "COLOR", "LGND", "TEXT", "QUALITY")
USCITA = 3.0
MAX_GIRI = 3
GOLD = os.path.join(ROOT, "analisi", "ablation", "manifest_control.csv")
EVAL_GIRO0 = os.path.join(ROOT, "analisi", "ablation", "eval_control")
BASE = os.path.join(ROOT, "analisi", "e1_fix_loop")


def eval_dir(giro):
    """La cartella eval che giudica le immagini del giro dato."""
    return EVAL_GIRO0 if giro == 0 else os.path.join(BASE, f"giro{giro}", "eval")


def leggi_report(giro):
    p = os.path.join(eval_dir(giro), "eval_report.csv")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8", newline="") as fh:
        return {r["pair_id"]: r for r in csv.DictReader(fh) if r.get("pair_id")}


def accuratezza(riga):
    try:
        return float((riga.get("accuracy") or "").strip())
    except (AttributeError, ValueError):
        return None


def verdetto_json(riga):
    p = riga.get("json_path") or ""
    if p and os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as fh:
                return json.load(fh)
        except ValueError:
            pass
    return {}


def gold():
    with open(GOLD, encoding="utf-8", newline="") as fh:
        return [r for r in csv.DictReader(fh) if (r.get("method") or "zero") == "zero"]


def una_correzione(riga_report, before_path, png_corrente, richiesta):
    """La singola correzione del giro: famiglia piu' alta in priorita' con un prompt.

    Torna (proposta, flags, pixel) oppure (None, flags, pixel) se la mappa non ha
    niente da dire su quella coppia.
    """
    pixel = caf_fix.pixel_signals(before_path, png_corrente)
    flags = caf_fix.detect(pixel, verdetto_come_check(riga_report, verdetto_json(riga_report)))
    prop = caf_fix.proposals(flags, richiesta)
    for fam in PRIORITA:
        scelte = [p for p in prop if p["family"] == fam and p["kind"] == "prompt"]
        if scelte:
            return scelte[0], flags, pixel, prop
    return None, flags, pixel, prop


def prepara(giro):
    if not 1 <= giro <= MAX_GIRI:
        raise SystemExit(f"il loop ha {MAX_GIRI} giri, non il {giro}")
    prev = leggi_report(giro - 1)
    if prev is None:
        raise SystemExit(f"manca il giudizio del giro {giro - 1} in {eval_dir(giro - 1)}")
    out = os.path.join(BASE, f"giro{giro}")
    locali_dir = os.path.join(out, "locali")
    os.makedirs(locali_dir, exist_ok=True)

    conta = Counter()
    fam_conta, fam_regole = Counter(), defaultdict(Counter)
    prompts, man = [], []
    for r in gold():
        pid = r["pair_id"]
        rr = prev.get(pid)
        if rr is None:
            conta["senza riga nel giro precedente"] += 1
            continue
        acc = accuratezza(rr)
        if acc is None:
            conta["senza verdetto (il giudice non ha chiuso)"] += 1
            continue
        if acc >= USCITA:
            conta["uscito ai giri precedenti"] += 1
            continue
        corrente = rr.get("output_path") or ""
        if not os.path.exists(corrente):
            conta["manca il PNG del giro precedente"] += 1
            continue
        richiesta = sola_richiesta(r.get("prompt_text"))
        prop, flags, pixel, tutte = una_correzione(rr, r["before_path"], corrente, richiesta)
        if prop is None:
            conta["nessuna correzione proposta"] += 1
            continue

        ingresso, fatto_locale = corrente, ""
        if any(p["kind"] == "local" for p in tutte):
            dest = os.path.join(locali_dir, f"{pid}.png")
            try:
                dati = caf_fix.normalize_canvas(corrente, tuple(pixel["size_before"]))
                if dati:
                    with open(dest, "wb") as fh:
                        fh.write(dati)
                    ingresso, fatto_locale = dest, "VVC-001"
                    conta["tela normalizzata (gratis, non consuma il giro)"] += 1
            except Exception as exc:                      # noqa: BLE001
                fatto_locale = f"VVC-001 fallito: {type(exc).__name__}"

        after = os.path.join(out, "fix", r.get("method") or "zero", r["chart_type"],
                             r["category"], f"{pid}.png")
        prompts.append({"pair_id": pid, "control_prompt": prop["prompt"],
                        "clauses": prop["rule"]})
        man.append({"pair_id": pid, "chart_type": r["chart_type"],
                    "category": r["category"], "method": r.get("method") or "zero",
                    "target_id": r.get("target_id", ""),
                    "before_path": r["before_path"], "input_path": ingresso,
                    "after_path": after,
                    # il giudice legge la richiesta del corpus, identica in ogni giro
                    "prompt_text": r.get("prompt_text", ""),
                    "giro": giro, "accuracy_prec": acc,
                    "famiglia": prop["family"], "regola": prop["rule"],
                    "etichetta": prop["label"], "fix_locale": fatto_locale,
                    "famiglie_attive": "|".join(f for f in PRIORITA if flags[f]["flag"])})
        fam_conta[prop["family"]] += 1
        fam_regole[prop["family"]][prop["rule"]] += 1
        conta["da correggere in questo giro"] += 1

    print(f"giro {giro}: {len(gold())} item del gold, giudizio del giro {giro - 1} "
          f"in {os.path.relpath(eval_dir(giro - 1), ROOT)}")
    for k, v in conta.most_common():
        print(f"  {k:48s} {v:4d}")
    if not man:
        print("niente da correggere: il loop si ferma qui.")
        return 0
    print("\n  famiglia scelta (una per item):")
    for f, n in fam_conta.most_common():
        regole = ", ".join(f"{r} x{k}" for r, k in fam_regole[f].most_common())
        print(f"    {f:10s} {n:4d}   {regole}")

    p1 = os.path.join(out, "fix_prompts.csv")
    with open(p1, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["pair_id", "control_prompt", "clauses"])
        w.writeheader()
        w.writerows(prompts)
    p2 = os.path.join(out, "fix_manifest.csv")
    with open(p2, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(man[0].keys()))
        w.writeheader()
        w.writerows(man)

    costo = len(man) * COST_PER_IMAGE
    print(f"\nprompt: {os.path.relpath(p1, ROOT)}\nmanifest: {os.path.relpath(p2, ROOT)}")
    print(f"preventivo del giro: {len(man)} x {COST_PER_IMAGE:.4f} $ = {costo:.2f} $")
    rel = os.path.relpath(out, ROOT).replace("\\", "/")
    print("\nquesto giro si esegue cosi', e il primo comando spende:\n")
    print(f"  python ablation_run.py --arm fix --manifest {rel}/fix_manifest.csv \\\n"
          f"      --out {rel} --input-col input_path --workers 12 "
          f"--budget {costo + 1:.0f}")
    print(f"  python evaluate_outputs.py --gold {rel}/fix_manifest.csv "
          f"--prompt-version v3 \\\n      --backend vllm --host http://192.168.33.21:8000 "
          f"--model judge \\\n      --out-dir {rel}/eval --no-annotate --resume --workers 2")
    print(f"  python ablation_fix_loop.py --stato")
    return 0


def stato():
    """La curva per giro e le tre ipotesi, con l'ultimo valore portato avanti."""
    report = {g: leggi_report(g) for g in range(MAX_GIRI + 1)}
    presenti = [g for g, r in report.items() if r]
    print("giri giudicati: " + ", ".join(str(g) for g in presenti))
    if presenti == [0]:
        print("solo il giro 0: prepara il giro 1.")
        return 0

    traiettoria = {}
    for r in gold():
        pid = r["pair_id"]
        serie, uscita = {}, None
        ultimo = None
        for g in range(MAX_GIRI + 1):
            rr = (report.get(g) or {}).get(pid)
            acc = accuratezza(rr) if rr else None
            if acc is None:
                # l'item non e' stato rigenerato in questo giro: porta avanti l'ultimo
                serie[g] = ultimo
            else:
                serie[g] = ultimo = acc
                if uscita is None and acc >= USCITA:
                    uscita = g
        traiettoria[pid] = {"serie": serie, "uscita": uscita,
                            "category": r["category"], "chart_type": r["chart_type"]}

    print("\n=== La curva per giro, ultimo valore portato avanti ===")
    print(f"  {'giro':5s} {'n':>5s} {'media':>7s} {'usciti':>8s} {'cumulati':>9s}")
    for g in range(MAX_GIRI + 1):
        vs = [t["serie"][g] for t in traiettoria.values() if t["serie"][g] is not None]
        if not vs:
            continue
        usciti = sum(1 for t in traiettoria.values() if t["uscita"] == g)
        cum = sum(1 for t in traiettoria.values()
                  if t["uscita"] is not None and t["uscita"] <= g)
        print(f"  {g:<5d} {len(vs):5d} {sum(vs)/len(vs):7.3f} {usciti:8d} "
              f"{cum:9d} = {100*cum/len(traiettoria):.1f}%")

    from analisi_fix import riga_ic
    ultimo_giro = max(presenti)
    print(f"\n=== H8: Accuracy al giro di uscita meno giro 0, appaiata ===")
    diff = [t["serie"][ultimo_giro] - t["serie"][0] for t in traiettoria.values()
            if t["serie"][0] is not None and t["serie"][ultimo_giro] is not None]
    print(riga_ic("tutte", diff))
    for op in ("GENERATE", "EDIT", "DELETE"):
        sel = [t["serie"][ultimo_giro] - t["serie"][0] for t in traiettoria.values()
               if t["category"] == op and t["serie"][0] is not None
               and t["serie"][ultimo_giro] is not None]
        print(riga_ic(op, sel))
    print("\n  solo gli item che il giro 0 non aveva accettato:")
    sel = [t["serie"][ultimo_giro] - t["serie"][0] for t in traiettoria.values()
           if t["serie"][0] is not None and t["serie"][0] < USCITA
           and t["serie"][ultimo_giro] is not None]
    print(riga_ic("  sotto la soglia al giro 0", sel))

    # una riga per item, senza percorsi di file: e' il CSV che va nei supplementari
    man = {g: (leggi_manifest_giro(g) or {}) for g in range(1, MAX_GIRI + 1)}
    os.makedirs(BASE, exist_ok=True)
    dest = os.path.join(BASE, "traiettorie.csv")
    campi = (["pair_id", "category", "chart_type", "uscita"]
             + [f"acc{g}" for g in range(MAX_GIRI + 1)]
             + [f"famiglia{g}" for g in range(1, MAX_GIRI + 1)]
             + [f"regola{g}" for g in range(1, MAX_GIRI + 1)])
    with open(dest, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campi)
        w.writeheader()
        for pid, t in sorted(traiettoria.items()):
            riga = {"pair_id": pid, "category": t["category"],
                    "chart_type": t["chart_type"],
                    "uscita": "" if t["uscita"] is None else t["uscita"]}
            for g in range(MAX_GIRI + 1):
                riga[f"acc{g}"] = "" if t["serie"][g] is None else t["serie"][g]
            for g in range(1, MAX_GIRI + 1):
                m = man[g].get(pid, {})
                riga[f"famiglia{g}"] = m.get("famiglia", "")
                riga[f"regola{g}"] = m.get("regola", "")
            w.writerow(riga)
    print(f"\nper item: {os.path.relpath(dest, ROOT)}")
    return 0


def leggi_manifest_giro(giro):
    p = os.path.join(BASE, f"giro{giro}", "fix_manifest.csv")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8", newline="") as fh:
        return {r["pair_id"]: r for r in csv.DictReader(fh) if r.get("pair_id")}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prepara", type=int, metavar="GIRO",
                    help="scrive prompt e manifest del giro dato")
    ap.add_argument("--stato", action="store_true")
    a = ap.parse_args()
    if a.prepara:
        return prepara(a.prepara)
    if a.stato:
        return stato()
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

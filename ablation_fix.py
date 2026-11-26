#!/usr/bin/env python3
"""Braccio Fix: una passata di correzione sull'immagine prodotta dal braccio CAF.

    python ablation_fix.py                             # corpus, 150 per cella, niente speso
    python ablation_fix.py --eval analisi/ablation/eval_exec \\
        --arm-results analisi/ablation/exec_results.csv \\
        --manifest analisi/ablation/manifest_exec.csv \\
        --out analisi/ablation_fix_gold --per-cell 18

Non chiama l'API: prepara `fix_prompts.csv` e `fix_manifest.csv`, applica i fix locali
(gratis) e stampa il preventivo. La generazione la fa `ablation_run.py --arm fix`.

Perche' esiste. L'ablation sui 216 (PROTOCOLLO sez. 16) dice che le clausole nel prompt
aiutano dove il modello aggiunge contenuto e danneggiano dove lo modifica: su EDIT
l'esecuzione sale e l'esito peggiora. Le clausole non possono aggiustare quel caso, perche'
agiscono prima di vedere il risultato. Il passo Fix agisce dopo: legge il verdetto del
giudice, mappa le famiglie di errore sulle correzioni di `caf_engine.fix` e rimanda
l'immagine al modello con l'istruzione di correggere quello e nient'altro. E' la meta' del
framework che il braccio Control non misura, ed e' la tesi del progetto: il loop col giudice
dentro, non il prompt piu' lungo.

Il disegno. Appaiato per item: la stessa coppia ha l'Accuracy del braccio CAF e quella dopo
il Fix, giudicate dallo stesso giudice con la stessa domanda. L'immagine di partenza del Fix
e' **l'output del braccio CAF**, non il BEFORE: il Fix corregge l'artefatto, non rifa' la
richiesta. Per il giudice invece il BEFORE resta l'originale e la richiesta resta quella del
corpus, cosi' la domanda e' identica nei due pannelli.

La selezione. Solo le coppie che il giudice **non** ha accettato (`route` diverso da
`auto_accept`): dove non c'e' errore il Fix non ha niente da correggere, e includerle
diluirebbe l'effetto con zeri. E' una selezione condizionata all'esito, dichiarata: il
confronto resta appaiato dentro quelle coppie e non si estende alle altre.

Un limite da dichiarare: i fix della famiglia TEXT vorrebbero i testi persi, che si
otterrebbero con l'OCR delle due immagini. Qui non c'e' OCR, quindi il modello riceve la
formulazione generica ("the original labels") e la famiglia TEXT e' corretta piu' debolmente
delle altre.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from caf_engine import fix as caf_fix  # noqa: E402
from caf_engine.taxonomy import CODES  # noqa: E402

csv.field_size_limit(10 ** 9)

ROOT = os.path.dirname(os.path.abspath(__file__))
EVAL_DEFAULT = os.path.join(ROOT, "analisi", "ablation_corpus", "eval_exec")
RES_DEFAULT = os.path.join(ROOT, "analisi", "ablation_corpus", "exec_results.csv")
MAN_DEFAULT = os.path.join(ROOT, "analisi", "ablation_corpus", "manifest_exec.csv")
OUT_DEFAULT = os.path.join(ROOT, "analisi", "ablation_fix")
COST_PER_IMAGE = 0.0645
SEED = 20261127


def verdetto_come_check(riga, verdetto):
    """Dal verdetto del giudice alla forma che `caf_fix.detect` aspetta.

    Il giudice scrive `families` come booleani e `occurrences` come sottotipi; `detect`
    vuole per ogni famiglia un flag e una prova in testo. I sottotipi sono la prova.
    """
    per_fam = defaultdict(list)
    for o in (verdetto.get("occurrences") or []):
        per_fam[o.get("family")].append(o.get("subtype") or "")
    fams = {}
    attive = {f for f in (riga.get("families") or "").split("|") if f}
    for c in CODES:
        on = bool((verdetto.get("families") or {}).get(c)) or c in attive
        fams[c] = {"flag": on,
                   "evidence": ", ".join(sorted(set(x for x in per_fam.get(c, []) if x)))}
    return {"families": fams, "accuracy": verdetto.get("accuracy")}


def sola_richiesta(prompt_text):
    """La prima riga non vuota del prompt del corpus, cioe' la richiesta.

    Il `prompt_text` del corpus porta anche il conteggio degli elementi, la clausola di
    salvaguardia che autorizza a non fare niente e le righe "Do not ...". Dentro un prompt
    di Fix quella clausola si contraddice da se', perche' il Fix esiste per correggere, e
    il resto e' rumore: i modelli di `caf_engine.fix` dicono gia' "change nothing else".
    """
    for riga in (prompt_text or "").split("\n"):
        if riga.strip():
            return riga.strip()
    return ""


def leggi_report(eval_dir):
    p = os.path.join(eval_dir, "eval_report.csv")
    if not os.path.exists(p):
        raise SystemExit(f"manca {p}: il braccio CAF non e' ancora giudicato")
    with open(p, encoding="utf-8", newline="") as fh:
        return {r["pair_id"]: r for r in csv.DictReader(fh)}


def leggi_csv(path, chiave="pair_id"):
    with open(path, encoding="utf-8", newline="") as fh:
        return {r[chiave]: r for r in csv.DictReader(fh)}


def scegli(candidati, per_cella, seme):
    """Per cella, mescolati con seme dichiarato, poi intercalati un giro per volta.

    L'intercalatura non e' cosmetica: `corpus_manifest.py` la fa per lo stesso motivo.
    Generazione e giudizio lavorano nell'ordine del manifest, quindi se le celle
    stanno in blocchi un braccio interrotto a meta' copre le prime celle e nessuna
    delle altre, e il suo prefisso non e' un campione di niente. Intercalate, un
    prefisso resta bilanciato e si puo' leggere dichiarandolo.
    """
    gruppi = defaultdict(list)
    for r in candidati:
        gruppi[(r["category"], r["chart_type"])].append(r)
    rng = random.Random(seme)
    code = {}
    for k in sorted(gruppi):
        g = sorted(gruppi[k], key=lambda x: x["pair_id"])
        rng.shuffle(g)
        code[k] = g[:per_cella]
    out = []
    for i in range(max((len(v) for v in code.values()), default=0)):
        for k in sorted(code):
            if i < len(code[k]):
                out.append(code[k][i])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default=EVAL_DEFAULT, help="cartella eval del braccio CAF")
    ap.add_argument("--arm-results", default=RES_DEFAULT)
    ap.add_argument("--manifest", default=MAN_DEFAULT)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--per-cell", type=int, default=150)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--include-accepted", action="store_true",
                    help="include anche le coppie che il giudice ha accettato")
    ap.add_argument("--parziale", action="store_true",
                    help="procedi anche se il braccio CAF e' giudicato a meta'; "
                         "la selezione non e' piu' un campione, va dichiarato")
    a = ap.parse_args()

    report = leggi_report(a.eval)
    risultati = leggi_csv(a.arm_results)
    manifest = leggi_csv(a.manifest)
    print(f"braccio CAF: {len(report)} verdetti, {len(risultati)} generazioni, "
          f"{len(manifest)} righe di manifest")

    # Il giudice scrive eval_report.csv mentre lavora, e lo scrive nell'ordine del
    # manifest. Quell'ordine non e' arbitrario: `corpus_manifest.py` intercala le celle
    # un giro per volta e mescola dentro ogni cella col seme 20261125, fissato prima che
    # esistesse un dato. Quindi un prefisso del report **e' gia' un campione casuale
    # stratificato**, e si puo' usare senza aspettare la fine; quello che non si puo'
    # fare e' usarlo quando le celle sono sbilanciate, perche' allora il prefisso non e'
    # un prefisso del manifest ma qualcosa d'altro (una run ripresa, un report unito).
    if len(report) < len(manifest):
        per_cella = Counter((r["category"], r["chart_type"]) for r in report.values())
        squilibrio = max(per_cella.values()) - min(per_cella.values()) if per_cella else 0
        bilanciato = len(per_cella) == 12 and squilibrio <= 2
        print(f"\nbraccio CAF giudicato a meta': {len(report)} verdetti su "
              f"{len(manifest)}, {len(per_cella)} celle, da "
              f"{min(per_cella.values()) if per_cella else 0} a "
              f"{max(per_cella.values()) if per_cella else 0} per cella")
        if bilanciato:
            print("  le celle sono bilanciate: il prefisso del manifest e' un campione\n"
                  "  casuale stratificato (intercalato per cella, mescolato dentro la cella\n"
                  "  col seme 20261125), quindi si procede. Da dichiarare nel protocollo.")
        elif a.parziale:
            print("  celle SBILANCIATE, procedo solo perche' hai passato --parziale:\n"
                  "  questa selezione non e' un campione e va dichiarata come tale.")
        else:
            print("  FERMO: celle sbilanciate, la selezione non sarebbe un campione.\n"
                  "  Aspetta la fine, oppure passa --parziale e dichiaralo.")
            return 1

    rotte = Counter(r["route"] for r in report.values())
    print(f"route del braccio CAF: {dict(rotte)}")

    candidati = []
    senza_immagine = 0
    for pid, riga in report.items():
        if not a.include_accepted and riga["route"] == "auto_accept":
            continue
        res, man = risultati.get(pid), manifest.get(pid)
        if not res or not man or (res.get("error") or "").strip():
            continue
        caf_png = os.path.join(ROOT, res["out_path"]) if not os.path.isabs(res["out_path"]) \
            else res["out_path"]
        if not os.path.exists(caf_png) or not os.path.exists(man["before_path"]):
            senza_immagine += 1
            continue
        candidati.append({"pair_id": pid, "category": man["category"],
                          "chart_type": man["chart_type"],
                          "method": man.get("method", "zero"),
                          "target_id": man.get("target_id", ""),
                          "before_path": man["before_path"], "caf_png": caf_png,
                          "richiesta": sola_richiesta(man.get("prompt_text", "")),
                          "prompt_corpus": man.get("prompt_text", ""),
                          "riga": riga})
    print(f"candidati (non accettati, con immagine): {len(candidati)}"
          + (f"  scartati senza immagine: {senza_immagine}" if senza_immagine else ""))
    if not candidati:
        return int(bool(print("niente da correggere")))

    scelti = scegli(candidati, a.per_cell, a.seed)
    os.makedirs(a.out, exist_ok=True)
    locali_dir = os.path.join(a.out, "locali")
    os.makedirs(locali_dir, exist_ok=True)

    campi_man = ["pair_id", "chart_type", "category", "method", "target_id",
                 "before_path", "input_path", "after_path", "prompt_text",
                 "famiglie", "regole", "accuracy_caf", "route_caf", "fix_locale"]
    fam_conta, regola_conta, locali, senza_proposte = Counter(), Counter(), 0, 0
    righe_man, righe_prompt = [], []

    for r in scelti:
        riga = r["riga"]
        jp = riga.get("json_path") or ""
        verdetto = {}
        if jp and os.path.exists(jp):
            try:
                with open(jp, encoding="utf-8") as fh:
                    verdetto = json.load(fh)
            except ValueError:
                verdetto = {}
        pixel = caf_fix.pixel_signals(r["before_path"], r["caf_png"])
        flags = caf_fix.detect(pixel, verdetto_come_check(riga, verdetto))
        prop = caf_fix.proposals(flags, r["richiesta"])
        if not prop:
            senza_proposte += 1
            continue

        # i fix locali non costano niente: si applicano subito e diventano l'immagine
        # di partenza della passata a pagamento
        ingresso, fatto_locale = r["caf_png"], ""
        if any(p["kind"] == "local" for p in prop):
            dest = os.path.join(locali_dir, f"{r['pair_id']}.png")
            try:
                # normalize_canvas restituisce i byte del PNG, oppure None se la tela
                # era gia' della misura giusta
                dati = caf_fix.normalize_canvas(r["caf_png"], tuple(pixel["size_before"]))
                if dati:
                    with open(dest, "wb") as fh:
                        fh.write(dati)
                    ingresso, fatto_locale, locali = dest, "VVC-001", locali + 1
            except Exception as exc:                      # noqa: BLE001
                fatto_locale = f"VVC-001 fallito: {type(exc).__name__}"

        testi = [p["prompt"] for p in prop if p["kind"] == "prompt"]
        if not testi:
            # solo fix locali: niente da pagare, la coppia esce dal braccio a pagamento
            senza_proposte += 1
            continue
        famiglie = [p["family"] for p in prop]
        regole = [p["rule"] for p in prop]
        fam_conta.update(set(famiglie))
        regola_conta.update(set(regole))

        after = os.path.join(a.out, "fix", r["method"], r["chart_type"], r["category"],
                             f"{r['pair_id']}.png")
        righe_man.append({"pair_id": r["pair_id"], "chart_type": r["chart_type"],
                          "category": r["category"], "method": r["method"],
                          "target_id": r["target_id"], "before_path": r["before_path"],
                          "input_path": ingresso, "after_path": after,
                          # il giudice deve leggere la stessa domanda del pannello CAF,
                          # quindi qui resta il prompt del corpus per intero
                          "prompt_text": r["prompt_corpus"],
                          "famiglie": "|".join(sorted(set(famiglie))),
                          "regole": "|".join(sorted(set(regole))),
                          "accuracy_caf": riga.get("accuracy", ""),
                          "route_caf": riga.get("route", ""),
                          "fix_locale": fatto_locale})
        righe_prompt.append({"pair_id": r["pair_id"],
                             "control_prompt": "\n".join(testi),
                             "clauses": " ".join(sorted(set(regole)))})

    man_path = os.path.join(a.out, "fix_manifest.csv")
    with open(man_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campi_man, extrasaction="ignore")
        w.writeheader()
        w.writerows(righe_man)
    pr_path = os.path.join(a.out, "fix_prompts.csv")
    with open(pr_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["pair_id", "control_prompt", "clauses"])
        w.writeheader()
        w.writerows(righe_prompt)

    celle = Counter((r["category"], r["chart_type"]) for r in righe_man)
    print(f"\nselezionati {len(scelti)}, con almeno una correzione a pagamento "
          f"{len(righe_man)}")
    print(f"  celle: {len(celle)}, per cella da {min(celle.values())} a "
          f"{max(celle.values())}")
    print(f"  fix locali applicati (gratis): {locali}")
    if senza_proposte:
        print(f"  coppie uscite perche' senza correzioni a pagamento: {senza_proposte}")
    print("\nfamiglie da correggere (quota delle coppie):")
    n = max(1, len(righe_man))
    for f, c in fam_conta.most_common():
        print(f"  {f:10} {100 * c / n:5.1f}%  ({c})")
    print("regole proposte:")
    for rid, c in regola_conta.most_common():
        print(f"  {rid:10} {c}")
    print(f"\n{os.path.relpath(man_path, ROOT)}\n{os.path.relpath(pr_path, ROOT)}")
    print(f"preventivo: {len(righe_man)} generazioni x {COST_PER_IMAGE:.4f} $ = "
          f"{len(righe_man) * COST_PER_IMAGE:.2f} $")
    if righe_prompt:
        print("\nesempio di prompt di Fix:")
        print("  " + righe_prompt[0]["control_prompt"][:420].replace("\n", "\n  "))
    print("\nnessuna chiamata API fatta. Per generare:")
    print(f"  python ablation_run.py --arm fix --manifest {os.path.relpath(man_path, ROOT)} "
          f"--out {os.path.relpath(a.out, ROOT)} --input-col input_path --workers 12 "
          f"--budget {len(righe_man) * COST_PER_IMAGE * 1.05:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

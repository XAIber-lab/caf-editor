#!/usr/bin/env python3
"""Pannello senza CAF del braccio sul corpus. Non giudica e non spende niente.

    python baseline_corpus.py
    python baseline_corpus.py --out analisi/ablation_corpus/eval_baseline

Che cos'e'. Le due heatmap del paper confrontano le stesse coppie con e senza le
clausole CAF. Il pannello con CAF nasce giudicando le immagini del braccio. Il
pannello senza CAF **esiste gia'**: sono i verdetti del labeling del corpus, 42.190
JSON scritti dal giudice v3 sul box. Questo script non li rifa', li ritaglia: prende
i verdetti delle coppie zero-shot che il braccio ha rigenerato e li scrive nella
forma di un `eval_report.csv`, quella che `analisi_ablation.py` legge.

Percio' il pannello senza CAF costa zero: nessuna chiamata, nessuna GPU, nessun
credito. Ed e' appaiato per item, non per cella: ogni riga qui ha la riga gemella
nel pannello con CAF, sulla stessa chiave.

La chiave. I verdetti del corpus hanno `pair_id` vuoto, quindi la chiave e'
`<nome run>__<stem del PNG>`, la stessa di `corpus_manifest.py`. Il nome della run
viene dalla cartella in cui il verdetto sta, lo stem dal `output_path` che il
verdetto porta dentro: nessuno dei due dipende da dove e' montato il disco.

Le colonne. Sono quelle che `evaluate_outputs.py` scrive (righe 578-600, v3 con
`--no-annotate`), replicate qui. Se quel file cambia intestazione, il controllo
contro un report esistente lo fa vedere subito invece di lasciare due pannelli con
colonne diverse.

La condizione di confrontabilita'. Il corpus e' stato etichettato con
`fewshot: null`, temperatura 0, seme 42, template `f7f7b5fcc48e`. Il braccio con CAF
va giudicato con **la stessa** configurazione, cioe' senza `--fewshot`: un giudice
con esempi in prompt e' un altro strumento di misura, e due pannelli misurati con
strumenti diversi non si sottraggono. Lo script scrive la configurazione ereditata e,
se il pannello con CAF c'e' gia', confronta le due e si lamenta se divergono.

Un JSON che contiene "judge error" non e' un verdetto: conta fra i mancanti.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS_MANIFEST = os.path.join(ROOT, "corpus_manifest.csv")
ARM_MANIFEST = os.path.join(ROOT, "analisi", "ablation_corpus", "manifest_exec.csv")
OUT_DEFAULT = os.path.join(ROOT, "analisi", "ablation_corpus", "eval_baseline")
EXEC_EVAL = os.path.join(ROOT, "analisi", "ablation_corpus", "eval_exec")
BULK = os.path.join(ROOT, "bulk_runs")
RUNS = ("bulk_seq_000200", "bulk_seq_001200")
# un report di riferimento scritto da evaluate_outputs: serve solo a controllare
# che le colonne non siano divergenti
RIFERIMENTO = os.path.join(ROOT, "gold_eval_v3_fewshot", "eval_report.csv")

FIELDS = ["idx", "pair_id", "method", "category", "chart_type", "target_id",
          "confidence_tier", "executed", "accuracy", "families", "subtypes",
          "data_integrity", "problems", "change_fraction", "route", "output_path",
          "annotated_path", "json_path"]

CHIAVI_CONFIG = ("version", "template_fingerprint", "fewshot", "temperature", "seed",
                 "model", "backend")


def riga_report(i, row, verdict, jp):
    """Identica a report_row di evaluate_outputs.py, v3 e senza annotazioni."""
    fams_on = [k for k, on in (verdict.get("families") or {}).items() if on]
    return {"idx": i, "pair_id": row.get("pair_id", ""), "method": row["method"],
            "category": row["category"], "chart_type": row["chart_type"],
            "target_id": row.get("target_id"),
            "confidence_tier": verdict["confidence_tier"],
            "executed": verdict.get("executed"), "accuracy": verdict.get("accuracy"),
            "families": "|".join(fams_on),
            "subtypes": "|".join(sorted({o["subtype"] for o in
                                         verdict.get("occurrences", [])})),
            "data_integrity": verdict.get("data_integrity", 0),
            "problems": "|".join(verdict.get("problems", [])),
            "change_fraction": round(verdict.get("change_fraction", 0.0), 5),
            "route": verdict["route"], "output_path": row["output_path"],
            "annotated_path": "", "json_path": jp}


def leggi_manifest(path, solo=None, method="zero"):
    csv.field_size_limit(10 ** 9)
    with open(path, encoding="utf-8", newline="") as fh:
        righe = [r for r in csv.DictReader(fh)
                 if (r.get("method") or "zero") == method
                 and (solo is None or r["pair_id"] in solo)]
    return righe


def indice_verdetti(bulk_root, runs):
    """chiave -> (verdetto, percorso del json). Salta i judge error."""
    indice, errori, senza_path = {}, 0, 0
    for run in runs:
        d = os.path.join(bulk_root, run, "_eval_v3", "json")
        if not os.path.isdir(d):
            print(f"  ATTENZIONE: {d} non esiste")
            continue
        for name in sorted(os.listdir(d)):
            if not name.endswith(".json"):
                continue
            p = os.path.join(d, name)
            try:
                with open(p, encoding="utf-8") as fh:
                    testo = fh.read()
            except OSError:
                continue
            if "judge error" in testo:
                errori += 1
                continue
            try:
                v = json.loads(testo)
            except ValueError:
                errori += 1
                continue
            out = v.get("output_path") or ""
            if not out:
                senza_path += 1
                continue
            stem = os.path.splitext(os.path.basename(out.replace("\\", "/")))[0]
            indice[f"{run}__{stem}"] = (v, p)
    return indice, errori, senza_path


def controlla_colonne(scritte, riferimento):
    if not os.path.exists(riferimento):
        return "  nessun report di riferimento: colonne non confrontate"
    with open(riferimento, encoding="utf-8", newline="") as fh:
        attese = next(csv.reader(fh))
    if attese == scritte:
        return f"  colonne identiche al report di riferimento ({len(attese)})"
    return ("  ATTENZIONE: colonne diverse dal riferimento\n"
            f"    qui:  {scritte}\n    rif.: {attese}")


def config_ereditata(bulk_root, runs):
    """La configurazione del giudice con cui il corpus e' stato etichettato."""
    viste = []
    for run in runs:
        p = os.path.join(bulk_root, run, "_eval_v3", "judge_config.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                viste.append((run, json.load(fh)))
    if not viste:
        return None, ["nessun judge_config.json nei blocchi del corpus"]
    note = []
    base = viste[0][1]
    for run, c in viste[1:]:
        diff = [k for k in CHIAVI_CONFIG if base.get(k) != c.get(k)]
        if diff:
            note.append(f"i blocchi del corpus divergono su {diff} ({run})")
    eredita = {k: base.get(k) for k in CHIAVI_CONFIG}
    eredita["source"] = "verdetti del corpus, non una run nuova"
    eredita["blocchi"] = [r for r, _ in viste]
    return eredita, note


def confronta_con_exec(eredita, exec_dir):
    p = os.path.join(exec_dir, "judge_config.json")
    if not os.path.exists(p):
        return ["pannello con CAF non ancora giudicato: confrontabilita' da verificare "
                "dopo, con lo stesso comando"]
    with open(p, encoding="utf-8") as fh:
        c = json.load(fh)
    diff = [f"{k}: corpus={eredita.get(k)!r} exec={c.get(k)!r}"
            for k in CHIAVI_CONFIG if eredita.get(k) != c.get(k)]
    if diff:
        return ["I DUE PANNELLI NON SONO CONFRONTABILI:"] + [f"  {d}" for d in diff]
    return ["pannello con CAF giudicato con la stessa configurazione: confrontabili"]


def tabella(righe):
    """Per cella: quante, Accuracy media, quota di esecuzione, quota auto_reject."""
    per = defaultdict(list)
    for r in righe:
        per[(r["category"], r["chart_type"])].append(r)
    print(f"\n{'cella':22} {'n':>6} {'Acc':>6} {'exec%':>7} {'rej%':>7}")
    for k in sorted(per):
        g = per[k]
        acc = [float(x["accuracy"]) for x in g if (x["accuracy"] or "") != ""]
        ex = [str(x["executed"]) == "True" for x in g]
        rj = [x["route"] == "auto_reject" for x in g]
        print(f"{k[0] + '/' + k[1]:22} {len(g):>6} "
              f"{(sum(acc) / len(acc) if acc else 0):>6.2f} "
              f"{100 * sum(ex) / len(ex):>7.1f} {100 * sum(rj) / len(rj):>7.1f}")
    fam = Counter()
    for r in righe:
        for f in (r["families"] or "").split("|"):
            if f:
                fam[f] += 1
    n = max(1, len(righe))
    print("\nfamiglie (quota di coppie):")
    for f, c in fam.most_common():
        print(f"  {f:10} {100 * c / n:5.1f}%  ({c})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=CORPUS_MANIFEST)
    ap.add_argument("--arm-manifest", default=ARM_MANIFEST)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--exec-eval", default=EXEC_EVAL)
    ap.add_argument("--bulk", default=BULK)
    ap.add_argument("--method", default="zero")
    a = ap.parse_args()

    csv.field_size_limit(10 ** 9)
    with open(a.arm_manifest, encoding="utf-8", newline="") as fh:
        arm = {r["pair_id"] for r in csv.DictReader(fh)}
    print(f"coppie nel braccio: {len(arm)}")

    righe = leggi_manifest(a.manifest, solo=arm, method=a.method)
    print(f"coppie nel manifest del corpus, regime {a.method}: {len(righe)}")
    mancanti_manifest = arm - {r["pair_id"] for r in righe}
    if mancanti_manifest:
        print(f"  ATTENZIONE: {len(mancanti_manifest)} coppie del braccio non sono nel "
              f"manifest del corpus")

    print("\nindice dei verdetti del corpus:")
    indice, errori, senza_path = indice_verdetti(a.bulk, RUNS)
    print(f"  verdetti usabili: {len(indice)}  judge error o illeggibili: {errori}"
          + (f"  senza output_path: {senza_path}" if senza_path else ""))

    os.makedirs(a.out, exist_ok=True)
    report = os.path.join(a.out, "eval_report.csv")
    scritte, mancanti, regime_diverso = [], [], 0
    with open(report, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for i, r in enumerate(righe):
            trovato = indice.get(r["pair_id"])
            if trovato is None:
                mancanti.append(r["pair_id"])
                continue
            v, jp = trovato
            if (v.get("method") or "") != r["method"]:
                regime_diverso += 1
            fila = dict(r)
            # il verdetto parla dell'immagine del corpus, non di quella del braccio
            fila["output_path"] = r.get("baseline_output") or r.get("after_path") or ""
            out = riga_report(i, fila, v, jp)
            w.writerow(out)
            scritte.append(out)

    print(f"\nbaseline  {len(scritte)} coppie -> {os.path.relpath(report, ROOT)}")
    if mancanti:
        print(f"  senza verdetto: {len(mancanti)} "
              f"({100 * len(mancanti) / max(1, len(righe)):.2f}%)"
              f"  esempi: {mancanti[:3]}")
    if regime_diverso:
        print(f"  ATTENZIONE: {regime_diverso} verdetti con regime diverso dal manifest")
    print(controlla_colonne(FIELDS, RIFERIMENTO))

    eredita, note = config_ereditata(a.bulk, RUNS)
    if eredita:
        with open(os.path.join(a.out, "judge_config.json"), "w", encoding="utf-8") as fh:
            json.dump(eredita, fh, indent=2)
        print("\nconfigurazione del giudice, ereditata dal corpus:")
        for k in CHIAVI_CONFIG:
            print(f"  {k}: {eredita.get(k)!r}")
        note += confronta_con_exec(eredita, a.exec_eval)
    for nota in note:
        print(f"  {nota}")

    if scritte:
        tabella(scritte)
    print("\nnessuna chiamata al giudice fatta: i verdetti erano gia' sul disco.")
    return 0 if scritte and not mancanti_manifest else 1


if __name__ == "__main__":
    sys.exit(main())

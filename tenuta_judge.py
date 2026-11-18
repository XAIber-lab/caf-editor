#!/usr/bin/env python3
"""Judge robustness on the pairs the crowd labels: the three checks a reviewer asks for.

    python tenuta_judge.py --mode repeats --repeats 5      # autoconsistenza
    python tenuta_judge.py --mode swap                     # BEFORE/AFTER invertiti
    python tenuta_judge.py --mode paraphrase               # 3 riformulazioni del prompt
    python tenuta_judge.py --mode all

Blocco P1 di `docs/PIANO_CREDITI_API.md`. Spende crediti: a fine run stampa quanto.
Le metriche hanno gli stessi nomi di `analisi_agreement.inter_rater`, che le calcola
sui 5 rater umani: così l'affidabilita' del giudice si legge sulla stessa scala
dell'affidabilita' fra umani, e non su una scala inventata per l'occasione.

- **repeats**: N passate sulla stessa coppia, stesse impostazioni. Il giudice di
  frontiera non e' deterministico (16 chiamate sulla stessa coppia il 14 nov: 15
  `executed=True`, 1 `False`), quindi l'alfa fra le passate e' una proprieta' da
  misurare, non da assumere.
- **swap**: le due immagini invertite, prompt invariato. Un DELETE visto al contrario
  e' un GENERATE: il verdetto DEVE cambiare. Se non cambia, il giudice non sta
  leggendo la direzione della modifica, sta riconoscendo un pattern. Si riporta la
  quota di verdetti INVARIANTI, che e' un tasso di errore, non di accordo.
- **paraphrase**: tre inquadrature del prompt (persona severa, esperto di
  visualizzazione con gli step invertiti, checklist senza persona) a tassonomia,
  regole e schema JSON IDENTICI: lo schema e i blocchi di tassonomia sono gli stessi
  oggetti di `judge_v3`, non copie. Misura se il verdetto dipende dalle parole.

Le coppie sono quelle del pool della crowd (`crowd_app.app._ranked`, seed 42, le prime
`config.POOL_SIZE`): le stesse che riceveranno le etichette umane.
"""
import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import analisi_agreement as ag
import evaluate_outputs as ev
import judge_v3
import registro
from crowd_app import config
from crowd_app.app import _ranked

ROOT = os.path.dirname(os.path.abspath(__file__))
TIERS = ev.TIERS

# Le varianti cambiano SOLO l'inquadratura. Lo schema JSON e' lo stesso testo del
# judge v3, tagliato dal suo template: se cambia il judge, cambiano le varianti.
_MARK = "Reply with STRICT JSON only, no prose:"
_HEAD_A, _SCHEMA = judge_v3.TEMPLATE.split(_MARK)
_SCHEMA = _MARK + _SCHEMA

_HEAD_B = """You are an expert in data visualization reviewing an automated edit of a chart.
IMAGE 1 is the chart before the edit, IMAGE 2 the chart after it. An image
generation model was given IMAGE 1 and the request below.

Operation: {category} (GENERATE = add elements, EDIT = modify an element,
DELETE = remove an element) on a {chart} chart.
Request given to the image model:
\"\"\"{prompt}\"\"\"

Constraints the request had to respect (the same the human raters see):
{rules}

First grade how well the requested operation was carried out, Accuracy 1-4:
{accuracy}

Then go through the eight questions below; true = the problem IS present in
IMAGE 2. For every family you answer true, list each occurrence of a defect: the
subtype code and its grain (use only the grains listed for that subtype). Use the
subtype ending in _OTHER only if no other subtype fits.
{families}
Grain: {grains}

"""

_HEAD_C = """Two images of the same chart: IMAGE 1 before an edit, IMAGE 2 after it. The
edit was produced by an image generation model from IMAGE 1 and the request below.
Fill in the checklist.

Operation: {category} (GENERATE = add elements, EDIT = modify an element,
DELETE = remove an element) on a {chart} chart.
Request given to the image model:
\"\"\"{prompt}\"\"\"

Rules that applied to the request:
{rules}

Checklist, eight questions; true = the problem IS present in IMAGE 2. For every
family answered true, list each occurrence of a defect: the subtype code and its
grain (use only the grains listed for that subtype). Use the subtype ending in
_OTHER only if no other subtype fits.
{families}
Grain: {grains}

Rating of how well the requested operation was carried out, Accuracy 1-4:
{accuracy}

"""

VARIANTS = {"A": _HEAD_A, "B": _HEAD_B, "C": _HEAD_C}


def prompt_for(row, variant):
    """Il prompt di una variante. 'A' e' esattamente judge_v3.build_prompt."""
    if variant == "A":
        return judge_v3.build_prompt(row, TIERS)
    return (VARIANTS[variant] + _SCHEMA).format(
        category=row["category"], chart=row["chart_type"],
        prompt=(row.get("prompt_text", "") or "")[:judge_v3.PROMPT_CHARS],
        rules=judge_v3.rules_for(row["category"], row["chart_type"]),
        families=judge_v3._families_block(), grains=judge_v3.GRAINS_TEXT,
        accuracy=judge_v3.ACCURACY_TEXT, json_families=judge_v3.JSON_FAMILIES,
        tiers=TIERS)


def crowd_pool(gold, limit=None):
    """Le coppie su cui la crowd dara' le etichette: stesso ordine dell'app."""
    rows = list(csv.DictReader(open(gold, encoding="utf-8")))
    ranked = _ranked(rows)[:(limit or config.POOL_SIZE)]
    return ranked


def judge(row, model, fewshot, variant="A", swap=False, effort="low"):
    before = ev.load_rgb(row["before_path"])
    after = ev.load_rgb(row["after_path"], size=before.size)
    a, b = (after, before) if swap else (before, after)
    return ev.judge_openai(a, b, row, model, "v3", fewshot,
                           effort=effort, prompt=prompt_for(row, variant))


def run(label, jobs, model, fewshot, out_dir, workers, effort):
    """jobs: [(key, row, variant, swap)]. Riprende dai JSON gia' scritti."""
    os.makedirs(out_dir, exist_ok=True)

    def one(job):
        key, row, variant, swap = job
        path = os.path.join(out_dir, f"{key}.json")
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    return key, row, json.load(f)
            except (OSError, json.JSONDecodeError):
                pass
        try:
            v = judge(row, model, fewshot, variant, swap, effort)
        except Exception as e:
            v = {"error": f"{type(e).__name__}: {e}"}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(v, f)
        return key, row, v

    done = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for n, got in enumerate(pool.map(one, jobs), 1):
            done.append(got)
            if n % 50 == 0:
                print(f"  {label}: {n}/{len(jobs)}")
    errs = sum(1 for _, _, v in done if "error" in v)
    if errs:
        print(f"  {label}: {errs} errori (rilanciare: riprende solo quelli)")
    return done


def alphas(by_pair):
    """Stesse metriche di analisi_agreement.inter_rater, sulle passate del giudice."""
    acc = [[v["accuracy"] for v in vs] for vs in by_pair.values() if len(vs) >= 2]
    out = {"n_coppie": len(acc),
           "alpha_accuracy_ordinal": ag.kripp_alpha(acc, "ordinal"),
           "alpha_outcome_nominal": ag.kripp_alpha(
               [[int(x >= ag.OUTCOME_T) for x in u] for u in acc], "nominal"),
           "alpha_executed_nominal": ag.kripp_alpha(
               [[int(bool(v["executed"])) for v in vs] for vs in by_pair.values()
                if len(vs) >= 2], "nominal")}
    for f in judge_v3.FAMILY_CODES:
        out[f"alpha_{f}"] = ag.kripp_alpha(
            [[int(bool((v.get("families") or {}).get(f))) for v in vs]
             for vs in by_pair.values() if len(vs) >= 2], "nominal")
    out["passate_tutte_uguali_su_esito"] = (
        sum(1 for u in acc if len({x >= ag.OUTCOME_T for x in u}) == 1) / max(1, len(acc)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["repeats", "swap", "paraphrase", "all"],
                    default="all")
    ap.add_argument("--gold", default="gold_manifest.csv")
    ap.add_argument("--model", default="gpt-5.6-terra")
    ap.add_argument("--fewshot", default="fewshot_pack/fewshot_examples.json")
    ap.add_argument("--no-fewshot", action="store_true",
                    help="zero-shot (PowerShell mangia --fewshot \"\")")
    ap.add_argument("--repeats", type=int, default=5, help="come i 5 rater umani")
    ap.add_argument("--pairs", type=int, default=0, help="0 = tutto il pool della crowd")
    ap.add_argument("--reasoning-effort", default="low")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="tenuta_judge")
    args = ap.parse_args()

    t_start = time.time()
    pool = crowd_pool(args.gold, args.pairs or None)
    fewshot = (ev.load_fewshot(args.fewshot, "v3")
               if args.fewshot and not args.no_fewshot else None)
    modes = ["repeats", "swap", "paraphrase"] if args.mode == "all" else [args.mode]
    print(f"{len(pool)} coppie del pool crowd, modello {args.model}, "
          f"{'few-shot' if fewshot else 'zero-shot'}, modi: {', '.join(modes)}")
    summary = {"model": args.model, "fewshot": bool(fewshot), "pairs": len(pool),
               "reasoning_effort": args.reasoning_effort,
               "judge_version": judge_v3.JUDGE_VERSION,
               "template_fingerprint": judge_v3.template_fingerprint()}
    rows_out = []

    if "repeats" in modes:
        jobs = [(f"rep_{r['pair_id']}_{i}", r, "A", False)
                for r in pool for i in range(args.repeats)]
        done = run("repeats", jobs, args.model, fewshot,
                   os.path.join(args.out, "repeats"), args.workers, args.reasoning_effort)
        by = {}
        for key, row, v in done:
            if "error" not in v:
                by.setdefault(row["pair_id"], []).append(v)
        summary["repeats"] = {"ripetizioni": args.repeats, **alphas(by)}
        rows_out += [{"mode": "repeats", "pair_id": row["pair_id"], "variant": "A",
                      "swap": 0, "run": key.rsplit("_", 1)[1], **_flat(v)}
                     for key, row, v in done]

    if "swap" in modes:
        jobs = ([(f"base_{r['pair_id']}", r, "A", False) for r in pool]
                + [(f"swap_{r['pair_id']}", r, "A", True) for r in pool])
        done = run("swap", jobs, args.model, fewshot,
                   os.path.join(args.out, "swap"), args.workers, args.reasoning_effort)
        base = {row["pair_id"]: v for key, row, v in done
                if key.startswith("base_") and "error" not in v}
        swapped = {row["pair_id"]: v for key, row, v in done
                   if key.startswith("swap_") and "error" not in v}
        both = [p for p in base if p in swapped]
        same_exec = sum(1 for p in both
                        if bool(base[p]["executed"]) == bool(swapped[p]["executed"]))
        same_out = sum(1 for p in both
                       if (base[p]["accuracy"] >= ag.OUTCOME_T)
                       == (swapped[p]["accuracy"] >= ag.OUTCOME_T))
        summary["swap"] = {"n_coppie": len(both),
                           "invarianza_executed": same_exec / max(1, len(both)),
                           "invarianza_esito": same_out / max(1, len(both))}
        rows_out += [{"mode": "swap", "pair_id": row["pair_id"], "variant": "A",
                      "swap": int(key.startswith("swap_")), "run": "0", **_flat(v)}
                     for key, row, v in done]

    if "paraphrase" in modes:
        jobs = [(f"par_{r['pair_id']}_{v}", r, v, False)
                for r in pool for v in ("A", "B", "C")]
        done = run("paraphrase", jobs, args.model, fewshot,
                   os.path.join(args.out, "paraphrase"), args.workers,
                   args.reasoning_effort)
        by = {}
        for key, row, v in done:
            if "error" not in v:
                by.setdefault(row["pair_id"], []).append(v)
        summary["paraphrase"] = {"varianti": ["A", "B", "C"], **alphas(by)}
        rows_out += [{"mode": "paraphrase", "pair_id": row["pair_id"],
                      "variant": key.rsplit("_", 1)[1], "swap": 0, "run": "0", **_flat(v)}
                     for key, row, v in done]

    os.makedirs(args.out, exist_ok=True)
    if rows_out:
        fields = list(rows_out[0])
        with open(os.path.join(args.out, "verdetti.csv"), "w", newline="",
                  encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader(); w.writerows(rows_out)
    if ev.SPEND["calls"]:
        summary["spesa_usd"] = round(ev.SPEND["cost"], 4)
        summary["chiamate"] = ev.SPEND["calls"]
    with open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    registro.da_spend("P1", "tenuta_judge.py", args.out, ev.SPEND,
                      secondi=time.time() - t_start, backend="openai",
                      modello=args.model,
                      shot="few-shot" if fewshot else "zero-shot",
                      prompt_version="v3", n_item=len(pool),
                      fingerprint=judge_v3.template_fingerprint(),
                      note="modi: " + ", ".join(modes))

    print("\n=== tenuta del judge ===")
    for mode in modes:
        print(f"\n{mode}:")
        for k, v in summary.get(mode, {}).items():
            print(f"  {k:32} {v:.3f}" if isinstance(v, float) else f"  {k:32} {v}")
    if ev.SPEND["calls"]:
        print(f"\nspesa: ${ev.SPEND['cost']:.2f} su {ev.SPEND['calls']} chiamate "
              f"({100*ev.SPEND['cached']/max(1,ev.SPEND['tok_in']):.0f}% input in cache)")
    print(f"\n{os.path.join(args.out, 'summary.json')} e verdetti.csv")


def _flat(v):
    if "error" in v:
        return {"executed": "", "accuracy": "", "tier": "", "error": v["error"]}
    fam = v.get("families") or {}
    return {"executed": int(bool(v["executed"])), "accuracy": v["accuracy"],
            "tier": v["confidence_tier"], "error": "",
            **{f: int(bool(fam.get(f))) for f in judge_v3.FAMILY_CODES}}


if __name__ == "__main__":
    sys.exit(main())

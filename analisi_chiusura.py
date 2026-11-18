#!/usr/bin/env python3
"""Chiusura della crowd: analisi primaria + sensibilità, in un comando.

Esegue `analisi_agreement.py` con le regole congelate in docs/PIANO_ANALISI_CROWD.md
e raccoglie il risultato di ogni variante in una tabella sola. Non chiama API, non
tocca il server: legge l'export già scaricato.

    python -m crowd_app.scarica_risultati                 # dopo la data di chiusura
    python analisi_chiusura.py --crowd risultati_crowd/<cartella>/export.csv

Prova della pipeline senza mostrare numeri (dati veri, prima della chiusura):
    python analisi_chiusura.py --crowd <export.csv> --out <cartella di prova> --quiet

Uscite in --out (default analisi/agreement):
  primaria/, sens_controllo_stretto/, sens_solo_con_controllo/, sens_k_alternativo/,
  sens_tempo/, esplorativa_judge_v2/   ognuna con le uscite di analisi_agreement.py
  sensibilita.csv                      una riga per variante: coppie, k, judge scelto,
                                       suo QWK e adeguatezza
  manifest.json                        sha256 dell'export, cutoff, comandi
Con --paper copia la tabella primaria in paper/tables/agreement.tex.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))

# Piano §2: chiusura fissa, in UTC (il server salva `created` in UTC).
# 27 novembre 2026, 23:59:59 ora di Roma = 22:59:59 UTC (piano 2, deviazione del 18 nov).
CUTOFF_UTC = "2026-11-27 22:59:59"

# Piano §5: candidati (prompt v3, stesse domande della crowd app) in ordine di
# preferenza fra pari: locale a pesi aperti, poi dal più economico sui 42k
# (docs/costi_api.csv, docs/REGISTRO_ESPERIMENTI.md §3.2).
CANDIDATES = [
    ("box_zero", "gold_eval_v3_nofewshot/eval_report.csv"),
    ("box_few", "gold_eval_v3_fewshot/eval_report.csv"),      # solo se completo
    ("luna_zero", "gold_eval_v3_openai_luna_zero/eval_report.csv"),
    ("luna_few", "gold_eval_v3_openai_luna_few/eval_report.csv"),
    ("terra_zero", "gold_eval_v3_openai_terra_zero/eval_report.csv"),
    ("terra_few", "gold_eval_v3_openai_terra_few/eval_report.csv"),
]
# Piano §8: baseline esplorative, prompt v2 (domande diverse da quelle della crowd).
EXPLORATORY = [
    ("v2_zero", "gold_eval_nofewshot/eval_report.csv"),
    ("v2_few", "gold_eval/eval_report.csv"),
]
GOLD_N = 432


def complete(path):
    """Un judge entra fra i candidati solo se ha un verdetto valido su tutte le 432."""
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return False
    d = pd.read_csv(p, dtype={"pair_id": str})
    return int(pd.to_numeric(d["accuracy"], errors="coerce").notna().sum()) >= GOLD_N


def judge_args(pairs):
    out = []
    for name, path in pairs:
        out += ["--judge", f"{name}={path}"]
    return out


def run(name, extra, crowd, out_root, judges, prefer, quiet, boot):
    out = os.path.join(out_root, name)
    cmd = [sys.executable, "analisi_agreement.py", "--crowd", crowd, "--out", out,
           "--boot", str(boot), "--prefer", ",".join(prefer)] + judge_args(judges) + extra
    if quiet:
        cmd.append("--quiet")
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    row = {"variante": name, "argomenti": " ".join(extra), "esito": "ok"}
    if p.returncode != 0:
        row["esito"] = (p.stdout + p.stderr).strip().splitlines()[-1]
        return row, cmd
    s = json.load(open(os.path.join(out, "summary.json"), encoding="utf-8"))
    m = s["meta"]
    chosen = m.get("chosen_judge")
    r = next((j for j in s["judges"] if j["judge"] == chosen), None)
    row.update({"coppie": m["pairs"], "min_k": m["min_k"], "regola_k": m.get("min_k_rule"),
                "insufficiente": m.get("insufficient"), "rater": m["raters_used"],
                "giudizi": m["judgments_used"], "judge_scelto": chosen})
    if r and not quiet:
        row.update({"qwk": r["accuracy"].get("qwk"),
                    "qwk_ci_low": (r["accuracy"].get("qwk_ci") or [None, None])[0],
                    "qwk_ci_high": (r["accuracy"].get("qwk_ci") or [None, None])[1],
                    "tetto_umano_loo": r["adequacy"].get("loo_human"),
                    "degradazione": r["adequacy"].get("degradation"),
                    "smd": r["adequacy"].get("smd"),
                    "adeguato": r["adequacy"].get("adequate")})
    return row, cmd


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--crowd", required=True, help="export.csv scaricato dopo la chiusura")
    ap.add_argument("--out", default=os.path.join("analisi", "agreement"))
    ap.add_argument("--cutoff", default=CUTOFF_UTC, help="UTC; default = piano §2")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--quiet", action="store_true", help="collaudo: nessun numero stampato")
    ap.add_argument("--paper", action="store_true",
                    help="copia la tabella primaria in paper/tables/agreement.tex")
    a = ap.parse_args()

    judges = [(n, p) for n, p in CANDIDATES if complete(p)]
    skipped = [n for n, p in CANDIDATES if (n, p) not in judges]
    prefer = [n for n, _ in judges]
    base = ["--cutoff", a.cutoff, "--min-k", "auto", "--check-rule", "largo"]
    os.makedirs(a.out, exist_ok=True)

    rows, cmds = [], {}
    row, cmd = run("primaria", base, a.crowd, a.out, judges, prefer, a.quiet, a.boot)
    rows.append(row)
    cmds["primaria"] = cmd
    alt_k = "3" if row.get("min_k") == 5 else "5"
    variants = [
        ("sens_controllo_stretto", ["--cutoff", a.cutoff, "--min-k", "auto",
                                    "--check-rule", "stretto"]),
        ("sens_solo_con_controllo", base + ["--require-check"]),
        ("sens_k_alternativo", ["--cutoff", a.cutoff, "--min-k", alt_k,
                                "--check-rule", "largo"]),
        ("sens_tempo", base + ["--min-median-seconds", "60"]),
    ]
    for name, extra in variants:
        row, cmd = run(name, extra, a.crowd, a.out, judges, prefer, a.quiet, a.boot)
        rows.append(row)
        cmds[name] = cmd
    expl = [(n, p) for n, p in EXPLORATORY if os.path.exists(os.path.join(ROOT, p))]
    row, cmd = run("esplorativa_judge_v2", base, a.crowd, a.out, expl,
                   [n for n, _ in expl], a.quiet, a.boot)
    rows.append(row)
    cmds["esplorativa_judge_v2"] = cmd

    pd.DataFrame(rows).to_csv(os.path.join(a.out, "sensibilita.csv"), index=False)
    with open(a.crowd, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    manifest = {"crowd": a.crowd, "crowd_sha256": sha, "cutoff_utc": a.cutoff,
                "candidates": prefer, "candidates_skipped_incomplete": skipped,
                "commands": {k: " ".join(v[1:]) for k, v in cmds.items()}}
    with open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)

    sys.stdout.reconfigure(encoding="utf-8")
    print(f"candidati: {', '.join(prefer)}"
          + (f" (esclusi perché incompleti: {', '.join(skipped)})" if skipped else ""))
    for r in rows:
        if r["esito"] != "ok":
            print(f"  {r['variante']:26} NON ESEGUITA: {r['esito']}")
        elif a.quiet:
            print(f"  {r['variante']:26} ok")
        else:
            q = r.get("qwk")
            print(f"  {r['variante']:26} coppie {r['coppie']:3} (k >= {r['min_k']})"
                  f"{' INSUFFICIENTE' if r.get('insufficiente') else ''}  "
                  f"scelto {r['judge_scelto']}  QWK "
                  f"{'--' if q is None else f'{q:.2f}'}  "
                  f"adeguato {'sì' if r.get('adeguato') else 'no'}")
    if a.paper and not a.quiet and rows[0]["esito"] == "ok":
        dst = os.path.join(ROOT, "paper", "tables", "agreement.tex")
        shutil.copyfile(os.path.join(a.out, "primaria", "table_agreement.tex"), dst)
        print(f"tabella copiata in {os.path.relpath(dst, ROOT)}")
    print(f"uscite in {a.out}")


if __name__ == "__main__":
    main()

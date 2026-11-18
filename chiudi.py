"""La chiusura della crowd in un comando: export, analisi, figura, macro, audit.

  python chiudi.py                # il giorno della chiusura, sui dati veri
  python chiudi.py --dry-run      # prova su un export sintetico, non tocca paper/
  python chiudi.py --crowd <csv>  # export gia' scaricato

Fa, in ordine, i passi del paragrafo 12 di docs/PIANO_ANALISI_CROWD.md e si ferma al
primo che fallisce. Alla fine dice che cosa resta da fare in base all'adeguatezza del
judge scelto: con un judge adeguato parte il labeling dei 42k, altrimenti i numeri del
corpus si riportano come stime (decisione 4 del paragrafo 13).

Il token di PythonAnywhere sta in `.env` come PYTHONANYWHERE_API_KEY, ma lo script di
download lo vuole in PA_API_TOKEN: questo file fa la traduzione da solo.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CUTOFF_DEFAULT = "2026-11-27 22:59:59"      # piano 2, ora di Roma 23:59:59


def load_token() -> None:
    """PA_API_TOKEN dal .env, dove la chiave si chiama PYTHONANYWHERE_API_KEY."""
    if os.environ.get("PA_API_TOKEN"):
        return
    path = os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip().startswith("PYTHONANYWHERE_API_KEY"):
                os.environ["PA_API_TOKEN"] = line.split("=", 1)[1].strip().strip('"\'')
                return


def run(label: str, args: list[str], tolerate: bool = False) -> None:
    """Un passo della chiusura: sempre python, sempre dalla root della repo.
    Con tolerate un codice di uscita diverso da 0 avvisa e non ferma tutto."""
    print(f"\n=== {label}\n    python {' '.join(args)}", flush=True)
    r = subprocess.run([sys.executable] + args, cwd=ROOT)
    if r.returncode != 0:
        if tolerate:
            print(f"    avviso: '{label}' segnala qualcosa da sistemare")
            return
        sys.exit(f"\nfermo: '{label}' e' uscito con {r.returncode}")


def newest_export() -> str | None:
    found = sorted(glob.glob(os.path.join(ROOT, "risultati_crowd", "*", "export.csv")))
    return found[-1] if found else None


def verdict(out_dir: str) -> None:
    path = os.path.join(out_dir, "primaria", "summary.json")
    if not os.path.exists(path):
        path = os.path.join(out_dir, "summary.json")
    if not os.path.exists(path):
        print("\nnessun summary.json: l'analisi primaria non e' stata eseguita "
              "(troppo pochi giudizi). I numeri restano descrittivi, piano 4.")
        return
    with open(path, encoding="utf-8") as fh:
        s = json.load(fh)
    chosen = s["meta"].get("chosen_judge")
    blk = next((j for j in s["judges"] if j["judge"] == chosen), s["judges"][0])
    a = blk["adequacy"]
    def n(x):
        return "n/d" if x is None else f"{float(x):.3f}"

    print(f"\n=== verdetto\n    judge scelto: {chosen}")
    print(f"    QWK {n(a.get('qwk'))}  soglia {a.get('qwk_min')}")
    print(f"    degradazione {n(a.get('degradation'))}  soglia {a.get('max_degradation')}")
    print(f"    SMD {n(a.get('smd'))}  soglia {a.get('max_smd')}")
    if a.get("adequate"):
        print("    adeguato: labeling dei 42k con questa configurazione\n"
              "      judge locale: .\\judge_v3_batch.ps1 -Include42k  (circa 19 ore)")
    else:
        print("    NON adeguato: si etichetta comunque (decisione 4), ma i numeri del\n"
              "      corpus vanno nel paper come stime del judge, con l'accordo accanto.\n"
              "      Se cade solo l'SMD: confronti fra celle, non livelli assoluti.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--crowd", help="export.csv da usare, invece di scaricarlo")
    ap.add_argument("--cutoff", default=CUTOFF_DEFAULT, help="UTC, piano 2")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--dry-run", action="store_true",
                    help="export sintetico, niente download, paper/ intatto")
    # default identico a quello di analisi_chiusura.py, cosi' la figura lo trova
    ap.add_argument("--out", default=os.path.join("analisi", "agreement"))
    a = ap.parse_args()

    if a.dry_run:
        print("DRY RUN: dati sintetici, il paper non viene toccato")
        a.out = os.path.join("analisi", "dryrun")
        run("analisi su dati sintetici",
            ["analisi_agreement.py", "--simulate",
             "--judge", "box_zero=gold_eval_v3_nofewshot/eval_report.csv",
             "--judge", "luna_zero=gold_eval_v3_openai_luna_zero/eval_report.csv",
             "--out", a.out, "--boot", "200", "--quiet"])
        run("macro dei numeri", ["numeri_paper.py", "--chiusura", a.out])
        run("audit dei numeri del paper", ["numeri_paper.py", "--audit"],
        tolerate=True)
        verdict(a.out)
        return 0

    crowd = a.crowd
    if not crowd:
        load_token()
        if not os.environ.get("PA_API_TOKEN"):
            return int(bool(print("manca PA_API_TOKEN e non l'ho trovato nel .env")))
        run("download dei risultati", ["-m", "crowd_app.scarica_risultati"])
        crowd = newest_export()
    if not crowd or not os.path.exists(crowd):
        return int(bool(print("export.csv non trovato: passalo con --crowd")))
    print(f"export: {crowd}")

    run("analisi primaria e sensibilita'",
        ["analisi_chiusura.py", "--crowd", crowd, "--out", a.out,
         "--cutoff", a.cutoff, "--boot", str(a.boot), "--paper"])
    run("figura dell'accordo", ["paper/figures/make_fig_agreement.py",
                                "--src", os.path.join(a.out, "primaria")])
    run("macro dei numeri", ["numeri_paper.py", "--chiusura",
                             os.path.join(a.out, "primaria")])
    run("audit dei numeri del paper", ["numeri_paper.py", "--audit"],
        tolerate=True)
    verdict(a.out)
    print("\nda fare a mano: voce in docs/DIARIO.md e in docs/REGISTRO_ESPERIMENTI.md,\n"
          "poi python sync_caf_framework.py --write e commit nella repo caf-framework.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

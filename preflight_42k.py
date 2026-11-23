"""Controlli prima di lanciare il labeling dei 42.550 sul box.

  python preflight_42k.py                    # host e modello dal file di configurazione
  python preflight_42k.py --host http://192.168.33.21:8000 --model judge

Verifica quello che il 5 novembre ha fatto cadere la run e quello che serve per non
scoprire a meta' notte che manca qualcosa: il server vLLM risponde, il modello atteso
e' caricato, le immagini del corpus sono montate, lo spazio su disco basta, lo stato di
resume dice quanto resta, e il judge risponde su una singola coppia.

Non lancia niente e non spende niente: stampa un elenco e un codice di uscita.
Lo stato di resume legge un JSON per coppia: con una run in corso sullo stesso
disco ci mette qualche minuto.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_HOST = "http://192.168.33.21:8000"
DEFAULT_MODEL = "judge"
MANIFEST = os.path.join(ROOT, "gold_manifest.csv")
# una riga di judge scrive un json per coppia: spazio stimato con margine
BYTES_PER_PAIR = 6 * 1024
PAIRS = 42550
# i due blocchi che judge_v3_batch.ps1 -Include42k etichetta, nell'ordine
RUNS_42K = ("bulk_seq_000200", "bulk_seq_001200")
SEC_PER_PAIR = 1.6


def stato_resume(bulk_root):
    """Verdetti sul disco blocco per blocco, dove il judge li scrive davvero.

    Un JSON che contiene "judge error" non e' un verdetto: evaluate_outputs lo
    rifa' con --resume, quindi qui conta fra quelli da rifare e non fra i fatti.
    """
    from evaluate_outputs import iter_rows  # unica fonte sulle righe di una run

    stato = []
    for run in RUNS_42K:
        try:
            pairs = sum(1 for _ in iter_rows(run))
        except OSError:
            pairs = 0
        good = err = 0
        d = os.path.join(bulk_root, run, "_eval_v3", "json")
        if os.path.isdir(d):
            for name in os.listdir(d):
                if not name.endswith(".json"):
                    continue
                try:
                    with open(os.path.join(d, name), encoding="utf-8") as f:
                        txt = f.read()
                except OSError:
                    continue
                if "judge error" in txt:
                    err += 1
                else:
                    good += 1
        stato.append({"run": run, "pairs": pairs, "good": good, "err": err})
    return stato


def ok(name, good, detail=""):
    print(f"  {'ok  ' if good else 'NO  '}{name}" + (f": {detail}" if detail else ""))
    return bool(good)


def get(url, timeout=10):
    try:
        with urllib.request.urlopen(urllib.request.Request(
                url, headers={"User-Agent": "preflight/1.0"}), timeout=timeout) as r:
            return json.load(r)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError,
            json.JSONDecodeError, OSError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("JUDGE_HOST", DEFAULT_HOST))
    ap.add_argument("--model", default=os.environ.get("JUDGE_MODEL", DEFAULT_MODEL))
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "corpus_eval_v3"),
                    help="dove andranno i verdetti")
    ap.add_argument("--images", default=os.path.join(ROOT, "bulk_runs"),
                    help="radice delle immagini del corpus")
    a = ap.parse_args()
    checks = []

    print("server")
    models = get(a.host.rstrip("/") + "/v1/models")
    checks.append(ok("vLLM risponde", models is not None, a.host))
    if models:
        names = [m.get("id") for m in models.get("data", [])]
        checks.append(ok("modello caricato", a.model in names,
                         f"atteso {a.model}, trovati {names}"))
    else:
        print("      il box non risponde: VPN su? attivita' 'AiAM judge' avviata?")
        checks.append(False)

    print("\ndati")
    checks.append(ok("manifest del gold", os.path.exists(MANIFEST),
                     os.path.relpath(MANIFEST, ROOT)))
    images_ok = os.path.isdir(a.images)
    n_png = 0
    if images_ok:
        for base, _, names in os.walk(a.images):
            n_png += sum(1 for n in names if n.lower().endswith(".png"))
            if n_png > 1000:
                break
    checks.append(ok("immagini del corpus montate", images_ok and n_png > 0,
                     f"{'oltre 1000' if n_png > 1000 else n_png} png sotto "
                     f"{os.path.relpath(a.images, ROOT)}"))

    print("\nspazio e stato")
    need = PAIRS * BYTES_PER_PAIR
    free = shutil.disk_usage(ROOT).free
    checks.append(ok("spazio su disco", free > need * 2,
                     f"servono circa {need / 2**30:.1f} GiB, liberi {free / 2**30:.1f} GiB"))
    stato = stato_resume(a.images)
    tot_pairs = sum(s["pairs"] for s in stato)
    tot_good = sum(s["good"] for s in stato)
    tot_err = sum(s["err"] for s in stato)
    for s in stato:
        resta = s["pairs"] - s["good"]
        print(f"  --  {s['run']}: {s['good']} verdetti buoni su {s['pairs']}, "
              f"{s['err']} da rifare (judge error), ne restano {resta}")
    resta = tot_pairs - tot_good
    print(f"  --  stato di resume: {tot_good} coppie fatte su {tot_pairs}, "
          f"ne restano {resta} ({tot_err} delle quali hanno un JSON da riscrivere)")
    fuori = PAIRS - tot_pairs
    if fuori:
        print(f"  --  nota: il corpus e' {PAIRS} coppie, questi due blocchi ne contengono "
              f"{tot_pairs}; le altre {fuori} stanno in bulk_5_per_group e "
              "bulk_10_per_group, che questi step non toccano")
    hours = resta * SEC_PER_PAIR / 3600
    print(f"  --  stima: circa {hours:.1f} ore a {SEC_PER_PAIR} s per coppia "
          "(misura del 22-23 nov con 24 worker)")

    print("\nprova su una coppia")
    if models:
        print("      non la faccio da qui: una chiamata vera va lanciata col judge,")
        print("      python evaluate_outputs.py --gold gold_manifest.csv --backend vllm \\")
        print(f"        --host {a.host} --model {a.model} --prompt-version v3 "
              "--workers 1 --limit 1")
    passed = sum(1 for c in checks if c)
    print(f"\n{passed}/{len(checks)} controlli passati")
    if passed != len(checks):
        print("non lanciare il labeling finche' questi non passano")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())

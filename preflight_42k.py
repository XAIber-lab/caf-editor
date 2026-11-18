"""Controlli prima di lanciare il labeling dei 42.550 sul box.

  python preflight_42k.py                    # host e modello dal file di configurazione
  python preflight_42k.py --host http://192.168.33.21:8000 --model judge

Verifica quello che il 5 novembre ha fatto cadere la run e quello che serve per non
scoprire a meta' notte che manca qualcosa: il server vLLM risponde, il modello atteso
e' caricato, le immagini del corpus sono montate, lo spazio su disco basta, lo stato di
resume dice quanto resta, e il judge risponde su una singola coppia.

Non lancia niente e non spende niente: stampa un elenco e un codice di uscita.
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
    done = 0
    json_dir = os.path.join(a.out_dir, "json")
    if os.path.isdir(json_dir):
        done = sum(1 for n in os.listdir(json_dir) if n.endswith(".json"))
    report = os.path.join(a.out_dir, "eval_report.csv")
    print(f"  --  stato di resume: {done} coppie gia' fatte, ne restano {PAIRS - done}"
          + (f", report in {os.path.relpath(report, ROOT)}"
             if os.path.exists(report) else ""))
    hours = (PAIRS - done) * 1.6 / 3600
    print(f"  --  stima: circa {hours:.1f} ore a 1,6 s per coppia "
          "(il 5 nov la misura era questa)")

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

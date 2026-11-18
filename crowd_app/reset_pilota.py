"""Azzera il DB della crowd app online (rater, risposte, occorrenze, demographics,
commenti; le coppie restano). IRREVERSIBILE: scaricare prima i dati
(`python -m crowd_app.scarica_risultati` o i CSV di /admin/*).

    python -m crowd_app.reset_pilota --yes

La chiave admin si legge da instructions/crowd_admin.txt e non viene mai stampata.
"""
import argparse
import os
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = os.path.join(ROOT, "instructions", "crowd_admin.txt")
BASE = "https://caf.pythonanywhere.com"


def admin_key():
    with open(KEY_FILE, encoding="utf-8") as fh:
        for line in fh:
            name, sep, value = line.strip().partition("=")
            if sep and name and name != "url" and " " not in name and value.strip():
                return value.strip()
    sys.exit(f"chiave admin non trovata in {KEY_FILE}")


def call(path, key, **params):
    q = urllib.parse.urlencode({"key": key, **params})
    with urllib.request.urlopen(f"{BASE}{path}?{q}", timeout=60) as r:
        return r.read().decode("utf-8", "replace").replace(key, "***")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--yes", action="store_true", help="conferma: azzera davvero")
    args = ap.parse_args()
    key = admin_key()
    print("--- prima\n" + call("/admin/status", key))
    if not args.yes:
        sys.exit("niente fatto: aggiungere --yes per azzerare")
    print("--- reset\n" + call("/admin/reset", key, confirm="yes"))
    print("--- dopo\n" + call("/admin/status", key))


if __name__ == "__main__":
    main()

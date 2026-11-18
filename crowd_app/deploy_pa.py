#!/usr/bin/env python3
"""Deploy della crowd app su PythonAnywhere via API, da qualunque PC.

Carica i file della crowd app tracciati da git (codice, template,
`data/gold_pairs.csv`) sopra `/home/<utente>/crowd_app`, ricarica la webapp e
verifica dal vivo che giri la tassonomia giusta. Non tocca `static/gold/` (le
immagini sono già sul server) né i database: la v2 crea da sola
`data/crowd_v2.db` al primo avvio, il vecchio `crowd.db` resta dov'è.

Prima di caricare lancia lo smoke test: se fallisce, non carica niente.

Token API: pythonanywhere.com → Account → API token. Lo legge da
`PA_API_TOKEN` o da `instructions/pythonanywhere_token.txt` (gitignored).
La chiave admin per la verifica la legge dal file WSGI sul server, senza
stamparla.

Uso (dalla root del repo):
    python -m crowd_app.deploy_pa --dry-run    # cosa caricherebbe, senza rete
    python -m crowd_app.deploy_pa
"""
import argparse
import csv
import io
import os
import re
import subprocess
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(ROOT, "instructions", "pythonanywhere_token.txt")
USER = os.environ.get("PA_USER", "caf")
API = f"https://www.pythonanywhere.com/api/v0/user/{USER}"
DOMAIN = f"{USER}.pythonanywhere.com"
REMOTE_DIR = f"/home/{USER}/crowd_app"
WSGI = f"/var/www/{DOMAIN.replace('.', '_')}_wsgi.py"
SKIP = {"crowd_app/deploy_pa.py",          # strumenti locali, non servono online
        "crowd_app/scarica_risultati.py"}


def files_to_upload():
    out = subprocess.run(["git", "ls-files", "crowd_app"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.split() if p not in SKIP and not p.endswith(".md")]


def token():
    raw = os.environ.get("PA_API_TOKEN", "")
    if not raw and os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, encoding="utf-8-sig") as f:
            raw = f.read()
    # Il token è 40 caratteri esadecimali: ignora prompt e spazi incollati.
    m = re.search(r"[0-9a-f]{40}", raw)
    tok = m.group(0) if m else None
    if not tok:
        sys.exit(f"Token mancante: PA_API_TOKEN o {TOKEN_FILE}")
    return tok


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-smoke", action="store_true")
    args = ap.parse_args()

    paths = files_to_upload()
    if args.dry_run:
        print(f"{len(paths)} file verso {REMOTE_DIR}:")
        print("\n".join("  " + p for p in paths))
        return

    if not args.skip_smoke:
        r = subprocess.run([sys.executable, "-m", "crowd_app.smoke_test"],
                           cwd=ROOT, capture_output=True, text=True)
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")
        if r.returncode:
            sys.exit("Smoke test fallito: niente deploy.\n" + r.stdout + r.stderr)

    s = requests.Session()
    s.headers["Authorization"] = f"Token {token()}"

    r = s.get(f"{API}/files/path{REMOTE_DIR}/")
    if r.status_code != 200:
        sys.exit(f"{REMOTE_DIR} non raggiungibile ({r.status_code}): "
                 "layout del server diverso da DEPLOY_PYTHONANYWHERE.md?")

    for p in paths:
        remote = f"/home/{USER}/{p}"
        with open(os.path.join(ROOT, p), "rb") as f:
            r = s.post(f"{API}/files/path{remote}", files={"content": f})
        if r.status_code not in (200, 201):
            sys.exit(f"upload fallito {p}: {r.status_code} {r.text[:200]}")
        print(f"  {r.status_code}  {remote}")

    r = s.post(f"{API}/webapps/{DOMAIN}/reload/")
    if r.status_code != 200:
        sys.exit(f"reload fallito: {r.status_code} {r.text[:200]}")
    print(f"reload {DOMAIN}: ok")

    # Verifica dal vivo con la chiave admin del WSGI (mai stampata).
    r = s.get(f"{API}/files/path{WSGI}")
    m = re.search(r"""CROWD_ADMIN_KEY['"]\]\s*=\s*['"]([^'"]+)""", r.text or "")
    live = requests.get(f"https://{DOMAIN}/", timeout=60)
    print(f"landing: {live.status_code}")
    if not m:
        print("chiave admin non trovata nel WSGI: verifica admin saltata")
        return
    key = m.group(1)
    tax = requests.get(f"https://{DOMAIN}/admin/taxonomy",
                       params={"key": key}, timeout=60)
    rows = list(csv.DictReader(io.StringIO(tax.text))) if tax.ok else []
    from crowd_app import taxonomy as tx
    ok = tax.ok and len(rows) == len(tx.SUBTYPE_CODES)
    print(f"tassonomia online: {len(rows)} sottotipi "
          f"({'allineata' if ok else 'NON allineata'} a taxonomy.py)")
    st = requests.get(f"https://{DOMAIN}/admin/status",
                      params={"key": key}, timeout=60)
    print(f"admin/status: {st.status_code}")
    if st.ok:
        print(st.text[:600])
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()

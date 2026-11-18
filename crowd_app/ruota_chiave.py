"""Ruota la chiave admin della crowd app: WSGI su PythonAnywhere + file locale.

    python -m crowd_app.ruota_chiave

Genera una chiave nuova, la scrive al posto della vecchia nel file WSGI della webapp
(`CROWD_ADMIN_KEY`) e in `instructions/crowd_admin.txt`, ricarica la webapp e verifica
che la nuova apra /admin/status e la vecchia no. Nessuna chiave viene stampata.
Token API: PA_API_TOKEN, instructions/pythonanywhere_token.txt o PYTHONANYWHERE_API_KEY in .env.
"""
import os
import re
import secrets
import sys

import requests

from crowd_app.deploy_pa import API, DOMAIN, WSGI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = os.path.join(ROOT, "instructions", "crowd_admin.txt")
TOKEN_FILE = os.path.join(ROOT, "instructions", "pythonanywhere_token.txt")
KEY_RE = re.compile(r"""(CROWD_ADMIN_KEY['"]\]\s*=\s*['"])([^'"]+)(['"])""")


def api_token():
    tok = os.environ.get("PA_API_TOKEN", "").strip()
    if not tok and os.path.exists(TOKEN_FILE):
        tok = open(TOKEN_FILE, encoding="utf-8").read().strip()
    env = os.path.join(ROOT, ".env")
    if not tok and os.path.exists(env):
        for line in open(env, encoding="utf-8"):
            name, _, value = line.strip().partition("=")
            if name == "PYTHONANYWHERE_API_KEY":
                tok = value.strip().strip('"').strip("'")
    if not tok:
        sys.exit("token API PythonAnywhere mancante")
    return tok


def status_code(key):
    r = requests.get(f"https://{DOMAIN}/admin/status", params={"key": key}, timeout=60)
    return r.status_code


def main():
    s = requests.Session()
    s.headers["Authorization"] = f"Token {api_token()}"
    r = s.get(f"{API}/files/path{WSGI}", timeout=60)
    if not r.ok:
        sys.exit(f"WSGI non letto: {r.status_code}")
    wsgi = r.text
    m = KEY_RE.search(wsgi)
    if not m:
        sys.exit("CROWD_ADMIN_KEY non trovata nel WSGI: niente cambiato")
    old = m.group(2)
    new = secrets.token_hex(20)
    wsgi_new = KEY_RE.sub(lambda mm: mm.group(1) + new + mm.group(3), wsgi, count=1)

    r = s.post(f"{API}/files/path{WSGI}", files={"content": ("wsgi.py", wsgi_new.encode("utf-8"))},
               timeout=60)
    if r.status_code not in (200, 201):
        sys.exit(f"WSGI non scritto: {r.status_code} (chiave vecchia ancora valida)")
    r = s.post(f"{API}/webapps/{DOMAIN}/reload/", timeout=120)
    if not r.ok:
        sys.exit(f"reload fallito: {r.status_code}. WSGI già aggiornato: ricaricare dal tab Web")

    local = open(KEY_FILE, encoding="utf-8").read()
    n_local = local.count(old)
    with open(KEY_FILE, "w", encoding="utf-8") as fh:
        fh.write(local.replace(old, new))

    new_code, old_code = status_code(new), status_code(old)
    print(f"WSGI aggiornato e webapp ricaricata; {n_local} occorrenze sostituite in "
          f"instructions/crowd_admin.txt")
    print(f"verifica: chiave nuova -> {new_code} (atteso 200), vecchia -> {old_code} (atteso 403)")
    if new_code != 200 or old_code != 403:
        sys.exit("verifica NON riuscita: controllare il tab Web di PythonAnywhere")


if __name__ == "__main__":
    main()

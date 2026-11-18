#!/usr/bin/env python3
"""Scarica i risultati della crowd app da caf.pythonanywhere.com e riassume chi
ha finito. Solo letture: nessuna scrittura sul server.

Salva in `risultati_crowd/AAAA-MM-GG_HHMM/` (gitignored) i CSV di admin
(raters, export, occurrences, demographics, taxonomy) e `status.txt`, poi
stampa, separati per pilota e principale: rater entrati, con demographics,
che hanno finito il blocco base, che hanno preso blocchi opzionali, controlli
di attenzione superati, minuti per coppia e minuti per sessione.

Chiave admin: la legge dal file WSGI sul server via API, come
`deploy_pa.py`, senza stamparla. Serve il token API in `PA_API_TOKEN` o in
`instructions/pythonanywhere_token.txt`.

Uso (dalla root del repo):   python -m crowd_app.scarica_risultati
"""
import csv
import datetime
import io
import os
import re
import statistics
import sys

import requests

from crowd_app import config
from crowd_app.deploy_pa import API, DOMAIN, ROOT, WSGI, token

ENDPOINTS = ("raters", "export", "occurrences", "demographics", "taxonomy")


def admin_key():
    s = requests.Session()
    s.headers["Authorization"] = f"Token {token()}"
    r = s.get(f"{API}/files/path{WSGI}", timeout=60)
    m = re.search(r"""CROWD_ADMIN_KEY['"]\]\s*=\s*['"]([^'"]+)""", r.text or "")
    if not m:
        sys.exit("chiave admin non trovata nel file WSGI")
    return m.group(1)


def rows(text):
    return list(csv.DictReader(io.StringIO(text)))


def summary(raters, export, demo, pilot):
    base = config.PAIRS_PER_RATER + (1 if config.ATTENTION_CHECK else 0)
    rs = [r for r in raters if r["pilot"] == pilot]
    toks = {r["token"] for r in rs}
    with_demo = {d["token"] for d in demo} & toks
    finished = [r for r in rs if int(r["done"]) >= base]
    secs = [float(e["seconds"]) for e in export
            if e["token"] in toks and float(e["seconds"] or -1) > 0]
    per_session = {}
    for e in export:
        if e["token"] in toks and float(e["seconds"] or -1) > 0:
            per_session[e["token"]] = per_session.get(e["token"], 0) + float(e["seconds"])
    out = [
        f"  rater entrati (consenso):           {len(rs)}",
        f"  con demographics:                   {len(with_demo)}",
        f"  hanno finito il blocco base ({base}):  {len(finished)}",
        f"  hanno preso blocchi opzionali:      "
        f"{sum(int(r['blocks']) > 1 for r in rs)}",
        f"  hanno detto 'ho finito' all'offerta: {sum(r['stopped'] == '1' for r in rs)}",
        f"  controllo di attenzione superato:   "
        f"{sum(r['checks_passed'] == '1' for r in rs)}"
        f"/{sum(r['checks_done'] == '1' for r in rs)}",
    ]
    gold = [e for e in export if e["token"] in toks and e["kind"] == "gold"
            and e.get("data_integrity", "") != ""]
    if gold:
        n = sum(e["data_integrity"] == "1" for e in gold)
        out.append(f"  giudizi gold con dati alterati:     {n}/{len(gold)} "
                   f"({100 * n / len(gold):.0f}%, indice di integrità dei dati)")
    if secs:
        out.append(f"  minuti per coppia, mediano:         "
                   f"{statistics.median(secs) / 60:.2f} (su {len(secs)} schermate)")
    if per_session:
        mins = sorted(v / 60 for v in per_session.values())
        out.append(f"  minuti per sessione (solo schermate): mediano "
                   f"{statistics.median(mins):.1f}, min {mins[0]:.1f}, "
                   f"max {mins[-1]:.1f}")
    return out


def main():
    key = admin_key()
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    out_dir = os.path.join(ROOT, "risultati_crowd", stamp)
    os.makedirs(out_dir, exist_ok=True)
    got = {}
    for ep in ("status",) + ENDPOINTS:
        r = requests.get(f"https://{DOMAIN}/admin/{ep}", params={"key": key},
                         timeout=120)
        r.raise_for_status()
        got[ep] = r.text
        ext = "txt" if ep == "status" else "csv"
        with open(os.path.join(out_dir, f"{ep}.{ext}"), "w", encoding="utf-8",
                  newline="") as f:
            f.write(r.text)
    raters, export, demo = (rows(got[e]) for e in ("raters", "export", "demographics"))
    print(f"salvato in {os.path.relpath(out_dir, ROOT)}\n")
    print(got["status"], "\n")
    for pilot, name in (("1", "PILOTA (/pilot)"), ("0", "PRINCIPALE (/)")):
        print(name)
        print("\n".join(summary(raters, export, demo, pilot)), "\n")


if __name__ == "__main__":
    main()

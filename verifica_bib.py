"""Confronta le voci del .bib con i metadati di Crossref, voce per voce.

  python verifica_bib.py                 # tutte le chiavi citate con \\ccite
  python verifica_bib.py --all           # tutte le voci del .bib
  python verifica_bib.py --offline       # solo i controlli locali, nessuna rete

Per ogni chiave legge il DOI dal `.bib`, lo chiede a api.crossref.org e confronta
titolo, primo autore, anno e sede. Scrive `paper/BIB_CHECK.md` con una riga per voce.

Che cosa questo script NON fa: dire se la frase del paper afferma quello che la fonte
afferma davvero. Quello resta un controllo umano. Qui si chiude solo la parte
meccanica (il DOI esiste, i metadati combaciano), cosi' il controllo a mano parte
dalle voci che risultano diverse invece che da tutte e 29.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
BIB = os.path.join(ROOT, "paper", "bibliography.bib")
SECTIONS = os.path.join(ROOT, "paper", "sections")
OUT = os.path.join(ROOT, "paper", "BIB_CHECK.md")
API = "https://api.crossref.org/works/"
# nessun dato personale nella richiesta: client generico, niente mailto
UA = "bib-check/1.0 (python-urllib)"

ENTRY = re.compile(r"@(\w+)\s*\{\s*([^,]+),(.*?)\n\}", re.DOTALL)
FIELD = re.compile(r"(\w+)\s*=\s*[{\"](.*?)[}\"]\s*,?\s*$", re.MULTILINE | re.DOTALL)


def norm(s: str) -> str:
    s = re.sub(r"\{|\}|\\[a-zA-Z]+", " ", s or "")
    # via gli accenti e le lettere non ascii: "Kazangırler" e "Kazangirler" sono la stessa
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("ı", "i").replace("İ", "i")
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return " ".join(s.split())


def parse_bib() -> dict[str, dict]:
    with open(BIB, encoding="utf-8") as fh:
        text = fh.read()
    out = {}
    for kind, key, body in ENTRY.findall(text):
        fields = {}
        for name, value in FIELD.findall(body):
            fields[name.lower()] = " ".join(value.split())
        fields["_type"] = kind.lower()
        out[key.strip()] = fields
    return out


def ccite_keys() -> list[str]:
    keys = set()
    for name in sorted(os.listdir(SECTIONS)):
        if not name.endswith(".tex"):
            continue
        with open(os.path.join(SECTIONS, name), encoding="utf-8") as fh:
            for group in re.findall(r"\\ccite\{([^}]*)\}", fh.read()):
                keys.update(k.strip() for k in group.split(",") if k.strip())
    return sorted(keys)


def fetch(url: str, accept: str) -> dict | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError,
            json.JSONDecodeError, UnicodeDecodeError):
        return None


def metadata(doi: str) -> tuple[dict | None, str]:
    """Metadati del DOI: prima Crossref, poi doi.org, che copre anche DataCite
    (i DOI arXiv stanno la', non su Crossref)."""
    got = fetch(API + urllib.parse.quote(doi, safe=""), "application/json")
    if got and got.get("message"):
        return got["message"], "crossref"
    csl = fetch("https://doi.org/" + urllib.parse.quote(doi, safe="/"),
                "application/vnd.citationstyles.csl+json")
    if csl:
        # il CSL-JSON usa gli stessi nomi di campo che leggiamo sotto
        if isinstance(csl.get("title"), str):
            csl["title"] = [csl["title"]]
        if isinstance(csl.get("container-title"), str):
            csl["container-title"] = [csl["container-title"]]
        return csl, "doi.org"
    return None, ""


def first_surname(authors: str) -> str:
    first = (authors or "").split(" and ")[0]
    if "," in first:
        return norm(first.split(",")[0])
    return norm(first.split()[-1]) if first.split() else ""


def check(key: str, e: dict, offline: bool) -> dict:
    row = {"key": key, "doi": e.get("doi", ""), "problems": [], "crossref": "", "where": ""}
    if not e.get("doi"):
        row["problems"].append("nessun DOI nel .bib")
        return row
    if not e.get("title"):
        row["problems"].append("nessun titolo nel .bib")
    if offline:
        return row
    m, where = metadata(e["doi"])
    if m is None:
        row["problems"].append("DOI non risolto")
        return row
    row["where"] = where
    cr_title = " ".join(m.get("title") or [""])
    row["crossref"] = cr_title[:70]
    if norm(cr_title) != norm(e.get("title", "")):
        a, b = norm(e.get("title", "")), norm(cr_title)
        if a not in b and b not in a:
            row["problems"].append("titolo diverso")
    year_bib = re.sub(r"\D", "", e.get("year", ""))[:4]
    parts = ((m.get("issued") or {}).get("date-parts") or [[None]])[0]
    year_cr = str(parts[0]) if parts and parts[0] else ""
    if year_bib and year_cr and year_bib != year_cr:
        row["problems"].append(f"anno {year_bib} contro {year_cr}")
    sb = first_surname(e.get("author", ""))
    authors = m.get("author") or []
    sc = norm((authors[0].get("family") if authors else "") or "")
    if sb and sc and sb != sc:
        row["problems"].append(f"primo autore {sb} contro {sc}")
    venue_bib = norm(e.get("journal") or e.get("booktitle") or "")
    venue_cr = norm(" ".join(m.get("container-title") or [""]))
    if venue_bib and venue_cr and venue_bib not in venue_cr and venue_cr not in venue_bib:
        row["problems"].append("sede diversa")
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="tutte le voci del .bib")
    ap.add_argument("--offline", action="store_true", help="nessuna rete")
    a = ap.parse_args()

    bib = parse_bib()
    keys = sorted(bib) if a.all else ccite_keys()
    missing = [k for k in keys if k not in bib]
    keys = [k for k in keys if k in bib]

    rows = []
    for i, k in enumerate(keys, start=1):
        rows.append(check(k, bib[k], a.offline))
        print(f"  [{i}/{len(keys)}] {k}: "
              f"{'ok' if not rows[-1]['problems'] else ', '.join(rows[-1]['problems'])}")
        if not a.offline:
            time.sleep(0.3)

    bad = [r for r in rows if r["problems"]]
    L = ["# Controllo della bibliografia",
         "",
         "Generato da `python verifica_bib.py`. Per ogni chiave citata con `\\ccite` il DOI",
         "del `.bib` viene chiesto a Crossref e i metadati confrontati con la voce locale.",
         "",
         "**Questo controllo non dice se la frase del paper afferma cio' che la fonte afferma.**",
         "Quello resta da fare a mano, e parte dalle voci segnalate qui sotto.",
         "",
         f"Voci controllate: **{len(rows)}**. Con differenze: **{len(bad)}**."
         + (f" Chiavi citate e non presenti nel .bib: **{len(missing)}**." if missing else ""),
         "",
         "| chiave | DOI | esito | registro | titolo trovato |",
         "|---|---|---|---|---|"]
    for r in rows:
        esito = "ok" if not r["problems"] else "; ".join(r["problems"])
        L.append(f"| `{r['key']}` | {r['doi']} | {esito} | {r['where']} | {r['crossref']} |")
    if missing:
        L += ["", "## Chiavi citate ma assenti dal .bib", ""] + [f"- `{k}`" for k in missing]
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")

    print(f"\nvoci: {len(rows)}  con differenze: {len(bad)}  assenti dal bib: {len(missing)}")
    print(f"scritto {os.path.relpath(OUT, ROOT)}")
    return 1 if bad or missing else 0


if __name__ == "__main__":
    sys.exit(main())

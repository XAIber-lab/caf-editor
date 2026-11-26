#!/usr/bin/env python3
"""Analisi del testo libero della crowd: dove la tassonomia non e' bastata.

Tre ingressi, tutti dall'export admin (`risultati_crowd/<cartella>/`):
  export.csv        un commento facoltativo per giudizio (`responses.comment`)
  occurrences.csv   il testo di chi ha scelto un sottotipo "Other"
  demographics.csv  il commento finale per rater

Due uscite in --out:
  pattern.csv       quanti testi contengono ciascun pattern dichiarato in PATTERN
  other.csv         ogni testo "Other" con la sua destinazione secondo DESTINO

I conteggi di `pattern.csv` sono LIMITI INFERIORI, non stime: cercano stringhe in
italiano e inglese e perdono le parafrasi. Le regex stanno qui sopra perche' un
revisore possa rifarle. `other.csv` e' una codifica a un codificatore sola, fatta
leggendo i 39 testi: DESTINO porta la decisione per sottotipo piu' il motivo, e si
corregge modificando questo file.
"""
import argparse
import csv
import os
import re

import pandas as pd

# Pattern cercati nel testo libero. Chiave: nome nel CSV. Valore: regex, IT + EN.
PATTERN = {
    "somma_percentuali_non_100": r"100\s?%|non fa 100|not (?:add|reach|make).{0,12}100|do(?:es)? not (?:add|make|reach)|sum",
    "valore_asse_duplicato": r"duplicat|two (?:consecutive )?\"?\d|due volte|ripetut|two times|30, 30|20, 15, 20|2, 2",
    "rimosso_piu_del_richiesto": r"rimoss[oi] (?:di )?pi[uu]|pi[uu] (?:punti|element|barre)|more than (?:the|a) (?:single|one)|removed more|deleted more|due element|molti punti|less dense|meno dens|punti (?:sono )?di meno|points (?:seem|are) less|less, not more|tolti",
    "ridisegno_da_zero": r"ricreat|recreated|from scratch|redrew|redrawn|nuove linee|new lines|non partivano|tutto linee|generazione ha creato|ha deciso di",
    "dubbio_sul_prompt": r"errore nel prompt|erorr of the prompt|error in the prompt|fewer than|meno di 5|if the chart has|forse errore|was it an error|maybe it is an er",
    "sconto_esplicito_del_difetto": r"\bbut ok\b|\bma ok\b|but i think it s ok|but indeed|overall ok|overall makes sense|almost (?:perfect|good)|quasi (?:perfetto|bene|perfetta)|not significant|but the request|as usual|il solito|come sempre|finally intact|ma va bene",
    "scala_piu_fine": r"3\.5|3,5|se si potesse mettere",
    "contrasto_perso": r"white|bianc",
    "stile_del_segno": r"gradient|outline|strozzat|rombo|ovale|schiacciat",
    "legenda_incoerente_coi_dati": r"legend.{0,40}(?:invent|wrong|no sense|non riflette|useless|does not appear|makes no sense)|legenda.{0,40}(?:invent|sbagliat|non riflette|strange)|two blu|due blu",
}

# Codifica dei 39 testi "Other", letti uno per uno il 26 novembre 2026.
# buco      = nessun sottotipo della tassonomia copre il difetto
# collocato = un sottotipo esisteva, il rater ha scelto Other
# non_difetto = cambiamento licenziato dalla richiesta, oppure difetto dello stimolo
DESTINO = {
    "NOACT_OTHER": ("misto", "re-sintesi e operazione invertita sono buchi; "
                             "'ha cambiato altro' e' NOACT_IGN piu' il sottotipo "
                             "dell'oggetto; il numero sbagliato nel prompt non e' "
                             "un difetto del modello"),
    "OVERGEN_OTHER": ("buco", "OVERGEN_TME parla solo di elementi aggiunti: "
                              "cancellare piu' del richiesto e l'esecuzione "
                              "parziale non hanno sottotipo"),
    "COLOR_OTHER": ("misto", "la deriva di tonalita' non richiesta e' COLOR_WHP; "
                             "gradiente al posto del pieno e contrasto perso col "
                             "testo non hanno sottotipo"),
    "LGND_OTHER": ("collocato", "LGND_ALT copre 'cambiata e non corrisponde piu''; "
                                "geometria della legenda (tagliata, sovradimensionata) "
                                "finisce in LAYOUT e i rater non ci arrivano"),
    "TEXT_OTHER": ("misto", "il testo assente e' TEXT_MIS; il testo che esce dal "
                            "suo contenitore non ha sottotipo"),
    "LAYOUT_OTHER": ("non_difetto", "entrambi i testi dicono che il cambiamento era "
                                    "necessario alla richiesta: manca l'opzione "
                                    "'cambiato ma lecito', non una categoria"),
    "UNREQ_OTHER": ("collocato", "la forma del segno e' LAYOUT_SCH: i rater "
                                 "classificano per intenzione, non per oggetto"),
}


def leggi(cartella):
    exp = pd.read_csv(os.path.join(cartella, "export.csv"))
    occ = pd.read_csv(os.path.join(cartella, "occurrences.csv"))
    dem_path = os.path.join(cartella, "demographics.csv")
    dem = pd.read_csv(dem_path) if os.path.exists(dem_path) else pd.DataFrame()
    for d, c in ((exp, "comment"), (occ, "other_text")):
        d[c] = d[c].fillna("").astype(str).str.strip()
    if "final_comment" in dem:
        dem["final_comment"] = dem["final_comment"].fillna("").astype(str).str.strip()
    return exp, occ, dem


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crowd", required=True, help="cartella dell'export admin")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    exp, occ, dem = leggi(a.crowd)

    com = exp[exp["comment"] != ""]
    oth = occ[occ["other_text"] != ""]
    fin = dem[dem["final_comment"] != ""] if "final_comment" in dem else pd.DataFrame()

    testi = [(f"{r['category']}/{r['chart_type']}/{r['method']}", "commento", r["comment"])
             for _, r in com.iterrows()]
    testi += [(f"{r['family']} {r['category']}/{r['chart_type']}", "other", r["other_text"])
              for _, r in oth.iterrows()]

    print(f"commenti per giudizio: {len(com)} su {len(exp)} "
          f"({100 * len(com) / len(exp):.1f}%), da {com['token'].nunique()} rater su "
          f"{exp['token'].nunique()}")
    print(f"parole nei commenti: {int(com['comment'].str.split().str.len().sum())}")
    print(f"testi 'Other': {len(oth)} su {len(occ)} occorrenze "
          f"({100 * len(oth) / len(occ):.1f}%)")
    print(f"commenti finali: {len(fin)}")
    print(f"testi esaminati in tutto: {len(testi)}")
    print()

    righe = []
    for nome, pat in PATTERN.items():
        rx = re.compile(pat, re.I)
        hit = [t for t in testi if rx.search(t[2])]
        righe.append({"pattern": nome, "testi": len(hit),
                      "su_testi_esaminati": len(testi), "regex": pat})
        print(f"{nome:34s} {len(hit):3d} / {len(testi)}")
    pd.DataFrame(righe).to_csv(os.path.join(a.out, "pattern.csv"),
                               index=False, quoting=csv.QUOTE_ALL)

    oth = oth.copy()
    oth["destino"] = oth["subtype"].map(lambda s: DESTINO.get(s, ("?", ""))[0])
    oth["motivo"] = oth["subtype"].map(lambda s: DESTINO.get(s, ("?", ""))[1])
    cols = ["family", "subtype", "category", "chart_type", "method", "grain",
            "destino", "motivo", "other_text"]
    oth[cols].to_csv(os.path.join(a.out, "other.csv"), index=False,
                     quoting=csv.QUOTE_ALL)
    print()
    print("destinazione dei testi 'Other', per sottotipo:")
    print(oth.groupby(["subtype", "destino"]).size().to_string())
    print()
    print(f"uscite in {a.out}")


if __name__ == "__main__":
    main()

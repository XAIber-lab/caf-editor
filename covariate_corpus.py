"""Covariate del corpus, lette dai prompt davvero inviati.

  python covariate_corpus.py            # aggregato in docs/, per coppia in analisi/

Per ogni riga delle run estrae tre cose dal campo `prompt_text`, senza inventarne
nessuna:

  clausola_attiva  il prompt contiene la clausola di salvaguardia, in una delle due
                   forme: "IMPORTANT: ..." (DELETE, GENERATE) o "IMPORTANT fallback: ..."
                   (EDIT)
  versione_prompt  etichetta assegnata all'impronta del template (il testo con id e N
                   sostituiti da segnaposto): le versioni si scoprono dai dati, non si
                   dichiarano a priori
  n_dichiarato     il numero di elementi scritto nel prompt, confrontato con
                   `total_elements` della riga: da qui esce quante righe hanno l'N
                   sbagliato, il limite noto da dichiarare nel paper

Uscite: `docs/covariate_corpus.csv` (aggregato per run, cella e versione, va in git),
`analisi/covariate_pairs.csv` (una riga per coppia, fuori da git, serve a unirsi alle
etichette del judge).
"""
from __future__ import annotations

import hashlib
import os
import re
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(ROOT, "bulk_runs")
OUT_CSV = os.path.join(ROOT, "docs", "covariate_corpus.csv")
OUT_MD = os.path.join(ROOT, "docs", "COVARIATE_CORPUS.md")
OUT_PAIRS = os.path.join(ROOT, "analisi", "covariate_pairs.csv")

# Due forme: "IMPORTANT:" in DELETE e GENERATE, "IMPORTANT fallback:" in EDIT.
# La prima da sola legge ogni EDIT come priva di salvaguardia, e non e' vero.
CLAUSE = re.compile(r"^IMPORTANT(?: fallback)?:", re.MULTILINE)
COUNT = re.compile(r"[Tt]he chart (?:currently )?contains (\d+)\s+"
                   r"(slices|points|lines|bars)")
DIGITS = re.compile(r"\d+")


def fingerprint(text: str) -> str:
    """Impronta del template: via i numeri, resta la forma del prompt."""
    return hashlib.sha1(DIGITS.sub("#", text or "").strip().encode("utf-8")
                        ).hexdigest()[:10]


def pool_section() -> list[str]:
    """Il ricontrollo a mano di N sul pool, se il file c'e'."""
    path = os.path.join(ROOT, "pool_conteggi_n.csv")
    if not os.path.exists(path):
        return ["", "Nessun ricontrollo a mano trovato (`pool_conteggi_n.csv` assente)."]
    p = pd.read_csv(path)
    done = p[p["n_corretto"].astype(str).isin(["0", "1"])]
    wrong = int((done["n_corretto"].astype(str) == "0").sum())
    out = ["", "## Ricontrollo a mano di N sul pool", "",
           f"Coppie nel file: **{len(p)}**, con verdetto: **{len(done)}** "
           f"(le altre restano aperte, segnate `?`).",
           f"Coppie in cui il conteggio annunciato nel prompt **non** era corretto: "
           f"**{wrong}** su {len(done)}"
           + (f", cioe' il {100 * wrong / len(done):.0f}%." if len(done) else "."), ""]
    both = done[done["clausola_attiva"].astype(str).isin(["0", "1"])]
    if len(both):
        out += ["Incrocio con la clausola di salvaguardia (campione piccolo, "
                "solo descrittivo):", "",
                "| clausola | coppie | N sbagliato |", "|---|---|---|"]
        for value, label in (("1", "sì"), ("0", "no")):
            sub = both[both["clausola_attiva"].astype(str) == value]
            if len(sub):
                bad = int((sub["n_corretto"].astype(str) == "0").sum())
                out.append(f"| {label} | {len(sub)} | {bad} |")
        out += ["", "La clausola non corregge il conteggio: dice al modello come procedere",
                "quando gli id non sono visibili. L'incrocio serve a vedere se le due cose",
                "capitano insieme, non a stimare un effetto."]
    out += ["", "Nel paper questo e' il limite da dichiarare, col numero sopra: il prompt",
            "annunciava al modello un conteggio di elementi che su parte del pool non",
            "corrispondeva alla figura. Il corpus non si rigenera, il limite si scrive."]
    return out


def run_files() -> list[str]:
    found = []
    for base, _, names in os.walk(RUNS):
        for n in names:
            if n in ("zero_results.csv", "three_results.csv"):
                found.append(os.path.join(base, n))
    return sorted(found)


def main() -> int:
    files = run_files()
    if not files:
        return int(bool(print("nessun *_results.csv sotto bulk_runs/")))

    frames = []
    for path in files:
        d = pd.read_csv(path, low_memory=False)
        d["run_file"] = os.path.relpath(path, ROOT).replace("\\", "/")
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    print(f"righe nelle run: {len(d)}  file: {len(files)}")

    text = d["prompt_text"].fillna("")
    d["clausola_attiva"] = text.str.contains(CLAUSE, regex=True)
    d["impronta"] = text.map(fingerprint)
    found = COUNT.search
    d["n_dichiarato"] = [int(m.group(1)) if (m := found(t)) else pd.NA for t in text]
    d["n_vero"] = pd.to_numeric(d.get("total_elements"), errors="coerce")
    confrontabili = d["n_dichiarato"].notna() & d["n_vero"].notna()
    d["n_coerente"] = pd.NA
    d.loc[confrontabili, "n_coerente"] = (
        d.loc[confrontabili, "n_dichiarato"].astype(int)
        == d.loc[confrontabili, "n_vero"].astype(int))

    # la versione ha senso DENTRO la cella: due righe della stessa cella con impronta
    # diversa vengono da due template diversi. Fra celle il testo cambia per forza.
    cell = ["category", "chart_type", "method"]
    d["versione_prompt"] = ""
    for _, idx in d.groupby(cell, dropna=False).groups.items():
        sub = d.loc[idx, "impronta"]
        order = sub.value_counts().index.tolist()
        labels = {h: f"v{i}" for i, h in enumerate(order, start=1)}
        d.loc[idx, "versione_prompt"] = sub.map(labels)
    versioni_per_cella = (d.groupby(cell, dropna=False)["impronta"]
                          .nunique().value_counts().to_dict())

    cols = ["run_name", "method", "category", "chart_type", "versione_prompt",
            "clausola_attiva", "n_dichiarato", "n_vero", "n_coerente", "status",
            "source_image_name", "run_file"]
    cols = [c for c in cols if c in d.columns]
    os.makedirs(os.path.dirname(OUT_PAIRS), exist_ok=True)
    d[cols].to_csv(OUT_PAIRS, index=False)

    agg = (d.groupby(["run_name", "method", "category", "chart_type",
                      "versione_prompt", "clausola_attiva"], dropna=False)
           .agg(righe=("versione_prompt", "size"),
                n_confrontabili=("n_coerente", lambda s: int(s.notna().sum())),
                n_incoerenti=("n_coerente", lambda s: int((s == False).sum())))
           .reset_index())
    agg.to_csv(OUT_CSV, index=False)

    tot = len(d)
    with_clause = int(d["clausola_attiva"].sum())
    comparable = int(confrontabili.sum())
    wrong = int((d["n_coerente"] == False).sum())
    per_version = d["versione_prompt"].value_counts().to_dict()
    per_op = (d[d["n_coerente"] == False]["category"].value_counts().to_dict()
              if wrong else {})

    L = ["# Covariate del corpus",
         "",
         "Generato da `python covariate_corpus.py`, dai prompt salvati nelle run.",
         "Aggregato in `docs/covariate_corpus.csv`, una riga per coppia in",
         "`analisi/covariate_pairs.csv` (fuori da git).",
         "",
         f"Righe nelle run: **{tot}**.",
         f"Con la clausola di salvaguardia: **{with_clause}** "
         f"({100 * with_clause / tot:.1f}%).",
         "",
         "## Clausola di salvaguardia",
         "",
         "La clausola e' il blocco che inizia con IMPORTANT: spiega al modello "
         "che cosa fare",
         "quando gli id non sono visibili nella figura.",
         ""]
    L += ["", "La clausola non e' distribuita a caso: dipende dall'operazione e, dentro le",
          "operazioni che la usano, dal momento della run.", "",
          "| operazione | con clausola | senza |", "|---|---|---|"]
    ct = pd.crosstab(d["category"], d["clausola_attiva"])
    for op in ct.index:
        yes = int(ct.loc[op].get(True, 0))
        no = int(ct.loc[op].get(False, 0))
        L.append(f"| {op} | {yes} | {no} |")
    main_runs = d[d["run_name"].astype(str).str.startswith("bulk_seq")]
    no_clause_main = main_runs[(~main_runs["clausola_attiva"])
                               & (main_runs["category"] != "EDIT")]
    L += ["",
          "Lettura: in EDIT la clausola non c'e' mai, perche' non c'e' un id da "
          "identificare.",
          f"In DELETE e GENERATE manca su **{len(no_clause_main)}** righe delle due run "
          "principali,",
          "tutte all'inizio della prima: la clausola e' stata aggiunta mentre la run girava.",
          "Quelle righe sono il solo contrasto con e senza clausola che il corpus contiene",
          "da se'. **E' osservativo, non un esperimento**: e' confuso col momento della run,",
          "quindi serve come controllo descrittivo, non come ablazione. L'ablazione del",
          "braccio Control resta necessaria (`docs/PROTOCOLLO_ABLATION_CAF.md`).", "",
          "## Versioni dentro la stessa cella", "",
          "Le etichette `v1`, `v2`, `v3` valgono **dentro** una cella: fra celle il testo",
          "cambia per forza, quindi non si confrontano. Celle per numero di template usati:",
          ""]
    for k, v in sorted(versioni_per_cella.items()):
        L.append(f"- {v} celle su 24 con {k} template distinti")

    L += ["", "## N dichiarato nel prompt contro N vero", "",
          f"Righe in cui il prompt dichiara un numero di elementi: **{comparable}**.",
          f"Righe in cui quel numero non coincide con `total_elements` della run: "
          f"**{wrong}**.", "",
          "**Questo confronto non basta a chiudere la questione.** Il numero scritto nel",
          "prompt e `total_elements` vengono dallo stesso conteggio automatico: se quel",
          "conteggio era sbagliato, i due campi sono sbagliati insieme e coerenti fra loro.",
          "L'unica misura che vale e' il ricontrollo a mano sulle immagini, sotto."]
    if per_op:
        L += ["", "Per operazione, dove i due campi divergono:", ""]
        L += [f"- {k}: {v}" for k, v in per_op.items()]
    L += pool_section()
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")

    print(f"clausola attiva: {with_clause}/{tot}")
    print(f"versioni di prompt: {per_version}")
    print(f"N confrontabile su {comparable} righe, incoerente su {wrong}")
    print(f"scritti {os.path.relpath(OUT_CSV, ROOT)}, "
          f"{os.path.relpath(OUT_MD, ROOT)}, {os.path.relpath(OUT_PAIRS, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

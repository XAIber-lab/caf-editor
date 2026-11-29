#!/usr/bin/env python3
"""Analisi dello studio utente della piattaforma: log della GUI piu' risposte del form.

    python studio_gui_summary.py --logs gui_worktree/data/projects --form risposte.csv
    python studio_gui_summary.py --selftest        # su dati finti, senza toccare niente

Disegno e misure: `docs/PROTOCOLLO_USER_STUDY.md` (sezione 7). Con quattro partecipanti
non si riportano medie ne' test: il risultato e' la **tabella per partecipante**, piu' il
conteggio appaiato "in K su N le iterazioni sono scese passando a CAF".

Da dove viene ogni numero:
  iterazioni, tempo, avvisi, fix, esito   dagli `events.jsonl` dei progetti
  SUS, previsione del Task 2, aderenza    dal CSV esportato dal form

L'unione fra le due fonti e' il codice partecipante: la GUI lo tiene in `state.json`
(campo `participant`), il form lo chiede come prima domanda.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import tempfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DEFAULT = os.path.join(ROOT, "analisi", "studio_gui")

SUS_ITEMS = [
    "I think that I would like to use this tool frequently.",
    "I found the tool unnecessarily complex.",
    "I thought the tool was easy to use.",
    "I think that I would need the support of a technical person to be able to use this tool.",
    "I found the various functions in this tool were well integrated.",
    "I thought there was too much inconsistency in this tool.",
    "I would imagine that most people would learn to use this tool very quickly.",
    "I found the tool very cumbersome to use.",
    "I felt very confident using the tool.",
    "I needed to learn a lot of things before I could get going with this tool.",
]
PREVISIONE = "Which of these three changes do you expect the model to do worst?"
CONCLUSIONE = "Now that you have tried, which change do you think the model does worst?"
RISPOSTA_ATTESA = "Removing an element"          # Bar-Delete 1,33/4, il risultato del corpus

CAMPI = ["partecipante", "condizione", "progetto", "richieste", "iterazioni_al_primo_si",
         "varianti", "fix", "revert", "minuti", "avvisi_alzati", "avvisi_seguiti",
         "accuracy_accettata"]


# ------------------------------------------------------------------ log ----
def leggi_eventi(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for riga in fh:
            riga = riga.strip()
            if riga:
                try:
                    out.append(json.loads(riga))
                except json.JSONDecodeError:
                    pass
    return out


def avoid_lint(richiesta):
    """Regole Avoid che scattano su una richiesta, dal motore unico. Se il motore non
    c'e' (analisi su un'altra macchina), si torna a quello che il log aveva gia'."""
    try:
        from caf_engine import avoid
        return {w["rule"] for w in avoid.lint(richiesta or "")}
    except Exception:                               # noqa: BLE001
        return None


# Eventi che non sono gesti della persona: il progetto si prepara ore prima della sessione.
# Eventi che non sono gesti del partecipante: la preparazione dello studio e
# l'esportazione dei log, che l'autore scarica a seduta chiusa. Tenendo dentro
# l'export, la sessione baseline di P02 risultava di 131,8 minuti invece di 5,1.
PREPARAZIONE = {"project_created", "parsed", "study_prepared", "export"}


def misure_progetto(eventi):
    """Le misure del protocollo, sezione 7, da un solo events.jsonl."""
    richieste = [e for e in eventi if e.get("type") == "generate"]
    accetta = [e for e in eventi if e.get("type") == "accept"]
    m = {
        "richieste": len(richieste),
        "varianti": sum(len(e.get("vids") or []) for e in eventi
                        if e.get("type") == "generated"),
        "fix": sum(1 for e in eventi if e.get("type") == "fix"),
        "revert": sum(1 for e in eventi if e.get("type") == "revert"),
        "minuti": 0.0,
        "iterazioni_al_primo_si": "",
        "avvisi_alzati": 0,
        "avvisi_seguiti": 0,
        "accuracy_accettata": "",
    }
    # Dal primo gesto della persona all'ultimo. Contando dalla creazione del progetto,
    # la sessione di P01 risultava di 308 minuti invece dei 55 che e' durata; contando
    # l'export, la baseline di P02 ne risultava 131,8 invece di 5,1.
    tempi = [e["t"] for e in eventi
             if isinstance(e.get("t"), (int, float)) and e.get("type") not in PREPARAZIONE]
    if tempi:
        m["minuti"] = round((max(tempi) - min(tempi)) / 60.0, 1)
    if accetta:
        primo = accetta[0]["t"]
        m["iterazioni_al_primo_si"] = sum(1 for e in richieste if e["t"] <= primo)
        vid = accetta[0].get("vid")
        for e in eventi:
            if e.get("type") == "checked" and e.get("vid") == vid:
                m["accuracy_accettata"] = e.get("accuracy", "")

    # avvisi: alzati mentre si scrive, seguiti se spariscono dalla richiesta spedita
    alzati = set()
    for e in eventi:
        if e.get("type") == "lint":
            alzati |= set(e.get("warnings") or [])
    rimasti = set()
    for e in richieste:
        attuali = avoid_lint(e.get("request"))
        rimasti |= (attuali if attuali is not None else set())
    m["avvisi_alzati"] = len(alzati)
    m["avvisi_seguiti"] = len(alzati - rimasti)
    return m


def raccogli_log(cartella):
    """Una riga per progetto: partecipante, condizione, misure."""
    righe = []
    if not os.path.isdir(cartella):
        return righe
    for nome in sorted(os.listdir(cartella)):
        d = os.path.join(cartella, nome)
        sp, ep = os.path.join(d, "state.json"), os.path.join(d, "events.jsonl")
        if not (os.path.exists(sp) and os.path.exists(ep)):
            continue
        st = json.load(open(sp, encoding="utf-8"))
        riga = {"partecipante": (st.get("participant") or "").strip() or "(senza codice)",
                "condizione": st.get("condition", ""), "progetto": nome}
        riga.update(misure_progetto(leggi_eventi(ep)))
        righe.append(riga)
    return righe


# ----------------------------------------------------------------- form ----
def colonna(intestazioni, testo):
    """Colonne per nome, con il titolo contenuto: regge i prefissi di sessione."""
    t = testo.lower().strip()
    return [h for h in intestazioni if t in (h or "").lower()]


def sus_partecipante(riga, intestazioni):
    """SUS standard: dispari (voto - 1), pari (5 - voto), somma per 2,5. None se incompleto."""
    voti = []
    for n, item in enumerate(SUS_ITEMS):
        cols = colonna(intestazioni, item)
        if not cols:
            return None
        try:
            v = int(float(riga.get(cols[0], "")))
        except (TypeError, ValueError):
            return None
        voti.append(v - 1 if n % 2 == 0 else 5 - v)
    return round(sum(voti) * 2.5, 1)


def leggi_form(path):
    if not path or not os.path.exists(path):
        return [], []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        r = csv.DictReader(fh)
        return list(r), (r.fieldnames or [])


def leggi_moduli(paths):
    """Piu' esportazioni insieme: lo strumento e' cambiato dopo il primo partecipante.

    Ogni riga porta il file da cui viene (`_modulo`), le intestazioni sono l'unione
    nell'ordine in cui compaiono. Le domande che le due versioni hanno in comune
    hanno lo stesso titolo, quindi si leggono con la stessa chiave.
    """
    righe, intestazioni = [], []
    for path in paths or []:
        rows, heads = leggi_form(path)
        for r in rows:
            r["_modulo"] = os.path.basename(path)
        righe += rows
        for h in heads:
            if h not in intestazioni:
                intestazioni.append(h)
    return righe, intestazioni


def codice_di(riga, intestazioni):
    for chiave in ("participant code", "codice partecipante", "your code"):
        cols = colonna(intestazioni, chiave)
        if cols:
            return (riga.get(cols[0]) or "").strip()
    return ""


# --------------------------------------------------------------- uscite ----
def scrivi_csv(path, campi, righe):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campi)
        w.writeheader()
        for r in righe:
            w.writerow({k: r.get(k, "") for k in campi})


def per_condizione(righe):
    """participant -> condition -> row. A session prepared again leaves an unused project
    with zero requests next to the real one: the row with more requests wins, otherwise
    the last project read would silently replace the session that ran."""
    per = defaultdict(dict)
    for r in righe:
        p, c = r["partecipante"], r["condizione"]
        prima = per[p].get(c)
        if prima is None or int(r.get("richieste") or 0) > int(prima.get("richieste") or 0):
            per[p][c] = r
    return per


def tabella_tex(righe, sus, path):
    """Una riga per partecipante, le due condizioni accostate. Nessuna media."""
    per = per_condizione(righe)
    # A participant enters the table once both sessions have run. Projects prepared for a
    # session that has not happened carry zero requests, and an empty row in the paper
    # would read as a result.
    per = {p: c for p, c in per.items()
           if len(c) == 2 and all(int(r.get("richieste") or 0) > 0 for r in c.values())}
    out = [r"% generato da studio_gui_summary.py, non modificare a mano",
           r"\begin{table}[tb]", r"\centering",
           r"\caption{One row per participant, each value given as baseline then CAF. "
           r"Each participant is their own control, and with this many participants we "
           r"report every row and no average. Accepted accuracy is the platform's own "
           r"estimate, on the 1 to 4 rubric, for the variant the participant accepted, "
           r"shown to the participant only in the CAF condition, and warn.\ is the "
           r"Avoid warnings followed over those raised. Three of the six tasks exist only "
           r"where the controls are visible, so the arms are compared on the accepted "
           r"outcome.}",
           r"\label{tab:study}",
           r"\footnotesize",
           # 29 nov: minutes dropped at the author's request. The sessions were interrupted
           # by external events, so wall-clock time does not measure the work.
           r"\begin{tabular}{lccrr}", r"\toprule",
           r"participant & accepted acc. & iterations & warn. & SUS \\",
           r"\midrule"]
    for p in sorted(per):
        b, c = per[p].get("baseline", {}), per[p].get("caf", {})

        def coppia(chiave):
            return (f'{b.get(chiave, "")} $\\to$ {c.get(chiave, "")}')

        out.append(" & ".join([
            p.replace("_", r"\_"),
            coppia("accuracy_accettata"),
            coppia("iterazioni_al_primo_si"),
            f'{c.get("avvisi_seguiti", 0)}/{c.get("avvisi_alzati", 0)}',
            str(sus.get(p, ""))]) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(out))


def conteggi(righe, form, intestazioni):
    """Le frasi che il paper puo' scrivere a questo N: conteggi, non medie."""
    per = per_condizione(righe)
    appaiati = [(p, d["baseline"], d["caf"]) for p, d in per.items()
                if "baseline" in d and "caf" in d]
    giu = [p for p, b, c in appaiati
           if isinstance(b.get("iterazioni_al_primo_si"), int)
           and isinstance(c.get("iterazioni_al_primo_si"), int)
           and c["iterazioni_al_primo_si"] < b["iterazioni_al_primo_si"]]
    frasi = []
    if appaiati:
        frasi.append(f"in {len(giu)} partecipanti su {len(appaiati)} le iterazioni sono "
                     f"scese passando a CAF")
    prev = colonna(intestazioni, PREVISIONE)
    conc = colonna(intestazioni, CONCLUSIONE)
    if form and prev and conc:
        sbagliate = sum(1 for r in form
                        if (r.get(prev[0]) or "").strip() != RISPOSTA_ATTESA)
        frasi.append(f"{sbagliate} su {len(form)} prevedevano male l'operazione piu' "
                     f"difficile (attesa: {RISPOSTA_ATTESA})")
        cambiati = sum(1 for r in form
                       if (r.get(prev[0]) or "").strip() != (r.get(conc[0]) or "").strip())
        frasi.append(f"{cambiati} su {len(form)} hanno cambiato idea dopo averlo provato")
    return frasi


# -------------------------------------------------------------- selftest ----
def selftest():
    """Verifica le misure su un progetto finto: nessun file del progetto toccato."""
    import time
    base = tempfile.mkdtemp(prefix="studio_gui_")
    d = os.path.join(base, "p1")
    os.makedirs(d)
    json.dump({"participant": "P1", "condition": "caf"},
              open(os.path.join(d, "state.json"), "w", encoding="utf-8"))
    t = time.time()
    eventi = [
        {"t": t, "type": "parsed", "n_elements": 4},
        {"t": t + 10, "type": "lint", "request": "make it pop", "warnings": ["AVA-001"]},
        {"t": t + 30, "type": "generate", "request": "set bar 2 to #1f77b4", "prompt": "x"},
        {"t": t + 40, "type": "generated", "vids": ["v1", "v2"]},
        {"t": t + 50, "type": "checked", "vid": "v1", "accuracy": 3},
        {"t": t + 60, "type": "fix", "vid": "v1", "rule": "CBE-002"},
        {"t": t + 90, "type": "generate", "request": "set bar 2 to #1f77b4", "prompt": "x"},
        {"t": t + 120, "type": "accept", "vid": "v1", "kind": "fix"},
    ]
    with open(os.path.join(d, "events.jsonl"), "w", encoding="utf-8") as fh:
        for e in eventi:
            fh.write(json.dumps(e) + "\n")

    righe = raccogli_log(base)
    assert len(righe) == 1, righe
    r = righe[0]
    prove = [
        ("partecipante", r["partecipante"] == "P1"),
        ("condizione", r["condizione"] == "caf"),
        ("richieste", r["richieste"] == 2),
        ("varianti", r["varianti"] == 2),
        ("fix", r["fix"] == 1),
        ("iterazioni al primo si", r["iterazioni_al_primo_si"] == 2),
        ("accuracy accettata", r["accuracy_accettata"] == 3),
        ("minuti", r["minuti"] == 1.8),   # dal lint all'accept, non dal parsed
        ("avviso alzato", r["avvisi_alzati"] == 1),
        ("avviso seguito", r["avvisi_seguiti"] == 1),
    ]
    # SUS: tutte 5 sui dispari e 1 sui pari = 100
    intest = ["Your participant code"] + SUS_ITEMS
    riga = {"Your participant code": "P1"}
    for n, item in enumerate(SUS_ITEMS):
        riga[item] = "5" if n % 2 == 0 else "1"
    prove.append(("SUS pieno = 100", sus_partecipante(riga, intest) == 100.0))
    riga2 = dict(riga)
    riga2[SUS_ITEMS[0]] = ""
    prove.append(("SUS incompleto = None", sus_partecipante(riga2, intest) is None))

    ko = [n for n, ok in prove if not ok]
    for n, ok in prove:
        print(f"  {'ok  ' if ok else 'NO  '}{n}")
    print(f"{len(prove) - len(ko)}/{len(prove)} controlli passati")
    return 1 if ko else 0


# ------------------------------------------------------------------ main ----
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default=os.path.join(ROOT, "gui_worktree", "data", "projects"))
    ap.add_argument("--form", default=[], action="append",
                    help="esportazione del modulo; ripetibile, una per versione dello "
                         "strumento (la v1 di P01 e la v2 dal 24 nov)")
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()

    # Il .tex del paper si scrive solo dai log veri e con le risposte del form: un dry
    # run o una prova in mock non devono lasciare numeri finti in paper/.
    reale = os.path.abspath(a.logs).startswith(os.path.abspath(ROOT)) and bool(a.form)
    righe = raccogli_log(a.logs)
    form, intestazioni = leggi_moduli(a.form)
    if not righe:
        print(f"nessun progetto in {a.logs}: lo studio non ha ancora prodotto log.")
        if not form:
            return 0

    sus = {}
    for r in form:
        c = codice_di(r, intestazioni)
        v = sus_partecipante(r, intestazioni)
        if c and v is not None:
            sus[c] = v

    os.makedirs(a.out, exist_ok=True)
    scrivi_csv(os.path.join(a.out, "per_partecipante.csv"), CAMPI, righe)
    modulo = {}
    for r in form:
        c = codice_di(r, intestazioni)
        if c:
            modulo[c] = r.get("_modulo", "")
    scrivi_csv(os.path.join(a.out, "sus.csv"), ["partecipante", "sus", "modulo"],
               [{"partecipante": k, "sus": v, "modulo": modulo.get(k, "")}
                for k, v in sorted(sus.items())])
    tex = os.path.join(ROOT, "paper", "tables", "table_studio.tex")
    if reale:
        tabella_tex(righe, sus, tex)
    else:
        tabella_tex(righe, sus, os.path.join(a.out, "table_studio.tex"))

    if not reale:
        print("prova o dry run: la tabella del paper NON e' stata toccata, "
              "il .tex sta in --out")
    print(f"progetti: {len(righe)}  partecipanti nei log: "
          f"{len({r['partecipante'] for r in righe})}  risposte al form: {len(form)}")
    if len(a.form) > 1:
        conta = Counter(r.get("_modulo", "") for r in form)
        print("  moduli: " + ", ".join(f"{k} {v}" for k, v in sorted(conta.items())))
    for f in conteggi(righe, form, intestazioni):
        print("  " + f)
    if sus:
        v = sorted(sus.values())
        print(f"  SUS per partecipante: {v} (intervallo {v[0]}-{v[-1]}, "
              f"mediana non riportata: sotto dieci persone il SUS e' indicativo)")
        if len(v) >= 10:
            print(f"  (con {len(v)} partecipanti la mediana tornerebbe riportabile: "
                  f"{statistics.median(v)})")
    print(f"\nscritti in {os.path.relpath(a.out, ROOT)}"
          + (" e in paper/tables/table_studio.tex" if reale else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

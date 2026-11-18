#!/usr/bin/env python3
"""Dimensionamento dell'esperimento dei rater: coppie, giudizi, utenti, tempo.

Risponde a tre domande legate fra loro:
  1. su QUANTE coppie servono giudizi umani perché la validazione del judge
     regga in un paper (vincolo: la famiglia di errore più rara);
  2. QUANTI giudizi per coppia (vincolo: affidabilità del consenso umano);
  3. QUANTI rater servono, dato quanto dura una sessione (vincolo: fatica).

Niente numeri a naso: le prevalenze vengono dai dati che abbiamo già
(codifica manuale di Emilio + le due run congelate del judge sul gold), la
precisione su kappa da una simulazione Monte Carlo, il carico dei rater da un
modello di abbandono con due parametri da misurare nella dry run.

Uso (dalla root del repo):
    python crowd_sizing.py                 # stampa le tabelle
    python crowd_sizing.py --write         # riscrive docs/DIMENSIONAMENTO_CROWD.md
    python crowd_sizing.py --decision      # riscrive docs/DECISIONE_CROWD.md
"""
import argparse
import collections
import csv
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_MD = os.path.join(ROOT, "docs", "DIMENSIONAMENTO_CROWD.md")
OUT_DECISION = os.path.join(ROOT, "docs", "DECISIONE_CROWD.md")

EMILIO_CSV = os.path.join(ROOT, "fewshot_pack", "errors_matrix.csv")
JUDGE_RUNS = {"judge three-shot": os.path.join(ROOT, "gold_eval", "eval_report.csv"),
              "judge zero-shot": os.path.join(ROOT, "gold_eval_nofewshot",
                                              "eval_report.csv")}
# Radici v1 -> radici v2 (sync 28/09). Vedi crowd_app/taxonomy.py.
ROOTS = {"NOA": "NOACT", "OVE": "OVERGEN", "URE": "UNREQ", "INC": "COLOR",
         "LSE": "LAYOUT", "LEG": "LGND", "TEX": "TEXT", "QIS": "QUALITY"}
FAMILIES = list(ROOTS.values())

GOLD_N = 432                 # coppie del gold set (18 per cella, 24 celle)
CELLS = 24

# --- soglie dichiarate (sono scelte, non leggi di natura) -------------------
MIN_POS = 20                 # positivi per famiglia sotto cui kappa non regge
GOOD_POS = 30                # positivi per una stima comoda
MAX_HALFWIDTH = 0.15         # semiampiezza IC 95% su kappa che accettiamo

# --- ipotesi sul judge e sui rater, da confermare con la dry run ------------
JUDGE_SE = JUDGE_SP = 0.85   # sensibilità e specificità attese del judge
RATER_ACC = 0.80             # accuratezza del singolo rater vs verità latente

# --- modello di carico ------------------------------------------------------
FIXED_MIN = 3.0              # consenso + demographics + lettura istruzioni
DROP0 = 0.10                 # consente ma non arriva alla prima coppia
Q_PAIR = 0.98                # probabilità di passare alla coppia successiva
P_EXTRA = 0.35               # accetta un blocco opzionale
N_EXTRA, MAX_BLOCKS = 5, 3

RNG = np.random.default_rng(42)
B = 8000                     # ripetizioni Monte Carlo

# --- decisione coppie per utente / coppie per cella (DECISIONE_CROWD.md) ----
FACTORS = {"encoding": 4, "operazione": 3, "shot": 2}
K = 3                        # giudizi per coppia (pavimento, §4)
AGREE = 0.80                 # accordo judge-umani atteso: ipotesi per il margine
SESSION_CAP = 25.0           # tetto di sessione dichiarato, minuti (scelta)
U_FIXED = 40                 # utenti: 60 col prof il 6 ott 2026, 40 il 5 nov 2026
K_OPTIONS = (3, 5, 7, 9)     # giudizi per coppia sul tavolo (il prof: almeno 5)
P_RATER = 0.80               # accuratezza del singolo rater: ipotesi illustrativa


# ------------------------------------------------------------ prevalenze ---
def prevalence_emilio():
    """33 item del precedente Gemini, codificati a mano da Emilio: unica
    fonte con etichette UMANE, ma su un modello più debole del nostro."""
    rows = list(csv.DictReader(open(EMILIO_CSV, encoding="utf-8")))
    items = {r["image_id"] + "|" + r["operation"] for r in rows}
    hit = collections.defaultdict(set)
    for r in rows:
        if r["flag"].strip().lower() == "true":
            hit[ROOTS[r["family"]]].add(r["image_id"] + "|" + r["operation"])
    return {f: len(hit[f]) / len(items) for f in FAMILIES}, len(items)


def prevalence_judge(path):
    """Una run congelata del judge sulle 432 coppie gold: stessa popolazione
    del nostro esperimento, ma etichette di macchina non validate."""
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    hit = collections.Counter()
    for r in rows:
        for f in filter(None, r["families"].split("|")):
            hit[ROOTS.get(f, f)] += 1
    return {f: hit[f] / len(rows) for f in FAMILIES}, len(rows)


def planning_prevalence(human):
    """Valore di pianificazione: la codifica UMANA di Emilio.

    Perché non le run del judge, che pure stanno sulle 432 coppie giuste:
    sono le etichette che l'esperimento deve validare, quindi usarle per
    dimensionare l'esperimento è circolare; e le due configurazioni si
    contraddicono (QUALITY 26% contro 0,7%, NOACT 0,5% contro 5,3%), quindi
    non sono nemmeno una stima stabile. Restano in tabella come contesto.
    La sensibilità a questa scelta è nella colonna "prevalenza dimezzata"."""
    return dict(human)


# ----------------------------------------------------------------- kappa ---
def kappa_true(pi, se, sp):
    """Kappa di Cohen atteso fra judge e consenso umano, dati prevalenza,
    sensibilità e specificità del judge."""
    po = pi * se + (1 - pi) * sp
    pj = pi * se + (1 - pi) * (1 - sp)
    pe = pi * pj + (1 - pi) * (1 - pj)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def kappa_precision(n, pi, se=JUDGE_SE, sp=JUDGE_SP, b=B):
    """Monte Carlo: semiampiezza dell'IC 95% su kappa con n coppie, e quota di
    campioni in cui kappa è indefinito o degenere (succede con le famiglie
    rare: è il motivo per cui il numero di coppie lo detta la famiglia rara)."""
    truth = RNG.random((b, n)) < pi
    judge = np.where(truth, RNG.random((b, n)) < se, RNG.random((b, n)) >= sp)
    a = (truth & judge).sum(1)
    d = (~truth & ~judge).sum(1)
    t1, j1 = truth.sum(1), judge.sum(1)
    po = (a + d) / n
    pe = (t1 * j1 + (n - t1) * (n - j1)) / n ** 2
    ok = pe < 1
    k = np.full(b, np.nan)
    k[ok] = (po[ok] - pe[ok]) / (1 - pe[ok])
    good = k[~np.isnan(k)]
    if good.size < b * 0.5:
        return float("nan"), 1 - good.size / b
    lo, hi = np.percentile(good, [2.5, 97.5])
    return (hi - lo) / 2, 1 - good.size / b


def qwk_halfwidth(n, qwk=0.70):
    """Accuracy 1-4: approssimazione di Fisher per una misura di tipo
    correlazione. Serve solo come ordine di grandezza."""
    z = 1.96 / math.sqrt(max(n - 3, 1))
    zr = 0.5 * math.log((1 + qwk) / (1 - qwk))
    lo, hi = (math.tanh(zr - z), math.tanh(zr + z))
    return (hi - lo) / 2


# -------------------------------------------------- consenso e carico ------
def consensus_accuracy(k, acc=RATER_ACC):
    """Probabilità che la maggioranza di k rater indipendenti colga la
    risposta giusta, se il singolo rater la coglie con probabilità `acc`.
    Con k pari si conta il caso di parità come mezza vittoria."""
    tot = 0.0
    for w in range(k + 1):
        p = math.comb(k, w) * acc ** w * (1 - acc) ** (k - w)
        tot += p * (1.0 if w * 2 > k else 0.5 if w * 2 == k else 0.0)
    return tot


def yield_per_person(n_base, n_extra=N_EXTRA, max_blocks=MAX_BLOCKS,
                     d0=DROP0, q=Q_PAIR, p_extra=P_EXTRA):
    """Giudizi attesi da UNA persona reclutata: chi abbandona lascia comunque
    le coppie già fatte (sono salvate una per una), chi è motivato prende i
    blocchi opzionali. Restituisce (totale, solo blocco base)."""
    alive, total = 1 - d0, 0.0
    for _ in range(n_base):
        alive *= q
        total += alive
    base = total
    p = alive
    for _ in range(max_blocks - 1):
        p *= p_extra
        cur = p
        for _ in range(n_extra):
            cur *= q
            total += cur
    return total, base


def session_minutes(n_base, t_pair):
    return FIXED_MIN + n_base * t_pair


# ---------------------------------------------------------------- tabelle --
def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |",
           "|" + "|".join(["---"] * len(header)) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def pct(x):
    return f"{x * 100:.1f}%" if x < 0.1 else f"{x:.0%}"


def table_prevalence(sources, plan):
    rows = []
    for f in sorted(FAMILIES, key=lambda x: plan[x]):
        rows.append([f] + [pct(src[f]) for src in sources.values()]
                    + [f"**{pct(plan[f])}**",
                       math.ceil(MIN_POS / plan[f]) if plan[f] else "-",
                       math.ceil(MIN_POS / (plan[f] / 2)) if plan[f] else "-"])
    return md_table(["Famiglia"] + list(sources)
                    + ["pianificazione", f"coppie per {MIN_POS} positivi",
                       "se la prevalenza fosse la metà"], rows)


def table_positives(plan, ns):
    rows = []
    for f in sorted(FAMILIES, key=lambda x: plan[x]):
        cells = []
        for n in ns:
            pos = round(n * plan[f])
            mark = "ok" if pos >= GOOD_POS else ("limite" if pos >= MIN_POS else "no")
            cells.append(f"{pos} ({mark})")
        rows.append([f, pct(plan[f])] + cells)
    return md_table(["Famiglia", "prevalenza"] + [f"N={n}" for n in ns], rows)


def table_kappa(plan, ns):
    rows = []
    for f in sorted(FAMILIES, key=lambda x: plan[x]):
        cells = []
        for n in ns:
            hw, bad = kappa_precision(n, plan[f])
            cells.append("non stimabile" if math.isnan(hw)
                         else f"±{hw:.2f}" + (f" ({bad:.0%} nulli)" if bad > .02 else ""))
        rows.append([f, f"{kappa_true(plan[f], JUDGE_SE, JUDGE_SP):.2f}"] + cells)
    return md_table(["Famiglia", "kappa atteso"] + [f"N={n}" for n in ns], rows)


def table_k(ks):
    rows = [[k, f"{consensus_accuracy(k):.1%}",
             "sì" if k % 2 else "no (parità possibile)",
             "sì" if k >= 3 else "no"] for k in ks]
    return md_table(["giudizi per coppia", "consenso corretto",
                     "maggioranza senza parità", "tetto umano calcolabile"], rows)


def table_session(ns_base, ts):
    rows = []
    for n in ns_base:
        y, base = yield_per_person(n)
        rows.append([n, f"{session_minutes(n, ts[0]):.0f}-{session_minutes(n, ts[-1]):.0f} min",
                     f"{base:.1f}", f"{y:.1f}"])
    return md_table(["coppie nel blocco base", "durata annunciata (1,5-2,5 min/coppia)",
                     "giudizi attesi (solo base)", "giudizi attesi (con blocchi opzionali)"],
                    rows)


def table_scenarios(scenarios, n_base, t_pair):
    y, _ = yield_per_person(n_base)
    rows = []
    for name, n_pairs, k in scenarios:
        need = n_pairs * k
        raters = math.ceil(need / y)
        hours = raters * (FIXED_MIN + y * t_pair) / 60
        rows.append([name, n_pairs, k, need, raters, f"{hours:.0f} h"])
    return md_table(["scenario", "coppie", "giudizi/coppia", "giudizi totali",
                     f"rater (blocco da {n_base})", "ore-persona"], rows)


def table_inverse(pool, n_base, k, plan):
    y, _ = yield_per_person(n_base)
    rows = []
    for r in pool:
        j = r * y
        covered = min(int(j // k), GOLD_N)
        fams = sum(1 for f in FAMILIES if covered * plan[f] >= MIN_POS)
        rows.append([r, f"{j:.0f}", covered,
                     f"{covered / CELLS:.1f}", f"{fams}/8"])
    return md_table([f"rater reclutati (blocco da {n_base})", "giudizi attesi",
                     f"coppie coperte a {k} giudizi", "coppie per cella",
                     f"famiglie con >= {MIN_POS} positivi"], rows)


# ------------------------------------------------------------------ main ---
def build():
    emilio, n_emilio = prevalence_emilio()
    sources = {f"Emilio (umano, {n_emilio} item)": emilio}
    for name, path in JUDGE_RUNS.items():
        pv, n = prevalence_judge(path)
        sources[f"{name} ({n} coppie)"] = pv
    plan = planning_prevalence(emilio)

    rarest = min(FAMILIES, key=lambda f: plan[f])
    n_for_min = math.ceil(MIN_POS / plan[rarest])
    n_for_good = math.ceil(GOOD_POS / plan[rarest])
    ns = [144, 216, 288, 432]
    scenarios = [("A · gold intero", 432, 3), ("B · 12 per cella", 288, 3),
                 ("C · 9 per cella", 216, 3), ("D · 6 per cella", 144, 3),
                 ("C con 2 giudizi", 216, 2), ("C con 5 giudizi", 216, 5)]

    p = []
    w = p.append
    w("# Dimensionamento dell'esperimento dei rater\n")
    w("**Progetto AiAM** · Matteo Filosa · 28 settembre 2026\n")
    w("> **Numeri di lancio superati da `DECISIONE_CROWD.md`** (6-8 ottobre, "
      "rivisti il 5 novembre): "
      "40 utenti, 12 coppie a testa (blocco completo encoding × operazione), "
      "5 giudizi per coppia, pool di 96 coppie. Questo documento resta il "
      "ragionamento di partenza (prevalenze, kappa, modello di abbandono); "
      "dove parla di blocco base da 8 e di 3 giudizi per coppia vale la "
      "decisione.\n")
    w("Quante coppie far giudicare, da quante persone, per quanto tempo. "
      "Tutti i numeri sono rigenerabili con `python crowd_sizing.py`: le "
      "prevalenze vengono dai dati che abbiamo già, la precisione su kappa da "
      "una simulazione, il carico da un modello di abbandono con due parametri "
      "che la dry run deve misurare.\n")

    w("## In sintesi\n")
    w(f"- Il numero di coppie NON lo decide il gold set: lo decide la famiglia "
      f"di errore più rara. Con la prevalenza di pianificazione di **{rarest}** "
      f"({plan[rarest]:.0%}) servono **{n_for_min} coppie** per avere {MIN_POS} "
      f"casi positivi, **{n_for_good}** per averne {GOOD_POS}.")
    w("- Sotto i **3 giudizi per coppia** non esiste né una maggioranza né un "
      "tetto umano con cui confrontare il judge: 3 è un pavimento, non un "
      "obiettivo negoziabile.")
    w("- Il prodotto coppie × giudizi è il costo: è la sola leva vera. Meglio "
      "**poche coppie giudicate bene** che molte giudicate una volta sola: con "
      "un giudizio per coppia non si misura niente.")
    w("- Conseguenza operativa già implementata: lo strumento lavora su un "
      "**pool attivo** (`crowd_app/config.py`, `POOL_SIZE`). Senza, 40 rater "
      "da 8 coppie danno 320 giudizi sparsi su 432 coppie, cioè 0,7 giudizi "
      "per coppia e **zero** coppie utilizzabili.")
    w("- Il pool si allarga a raccolta in corso senza buttare via nulla: "
      "conviene partire stretti e allargare se il reclutamento va bene.\n")

    w("## 1. Cosa deve reggere il numero\n")
    w("Tre obiettivi, tre vincoli diversi.\n")
    w(md_table(["Obiettivo", "Statistica", "Cosa lo vincola"], [
        ["Il judge concorda con gli umani, famiglia per famiglia",
         "kappa di Cohen per famiglia", "numero di casi POSITIVI della famiglia"],
        ["Il judge concorda quanto concordano gli umani fra loro",
         "tetto umano (uno contro il consenso degli altri)",
         "giudizi per coppia (serve k >= 3)"],
        ["Il judge ordina bene la qualità", "QWK su Accuracy 1-4",
         "numero di coppie"]]))
    w("")

    w("## 2. Prevalenza delle famiglie: le tre fonti che abbiamo\n")
    w(table_prevalence(sources, plan))
    w("")
    w("Le tre fonti non concordano, e la cosa è informativa: il judge "
      "three-shot vede QUALITY nel 26% delle coppie e il judge zero-shot "
      "nello 0,7%; su NOACT succede il contrario. Sono etichette di macchina "
      "non validate: è esattamente il buco che questo esperimento chiude.\n")
    w("Per questo pianifichiamo sulla **codifica umana**, non sul judge: "
      "usare le etichette che l'esperimento deve validare per dimensionare "
      "l'esperimento stesso è circolare, e comunque le due configurazioni si "
      "contraddicono (LGND al 34-37% contro il 6% umano).\n")
    w("Avvertenza sulla fonte scelta: i 33 item di Emilio vengono dal "
      "precedente esperimento su Gemini 2.0 Flash, un modello più debole, e "
      "33 item sono pochi (l'IC 95% su una prevalenza del 6% con n=33 va "
      "grosso modo dall'1% al 20%). Le prevalenze vere su gpt-image-1.5 sono "
      "plausibilmente più basse: l'ultima colonna della tabella dice quanto "
      "costerebbe se fossero la metà. La conclusione qualitativa non cambia, "
      "è LGND a comandare in ogni scenario.\n")

    w("## 3. Quante coppie: comanda la famiglia più rara\n")
    w("Casi positivi attesi per famiglia (ok = almeno "
      f"{GOOD_POS}, limite = almeno {MIN_POS}, no = sotto).\n")
    w(table_positives(plan, ns))
    w("")
    w("Semiampiezza dell'IC 95% su kappa, simulazione Monte Carlo con "
      f"{B} ripetizioni, judge con sensibilità e specificità {JUDGE_SE:.0%} "
      f"(soglia dichiarata: ±{MAX_HALFWIDTH:.2f}).\n")
    w(table_kappa(plan, ns))
    w("")
    w("Per Accuracy 1-4, con QWK atteso 0,70, la semiampiezza dell'IC 95% è "
      + ", ".join(f"±{qwk_halfwidth(n):.2f} a N={n}" for n in ns)
      + ": l'ordinale è la parte facile, la satura anche un campione piccolo.\n")

    w("## 4. Quanti giudizi per coppia\n")
    w(f"Probabilità che il consenso colga la risposta giusta, se il singolo "
      f"rater la coglie con probabilità {RATER_ACC:.0%}.\n")
    w(table_k([1, 2, 3, 4, 5]))
    w("")
    w("Il salto vero è da 2 a 3; da 3 a 5 si guadagna poco e si paga il 67% "
      "in più. **3 giudizi per coppia**, con i giudizi in eccesso che restano "
      "utili (l'assegnazione breadth-first non si ferma al target).\n")

    w("## 5. Quanto dura una sessione\n")
    w("Il vincolo è il satisficing (Krosnick 1991): chi è stanco non "
      "abbandona, risponde peggio. Il modello di abbandono ha due parametri "
      f"da misurare nella dry run: chi consente ma non arriva alla prima "
      f"coppia ({DROP0:.0%} ipotizzato) e chi passa alla coppia successiva "
      f"({Q_PAIR:.0%} ipotizzato); i blocchi opzionali da {N_EXTRA} coppie "
      f"vengono accettati nel {P_EXTRA:.0%} dei casi.\n")
    w(table_session([6, 8, 10, 12, 16], [1.5, 2.5]))
    w("")
    w("Con sottotipi e grana una coppia costa più di prima: la stima è 2 "
      "minuti, la dry run la sostituisce col mediano vero "
      "(`/admin/status` lo riporta). Blocco base impostato a **8 coppie** "
      "più un controllo di attenzione: 9 schermate, circa 21 minuti "
      "annunciati (il controllo non dà giudizi ma costa lo stesso tempo).\n")

    w("## 6. Il tradeoff: quanti rater servono\n")
    w("Blocco base di 8 coppie, 2 minuti per coppia, blocchi opzionali "
      "inclusi. Rater = persone reclutate, non sessioni complete: chi "
      "abbandona a metà lascia comunque le coppie già fatte.\n")
    w(table_scenarios(scenarios, 8, 2.0))
    w("")

    w("## 7. La tabella inversa: cosa ottieni con i rater che riesci a trovare\n")
    w("A 3 giudizi per coppia, blocco base di 8 coppie.\n")
    w(table_inverse([10, 20, 30, 40, 60, 80, 120, 160, 200], 8, 3, plan))
    w("")
    w("Lettura: **con 40 rater** si coprono a 3 giudizi circa 110 coppie, "
      "4-5 per cella. Bastano per l'accordo complessivo judge-umani, per il "
      "QWK sull'Accuracy e per un kappa sulle famiglie frequenti (LAYOUT, "
      "COLOR, UNREQ); non bastano per LGND, QUALITY e OVERGEN, che vanno "
      "riportate in forma descrittiva. Il salto di qualità sta fra 60 e 120 "
      "rater: è lì che le famiglie coperte passano da 3 a 8.\n")

    w("## 8. Raccomandazione: partire stretti e allargare\n")
    w("Il pool attivo si allarga a raccolta in corso senza invalidare un "
      "solo giudizio, quindi la scelta non è irreversibile. Piano in tre "
      "gradini, ognuno un risultato difendibile in sé:\n")
    w(md_table(["Gradino", "pool", "giudizi", "rater", "cosa si può dire"], [
        ["1 · minimo sindacale", "144 (6/cella)", "432", "~55",
         "accordo complessivo, QWK sull'Accuracy, tetto umano, kappa sulle "
         "famiglie frequenti"],
        ["2 · obiettivo", "216 (9/cella)", "648", "~80",
         "come sopra con IC più stretti, e NOACT e TEXT sopra soglia"],
        ["3 · pieno", "432 (18/cella)", "1296", "~160",
         "kappa su tutte e 8 le famiglie, LGND compresa (al limite: 26 "
         "positivi attesi)"]]))
    w("")
    w(f"**Se l'obiettivo è il kappa per famiglia su tutte e otto**, il numero "
      f"non è negoziabile: servono almeno {n_for_min} coppie, cioè il gold "
      "quasi intero, cioè circa 160 rater. Se i rater saranno 40-60, meglio "
      "decidere adesso di fermarsi a 144 coppie con 3 giudizi ciascuna che "
      "spalmarne 432 con un giudizio solo: un giudizio per coppia non è una "
      "misura, e il pool attivo serve proprio a rendere questa scelta "
      "esplicita invece che subirla.")
    w("")
    w("Tre cose da dichiarare nel paper in ogni caso:")
    w("")
    w("1. il **tetto umano** accanto a ogni kappa del judge (un rater contro "
      "il consenso degli altri due): è il confronto che regge una review "
      "anche con N contenuto, perché normalizza rispetto a quanto il compito "
      "è intrinsecamente ambiguo;")
    w("2. per LAYOUT, che la codifica umana dà al 76%, il **paradosso della "
      "prevalenza**: con marginali sbilanciati kappa crolla anche quando "
      "l'accordo grezzo è alto, quindi accanto va riportato PABAK o "
      "l'accordo per sottotipo;")
    w("3. che un IC stretto su un kappa vicino a zero (le famiglie rarissime) "
      "**non è precisione**, è una stima degenere: le due tabelle della §3 "
      "vanno lette insieme, mai la seconda da sola.")
    w("")
    w("Opzione da valutare dopo la dry run: **arricchire** il pool con le "
      "coppie che il judge segnala nelle famiglie rare, ripesando poi le "
      "stime. Attenzione però: il judge segnala LGND nel 34-37% delle coppie "
      "contro un 6% umano, quindi l'arricchimento rischia di non alzare i "
      "positivi veri. Da decidere sui dati della dry run, non prima.\n")

    w("## 9. Cosa deve misurare la dry run\n")
    w(md_table(["Parametro", "Valore ipotizzato", "Come si misura"], [
        ["minuti per coppia", "2,0", "mediano di `seconds` in `/admin/export`"],
        ["abbandono prima della prima coppia", f"{DROP0:.0%}",
         "rater senza risposte in `/admin/raters`"],
        ["abbandono per coppia", f"{Q_PAIR:.0%}",
         "curva delle risposte per posizione (`seq` nell'export)"],
        ["accettazione dei blocchi opzionali", f"{P_EXTRA:.0%}",
         "`blocks` in `/admin/raters`"],
        ["fatica", "-", "tempo e quota di 'tutto No' per posizione (`seq`)"],
        ["attenzione", "-", "`check_passed` sulle coppie con AFTER = BEFORE"]]))
    w("")
    w("Con quei quattro numeri veri, `python crowd_sizing.py --write` "
      "riscrive questo documento e le tabelle diventano una previsione invece "
      "che una stima.\n")

    w("## Come rigenerare\n")
    w("```bash\npython crowd_sizing.py --write\n```\n")
    w("Fonti dei dati: `fewshot_pack/errors_matrix.csv` (codifica manuale di "
      "Emilio), `gold_eval/eval_report.csv` e "
      "`gold_eval_nofewshot/eval_report.csv` (run congelate del judge). "
      "Parametri e soglie in testa allo script.\n")
    return "\n".join(p)


def it(x, nd=1):
    """Numero con la virgola decimale, per DECISIONE_CROWD.md."""
    return f"{x:.{nd}f}".replace(".", ",")


def agree_halfwidth(n, p=AGREE):
    """Semiampiezza dell'IC 95% su una proporzione di accordo con n coppie."""
    return 1.96 * math.sqrt(p * (1 - p) / n)


def screen_minutes(q, t_pair):
    """Durata di un blocco base di q coppie più il controllo di attenzione,
    che costa al rater quanto una coppia."""
    return FIXED_MIN + (q + 1) * t_pair


def majority_correct(k, p=P_RATER):
    """Probabilità che la maggioranza di k rater indipendenti (k dispari),
    ciascuno corretto con probabilità p, dia l'etichetta giusta."""
    return sum(math.comb(k, i) * p ** i * (1 - p) ** (k - i)
               for i in range(k // 2 + 1, k + 1))


def build_decision():
    """Documento corto per decidere Q (coppie per utente) e r (coppie per
    cella) prima della dry run. U = celle x r x K / Q."""
    emilio, n_emilio = prevalence_emilio()
    rarest = min(FAMILIES, key=lambda f: emilio[f])
    p_min = emilio[rarest]
    enc, op = FACTORS["encoding"], FACTORS["operazione"]
    full = math.lcm(enc, op)                      # blocco completo enc x op
    per_enc = CELLS // enc                        # celle per encoding
    t_lo, t_hi = 1.5, 2.0
    t_max = (SESSION_CAP - FIXED_MIN) / (full + 1)
    r_pos = {m: math.ceil(m / (CELLS * p_min)) for m in (10, MIN_POS)}
    r_enc_infeasible = enc * math.ceil(10 / p_min)
    qs, rs, r_star, q_alt = [8, 9, full], [5, 7, 9, 10, 14, GOLD_N // CELLS], 10, 8
    budget = U_FIXED * full                       # giudizi a utenti fissi
    k_star = 5                                    # deciso l'8 ottobre
    k_alt = 7                                     # "meglio" per il prof

    def users(n_judg, q):
        return n_judg / q, math.ceil(n_judg / yield_per_person(q)[0])

    def hours(u, q):
        return u * screen_minutes(q, t_hi) / 60

    p = []
    w = p.append
    w("# Crowd: quante coppie, quanti utenti, quanto dura\n")
    w(f"**Progetto AiAM** · Matteo Filosa · 8 ottobre 2026, rivisto il 5 "
      "novembre · deciso: "
      f"{U_FIXED} utenti, {full} coppie a testa, {k_star} giudizi per "
      "coppia\n")
    w("Rigenerabile con `python crowd_sizing.py --decision`. Dettaglio e "
      "fonti: `DIMENSIONAMENTO_CROWD.md`.\n")

    w("## Perché erano 9\n")
    w("Fino all'8 ottobre: 9 schermate = 8 coppie gold + 1 controllo di "
      "attenzione. L'8 è un "
      "tetto di tempo (circa 21 minuti), non viene dal disegno: non bilancia "
      "le operazioni (3, 3, 2) e l'assegnazione non garantisce che ogni "
      "utente veda ogni encoding.\n")

    w("## Il razionale\n")
    w("**utenti = classi × r × k / Q**\n")
    w(f"- **classi = {CELLS} celle** ({enc} encoding × {op} operazioni × "
      f"{FACTORS['shot']} shot). La famiglia di errore non è una classe: è "
      "l'esito, non si campiona. Copertura *pura delle sottoclassi*: ogni "
      "encoding, operazione e famiglia coperti da soli, non ogni incrocio "
      f"(encoding × {rarest} con 10 positivi ciascuno vorrebbe "
      f"{r_enc_infeasible} coppie, il gold ne ha {GOLD_N}).")
    w(f"- **r = coppie per cella**, dalla statistica: r = {r_star} dà "
      f"±{it(agree_halfwidth(r_star * per_enc), 2)} sull'accordo per "
      f"encoding (la sottoclasse più piccola, {per_enc}r coppie); {rarest} "
      f"({it(p_min * 100)}%) vuole r ≥ {r_pos[10]} per 10 positivi, "
      f"r ≥ {r_pos[MIN_POS]} per {MIN_POS} (kappa); il gold pone "
      f"r ≤ {GOLD_N // CELLS}.")
    w(f"- **k = giudizi per coppia**: {K} è il pavimento (con 2 un "
      "disaccordo resta un pareggio, con 3 c'è sempre una maggioranza); il "
      "prof ne chiede almeno 5 (Tabella 3).")
    w(f"- **Q = coppie per utente**, dal disegno: con Q = {full} ogni utente "
      "vede ogni encoding × operazione una volta (blocco completo, shot "
      f"{full // 2}/{full // 2}). Ogni 2 utenti = una replica completa delle "
      f"{CELLS} celle, quindi utenti = 2 × r × k.\n")

    w("## Tabella 1 · coppie per utente (Q)\n")
    rows = []
    for q in qs:
        rows.append([f"**{q}**" if q == full else q]
                    + ["sì" if q % lv == 0 else "no" for lv in FACTORS.values()]
                    + ["sì" if q % full == 0 else "no", q + 1,
                       f"{screen_minutes(q, t_lo):.0f} / "
                       f"{screen_minutes(q, t_hi):.0f} min"])
    w(md_table(["Q"] + [f"bilancia {f}" for f in FACTORS]
               + ["blocco completo", "schermate",
                  f"durata ({it(t_lo)} / {it(t_hi)} min a coppia)"],
               rows))
    w("")

    w(f"## Tabella 2 · coppie per cella (r), con k = {K}\n")
    rows = []
    for r in rs:
        n = CELLS * r
        j = n * K
        (u12, m12), (u8, m8) = users(j, full), users(j, q_alt)
        fams = sum(1 for f in FAMILIES if n * emilio[f] >= MIN_POS)
        rows.append([r, n, j, f"{u12:.0f} ({m12})",
                     f"{u8:.0f} ({m8})",
                     f"{hours(u12, full):.0f} / {hours(u8, q_alt):.0f} h",
                     f"±{it(agree_halfwidth(n / enc), 2)}",
                     f"{n * p_min:.0f}", f"{fams}/8"])
    w(md_table(["r", "coppie (`POOL_SIZE`)", "giudizi",
                f"utenti Q={full}", f"utenti Q={q_alt}",
                f"ore-persona Q={full} / Q={q_alt}", "± per encoding",
                f"positivi {rarest}", f"famiglie ≥ {MIN_POS} positivi"], rows))
    w("")
    w("Utenti: formula semplice (tutti finiscono il blocco base); tra "
      "parentesi il modello di abbandono e blocchi opzionali del "
      f"dimensionamento. Ore-persona a {it(t_hi)} min a coppia, controllo e "
      f"consenso inclusi: Q = {full} costa meno ore di Q = {q_alt} perché "
      "consenso e controllo si pagano una volta per utente.\n")

    w(f"## Tabella 3 · giudizi per coppia (k), con {U_FIXED} utenti\n")
    w(f"Deciso il 6 ottobre con 60 utenti, ridotto a {U_FIXED} il 5 novembre "
      f"per i tempi della submission: {U_FIXED} utenti × {full} coppie = {budget} "
      f"giudizi. Il budget è fisso, quindi r × k = {budget // CELLS}: più "
      "giudizi per coppia vuol dire meno coppie.\n")
    rows = []
    for k in K_OPTIONS:
        r_exact = budget / (CELLS * k)
        for r in sorted({math.floor(r_exact), math.ceil(r_exact)}):
            n = CELLS * r
            b = (lambda s: f"**{s}**") if k == k_star else str
            rows.append([b(k), b(r), b(n), b(n * k), b(f"{n * k / full:.0f}"),
                         f"±{it(agree_halfwidth(n / enc), 2)}",
                         f"{n * p_min:.0f}",
                         f"{it(majority_correct(k) * 100)}%"])
    w(md_table(["k", "r", "coppie (`POOL_SIZE`)", "giudizi", "utenti",
                "± per encoding", f"positivi {rarest}",
                f"maggioranza corretta (p = {it(P_RATER, 2)})"], rows))
    w("")
    steps = "; ".join(
        f"da {a} a {b}: +{it((majority_correct(b) - majority_correct(a)) * 100)}"
        for a, b in zip(K_OPTIONS, K_OPTIONS[1:]))
    w(f"7 e 9 non dividono {budget} giudizi in celle intere: servono "
      "gli utenti della riga. Maggioranza corretta: probabilità che la "
      "maggioranza dia l'etichetta giusta, con rater indipendenti e ciascuno "
      f"nel giusto con probabilità p = {it(P_RATER, 2)} (ipotesi). Punti "
      f"guadagnati {steps}: ritorni decrescenti, mentre ogni giudizio in più "
      "per coppia toglie coppie.\n")

    r_k = budget // (CELLS * k_star)
    n_k = CELLS * r_k
    w("## Scelta\n")
    w(f"k = {k_star} (il minimo indicato dal prof, 8 ottobre), r = {r_k}, "
      f"Q = {full}: {n_k} coppie, {n_k * k_star} "
      f"giudizi, {U_FIXED} utenti, circa {screen_minutes(full, t_hi):.0f} "
      f"minuti a sessione ({screen_minutes(full, t_lo):.0f} se una coppia ne "
      f"costa {it(t_lo)}). Costo rispetto a k = {K}: "
      f"±{it(agree_halfwidth(n_k / enc), 2)} per encoding invece di "
      f"±{it(agree_halfwidth(budget / K / enc), 2)}, {rarest} a circa "
      f"{n_k * p_min:.0f} positivi"
      + (" (sotto 10: famiglia rara solo descrittiva).\n"
         if n_k * p_min < 10 else ".\n"))

    w(f"## k = {k_alt} invece di {k_star}: cosa cambia\n")
    w(f"Con {U_FIXED} utenti k = {k_alt} non divide {budget} giudizi in "
      "celle intere: o si tengono le coppie e servono più utenti, o si "
      "tengono gli utenti e si tolgono coppie.\n")
    rows = []
    opts = [(k_star, r_k, f"scelta (k = {k_star})"),
            (k_alt, r_k, "stesse coppie, più utenti")]
    r_exact = budget / (CELLS * k_alt)
    opts += [(k_alt, r, "meno coppie")
             for r in sorted({math.ceil(r_exact), math.floor(r_exact)},
                             reverse=True) if r != r_k]
    for k, r, note in opts:
        n = CELLS * r
        u, m = users(n * k, full)
        b = (lambda x: f"**{x}**") if k == k_star else str
        rows.append([b(note), b(k), b(n), b(n * k), b(f"{u:.0f} ({m})"),
                     f"{hours(u, full):.0f} h",
                     f"±{it(agree_halfwidth(n / enc), 2)}",
                     f"{n * p_min:.0f}",
                     f"{it(majority_correct(k) * 100)}%"])
    w(md_table(["opzione", "k", "coppie (`POOL_SIZE`)", "giudizi",
                "utenti (con abbandono)", "ore-persona", "± per encoding",
                f"positivi {rarest}",
                f"maggioranza corretta (p = {it(P_RATER, 2)})"], rows))
    w("")
    step = n_k // full
    w(f"Con il pool fermo a {n_k} coppie l'assegnazione breadth-first dà a "
      f"ogni nuovo utente le coppie con meno giudizi: ogni {step} utenti "
      f"oltre i {U_FIXED} aggiungono un giudizio a tutte le coppie "
      f"({U_FIXED + step} → k = {k_star + 1}, {U_FIXED + 2 * step} → "
      f"k = {k_star + 2}), senza toccare la configurazione (lo verifica lo "
      f"smoke test). k = {k_star} è il pavimento: se il reclutamento va oltre "
      f"{U_FIXED}, le stesse coppie salgono verso {k_alt} da sole.\n")

    w(f"## La dry run verifica la durata di Q = {full}\n")
    w("2 utenti su `/pilot`, con osservatore. Si misurano minuti per coppia "
      "(mediano), esperienza, dubbi.\n")
    w(f"- mediano ≤ {it(t_max)} min: Q = {full} resta sotto i "
      f"{SESSION_CAP:.0f} minuti, si tiene.")
    w(f"- mediano > {it(t_max)} min: Q = {full} con sessione più lunga, "
      f"oppure Q = {q_alt} (più utenti, blocco incompleto).\n")

    w("## Decisione\n")
    w(f"- [x] utenti: {U_FIXED} (5 novembre; erano 60 dal 6 ottobre)")
    w(f"- [x] Q = {full} → `PAIRS_PER_RATER`")
    w(f"- [x] k = {k_star} (8 ottobre) → `TARGET_JUDGMENTS`")
    w(f"- [x] r = {budget // CELLS} / {k_star} = {r_k} → `POOL_SIZE` = "
      f"{CELLS} × {r_k} = {n_k}")
    w(f"- [x] pool a scaglioni: {2 * CELLS} coppie alla volta (2 per cella), "
      "il successivo quando tutte hanno k giudizi (8 ottobre; "
      "`crowd_sim_reclutamento.py`) → `POOL_STAGE`")
    w("- [ ] durata annunciata: ___ min (dopo la dry run)\n")
    w(f"`assign_block` dà a ogni utente un blocco completo di {full} coppie "
      "(una per encoding × operazione, shot a scacchiera "
      f"{full // 2}/{full // 2}); online dall'8 ottobre.\n")
    w(f"Avvertenza: le prevalenze vengono dai {n_emilio} item di Emilio su "
      f"Gemini 2.0 Flash ({rarest} {it(p_min * 100)}%, IC 95% grosso modo "
      "1-20%). "
      f"Le righe che dipendono da {rarest} sono le più incerte.\n")
    return "\n".join(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true",
                    help="riscrive docs/DIMENSIONAMENTO_CROWD.md")
    ap.add_argument("--decision", action="store_true",
                    help="riscrive docs/DECISIONE_CROWD.md")
    args = ap.parse_args()
    if args.decision:
        md = build_decision()
        with open(OUT_DECISION, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"scritto {OUT_DECISION} ({len(md.splitlines())} righe)")
        return
    md = build()
    if args.write:
        with open(OUT_MD, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"scritto {OUT_MD} ({len(md.splitlines())} righe)")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)


if __name__ == "__main__":
    main()

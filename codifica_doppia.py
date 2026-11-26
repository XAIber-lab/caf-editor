#!/usr/bin/env python3
"""Doppia codifica dei testi "Other" della crowd, per misurare l'accordo fra codificatori.

    python codifica_doppia.py --prepara --crowd risultati_crowd/<cartella> --out analisi/codifica_doppia
    python codifica_doppia.py --confronta --out analisi/codifica_doppia --b analisi/codifica_doppia/codifica_B.csv

`--prepara` scrive due file. `scheda.html` e' la scheda per il secondo codificatore: si apre
in un browser, non manda niente in rete, e alla fine copia il risultato in CSV. Porta i 39
testi in ordine mescolato con seme dichiarato, il contesto della coppia e l'elenco dei 29
sottotipi della tassonomia, e **non porta la codifica di A**. `codifica_A.csv` e' la codifica
del primo codificatore, tenuta fuori dalla scheda.

`--confronta` legge il CSV del secondo codificatore e stampa accordo grezzo, kappa di Cohen
sulle tre categorie e l'elenco dei disaccordi, che e' la parte che si legge.

Ordine dichiarato: **A ha codificato per primo**, mentre scriveva l'analisi in
docs/VALIDAZIONE_CROWD.md, quindi A non e' indipendente da quell'analisi. B codifica alla
cieca, senza vedere A. Questo si riporta nel paper insieme al numero.

Le tre categorie:
  buco        nessuno dei 29 sottotipi descrive il difetto
  collocato   un sottotipo lo descrive, il rater ha scelto Other lo stesso
  non_difetto non e' un difetto del modello: conseguenza necessaria della richiesta,
              oppure difetto dello stimolo (per esempio il numero sbagliato nel prompt)
"""
import argparse
import csv
import hashlib
import html
import json
import os
import random

import pandas as pd

SEME = 20261126

# Codifica di A, una riga per testo. La chiave e' una sottostringa che deve comparire in
# uno e un solo testo: se ne pesca zero o due, lo script si ferma invece di indovinare.
CODIFICA_A = [
    ("maybe the right one had no slice removed", "non_difetto", ""),
    ("slice non rimosso (forse errore nel prompt", "non_difetto", ""),
    ("layout delle brarre cambiato leggermetne", "collocato", "LAYOUT_TRN"),
    ("11 linee (non 10)", "non_difetto", ""),
    ("ha ricreato l'immagine base", "buco", ""),
    ("modificato anche le dimensioni quando era stato richiesto", "collocato", "LAYOUT_SIZ"),
    ("Ha modificato le linee rimanenti", "collocato", "LAYOUT_VAL"),
    ("rimuovere i puntini e fare tutto linee", "collocato", "LAYOUT_SCH"),
    ("nuove linee che non partivano dal punto originale", "collocato", "LAYOUT_VAL"),
    ("qualora fossero state meno di 5", "buco", ""),
    ("non risulta nemmeno essere pi", "collocato", "LAYOUT_WOB"),
    ("creando due volte Ireland", "collocato", "TEXT_VAL"),
    ("non cambiare la posizione dei punti", "collocato", "LAYOUT_TRN"),
    ("più i punti tolti che quelli aggiunti", "buco", ""),
    ("gradient to one line", "buco", ""),
    ("strange full white color added", "buco", ""),
    ("green bar changed to dark green", "collocato", "COLOR_WHP"),
    ("Colors not changed", "collocato", "NOACT_IGN"),
    ("Colors of the bar changed sligtly", "collocato", "COLOR_ECE"),
    ("the pie chart palette changed, all", "collocato", "COLOR_WHP"),
    ("tonalit", "collocato", "COLOR_ECE"),
    ("sky blue", "collocato", "COLOR_WHP"),
    ("legenda spostata all'esterno", "collocato", "LAYOUT_CRP"),
    ("one useless value that does not appear", "collocato", "LGND_ALT"),
    ("some values in it are invetned", "collocato", "LGND_ALT"),
    ("legend cropped wrongly", "collocato", "LAYOUT_CRP"),
    ("legend changed but it is wrong", "collocato", "LGND_ALT"),
    ("sono due blu nella legenda", "collocato", "LGND_ALT"),
    ("garbled/arranged casually", "collocato", "TEXT_COR"),
    ("legend got so big", "collocato", "LAYOUT_OVL"),
    ("rimossa parte della seconda colonna", "buco", ""),
    ("rimossi due elementi invece di uno", "buco", ""),
    ("tick dell'asse x sono di piu", "collocato", "UNREQ_NCE"),
    ("tet inside pie chart missing", "collocato", "TEXT_MIS"),
    ("outside the label's rectangle", "buco", ""),
    ("testi dentro il pie chart so spariti", "collocato", "TEXT_MIS"),
    ("necessary modification due to the requests", "non_difetto", ""),
    ("tendency\" is kept right", "non_difetto", ""),
    ("unrequested shape (rombo)", "collocato", "LAYOUT_SCH"),
]

CATEGORIE = ["buco", "collocato", "non_difetto"]

# Testi in cui la nota del secondo codificatore dice che nessun sottotipo calza, anche
# quando ha scelto "collocato". Letti uno per uno; il frammento deve comparire nella nota,
# altrimenti lo script si ferma. Serve a separare "la tassonomia lo copre" da "ho scelto
# il piu' vicino", che la scheda non distingueva e che e' la causa del disaccordo.
B_SENZA_CASELLA = [
    ("625263aa", "UNREQUESTED REMOVAL", "cancellazione non richiesta"),
    ("410c5c48", "unrequested removal", "cancellazione non richiesta"),
    ("2370eb38", "UNREQUESTED COLOR", "colore cambiato senza richiesta"),
    ("4f1f30a4", "UNREQUESTE COLOR", "colore cambiato senza richiesta"),
    ("5adb27d1", "unrequested color", "colore cambiato senza richiesta"),
    ("ab7f4f11", "troppo particolare", "nessuna, ha scelto la piu' vicina"),
]


def ident(t):
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:8]


def carica(cartella):
    occ = pd.read_csv(os.path.join(cartella, "occurrences.csv"))
    occ["other_text"] = occ["other_text"].fillna("").astype(str).str.strip()
    o = occ[occ["other_text"] != ""].copy()
    o["id"] = o["other_text"].map(ident)
    tax = pd.read_csv(os.path.join(cartella, "taxonomy.csv"))
    return o, tax


def chiavi_su_testi(o):
    """Risolve le sottostringhe di CODIFICA_A in id, e si ferma se una e' ambigua."""
    fuori = {}
    testi = list(zip(o["id"], o["other_text"]))
    for frammento, codice, sottotipo in CODIFICA_A:
        hit = [i for i, t in testi if frammento in t]
        if len(hit) != 1:
            raise SystemExit(f"frammento ambiguo o assente ({len(hit)} testi): {frammento!r}")
        if (codice == "collocato") != bool(sottotipo):
            raise SystemExit(f"sottotipo e codice non coerenti: {frammento!r}")
        fuori[hit[0]] = (codice, sottotipo)
    mancanti = [i for i, _ in testi if i not in fuori]
    if mancanti:
        raise SystemExit(f"{len(mancanti)} testi senza codifica di A: {mancanti}")
    return fuori


def prepara(o, tax, out):
    os.makedirs(out, exist_ok=True)
    a = chiavi_su_testi(o)
    with open(os.path.join(out, "codifica_A.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        w.writerow(["id", "codice_A", "sottotipo_A"])
        for i, (c, s) in a.items():
            w.writerow([i, c, s])

    righe = o.to_dict("records")
    random.Random(SEME).shuffle(righe)
    voci = [{"id": r["id"], "fam": r["family"], "sot": r["subtype"],
             "cella": f"{r['category']} / {r['chart_type']} / {r['method']}",
             "grana": r["grain"], "testo": r["other_text"]} for r in righe]
    sottotipi = [{"c": t["subtype"], "f": t["family"], "l": t["label_en"]}
                 for t in tax.to_dict("records")]

    pagina = PAGINA.replace("__VOCI__", json.dumps(voci, ensure_ascii=False))
    pagina = pagina.replace("__TAX__", json.dumps(sottotipi, ensure_ascii=False))
    pagina = pagina.replace("__SEME__", str(SEME))
    p = os.path.join(out, "scheda.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(pagina)
    print(f"scritta {p} con {len(voci)} testi, ordine mescolato con seme {SEME}")
    print(f"scritta {os.path.join(out, 'codifica_A.csv')}, che NON entra nella scheda")


def kappa(x, y, cat):
    n = len(x)
    po = sum(1 for i in range(n) if x[i] == y[i]) / n
    pe = sum((x.count(c) / n) * (y.count(c) / n) for c in cat)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def _leggi(path, cod, sot):
    d = pd.read_csv(path).fillna("")
    return {str(r["id"]): (str(r[cod]).strip(), str(r[sot]).strip().upper())
            for _, r in d.iterrows() if str(r[cod]).strip()}


def confronta(o, out, bpath):
    a = _leggi(os.path.join(out, "codifica_A.csv"), "codice_A", "sottotipo_A")
    b = _leggi(bpath, "codice_B", "sottotipo_B")
    comuni = [i for i in a if i in b]
    print(f"testi codificati da entrambi: {len(comuni)} su {len(a)}")
    if not comuni:
        return
    xa = [a[i][0] for i in comuni]
    xb = [b[i][0] for i in comuni]
    po, k = kappa(xa, xb, CATEGORIE)
    print(f"destinazione: accordo grezzo {100 * po:.1f}%, kappa di Cohen {k:.3f}")
    for c in CATEGORIE:
        print(f"  {c:12} A {xa.count(c):3d}   B {xb.count(c):3d}")

    due = [i for i in comuni if a[i][0] == "collocato" and b[i][0] == "collocato"]
    if due:
        sa = [a[i][1] for i in due]
        sb = [b[i][1] for i in due]
        uguali = sum(1 for x, y in zip(sa, sb) if x == y)
        cat = sorted(set(sa) | set(sb))
        pos, ks = kappa(sa, sb, cat)
        print()
        print(f"sottotipo, sui {len(due)} testi che entrambi dicono collocati: "
              f"accordo {100 * uguali / len(due):.1f}%, kappa {ks:.3f}")
        fam = sum(1 for x, y in zip(sa, sb) if x.split("_")[0] == y.split("_")[0])
        print(f"  stessa famiglia ma non lo stesso sottotipo: "
              f"{fam - uguali} testi su {len(due)}")

    testo = dict(zip(o["id"], o["other_text"]))
    print()
    print("disaccordi sulla destinazione:")
    for i in comuni:
        if a[i][0] != b[i][0]:
            print(f"  [A {a[i][0]} | B {b[i][0]}] {testo.get(i, '')[:110]}")
    print()
    print("stessa destinazione, sottotipo diverso:")
    for i in due:
        if a[i][1] != b[i][1]:
            print(f"  [A {a[i][1]:12} | B {b[i][1]:12}] {testo.get(i, '')[:100]}")

    note = {}
    d = pd.read_csv(bpath).fillna("")
    for _, r in d.iterrows():
        note[str(r["id"])] = str(r.get("nota", ""))
    print()
    print("dove la nota di B dice che nessun sottotipo calza:")
    manca_cat = {}
    for i, frammento, categoria in B_SENZA_CASELLA:
        if frammento.lower() not in note.get(i, "").lower():
            raise SystemExit(f"la nota di {i} non contiene piu' {frammento!r}")
        manca_cat.setdefault(categoria, []).append(i)
        print(f"  [{i}] B dice {b[i][0]:11} e mette {b[i][1] or '-':12} | A dice {a[i][0]}")
    print()
    for cat, ids in sorted(manca_cat.items()):
        print(f"  categoria che B chiede: {cat} ({len(ids)} testi)")
    protesta = [i for i, _, _ in B_SENZA_CASELLA if b[i][0] == "collocato"]
    print()
    print(f"{len(protesta)} testi su {xb.count('collocato')} che B chiama collocati portano "
          "una nota che nega la copertura.")
    print("Quindi 'collocato' nella scheda ha raccolto due cose diverse, "
          "'la casella esiste' e 'ho scelto la piu' vicina', ed e' la causa\n"
          "del disaccordo a senso unico qui sopra. Lo strumento avrebbe dovuto "
          "separarle, e il paper lo dichiara.")


PAGINA = """<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8"><title>Doppia codifica dei testi Other</title>
<style>
 body{font:15px/1.55 system-ui,sans-serif;max-width:860px;margin:0 auto;padding:24px;color:#1f2328}
 h1{font-size:20px;margin:0 0 4px} .sub{color:#5b6470;margin:0 0 20px}
 .box{background:#f6f8fa;border:1px solid #d8dee4;border-radius:8px;padding:14px 16px;margin:0 0 20px}
 .box b{display:inline-block;min-width:92px}
 .item{border:1px solid #d8dee4;border-radius:8px;padding:14px 16px;margin:0 0 14px}
 .item.done{border-color:#aacbf0;background:#fbfdff}
 .meta{color:#5b6470;font-size:12.5px;margin:0 0 8px}
 .testo{font-size:15px;margin:0 0 12px;white-space:pre-wrap}
 label{margin-right:18px;cursor:pointer}
 textarea,input[list]{width:100%;box-sizing:border-box;margin-top:8px;
  font:13px/1.4 system-ui,sans-serif;border:1px solid #d8dee4;border-radius:6px;padding:6px}
 input[list]{font-family:ui-monospace,monospace}
 .item.manca input[list]{border-color:#c4703a;background:#fff8f3}
 #bar{position:sticky;top:0;background:#fff;padding:10px 0;border-bottom:1px solid #d8dee4;
  margin-bottom:16px;display:flex;gap:12px;align-items:center}
 button{font:14px system-ui;padding:7px 14px;border-radius:6px;border:1px solid #0d366b;
  background:#256abf;color:#fff;cursor:pointer}
 button.sec{background:#fff;color:#256abf}
 #out{width:100%;height:150px;font:12px/1.4 ui-monospace,monospace;margin-top:10px;display:none}
 details{margin:0 0 20px} summary{cursor:pointer;color:#256abf}
 table{border-collapse:collapse;font-size:12.5px;margin-top:8px}
 td{border-bottom:1px solid #eaeef2;padding:3px 10px 3px 0}
</style></head><body>
<h1>Doppia codifica dei testi "Other"</h1>
<p class="sub">Ordine mescolato con seme __SEME__. Niente va in rete: la pagina sta sul disco.</p>
<div class="box">
 <p style="margin:0 0 8px"><b>buco</b> nessuno dei 29 sottotipi della tassonomia descrive questo difetto</p>
 <p style="margin:0 0 8px"><b>collocato</b> un sottotipo lo descrive, il rater ha scelto Other lo stesso</p>
 <p style="margin:0 0 8px"><b>non difetto</b> non e' un difetto del modello: conseguenza
  necessaria della richiesta, oppure difetto dello stimolo</p>
 <p style="margin:0;color:#5b6470;font-size:13.5px">Su <i>collocato</i> scrivi quale
  sottotipo lo copre. Se ne vanno bene due, scegli quello del difetto che il rater sta
  descrivendo e nomina l'altro nella nota. Il testo puo' elencare piu' difetti: codifica
  quello principale, cioe' quello per cui il rater non ha trovato la casella.</p>
</div>
<details><summary>I 29 sottotipi, per controllare</summary><table id="tax"></table></details>
<div id="bar"><span id="cnt"></span><button id="copy">Copia il CSV</button>
 <button class="sec" id="dl">Scarica</button></div>
<datalist id="codici"></datalist>
<div id="lista"></div>
<textarea id="out"></textarea>
<script>
const VOCI = __VOCI__, TAX = __TAX__;
document.getElementById('tax').innerHTML = TAX.map(t =>
  `<tr><td><code>${t.c}</code></td><td>${t.l}</td></tr>`).join('');
document.getElementById('codici').innerHTML = TAX.map(t =>
  `<option value="${t.c}">${t.l}</option>`).join('');
const VALIDI = new Set(TAX.map(t => t.c));
const CAT = [['buco','buco'],['collocato','collocato'],['non_difetto','non difetto']];
const stato = {};
document.getElementById('lista').innerHTML = VOCI.map((v, n) => `
 <div class="item" id="it_${v.id}">
  <p class="meta">${n + 1} di ${VOCI.length} &middot; ${v.cella} &middot; sottotipo scelto
   <code>${v.sot}</code> &middot; grana ${v.grana}</p>
  <p class="testo">${v.testo.replace(/[<>&]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;'}[c]))}</p>
  ${CAT.map(([k, lbl]) => `<label><input type="radio" name="r_${v.id}" value="${k}"> ${lbl}</label>`).join('')}
  <input list="codici" data-sot="${v.id}" placeholder="se collocato: quale sottotipo lo copre">
  <textarea rows="1" placeholder="nota, se serve" data-nota="${v.id}"></textarea>
 </div>`).join('');
function sotto(id) {
  return (document.querySelector(`[data-sot="${id}"]`).value || '').trim().toUpperCase();
}
function agg() {
  const n = Object.keys(stato).length;
  let manca = 0, strani = 0;
  for (const v of VOCI) {
    const s = sotto(v.id);
    const el = document.getElementById('it_' + v.id);
    const serve = stato[v.id] === 'collocato' && !s;
    el.classList.toggle('manca', serve);
    if (serve) manca++;
    if (s && !VALIDI.has(s)) strani++;
  }
  let t = `${n} di ${VOCI.length} codificati`;
  if (manca) t += ` &middot; ${manca} collocati senza sottotipo`;
  if (strani) t += ` &middot; ${strani} sottotipi fuori elenco`;
  document.getElementById('cnt').innerHTML = t;
}
document.addEventListener('input', agg);
document.addEventListener('change', e => {
  if (e.target.name && e.target.name.startsWith('r_')) {
    const id = e.target.name.slice(2);
    stato[id] = e.target.value;
    document.getElementById('it_' + id).classList.add('done');
  }
  agg();
});
function csv() {
  let s = '"id","codice_B","sottotipo_B","nota"\\n';
  for (const v of VOCI) {
    const nota = (document.querySelector(`[data-nota="${v.id}"]`).value || '').replace(/"/g, '""');
    s += `"${v.id}","${stato[v.id] || ''}","${sotto(v.id)}","${nota}"\\n`;
  }
  return s;
}
document.getElementById('copy').onclick = () => {
  const t = document.getElementById('out');
  t.style.display = 'block'; t.value = csv(); t.select();
  try { document.execCommand('copy'); } catch (e) {}
};
document.getElementById('dl').onclick = () => {
  const b = new Blob([csv()], {type: 'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(b); a.download = 'codifica_B.csv'; a.click();
};
agg();
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crowd", default=os.path.join("risultati_crowd", "2026-11-26_chiusura"))
    ap.add_argument("--out", default=os.path.join("analisi", "codifica_doppia"))
    ap.add_argument("--prepara", action="store_true")
    ap.add_argument("--confronta", action="store_true")
    ap.add_argument("--b", default="")
    a = ap.parse_args()
    o, tax = carica(a.crowd)
    if a.prepara:
        prepara(o, tax, a.out)
    if a.confronta:
        confronta(o, a.out, a.b or os.path.join(a.out, "codifica_B.csv"))
    if not (a.prepara or a.confronta):
        ap.error("serve --prepara o --confronta")


if __name__ == "__main__":
    main()

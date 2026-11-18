#!/usr/bin/env python3
"""Smoke test della crowd app v2 su un DB usa-e-getta.

Percorre tutto il flusso del rater (consenso, demographics, scheda con
sottotipi e grana, pennello, controllo di attenzione, blocco opzionale) e
controlla le route di admin. Non tocca `data/crowd_v2.db`.

Uso (dalla root del repo):   python -m crowd_app.smoke_test
"""
import csv
import io
import os
import sys
import tempfile

os.environ.setdefault("CROWD_ADMIN_KEY", "smoke-key")
os.environ.setdefault("CROWD_FLASK_SECRET", "smoke-secret")

from crowd_app import config                                    # noqa: E402

TMP = tempfile.mkdtemp(prefix="crowd_smoke_")
config.DB_PATH = os.path.join(TMP, "smoke.db")

from crowd_app import taxonomy as tx                            # noqa: E402
from crowd_app.app import app, mask_coverage                    # noqa: E402

KEY = config.ADMIN_KEY
DEMO_OK = {"gender": "Man", "age": "25-34", "education": "PhD",
           "vis_knowledge": "High", "ai_knowledge": "High", "cvd": "No"}
FULL_MASK = "f" * (config.MASK_GRID ** 2 // 4)
ALL_NO = {c: "0" for c in tx.FAMILY_CODES}

checks = []


def check(label, cond):
    checks.append((label, bool(cond)))
    print(("  ok  " if cond else "  FAIL") + "  " + label)


def main():
    c = app.test_client()

    # 1. consenso: annuncia le schermate vere del blocco base (coppie gold +
    #    controllo di attenzione, come nel contatore "Coppia n di N")
    r = c.get("/")
    body = r.get_data(as_text=True)
    screens = config.PAIRS_PER_RATER + 1
    mins = round(config.FIXED_MINUTES + screens * config.MINUTES_PER_PAIR)
    check("consenso 200", r.status_code == 200)
    check(f"consenso annuncia {screens} coppie e {mins} minuti",
          f"<strong>{screens} coppie</strong>" in body
          and f"{mins} minuti" in body)

    # 2. il consenso crea il rater e il blocco base + 1 controllo di attenzione
    r = c.post("/", follow_redirects=False)
    token = r.headers["Location"].rstrip("/").split("/")[-1]
    with app.app_context():
        from crowd_app.app import get_db
        db = get_db()
        items = db.execute("SELECT a.seq, p.kind, p.pair_id, p.chart_type, "
                           "p.category, p.method FROM assignments a "
                           "JOIN pairs p USING (pair_id) WHERE a.token=? "
                           "ORDER BY a.seq", (token,)).fetchall()
    kinds = [i["kind"] for i in items]
    check("blocco base = coppie + 1 controllo",
          len(items) == config.PAIRS_PER_RATER + 1 and kinds.count("check") == 1)
    check("il controllo non è primo né ultimo",
          kinds.index("check") not in (0, len(kinds) - 1))
    check("nessuna coppia ripetuta",
          len({i["pair_id"] for i in items}) == len(items))
    gold = [i for i in items if i["kind"] == "gold"]
    check("blocco completo (Q = 12): ogni encoding x operazione una volta",
          len(gold) == 12 and len({(i["chart_type"], i["category"])
                                   for i in gold}) == 12)
    check("blocco completo: shot 6/6",
          sum(i["method"] == "zero" for i in gold) == 6)

    # 2b. pool attivo: si assegnano solo coppie dentro il pool, e qualunque
    #     prefisso dell'ordine `rank` è bilanciato sulle 24 celle
    with app.app_context():
        from crowd_app.app import get_db, pool_size
        db = get_db()
        out = db.execute("SELECT COUNT(*) FROM assignments a JOIN pairs p "
                         "USING (pair_id) WHERE a.token=? AND p.kind='gold' "
                         "AND p.rank >= ?", (token, pool_size())).fetchone()[0]
        ranks = db.execute(
            "SELECT chart_type, category, method, rank FROM pairs "
            "WHERE kind='gold' ORDER BY rank").fetchall()
    check("nessuna assegnazione fuori dal pool attivo", out == 0)
    with app.app_context():
        top = get_db().execute(
            "SELECT MAX(p.rank) FROM assignments a JOIN pairs p USING (pair_id) "
            "WHERE a.token=? AND p.kind='gold'", (token,)).fetchone()[0]
    check(f"scaglioni: il primo rater pesca dal primo scaglione "
          f"(rank < {config.POOL_STAGE})", top < config.POOL_STAGE)
    check("rank contiguo 0..N-1", [r["rank"] for r in ranks] == list(range(len(ranks))))
    worst = 0
    for cut in (24, 72, 216, 432):
        counts = {}
        for r in ranks[:cut]:
            k = (r["chart_type"], r["category"], r["method"])
            counts[k] = counts.get(k, 0) + 1
        worst = max(worst, max(counts.values()) - min(counts.values()))
    check("ogni prefisso del rank è bilanciato sulle 24 celle (scarto <= 1)",
          worst <= 1)

    # 3. demographics obbligatorie prima delle immagini
    r = c.get(f"/r/{token}", follow_redirects=False)
    check("senza demographics rimanda al questionario", "/demo" in r.headers["Location"])
    r = c.post(f"/r/{token}/demo", data=dict(DEMO_OK, age="99"))
    check("demographics non valide -> errore", "error" in r.get_data(as_text=True))
    c.post(f"/r/{token}/demo", data=DEMO_OK)

    # 4. la scheda mostra tutte le famiglie e tutti i sottotipi
    r = c.get(f"/r/{token}", follow_redirects=True)
    page = r.get_data(as_text=True)
    check("tutte le 8 radici nella scheda",
          all(f">{f}</strong>" in page for f in tx.FAMILY_CODES))
    check("tutti i 29 sottotipi nella scheda",
          all(f'value="{s}"' in page for s in tx.SUBTYPE_CODES))
    check("grana chiesta solo dove ammette più valori",
          'name="grain_LGND_MIS"' not in page and 'name="grain_LAYOUT_SIZ"' in page)
    check("campo Other per ogni famiglia",
          all(f'value="{f}_OTHER"' in page for f in tx.FAMILY_CODES))

    def post(seq, data):
        return c.post(f"/r/{token}/p/{seq}", data=dict(
            {"started": "0", "accuracy": "3", "mask": "", "vw": "390",
             "touch": "1"}, **data))

    gold_seq = [i["seq"] for i in items if i["kind"] == "gold"]
    check_seq = [i["seq"] for i in items if i["kind"] == "check"][0]
    s0 = gold_seq[0]

    # 5. validazione: Yes senza sottotipo, e sottotipo con grana non ammessa
    r = post(s0, dict(ALL_NO, COLOR="1"))
    check("Yes senza sottotipo -> error_subtype",
          "almeno un problema specifico" in r.get_data(as_text=True))
    r = post(s0, dict(ALL_NO, COLOR="1", sub="COLOR_ICA", grain_COLOR_ICA="IMG"))
    check("grana non ammessa per il sottotipo -> error_grain",
          "quanta parte" in r.get_data(as_text=True))
    r = post(s0, dict(ALL_NO, COLOR="1", sub="COLOR_ICA", started="1700000000.5",
                      comment="scritto prima dell'errore", accuracy="2",
                      mask="8" + "0" * (config.MASK_GRID ** 2 // 4 - 1)))
    page = r.get_data(as_text=True)
    check("grana mancante -> error_grain", "quanta parte" in page)
    # dopo il rifiuto la scheda torna con le risposte date, non vuota
    check("rifiuto: famiglia Yes conservata",
          'name="COLOR" value="1" required class="famyes" checked' in page
          and 'name="UNREQ" value="0" class="famno" checked' in page)
    check("rifiuto: sottotipo spuntato conservato",
          'value="COLOR_ICA" class="subcb" checked' in page)
    check("rifiuto: voto, commento e maschera conservati",
          'name="accuracy" value="2" required checked' in page
          and "scritto prima dell&#39;errore</textarea>" in page
          and 'id="mask"' in page and 'value="8000' in page)
    check("rifiuto: il cronometro non riparte",
          'value="1700000000.5" id="started"' in page)
    check("controllo lato browser presente (sottotipi e grana)",
          'id="formerr"' in page and "stopImmediatePropagation" in page)
    r = post(s0, dict(ALL_NO, COLOR="1", sub="COLOR_OTHER", grain_COLOR_OTHER="PAR"))
    check("Other senza testo -> error_subtype",
          "almeno un problema specifico" in r.get_data(as_text=True))
    with app.app_context():
        from crowd_app.app import get_db
        n = get_db().execute("SELECT COUNT(*) FROM responses").fetchone()[0]
    check("niente salvato quando la validazione fallisce", n == 0)

    # 6. risposta valida: due famiglie, tre occorrenze, maschera piena
    r = post(s0, {**ALL_NO, "COLOR": "1", "LAYOUT": "1",
                  "sub": ["COLOR_ICA", "LAYOUT_OVL", "LAYOUT_OTHER"],
                  "grain_COLOR_ICA": "PAR", "grain_LAYOUT_OVL": "ELM",
                  "grain_LAYOUT_OTHER": "IMG",
                  "other_LAYOUT": "le due barre si toccano",
                  "mask": FULL_MASK, "accuracy": "2"})
    check("risposta valida accettata", r.status_code in (302, 303))
    with app.app_context():
        from crowd_app.app import get_db
        db = get_db()
        resp = db.execute("SELECT * FROM responses").fetchone()
        occ = db.execute("SELECT * FROM occurrences ORDER BY subtype").fetchall()
    check("famiglie salvate", resp["COLOR"] == 1 and resp["LAYOUT"] == 1
          and resp["UNREQ"] == 0 and resp["accuracy"] == 2)
    check("posizione nella sessione salvata (effetto fatica)", resp["seq"] == s0)
    check("3 occorrenze con grana",
          [(o["subtype"], o["grain"]) for o in occ] ==
          [("COLOR_ICA", "PAR"), ("LAYOUT_OTHER", "IMG"), ("LAYOUT_OVL", "ELM")])
    check("testo di Other salvato",
          any(o["other_text"] == "le due barre si toccano" for o in occ))
    check("maschera piena = copertura 1.0", mask_coverage(resp["mask"]) == 1.0)

    # 7. una maschera non valida non blocca il rater, viene azzerata
    r = post(gold_seq[1], dict(ALL_NO, mask="non-esadecimale"))
    with app.app_context():
        from crowd_app.app import get_db
        row = get_db().execute("SELECT mask FROM responses WHERE seq=?",
                               (gold_seq[1],)).fetchone()
    check("maschera non valida -> vuota", mask_coverage(row["mask"]) == 0.0)
    check("tutto No -> nessuna occorrenza", r.status_code in (302, 303))

    # 8. controllo di attenzione: NOACT/Nothing changed è l'unica risposta giusta
    post(check_seq, dict(ALL_NO, NOACT="1", sub="NOACT_NMA"))
    with app.app_context():
        from crowd_app.app import get_db
        db = get_db()
        row = db.execute("SELECT * FROM responses WHERE seq=?", (check_seq,)).fetchone()
        subs = {o["subtype"] for o in db.execute(
            "SELECT subtype FROM occurrences WHERE pair_id=?", (row["pair_id"],))}
        grain = [o["grain"] for o in db.execute(
            "SELECT grain FROM occurrences WHERE subtype='NOACT_NMA'")]
    from crowd_app.app import check_verdict
    check("controllo di attenzione superato", check_verdict(row, subs) == 1)
    check("grana unica riempita d'ufficio (NOACT_NMA -> IMG)", grain == ["IMG"])

    # 9. finito il blocco: offerta del blocco opzionale, poi rifiuto
    for seq in gold_seq[2:]:
        post(seq, ALL_NO)
    r = c.get(f"/r/{token}", follow_redirects=True)
    check("blocco finito -> offerta di altre coppie",
          "altre" in r.get_data(as_text=True).lower())
    c.post(f"/r/{token}/more")
    with app.app_context():
        from crowd_app.app import get_db
        n = get_db().execute("SELECT COUNT(*) FROM assignments WHERE token=?",
                             (token,)).fetchone()[0]
    check(f"blocco opzionale = +{config.EXTRA_BLOCK} coppie",
          n == config.PAIRS_PER_RATER + 1 + config.EXTRA_BLOCK)
    r = c.post(f"/r/{token}/stop")
    check("rifiuto -> pagina finale", "Grazie" in r.get_data(as_text=True))
    with app.app_context():
        from crowd_app.app import get_db
        rr = get_db().execute("SELECT blocks, stopped FROM raters WHERE token=?",
                              (token,)).fetchone()
    check("rifiuto: blocks = blocchi assegnati (2), stopped = 1",
          rr["blocks"] == 2 and rr["stopped"] == 1)
    r = c.get(f"/r/{token}", follow_redirects=True)
    # il modulo dell'offerta, non la parola "altre": dal 30 ottobre la frase
    # pie-DELETE del riquadro sotto la richiesta la contiene
    check("dopo il rifiuto nessuna nuova offerta",
          f"/r/{token}/more" not in r.get_data(as_text=True))

    # 10. admin
    check("admin senza chiave -> 403", c.get("/admin/export").status_code == 403)
    exp = c.get(f"/admin/export?key={KEY}").get_data(as_text=True).splitlines()
    check("export: intestazione con radici nuove e maschera",
          all(f in exp[0] for f in tx.FAMILY_CODES)
          and "mask_coverage" in exp[0] and "check_passed" in exp[0])
    check("export: una riga per giudizio", len(exp) - 1 == config.PAIRS_PER_RATER + 1)
    hdr = exp[0].split(",")
    dev = {(row.split(",")[hdr.index("vw")], row.split(",")[hdr.index("touch")])
           for row in exp[1:]}
    check("export: dispositivo del giudizio (vw, touch)", dev == {("390", "1")})
    from crowd_app.app import integrity_flag
    rd = list(csv.DictReader(io.StringIO("\n".join(exp))))
    check("export: indice di integrità dei dati coerente coi sottotipi",
          all(int(e["data_integrity"]) == integrity_flag(e["subtypes"].split("|"))
              for e in rd)
          and integrity_flag({"LAYOUT_VAL"}) == 1
          and integrity_flag({"COLOR_ICA", "TEXT_COR"}) == 0)
    occ_csv = c.get(f"/admin/occurrences?key={KEY}").get_data(as_text=True).splitlines()
    check("export occorrenze: 4 righe (3 + il controllo)", len(occ_csv) - 1 == 4)
    tax_csv = c.get(f"/admin/taxonomy?key={KEY}").get_data(as_text=True).splitlines()
    check("export tassonomia: 29 sottotipi", len(tax_csv) - 1 == 29)
    status = c.get(f"/admin/status?key={KEY}").get_data(as_text=True)
    check("status separa gold e controlli",
          f"risposte gold: {config.PAIRS_PER_RATER}" in status
          and "controlli di attenzione: 1" in status)
    check("status: rater che hanno finito il blocco base",
          "finito il blocco base: main=1 pilot=0" in status)
    import csv as _csv
    import io as _io
    raters = list(_csv.DictReader(_io.StringIO(
        c.get(f"/admin/raters?key={KEY}").get_data(as_text=True))))
    check("raters: controllo superato 1/1",
          (raters[0]["checks_passed"], raters[0]["checks_done"]) == ("1", "1"))
    check("raters: blocks e stopped esportati",
          (raters[0]["blocks"], raters[0]["stopped"]) == ("2", "1"))

    # 11. secondo rater: breadth-first, prende coppie diverse dal primo
    c2 = app.test_client()
    r = c2.post("/", follow_redirects=False)
    tok2 = r.headers["Location"].rstrip("/").split("/")[-1]
    with app.app_context():
        from crowd_app.app import get_db
        mine = {i["pair_id"] for i in items if i["kind"] == "gold"}
        rows2 = get_db().execute(
            "SELECT a.pair_id, p.chart_type, p.category, p.method FROM assignments a "
            "JOIN pairs p USING (pair_id) WHERE a.token=? AND p.kind='gold'",
            (tok2,)).fetchall()
        theirs = {r["pair_id"] for r in rows2}
    check("breadth-first: il 2o rater evita le coppie già giudicate",
          not (mine & theirs))
    cells = {(i["chart_type"], i["category"], i["method"]) for i in gold}
    cells |= {(r["chart_type"], r["category"], r["method"]) for r in rows2}
    check("scacchiera complementare: 2 rater coprono le 24 celle", len(cells) == 24)

    # 11b. migrazione: un DB creato prima del 2026-10-01 (raters senza
    #      `stopped`) riceve la colonna all'avvio, senza perdere i rater
    import sqlite3
    from crowd_app.app import init_db
    old_path, config.DB_PATH = config.DB_PATH, os.path.join(TMP, "old.db")
    db = sqlite3.connect(config.DB_PATH)
    db.execute("CREATE TABLE raters (token TEXT PRIMARY KEY, pilot INTEGER, "
               "blocks INTEGER DEFAULT 1, created TEXT)")
    db.execute("INSERT INTO raters VALUES ('vecchio', 0, 3, '2026-09-30')")
    db.execute("CREATE TABLE responses (token TEXT, pair_id TEXT, seq INTEGER, "
               "seconds REAL, created TEXT, PRIMARY KEY (token, pair_id))")
    db.execute("INSERT INTO responses VALUES ('vecchio', 'p', 0, 90, '2026-10-05')")
    db.commit()
    db.close()
    init_db()
    db = sqlite3.connect(config.DB_PATH)
    cols = [r[1] for r in db.execute("PRAGMA table_info(raters)")]
    row = db.execute("SELECT blocks, stopped FROM raters").fetchone()
    old_resp = db.execute("SELECT seconds, vw, touch FROM responses").fetchone()
    db.close()
    config.DB_PATH = old_path
    check("migrazione: colonna stopped aggiunta, rater conservato",
          "stopped" in cols and row == (3, 0))
    check("migrazione: vw e touch aggiunti, risposta conservata (vuoti)",
          old_resp == (90, None, None))

    # 11c. disegno intero (docs/DECISIONE_CROWD.md): k x pool / Q utenti che
    #      finiscono il blocco base portano OGNI coppia del pool a k giudizi
    from crowd_app.app import assign_block, _coverage
    users = config.TARGET_JUDGMENTS * pool_size() / config.PAIRS_PER_RATER
    old_path, config.DB_PATH = config.DB_PATH, os.path.join(TMP, "design.db")
    init_db()
    db = sqlite3.connect(config.DB_PATH)
    db.row_factory = sqlite3.Row
    step = pool_size() // config.PAIRS_PER_RATER   # utenti per +1 giudizio
    k = config.TARGET_JUDGMENTS
    per_stage = config.POOL_STAGE * k // config.PAIRS_PER_RATER
    covs, partial = [], None
    for i in range(int(users) + 2 * step):
        assign_block(db, f"u{i}", 0, config.PAIRS_PER_RATER, with_check=True)
        db.execute("INSERT INTO responses (token, pair_id, seq) "
                   "SELECT token, pair_id, seq FROM assignments WHERE token=?",
                   (f"u{i}",))
        if i + 1 == 2 * per_stage:
            partial = _coverage(db, "responses")
        if i + 1 in (int(users), int(users) + 2 * step):
            covs.append(_coverage(db, "responses"))
    db.close()
    config.DB_PATH = old_path
    check(f"scaglioni: {2 * per_stage} utenti -> {2 * config.POOL_STAGE} coppie "
          f"complete a {k} giudizi, le altre ancora intatte",
          partial == {c: n for c, n in
                      {0: pool_size() - 2 * config.POOL_STAGE,
                       k: 2 * config.POOL_STAGE}.items() if n})
    check(f"{users:g} utenti x {config.PAIRS_PER_RATER} coppie: tutte le "
          f"{pool_size()} coppie a {k} giudizi",
          users == int(users) and covs[0] == {k: pool_size()})
    check(f"{2 * step} utenti in più: tutte le coppie a {k + 2} giudizi",
          covs[1] == {k + 2: pool_size()})

    # 11d. giudizi in arrivo: le sessioni aperte contano per lo scaglione,
    #      quelle scadute (oltre PENDING_HOURS) no
    from crowd_app.app import open_pool
    config.DB_PATH = os.path.join(TMP, "pending.db")
    init_db()
    db = sqlite3.connect(config.DB_PATH)
    db.row_factory = sqlite3.Row
    for i in range(per_stage):
        db.execute("INSERT INTO raters (token, pilot, blocks, created) "
                   "VALUES (?, 0, 1, datetime('now'))", (f"p{i}",))
        assign_block(db, f"p{i}", 0, config.PAIRS_PER_RATER, with_check=True)
    opened = open_pool(db)
    db.execute("UPDATE raters SET created = datetime('now', ?)",
               (f"-{config.PENDING_HOURS + 1} hours",))
    expired = open_pool(db)
    db.close()
    config.DB_PATH = old_path
    check("scaglioni: sessioni in corso aprono lo scaglione successivo",
          opened == 2 * config.POOL_STAGE)
    check(f"scaglioni: dopo {config.PENDING_HOURS} h senza risposta lo "
          "scaglione torna a riempirsi", expired == config.POOL_STAGE)

    # 11e. canale di reclutamento (?src=): il link porta l'etichetta, il rater
    #      nasce dal POST del consenso, quindi deve passare per la sessione e
    #      sopravvivere al cambio lingua, che riscrive la query string
    from crowd_app.app import clean_src
    check("clean_src normalizza, filtra e tronca",
          clean_src("DIAG-Mail!") == "diag-mail"
          and clean_src(" VIS 2026 ") == "vis2026"
          and clean_src(None) == "" and len(clean_src("x" * 50)) == 24)
    config.DB_PATH = os.path.join(TMP, "src.db")
    init_db()
    c_src = app.test_client()
    c_src.get("/?src=DIAG-Mail!")
    c_src.get("/?lang=en")
    c_src.post("/", follow_redirects=False)
    app.test_client().post("/", follow_redirects=False)      # link nudo
    db = sqlite3.connect(config.DB_PATH)
    srcs = sorted(r[0] for r in db.execute("SELECT src FROM raters"))
    db.close()
    raters_csv = c_src.get(f"/admin/raters?key={KEY}").get_data(as_text=True)
    export_hdr = c_src.get(f"/admin/export?key={KEY}").get_data(
        as_text=True).splitlines()[0].split(",")
    status_txt = c_src.get(f"/admin/status?key={KEY}").get_data(as_text=True)
    config.DB_PATH = old_path
    check("src dal link sopravvive al cambio lingua, link nudo = vuoto",
          srcs == ["", "diag-mail"])
    check("raters.csv ha la colonna src col valore pulito",
          csv.DictReader(io.StringIO(raters_csv)).fieldnames[2] == "src"
          and "diag-mail" in raters_csv)
    check("export.csv ha la colonna src", "src" in export_hdr)
    check("status conta i rater per canale",
          "canale (main, entrati)" in status_txt
          and "diag-mail" in status_txt)

    # 11f. migrazione: un DB nato prima dell'11 nov 2026 non ha `src`
    config.DB_PATH = os.path.join(TMP, "src_migr.db")
    db = sqlite3.connect(config.DB_PATH)
    db.execute("CREATE TABLE raters (token TEXT PRIMARY KEY, pilot INTEGER, "
               "blocks INTEGER DEFAULT 1, created TEXT, "
               "stopped INTEGER DEFAULT 0)")
    db.execute("INSERT INTO raters (token, pilot, created) "
               "VALUES ('old', 0, datetime('now'))")
    db.commit()
    db.close()
    init_db()
    db = sqlite3.connect(config.DB_PATH)
    db.row_factory = sqlite3.Row
    old_rater = db.execute("SELECT * FROM raters WHERE token='old'").fetchone()
    db.close()
    config.DB_PATH = old_path
    check("migrazione: colonna src aggiunta, rater conservato (vuoto)",
          old_rater is not None and (old_rater["src"] or "") == "")

    # 12. lo strumento non deve divergere dal documento della tassonomia
    doc_path = os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "docs", "TASSONOMIA_ERRORI.md")
    if os.path.exists(doc_path):
        import re
        doc = open(doc_path, encoding="utf-8").read()
        sec = doc[doc.index("## 4. Le famiglie"):doc.index("## 5. Regole di codifica")]
        pairs = re.findall(r"^\| ([A-Z]+_[A-Z]+) \| ([^|]+?) \|", sec, re.M)
        labels = {c: l.strip() for c, l in pairs}
        code_labels = {t[0]: t[1] for f in tx.FAMILIES for t in f["subtypes"]}
        check("doc e strumento: stessi 29 sottotipi",
              set(labels) == set(tx.SUBTYPE_CODES))
        check("doc e strumento: stesse etichette EN", labels == code_labels)
        check("doc e strumento: stesse domande di famiglia",
              re.findall(r"Domanda(?: invariata)?: \*(.+?)\*", sec) ==
              [f["question_en"] for f in tx.FAMILIES])

    # 13. judge via API OpenAI (--backend openai): richiesta ben formata, schema v3,
    #     costo contato. Client finto: nessuna rete, nessun credito speso.
    import json as _json
    from PIL import Image as _Image
    import evaluate_outputs as ev

    seen = {}

    def _obj(**kw):
        return type("O", (), kw)()

    class _FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kw):
                    seen.clear(); seen.update(kw)
                    body = _json.dumps({"executed": True, "accuracy": 3,
                                        "confidence_tier": "PASS_LIKELY"})
                    return _obj(
                        choices=[_obj(message=_obj(content=body))],
                        usage=_obj(prompt_tokens=30000, completion_tokens=600,
                                   prompt_tokens_details=_obj(cached_tokens=29000),
                                   completion_tokens_details=_obj(reasoning_tokens=500)))

    ev_client, ev.openai_client = ev.openai_client, lambda: _FakeClient()
    ev.SPEND.update(calls=0, tok_in=0, cached=0, tok_out=0, cost=0.0)
    im = _Image.new("RGB", (64, 48), "white")
    shot = {"user_text": "esempio", "images": [im, im],
            "assistant_text": '{"executed": false}'}
    row = {"category": "DELETE", "chart_type": "bar", "prompt_text": "remove one bar"}
    verdict = ev.judge_openai(im, im, row, "gpt-5.6-terra", "v3", [shot],
                              effort="low", detail="high")
    ev.openai_client = ev_client

    msgs = seen.get("messages", [])
    last = msgs[-1]["content"] if msgs else []
    check("judge openai: esempi in testa, coppia in coda (prefisso in cache)",
          len(msgs) == 3 and msgs[0]["role"] == "user"
          and msgs[1]["role"] == "assistant" and msgs[2]["role"] == "user")
    check("judge openai: 1 testo + 2 immagini nell'ultimo messaggio",
          [b["type"] for b in last] == ["text", "image_url", "image_url"])
    check("judge openai: detail propagato, data-URI PNG",
          all(b["image_url"]["detail"] == "high"
              and b["image_url"]["url"].startswith("data:image/png;base64,")
              for b in last[1:]))
    check("judge openai: JSON forzato, reasoning_effort passato, niente temperature",
          seen.get("response_format") == {"type": "json_object"}
          and seen.get("reasoning_effort") == "low" and "temperature" not in seen)
    check("judge openai: verdetto normalizzato sullo schema v3",
          verdict["confidence_tier"] == "PASS_LIKELY"
          and set(verdict.get("families", {})) == set(tx.FAMILY_CODES)
          and verdict.get("occurrences") == [])
    # (30000 - 29000) x 2,00 + 29000 x 0,20 + 600 x 12,00, per 1M token
    check("judge openai: costo contato sui token veri (0,015 $ per coppia)",
          abs(ev.SPEND["cost"] - 0.015) < 1e-9 and ev.SPEND["calls"] == 1
          and ev.SPEND["cached"] == 29000)
    check("judge openai: prezzi in una copia sola, nel modulo che spende",
          "gpt-5.6-terra" in ev.OPENAI_PRICES
          and __import__("probe_costi_api").PRICES is ev.OPENAI_PRICES)

    # 14. registro delle run: una riga per esperimento, con il commit che l'ha prodotta
    import registro
    reg_path, registro.PATH = registro.PATH, os.path.join(TMP, "registro.csv")
    registro.append("prova", "smoke_test.py", "nessuna", n_item=7, costo_usd=1.5,
                    note="riga di prova", modello="m", chiave_inesistente="scartata")
    registro.append("prova", "smoke_test.py", "nessuna", costo_usd=0.25)
    righe = registro.leggi()
    with open(registro.PATH, encoding="utf-8") as f:
        hdr = next(_csv.reader(f))
    registro.PATH = reg_path
    check("registro: intestazione stabile e campi attesi",
          hdr == registro.CAMPI and "costo_usd" in hdr and "commit" in hdr)
    check("registro: due run due righe, valori e nota conservati",
          len(righe) == 2 and righe[0]["n_item"] == "7"
          and righe[0]["note"] == "riga di prova" and righe[0]["modello"] == "m")
    check("registro: chiavi non previste scartate, niente colonne a sorpresa",
          set(righe[0]) == set(registro.CAMPI))
    check("registro: data e commit scritti da soli",
          len(righe[0]["quando"]) == 16 and righe[0]["quando"][4] == "-"
          and righe[0]["commit"] != "")
    check("registro: i totali sommano i costi",
          abs(sum(float(r["costo_usd"] or 0) for r in righe) - 1.75) < 1e-9)
    if os.path.exists(reg_path):
        with open(reg_path, encoding="utf-8") as f:
            check("registro vero: intestazione allineata al codice",
                  next(_csv.reader(f)) == registro.CAMPI)

    bad = [lbl for lbl, ok in checks if not ok]
    print(f"\n{len(checks) - len(bad)}/{len(checks)} controlli passati")
    if bad:
        print("FALLITI:", *bad, sep="\n  - ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

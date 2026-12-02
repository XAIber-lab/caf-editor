"""Crowd app per la validazione del judge (Fase 1).

Protocollo 2026-07-17 (meeting): UN link pubblico per tutti i rater (niente
token pre-generati: il rater nasce al click su "Accetto" e riceve il suo link
personale di ripresa), assegnazione BREADTH-FIRST (sempre le coppie col minor
numero di giudizi, variando le 24 celle encoding x operazione x shot dentro il
blocco), 3 giudizi per coppia come obiettivo.

Rework 2026-09-28 (sync nel gruppo + chiusura della tassonomia):
  - tassonomia v2 da `taxonomy.py`: radici parlanti (NOACT, OVERGEN, UNREQ,
    COLOR, LAYOUT, LGND, TEXT, QUALITY), 29 sottotipi, grana IMG/ELM/PAR;
  - a ogni famiglia Yes si aprono le checkbox dei sottotipi, e a ogni
    sottotipo spuntato la grana. Una riga in `occurrences` per occorrenza;
  - localizzazione col PENNELLO (non più riquadri): maschera 32x32 sull'AFTER,
    salvata come 256 caratteri esadecimali;
  - un controllo di attenzione per blocco (coppia con AFTER = BEFORE, l'unica
    risposta corretta è NOACT / Nothing changed);
  - blocchi opzionali: finito il blocco base, "vuoi farne altre N?".

Correzioni dopo la dry run simulata (2026-10-01):
  - un errore di validazione non azzera più la scheda: il browser controlla
    sottotipi e grana prima dell'invio, e se il server rifiuta comunque la
    pagina torna con le risposte già date (e il cronometro non riparte);
  - il consenso annuncia le schermate vere del blocco base (coppie + controllo);
  - "No, ho finito" alza `raters.stopped` invece di portare `blocks` al massimo:
    `blocks` conta i blocchi davvero assegnati, quindi misura l'accettazione
    dei blocchi opzionali.

DB: `data/crowd_v2.db` (nuovo file: lo schema v1 non è compatibile).

Avvio locale:  flask --app crowd_app.app run    (dalla root del repo)
Deploy:        DEPLOY_PYTHONANYWHERE.md
"""
import csv
import os
import random
import re
import secrets
import sqlite3
import time

from flask import (Flask, Response, abort, g, redirect, render_template,
                   request, session, url_for)

from . import config
from . import taxonomy as tx
from .i18n import ACCURACY_SCALE, DEMOGRAPHICS, LANGS, UI

app = Flask(__name__)
app.secret_key = config.FLASK_SECRET

DEMO_VALUES = {field: [v for v, _lbl in options]
               for field, _q, options in DEMOGRAPHICS}
MASK_HEX_LEN = config.MASK_GRID * config.MASK_GRID // 4
MASK_RE = re.compile(r"^[0-9a-f]{%d}$" % MASK_HEX_LEN)
EMPTY_MASK = "0" * MASK_HEX_LEN


# ---------------------------------------------------------------- lingua ---
@app.before_request
def pick_lang():
    lang = request.args.get("lang")
    if lang in LANGS:
        session["lang"] = lang


def cur_lang():
    return session.get("lang", "it")


# ------------------------------------------------------------- canale -----
SRC_RE = re.compile(r"[^a-z0-9_-]")
SRC_MAX = 24


def clean_src(raw):
    """Normalizza il canale di reclutamento preso da `?src=`: minuscolo, solo
    [a-z0-9_-], troncato. È un'etichetta che finisce in un CSV e in una tabella
    del paper, non un identificatore: quello che non rientra si butta."""
    if not raw:
        return ""
    return SRC_RE.sub("", str(raw).strip().lower())[:SRC_MAX]


@app.before_request
def remember_src():
    """Il canale arriva nel link (`/?src=diag`) ma il rater nasce dal POST del
    consenso, e il cambio lingua riscrive la query string: si tiene in sessione,
    come la lingua, e si legge al momento in cui si crea il rater."""
    src = clean_src(request.args.get("src"))
    if src:
        session["src"] = src


@app.context_processor
def inject_i18n():
    lang = cur_lang()
    return {"lang": lang, "t": lambda key: UI[key][lang]}


# ------------------------------------------------------------------ db -----
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(config.DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


FAMILY_COLS = ",\n    ".join(f"{c} INTEGER" for c in tx.FAMILY_CODES)

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS pairs (
    pair_id TEXT PRIMARY KEY, chart_type TEXT, category TEXT, method TEXT,
    total_elements TEXT, target_id TEXT, prompt_text TEXT,
    before_img TEXT, after_img TEXT,
    kind TEXT NOT NULL DEFAULT 'gold',           -- 'gold' | 'check'
    rank INTEGER);                               -- ordine del pool attivo
CREATE TABLE IF NOT EXISTS raters (
    token TEXT PRIMARY KEY, pilot INTEGER, blocks INTEGER DEFAULT 1,
    created TEXT, stopped INTEGER DEFAULT 0,     -- stopped: "No, ho finito"
    src TEXT DEFAULT '');                        -- canale di reclutamento (?src=)
CREATE TABLE IF NOT EXISTS assignments (
    token TEXT, seq INTEGER, pair_id TEXT, block INTEGER DEFAULT 0,
    PRIMARY KEY (token, seq));
CREATE TABLE IF NOT EXISTS responses (
    token TEXT, pair_id TEXT, seq INTEGER,
    {FAMILY_COLS},
    accuracy INTEGER, mask TEXT, comment TEXT, lang TEXT,
    seconds REAL, created TEXT,
    vw INTEGER, touch INTEGER,                   -- larghezza viewport (px CSS), touch 0/1
    PRIMARY KEY (token, pair_id));
CREATE TABLE IF NOT EXISTS occurrences (
    token TEXT, pair_id TEXT, family TEXT, subtype TEXT, grain TEXT,
    other_text TEXT,
    PRIMARY KEY (token, pair_id, subtype));
CREATE TABLE IF NOT EXISTS demographics (
    token TEXT PRIMARY KEY, gender TEXT, age TEXT, education TEXT,
    vis_knowledge TEXT, ai_knowledge TEXT, cvd TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS final_comments (
    token TEXT PRIMARY KEY, comment TEXT, created TEXT);
CREATE INDEX IF NOT EXISTS ix_pairs_rank ON pairs (rank);
CREATE INDEX IF NOT EXISTS ix_resp_pair ON responses (pair_id);
CREATE INDEX IF NOT EXISTS ix_occ_pair ON occurrences (pair_id);
"""


def _ranked(rows):
    """Ordina le coppie gold a giro fra le 24 celle (encoding x operazione x
    shot), mescolando dentro la cella con seed 42: così QUALUNQUE prefisso di
    questo ordine è un campione bilanciato. È l'ordine che definisce il pool
    attivo (config.POOL_SIZE), cioè su quante coppie concentrare i giudizi."""
    rng = random.Random(42)
    cells = {}
    for r in rows:
        cells.setdefault((r["chart_type"], r["category"], r["method"]), []).append(r)
    for v in cells.values():
        rng.shuffle(v)
    order, keys = [], sorted(cells)
    while any(cells[k] for k in keys):
        for k in keys:
            if cells[k]:
                order.append(cells[k].pop())
    return order


def init_db():
    """Crea lo schema, carica le coppie gold (con il loro rank) e genera i
    controlli di attenzione (copie gold con AFTER = BEFORE, deterministiche)."""
    db = sqlite3.connect(config.DB_PATH)
    db.executescript(SCHEMA)
    # DB creati prima del 2026-10-01 non hanno `stopped`: si aggiunge, a 0.
    if "stopped" not in {r[1] for r in db.execute("PRAGMA table_info(raters)")}:
        db.execute("ALTER TABLE raters ADD COLUMN stopped INTEGER DEFAULT 0")
    # ...e prima del 2026-10-08 non hanno il dispositivo del giudizio.
    have = {r[1] for r in db.execute("PRAGMA table_info(responses)")}
    for col in ("vw", "touch"):
        if col not in have:
            db.execute(f"ALTER TABLE responses ADD COLUMN {col} INTEGER")
    # ...e prima del 2026-11-11 non hanno il canale di reclutamento.
    if "src" not in {r[1] for r in db.execute("PRAGMA table_info(raters)")}:
        db.execute("ALTER TABLE raters ADD COLUMN src TEXT DEFAULT ''")
        db.execute("UPDATE raters SET src='' WHERE src IS NULL")
    if not db.execute("SELECT COUNT(*) FROM pairs").fetchone()[0]:
        with open(config.GOLD_CSV, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        db.executemany(
            "INSERT INTO pairs (pair_id, chart_type, category, method, "
            "total_elements, target_id, prompt_text, before_img, after_img, "
            "kind, rank) VALUES (:pair_id,:chart_type,:category,:method,"
            ":total_elements,:target_id,:prompt_text,:before_img,:after_img,"
            "'gold',:rank)",
            [dict(r, rank=i) for i, r in enumerate(_ranked(rows))])
        picks = random.Random(42).sample(rows, min(config.N_CHECK_PAIRS, len(rows)))
        db.executemany(
            "INSERT INTO pairs (pair_id, chart_type, category, method, "
            "total_elements, target_id, prompt_text, before_img, after_img, kind) "
            "VALUES (:pair_id,:chart_type,:category,:method,:total_elements,"
            ":target_id,:prompt_text,:before_img,:after_img,'check')",
            [dict(r, pair_id="check_" + r["pair_id"], after_img=r["before_img"])
             for r in picks])
        db.execute("UPDATE pairs SET rank=NULL WHERE kind='check'")
    db.commit()
    db.close()


with app.app_context():
    if os.path.exists(config.GOLD_CSV):
        init_db()


# -------------------------------------------------------------- helpers ----
def pool_size():
    """Quante coppie gold sono attive. Concentrare i giudizi su un pool più
    piccolo è l'unico modo di arrivare a TARGET_JUDGMENTS per coppia con pochi
    rater: 40 rater x 8 coppie = 320 giudizi, che sparsi su 432 coppie danno
    0,74 giudizi per coppia e ZERO coppie utilizzabili. Vedi
    `docs/DIMENSIONAMENTO_CROWD.md`. Si allarga cambiando config.POOL_SIZE."""
    return config.POOL_SIZE or 10 ** 9


# Stato di ogni coppia gold con rank < :top. n_eff = giudizi dati + giudizi in
# arrivo (assegnazioni senza risposta di sessioni aperte da meno di
# PENDING_HOURS ore): chi abbandona smette di contare e la coppia torna libera.
PAIR_STATS = """
SELECT p.pair_id, p.rank, p.chart_type, p.category, p.method,
       p.chart_type || '/' || p.category || '/' || p.method AS cell,
       COALESCE(r.n, 0) AS n_resp, COALESCE(a.n, 0) AS n_asg,
       COALESCE(r.n, 0) + COALESCE(f.n, 0) AS n_eff
FROM pairs p
LEFT JOIN (SELECT pair_id, COUNT(*) AS n FROM responses GROUP BY pair_id) r
  USING (pair_id)
LEFT JOIN (SELECT pair_id, COUNT(*) AS n FROM assignments GROUP BY pair_id) a
  USING (pair_id)
LEFT JOIN (SELECT asg.pair_id, COUNT(*) AS n FROM assignments asg
           JOIN raters ra ON ra.token = asg.token
           WHERE ra.created > datetime('now', :fresh)
             AND NOT EXISTS (SELECT 1 FROM responses x WHERE
                             x.token = asg.token AND x.pair_id = asg.pair_id)
           GROUP BY asg.pair_id) f
  USING (pair_id)
WHERE p.kind = 'gold' AND p.rank < :top
"""


def pair_stats(db, top, ordered=False):
    """Righe di PAIR_STATS; `ordered` = ordine breadth-first (meno giudizi
    contando quelli in arrivo, poi meno giudizi dati, meno assegnazioni, caso)."""
    sql = PAIR_STATS + (" ORDER BY n_eff, n_resp, n_asg, RANDOM()" if ordered else "")
    return db.execute(sql, {"fresh": f"-{config.PENDING_HOURS} hours",
                            "top": top}).fetchall()


def open_pool(db):
    """Pool a scaglioni (decisione dell'8 ottobre): si aprono POOL_STAGE
    coppie alla volta, sempre un prefisso di `rank` (bilanciato sulle 24
    celle), e lo scaglione successivo si apre solo quando ogni coppia aperta
    ha TARGET_JUDGMENTS giudizi, contando quelli in arrivo. Se il
    reclutamento si ferma prima di POOL_SIZE, resta un insieme di coppie
    complete e bilanciato invece di tante coppie a meta'
    (`python crowd_sim_reclutamento.py`). Con POOL_STAGE = None, pool fisso."""
    full = pool_size()
    step = config.POOL_STAGE or full
    top = min(step, full)
    while top < full and all(r["n_eff"] >= config.TARGET_JUDGMENTS
                             for r in pair_stats(db, top)):
        top = min(top + step, full)
    return top


def complete_block(rows, already):
    """Blocco base completo (Q = 12, docs/DECISIONE_CROWD.md): una coppia per
    encoding x operazione, shot 6/6 a scacchiera. Delle due scacchiere
    complementari prende quella con meno giudizi (poi meno assegnazioni)
    sulle sue 12 celle: due rater consecutivi coprono le 24 celle una volta,
    e chi abbandona viene compensato. Dentro la cella la coppia e' la prima di
    `rows`, gia' in ordine breadth-first. Ordine di presentazione casuale."""
    encs = sorted({r["chart_type"] for r in rows})
    ops = sorted({r["category"] for r in rows})
    shots = sorted({r["method"] for r in rows})
    if len(shots) != 2:
        return []
    boards = [{(e, o): shots[(i + j + flip) % 2]
               for i, e in enumerate(encs) for j, o in enumerate(ops)}
              for flip in (0, 1)]

    def load(board):
        cells = {(e, o, s) for (e, o), s in board.items()}
        mine = [r for r in rows
                if (r["chart_type"], r["category"], r["method"]) in cells]
        return (sum(r["n_resp"] for r in mine), sum(r["n_asg"] for r in mine),
                random.random())

    board = min(boards, key=load)
    chosen = []
    for e, o in board:
        for r in rows:
            if (r["chart_type"], r["category"], r["method"]) == (e, o, board[e, o]) \
                    and r["pair_id"] not in already:
                chosen.append(r["pair_id"])
                break
    random.shuffle(chosen)
    return chosen


def assign_block(db, token, block, size, with_check):
    """Aggiunge `size` coppie gold dello scaglione aperto (`open_pool`),
    breadth-first (`pair_stats`).
    Il blocco base, se ha una coppia per encoding x operazione, e' un blocco
    completo (`complete_block`); gli altri variano le celle encoding x
    operazione x shot dentro il blocco. Se `with_check`, inserisce un
    controllo di attenzione in mezzo al blocco."""
    already = {r["pair_id"] for r in db.execute(
        "SELECT pair_id FROM assignments WHERE token=?", (token,))}
    rows = pair_stats(db, open_pool(db), ordered=True)
    chosen = []
    if block == 0 and size == len({(r["chart_type"], r["category"]) for r in rows}):
        chosen = complete_block(rows, already)
        already |= set(chosen)
    cells = {}
    for pid in chosen:
        cell = next(r["cell"] for r in rows if r["pair_id"] == pid)
        cells[cell] = cells.get(cell, 0) + 1
    cap = 1
    while len(chosen) < size and cap <= size:
        for row in rows:
            if len(chosen) == size:
                break
            if row["pair_id"] in already or cells.get(row["cell"], 0) >= cap:
                continue
            chosen.append(row["pair_id"])
            already.add(row["pair_id"])
            cells[row["cell"]] = cells.get(row["cell"], 0) + 1
        cap += 1
    if with_check and len(chosen) >= 3:
        check = db.execute(
            "SELECT pair_id FROM pairs WHERE kind='check' "
            "AND pair_id NOT IN (SELECT pair_id FROM assignments WHERE token=?) "
            "ORDER BY RANDOM() LIMIT 1", (token,)).fetchone()
        if check:                       # mai in prima né in ultima posizione
            chosen.insert(random.randint(1, len(chosen) - 1), check["pair_id"])
    start = db.execute("SELECT COUNT(*) FROM assignments WHERE token=?",
                       (token,)).fetchone()[0]
    db.executemany("INSERT INTO assignments VALUES (?,?,?,?)",
                   [(token, start + i, pid, block)
                    for i, pid in enumerate(chosen)])
    return len(chosen)


def rater_or_404(token):
    row = get_db().execute("SELECT * FROM raters WHERE token=?", (token,)).fetchone()
    if row is None:
        abort(404)
    return row


def my_items(token):
    return get_db().execute(
        "SELECT a.seq, a.block, p.* FROM assignments a JOIN pairs p USING (pair_id) "
        "WHERE a.token=? ORDER BY a.seq", (token,)).fetchall()


def next_seq(token):
    """Prima coppia assegnata senza risposta per questo rater, None se finito."""
    row = get_db().execute(
        "SELECT MIN(a.seq) AS s FROM assignments a WHERE a.token=? "
        "AND a.pair_id NOT IN (SELECT pair_id FROM responses WHERE token=?)",
        (token, token)).fetchone()
    return row["s"]


def has_demographics(token):
    return get_db().execute("SELECT 1 FROM demographics WHERE token=?",
                            (token,)).fetchone() is not None


def clean_mask(raw):
    """Maschera del pennello: griglia MASK_GRID x MASK_GRID sull'AFTER,
    normalizzata, serializzata in esadecimale. Input non valido -> vuota."""
    raw = (raw or "").strip().lower()
    return raw if MASK_RE.match(raw) else EMPTY_MASK


def mask_coverage(mask):
    """Frazione di celle segnate, 0-1 (per l'export e per i controlli)."""
    if not mask or mask == EMPTY_MASK:
        return 0.0
    return bin(int(mask, 16)).count("1") / (config.MASK_GRID ** 2)


def parse_occurrences(form, families):
    """Legge sottotipi e grana dal form. Ritorna (occorrenze, errore) dove
    errore è None oppure la chiave i18n del messaggio da mostrare.

    Regole: ogni famiglia a Yes vuole almeno un sottotipo (o "Other" con
    testo); ogni sottotipo spuntato vuole una grana fra quelle ammesse."""
    picked = set(form.getlist("sub"))
    occ = []
    for fam, yes in families.items():
        subs = {s for s in picked if tx.SUBTYPE_FAMILY.get(s) == fam
                or s == fam + "_OTHER"}
        if not yes:
            continue                     # famiglia a No: i sottotipi si ignorano
        if not subs:
            return [], "error_subtype"
        for sub in sorted(subs):
            other = ""
            if sub.endswith("_OTHER"):
                other = form.get("other_" + fam, "").strip()[:300]
                if not other:
                    return [], "error_subtype"
                allowed = tx.GRAIN_CODES
            else:
                allowed = tx.SUBTYPE_GRAINS[sub]
            grain = form.get("grain_" + sub, "")
            if len(allowed) == 1:
                grain = allowed[0]       # grana unica: non si chiede al rater
            if grain not in allowed:
                return [], "error_grain"
            occ.append((fam, sub, grain, other or None))
    return occ, None


def check_verdict(row, occ_subtypes):
    """Un controllo di attenzione è superato se l'unica famiglia a Yes è
    NOACT e il sottotipo è NOACT_NMA (AFTER identica a BEFORE)."""
    yes = [c for c in tx.FAMILY_CODES if row[c]]
    return int(yes == ["NOACT"] and "NOACT_NMA" in occ_subtypes)


def integrity_flag(occ_subtypes):
    """Indice derivato di integrità dei dati (deciso il 30 ottobre 2026,
    TASSONOMIA_ERRORI.md §3.2): 1 se il giudizio ha almeno un sottotipo che
    fa dire al grafico qualcosa di diverso sui dati (tx.DATA_INTEGRITY)."""
    return int(bool(set(occ_subtypes) & set(tx.DATA_INTEGRITY)))


def base_block_screens():
    """Schermate del blocco base come le vede il rater ("Coppia n di N"):
    le coppie gold più il controllo di attenzione, che costa lo stesso tempo."""
    check = config.ATTENTION_CHECK and config.PAIRS_PER_RATER >= 3
    return config.PAIRS_PER_RATER + (1 if check else 0)


def announced_minutes(n_pairs):
    return round(config.FIXED_MINUTES + n_pairs * config.MINUTES_PER_PAIR)


def form_state(form=None):
    """Stato della scheda da ridisegnare. Vuoto su GET; dopo un rifiuto del
    server contiene le risposte inviate, così il rater non riparte da zero."""
    st = {"fam": {}, "subs": set(), "grain": {}, "other": {}, "accuracy": None,
          "comment": "", "mask": "", "started": ""}
    if form is None:
        return st
    st["fam"] = {c: form.get(c) for c in tx.FAMILY_CODES}
    st["subs"] = set(form.getlist("sub"))
    st["grain"] = {k[6:]: v for k, v in form.items() if k.startswith("grain_")}
    st["other"] = {k[6:]: v for k, v in form.items() if k.startswith("other_")}
    st["accuracy"] = form.get("accuracy")
    st["comment"] = form.get("comment", "")
    mask = clean_mask(form.get("mask"))
    st["mask"] = "" if mask == EMPTY_MASK else mask
    try:                       # il cronometro riparte dall'apertura, non dall'errore
        st["started"] = repr(float(form.get("started", "")))
    except ValueError:
        st["started"] = ""
    return st


# --------------------------------------------------------------- routes ----
@app.route("/", methods=["GET", "POST"])
def join():
    return _join(pilot=0)


@app.route("/pilot", methods=["GET", "POST"])
def join_pilot():
    return _join(pilot=1)


def _join(pilot):
    """Link pubblico unico: il consenso crea il rater e il suo primo blocco."""
    if request.method == "POST":
        db = get_db()
        while True:
            token = secrets.token_hex(4)
            if db.execute("SELECT 1 FROM raters WHERE token=?",
                          (token,)).fetchone() is None:
                break
        db.execute("INSERT INTO raters (token, pilot, blocks, created, src) "
                   "VALUES (?,?,1,datetime('now'),?)",
                   (token, pilot, session.get("src", "")))
        assign_block(db, token, 0, config.PAIRS_PER_RATER,
                     with_check=config.ATTENTION_CHECK)
        db.commit()
        return redirect(url_for("entry", token=token))
    n = base_block_screens()
    return render_template("consent.html", pilot=pilot, n_pairs=n,
                           minutes=announced_minutes(n))


@app.route("/r/<token>")
def entry(token):
    rater = rater_or_404(token)
    if not has_demographics(token):
        return redirect(url_for("demo", token=token))
    seq = next_seq(token)
    if seq is not None:
        return redirect(url_for("rate", token=token, seq=seq))
    if rater["blocks"] < config.MAX_BLOCKS and not rater["stopped"]:
        # offri un blocco opzionale
        return render_template("extra.html", token=token,
                               n_extra=config.EXTRA_BLOCK)
    already = get_db().execute(
        "SELECT 1 FROM final_comments WHERE token=?", (token,)).fetchone()
    return render_template("done.html", message_key="done_all",
                           token=token, ask_final=not already)


@app.route("/r/<token>/more", methods=["POST"])
def more(token):
    """Blocco opzionale: "vuoi farne altre N?" -> altre N coppie."""
    rater = rater_or_404(token)
    if rater["blocks"] >= config.MAX_BLOCKS or rater["stopped"]:
        return redirect(url_for("entry", token=token))
    db = get_db()
    n = assign_block(db, token, rater["blocks"], config.EXTRA_BLOCK,
                     with_check=False)
    db.execute("UPDATE raters SET blocks=blocks+1 WHERE token=?", (token,))
    db.commit()
    if not n:                    # gold esaurito per questo rater
        return redirect(url_for("entry", token=token))
    return redirect(url_for("entry", token=token))


@app.route("/r/<token>/stop", methods=["POST"])
def stop(token):
    """Il rater declina il blocco opzionale: si chiude la sessione. `blocks`
    resta il numero di blocchi assegnati (misura dell'accettazione)."""
    rater_or_404(token)
    get_db().execute("UPDATE raters SET stopped=1 WHERE token=?", (token,))
    get_db().commit()
    already = get_db().execute(
        "SELECT 1 FROM final_comments WHERE token=?", (token,)).fetchone()
    return render_template("done.html", message_key="done_all",
                           token=token, ask_final=not already)


@app.route("/r/<token>/demo", methods=["GET", "POST"])
def demo(token):
    rater_or_404(token)
    if has_demographics(token):
        return redirect(url_for("entry", token=token))
    if request.method == "POST":
        values = {}
        for field, _q, _options in DEMOGRAPHICS:
            v = request.form.get(field)
            if v not in DEMO_VALUES[field]:
                return render_template("demo.html", token=token,
                                       demographics=DEMOGRAPHICS, error=True,
                                       resume_url=url_for("entry", token=token,
                                                          _external=True))
            values[field] = v
        db = get_db()
        db.execute(
            "INSERT OR REPLACE INTO demographics VALUES (?,?,?,?,?,?,?,"
            "datetime('now'))",
            (token, values["gender"], values["age"], values["education"],
             values["vis_knowledge"], values["ai_knowledge"], values["cvd"]))
        db.commit()
        return redirect(url_for("entry", token=token))
    return render_template("demo.html", token=token, demographics=DEMOGRAPHICS,
                           error=False,
                           resume_url=url_for("entry", token=token, _external=True))


@app.route("/r/<token>/p/<int:seq>", methods=["GET", "POST"])
def rate(token, seq):
    rater_or_404(token)
    if not has_demographics(token):
        return redirect(url_for("demo", token=token))
    items = my_items(token)
    if seq < 0 or seq >= len(items):
        abort(404)
    item = items[seq]

    def page(error, form=None):
        return render_template(
            "rate.html", token=token, item=item, seq=seq, total=len(items),
            families=tx.FAMILIES, subgroups=tx.SUBGROUPS, grains=tx.GRAINS,
            grain_labels=dict((g[0], g[1]) for g in tx.GRAINS),
            subtype_grains=tx.SUBTYPE_GRAINS, accuracy_scale=ACCURACY_SCALE,
            paintable=tx.PAINTABLE_CODES, grid=config.MASK_GRID, error=error,
            st=form_state(form),
            resume_url=url_for("entry", token=token, _external=True))

    if request.method == "POST":
        try:
            values = {c: int(request.form[c]) for c in tx.FAMILY_CODES}
            accuracy = int(request.form["accuracy"])
            assert accuracy in (1, 2, 3, 4)
            assert all(v in (0, 1) for v in values.values())
        except (KeyError, ValueError, AssertionError):
            return page(error="error_incomplete", form=request.form)
        occ, err = parse_occurrences(request.form,
                                     {c: bool(v) for c, v in values.items()})
        if err:
            return page(error=err, form=request.form)
        try:
            seconds = time.time() - float(request.form["started"])
        except (KeyError, ValueError):
            seconds = -1.0  # JS assente: tempo non misurabile, non bloccare il rater
        comment = request.form.get("comment", "").strip()[:2000] or None
        mask = clean_mask(request.form.get("mask", ""))
        try:                    # dispositivo: covariata per l'analisi, mai bloccante
            vw = min(max(int(request.form["vw"]), 0), 10000)
            touch = int(request.form["touch"] == "1")
        except (KeyError, ValueError):
            vw = touch = None
        db = get_db()
        cols = ", ".join(tx.FAMILY_CODES)
        holes = ",".join("?" * len(tx.FAMILY_CODES))
        db.execute(
            f"INSERT OR REPLACE INTO responses (token, pair_id, seq, {cols}, "
            "accuracy, mask, comment, lang, seconds, vw, touch, created) "
            f"VALUES (?,?,?,{holes},?,?,?,?,?,?,?,datetime('now'))",
            (token, item["pair_id"], seq,
             *[values[c] for c in tx.FAMILY_CODES],
             accuracy, mask, comment, cur_lang(), round(seconds, 1), vw, touch))
        db.execute("DELETE FROM occurrences WHERE token=? AND pair_id=?",
                   (token, item["pair_id"]))
        db.executemany(
            "INSERT INTO occurrences VALUES (?,?,?,?,?,?)",
            [(token, item["pair_id"], *o) for o in occ])
        db.commit()
        return redirect(url_for("entry", token=token))

    return page(error=None)


@app.route("/r/<token>/final", methods=["POST"])
def final_comment(token):
    rater_or_404(token)
    comment = request.form.get("final_comment", "").strip()[:4000]
    if comment:
        db = get_db()
        db.execute("INSERT OR REPLACE INTO final_comments VALUES (?,?,datetime('now'))",
                   (token, comment))
        db.commit()
    return render_template("done.html", message_key="done_comment_saved",
                           token=token, ask_final=False)


# ---------------------------------------------------------------- admin ----
def _check_admin():
    if request.args.get("key") != config.ADMIN_KEY:
        abort(403)


def _coverage(db, table):
    """{n_giudizi: n_coppie} sulle sole coppie gold (0 incluso)."""
    hist = {}
    for row in db.execute(
            "SELECT COALESCE(t.n, 0) AS n FROM pairs p LEFT JOIN "
            f"(SELECT pair_id, COUNT(*) AS n FROM {table} GROUP BY pair_id) t "
            "USING (pair_id) WHERE p.kind='gold' AND p.rank < ?",
            (pool_size(),)):
        hist[row["n"]] = hist.get(row["n"], 0) + 1
    return dict(sorted(hist.items()))


@app.route("/admin/status")
def admin_status():
    """Monitor del reclutamento: rater, risposte, copertura giudizi/coppia."""
    _check_admin()
    db = get_db()
    n_gold = db.execute("SELECT COUNT(*) FROM pairs WHERE kind='gold' "
                        "AND rank < ?", (pool_size(),)).fetchone()[0]
    n_all = db.execute("SELECT COUNT(*) FROM pairs WHERE kind='gold'").fetchone()[0]
    raters = {r["pilot"]: r["n"] for r in db.execute(
        "SELECT pilot, COUNT(*) AS n FROM raters GROUP BY pilot")}
    n_resp = db.execute("SELECT COUNT(*) FROM responses r JOIN pairs p "
                        "USING (pair_id) WHERE p.kind='gold'").fetchone()[0]
    n_check = db.execute("SELECT COUNT(*) FROM responses r JOIN pairs p "
                         "USING (pair_id) WHERE p.kind='check'").fetchone()[0]
    n_occ = db.execute("SELECT COUNT(*) FROM occurrences").fetchone()[0]
    med = db.execute("SELECT seconds FROM responses WHERE seconds > 0 "
                     "ORDER BY seconds LIMIT 1 OFFSET "
                     "(SELECT COUNT(*) FROM responses WHERE seconds > 0)/2"
                     ).fetchone()
    # finito = ha risposto a tutto il blocco base (coppie + controllo)
    done = {r["pilot"]: r["n"] for r in db.execute(
        "SELECT ra.pilot, COUNT(*) AS n FROM raters ra "
        "WHERE EXISTS (SELECT 1 FROM assignments a WHERE a.token=ra.token "
        "  AND a.block=0) "
        "AND NOT EXISTS (SELECT 1 FROM assignments a WHERE a.token=ra.token "
        "  AND a.block=0 AND a.pair_id NOT IN "
        "  (SELECT pair_id FROM responses r WHERE r.token=ra.token)) "
        "GROUP BY ra.pilot")}
    # canale di reclutamento (?src=): serve a riportare la provenienza nel
    # paper e a controllare se l'accordo cambia tra canali. "" = link nudo.
    by_src = {(r["src"] or "(nessuno)"): r["n"] for r in db.execute(
        "SELECT src, COUNT(*) AS n FROM raters WHERE pilot=0 "
        "GROUP BY src ORDER BY n DESC")}
    done_src = {(r["src"] or "(nessuno)"): r["n"] for r in db.execute(
        "SELECT ra.src, COUNT(*) AS n FROM raters ra WHERE ra.pilot=0 "
        "AND EXISTS (SELECT 1 FROM assignments a WHERE a.token=ra.token "
        "  AND a.block=0) "
        "AND NOT EXISTS (SELECT 1 FROM assignments a WHERE a.token=ra.token "
        "  AND a.block=0 AND a.pair_id NOT IN "
        "  (SELECT pair_id FROM responses r WHERE r.token=ra.token)) "
        "GROUP BY ra.src ORDER BY n DESC")}
    resp_cov = _coverage(db, "responses")
    target = config.TARGET_JUDGMENTS
    lines = [
        f"rater: main={raters.get(0, 0)} pilot={raters.get(1, 0)}",
        f"rater che hanno finito il blocco base: main={done.get(0, 0)} "
        f"pilot={done.get(1, 0)}",
        f"canale (main, entrati): {by_src or '{}'}",
        f"canale (main, finiti): {done_src or '{}'}",
        f"pool: {n_gold}/{n_all} coppie gold (config.POOL_SIZE), scaglione "
        f"aperto: {open_pool(db)} (config.POOL_STAGE = {config.POOL_STAGE})",
        f"risposte gold: {n_resp} (target {target} x {n_gold} = {target * n_gold})",
        f"risposte su controlli di attenzione: {n_check}",
        f"occorrenze (sottotipo + grana): {n_occ}",
        f"tempo mediano per coppia: "
        + (f"{med['seconds']} s ({med['seconds'] / 60:.1f} min)" if med else "n/d"),
        f"copertura GIUDIZI per coppia: {resp_cov}",
        f"copertura ASSEGNAZIONI per coppia: {_coverage(db, 'assignments')}",
        f"coppie con >= {target} giudizi: "
        f"{sum(c for n, c in resp_cov.items() if n >= target)}/{n_gold}",
    ]
    return Response("\n".join(lines), mimetype="text/plain")


@app.route("/admin/raters")
def admin_raters():
    """CSV dei rater, con progresso, esito dei controlli e link personale."""
    _check_admin()
    db = get_db()
    lines = ["token,pilot,src,blocks,stopped,created,done,assigned,"
             "checks_passed,checks_done,url"]
    for r in db.execute("SELECT * FROM raters ORDER BY created"):
        tok = r["token"]
        done = db.execute("SELECT COUNT(*) FROM responses WHERE token=?",
                          (tok,)).fetchone()[0]
        assigned = db.execute("SELECT COUNT(*) FROM assignments WHERE token=?",
                              (tok,)).fetchone()[0]
        ok = tot = 0
        for row in db.execute(
                "SELECT r.* FROM responses r JOIN pairs p USING (pair_id) "
                "WHERE r.token=? AND p.kind='check'", (tok,)):
            subs = {o["subtype"] for o in db.execute(
                "SELECT subtype FROM occurrences WHERE token=? AND pair_id=?",
                (tok, row["pair_id"]))}
            tot += 1
            ok += check_verdict(row, subs)
        lines.append(f'{tok},{r["pilot"]},{r["src"] or ""},{r["blocks"]},'
                     f'{r["stopped"]},{r["created"]},{done},'
                     f'{assigned},{ok},{tot},{request.host_url}r/{tok}')
    return Response("\n".join(lines), mimetype="text/csv")


@app.route("/admin/unzip")
def admin_unzip():
    """Deploy helper: scompatta gli zip delle immagini gold caricati via API in
    ~/uploads/gold_*.zip dentro static/gold/ (la console API di PythonAnywhere
    richiederebbe un click nel browser; questa route no). Idempotente."""
    _check_admin()
    import glob
    import zipfile
    dest = os.path.join(config.BASE_DIR, "static", "gold")
    os.makedirs(dest, exist_ok=True)
    done = []
    for z in sorted(glob.glob(os.path.expanduser("~/uploads/gold_*.zip"))):
        with zipfile.ZipFile(z) as zf:
            zf.extractall(dest)
        done.append(f"{os.path.basename(z)}: {len(zipfile.ZipFile(z).namelist())} file")
    n = len(os.listdir(dest))
    return Response("\n".join(done + [f"totale in static/gold: {n}"]),
                    mimetype="text/plain")


def _csv_response(header, rows):
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv")


@app.route("/admin/demographics")
def admin_demographics():
    """CSV demographics + eventuale commento finale (una riga per rater)."""
    _check_admin()
    rows = get_db().execute(
        "SELECT d.token, ra.pilot, d.gender, d.age, d.education, d.vis_knowledge, "
        "d.ai_knowledge, d.cvd, d.created, fc.comment "
        "FROM demographics d JOIN raters ra ON ra.token=d.token "
        "LEFT JOIN final_comments fc ON fc.token=d.token").fetchall()
    return _csv_response(
        ["token", "pilot", "gender", "age", "education", "vis_knowledge",
         "ai_knowledge", "cvd", "created", "final_comment"], rows)


@app.route("/admin/export")
def admin_export():
    """CSV di una riga per giudizio: famiglie, accuracy, maschera del pennello,
    posizione nella sessione (per l'effetto fatica), dispositivo (larghezza
    viewport, touch), esito del controllo."""
    _check_admin()
    db = get_db()
    fams = ", ".join("r." + c for c in tx.FAMILY_CODES)
    rows = []
    for r in db.execute(
            f"SELECT r.token, ra.pilot, ra.src, r.pair_id, p.kind, p.chart_type, "
            f"p.category, p.method, a.block, r.seq, {fams}, r.accuracy, r.mask, "
            "r.lang, r.seconds, r.vw, r.touch, r.created, r.comment "
            "FROM responses r JOIN raters ra ON ra.token=r.token "
            "JOIN pairs p ON p.pair_id=r.pair_id "
            "LEFT JOIN assignments a ON a.token=r.token AND a.pair_id=r.pair_id "
            "ORDER BY r.created"):
        subs = {o["subtype"] for o in db.execute(
            "SELECT subtype FROM occurrences WHERE token=? AND pair_id=?",
            (r["token"], r["pair_id"]))}
        rows.append([r["token"], r["pilot"], r["src"] or "", r["pair_id"],
                     r["kind"],
                     r["chart_type"], r["category"], r["method"], r["block"],
                     r["seq"], *[r[c] for c in tx.FAMILY_CODES], r["accuracy"],
                     "|".join(sorted(subs)), integrity_flag(subs),
                     round(mask_coverage(r["mask"]), 4),
                     r["mask"], r["lang"], r["seconds"], r["vw"], r["touch"],
                     r["created"],
                     check_verdict(r, subs) if r["kind"] == "check" else "",
                     r["comment"]])
    return _csv_response(
        ["token", "pilot", "src", "pair_id", "kind", "chart_type", "category",
         "method",
         "block", "seq", *tx.FAMILY_CODES, "accuracy", "subtypes",
         "data_integrity",
         "mask_coverage", "mask", "lang", "seconds", "vw", "touch", "created",
         "check_passed", "comment"], rows)


@app.route("/admin/occurrences")
def admin_occurrences():
    """CSV di una riga per occorrenza di difetto: l'unità di classificazione
    della tassonomia (famiglia, sottotipo, grana, eventuale "Other")."""
    _check_admin()
    rows = get_db().execute(
        "SELECT o.token, ra.pilot, o.pair_id, p.kind, p.chart_type, p.category, "
        "p.method, o.family, o.subtype, o.grain, o.other_text "
        "FROM occurrences o JOIN raters ra ON ra.token=o.token "
        "JOIN pairs p ON p.pair_id=o.pair_id "
        "ORDER BY o.token, o.pair_id, o.subtype").fetchall()
    return _csv_response(
        ["token", "pilot", "pair_id", "kind", "chart_type", "category", "method",
         "family", "subtype", "grain", "other_text"], rows)


@app.route("/admin/taxonomy")
def admin_taxonomy():
    """CSV della tassonomia caricata nello strumento (controllo di coerenza
    con `docs/TASSONOMIA_ERRORI.md` e, a valle, col prompt del judge v3)."""
    _check_admin()
    rows = [[f["code"], f["name_en"], s[0], s[1], "|".join(s[3]),
             tx.PLACE[s[0]], int(s[0] in tx.DATA_INTEGRITY)]
            for f in tx.FAMILIES for s in f["subtypes"]]
    return _csv_response(["family", "family_name_en", "subtype", "label_en",
                          "grains", "place", "data_integrity"], rows)


@app.route("/admin/reset")
def admin_reset():
    """Azzera TUTTI i dati raccolti (rater, assegnazioni, risposte, occorrenze,
    demographics, commenti); le coppie restano. Richiede &confirm=yes.
    Da usare una volta, prima del lancio, per pulire i dati di prova."""
    _check_admin()
    tables = ("occurrences", "responses", "assignments", "raters",
              "demographics", "final_comments")
    if request.args.get("confirm") != "yes":
        return Response("Aggiungi &confirm=yes per azzerare: " + ", ".join(tables)
                        + " (le coppie NON vengono toccate).",
                        mimetype="text/plain")
    db = get_db()
    counts = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in tables}
    for t in tables:
        db.execute(f"DELETE FROM {t}")
    db.commit()
    return Response(f"azzerati: {counts}", mimetype="text/plain")


if __name__ == "__main__":
    app.run(debug=True)

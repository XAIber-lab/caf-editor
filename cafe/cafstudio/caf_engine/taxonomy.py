# COPIA GENERATA da caf_engine/ sul branch main: non modificarla qui.
# Si rigenera con `python sync_caf_engine.py --write` dalla repo di lavoro.
# La fonte di verita' del motore CAF, e dei suoi test, sta su main.


"""Le otto famiglie di errore, con le domande usate dai rater umani e dal judge.

Fonte di verita' delle **domande** e dei codici: `crowd_app/taxonomy.py`. Le domande
sono lo strumento di misura, quindi qui si importano da la' e non si riscrivono: se il
testo divergesse, l'interfaccia misurerebbe una cosa e il judge un'altra.

Le etichette brevi (`LABEL`) sono testo di interfaccia, scritte per un designer, e
restano in questo file: non entrano in nessuna misura.

Senza `crowd_app` importabile (per esempio in un deploy della sola GUI) si usano le
domande incorporate sotto. `python -m caf_engine.selftest` confronta le due quando
entrambe esistono.
"""

# etichette di interfaccia, una per codice
LABEL = {
    "NOACT": "Requested change missing",
    "OVERGEN": "Too many elements",
    "UNREQ": "Unrequested content",
    "COLOR": "Wrong colors",
    "LAYOUT": "Layout or geometry changed",
    "LGND": "Legend wrong",
    "TEXT": "Text damaged",
    "QUALITY": "Quality loss",
}

# copia di riserva delle domande, usata solo se crowd_app non e' importabile
_FALLBACK_QUESTIONS = {
    "NOACT": "Is the requested change missing (AFTER ~ BEFORE, or changes only elsewhere)?",
    "OVERGEN": "Were MORE elements added than requested?",
    "UNREQ": "Were new elements, text, or details generated that were NOT requested?",
    "COLOR": "Is any colouring wrong (wrong hues, colour applied only partially, elements "
             "outside the target recoloured, or categories no longer distinguishable)?",
    "LAYOUT": "Did layout or geometry change (size, position, cropping, overlaps, shapes, "
              "plotted values, or missing marks, axes, grid or frame)?",
    "LGND": "Is the legend missing, not updated to reflect the change, or no longer matching "
            "the chart?",
    "TEXT": "Did any text disappear, move, get corrupted, change its content, or change its "
            "font?",
    "QUALITY": "Did the image lose quality (blur, compression, artifacts)?",
}

try:
    from crowd_app.taxonomy import FAMILIES as _CROWD
    QUESTION = {f["code"]: f["question_en"] for f in _CROWD}
    CODES = [f["code"] for f in _CROWD]
    SOURCE = "crowd_app"
except Exception:
    QUESTION = dict(_FALLBACK_QUESTIONS)
    CODES = list(_FALLBACK_QUESTIONS)
    SOURCE = "fallback"

# forma storica usata dalla GUI: (codice, etichetta, domanda)
FAMILIES = [(c, LABEL.get(c, c), QUESTION[c]) for c in CODES]

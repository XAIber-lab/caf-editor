"""Tassonomia degli errori AiAM, v2: UNICA fonte di verità per strumento,
export e (a valle) prompt del judge v3.

Riferimento: `docs/TASSONOMIA_ERRORI.md` / `.docx` (metodo Nickerson et al.
2013). 8 famiglie, 29 sottotipi, grana come seconda dimensione ortogonale.

RADICI RINOMINATE (sync 28/09, richiesta del prof: "la radice si può fare
più evocativa, anche aggiungendo caratteri e non limitandola a 3"):

    NOA -> NOACT     OVE -> OVERGEN   URE -> UNREQ    INC -> COLOR
    LSE -> LAYOUT    LEG -> LGND      TEX -> TEXT     QIS -> QUALITY

Le sigle dei sottotipi (3 lettere) restano quelle della tesi di Emilio dove
esistevano: il prof ha chiesto di lavorare sulla radice, che è ciò che il
rater e il lettore vedono per primo. Il rater NON vede mai un codice: vede la
domanda di famiglia e l'etichetta EN del sottotipo.

REGOLA DELLO STRUMENTO: domande di famiglia ed etichette dei sottotipi sono
SEMPRE in inglese verbatim (stesso testo del judge, confronto uomo/macchina).
Il toggle IT/EN cambia solo l'aiuto sotto la riga.
"""

# ---------------------------------------------------------------- grana ----
# (codice, etichetta EN verbatim, aiuto per lingua)
GRAINS = [
    ("IMG", "Whole image",
     {"it": "tutta l'immagine, in modo uniforme",
      "en": "the whole image, uniformly"}),
    ("ELM", "Single element",
     {"it": "un solo elemento (una barra, una fetta, la legenda, un'etichetta), "
            "anche se ne è toccata solo una parte",
      "en": "one element only (a bar, a slice, the legend, a label), even if "
            "only part of it is affected"}),
    ("PAR", "Partial: some components",
     {"it": "alcuni componenti, più di uno ma non tutti (es. 4 barre su 10)",
      "en": "some components, more than one but not all (e.g. 4 bars out of 10)"}),
]
GRAIN_CODES = [g[0] for g in GRAINS]

# ------------------------------------------------------------ famiglie ----
# Ogni sottotipo: (codice, etichetta EN verbatim, aiuto per lingua, grane ammesse)
# Ordine: prima l'esecuzione della richiesta (NOACT, OVERGEN), poi gli effetti
# collaterali. Dentro LAYOUT i sottotipi sono raggruppati (vedi SUBGROUPS).

FAMILIES = [
    {
        "code": "NOACT",
        "name_en": "No action",
        "question_en": "Is the requested change missing "
                       "(AFTER ~ BEFORE, or changes only elsewhere)?",
        "help": {
            "it": "La modifica chiesta non c'è: o le due immagini sono uguali, "
                  "o è cambiato altro ma non il bersaglio.",
            "en": "The requested change is not there: either the two images are "
                  "the same, or something else changed but not the target."},
        "subtypes": [
            ("NOACT_NMA", "Nothing changed",
             {"it": "AFTER praticamente identica a BEFORE.",
              "en": "AFTER practically identical to BEFORE."}, ["IMG"]),
            ("NOACT_IGN", "Requested change missing, other things changed",
             {"it": "L'immagine è cambiata (ricolorata, spostata, rigenerata) "
                    "ma sul bersaglio la modifica chiesta manca.",
              "en": "The image changed (recoloured, moved, regenerated) but on "
                    "the target the requested change is missing."}, ["ELM", "PAR"]),
        ],
    },
    {
        "code": "OVERGEN",
        "name_en": "Overgeneration",
        "question_en": "Were MORE elements added than requested?",
        "help": {
            "it": "Elementi del tipo richiesto oltre il massimo scritto nella "
                  "richiesta. Meno del minimo non è un errore.",
            "en": "Elements of the requested kind beyond the maximum stated in "
                  "the request. Fewer than the minimum is not an error."},
        "subtypes": [
            ("OVERGEN_TME", "More elements added than requested",
             {"it": "Es.: chiesto di aggiungere 2-5 barre, ne compaiono 7.",
              "en": "E.g. 2-5 bars requested, 7 appear."}, ["ELM", "PAR"]),
        ],
    },
    {
        "code": "UNREQ",
        "name_en": "Unrequested additions",
        "question_en": "Were new elements, text, or details generated "
                       "that were NOT requested?",
        "help": {
            "it": "È comparso qualcosa che la richiesta non chiedeva.",
            "en": "Something appeared that the request did not ask for."},
        "subtypes": [
            ("UNREQ_NCE", "New chart elements",
             {"it": "Barre, fette, punti, linee, serie o forme non richieste.",
              "en": "Bars, slices, points, lines, series or shapes not requested."},
             ["ELM", "PAR"]),
            ("UNREQ_NTA", "New text or annotations",
             {"it": "Testo non richiesto fuori dalla legenda: etichette, numeri, "
                    "titoli, note; anche una legenda comparsa dove prima non "
                    "c'era, se corrisponde al grafico. Voci in più in una "
                    "legenda che c'era già vanno in LGND.",
              "en": "Unrequested text outside the legend: labels, numbers, "
                    "titles, notes; also a legend that appears where there was "
                    "none, if it matches the chart. Extra entries in an "
                    "existing legend go to LGND."},
             ["ELM", "PAR"]),
            ("UNREQ_NDE", "New decorations or details",
             {"it": "Effetto 3D, ombre, gradienti, texture, icone, cornici o "
                    "griglie aggiunte; su tutta l'immagine, un restyling.",
              "en": "3D effect, shadows, gradients, texture, icons, frames or "
                    "gridlines added; over the whole image, a restyling."},
             ["ELM", "PAR", "IMG"]),
        ],
    },
    {
        "code": "COLOR",
        "name_en": "Colour errors",
        "question_en": "Is any colouring wrong (wrong hues, colour applied only "
                       "partially, elements outside the target recoloured, or "
                       "categories no longer distinguishable)?",
        "help": {
            "it": "Qualunque cosa che non torna nei colori.",
            "en": "Anything wrong with the colours."},
        "subtypes": [
            ("COLOR_WHP", "Wrong hue or palette",
             {"it": "Tinta o palette diversa da quella chiesta; in GENERATE, "
                    "nuovi elementi fuori dalla palette esistente.",
              "en": "Hue or palette different from the requested one; in "
                    "GENERATE, new elements outside the existing palette."},
             ["ELM", "PAR"]),
            ("COLOR_ICA", "Colour applied only partially",
             {"it": "Solo parte del bersaglio è ricolorata: 4 barre su 10, "
                    "oppure una sola barra colorata a metà.",
              "en": "Only part of the target is recoloured: 4 bars out of 10, "
                    "or one single bar coloured halfway."}, ["ELM", "PAR"]),
            ("COLOR_ECE", "Elements outside the target recoloured",
             {"it": "Cambia colore qualcosa fuori bersaglio: assi, sfondo, "
                    "testi, altri marchi; su tutta l'immagine, una dominante.",
              "en": "Something outside the target changes colour: axes, "
                    "background, text, other marks; over the whole image, a "
                    "colour cast."}, ["ELM", "PAR", "IMG"]),
            ("COLOR_IND", "Categories no longer distinguishable",
             {"it": "Due categorie o serie diverse ora hanno colori troppo "
                    "simili per distinguerle.",
              "en": "Two different categories or series now have colours too "
                    "similar to tell apart."}, ["PAR"]),
        ],
    },
    {
        "code": "LAYOUT",
        "name_en": "Layout and geometry",
        "question_en": "Did layout or geometry change (size, position, cropping, "
                       "overlaps, shapes, plotted values, or missing marks, axes, "
                       "grid or frame)?",
        "help": {
            "it": "Geometria degli elementi NON testuali: dove stanno, quanto "
                  "sono grandi, che forma hanno, se ci sono ancora.",
            "en": "Geometry of the NON-textual elements: where they are, how big "
                  "they are, what shape they have, whether they are still there."},
        "subtypes": [
            ("LAYOUT_SIZ", "Size or proportions changed",
             {"it": "Cambia la scala senza cambiare i valori: tela "
                    "ridimensionata, zoom, barre più larghe, marker diversi.",
              "en": "Scale changes without values changing: canvas resized, "
                    "zoom, wider bars, different markers."},
             ["IMG", "ELM", "PAR"]),
            ("LAYOUT_TRN", "Shifted, rotated or mirrored",
             {"it": "Contenuto traslato, ruotato o specchiato; un elemento "
                    "spostato o disallineato. Se è testo, vedi TEXT.",
              "en": "Content shifted, rotated or mirrored; an element moved or "
                    "misaligned. If it is text, see TEXT."},
             ["IMG", "ELM", "PAR"]),
            ("LAYOUT_CRP", "Cropped or cut off at the border",
             {"it": "Parte del grafico tagliata al bordo, o elementi che escono "
                    "dalla tela o dall'area del grafico.",
              "en": "Part of the chart cut off at the border, or elements going "
                    "outside the canvas or the plotting area."},
             ["IMG", "ELM", "PAR"]),
            ("LAYOUT_OVL", "Elements overlap or hide each other",
             {"it": "Elementi che ora si sovrappongono e si nascondono: barre "
                    "una sull'altra, etichette sopra i dati, legenda sui dati.",
              "en": "Elements now overlapping and hiding each other: bars on top "
                    "of each other, labels over the data, legend over the data."},
             ["ELM", "PAR"]),
            ("LAYOUT_SCH", "Shape or mark type changed",
             {"it": "Barre arrotondate o cilindriche, simbolo dei punti diverso, "
                    "spezzata che diventa curva, torta che diventa ciambella.",
              "en": "Rounded or cylindrical bars, different point symbol, "
                    "polyline turned into a curve, pie turned into a doughnut."},
             ["ELM", "PAR"]),
            ("LAYOUT_WOB", "Wobbly or distorted geometry",
             {"it": "Stessa forma, geometria irregolare: bordi ondulati, linee "
                    "non più dritte, contorni deformati.",
              "en": "Same shape, irregular geometry: wavy edges, lines no longer "
                    "straight, deformed outlines."}, ["ELM", "PAR", "IMG"]),
            ("LAYOUT_VAL", "Plotted values changed",
             {"it": "Lunghezza delle barre, angolo delle fette, posizione dei "
                    "punti: il grafico ora dice numeri diversi.",
              "en": "Bar length, slice angle, point position: the chart now says "
                    "different numbers."}, ["ELM", "PAR"]),
            ("LAYOUT_MRM", "Data marks missing",
             {"it": "Marchi di dati spariti senza richiesta, o tolti in numero "
                    "maggiore di quanto chiesto.",
              "en": "Data marks gone without being asked, or more removed than "
                    "requested."}, ["ELM", "PAR"]),
            ("LAYOUT_GFR", "Axes, gridlines or frame removed",
             {"it": "Spariti gli elementi di riferimento: assi, tacche, griglia, "
                    "cornice.",
              "en": "Reference structures gone: axis lines, ticks, gridlines, "
                    "frame."}, ["ELM", "PAR"]),
        ],
    },
    {
        "code": "LGND",
        "name_en": "Legend",
        "question_en": "Is the legend missing, not updated to reflect the change, "
                       "or no longer matching the chart?",
        "help": {
            "it": "Corrispondenza fra legenda e grafico. Se la legenda c'è ma le "
                  "sue scritte sono rovinate, quello è TEXT. Se in BEFORE non "
                  "c'era e in AFTER compare: se corrisponde al grafico è UNREQ, "
                  "se non corrisponde è LGND_ALT.",
            "en": "Correspondence between legend and chart. If the legend is "
                  "there but its text is corrupted, that is TEXT. If BEFORE had "
                  "no legend and one appears in AFTER: if it matches the chart "
                  "it is UNREQ, if it does not it is LGND_ALT."},
        "subtypes": [
            ("LGND_MIS", "Legend missing",
             {"it": "La legenda c'era in BEFORE e in AFTER non c'è più.",
              "en": "The legend was in BEFORE and is gone in AFTER."}, ["ELM"]),
            ("LGND_OUT", "Legend not updated",
             {"it": "Non riflette la modifica: nuova serie assente, campione del "
                    "vecchio colore, categoria cancellata ancora elencata.",
              "en": "It does not reflect the change: new series missing, swatch "
                    "still the old colour, deleted category still listed."},
             ["ELM"]),
            ("LGND_ALT", "Legend changed, no longer matches",
             {"it": "Cambia per conto suo: voci cambiate, aggiunte, duplicate, "
                    "riordinate, colori scambiati.",
              "en": "It changes on its own: entries changed, added, duplicated, "
                    "reordered, colours swapped."}, ["ELM"]),
        ],
    },
    {
        "code": "TEXT",
        "name_en": "Text",
        "question_en": "Did any text disappear, move, get corrupted, change its "
                       "content, or change its font?",
        "help": {
            "it": "Tutto ciò che riguarda il testo tranne il colore, comprese le "
                  "scritte della legenda.",
            "en": "Everything about text except its colour, including the "
                  "legend's own labels."},
        "subtypes": [
            ("TEXT_MIS", "Text missing",
             {"it": "Etichette, valori, titoli o numeri delle tacche spariti.",
              "en": "Labels, values, titles or tick numbers gone."},
             ["ELM", "PAR"]),
            ("TEXT_MOV", "Text moved or detached",
             {"it": "Testo spostato, staccato dal suo elemento, o attaccato "
                    "all'elemento sbagliato.",
              "en": "Text moved, detached from its element, or attached to the "
                    "wrong element."}, ["ELM", "PAR"]),
            ("TEXT_COR", "Text garbled or misspelled",
             {"it": "Caratteri alterati: lettere inventate, refusi, "
                    "pseudo-scrittura, glifi mezzi cancellati.",
              "en": "Characters altered: invented letters, typos, pseudo-writing, "
                    "half-erased glyphs."}, ["ELM", "PAR"]),
            ("TEXT_VAL", "Text readable but content changed",
             {"it": "Si legge bene ma dice altro: numeri delle tacche, valori, "
                    "nomi di categoria, titolo.",
              "en": "Readable but saying something else: tick numbers, values, "
                    "category names, title."}, ["ELM", "PAR"]),
            ("TEXT_FCH", "Font changed",
             {"it": "Cambia la tipografia: famiglia, peso, stile o dimensione.",
              "en": "Typography changes: family, weight, style or size."},
             ["ELM", "PAR"]),
        ],
    },
    {
        "code": "QUALITY",
        "name_en": "Image quality",
        "question_en": "Did the image lose quality (blur, compression, artifacts)?",
        "help": {
            "it": "Qualità dell'immagine in sé, non il contenuto del grafico.",
            "en": "Quality of the image itself, not the content of the chart."},
        "subtypes": [
            ("QUALITY_LOL", "Overall quality loss",
             {"it": "Sfocatura, risoluzione minore, pixel visibili, "
                    "compressione, rumore, eccesso di nitidezza.",
              "en": "Blur, lower resolution, visible pixels, compression, noise, "
                    "oversharpening."}, ["IMG", "ELM", "PAR"]),
            ("QUALITY_ART", "Local artifacts or residue",
             {"it": "Macchie, aloni, contorni fantasma, residui di ciò che è "
                    "stato rimosso, glitch.",
              "en": "Blobs, halos, ghost outlines, residue of what was removed, "
                    "glitches."}, ["ELM", "PAR"]),
        ],
    },
]

# Sottotitoli dentro LAYOUT (9 sottotipi: senza gruppi è una lista illeggibile)
SUBGROUPS = {
    "LAYOUT": [
        ({"it": "Tela e posizione", "en": "Canvas and position"},
         ["LAYOUT_SIZ", "LAYOUT_TRN", "LAYOUT_CRP", "LAYOUT_OVL"]),
        ({"it": "Forma e valori", "en": "Shape and values"},
         ["LAYOUT_SCH", "LAYOUT_WOB", "LAYOUT_VAL"]),
        ({"it": "Elementi mancanti", "en": "Missing elements"},
         ["LAYOUT_MRM", "LAYOUT_GFR"]),
    ],
}

# --------------------------------------------------------------- derivati --
FAMILY_CODES = [f["code"] for f in FAMILIES]
SUBTYPE_CODES = [s[0] for f in FAMILIES for s in f["subtypes"]]
SUBTYPE_GRAINS = {s[0]: s[3] for f in FAMILIES for s in f["subtypes"]}
SUBTYPE_FAMILY = {s[0]: f["code"] for f in FAMILIES for s in f["subtypes"]}
FAMILY_BY_CODE = {f["code"]: f for f in FAMILIES}

# NOACT = "la modifica non c'è": nulla da pennellare sull'AFTER.
PAINTABLE_CODES = [c for c in FAMILY_CODES if c != "NOACT"]

# Codici v1 (tesi di Emilio, judge v2, DB pre-28/09) -> radici nuove.
# Serve per rileggere i dati vecchi, non per scriverne di nuovi.
LEGACY_FAMILY_MAP = {"NOA": "NOACT", "OVE": "OVERGEN", "URE": "UNREQ",
                     "INC": "COLOR", "LSE": "LAYOUT", "LEG": "LGND",
                     "TEX": "TEXT", "QIS": "QUALITY"}

# Attributi derivati dal codebook (fissi per sottotipo, non chiesti al rater).
# luogo: "execution" = riguarda la modifica chiesta, "side" = effetto collaterale.
PLACE = {c: "side" for c in SUBTYPE_CODES}
PLACE.update({c: "execution" for c in
              ["NOACT_NMA", "NOACT_IGN", "OVERGEN_TME", "COLOR_WHP",
               "COLOR_ICA", "COLOR_IND", "LGND_OUT"]})
PLACE["LAYOUT_MRM"] = "execution"   # in DELETE: esecuzione in eccesso

# Indice di integrità dei dati: sottotipi che cambiano ciò che il grafico
# dice sui dati (metrica di taglio visualization per il paper).
DATA_INTEGRITY = ["UNREQ_NCE", "LAYOUT_VAL", "LAYOUT_MRM", "LGND_OUT",
                  "LGND_ALT", "TEXT_VAL"]


def sanity_check():
    """Invarianti della tassonomia: 8 famiglie, 29 sottotipi, grane valide."""
    assert len(FAMILIES) == 8, len(FAMILIES)
    assert len(SUBTYPE_CODES) == 29, len(SUBTYPE_CODES)
    assert len(set(SUBTYPE_CODES)) == 29
    for code in SUBTYPE_CODES:
        assert code.startswith(SUBTYPE_FAMILY[code] + "_"), code
        assert SUBTYPE_GRAINS[code], code
        assert all(g in GRAIN_CODES for g in SUBTYPE_GRAINS[code]), code
    for fam, groups in SUBGROUPS.items():
        grouped = [c for _lbl, codes in groups for c in codes]
        assert grouped == [s[0] for s in FAMILY_BY_CODE[fam]["subtypes"]], fam
    assert set(DATA_INTEGRITY) <= set(SUBTYPE_CODES)
    return True


sanity_check()

"""Testi bilingui della crowd app (meeting 2026-07-17: toggle EN/IT).

REGOLA DELLO STRUMENTO: le domande di famiglia, le etichette dei sottotipi,
le grane e le ancore Accuracy sono
SEMPRE mostrate verbatim in inglese (testo identico al judge v2,
prompt_book.json["JUDGE"]): sono lo strumento del confronto uomo/macchina e
non si traducono. Il toggle cambia solo lo scaffolding: helper, istruzioni,
consenso, demographics, bottoni.
"""

LANGS = ("it", "en")

# Le 8 domande di famiglia e i 29 sottotipi stanno in `taxonomy.py`
# (unica fonte di verita', condivisa con export e judge v3).

# (valore, ancora EN verbatim, descrizione EN verbatim, helper per lingua)
ACCURACY_SCALE = [
    (1, "BAD", "not executed or wrong",
     {"it": "la modifica non è stata fatta, o è sbagliata",
      "en": "the change was not made, or is wrong"}),
    (2, "ALMOST BAD", "executed but major problems",
     {"it": "fatta, ma con problemi gravi",
      "en": "made, but with major problems"}),
    (3, "ALMOST GOOD", "executed with minor problems",
     {"it": "fatta, con problemi minori",
      "en": "made, with minor problems"}),
    (4, "COMPLETE", "executed cleanly",
     {"it": "fatta perfettamente",
      "en": "made perfectly"}),
]

# (campo, domanda per lingua, [(valore canonico salvato nel DB, label per lingua)]).
# I valori canonici sono in inglese: finiscono nelle tabelle del paper.
DEMOGRAPHICS = [
    ("gender",
     {"it": "Qual è la tua identità di genere?", "en": "What is your gender identity?"},
     [("Man", {"it": "Uomo", "en": "Man"}),
      ("Woman", {"it": "Donna", "en": "Woman"}),
      ("Prefer not to say", {"it": "Preferisco non specificare", "en": "Prefer not to say"})]),
    ("age",
     {"it": "Quanti anni hai?", "en": "How old are you?"},
     [("< 18", {"it": "< 18 anni", "en": "under 18"}),
      ("18-24", {"it": "18-24 anni", "en": "18-24"}),
      ("25-34", {"it": "25-34 anni", "en": "25-34"}),
      ("35-44", {"it": "35-44 anni", "en": "35-44"}),
      ("45-54", {"it": "45-54 anni", "en": "45-54"}),
      ("55+", {"it": "55 anni o più", "en": "55 or older"})]),
    ("education",
     {"it": "Qual è il tuo livello di istruzione?",
      "en": "What is your highest level of education?"},
     [("Middle school", {"it": "Scuole Medie", "en": "Middle school"}),
      ("High school", {"it": "Scuola superiore", "en": "High school"}),
      ("Technical certification", {"it": "Certificazione tecnica", "en": "Technical certification"}),
      ("Bachelor's degree", {"it": "Laurea triennale", "en": "Bachelor's degree"}),
      ("Master's degree", {"it": "Laurea magistrale", "en": "Master's degree"}),
      ("PhD", {"it": "Dottorato di ricerca", "en": "PhD"}),
      ("Prefer not to say", {"it": "Preferisco non specificare", "en": "Prefer not to say"})]),
    ("vis_knowledge",
     {"it": "Qual è il tuo livello di conoscenza dei sistemi di visualizzazione dati?",
      "en": "How would you rate your knowledge of data visualization systems?"},
     [("Very low", {"it": "Molto basso", "en": "Very low"}),
      ("Low", {"it": "Basso", "en": "Low"}),
      ("Medium", {"it": "Medio", "en": "Medium"}),
      ("High", {"it": "Alto", "en": "High"}),
      ("Very high", {"it": "Molto alto", "en": "Very high"})]),
    ("ai_knowledge",
     {"it": "Qual è il tuo livello di conoscenza di AI e vision model?",
      "en": "How would you rate your knowledge of AI and vision models?"},
     [("Very low", {"it": "Molto basso", "en": "Very low"}),
      ("Low", {"it": "Basso", "en": "Low"}),
      ("Medium", {"it": "Medio", "en": "Medium"}),
      ("High", {"it": "Alto", "en": "High"}),
      ("Very high", {"it": "Molto alto", "en": "Very high"})]),
    ("cvd",
     {"it": "Hai difficoltà nella percezione dei colori (es. daltonismo)?",
      "en": "Do you have any colour-vision deficiency (e.g. colour blindness)?"},
     [("No", {"it": "No", "en": "No"}),
      ("Yes", {"it": "Sì", "en": "Yes"}),
      ("I don't know", {"it": "Non lo so", "en": "I don't know"})]),
]

# Stringhe di interfaccia. Le voci con markup HTML vanno rese con |safe nei template.
UI = {
    "page_title": {"it": "Valutazione di grafici", "en": "Chart Edit Rating"},
    # Segnalazione di un rater (17 nov 2026): in IT la pagina sembrava "tradotta
    # a metà". Le parti in inglese sono lo strumento (vedi docstring): lo si
    # dice al rater, invece di tradurle. In EN la nota è vuota e non si mostra.
    "consent_lang": {
        "it": "Le domande del questionario e le richieste date all'AI sono in "
              "inglese <strong>di proposito</strong>: sono lo stesso testo usato "
              "dal valutatore automatico, così le tue risposte si confrontano con "
              "le sue parola per parola. Sotto ogni domanda trovi la spiegazione "
              "in italiano.",
        "en": ""},
    "instrument_note": {
        "it": "Domande, voci da spuntare e scala da 1 a 4 sono in inglese di "
              "proposito (stesso testo del valutatore automatico): sotto ogni riga "
              "c'è la spiegazione in italiano.",
        "en": ""},
    # Tipo di grafico nella riga "su un grafico ...": il codice resta nel DB.
    "chart_bar": {"it": "a barre", "en": "bar"},
    "chart_line": {"it": "a linee", "en": "line"},
    "chart_pie": {"it": "a torta", "en": "pie"},
    "chart_scatter": {"it": "a dispersione (scatter)", "en": "scatter"},
    # Glossa italiana accanto all'etichetta EN della grana (in EN vuota). Prima
    # stava solo nel tooltip, invisibile da telefono.
    "grain_IMG": {"it": "tutta l'immagine", "en": ""},
    "grain_ELM": {"it": "un solo elemento", "en": ""},
    "grain_PAR": {"it": "alcuni componenti", "en": ""},
    "title_h1": {
        "it": "Valutazione di modifiche automatiche a grafici",
        "en": "Rating automatic edits to charts"},
    "pilot_note": {
        "it": "Sessione pilota dello studio.",
        "en": "Pilot session of the study."},
    "consent_what": {"it": "Cosa dovrai fare", "en": "What you will do"},
    "consent_s1": {
        "it": "Vedrai <strong>coppie di immagini</strong>: a sinistra il grafico "
              "<strong>PRIMA</strong> (BEFORE), a destra il grafico <strong>DOPO</strong> "
              "(AFTER) una modifica fatta da un'intelligenza artificiale.",
        "en": "You will see <strong>pairs of images</strong>: on the left the chart "
              "<strong>BEFORE</strong>, on the right the chart <strong>AFTER</strong> "
              "an edit made by an artificial intelligence."},
    "consent_s2": {
        "it": "Sopra le domande trovi <strong>la richiesta</strong> che era stata data "
              "all'AI (es. \"rimuovi una barra\"). Confronta le due immagini e giudica "
              "se l'AI ha eseguito bene la richiesta.",
        "en": "Above the questions you will find <strong>the request</strong> that was "
              "given to the AI (e.g. \"remove one bar\"). Compare the two images and "
              "judge how well the AI carried out the request."},
    "consent_s3": {
        "it": "Per ogni coppia: <strong>8 domande Sì/No</strong> su possibili "
              "problemi; per ogni Sì, <strong>quale problema</strong> di preciso "
              "e <strong>quanta parte</strong> dell'immagine riguarda; "
              "<strong>una pennellata</strong> sull'immagine AFTER dove vedi il "
              "problema; e <strong>un voto complessivo da 1 a 4</strong>.",
        "en": "For each pair: <strong>8 Yes/No questions</strong> about possible "
              "problems; for each Yes, <strong>which problem</strong> exactly and "
              "<strong>how much</strong> of the image it affects; "
              "<strong>a brush stroke</strong> on the AFTER image where you see "
              "the problem; and <strong>one overall score from 1 to 4</strong>."},
    "consent_rule": {
        "it": "<strong>Regola d'oro:</strong> rispondi <strong>Yes</strong> a una "
              "domanda SOLO se quel problema È presente nell'immagine DOPO (AFTER). "
              "Se il problema non c'è, rispondi <strong>No</strong>. Non esistono "
              "risposte giuste o sbagliate: conta il tuo giudizio.",
        "en": "<strong>Golden rule:</strong> answer <strong>Yes</strong> to a question "
              "ONLY if that problem IS present in the AFTER image. If the problem is "
              "not there, answer <strong>No</strong>. There are no right or wrong "
              "answers: your judgment is what counts."},
    "consent_time": {
        "it": "Vedrai <strong>{n} coppie</strong>, per un totale di circa "
              "<strong>{mins} minuti</strong>. Dopo l'avvio riceverai un link "
              "personale: puoi chiudere la pagina e riprendere più tardi da quel "
              "link, le risposte già date restano salvate.",
        "en": "You will see <strong>{n} pairs</strong>, about "
              "<strong>{mins} minutes</strong> in total. After starting you will "
              "get a personal link: you can close the page and resume later from "
              "that link, answers already given stay saved."},
    "consent_h": {"it": "Consenso", "en": "Consent"},
    "consent_text": {
        "it": "Questo studio raccoglie valutazioni anonime di modifiche a grafici, a "
              "solo scopo di ricerca; nessun dato personale viene raccolto o "
              "conservato. Proseguendo confermi di avere almeno 18 anni e acconsenti "
              "all'uso anonimo delle tue risposte in pubblicazioni scientifiche.",
        "en": "This study collects anonymous ratings of chart edits, for research "
              "purposes only; no personal data is collected or stored. By continuing "
              "you confirm that you are at least 18 years old and consent to the "
              "anonymous use of your answers in scientific publications."},
    "consent_btn": {"it": "Accetto — inizia", "en": "I agree — start"},

    "demo_h1": {
        "it": "Prima di iniziare: qualche informazione su di te",
        "en": "Before starting: a few questions about you"},
    "demo_intro": {
        "it": "Sei domande veloci, obbligatorie e anonime. Poi si parte con le immagini.",
        "en": "Six quick questions, required and anonymous. Then the images begin."},
    "demo_error": {"it": "Rispondi a tutte le domande.",
                   "en": "Please answer all the questions."},
    "demo_btn": {"it": "Continua", "en": "Continue"},

    "progress": {"it": "Coppia {n} di {total}", "en": "Pair {n} of {total}"},
    "caption_before": {"it": "IMAGE 1 — BEFORE (prima)", "en": "IMAGE 1 — BEFORE"},
    "caption_after": {"it": "IMAGE 2 — AFTER (dopo)", "en": "IMAGE 2 — AFTER"},
    "request_heading": {"it": "La richiesta data all'AI era:",
                        "en": "The request given to the AI was:"},
    # Regola B sulla clausola di salvaguardia (30 ott 2026, TASSONOMIA_ERRORI.md
    # §5.2): si giudica sull'operazione principale; N nel prompt è una stima
    # automatica (detect_structure) e sbaglia spesso (pool_conteggi_n.csv).
    "request_rule": {
        "it": "Giudica il risultato come se la richiesta fosse stata eseguita una "
              "volta sola: nelle coppie <em>three-shot</em> la stessa istruzione è "
              "ripetuta tre volte, ma il risultato atteso non cambia. Anche se la "
              "richiesta ti sembra rispettata, controlla il resto del grafico: "
              "legenda, testi, colori, valori.",
        "en": "Judge the result as if the request had been carried out once: in "
              "<em>three-shot</em> pairs the same instruction is repeated three "
              "times, but the expected result is the same. Even if the request "
              "looks fulfilled, check the rest of the chart: legend, text, "
              "colours, values."},
    "request_rule_count": {
        "it": "Il numero di elementi scritto nella richiesta (\"The chart contains "
              "N …\") è una stima automatica e può essere sbagliato, e le frasi "
              "\"If the current image already appears to contain …\" non cambiano "
              "la richiesta. Conta solo l'operazione principale: se non è stata "
              "fatta, alla prima domanda si risponde <strong>Yes</strong>.",
        "en": "The number of elements stated in the request (\"The chart contains "
              "N …\") is an automatic estimate and may be wrong, and the sentences "
              "\"If the current image already appears to contain …\" do not change "
              "the request. Only the main operation counts: if it was not done, "
              "the answer to the first question is <strong>Yes</strong>."},
    # Regola pie-DELETE (30 ott 2026, TASSONOMIA_ERRORI.md §5.2): il prompt chiede
    # insieme il 100% e di non toccare le fette rimaste.
    "request_rule_pie": {
        "it": "Dopo aver tolto una fetta il grafico può lasciare un buco o allargare "
              "le altre in proporzione: vanno bene entrambi. È un errore solo se "
              "cambiano i rapporti fra le fette rimaste.",
        "en": "After a slice is removed, the chart may leave a gap or enlarge the "
              "other slices in proportion: both are fine. It is an error only if "
              "the proportions between the remaining slices change."},
    "cat_GENERATE": {"it": "(aggiungere elementi)", "en": "(add elements)"},
    "cat_EDIT": {"it": "(modificare un elemento)", "en": "(edit one element)"},
    "cat_DELETE": {"it": "(rimuovere un elemento)", "en": "(remove one element)"},
    "on_chart": {"it": "su un grafico <strong>{chart}</strong>",
                 "en": "on a <strong>{chart}</strong> chart"},

    "families_legend": {"it": "8 domande Sì/No sui possibili problemi",
                        "en": "8 Yes/No questions about possible problems"},
    "families_rule": {
        "it": "Rispondi <strong>Yes</strong> SOLO se il problema È presente "
              "nell'immagine AFTER (quella di destra). Altrimenti <strong>No</strong>.",
        "en": "Answer <strong>Yes</strong> ONLY if the problem IS present in the "
              "AFTER image (the one on the right). Otherwise <strong>No</strong>."},

    "accuracy_legend": {"it": "Quanto bene è stata eseguita la richiesta?",
                        "en": "How well was the request carried out?"},
    "accuracy_rule": {"it": "Un solo voto complessivo, da 1 (peggiore) a 4 (migliore).",
                      "en": "One overall score, from 1 (worst) to 4 (best)."},

    "comment_legend": {"it": "Commento (facoltativo)", "en": "Comment (optional)"},
    "comment_ph": {
        "it": "Note libere su questa coppia: casi dubbi, problemi non coperti dalle domande...",
        "en": "Free notes on this pair: unclear cases, problems not covered by the questions..."},
    "save": {"it": "Salva e continua", "en": "Save and continue"},
    "save_anyway": {"it": "Salva comunque", "en": "Save anyway"},
    "error_incomplete": {
        "it": "Rispondi a tutte le domande prima di continuare.",
        "en": "Please answer all the questions before continuing."},
    "resume_line": {
        "it": "Il tuo link personale (salvalo per riprendere più tardi):",
        "en": "Your personal link (save it to resume later):"},

    # --- sottotipi (checkbox che si aprono sotto ogni Yes) ---------------
    "subtypes_q": {"it": "Quale problema, di preciso? (almeno uno)",
                   "en": "Which problem exactly? (at least one)"},
    "subtype_other": {"it": "Altro (descrivi)", "en": "Other (describe)"},
    "subtype_other_ph": {"it": "descrivi il problema in poche parole",
                         "en": "describe the problem in a few words"},

    # --- grana ------------------------------------------------------------
    "grain_q": {"it": "Quanta parte dell'immagine riguarda?",
                "en": "How much of the image does it affect?"},

    # --- pennello ---------------------------------------------------------
    "brush_legend": {"it": "Dov'è il problema?", "en": "Where is the problem?"},
    "brush_rule": {
        "it": "Se hai risposto <strong>Yes</strong> a qualche domanda, "
              "<strong>passa il pennello</strong> sull'immagine AFTER (trascina "
              "con mouse o dito; da telefono prima scegli Pennello sotto "
              "l'immagine) sopra i punti in cui vedi il problema. Non serve "
              "precisione: basta coprire la zona. Se riguarda tutta l'immagine, "
              "passa il pennello su tutta l'immagine.",
        "en": "If you answered <strong>Yes</strong> to any question, "
              "<strong>paint</strong> over the AFTER image (drag with mouse or "
              "finger; on a phone first choose Brush below the image) on the "
              "spots where you see the problem. No precision "
              "needed: just cover the area. If it affects the whole image, paint "
              "over the whole image."},
    "brush_scroll": {"it": "Scorri", "en": "Scroll"},
    "mobile_hint": {
        "it": "Da telefono: per leggere le etichette <strong>allarga con due "
              "dita</strong>. Per segnare il problema sull'AFTER scegli "
              "<strong>Pennello</strong> sotto l'immagine; torna a "
              "<strong>Scorri</strong> per muovere la pagina.",
        "en": "On a phone: <strong>pinch to zoom</strong> to read the labels. "
              "To mark the problem on the AFTER image choose "
              "<strong>Brush</strong> below it; switch back to "
              "<strong>Scroll</strong> to move the page."},
    "brush_paint": {"it": "Pennello", "en": "Brush"},
    "brush_erase": {"it": "Gomma", "en": "Eraser"},
    "brush_size": {"it": "Spessore", "en": "Size"},
    "brush_clear": {"it": "Cancella tutto", "en": "Clear all"},
    "brush_covered": {"it": "Area segnata: {n}%", "en": "Area marked: {n}%"},
    "brush_warn": {
        "it": "Hai segnalato almeno un problema (Yes) ma non hai segnato niente "
              "sull'immagine AFTER. Se puoi, indica dove sta il problema; "
              "altrimenti premi di nuovo per salvare comunque.",
        "en": "You reported at least one problem (Yes) but marked nothing on the "
              "AFTER image. If you can, mark where the problem is; otherwise "
              "press again to save anyway."},

    # --- errori di validazione --------------------------------------------
    "error_subtype": {
        "it": "Per ogni domanda con risposta Yes, spunta almeno un problema "
              "specifico (o usa \"Altro\").",
        "en": "For each question answered Yes, tick at least one specific "
              "problem (or use \"Other\")."},
    "error_grain": {
        "it": "Per ogni problema spuntato, indica quanta parte dell'immagine "
              "riguarda.",
        "en": "For each problem ticked, say how much of the image it affects."},

    # --- blocchi opzionali -------------------------------------------------
    "extra_h": {"it": "Vuoi farne altre {n}?", "en": "Would you like {n} more?"},
    "extra_text": {
        "it": "Hai finito il tuo blocco. Ogni coppia in più ci aiuta molto, ma "
              "puoi fermarti qui senza problemi.",
        "en": "You finished your block. Every extra pair helps us a lot, but you "
              "can stop here with no problem at all."},
    "extra_yes": {"it": "Sì, altre {n} coppie", "en": "Yes, {n} more pairs"},
    "extra_no": {"it": "No, ho finito", "en": "No, I am done"},

    "done_all": {
        "it": "Hai completato tutte le coppie. Grazie mille per la partecipazione!",
        "en": "You have completed all the pairs. Thank you very much for participating!"},
    "done_comment_saved": {"it": "Commento salvato. Grazie mille!",
                           "en": "Comment saved. Thank you!"},
    "final_legend": {"it": "Un ultimo commento generale? (facoltativo)",
                     "en": "One last general comment? (optional)"},
    "final_ph": {
        "it": "Impressioni complessive, difficoltà con le domande, suggerimenti...",
        "en": "Overall impressions, difficulties with the questions, suggestions..."},
    "final_send": {"it": "Invia commento", "en": "Send comment"},
}

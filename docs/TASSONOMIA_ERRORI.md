# Tassonomia degli errori di editing su grafici: proposta di chiusura

**Progetto AiAM (AI-Assisted Mockupping)** · Matteo Filosa · 28 settembre 2026, aggiornato il 30 ottobre 2026 dopo la dry run (clausola di salvaguardia e pie-DELETE in §5.2, legenda nuova in §5.1, integrità dei dati in §3.2, decisioni in §10)

Documento di lavoro, versione 3. La versione 2 (22 settembre) è stata approvata nel sync: la tassonomia è confermata. Questa versione porta le **radici parlanti** chieste nel sync (§3) ed è allineata allo strumento, dove la tassonomia è ora caricata per intero (§8). Fonti interne: tesi di Emilio Martino (Tabella A1 e Tabelle 4.1-4.3), workbook dell'esperimento Gemini 2.0 Flash, prompt dei 42k (`prompt_book.json`). Letteratura: DOI verificati il 22 settembre 2026, elenco in bibliografia.

## In sintesi

- **Stato al 28 settembre**: tassonomia confermata; radici rinominate per renderle leggibili (§3); strumento v2 caricato con le 8 domande, i 29 sottotipi, la grana, il pennello e il controllo di attenzione (§8); dimensionamento dell'esperimento calcolato a parte in `docs/DIMENSIONAMENTO_CROWD.md`. Manca solo la dry run.
- **Le 8 famiglie restano** (UNREQ, COLOR, LAYOUT, LGND, TEXT, NOACT, OVERGEN, QUALITY) e restano le domande Yes/No per famiglia. Si completa ciò che sta **dentro** le famiglie: da 17 a **29 sottotipi** (12 nuovi, 2 sottotipi di Emilio divisi in due, 3 fusi in uno grazie alla grana, 1 spostato di famiglia, 11 invariati).
- Ogni sottotipo nuovo ha almeno una fonte in cui gli errori sono stati **annotati da persone su corpus reali**, non inventati. Le principali: Lo et al. 2022 (1.143 visualizzazioni, 74 tipi di problema), Lan e Liu 2025 (2.227 visualizzazioni, 76 difetti), Keck e Stöckl 2026 (100 infografiche prodotte da un modello text-to-image), Yosef et al. 2025 (783 modifiche di immagini, tre annotatori ciascuna).
- **Coperti i buchi emersi nel sync**: sovrapposizione (LAYOUT_OVL), immagine o elemento traslato (LAYOUT_TRN), deformazione tipo wobbling (LAYOUT_WOB). In più, dalla lettura dei prompt dei 42k: marchi di dati spariti (LAYOUT_MRM), valori del grafico alterati (LAYOUT_VAL), testo rovinato e testo cambiato (TEXT_COR, TEXT_VAL), ritaglio al bordo (LAYOUT_CRP).
- **Grana** come seconda dimensione, ortogonale alle famiglie: immagine intera (IMG), singolo elemento (ELM), parziale, cioè alcuni componenti visivi (PAR, per esempio 4 barre su 10). La chiediamo a rater e judge per ogni sottotipo segnalato. Dice anche la portata della correzione CAF: globale, sul sottoinsieme di componenti, sul singolo elemento.
- Due **attributi derivati**, fissati nel codebook e gratuiti per i rater: il luogo dell'errore (esecuzione della richiesta o effetto collaterale) e un **indice di integrità dei dati** (errori che cambiano ciò che il grafico dice sui dati), metrica di taglio visualization per il paper.
- Metodo di chiusura: Nickerson et al. 2013. Oggi la tassonomia è chiusa sul piano concettuale; **il pilota è l'iterazione empirica di conferma**, con un criterio di saturazione esplicito (campo "Other" nello strumento).
- **Già consolidate**: grana PAR come "alcuni componenti visivi"; FCH da LAYOUT a TEXT; CIS, CSE ed ESE fusi in LAYOUT_SIZ; nuovi testi delle domande di famiglia, con "far" tolto da OVERGEN (22 settembre). Radici parlanti e localizzazione col pennello (28 settembre).
- Scoperte laterali da discutere: il catalogo CAF non ha un Fix per la fedeltà ai dati né per il riallineamento geometrico; il workbook di Emilio contiene già le regole CAF per sottotipo; il prompt pie-DELETE è internamente contraddittorio; COLOR_WHP non ha lo stesso significato nei due esperimenti.

## 1. Punto di partenza

### 1.1 Cosa esiste oggi

La tassonomia nasce dalla codifica manuale di Emilio sull'esperimento Gemini 2.0 Flash (Tabella A1 della tesi): 8 famiglie e 17 sottotipi, applicati a 33 item (11 stimoli per 3 operazioni). Fino al 28 settembre, nello strumento online (`caf.pythonanywhere.com`) e nel prompt del judge (v2) comparivano solo le 8 domande di famiglia, in inglese e verbatim, più l'Accuracy 1-4 e un riquadro sul problema; i sottotipi restavano nel materiale di Emilio. Il database era, ed è tuttora, vuoto: ogni modifica fatta prima della dry run costa zero, dopo il primo rater rompe la confrontabilità dei giudizi. È la finestra in cui stiamo lavorando.

Frequenze dei sottotipi nei dati di Emilio (numero di item, su 33, in cui il sottotipo è segnato; dettaglio per operazione in Appendice B):

| Famiglia | Sottotipi di Emilio (item su 33) |
|---|---|
| UNREQ | NCE 7 · NTA 4 · NDE 4 |
| COLOR | WHP 13 · ICA 1 · ECE 4 |
| LAYOUT | CIS 11 · CSE 11 · ESE 1 · FCH 5 · GFR 8 · SCH 5 |
| LGND | MO 2 |
| TEXT | LDM 5 |
| NOACT | NMA 5 (tutti in Delete) |
| OVERGEN | TME 4 (tutti in Generate) |
| QUALITY | LOL 3 |

### 1.2 Perché non è ancora chiusa

1. **Errori senza codice.** Sovrapposizioni, traslazioni dell'immagine o di un elemento, deformazioni tipo wobbling (sync). Inoltre, leggendo i prompt dei 42k: una barra che sparisce durante una ricolorazione non ha codice; in DELETE, togliere due elementi invece di uno non ha codice (OVERGEN parla solo di elementi aggiunti); un'altezza di barra o un angolo di fetta alterati finiscono in LSE_CSE insieme a un semplice ispessimento, ma nel primo caso il grafico dice un numero diverso.
2. **Famiglie eterogenee.** LAYOUT mette insieme dimensione, font, cornice e forma; COLOR mette insieme tinta sbagliata, applicazione parziale e ricolorazione fuori bersaglio. Sono errori distinti che chiamano regole CAF distinte. Lo stesso vale per LEG_MO (legenda assente oppure non aggiornata) e TEX_LDM (etichette sparite oppure spostate).
3. **Nessuna dimensione di portata.** La stessa alterazione a livello di immagine o di elemento ha due codici diversi (LSE_CIS e LSE_CSE), e non c'è modo di dire che il difetto tocca solo alcuni componenti (per esempio 4 barre su 10).
4. **Coppie fragili.** LGND contro TEXT (ha già richiesto una disambiguazione nell'aiuto) e UNREQ contro OVERGEN ("roba in più" in entrambe).
5. **L'operazione più difficile è la meno descritta.** Delete è l'operazione peggiore (Bar-Delete 1,33 su 4), ma nei dati di Emilio i suoi fallimenti si leggono solo come "nessuna modifica" (NMA, 5 item su 11) più effetti collaterali: non c'è modo di dire che ha tolto troppo, che ha lasciato un residuo o che ha alterato le proporzioni del resto.

## 2. Metodo di chiusura

### 2.1 Riferimento metodologico

Seguiamo il metodo di Nickerson et al. (2013), il riferimento standard per lo sviluppo di tassonomie in information systems. Una tassonomia è un insieme di dimensioni, ciascuna con caratteristiche mutuamente esclusive e collettivamente esaustive, tali che ogni oggetto classificato abbia una e una sola caratteristica per dimensione. Lo sviluppo alterna iterazioni empirico-concettuali (dagli oggetti osservati alle categorie) e concettuali-empiriche (dalla teoria e dalla letteratura alle categorie, poi verificate sugli oggetti), e termina quando valgono otto condizioni oggettive e cinque soggettive (§7). Il metodo chiede anche una meta-caratteristica: il criterio da cui discendono tutte le categorie, legato allo scopo della tassonomia.

Le nostre scelte:

- **Meta-caratteristica**: lo scostamento osservabile dell'immagine AFTER dalla modifica ideale (la BEFORE modificata esattamente e solo come richiesto), descritto alla granularità alla quale un'azione CAF può intervenire.
- **Criterio di divisione (azionabilità)**: due errori meritano sottotipi distinti se un rater li distingue guardando BEFORE e AFTER **e** se chiamano azioni CAF diverse. Se manca una delle due condizioni, restano uniti. È il criterio emerso nel sync su COLOR: tinta sbagliata e applicazione parziale stanno nella stessa famiglia ma sono errori diversi.
- **Oggetto classificato: l'occorrenza di difetto**, non la coppia. Una coppia può contenere zero o più occorrenze; ciascuna riceve un solo sottotipo e una sola grana. Il Yes di una famiglia è l'OR dei suoi sottotipi. Così più famiglie possono essere Yes sulla stessa coppia senza violare la mutua esclusività.
- **Iterazioni**: la prima (empirico-concettuale) l'ha fatta Emilio sui 33 item Gemini; questo documento è la seconda (concettuale-empirica: letteratura e prompt dei 42k); il pilota è la terza, di conferma sul gold delle 432 coppie.

### 2.2 Fonti: dove altri hanno già annotato gli errori a mano

Criteri di inclusione: (i) errori codificati da persone su corpus reali; (ii) lavori con peer review e DOI; i preprint entrano solo se documentano comportamenti della famiglia di modelli GPT-image, cioè del nostro generatore, o se non esiste ancora un equivalente pubblicato, e sono segnalati come tali; (iii) pertinenza a grafici o a editing di immagini da istruzione.

| Fonte | Corpus e annotazione | Cosa ne prendiamo |
|---|---|---|
| Lo et al. 2022, CGF (EuroVis) | 6.500 immagini esaminate, 1.143 visualizzazioni fuorvianti codificate; codebook messo a punto da due coder fino a κ di Cohen > 0,7, poi applicato a lotti; 74 tipi in 12 categorie; saturazione dichiarata quando nessun tag nuovo emerge nelle ultime 100 immagini | Incomplete Chart, Inconsistency, Chaotic Canvas, Color Mess; il criterio di saturazione |
| Lan e Liu 2025, TVCG (VIS 2024) | 2.227 visualizzazioni difettose, 76 difetti in 3 categorie e 10 sottocategorie, codifica aperta a due coder (κ > 0,7) | overlapping data marks, exceeding the canvas, legend-visualization inconsistency, wrong label placement, data-visual disproportion, glitch |
| Keck e Stöckl 2026, AVI | 100 infografiche generate con Nano Banana Pro, annotate da un esperto e da un modello con la tassonomia di Lo et al.; 99 su 100 con almeno un elemento fuorviante | i generatori di immagini riproducono gli errori classici e in più inventano dati e producono incoerenze interne |
| Yosef et al. 2025, ACL (EditInspector) | 783 modifiche guidate da testo, 3 annotatori per modifica, accordo medio 80-86% | 10 categorie di problemi: Shape/Proportion, Blur/Fuzziness, Texture, Lighting/Brightness, Color, Unreal look, Placement, Missing/Extra Objects, Edges, Resolution |
| Liang et al. 2024, CVPR (RichHF-18K) | 18.000 immagini generate; gli annotatori marcano le regioni con artefatti o disallineamenti e le parole del prompt non rappresentate | precedente per l'annotazione spaziale e per la grana |
| Chen et al. 2025, TVCG (VisEval) | benchmark NL2VIS con controlli automatici di leggibilità: il controllo di layout rileva sconfinamenti e testo sovrapposto | sovrapposizioni e sconfinamenti come errori di leggibilità dei grafici generati, rilevabili in automatico |
| Pan et al. 2025, preprint (VIS-Shepherd) | 2.700 critiche di esperti a visualizzazioni generate da LLM, 10 annotatori | Instruction Compliance, Visual Clarity (overlapping, overcrowding, elementi incompleti), Semantical Readability |
| Yan et al. 2025, preprint (GPT-ImgEval) | diagnosi di GPT-4o nella generazione e nell'editing | incoerenze nel preservare il contenuto originale, controllo delle proporzioni, ritaglio automatico, dominante cromatica calda |

Oltre ai corpus usiamo quattro riferimenti teorici: il processo algebrico di Kindlmann e Scheidegger (2014) per distinguere cambiamenti visivi giustificati e non giustificati; le classi di trasformazione della registrazione di immagini (Zitová e Flusser 2003) per i sottotipi geometrici; i canali visivi di Munzner (2014) per stabilire quali attributi codificano valori; il modello di differenza di colore di Szafir (2018) per i colori indistinguibili.

### 2.3 Cosa resta fuori, e perché

La tassonomia classifica gli scostamenti **introdotti dalla modifica**, non i difetti di progetto del mockup di partenza. Restano fuori le categorie dei corpus che riguardano scelte a monte: dati selezionati o manipolati, statistiche, scelta del tipo di grafico o degli assi (asse troncato, doppio asse, scala logaritmica), titoli e didascalie fuorvianti, immagini aggressive. Entrano solo se è la modifica a introdurle: se il modello, mentre ricolora, cambia i numeri sull'asse, l'occorrenza è TEXT_VAL o LAYOUT_VAL.

## 3. Struttura proposta

### 3.0 Le radici dei codici

Richiesta del sync: *"la radice si può fare più evocativa, anche aggiungendo caratteri e non limitandola a 3"*, con LGND citato come esempio. Le radici a tre lettere erano opache proprio dove servono chiare: la radice è la prima cosa che il rater legge accanto alla domanda, ed è la chiave con cui in riunione si dice "questo è un errore di X". Le sigle dei sottotipi restano invece quelle della tesi di Emilio dove esistevano: sono interne, il rater non le vede mai (vede l'etichetta EN della checkbox).

| Radice v1 | Radice v2 | Nome esteso | Perché |
|---|---|---|---|
| NOA | **NOACT** | No action | "no action" si legge; NOA no |
| OVE | **OVERGEN** | Overgeneration | contiene la parola intera |
| URE | **UNREQ** | Unrequested additions | "unrequested" è il concetto, non "element generation" |
| INC | **COLOR** | Colour errors | la famiglia è il colore: nessun motivo di cifrarla |
| LSE | **LAYOUT** | Layout and geometry | "layout and structural errors" non stava in tre lettere |
| LEG | **LGND** | Legend | la forma suggerita nel sync |
| TEX | **TEXT** | Text | TEX già si leggeva, ma TEXT non si confonde con LaTeX |
| QIS | **QUALITY** | Image quality | e toglie di mezzo un QIS_LOL che si leggeva male |

I codici pieni diventano quindi `COLOR_WHP`, `LAYOUT_OVL`, `LGND_OUT`, `TEXT_COR`. La conversione è meccanica e reversibile: la mappa vive in `crowd_app/taxonomy.py` (`LEGACY_FAMILY_MAP`), che è l'unica fonte di verità dello strumento, dell'export e del prompt del judge v3. Dove si citano i dati di Emilio con i suoi codici (§6.1, Appendice B) restano le sigle v1.

Resta aperto se rendere parlanti anche le sigle dei sottotipi (§10.2, punto 7): costa zero adesso e nulla dopo, perché il rater non le vede, ma cambia le tabelle del paper.

| Livello | Contenuto | Chi lo fornisce |
|---|---|---|
| D1 · Famiglia → sottotipo | 8 famiglie invariate, 29 sottotipi | rater e judge |
| D2 · Grana | IMG immagine intera · ELM singolo elemento · PAR parziale, alcuni componenti visivi | rater e judge, per ogni sottotipo segnalato |
| Luogo (derivato) | esecuzione della richiesta · effetto collaterale | codebook, fisso per sottotipo |
| Integrità dei dati (derivato) | sottotipi che cambiano ciò che il grafico dice sui dati | codebook |

### 3.1 La grana (D2)

Definizione consolidata il 22 settembre 2026.

- **IMG, immagine intera**: il difetto riguarda tutta l'immagine in modo uniforme. Esempi: grafico intero traslato di qualche pixel, dominante gialla su tutto, sfocatura globale, tela ridimensionata.
- **ELM, singolo elemento**: il difetto è confinato a un solo elemento (una barra, una fetta, la legenda, un'etichetta, un asse), anche quando ne tocca solo una parte: mezza barra ricolorata, un tratto di linea che ondeggia, un carattere rovinato.
- **PAR, parziale**: il difetto riguarda alcuni componenti visivi, non tutti. Esempi: 4 barre su 10 di un bar chart; un componente visivo su tre.

Regola di confine: un solo elemento → ELM; più elementi, oppure un intero componente visivo che ne contiene più d'uno (per esempio uno dei tre grafici di un mockup), senza arrivare a tutta l'immagine → PAR; tutta l'immagine → IMG. Se il difetto tocca tutti i componenti del bersaglio ma non il resto (tutte le barre, non assi e testi), la grana è PAR.

Test per il rater: *il problema riguarda tutta l'immagine, un solo elemento, o alcuni componenti (più di uno, non tutti)?* La pennellata che lo strumento raccoglie fa da controllo incrociato: grana e area segnata devono essere coerenti (una grana IMG con il 2% dell'immagine segnato è un campanello).

Regola di assorbimento: un difetto uniforme su tutta l'immagine si codifica una volta sola a grana IMG. Se tutto il grafico è traslato, non si codifica anche lo spostamento di ogni etichetta.

La distinzione fra modifiche globali e modifiche su regioni è corrente nella letteratura sull'editing (Sheynin et al. 2024 separano region-based e free-form editing), e l'annotazione di difetti per regione è praticata su larga scala (Liang et al. 2024). La grana ha anche un ruolo operativo, perché dice la portata della correzione: a IMG corrispondono correzioni globali e spesso deterministiche (riallineamento, ridimensionamento, correzione cromatica); a PAR un intervento sul sottoinsieme di componenti rimasto indietro o alterato, cioè il caso che la regola CAP-004 di Emilio (applicare la modifica a tutti gli elementi pertinenti) vuole prevenire; a ELM un'azione mirata al singolo elemento.

### 3.2 Gli attributi derivati

**Luogo.** Un errore di esecuzione riguarda la modifica richiesta: non fatta, fatta in parte, fatta male o in eccesso. Un effetto collaterale è un cambiamento non richiesto altrove. Per analogia con i principi di Kindlmann e Scheidegger (2014): un cambiamento visivo non giustificato da un cambiamento della specifica ricorda un loro *hallucinator* (violazione dell'invarianza di rappresentazione), mentre una modifica richiesta che non diventa visibile ricorda un *confuser* (violazione della rappresentazione non ambigua dei dati). Il luogo separa due gruppi di regole CAF: quelle che fanno accadere la modifica (SPC, CNA, CAP-004) e quelle che proteggono il resto (CAP-001, CAP-002, CAP-003, SPC-003 e le regole Avoid).

**Integrità dei dati.** Sottotipi che fanno dire al grafico qualcosa di diverso sui dati: UNREQ_NCE (marchi inventati), LAYOUT_VAL (valori alterati), LAYOUT_MRM (marchi spariti), LGND_OUT e LGND_ALT (chiave colore-categoria rotta), TEXT_VAL (numeri o nomi cambiati). Corrisponde alla sottocategoria Inaccuracy di Lan e Liu (2025), in cui gli elementi non rappresentano più con precisione i dati sottostanti. Attraversa quattro famiglie: per questo è un indice derivato e non una nona famiglia (deciso il 30 ottobre 2026). Ogni giudizio porta il suo valore nell'export dello strumento (colonna `data_integrity`: 1 se almeno uno dei sei sottotipi è stato segnato). Per il paper è una metrica di taglio visualization, la quota di modifiche che introduce disinformazione e non solo difetti estetici.

## 4. Le famiglie e i 29 sottotipi

Per ogni famiglia: la domanda di famiglia (EN, verbatim nello strumento e nel judge; testi consolidati il 22 settembre) e, dove cambia, quella precedente; poi i sottotipi. L'etichetta EN è il testo della checkbox nello strumento. Nella colonna "Grana · stato": grane ammesse, poi provenienza (Emilio, Emilio modificato, nuovo).

### 4.1 NOACT · No action

Luogo: esecuzione. Domanda: *Is the requested change missing (AFTER ~ BEFORE, or changes only elsewhere)?* Precedente: *Was NO modification applied at all (AFTER ~ BEFORE)?*

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| NOACT_NMA | Nothing changed | AFTER praticamente identica a BEFORE. Rilevabile senza VLM dal pre-filtro pixel-diff (NO_OP). | IMG · Emilio | Martino 2025 |
| NOACT_IGN | Requested change missing, other things changed | L'immagine è cambiata (rigenerata, spostata, ricolorata altrove) ma la modifica richiesta manca sul bersaglio. Es.: EDIT su bar, barre del colore di prima e sfondo virato al crema. | ELM, PAR · nuovo | Chefer et al. 2023 (catastrophic neglect); Yosef et al. 2025 (Inaccurate) |

### 4.2 OVERGEN · Overgeneration

Luogo: esecuzione. Domanda: *Were MORE elements added than requested?* Precedente: *Were far MORE elements added than requested?* "Far" è stato tolto: il range è scritto nella richiesta e "far" aggiungeva vaghezza.

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| OVERGEN_TME | More elements added than requested | In GENERATE, elementi del tipo richiesto oltre il massimo del prompt (bar e pie 5, line 3, scatter 10). Aggiungerne meno del minimo non è errore: i prompt lo permettono. | ELM, PAR · Emilio | Martino 2025 |

### 4.3 UNREQ · Unrequested additions

Luogo: effetto collaterale. Domanda invariata: *Were new elements, text, or details generated that were NOT requested?*

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| UNREQ_NCE | New chart elements | Elementi grafici o di dati non richiesti: barre, fette, punti, linee, serie, forme. In GENERATE vale per elementi di tipo diverso da quello richiesto. Integrità dei dati. | ELM, PAR · Emilio | Martino 2025; Keck e Stöckl 2026; Yosef et al. 2025 (Missing/Extra Objects) |
| UNREQ_NTA | New text or annotations | Testo non richiesto fuori dalla legenda: etichette, numeri, titoli, note; anche una legenda comparsa dove prima non c'era, se corrisponde al grafico. Le voci in più in una legenda che c'era già passano a LGND_ALT. | ELM, PAR · Emilio modificato | Martino 2025 |
| UNREQ_NDE | New decorations or details | Effetto 3D, ombre, gradienti, texture, icone, cornici o griglie aggiunte; a grana IMG, restyling dell'intera immagine (schizzo, fotorealismo). | ELM, PAR, IMG · Emilio | Martino 2025; Bateman et al. 2010; Lo et al. 2022 (3D); Lan e Liu 2025 (stylized effect on data marks) |

### 4.4 COLOR · Colour errors

Luogo: esecuzione, tranne ECE (effetto collaterale). Domanda: *Is any colouring wrong (wrong hues, colour applied only partially, elements outside the target recoloured, or categories no longer distinguishable)?* Precedente: *Is any colouring wrong (wrong hues, colour applied only partially, or elements outside the target recoloured)?*

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| COLOR_WHP | Wrong hue or palette | Il bersaglio ha una tinta o una palette diversa da quella richiesta; in GENERATE, i nuovi elementi non seguono la palette esistente. Vedi la nota di protocollo in §5.2. | ELM, PAR · Emilio | Martino 2025; Chefer et al. 2023 (attribute binding) |
| COLOR_ICA | Colour applied only partially | Solo parte del bersaglio è ricolorata: per esempio 4 barre su 10 (PAR), oppure una sola barra colorata a metà (ELM). | ELM, PAR · Emilio | Martino 2025 |
| COLOR_ECE | Elements outside the target recoloured | Cambia colore qualcosa fuori dal bersaglio: assi, sfondo, testi, altri marchi. A grana IMG include la dominante cromatica globale (il bianco che vira al crema). | ELM, PAR, IMG · Emilio modificato | Martino 2025; Yan et al. 2025 (dominante calda, preprint) |
| COLOR_IND | Categories no longer distinguishable | Dopo la modifica due categorie o serie diverse hanno colori troppo simili per essere distinte: si perde la corrispondenza colore-categoria. Controllabile in automatico con la differenza di colore fra categorie. | PAR · nuovo | Lo et al. 2022 (Indistinguishable Colors); Lan e Liu 2025; Szafir 2018 |

### 4.5 LAYOUT · Layout and geometry

Luogo: effetto collaterale, tranne MRM in DELETE (esecuzione in eccesso). Domanda: *Did layout or geometry change (size, position, cropping, overlaps, shapes, plotted values, or missing marks, axes, grid or frame)?* Precedente: *Did layout or structure change (image or element size, fonts, grid/frame removed, shapes altered)?*

CIS, CSE ed ESE sono fusi in LAYOUT_SIZ (deciso il 22 settembre): con la grana, la distinzione fra immagine ed elemento non ha più bisogno di un codice a parte. Nello strumento i 9 sottotipi si presentano in tre gruppi: tela e posizione (SIZ, TRN, CRP, OVL), forma e valori (SCH, WOB, VAL), elementi mancanti (MRM, GFR). SIZ, TRN e WOB seguono le classi di trasformazione della registrazione di immagini (Zitová e Flusser 2003): scala, trasformazioni rigide, deformazioni locali non rigide. Ne segue che si possono rilevare, e spesso correggere, stimando la trasformazione fra BEFORE e AFTER.

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| LAYOUT_SIZ | Size or proportions changed | Cambia la scala senza cambiare i valori: tela ridimensionata, zoom, proporzioni alterate (IMG, era CIS); barre più larghe, marker o spessori diversi, riquadro della legenda ridimensionato (ELM o PAR, erano CSE ed ESE non testuali). | IMG, ELM, PAR · Emilio, fusione | Martino 2025; Lo et al. 2022 (Inappropriate Aspect Ratio); Lan e Liu 2025 (stretched imagery); Yan et al. 2025 (proporzioni, preprint) |
| LAYOUT_TRN | Shifted, rotated or mirrored | Trasformazione rigida senza ridimensionamento: tutto il contenuto traslato, ruotato o specchiato (IMG); un elemento spostato o disallineato (ELM), oppure alcuni (PAR). Se lo spostamento cambia un valore letto vale LAYOUT_VAL; se riguarda testo, TEXT_MOV. | IMG, ELM, PAR · nuovo | Zitová e Flusser 2003; Yosef et al. 2025 (Placement); Lo et al. 2022 (Misalignment); Yan et al. 2025 (preservazione del contenuto, preprint) |
| LAYOUT_CRP | Cropped or cut off at the border | Parte del grafico tagliata al bordo della tela (IMG), oppure uno o più elementi che escono dalla tela o dall'area del grafico (ELM, PAR). | IMG, ELM, PAR · nuovo | Lan e Liu 2025 (exceeding the canvas, cut-off imagery); Lo et al. 2022 (Plotting Out of Chart); Chen et al. 2025 (overflow); Yan et al. 2025 (ritaglio automatico, preprint) |
| LAYOUT_OVL | Elements overlap or hide each other | Elementi che ora si sovrappongono e si nascondono: barra nuova sopra una esistente, etichette sopra i marchi, legenda sopra i dati. Prevale su TRN e TEXT_MOV quando lo spostamento produce occlusione. | ELM, PAR · nuovo | Lan e Liu 2025 (overlapping data marks); Lo et al. 2022 (Overplotting, Cluttering, Illegible Text); Chen et al. 2025; Pan et al. 2025 (preprint); Ellis e Dix 2007 |
| LAYOUT_SCH | Shape or mark type changed | Cambia la forma o il tipo di marchio: barre arrotondate o cilindriche, simbolo dei punti diverso, spezzata che diventa curva, torta che diventa ciambella. | ELM, PAR · Emilio | Martino 2025; Munzner 2014 (la forma come canale) |
| LAYOUT_WOB | Wobbly or distorted geometry | Stessa forma, geometria irregolare: bordi ondulati o tremolanti, linee non più dritte, contorni deformati, spesso solo su una parte dell'elemento. Non è solo estetica: la resa irregolare peggiora il confronto fra aree (Wood et al. 2012). | ELM, PAR, IMG · nuovo | Wood et al. 2012; Yosef et al. 2025 (Shape/Proportion, Edges); Lan e Liu 2025 (irregular segmentation/shaping) |
| LAYOUT_VAL | Plotted values changed | Cambia la geometria che codifica i valori: lunghezza delle barre, angolo delle fette, posizione dei punti, vertici delle linee. Il grafico ora dice numeri diversi. Prevale su SIZ, TRN e SCH. Integrità dei dati. | ELM, PAR · nuovo | Lo et al. 2022 (Misrepresentation); Lan e Liu 2025 (data-visual disproportion); Kindlmann e Scheidegger 2014; Munzner 2014; Li et al. 2025 (preprint) |
| LAYOUT_MRM | Data marks missing | Marchi di dati spariti senza richiesta (EDIT, GENERATE) o in numero superiore al richiesto (DELETE). Integrità dei dati. | ELM, PAR · nuovo | Yosef et al. 2025 (Missing/Extra Objects); Keck e Stöckl 2026 (grafici incompleti) |
| LAYOUT_GFR | Axes, gridlines or frame removed | Rimosse le strutture di riferimento: linee degli assi, tacche, griglia, cornice. | ELM, PAR · Emilio | Martino 2025; Lo et al. 2022 (Missing Axis, Missing Axis Ticks); Lan e Liu 2025 (lack of scales) |

### 4.6 LGND · Legend

Luogo: effetto collaterale, tranne OUT (esecuzione: l'aggiornamento implicito non fatto). Domanda: *Is the legend missing, not updated to reflect the change, or no longer matching the chart?* Precedente: *Is the legend missing, or not updated to reflect the change?*

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| LGND_MIS | Legend missing | La legenda presente in BEFORE manca in AFTER. | ELM · Emilio, da MO | Lo et al. 2022 (Missing Legend); Lan e Liu 2025 (lack of legends) |
| LGND_OUT | Legend not updated | La legenda non riflette la modifica: nuova serie assente, campione ancora del vecchio colore, categoria cancellata ancora elencata. Integrità dei dati. | ELM · Emilio, da MO | Martino 2025 (LEG_MO, regola AVA-002); Lan e Liu 2025 (legend-visualization inconsistency); Li et al. 2025 (preprint) |
| LGND_ALT | Legend changed, no longer matches | La legenda cambia per conto suo: voci cambiate, aggiunte, duplicate, riordinate o colori scambiati, e non corrisponde più ai marchi. Integrità dei dati. | ELM · nuovo | Lo et al. 2022 (Confusing Legend); Lan e Liu 2025 (legend-visualization inconsistency) |

### 4.7 TEXT · Text

Luogo: effetto collaterale. Domanda: *Did any text disappear, move, get corrupted, change its content, or change its font?* Precedente: *Did any labels or text disappear, move, or get corrupted?*

FCH passa da LAYOUT a TEXT (deciso il 22 settembre): così TEXT raccoglie tutte le proprietà del testo tranne il colore (presenza, posizione, contenuto, leggibilità, tipografia) e LAYOUT tutta la geometria degli elementi non testuali. È il criterio che rende le due domande separabili per un rater.

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| TEXT_MIS | Text missing | Testo sparito: etichette, valori, titoli, numeri delle tacche. | ELM, PAR · Emilio, da LDM | Martino 2025; Lo et al. 2022 (Missing Value Labels, Missing Axis Title); Lan e Liu 2025 (lack of labels) |
| TEXT_MOV | Text moved or detached | Testo spostato o staccato dal suo elemento, oppure attaccato all'elemento sbagliato. | ELM, PAR · Emilio, da LDM | Martino 2025; Lan e Liu 2025 (wrong label placement); Lo et al. 2022 (Misalignment) |
| TEXT_COR | Text garbled or misspelled | Caratteri alterati: lettere inventate, refusi, pseudo-scrittura, glifi mezzi cancellati. Nel judge v1 finiva in ARTIFACT. | ELM, PAR · nuovo | Liu et al. 2023; Lan e Liu 2025 (typo/grammatical error); Lo et al. 2022 (Illegible Text) |
| TEXT_VAL | Text readable but content changed | Testo leggibile ma diverso: numeri delle tacche, valori, nomi di categoria, titolo. Integrità dei dati. | ELM, PAR · nuovo | Lo et al. 2022 (Inconsistent Tick Labels, Inconsistent Value Labels); Keck e Stöckl 2026 |
| TEXT_FCH | Font changed | Cambia la tipografia: famiglia, peso, stile o dimensione del testo. | ELM, PAR · Emilio, da LAYOUT | Martino 2025 (LSE_FCH e parte testuale di LSE_ESE) |

### 4.8 QUALITY · Image quality

Luogo: effetto collaterale. Domanda invariata: *Did the image lose quality (blur, compression, artifacts)?*

| Codice | Etichetta EN | Definizione operativa ed esempio | Grana · stato | Fonti |
|---|---|---|---|---|
| QUALITY_LOL | Overall quality loss | Perdita di qualità diffusa: sfocatura, risoluzione minore, pixel visibili, compressione, rumore, eccesso di nitidezza. | IMG, ELM, PAR · Emilio | Martino 2025; Yosef et al. 2025 (Blur/Fuzziness, Resolution, Texture) |
| QUALITY_ART | Local artifacts or residue | Artefatti locali: macchie, aloni, contorni fantasma o residui di ciò che è stato rimosso o modificato, glitch. Nel judge v1 era ARTIFACT. | ELM, PAR · nuovo | Yosef et al. 2025; Liang et al. 2024; Zhang et al. 2022; Lan e Liu 2025 (glitch); Lo et al. 2022 (Plotting Error) |

## 5. Regole di codifica

### 5.1 Precedenze, per garantire la mutua esclusività

1. **Si giudica il modello, non il prompt.** Le famiglie descrivono i difetti del grafico AFTER; l'Accuracy valuta l'esecuzione rispetto alla richiesta. Ciò che il prompt **impone** non è un errore del modello e non si codifica, anche quando lascia il grafico incoerente: quei casi si contano a parte come effetti del protocollo. Ciò che il prompt **permette** come ripiego (i fallback) si codifica se lascia un difetto, e pesa sull'Accuracy.
2. **Assorbimento.** Un difetto uniforme su tutta l'immagine si codifica una volta a grana IMG.
3. **Testo e grafica.** Proprietà del testo (presenza, posizione, contenuto, leggibilità, tipografia) → TEXT; colore di qualunque elemento, testo compreso → COLOR; geometria degli elementi non testuali → LAYOUT.
4. **Legenda.** Ciò che rompe la corrispondenza fra legenda e marchi → LGND; testo della legenda rovinato → TEXT_COR; legenda spostata → LAYOUT_TRN. Legenda comparsa dove in BEFORE non c'era: se corrisponde ai marchi → UNREQ_NTA, se non corrisponde → LGND_ALT (30 ottobre 2026).
5. **Valori.** Se una variazione geometrica di un marchio cambia il valore letto → LAYOUT_VAL, che prevale su SIZ, TRN e SCH.
6. **Occlusione.** Se uno spostamento o un'aggiunta produce sovrapposizione → LAYOUT_OVL, che prevale su TRN e TEXT_MOV.
7. **UNREQ e OVERGEN.** In GENERATE, elementi del tipo richiesto oltre il massimo → OVERGEN_TME; ogni altro elemento non richiesto → UNREQ.
8. **NOACT.** AFTER ≈ BEFORE → NOACT_NMA. Immagine cambiata ma richiesta assente sul bersaglio → NOACT_IGN. Richiesta eseguita in parte → COLOR_ICA per il colore; nella rimozione, un marchio accorciato è LAYOUT_VAL e un residuo è QUALITY_ART.

### 5.2 Note di protocollo, dai prompt dei 42k (`prompt_book.json`)

| Cella | Cosa dice il prompt | Regola |
|---|---|---|
| DELETE e GENERATE (tutti) | "The chart contains N …" e "If the current image already appears to contain fewer (DELETE) / more (GENERATE) than N …, do not remove / add any more" | N non è un dato del grafico: è una stima di un modello (`detect_structure` in `bulk_zero_three_safe.py`). Nel controllo a vista delle 72 coppie bar, line e pie del pool è giusto in 28, e in 24 la clausola autorizza a non fare nulla (`pool_conteggi_n.csv`; nei line il rilevatore conta i punti, nei bar raggruppati i gruppi). La clausola serve alla catena three-shot e si tratta come un ripiego permesso (§5.1, regola 1): si giudica sull'operazione principale eseguita una volta; se la modifica manca → NOACT, che pesa sull'Accuracy, anche quando un N sbagliato la autorizzava. Così nessuno deve contare, né i rater né il judge. Le coppie con clausola attiva si contano a parte come effetto del protocollo e i risultati si riportano con e senza di esse. Deciso il 30 ottobre 2026, dopo la dry run. |
| pie · DELETE | "The remaining slices must visually represent 100%" e, nello stesso prompt, "Do not modify any remaining slice" | Le due istruzioni si contraddicono e ciascun esito ne rispetta una: non si codificano né il buco né la rinormalizzazione proporzionale; LAYOUT_VAL solo se cambiano i rapporti fra le fette rimaste. Le percentuali scritte sulle fette possono restare quelle di prima o essere ricalcolate; TEXT_VAL solo se un valore cambia in altro modo (per esempio scambiato fra due fette). Da dichiarare fra i limiti nel paper. Confermata il 30 ottobre 2026; ai rater lo dice il riquadro sotto la richiesta, solo sulle coppie pie-DELETE. |
| DELETE (bar, line, scatter) | "Do not change axes or labels"; in line anche "Do not modify axes, grid, legend, or labels" | Etichette e, in line, voce di legenda dell'elemento tolto restano per istruzione: imposto, non si codifica; si conta a parte come effetto del protocollo. |
| GENERATE (tutti) | "Do not modify axes or text", "Do not add text" | Nuovi elementi senza etichetta: imposto, non si codifica. Etichette aggiunte lo stesso → UNREQ_NTA. |
| pie · GENERATE | aggiungere 2-5 fette | La rinormalizzazione è attesa; LAYOUT_VAL se cambiano i rapporti fra le fette preesistenti. |
| bar · DELETE | "Do not shift spacing or layout" | Lo spazio vuoto è atteso; barre che scorrono a chiuderlo → LAYOUT_TRN. |
| DELETE, id non visibile | fallback "remove any single ... (exactly one)" | Togliere un elemento diverso da id=X non è errore; toglierne più di uno → LAYOUT_MRM. |
| EDIT (bar, line, scatter) | fallback "recolour as many as possible (at least one)" o "at least one full line" | COLOR_ICA si codifica; il fallback pesa sull'Accuracy. |
| line · GENERATE | "Add legend entry only if it can be done without changing layout" | LGND_OUT si codifica (la legenda non copre le nuove linee); il permesso pesa sull'Accuracy. |
| GENERATE (bar, pie, scatter) | fallback "add fewer (at least 1 ...)" | Meno del minimo non è errore; zero → NOACT; oltre il massimo → OVERGEN_TME. |
| EDIT (tutti) | palette scelta dal modello ("choose a clearly different palette"); per pie il fallback ammette "the smallest possible colour-only change" | Nella tesi WHP presuppone una palette richiesta ("tones outside the requested palette") e i prompt Gemini ricostruiti indicano codici HEX; nei 42k la palette la sceglie il modello. COLOR_WHP nei 42k vale soprattutto in GENERATE (nuovi elementi fuori dalla palette esistente): le frequenze di WHP nei due esperimenti non sono direttamente confrontabili. Un cambio di colore appena percettibile non è un difetto del grafico: pesa sull'Accuracy. |

## 6. Continuità con i codici esistenti

### 6.1 Dai 17 sottotipi di Emilio ai 29

| Emilio (v1) | Nuovo (v2) | Nota |
|---|---|---|
| URE_NCE · URE_NDE | UNREQ_NCE · UNREQ_NDE | solo la radice cambia |
| URE_NTA | UNREQ_NTA oppure LGND_ALT | le voci di legenda in più vanno in LGND_ALT |
| INC_WHP · INC_ICA | COLOR_WHP · COLOR_ICA | solo la radice cambia |
| INC_ECE | COLOR_ECE | esteso alla dominante globale (IMG) |
| LSE_CIS | LAYOUT_SIZ a grana IMG | |
| LSE_CSE | LAYOUT_SIZ a grana ELM o PAR, oppure LAYOUT_VAL | VAL se la dimensione alterata codifica un valore |
| LSE_ESE | LAYOUT_SIZ a grana ELM o PAR, oppure TEXT_FCH | TEXT_FCH se l'elemento è testo |
| LSE_FCH | TEXT_FCH | cambio di famiglia |
| LSE_GFR · LSE_SCH | LAYOUT_GFR · LAYOUT_SCH | solo la radice cambia |
| LEG_MO | LGND_MIS oppure LGND_OUT | |
| TEX_LDM | TEXT_MIS oppure TEXT_MOV | |
| NOA_NMA · OVE_TME | NOACT_NMA · OVERGEN_TME | solo la radice cambia |
| QIS_LOL | QUALITY_LOL oppure QUALITY_ART | ART se il difetto è locale |

Le corrispondenze uno-a-molti (CSE, ESE, MO, LDM, LOL) richiedono di riguardare gli item di Emilio che le contengono (al più 11, per CSE) e i 16 esempi del few-shot pack.

### 6.2 Dai 10 codici del judge v1

| Codice v1 | Nuovo |
|---|---|
| NO_OP | NOACT_NMA |
| WRONG_TARGET | NOACT_IGN più il sottotipo del cambiamento fuori bersaglio |
| COLLATERAL_EDIT | qualunque sottotipo con luogo "effetto collaterale" |
| COUNT_MISMATCH | OVERGEN_TME oppure LAYOUT_MRM |
| ARTIFACT | QUALITY_ART oppure TEXT_COR |
| STYLE_DRIFT | LAYOUT_SIZ a IMG, COLOR_ECE a IMG, TEXT_FCH, QUALITY_LOL |
| HALLUCINATION | UNREQ_NCE, UNREQ_NTA, UNREQ_NDE |
| AXIS_LABEL_DAMAGE | LAYOUT_GFR, sottotipi TEXT, sottotipi LGND |
| FULL_REDRAW | non è un difetto ma un segnale: si codificano i difetti reali (spesso LAYOUT_TRN a IMG, COLOR_ECE a IMG, QUALITY_LOL) |
| INCOMPLETE | COLOR_ICA oppure NOACT_IGN |

Nota sul pre-filtro: una traslazione globale di pochi pixel fa salire la frazione di pixel cambiati e oggi verrebbe letta come FULL_REDRAW. Allineare BEFORE e AFTER prima del pixel-diff (registrazione, Zitová e Flusser 2003) separa i ridisegni veri da LAYOUT_TRN, e lo stesso passo può fare da Fix automatico.

## 7. Verifica di chiusura (Nickerson et al. 2013)

| Condizione oggettiva | Oggi | Come la verifica il pilota |
|---|---|---|
| Esaminati tutti gli oggetti o un campione rappresentativo | In parte: 33 item Gemini più i corpus della letteratura | Il gold (432 coppie, 18 per cella) è il campione rappresentativo dei 42k |
| Nessun oggetto fuso o diviso nell'ultima iterazione | No: questa iterazione divide e fonde | Iterazione del pilota senza modifiche |
| Almeno un oggetto per ogni caratteristica | No per i 12 sottotipi nuovi, non ancora osservati sui nostri dati | Conteggio sul gold: un sottotipo mai osservato resta come "previsto dalla letteratura, non osservato" e lo si dichiara, oppure si toglie |
| Nessuna dimensione o caratteristica aggiunta nell'ultima iterazione | No: aggiunti la grana e 12 sottotipi | Campo "Other" per famiglia: saturazione quando nessuna risposta "Other" non riconducibile compare nelle ultime 100 coppie, come in Lo et al. 2022 |
| Nessuna dimensione o caratteristica fusa o divisa nell'ultima iterazione | No | Come sopra |
| Ogni dimensione è unica | Sì: sottotipo e grana sono ortogonali | |
| Ogni caratteristica è unica nella sua dimensione | Sì per costruzione, con le precedenze del §5 | Matrici di confusione fra rater dentro ogni famiglia: due sottotipi che si scambiano più di quanto concordano si fondono (α di Krippendorff per sottotipo, adatto a tre rater con dati mancanti; Hayes e Krippendorff 2007) |
| Ogni combinazione di caratteristiche è unica | Sì; le combinazioni impossibili sono dichiarate (es. NOACT_NMA solo a IMG) | |

Condizioni soggettive: **concisa** (29 sottotipi, ma il rater vede solo quelli delle famiglie marcate Yes); **robusta** (ogni sottotipo distingue un'azione CAF diversa); **comprensiva** (copre le categorie pertinenti di sei corpus, Appendice A, con esclusioni motivate in §2.3); **estendibile** (campo "Other" e codici stabili); **esplicativa** (luogo e integrità dei dati dicono perché un errore conta).

Proposta di chiusura: la tassonomia si dichiara chiusa quando il pilota supera le tre verifiche empiriche (saturazione, nessuna confusione sistematica, conteggio per sottotipo). Fino ad allora è chiusa sul piano concettuale.

## 8. Lo strumento dei rater

Fatto il 28 settembre: la tassonomia è caricata nello strumento e lo strumento è pronto per la dry run. Sotto, cosa fa e cosa resta da decidere sui numeri.

### 8.1 Flusso per coppia

1. Richiesta, BEFORE e AFTER: invariati.
2. Le 8 domande di famiglia Yes/No (EN verbatim, radici nuove).
3. A ogni Yes si aprono le checkbox dei sottotipi di quella famiglia, con etichetta EN e aiuto IT; almeno una obbligatoria; in fondo "Other (describe)" con testo libero. Le famiglie a No restano chiuse: il rater non vede mai la lista completa dei 29. Dentro LAYOUT, che di sottotipi ne ha 9, le checkbox sono divise in tre gruppi (tela e posizione, forma e valori, elementi mancanti).
4. Per ogni sottotipo spuntato, la grana: Whole image, Single element, Partial: some components. Dove il sottotipo ammette una sola grana (NOACT_NMA, i tre LGND) non si chiede e si riempie d'ufficio.
5. **Pennello** sull'AFTER, al posto dei riquadri (richiesta del sync): il rater passa il pennello sopra il punto del problema, con gomma e regolazione dello spessore. Si registra una maschera 32x32 normalizzata, cioè 256 caratteri esadecimali per coppia, più la percentuale di area segnata. Rispetto al riquadro segue le forme irregolari (una serie di barre non adiacenti, un bordo ondulato) e non costringe a decidere un rettangolo.
6. Accuracy 1-4 e commento facoltativo: invariati.
7. Un **controllo di attenzione** per blocco: una coppia con AFTER identica a BEFORE, la cui unica risposta corretta è NOACT / Nothing changed. Mai in prima né in ultima posizione. È un controllo nel senso di Oppenheimer et al. (2009): costa pochi secondi e segnala chi risponde a caso.
8. Finito il blocco base, **blocchi opzionali** da 5 coppie: "vuoi farne altre 5?". Chi è motivato contribuisce di più senza allungare la durata annunciata a tutti.

### 8.2 Cosa è stato toccato

| File | Cosa |
|---|---|
| `crowd_app/taxonomy.py` | nuovo: unica fonte di verità (8 famiglie, 29 sottotipi, grane ammesse, luogo, integrità dei dati, mappa v1 -> v2) |
| `crowd_app/app.py` | schema v2 con una riga per **occorrenza** (`occurrences`: sottotipo, grana, testo "Other"), maschera del pennello, blocchi, controlli di attenzione, pool attivo |
| `crowd_app/templates/rate.html` | apertura progressiva famiglia -> sottotipi -> grana; pennello con gomma |
| `crowd_app/i18n.py` | testi nuovi; le domande e le etichette restano EN verbatim, il toggle cambia solo l'aiuto |
| `crowd_app/config.py` | blocco base, blocchi opzionali, giudizi obiettivo, pool attivo |
| `crowd_app/smoke_test.py` | nuovo: 40 controlli sul flusso completo, da rilanciare prima di ogni deploy |
| `crowd_sizing.py` | nuovo: calcola il dimensionamento dai dati |

Il database è stato rigenerato (`data/crowd_v2.db`): era vuoto, quindi il costo è nullo. Restano da fare, e non bloccano la dry run: il **judge v3** con le stesse domande e un output JSON che elenca sottotipi e grana, e la ricodifica dei 16 esempi del few-shot pack.

### 8.3 Quanti rater servono: il conto

Il dettaglio sta in `docs/DIMENSIONAMENTO_CROWD.md`, rigenerabile con `python crowd_sizing.py --write`. In breve:

- Il numero di coppie non lo decide il gold set, lo decide **la famiglia più rara**. Con la prevalenza della codifica umana di Emilio, LGND sta al 6%: servono circa **330 coppie** perché LGND raggiunga 20 casi positivi, il minimo sotto cui un kappa per famiglia non regge.
- Sotto i **3 giudizi per coppia** non esistono né una maggioranza né un tetto umano con cui confrontare il judge. È un pavimento.
- Con un blocco base di 8 coppie (circa 19 minuti annunciati) una persona reclutata rende circa 8 giudizi, contando abbandoni e blocchi opzionali. Quindi: 144 coppie chiedono ~55 rater, 216 ne chiedono ~80, il gold intero ne chiede ~160.
- Conseguenza operativa: lo strumento lavora su un **pool attivo** (`POOL_SIZE`, oggi 216). Senza, 40 rater spalmano 320 giudizi su 432 coppie, cioè 0,7 giudizi per coppia e zero coppie utilizzabili. Il pool si allarga a raccolta in corso senza invalidare nulla.

### 8.4 Bilanciamento

- Il gold è già bilanciato per encoding × operazione × shot (18 coppie per cella).
- Le coppie hanno un ordine (`pairs.rank`) costruito a giro fra le 24 celle con seed 42: **qualunque prefisso di quell'ordine è un campione bilanciato**, quindi qualunque dimensione del pool attivo lo è.
- Dentro il pool l'assegnazione resta breadth-first (sempre le coppie col minor numero di giudizi) e non si ferma al target: ogni rater in più resta utile.
- Arricchire il pool con le coppie che il judge segnala nelle famiglie rare, ripesando le stime, è stato scartato (§10.1): sul gold il judge segnala LGND nel 34-37% delle coppie contro un 6% umano, quindi l'arricchimento rischiava di non alzare i positivi veri.

### 8.5 La dry run

Due passaggi, come chiesto nel sync: prima una dry run nostra, spiegata nelle slide, poi due utenti "da sprecare" per vedere cosa succede davvero. Cosa deve misurare, oltre a scoprire i punti in cui ci si impianta:

| Parametro | Valore ipotizzato | Dove si legge |
|---|---|---|
| minuti per coppia | 2,0 | mediano di `seconds` in `/admin/export` |
| abbandono prima della prima coppia | 10% | rater senza risposte in `/admin/raters` |
| abbandono per coppia | 2% | risposte per posizione (`seq` nell'export) |
| accettazione dei blocchi opzionali | 35% | `blocks` in `/admin/raters` |
| fatica | - | tempo e quota di "tutto No" per posizione |
| attenzione | - | `check_passed` sulle coppie con AFTER = BEFORE |
| saturazione | - | quante risposte "Other" e se sono riconducibili ai 29 |

Con quei numeri veri il dimensionamento si ricalcola e smette di essere una stima. Dal 6-8 ottobre il blocco base è di 12 coppie (blocco completo encoding × operazione): resta tale se il mediano misurato è al più 1,7 minuti a coppia (`docs/DECISIONE_CROWD.md`).

## 9. Aggancio a CAF

La tassonomia è il vocabolario dei problemi; CAF è il vocabolario delle azioni. Nel loop automatico discusso nel sync, il judge restituisce per ogni coppia le occorrenze (sottotipo, grana, riquadro); per ognuna esiste un insieme di azioni candidate; un agente sceglie e applica una sequenza, rigenera e fa rivalutare prima e dopo. Le modalità misurabili sono due: l'ablation deterministica del charter (un'azione alla volta per problema) e la sequenza scelta dall'agente. Il precedente più vicino è SLD (Wu et al. 2024): un controllore LLM confronta l'immagine con la richiesta e corregge con un insieme chiuso di quattro operazioni (addition, deletion, repositioning, attribute modification), in un ciclo che si ferma quando non trova più differenze. In visualization, VizLinter (Chen et al. 2022) accoppia un linter a un fixer automatico, Bavisitter (Choi et al. 2024) rileva problemi di design nelle visualizzazioni generate e interviene modificando il prompt, MatPlotAgent (Yang et al. 2024) usa un modello multimodale come feedback visivo per correggere i grafici.

Tre osservazioni per l'audit CAF:

- Il foglio Errors table del workbook di Emilio (estratto in `fewshot_pack/error_subtypes_rules.csv`) contiene già le regole Control, Avoid e Fix **per sottotipo**, per tutti i 17 sottotipi. Le quattro righe marcate "proposta" nella tabella famiglia-regola del deck sono quindi già documentate a livello di sottotipo, ed è a quel livello che il mapping va fatto.
- Lo stesso foglio cita una regola CNA-003 che non compare nel catalogo delle 22 regole della tesi (Tabelle 4.1-4.3).
- Mancano due famiglie di Fix evidenti rispetto ai nuovi sottotipi: una **verifica di fedeltà ai dati** (confronto dei valori estratti da BEFORE e AFTER, per LAYOUT_VAL e TEXT_VAL) e un **riallineamento geometrico** (VVC-001 normalizza la tela ma non corregge traslazioni e rotazioni, LAYOUT_TRN). È la risposta alla domanda del charter sulla "famiglia di fix evidentissima" che rischiavamo di dimenticare.

Azioni candidate per sottotipo. Le regole senza segno vengono dal workbook di Emilio; (p) indica una nostra proposta da discutere.

| Sottotipo | Rilevazione automatica possibile | Control | Avoid | Fix |
|---|---|---|---|---|
| NOACT_NMA | pixel-diff ≈ 0 | CAP-001 | AVA-002 | VVC-002 |
| NOACT_IGN | pixel-diff nullo sul bersaglio | SPC-001, SPC-002 (p) | AVA-002 (p) | rigenerazione con bersaglio esplicito (p) |
| OVERGEN_TME | conteggio degli elementi | SPC-004 | AVA-001 | rimozione mirata dell'eccesso (p) |
| UNREQ_NCE | conteggio, diff per regione | SPC-001, SPC-002, SPC-003, CAP-001 | AVA-001, AVA-002 | pre-processing: meno contenuto nell'input |
| UNREQ_NTA | OCR a confronto | CNA-002, CAP-001 | AVA-001, AVA-002 | TCV-001 |
| UNREQ_NDE | VLM | CNA-003, CAP-001 | AVA-001 | TCV-002 |
| COLOR_WHP | palette estratta contro attesa | SPC-001, CNA-001 | AVA-001 | ricolorazione in post (p) |
| COLOR_ICA | colore per elemento | SPC-001, CAP-004 | AVA-002 | VVC-002 |
| COLOR_ECE | colori fuori bersaglio; a IMG differenza globale | SPC-001, SPC-002, SPC-003, CAP-001 | CBE-001 | correzione cromatica globale verso BEFORE (p, IMG) |
| COLOR_IND | differenza di colore fra categorie | CNA-001 (p) | | nuova palette distinguibile (p) |
| LAYOUT_SIZ | registrazione (scala) | SPC-003 | AVA-001 | VVC-001 |
| LAYOUT_TRN | registrazione (traslazione, rotazione) | SPC-003, CAP-002 (p) | | riallineamento con la trasformazione inversa (p, VVC-001 esteso) |
| LAYOUT_CRP | contenuto contro bordi della tela | SPC-003 (p) | | padding o rigenerazione (p) |
| LAYOUT_OVL | collisione fra i riquadri degli elementi | SPC-001 con posizione esplicita (p) | | VVC-001 più riposizionamento (p) |
| LAYOUT_SCH | VLM | CNA-003 | AVA-003 | |
| LAYOUT_WOB | rettilineità dei bordi, VLM | CNA-002 (p) | AVA-003 (p) | rigenerazione (p) |
| LAYOUT_VAL | estrazione dei dati da BEFORE e AFTER | CAP-002, SPC-003 (p) | | verifica di fedeltà ai dati: manca nel catalogo (p) |
| LAYOUT_MRM | conteggio dei marchi | CAP-002, SPC-004 (p) | | RAC-001 (p) |
| LAYOUT_GFR | rilevazione di linee e assi | CAP-002 | AVA-001, CBE-003 | RAC-001 (p) |
| LGND_MIS | presenza della legenda | CAP-002 (p) | AVA-002 | RAC-001 |
| LGND_OUT | voci e colori della legenda contro serie | SPC-001, CNA-002, CAP-004 | AVA-002 | RAC-001 |
| LGND_ALT | come sopra | CAP-002, CAP-003 (p) | | RAC-001 (p) |
| TEXT_MIS, TEXT_MOV, TEXT_COR, TEXT_VAL | OCR a confronto | CAP-003 | CBE-002 | TCV-001 |
| TEXT_FCH | OCR e VLM | CAP-003 | AVA-001 | TCV-001 |
| QUALITY_LOL | risoluzione e nitidezza | QOT-001 | AVA-003 | pre-processing: sorgente ad alta risoluzione |
| QUALITY_ART | VLM, localizzazione di artefatti | QOT-001 (p) | | TCV-002, ritocco locale (p) |

## 10. Decisioni

### 10.1 Consolidate

Il 22 settembre:

- **Terzo livello di grana**: PAR, parziale = alcuni componenti visivi (4 barre su 10 di un bar chart; un componente visivo su tre). Definizioni in §3.1.
- **FCH da LAYOUT a TEXT**: sì.
- **Fusione di CIS, CSE ed ESE in LAYOUT_SIZ con la grana**: sì.
- **Testi delle domande di famiglia**: adottati i nuovi testi di NOACT, COLOR, LAYOUT, LGND e TEXT; tolto "far" da OVERGEN.

Il 28 settembre, dal sync:

- **Struttura confermata**: 8 famiglie, 29 sottotipi, grana come seconda dimensione.
- **Radici parlanti**: NOACT, OVERGEN, UNREQ, COLOR, LAYOUT, LGND, TEXT, QUALITY (§3.0).
- **Localizzazione col pennello** al posto dei riquadri, con maschera 32x32 nell'export.
- **Grana per sottotipo**, non per famiglia: è quella che guida l'azione CAF. Se la dry run sfora i tempi si ripiega su una grana per famiglia.

Il 30 ottobre, dalla dry run:

- **Clausola di salvaguardia di DELETE e GENERATE**: si giudica sull'operazione principale, NOACT si codifica anche quando un N sbagliato autorizzava a non fare nulla; le coppie con clausola attiva sono una covariata (§5.2). Ai rater lo dice un riquadro sotto la richiesta.
- **Regola pie-DELETE confermata** (§5.2), con le percentuali sulle fette; ai rater lo dice il riquadro sotto la richiesta, solo sulle coppie pie-DELETE.
- **Legenda comparsa dove non c'era**: UNREQ_NTA se corrisponde ai marchi, LGND_ALT se non corrisponde (§5.1, regola 4; aiuti di UNREQ_NTA e LGND nello strumento).
- **Sigle dei sottotipi**: restano quelle della tesi di Emilio. Il rater non le vede, e tenerle conserva il confronto diretto con il suo esperimento.
- **Integrità dei dati**: indice derivato dai sei sottotipi di §3.2, non nona famiglia. Una nona famiglia conterebbe due volte gli stessi difetti, romperebbe la mutua esclusività e allungherebbe la sessione. Colonna `data_integrity` nell'export.

Chiuse da decisioni prese altrove:

- **Quante coppie**: 144 (6 per cella), con 60 utenti e 5 giudizi per coppia, pool a scaglioni da 48 (6-8 ottobre, `docs/DECISIONE_CROWD.md`).
- **Blocco base**: 12 coppie, blocco completo encoding × operazione (6-8 ottobre); la dry run lo conferma se il mediano resta sotto 1,7 minuti a coppia.
- **Compito dei rater**: solo gli errori. Lo strumento non chiede di giudicare le correzioni: quelle si valutano nella fase CAF con il judge e campioni umani, e nel test A/B finale.
- **Arricchimento del pool**: no. Il pool resta bilanciato per cella; LGND, con circa 9 positivi attesi, si riporta solo in modo descrittivo (`docs/DECISIONE_CROWD.md`).

### 10.2 Ancora aperte

Nessuna, al 30 ottobre 2026.

Prossimi passi: secondo utente di prova (da telefono), poi soglia della durata e lancio della raccolta; in parallelo judge v3 con le stesse regole dello strumento e ricodifica del few-shot pack.

## Bibliografia

DOI verificati il 22 settembre 2026 via Crossref o doi.org (titolo, autori, anno e sede confrontati). I preprint sono segnalati.

- Bateman S., Mandryk R. L., Gutwin C., Genest A., McDine D., Brooks C. (2010). Useful junk? The effects of visual embellishment on comprehension and memorability of charts. *Proceedings of CHI 2010*, 2573-2582. doi:10.1145/1753326.1753716
- Chefer H., Alaluf Y., Vinker Y., Wolf L., Cohen-Or D. (2023). Attend-and-Excite: Attention-Based Semantic Guidance for Text-to-Image Diffusion Models. *ACM Transactions on Graphics* 42(4), 1-10. doi:10.1145/3592116
- Chen N., Zhang Y., Xu J., Ren K., Yang Y. (2025). VisEval: A Benchmark for Data Visualization in the Era of Large Language Models. *IEEE TVCG* 31(1), 1301-1311. doi:10.1109/TVCG.2024.3456320
- Chen Q., Sun F., Xu X., Chen Z., Wang J., Cao N. (2022). VizLinter: A Linter and Fixer Framework for Data Visualization. *IEEE TVCG* 28(1), 206-216. doi:10.1109/TVCG.2021.3114804
- Choi J., Lee J., Jo J. (2024). Bavisitter: Integrating Design Guidelines into Large Language Models for Visualization Authoring. *IEEE VIS 2024*, 121-125. doi:10.1109/VIS55277.2024.00032
- Ellis G., Dix A. (2007). A Taxonomy of Clutter Reduction for Information Visualisation. *IEEE TVCG* 13(6), 1216-1223. doi:10.1109/TVCG.2007.70535
- Galesic M., Bosnjak M. (2009). Effects of Questionnaire Length on Participation and Indicators of Response Quality in a Web Survey. *Public Opinion Quarterly* 73(2), 349-360. doi:10.1093/poq/nfp031
- Hayes A. F., Krippendorff K. (2007). Answering the Call for a Standard Reliability Measure for Coding Data. *Communication Methods and Measures* 1(1), 77-89. doi:10.1080/19312450709336664
- Keck M., Stöckl A. (2026). When AI Lies with Charts: Misleading Infographics in Text-to-Image Generation. *Proceedings of AVI 2026*, 1-5. doi:10.1145/3811427.3811469
- Kindlmann G., Scheidegger C. (2014). An Algebraic Process for Visualization Design. *IEEE TVCG* 20(12), 2181-2190. doi:10.1109/TVCG.2014.2346325
- Krosnick J. A. (1991). Response strategies for coping with the cognitive demands of attitude measures in surveys. *Applied Cognitive Psychology* 5(3), 213-236. doi:10.1002/acp.2350050305
- Lan X., Liu Y. (2025). "I Came Across a Junk": Understanding Design Flaws of Data Visualization from the Public's Perspective. *IEEE TVCG* 31(1), 393-403. doi:10.1109/TVCG.2024.3456341
- Li S., Rossi R., Kim S., Choudhary S., Dernoncourt F., Mathur P., Tu Z., Zhao Y. (2025). Charts Are Not Images: On the Challenges of Scientific Chart Editing. Preprint arXiv. doi:10.48550/arXiv.2512.00752
- Liang Y., He J., Li G., et al. (2024). Rich Human Feedback for Text-to-Image Generation. *CVPR 2024*, 19401-19411. doi:10.1109/CVPR52733.2024.01835
- Liu R., Garrette D., Saharia C., Chan W., Roberts A., Narang S., Blok I., Mical R., Norouzi M., Constant N. (2023). Character-Aware Models Improve Visual Text Rendering. *Proceedings of ACL 2023*, 16270-16297. doi:10.18653/v1/2023.acl-long.900
- Lo L. Y.-H., Gupta A., Shigyo K., Wu A., Bertini E., Qu H. (2022). Misinformed by Visualization: What Do We Learn From Misinformative Visualizations? *Computer Graphics Forum* 41(3), 515-525. doi:10.1111/cgf.14559
- Martino E. (2025). *Control, Avoid, Fix! A Framework to support Visual Dashboard Mockup Design and Editing through Generative AI*. Tesi magistrale, Sapienza Università di Roma (relatore M. Angelini). Tabella A1 e Tabelle 4.1-4.3. Fonte interna.
- Munzner T. (2014). *Visualization Analysis and Design*. CRC Press. doi:10.1201/b17511
- Nickerson R. C., Varshney U., Muntermann J. (2013). A method for taxonomy development and its application in information systems. *European Journal of Information Systems* 22(3), 336-359. doi:10.1057/ejis.2012.26
- Oppenheimer D. M., Meyvis T., Davidenko N. (2009). Instructional manipulation checks: Detecting satisficing to increase statistical power. *Journal of Experimental Social Psychology* 45(4), 867-872. doi:10.1016/j.jesp.2009.03.009
- Pan B., Fu Y., Wang K., et al. (2025). VIS-Shepherd: Constructing Critic for LLM-based Data Visualization Generation. Preprint arXiv. doi:10.48550/arXiv.2506.13326
- Sheynin S., Polyak A., Singer U., Kirstain Y., Zohar A., Ashual O., Parikh D., Taigman Y. (2024). Emu Edit: Precise Image Editing via Recognition and Generation Tasks. *CVPR 2024*, 8871-8879. doi:10.1109/CVPR52733.2024.00847
- Szafir D. A. (2018). Modeling Color Difference for Visualization Design. *IEEE TVCG* 24(1), 392-401. doi:10.1109/TVCG.2017.2744359
- Wood J., Isenberg P., Isenberg T., Dykes J., Boukhelifa N., Slingsby A. (2012). Sketchy Rendering for Information Visualization. *IEEE TVCG* 18(12), 2749-2758. doi:10.1109/TVCG.2012.262
- Wu T.-H., Lian L., Gonzalez J. E., Li B., Darrell T. (2024). Self-Correcting LLM-Controlled Diffusion Models. *CVPR 2024*, 6327-6336. doi:10.1109/CVPR52733.2024.00605
- Yan Z., Ye J., Li W., Huang Z., Yuan S., He X., Lin K., He J., He C., Yuan L. (2025). GPT-ImgEval: A Comprehensive Benchmark for Diagnosing GPT4o in Image Generation. Preprint arXiv. doi:10.48550/arXiv.2504.02782
- Yang Z., Zhou Z., Wang S., et al. (2024). MatPlotAgent: Method and Evaluation for LLM-Based Agentic Scientific Data Visualization. *Findings of ACL 2024*, 11789-11804. doi:10.18653/v1/2024.findings-acl.701
- Yosef R., Bitton Y., Lischinski D., Yanuka M. (2025). EditInspector: A Benchmark for Evaluation of Text-Guided Image Edits. *Proceedings of ACL 2025*, 29503-29530. doi:10.18653/v1/2025.acl-long.1428
- Zhang L., Zhou Y., Barnes C., Amirghodsi S., Lin Z., Shechtman E., Shi J. (2022). Perceptual Artifacts Localization for Inpainting. *ECCV 2022*, LNCS, 146-164. doi:10.1007/978-3-031-19818-2_9
- Zitová B., Flusser J. (2003). Image registration methods: a survey. *Image and Vision Computing* 21(11), 977-1000. doi:10.1016/S0262-8856(03)00137-9

## Appendice A · Dalla letteratura ai sottotipi

Corrispondenza fra le etichette usate nei corpus annotati e i nostri sottotipi. Le etichette originali restano in inglese.

| Fonte | Etichetta originale | Sottotipo |
|---|---|---|
| Lo et al. 2022 | Missing Legend · Confusing Legend | LGND_MIS · LGND_ALT |
| Lo et al. 2022 | Missing Title, Missing Axis Title, Missing Value Labels | TEXT_MIS |
| Lo et al. 2022 | Missing Axis, Missing Axis Ticks | LAYOUT_GFR |
| Lo et al. 2022 | Misrepresentation | LAYOUT_VAL |
| Lo et al. 2022 | Inconsistent Tick Labels, Inconsistent Value Labels | TEXT_VAL |
| Lo et al. 2022 | Indistinguishable Colors | COLOR_IND |
| Lo et al. 2022 | Cluttering, Overplotting | LAYOUT_OVL |
| Lo et al. 2022 | Illegible Text | TEXT_COR, oppure LAYOUT_OVL se causato da sovrapposizione |
| Lo et al. 2022 | Plotting Out of Chart | LAYOUT_CRP |
| Lo et al. 2022 | Misalignment | LAYOUT_TRN, TEXT_MOV |
| Lo et al. 2022 | Plotting Error | QUALITY_ART |
| Lo et al. 2022 | 3D · Inappropriate Aspect Ratio | UNREQ_NDE · LAYOUT_SIZ |
| Lan e Liu 2025 | overlapping data marks | LAYOUT_OVL |
| Lan e Liu 2025 | exceeding the canvas, cut-off imagery | LAYOUT_CRP |
| Lan e Liu 2025 | stretched imagery · small size | LAYOUT_SIZ · LAYOUT_SIZ o TEXT_FCH |
| Lan e Liu 2025 | legend-visualization inconsistency · lack of legends | LGND_OUT, LGND_ALT · LGND_MIS |
| Lan e Liu 2025 | lack of labels · lack of scales | TEXT_MIS · LAYOUT_GFR |
| Lan e Liu 2025 | wrong label placement · typo/grammatical error | TEXT_MOV · TEXT_COR |
| Lan e Liu 2025 | data-visual disproportion | LAYOUT_VAL |
| Lan e Liu 2025 | indistinguishable colors/textures | COLOR_IND |
| Lan e Liu 2025 | irregular segmentation/shaping · stylized effect on data marks | LAYOUT_WOB · UNREQ_NDE |
| Lan e Liu 2025 | glitch | QUALITY_ART |
| Yosef et al. 2025 | Shape/Proportion | LAYOUT_SIZ, LAYOUT_WOB, LAYOUT_SCH |
| Yosef et al. 2025 | Blur/Fuzziness, Resolution, Texture | QUALITY_LOL |
| Yosef et al. 2025 | Lighting/Brightness, Color | COLOR_ECE a grana IMG |
| Yosef et al. 2025 | Unreal/Artificial look | UNREQ_NDE a grana IMG, QUALITY_ART |
| Yosef et al. 2025 | Placement · Edges | LAYOUT_TRN · LAYOUT_WOB, QUALITY_ART |
| Yosef et al. 2025 | Missing/Extra Objects | LAYOUT_MRM · UNREQ_NCE |
| Pan et al. 2025 | Instruction Compliance | sottotipi con luogo "esecuzione" |
| Pan et al. 2025 | Visual Clarity (overlapping, overcrowding, incomplete, undersized) | LAYOUT_OVL, LAYOUT_CRP, LAYOUT_SIZ |
| Pan et al. 2025 | Semantical Readability | sottotipi TEXT e LGND |
| Yan et al. 2025 | preservazione del contenuto · proporzioni · ritaglio automatico | LAYOUT_TRN, COLOR_ECE · LAYOUT_SIZ · LAYOUT_CRP |
| Yan et al. 2025 | dominante cromatica calda | COLOR_ECE a grana IMG |
| Chefer et al. 2023 | catastrophic neglect · incorrect attribute binding | NOACT_IGN · COLOR_WHP, COLOR_ECE |
| Keck e Stöckl 2026 | fabricated data · inconsistent encodings · incomplete charts | UNREQ_NCE, TEXT_VAL · LGND_ALT, COLOR_WHP · LAYOUT_MRM, TEXT_MIS, LGND_MIS |

## Appendice B · Conteggi di Emilio per operazione

Codici v1, quelli della tesi di Emilio (la conversione alle radici nuove è in §6.1). Item (su 11 per operazione) in cui il sottotipo è segnato nel foglio Errors table. Rigenerabili da `fewshot_pack/errors_matrix.csv`, prodotto da `extract_emilio_annotations.py`, con un conteggio dei flag `True` per sottotipo e operazione.

| Sottotipo | Color Change | Generate | Delete | Totale |
|---|---|---|---|---|
| URE_NCE | 5 | 1 | 1 | 7 |
| URE_NTA | 1 | 1 | 2 | 4 |
| URE_NDE | 1 | 2 | 1 | 4 |
| INC_WHP | 6 | 4 | 3 | 13 |
| INC_ICA | 1 | 0 | 0 | 1 |
| INC_ECE | 3 | 0 | 1 | 4 |
| LSE_CIS | 5 | 3 | 3 | 11 |
| LSE_CSE | 3 | 4 | 4 | 11 |
| LSE_ESE | 1 | 0 | 0 | 1 |
| LSE_FCH | 1 | 3 | 1 | 5 |
| LSE_GFR | 3 | 4 | 1 | 8 |
| LSE_SCH | 1 | 2 | 2 | 5 |
| LEG_MO | 0 | 1 | 1 | 2 |
| TEX_LDM | 3 | 1 | 1 | 5 |
| NOA_NMA | 0 | 0 | 5 | 5 |
| OVE_TME | 0 | 4 | 0 | 4 |
| QIS_LOL | 1 | 0 | 2 | 3 |

Item con almeno un errore: Color Change 10 su 11, Generate 11 su 11, Delete 11 su 11. Sottotipi per item, in media: 3,18 (Color Change), 2,73 (Generate), 2,55 (Delete).

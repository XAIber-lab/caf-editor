# Audit CAF regola per regola

Scritto il 16 novembre 2026, item C del `TODO.md`, richiesto dal prof
(`docs/TESI_MARTINO.md` §6). Per ogni regola delle tabelle 4.1-4.3 della tesi di Emilio:
è definita? è implementata, e come? serve un modello generativo? è automatizzabile?
E manca una famiglia di fix rispetto alle 8 famiglie di errore?

Fonti confrontate: `docs/TESI_MARTINO.md` §1 (tabelle estratte via OCR dalla tesi),
`gui_worktree/cafstudio/caf/` (`rules.py`, `control.py`, `avoid.py`, `fix.py`) e
`crowd_app/taxonomy.py` (le 8 famiglie, unica fonte di verità per strumento, export e
judge v3).

## Risposta in tre righe

**Tutte e 22 le regole della tesi sono definite nel codice** (11 Control, 6 Avoid, 5 Fix) e
nessuna regola Fix è orfana. **Tutte e 8 le famiglie di errore hanno almeno un fix**: la
famiglia di fix "evidentissima" che il prof temeva mancasse non manca. Il buco sta
dall'altro lato: **NOACT non ha nessuna regola Control che la prevenga**, e tre regole su
ventidue sono implementate più debolmente di come la tesi le definisce.

## 1. Control (Tabella 4.1): 11 regole

Implementate in `caf/rules.py` come clausole di testo che `caf/control.py` appende alla
richiesta del designer, in modo deterministico e visibile (ogni clausola aggiunta viene
restituita con il suo id, quindi nel log dello studio si sa che prompt ha visto il modello).

| regola | definita | clausola | parametri | automatizzabile | famiglia che previene |
|---|---|---|---|---|---|
| SPC-001 Element & Component Targeting | sì | sì | **`{targets}`** | con parse o manifest | UNREQ |
| SPC-002 Dynamic Variable / ID Referencing | sì | sì | **`{target_specs}`** | con parse o manifest | UNREQ |
| SPC-003 Boundary Definition | sì | sì | nessuno | sì, sempre | UNREQ, LAYOUT, COLOR, TEXT |
| SPC-004 Quantitative Specification | sì | sì | nessuno | sì, sempre | OVERGEN |
| CNA-001 Attribute Precision | sì | sì | **`{colors}`** | solo se la richiesta nomina colori | COLOR |
| CNA-002 Style / Visual Adherence | sì | sì | nessuno | sì, sempre | COLOR, QUALITY |
| CAP-001 Explicit Action Limitation | sì | sì | nessuno | sì, sempre | UNREQ |
| CAP-002 Structural Element Preservation | sì | sì | nessuno | sì, sempre | LAYOUT |
| CAP-003 Textual Component Preservation | sì | sì | nessuno | sì, sempre | TEXT |
| CAP-004 Comprehensive Application Mandate | sì | sì | nessuno | sì, sempre | LGND |
| QOT-001 Output Quality Mandate | sì | sì | nessuno | sì, sempre | QUALITY |

Nessuna regola Control richiede un modello generativo: sono tutte testo, e otto su undici
non hanno parametri, quindi si applicano a qualunque richiesta senza conoscere il grafico.

## 2. Avoid (Tabella 4.2): 6 regole

Implementate in `caf/avoid.py` come linter della richiesta **prima** della generazione.
Ogni avviso porta la regola, le parole trovate e un suggerimento concreto.

| regola | definita | come è implementata | automatizzabile |
|---|---|---|---|
| AVA-001 Vague Term Avoidance | sì | 17 frasi con suggerimento specifico ("focus on", "improve", "a bit", "some", "describe"...) | sì, model-free |
| AVA-002 Implicit Command Avoidance | sì | regola **strutturale**, non lessicale: se la richiesta aggiunge o rimuove marche e non nomina la legenda, avvisa | sì, model-free |
| AVA-003 Aesthetic Reference Avoidance | sì | 13 keyword ("minimal", "sketch", "detailed", "elegant"...) | sì, model-free |
| CBE-001 Unbounded Reference Avoidance | sì | 8 frasi di riferimento non vincolato ("like the other one", "as before") | sì, model-free |
| CBE-002 Text Removal Command Avoidance | sì | 7 frasi che inducono perdita di testo ("declutter", "less text", "clean up") | sì, model-free |
| CBE-003 Over-Simplification Keyword Avoidance | sì | 5 keyword ("simplify", "streamline", "reduce complexity") | sì, model-free |

Avoid è interamente automatico e senza modello. Il limite è di natura lessicale: riconosce
le formulazioni in lista, non le parafrasi. AVA-002 è l'unica che ragiona sulla struttura
della richiesta, ed è anche quella che copre l'errore più frequente nella tesi (LEG_MO,
legenda non aggiornata).

## 3. Fix (Tabella 4.3): 5 regole

`caf/fix.py` unisce segnali pixel (`pixel_signals`: frazione cambiata, dentro e fuori la
maschera, mismatch di canvas) e la risposta del VLM sulle 8 famiglie, poi propone una
correzione alla volta (`FIX_MAP`, un fix = una variante nuova).

| regola | definita | come è implementata | serve il modello | limite |
|---|---|---|---|---|
| VVC-001 Dimensional & Positional Comparison | sì | `pixel_signals` + `normalize_canvas`: rileva e **corregge** il canvas senza modello (fix `local`) | no | confronta canvas, non la geometria dei singoli elementi |
| VVC-002 Output Similarity Filtering | sì | **più debole della definizione**: è un prompt di follow-up su UNREQ, non una selezione fra varianti | sì | il filtro per similarità non esiste, benché `changed_outside` sia già calcolato |
| TCV-001 OCR & Text Comparison | sì | `lost_texts` confronta due liste di testo, poi prompt con i testi persi | sì | **l'OCR non c'è**: le liste arrivano dal parse, quindi su immagini vere la regola non si applica |
| TCV-002 Visual Noise & Detail Check | sì | prompt di rigenerazione su QUALITY | sì | la *detection* è solo del VLM: nessuna metrica model-free di sfocatura o rumore |
| RAC-001 Post-processing Element Adjustment | sì | sei famiglie su otto, prompt di follow-up contestuale | sì | nessuno rilevante |

## 4. Copertura delle 8 famiglie di errore

| famiglia | fix proposto | regola | prevenuta da (Control) |
|---|---|---|---|
| NOACT (nessuna azione) | ri-emissione con controllo più forte | RAC-001 | **nessuna** |
| OVERGEN (troppi elementi) | rimozione degli elementi in eccesso | RAC-001 | SPC-004 |
| UNREQ (modifiche non richieste) | ritorno al contenuto richiesto | VVC-002 | SPC-001/002/003, CAP-001 |
| COLOR | ripristino dei colori | RAC-001 | CNA-001, CNA-002 |
| LAYOUT | normalizzazione del canvas (model-free) + ripristino | VVC-001, RAC-001 | SPC-003, CAP-002 |
| LGND | aggiornamento della legenda | RAC-001 | CAP-004 |
| TEXT | ripristino dei testi danneggiati | TCV-001 | CAP-003 |
| QUALITY | rigenerazione a qualità massima | TCV-002 | CNA-002, QOT-001 |

**Il buco: NOACT.** Nessuna delle 11 clausole Control dice al modello che la modifica va
eseguita: SPC-004 vincola le quantità, CAP-001 vincola a non fare altro, e tutte le CAP
sono **conservative**, cioè spingono a preservare. Per la famiglia che nei nostri dati è la
più frequente (judge locale sul gold, 5 nov: 119 coppie su 432 con `executed=False`) il CAF
agisce solo dopo l'errore, in Fix. Una clausola di esecuzione esplicita manca nella tesi, non
solo nel codice: è una regola nuova, candidata per il paper come contributo nostro, e va
dichiarata come tale.

Secondo effetto, meno visibile: le clausole conservative e NOACT tirano in direzioni
opposte. Più si insiste sul preservare, più si invita il modello a non toccare niente.
L'ablation deve poter misurare questo, non assumerlo.

**Chiuso il 20 novembre 2026.** L'autore ha scelto di aggiungere la clausola invece di
cambiare la mappatura: `CAP-005 Execution Mandate` entra in `caf_engine/rules.py` ("the
requested change must be present in the output: returning the input image unchanged is not
an acceptable output"), il catalogo passa a 23 regole (12 Control) e la clausola si misura
in un braccio suo dell'ablation, che differisce dal braccio Control del 19 novembre per
quella sola clausola (`docs/PROTOCOLLO_ABLATION_CAF.md` §11, 13,93 $). La mappatura
famiglia -> prevenzione vive adesso nel codice (`rules.PREVENT`): il selftest fallisce se una
famiglia resta senza prevenzione Control, e la tabella per i supplementari si genera con
`python paper/tables/make_tab_caf.py`.

## 5. Conseguenze per l'ablation (blocco P2 di `docs/PIANO_CREDITI_API.md`)

1. **Le tre clausole parametriche si possono riempire dal `gold_manifest.csv`**, che ha
   `target_id` e `total_elements`: SPC-001, SPC-002 e SPC-004 diventano applicabili sul gold
   senza parse semantico. CNA-001 solo per le richieste che nominano un colore, quindi va
   riportata come applicata a un sottoinsieme.
2. **Separare i fix `local` dai fix `prompt`.** `VVC-001` corregge il canvas senza modello:
   se non si separa, un miglioramento del Fix può venire dal pixel-diff e non dal modello.
   Nella heatmap vanno due righe, non una.
3. **Due buchi vanno chiusi prima, perché sono model-free e banali**: il filtro per
   similarità di VVC-002 (`changed_outside` esiste già) e una metrica di sfocatura per
   TCV-002 (varianza del laplaciano). Senza, due regole su cinque restano dipendenti dal
   giudizio del VLM proprio nell'esperimento che deve misurare il Fix.
4. **TEXT resta scoperto senza OCR.** Sul gold TCV-001 non può funzionare: o si aggiunge un
   OCR, o la condizione CAF pieno si riporta come priva del fix testuale, dichiarandolo.
5. **La condizione Control non è una sola cosa**: otto clausole sempre applicabili più tre
   condizionate. Il prompt effettivo di ogni item va loggato (`control.build` restituisce già
   le clausole con il loro id), così nel paper la condizione è descrivibile e non un'etichetta.

## 6. Avoid non è ablabile sul corpus: misurato, non supposto

Avoid è un guardrail sulla richiesta **del designer**. Le richieste del corpus sono
generate a macchina e già quantificate, quindi il linter scatta senza avere niente da
correggere. Numeri su tutti i 216 item zero-shot del gold
(`python audit_avoid.py`):

| misura | valore |
|---|---|
| item con almeno un avviso | 196 su 216 (91%) |
| AVA-001 termini vaghi | 210 avvisi, **210 su prompt che contengono già un numero (100%)** |
| parole che lo fanno scattare | `fewer` ×123, `more` ×70, `adjust` ×17 |
| AVA-002 legenda | 162 col default `has_legend=True`, **108** passando la legenda per encoding |

Due conclusioni diverse per le due regole, e vanno tenute separate:

- **AVA-001 è rumore su questo materiale.** Le frasi `fewer`, `more` e `adjust` sono in
  lista perché in una richiesta umana vanno quantificate, ma qui il numero c'è nella
  stessa frase ("remove one bar, the chart contains 2 bars"). Il controllo lessicale
  dovrebbe chiedere l'assenza di un numero vicino, non la presenza della parola.
- **AVA-002 ha ragione, ma non aggiunge nulla.** I 108 avvisi sono veri: la richiesta del
  corpus non nomina la legenda, e togliere una marca da un grafico con legenda la rende
  incoerente, che è esattamente la famiglia LGND. Solo che la correzione suggerita
  ("update the legend accordingly") è **parola per parola la clausola Control CAP-004**.

Quindi il braccio Control+Avoid sul corpus non è identificabile: coincide con Control.
**Avoid si misura nello user study della GUI**, dove le richieste le scrivono le persone,
e sul corpus l'ablation ha tre bracci, non quattro
(`docs/PROTOCOLLO_ABLATION_CAF.md`). Questo corregge il blocco P2 di
`docs/PIANO_CREDITI_API.md`, che ne prevedeva quattro.

## 7. Da verificare sull'originale, non sull'estrazione

Le tabelle di `docs/TESI_MARTINO.md` §1 vengono da OCR del PDF. Prima di congelare questo
audit in una tabella del paper va ricontrollato sull'originale se esistono sottoregole
aggiuntive, in particolare sotto VVC-002, come già segnalato in `TESI_MARTINO.md` §6.
Questo audit è coerente con l'estrazione, non con il PDF.

# Protocollo dell'ablation CAF

Scritto il 16 novembre 2026. Item C del `TODO.md`, blocco P2 di
`docs/PIANO_CREDITI_API.md`, da approvare prima di lanciare. Vincoli e buchi da
`docs/AUDIT_CAF.md`. Costi misurati, non stimati (`docs/costi_api.csv`).

**Correzione rispetto al piano del 14 novembre**: tre bracci invece di quattro, 216 item
invece di 240, e il braccio baseline non costa niente perché **è il corpus**. Il totale
scende da 225 $ a **circa 35 $**.

## 1. Domanda e ipotesi

La tesi del progetto è che con le regole CAF l'output converge a quanto chiesto
dall'utente. Qui si misura la parte che non richiede persone:

- **H1 (Control)**: iniettare le clausole Control nella richiesta alza l'Accuracy e abbassa
  il tasso di errore per famiglia, rispetto alla richiesta nuda.
- **H2 (Fix)**: applicare una correzione alla volta sugli esiti sotto soglia alza
  l'Accuracy, e il guadagno dipende dalla famiglia.
- **H3 (convergenza)**: il numero di iterazioni fino al passaggio è piccolo e decrescente,
  cioè il loop converge invece di oscillare.
- **Controipotesi da non nascondere**: le clausole Control sono quasi tutte conservative
  ("preserva", "non cambiare"), quindi possono aumentare NOACT, la famiglia più frequente
  (119 coppie su 432 con `executed=False`, judge locale sul gold). Se succede, è un
  risultato: il CAF compra precisione pagando in esecuzione.

## 2. Materiale

I **216 item zero-shot del gold** (`gold_manifest.csv`, `method=zero`): 18 per cella su 12
celle (4 encoding x 3 operazioni), gli stessi BEFORE e le stesse richieste già usate per la
validazione del judge. Nessun materiale nuovo, così l'ablation è confrontabile col corpus e
con l'human-eval di Gemini.

## 3. I bracci

Tre il 16 novembre, quattro dal 20 novembre: il braccio esecuzione del §11 e'
entrato dopo la decisione sull'audit.

| braccio | prompt | generazioni nuove |
|---|---|---|
| **baseline** | la richiesta nuda del corpus | **nessuna**: sono gli AFTER già nel gold |
| **Control** | richiesta + clausole Control (§4) | 216 |
| **esecuzione (Control+CAP-005)** | richiesta + clausole Control + CAP-005 (§11) | 216 |
| **CAF (Control+Fix)** | riusa l'output di Control, poi correzioni (§5) | circa 240 |

Il braccio **Control+Avoid è stato eliminato**: sui prompt del corpus Avoid non ha niente
da correggere, e il suo unico avviso vero (AVA-002, legenda) chiede parola per parola
quello che la clausola CAP-004 dice già, quindi il braccio coinciderebbe con Control
(`docs/AUDIT_CAF.md` §6, `python audit_avoid.py`). **Avoid si misura nello user study**,
dove le richieste le scrivono le persone.

## 4. Il prompt di Control

`caf/control.py` compone il prompt in modo deterministico e restituisce le clausole
applicate con il loro id: ogni item logga il prompt esatto che ha visto il modello.
Delle 11 clausole, 8 sono sempre applicabili; 3 hanno parametri e si riempiono dal
manifest, che è il motivo per cui il braccio Control è eseguibile sul gold senza parse
semantico:

| clausola | parametro | da dove |
|---|---|---|
| SPC-001 | `{targets}` | `target_id` + `chart_type` ("the bar with id 1") |
| SPC-002 | `{target_specs}` | `target_id` su `total_elements` |
| CNA-001 | `{colors}` | solo se la richiesta nomina un colore: **si riporta come applicata a un sottoinsieme**, non a tutti gli item |

**Misurato il 18 nov** (`python ablation_caf.py`, che costruisce i prompt col motore di `caf_engine/` senza spendere): sui 216 item zero-shot entrano **10 clausole su 11, tutte su tutti gli item**, e **CNA-001 non entra mai** (0/216), perche' nessuna richiesta del corpus nomina un colore: le EDIT chiedono di cambiare la palette senza dire quale. Nel paper si dichiara cosi': il braccio Control applica dieci clausole, e la precisione sugli attributi di colore resta non misurata su questo materiale.

## 5. Il loop Fix

Un fix alla volta, una variante nuova per fix, al massimo **3 iterazioni**, come la
modalità post-processing della tesi (Tabella 4.3) e come la GUI.

1. Si giudica l'output di Control col judge scelto in P0.
2. Se l'esito è sotto soglia (Accuracy < 3), le famiglie segnalate si mappano sui fix con
   `caf/fix.py::FIX_MAP`, deterministico: famiglia → sempre lo stesso fix.
3. Si applica **un** fix, si rigenera, si rigiudica. Stop al passaggio o alla terza
   iterazione.

Tre cose da tenere separate nell'analisi, altrimenti il risultato non è interpretabile:

- **Fix `local` contro fix `prompt`.** `VVC-001` normalizza il canvas senza modello: un
  guadagno suo non è un guadagno del modello. Nella heatmap vanno due righe.
- **TEXT resta scoperto.** `TCV-001` richiede un OCR che non esiste: sul gold il fix
  testuale non si applica e va dichiarato, non simulato.
- **QUALITY dipende solo dal giudice.** `TCV-002` non ha metrica model-free di sfocatura.
  Va aggiunta (varianza del laplaciano) prima di lanciare, oppure dichiarata assente.

Nota di implementazione: `fix.detect` si aspetta `families: {codice: {flag, evidence}}`,
il judge v3 restituisce `families: {codice: bool}`. Serve un adattatore di tre righe, non
una modifica del judge.

## 6. Generazione

**Lo stesso percorso del corpus**, non una scorciatoia: `gpt-image-1.5`, quality `medium`,
via il tool `image_generation` guidato da `gpt-4.1-mini` come in
`bulk_zero_three_safe.py`. Cambiare modello o endpoint romperebbe il confronto col corpus e
con l'human-eval di Gemini. Seed e manifest dichiarati, run resumabile.

**Controllo di deriva del modello.** Il baseline è stato generato mesi fa, Control viene
generato oggi: se il modello è cambiato, parte della differenza non è del CAF. Si
rigenerano **36 item a prompt nudo oggi** (3 per cella) e si confronta la distribuzione di
Accuracy con quella degli AFTER archiviati. Costa 2,3 $ e protegge il risultato principale.
Se la deriva c'è, il baseline si rigenera tutto (altri 14 $) invece di riusare gli archivi.

## 7. Misure e analisi

- **Primaria**: Accuracy media 1-4 per braccio, con IC bootstrap, complessiva e per cella.
- Tasso di esecuzione (`executed`) per braccio: è il contrappeso di H1.
- Tasso per famiglia di errore, 8 famiglie, per braccio: dice *quali* errori il Control
  previene e quali no.
- **Heatmap Accuracy prima e dopo Fix per famiglia** (modello: tesi di Emilio, Sez. 7.3.4),
  con la riga dei fix `local` separata.
- **Iterazioni fino al passaggio**: distribuzione e quota di item che non convergono in 3.
- Tutto per cella bilanciata, 18 item per cella: con tre bracci sono 54 osservazioni per
  cella, abbastanza per il contrasto principale, non per effetti di interazione fini. Si
  riporta come ablation, non come esperimento fattoriale completo.

## 8. Costo misurato

| voce | quantità | $ |
|---|---|---|
| baseline | 0 generazioni (è il corpus) | 0 |
| Control | 216 generazioni x 0,0645 | 13,9 |
| Fix, circa 240 iterazioni | 240 x 0,0645 | 15,5 |
| giudizi dei nuovi output, circa 456 | 456 x 0,0139 | 6,3 |
| controllo di deriva, 36 item | 36 x 0,0645 + giudizi | 2,8 |
| **totale** | | **circa 38 $** |

I giudizi del baseline esistono già: li produce la griglia P0, gratis per l'ablation.

## 9. Limiti da dichiarare nel paper

1. Avoid non è nell'ablation (§3): si misura con persone.
2. Il fix testuale non si applica senza OCR (§5).
3. CNA-001 copre solo gli item che nominano un colore (§4).
4. Il giudice è uno strumento validato contro la crowd, non la verità: l'intervallo di
   confidenza dell'agreement va propagato nelle conclusioni dell'ablation.
5. Un modello immagine, una famiglia di prompt: non è uno studio di generalizzazione fra
   modelli.

## 10. Prima di lanciare

- [ ] P0 chiusa e configurazione del judge scelta per QWK contro la crowd (serve la crowd).
- [ ] Metrica model-free di sfocatura per TCV-002, o dichiarazione che manca.
- [ ] Filtro per similarità di VVC-002, che oggi è solo un prompt (`changed_outside`
      esiste già in `caf/fix.py::pixel_signals`).
- [ ] Adattatore `families` fra judge v3 e `fix.detect`.
- [ ] Ok dell'autore e del prof sui 38 $ e su questo disegno a tre bracci.

## 11. Braccio esecuzione: CAP-005, deciso il 20 novembre 2026

**Perche'.** L'audit (`docs/AUDIT_CAF.md` §4) ha trovato una sola famiglia senza nessuna
prevenzione Control: NOACT, cioe' il modello che restituisce il mockup intatto. La tesi la
mappa su CAP-001, che vieta il cambiamento in piu' senza imporre quello richiesto, e tutte
le clausole del gruppo CAP preservano qualcosa. NOACT e' anche la famiglia piu' frequente
nel nostro materiale (119 coppie su 432, judge locale sul gold, non ancora validato). Le
due vie erano: correggere la mappatura, o aggiungere la clausola e dichiararla. L'autore ha
scelto la seconda il 20 novembre, con la condizione di misurarla.

**La clausola.** `CAP-005 Execution Mandate`, in `caf_engine/rules.py`, senza parametri,
quindi applicabile a qualunque richiesta:

> The requested change must be present in the output: returning the input image unchanged
> is not an acceptable output.

E' l'unica regola del catalogo che non viene dalla tesi. Il catalogo passa da 22 a 23
regole (12 Control, 6 Avoid, 5 Fix); `python -m caf_engine.selftest` lo verifica.

**Disegno.** Gli stessi 216 item zero-shot, gli stessi BEFORE, le stesse richieste. Il
braccio esecuzione aggiunge CAP-005 e **differisce dal braccio Control per quella sola
clausola**: verificato su tutti e 216 i prompt. Il braccio Control generato il 19 novembre
resta il controllo, ed e' rigenerabile byte per byte (`python ablation_caf.py --arm control`
riproduce `control_prompts.csv` identico, SHA-256 confrontato il 20 nov), perche' la
clausola si esclude per id e non per posizione.

**Misure, fissate prima di vedere i punteggi.**

1. **Primaria**: tasso di esecuzione (assenza di NOACT) nel braccio esecuzione contro il
   braccio Control, sulle 216 coppie, col giudice scelto dalla crowd.
2. **Stratificazione obbligatoria**: in **140 richieste su 216** il generatore ha aggiunto
   da se' una frase di salvaguardia che autorizza a non toccare niente se il bersaglio non
   si identifica (70 DELETE e 70 GENERATE; in EDIT non e' mai comparsa). La clausola la
   contraddice, quindi i due gruppi si riportano separati: 140 con salvaguardia e 76 senza,
   di cui 72 EDIT.
3. **Secondarie**: Accuracy media per braccio con intervallo bootstrap, e tasso per famiglia
   (se cresce UNREQ, la clausola compra esecuzione pagando in modifiche non richieste: e' la
   controipotesi del §1 al rovescio e si riporta).
4. **Potenza**: con 216 item per braccio e un tasso di NOACT di partenza intorno al 27 per
   cento, il confronto vede una differenza di circa 12 punti percentuali con potenza 0,8 a
   alfa 0,05. Differenze piu' piccole si riportano come descrittive, senza test.

**Costo.** 216 generazioni x 0,0645 $ = **13,93 $**, stessa configurazione di servizio del
corpus. Registrato in `docs/registro_run.csv` da `ablation_run.py`.

**Limiti da dichiarare.** La clausola e' misurata solo zero-shot e solo su questo materiale;
il tasso di NOACT di partenza viene da un giudice non ancora validato, quindi la soglia di
potenza e' indicativa; e in 140 item su 216 il confronto misura la clausola **contro** la
salvaguardia del generatore, non su richieste neutre.

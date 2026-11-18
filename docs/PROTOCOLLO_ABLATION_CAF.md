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

## 3. I tre bracci

| braccio | prompt | generazioni nuove |
|---|---|---|
| **baseline** | la richiesta nuda del corpus | **nessuna**: sono gli AFTER già nel gold |
| **Control** | richiesta + clausole Control (§4) | 216 |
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

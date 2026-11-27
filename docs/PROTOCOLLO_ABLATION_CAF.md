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


## 12. Dal gold al corpus: il braccio CAF su tutte le coppie zero-shot (25 nov 2026)

Chiesto dal prof il 25 novembre: il giro di CAF va fatto sul corpus, non sui 216 item del
gold, e il risultato e' una coppia di heatmap, senza CAF e con CAF, nella forma della figura
dello studio preliminare. I crediti OpenAI scadono a febbraio, quindi il vincolo non e' il
prezzo: la regola e' spendere dove la spesa compra un claim del paper.

### 12.1 Materiale

Il manifest del corpus lo scrive `corpus_manifest.py`, nella stessa forma di
`gold_manifest.csv`, dalle due run sequenziali che il charter fissa come insieme di analisi
dal 10 luglio 2026. Verificato il 25 novembre: **42.190 coppie, 24 celle, da 1.755 a 1.759
per cella, ratio 1,00**, zero BEFORE mancanti sul disco. Il solo zero-shot: **21.100 coppie,
12 celle, 1.758 e 1.759 per cella**.

Due proprieta' del manifest contano per l'analisi.

**Chiave di join.** Nei verdetti del corpus la colonna `pair_id` e' vuota e l'unica chiave
stabile e' il nome del PNG, che porta round, cella, immagine sorgente e regime. Il manifest
usa `<run_name>__<stem>`, unico anche fra le due run, e tiene `baseline_output` per appaiare
ogni coppia del braccio CAF al suo AFTER gia' giudicato. Il confronto e' quindi **appaiato
coppia per coppia**, non fra due medie di celle.

**Ordine interlacciato.** Le righe escono una per cella a giro, mescolate dentro la cella con
seme 20261125. Una run fermata a meta' lascia un prefisso bilanciato, quindi la heatmap resta
leggibile su una run interrotta e l'n raggiunto si dichiara.

### 12.2 Bracci e regimi

| braccio | materiale | immagini | costo |
|---|---|---|---|
| baseline | gli AFTER del corpus, gia' giudicati | 0 | 0 |
| CAF (Control + CAP-005) | 21.100 coppie zero-shot | 21.100 | 1.361 $ |
| loop Fix, tre giri al massimo sulle coppie sotto soglia | circa 19.580 | circa 1.263 $ |
| | **totale** | **circa 40.680** | **circa 2.624 $** |

Le clausole entrano **tutte insieme in un prompt solo**, come chiede il prof: 11 su 12 su
tutti i 21.100 item. CNA-001 non entra mai, come sul gold, perche' nessuna richiesta del
corpus nomina un colore, e la precisione sugli attributi di colore resta non misurata su
questo materiale.

**Il three-shot resta baseline.** Rigenerarlo sotto CAF vuole tre passaggi per coppia, cioe'
63.270 immagini e 4.082 $ per la sola seconda meta', e il corpus ha gia' misurato che il
three-shot non migliora lo zero-shot. La caratterizzazione resta su 24 celle, il confronto
CAF su 12, e la cosa si dichiara nei limiti.

### 12.3 Condizioni di arresto, fissate prima della run

`ablation_run.py` prende `--budget`, `--stop-at` e `--max-error-rate`, le legge prima di ogni
richiesta nuova e scrive nel registro quale ha fermato la run. Nessuna delle tre dipende da
quello che la run misura, quindi fermarsi non seleziona il risultato. Il resume era gia' nello
script: un item con il PNG scritto e non vuoto viene saltato, quindi la run riparte con lo
stesso comando dopo una caduta di rete o di VPN.

### 12.4 Ritmo, che e' il vincolo vero

Misurato in sequenza sui bracci del 19 e 20 novembre: 17,5 s per immagine, 3,4 al minuto, cioe'
199 ore su 40.680 immagini. Il tetto lo decide l'API, non il codice, e si legge dal primo lotto
reale a 12 paralleli. A 12 immagini al minuto la run vale 56 ore, a 20 ne vale 34, a 40 ne vale
17. Il giudizio sul box costa zero, vale 18 ore a 1,6 s per coppia e si accavalla alla
generazione. Sotto le 12 al minuto la run non chiude entro il 2 dicembre e si riporta il
prefisso bilanciato.

### 12.5 Giudice del loop Fix

Il loop Fix ha un giudice dentro, e la configurazione validata arriva con la chiusura della
crowd del 27 novembre. Il routing dei fix si fa quindi con il giudice locale sul box, che e'
gia' li' e non costa, e i risultati finali si rigiudicano con la configurazione vincente, che
e' gratis. Nel paper si dichiara cosi': il fix e' stato scelto da un giudice, l'esito e'
misurato dal giudice validato.

### 12.6 Catena di comandi

    python corpus_manifest.py --method zero
    python ablation_caf.py --arm exec --manifest corpus_manifest.csv --method zero \
        --out analisi/ablation_corpus
    python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero \
        --out analisi/ablation_corpus --workers 12 --budget 1400 --limit 48

Il `--limit 48` del primo lotto serve a leggere il ritmo a 12 paralleli, costa 3,10 $ e le
immagini restano nel braccio. Tolto il limite, la run prosegue da dove e' arrivata.


## 13. Sotto-braccio CNA-001: richieste che nominano un colore (25 nov 2026)

Preparato il 25 novembre, **da lanciare solo se la catena principale e' in piedi il 28**.
Non e' sul percorso critico: chiude un buco dichiarato, non ne apre uno nuovo.

### 13.1 Perche'

CNA-001 (Attribute Precision) trasforma il nome di un colore nel suo HEX esatto e si attiva
solo se la richiesta nomina un colore. Le EDIT del corpus chiedono di cambiare la palette
lasciando la scelta al modello ("Choose colours that are clearly different"), quindi sui
21.100 item del braccio principale **CNA-001 non entra mai** e la precisione sugli attributi
di colore resta non misurata.

Il buco vale la pena di chiuderlo perche' COLOR non e' una famiglia marginale. Sul corpus
zero-shot, distribuzione del giudice prima dell'agreement: **COLOR e' la seconda famiglia,
35,4% delle coppie**, dietro LAYOUT (54,1%) e davanti a UNREQ (33,0%), e sulle sole EDIT
arriva al **61,3%**. La mappa di prevenzione (`caf_engine.rules.PREVENT`) assegna a COLOR due
regole Control, CNA-001 e CNA-002: il braccio principale ne misura una, CNA-002, che entra su
tutti i 21.100 item, quindi la famiglia resta coperta ma a meta'.

### 13.2 Disegno

Due bracci sullo stesso materiale e sulla stessa richiesta, che differiscono per **una
clausola sola**, come il braccio esecuzione isola CAP-005:

| braccio | clausole | generazioni |
|---|---|---|
| `control` | le 11 che entrano anche nel braccio principale, senza CNA-001 | 300 |
| `exec` | le stesse piu' CNA-001 | 300 |

Niente braccio a richiesta nuda: il confronto nudo contro Control sta gia' nel braccio
principale. La differenza fra questi due e' l'effetto di CNA-001 e di nient'altro.

**Materiale.** 300 coppie EDIT zero-shot, 75 per encoding, estratte con seme 20261126 da
`corpus_manifest.csv`.

**Richiesta riscritta.** Dalla richiesta del corpus si nomina il colore nella prima riga e si
toglie la frase che lasciava la scelta al modello; le righe "Do not ..." restano parola per
parola. Il colore viene da una tavolozza di sei nomi che il motore riconosce (magenta, teal,
gold, navy, brown, violet), assegnati a giro dentro ogni encoding, quindi ogni encoding li
vede tutti. Esempio: `Change only the colour of all bars to magenta.`

**Verificato il 25 novembre, a secco.** 300 item, 75 per encoding, colori 52/52/52/48/48/48.
Nel braccio `exec` CNA-001 entra su **300 su 300**; nel braccio `control` non entra mai.
Confrontando i 300 prompt a coppie, la differenza ha **una sola forma**: una riga aggiunta,
`- Use these exact colors: <nome> = <HEX>.`, e niente tolto. La richiesta di base e' identica
fra i due bracci e coincide con il `prompt_text` del manifest, che e' quello che vede il
giudice.

**Costo:** 600 generazioni, **38,70 $**, circa 15 minuti al ritmo misurato di 40-50 immagini
al minuto.

### 13.3 Limite da dichiarare

La richiesta riscritta e' uno stimolo nuovo, quindi il tasso di errore COLOR di questi bracci
**non si confronta con quello del corpus**. Qui si misura l'effetto marginale di CNA-001 su
richieste che nominano un colore, non il colore del corpus. La riscrittura toglie anche una
formulazione vaga che Avoid segnalerebbe (AVA-001, "clearly different"), quindi il contrasto
non e' solo CNA-001 contro niente ma CNA-001 contro una richiesta gia' piu' precisa: e' un
confronto conservativo, che semmai sottostima l'effetto.

### 13.4 Comandi

    python ablation_colore.py
    python ablation_run.py --arm control --manifest analisi/ablation_colore/colore_manifest.csv \
        --method zero --out analisi/ablation_colore --workers 12 --budget 25
    python ablation_run.py --arm exec --manifest analisi/ablation_colore/colore_manifest.csv \
        --method zero --out analisi/ablation_colore --workers 12 --budget 25
    python ablation_manifest.py --arm control --manifest analisi/ablation_colore/colore_manifest.csv --dir analisi/ablation_colore
    python ablation_manifest.py --arm exec --manifest analisi/ablation_colore/colore_manifest.csv --dir analisi/ablation_colore

Poi i due bracci si giudicano come gli altri e si leggono con `analisi_ablation.py`. Nessuno
script e' stato modificato per questo sotto-braccio: i nomi `control` ed `exec` in una
cartella diversa bastano.


## 14. La clausola di salvaguardia ha due forme, e la prima sola non basta (26 nov 2026)

Scoperto il 26 novembre controllando la semantica del braccio sul corpus, prima che i bracci
venissero letti.

**Il fatto.** Il generatore ha scritto la clausola di salvaguardia in due forme:
`IMPORTANT:` nelle richieste DELETE e GENERATE, `IMPORTANT fallback:` nelle EDIT. La variabile
di stratificazione usava la regex `^IMPORTANT:`, che prende le prime due e **manca ogni EDIT**.

**Quanto cambia.** Sui 216 item zero-shot del gold:

| lettura | con salvaguardia | senza |
|---|---|---|
| solo `^IMPORTANT:` (fino al 25 nov) | 140 | 76, di cui 72 EDIT |
| le due forme (dal 26 nov) | **209** (140 `important` + 69 `fallback`) | **7** (3 EDIT, 2 DELETE, 2 GENERATE) |

Sul corpus zero-shot la copertura e' la stessa: 6.782 su 7.036 DELETE e 6.780 su 7.032
GENERATE in forma `IMPORTANT:`, 6.780 su 7.032 EDIT in forma `IMPORTANT fallback:`.

**Che cosa ne consegue.** Lo strato che il protocollo chiamava il confronto pulito per
CAP-005, 76 item di cui 72 EDIT, **non e' pulito**: 69 di quei 76 portano la salvaguardia
nella formulazione delle EDIT. Lo strato davvero senza salvaguardia conta 7 item, troppo pochi
per reggere qualcosa. La conclusione si capovolge in meglio per la motivazione di CAP-005: il
generatore ha autorizzato l'inazione **quasi sempre**, su 209 richieste su 216, che e'
esattamente la storia di NOACT. Il confronto fra i due strati diventa un confronto fra due
formulazioni della salvaguardia, non fra presenza e assenza.

**Cosa e' stato corretto.** `ablation_manifest.py` e `covariate_corpus.py` leggono ora
`^IMPORTANT(?: fallback)?:`, e il manifest dei bracci porta una colonna nuova,
`forma_salvaguardia`, con `important`, `fallback` o vuoto: la stratificazione si puo' leggere
per presenza o per forma senza rietichettare niente.

**Cosa resta da correggere.** La frase in `paper/sections/06_evaluation.tex` che riporta
140 e 76 (riga 178 e seguenti) e il commento `% source:` sotto di essa. Il numero giusto e'
209 contro 7, e la lettura cambia. Voce T26 in `paper/TODO_PAPER.md`.

**Niente di tutto questo tocca le immagini.** La regex serviva solo a etichettare in fase di
analisi: i prompt mandati al modello non la usano, quindi il braccio in corso resta valido e
non va rigenerato.


## 15. Il pannello senza CAF non si giudica, si ritaglia (26 nov 2026)

Costruito il 26 novembre con `baseline_corpus.py`, a costo zero.

**Il fatto.** Le due heatmap confrontano le stesse 21.100 coppie zero-shot con e senza le
clausole. Il pannello con CAF nasce giudicando le immagini del braccio; il pannello senza
CAF **esiste gia'**: sono i verdetti del labeling del corpus, 42.183 JSON usabili scritti dal
giudice v3 sul box. `baseline_corpus.py` li ritaglia sulle coppie del braccio e li scrive
nella forma di `eval_report.csv`, quella che `analisi_ablation.py` legge. Nessuna chiamata,
nessuna GPU, nessun credito.

**Chiave e copertura.** La chiave e' `<nome run>__<stem del PNG>`, la stessa di
`corpus_manifest.py`, perche' i verdetti del corpus hanno `pair_id` vuoto; il nome della run
viene dalla cartella in cui il verdetto sta, lo stem dal suo `output_path`, quindi la chiave
non dipende da dove e' montato il disco. Copertura: **21.099 su 21.100**. La coppia che manca,
`bulk_seq_000200__r00102_c06_41224_zero`, e' una delle 7 che il giudice non chiude: va
scartata anche dal pannello con CAF, perche' l'appaiamento e' per item e un item senza gemello
non si sottrae.

**Condizione di confrontabilita', vincolante.** Il corpus e' stato etichettato con
`fewshot: null`, temperatura 0, seme 42, template `f7f7b5fcc48e`. Il braccio con CAF va
giudicato **senza `--fewshot`**: un giudice con esempi nel prompt e' un altro strumento di
misura, e due pannelli misurati con strumenti diversi non si sottraggono. Lo script scrive la
configurazione ereditata in `eval_baseline/judge_config.json` e, quando
`eval_exec/judge_config.json` esiste, confronta le due chiave per chiave e dichiara i pannelli
non confrontabili se divergono. Le colonne sono controllate contro un report vero
(`gold_eval_v3_fewshot/eval_report.csv`): 18 su 18.

**Il pannello, per cella.** Accuracy media sulla scala 1-4, quota di esecuzione, quota di
`auto_reject`:

| cella | n | Accuracy | esecuzione | auto_reject |
|---|---|---|---|---|
| DELETE/bar | 1.759 | 1,48 | 60,1% | 56,2% |
| DELETE/line | 1.759 | 1,59 | 58,8% | 52,6% |
| DELETE/pie | 1.759 | 1,53 | 79,7% | 51,8% |
| DELETE/scatter | 1.759 | 2,15 | 86,5% | 20,0% |
| EDIT/bar | 1.758 | 1,52 | 45,4% | 64,7% |
| EDIT/line | 1.757 | 1,74 | 47,1% | 67,7% |
| EDIT/pie | 1.758 | 2,44 | 97,3% | 12,0% |
| EDIT/scatter | 1.758 | 3,36 | 94,9% | 15,1% |
| GENERATE/bar | 1.758 | 1,41 | 94,9% | 67,9% |
| GENERATE/line | 1.758 | 1,21 | 99,2% | 83,4% |
| GENERATE/pie | 1.758 | 1,59 | 92,0% | 53,6% |
| GENERATE/scatter | 1.758 | 2,77 | 93,5% | 12,3% |

Famiglie, quota di coppie con almeno un'occorrenza: LAYOUT 54,1%, COLOR 35,4%, UNREQ 33,0%,
LGND 32,5%, OVERGEN 29,7%, TEXT 24,7%, NOACT 13,0%, QUALITY 2,8%. Sono gli stessi marginali
misurati sul corpus intero il 25 novembre, che e' il controllo di coerenza piu' semplice che
il ritaglio potesse passare.

**Asimmetria fra i regimi, e perche' conta.** Sugli stessi 42.183 verdetti, separati per
regime: zero-shot Accuracy **1,900** e `auto_reject` 46,5%, three-shot Accuracy **1,560** e
`auto_reject` 69,6%. Il braccio CAF gira sulla meta' con l'Accuracy piu' alta, cioe' quella
con **meno spazio di miglioramento**: il confronto delle due heatmap e' conservativo per
costruzione. Questo rafforza anche il risultato ereditato "three-shot non aiuta": qui, su
`gpt-image-1.5` e col giudice v3, three-shot sta 0,34 punti sotto.

**Che cosa non e'.** Nessuno di questi numeri e' una misura finche' l'accordo col giudizio
umano non e' stabilito. Sono il pannello di partenza, non un risultato: entrano nel paper
dopo la chiusura della crowd, e con la configurazione di giudice che l'agreement promuove.
Rigiudicare non costa niente.


## 16. L'ablation sui 216: l'effetto cambia segno fra le operazioni (26 nov 2026)

Giudicati il 26 novembre, dopo il rimedio sul box, con la configurazione del corpus
(`fewshot: null`, temperatura 0, seme 42, template `f7f7b5fcc48e`): 468 coppie in circa
13 minuti, **zero dollari**. Baseline config-matched: `gold_eval_v3_nofewshot/eval_report.csv`.
Un solo `judge error` resta nel braccio esecuzione, quindi l'appaiamento con quel braccio
sta su 215 item invece di 216.

### 16.1 I bracci

| braccio | n | esecuzione | Accuracy | esito positivo | NOACT | LAYOUT |
|---|---|---|---|---|---|---|
| baseline | 216 | 81,0% | 1,93 | 23,6% | 16,2% | 52,8% |
| control | 216 | 86,1% | **2,01** | 24,5% | **12,0%** | 50,0% |
| esecuzione | 216 | 87,0% | 1,98 | 21,3% | 13,0% | **43,5%** |
| deriva | 36 | 77,8% | 2,06 | 33,3% | 19,4% | 55,6% |

Nessuna differenza sulla quota di esecuzione raggiunge i 12 punti che 216 item per braccio
risolvono, quindi tutte restano descrittive: `control - baseline` vale +5,1 punti,
`esecuzione - control` vale +0,9.

### 16.2 Il risultato vero: l'aggregato nasconde due effetti opposti

Differenza di Accuracy **appaiata per item**, media e intervallo al 95%:

| confronto | strato | n | differenza |
|---|---|---|---|
| control - baseline | tutte | 216 | +0,083 +- 0,159 |
| control - baseline | DELETE | 72 | **+0,208 +- 0,201** |
| control - baseline | EDIT | 72 | -0,292 +- 0,330 |
| control - baseline | GENERATE | 72 | **+0,333 +- 0,260** |
| esecuzione - baseline | tutte | 215 | +0,042 +- 0,151 |
| esecuzione - baseline | EDIT | 71 | **-0,394 +- 0,277** |
| esecuzione - baseline | GENERATE | 72 | **+0,472 +- 0,282** |
| esecuzione - control | tutte | 215 | -0,042 +- 0,141 |

In grassetto gli intervalli che non contengono lo zero. L'aggregato e' compatibile con zero
**perche' e' la media di un guadagno e di una perdita**, non perche' le clausole non facciano
niente:

- **GENERATE: le clausole guadagnano.** Accuracy 1,78 -> 2,11 -> 2,25 lungo i tre bracci,
  esito positivo 15,3% -> 25,0% -> 30,6% (raddoppiato), NOACT 41,7% -> 30,6%, LAYOUT
  50,0% -> 37,5%. Monotono.
- **EDIT: le clausole perdono.** La quota di esecuzione sale 70,8% -> 77,8% -> 85,9%, ma
  l'Accuracy scende 2,32 -> 2,03 -> 1,94 e l'esito positivo crolla 41,7% -> 27,8% -> 19,4%.
  CAP-005 fa esattamente quello che dichiara, cioe' costringe ad agire, e su EDIT agire
  rende peggio che astenersi.
- **DELETE: Control guadagna, CAP-005 lo annulla.** Accuracy 1,69 -> 1,90 -> 1,74, esito
  13,9% -> 20,8% -> 13,9%.

La lettura meccanica: le clausole aiutano quando il modello deve **aggiungere** contenuto e
danneggiano quando deve **modificare** contenuto esistente, perche' l'obbligo di agire lo
porta a ridisegnare e a rompere cio' che c'era.

### 16.3 Perche' il braccio da 21.100 ora serve davvero

A 72 item per operazione l'intervallo e' +-0,26 fino a +-0,33, cioe' appena sotto l'effetto.
Sul corpus ci sono **1.758 coppie per cella**: lo stesso intervallo si restringe di circa 4,9
volte, intorno a **+-0,06**. Un effetto che **cambia segno fra le celle** si misura solo per
cella, e la figura giusta per mostrarlo e' esattamente la coppia di heatmap chiesta dal prof.
Senza il braccio grande il risultato resterebbe un aggregato nullo con due anedotti dentro.

### 16.4 Limiti da dichiarare

- 216 item, 72 per operazione: intervalli larghi, nessuna differenza di esecuzione sopra la
  soglia di risoluzione dichiarata.
- Il giudice non e' ancora validato contro il giudizio umano. Questi numeri si rifanno con la
  configurazione che l'agreement promuove, e rigiudicare non costa niente.
- **Deriva**: sulle stesse 36 coppie e con lo stesso prompt di luglio l'esito positivo e'
  +13,9 punti. Su 36 item non e' una misura, ma vieta di dichiarare lo strumento identico a
  quello di luglio.
- Lo strato "senza clausola di salvaguardia" conta **7 item** dopo la correzione della
  sez. 14, quindi non sostiene niente. Tutti e quattro i manifest dei bracci sono stati
  rigenerati il 26 novembre e dicono 209 contro 7 (la deriva 36 contro 0), cosi' la
  stratificazione e' coerente fra i bracci: prima `manifest_control.csv` portava ancora la
  lettura vecchia e vinceva lei nel concatenamento.


## 17. Il braccio Fix: una passata di correzione guidata dal verdetto (26 nov 2026)

Preparato il 26 novembre con `ablation_fix.py`, **provato a secco e non lanciato**. Il
disegno e' fissato prima dei dati, come la regola della sez. 15 della preregistrazione.

### 17.1 Perche'

La sez. 16 dice che le clausole nel prompt aiutano dove il modello **aggiunge** contenuto e
danneggiano dove lo **modifica**: su EDIT l'esecuzione sale da 70,8% a 85,9% e l'esito
positivo scende da 41,7% a 19,4%. Le clausole non possono aggiustare quel caso, perche'
agiscono prima di vedere il risultato. Il passo Fix agisce dopo: legge il verdetto del
giudice, mappa le famiglie di errore sulle correzioni di `caf_engine.fix` e rimanda
l'immagine al modello con l'istruzione di correggere quello e nient'altro.

E' la meta' del framework che il braccio Control non misura, ed e' la tesi del progetto: il
loop col giudice dentro, non il prompt piu' lungo.

### 17.2 Disegno

**Appaiato per item.** La stessa coppia ha l'Accuracy del braccio CAF e quella dopo il Fix,
giudicate dallo stesso giudice con la stessa domanda.

**L'immagine di partenza del Fix e' l'output del braccio CAF**, non il BEFORE: il Fix
corregge l'artefatto, non rifa' la richiesta. Per il giudice, invece, il BEFORE resta
l'originale e la richiesta resta quella del corpus **per intero**: verificato su 181 righe su
181 che il `prompt_text` del manifest del Fix e' identico a quello del pannello CAF, quindi la
domanda non cambia fra i pannelli.

**Una passata, con tutte le correzioni applicabili insieme.** `caf_engine.fix` propone le
correzioni una alla volta, una variante per fix. Qui si compongono in un unico prompt, nello
ordine delle famiglie della tassonomia. E' la richiesta esplicita dell'autore senior ("di
quelle applicabili vengono applicate tutte in batteria e si valuta l'errore") ed e' l'unica
forma che sta nel tempo rimasto; la versione una alla volta resta possibile sugli stessi
item, perche' i verdetti sono grezzi.

**La richiesta dentro i modelli di fix e' la sola prima riga** del prompt del corpus. Il
prompt del corpus porta anche il conteggio degli elementi, le righe "Do not ..." e la
clausola di salvaguardia che autorizza a non fare niente: dentro un prompt di Fix quella
clausola si contraddice da se', perche' il Fix esiste per correggere.

**Selezione condizionata all'esito, dichiarata.** Entrano solo le coppie che il giudice
**non** ha accettato (`route` diverso da `auto_accept`): dove non c'e' errore il Fix non ha
niente da correggere, e includerle diluirebbe l'effetto con zeri. Il confronto resta
appaiato **dentro** quelle coppie e non si estende alle altre. Campione: 150 per cella, seme
20261127.

**Il campione si puo' prendere da un prefisso del giudizio, e resta un campione.**
`corpus_manifest.py` intercala le celle un giro per volta e mescola dentro ogni cella col
seme 20261125, fissato il 25 novembre prima che esistesse un verdetto; `evaluate_outputs.py`
lavora nell'ordine del manifest. Verificato il 26 novembre su un giudizio in corso: 1.025
verdetti, **85 o 86 per cella**, e 1.025 su 1.025 appartenenti al prefisso del manifest.
Quindi un prefisso e' un campione casuale stratificato e il braccio Fix non deve aspettare la
fine delle 21.100: `ablation_fix.py` controlla da se' che le celle siano bilanciate (scarto
non oltre 2) e procede, dichiarandolo; se sono sbilanciate si ferma, perche' allora il
report non e' un prefisso del manifest ma qualcosa d'altro, per esempio una run ripresa o
due report uniti.

### 17.3 Ipotesi, dichiarate prima

- **H5.** Sulle coppie selezionate, l'Accuracy dopo il Fix e' maggiore di quella del braccio
  CAF. Seme di stima: +0,21 su 4 dal campione piccolo del precedente Gemini, mai confermato.
- **H6.** Il recupero e' **maggiore su EDIT** che su GENERATE, perche' su EDIT il braccio CAF
  lascia piu' da correggere.
- **H7.** Il recupero e' maggiore dove il verdetto segnala famiglie che hanno una correzione
  diretta (LAYOUT, COLOR, UNREQ, OVERGEN) che dove segnala TEXT, corretta piu' debolmente.

### 17.4 Verificato a secco sul gold giudicato

Su `analisi/ablation/eval_exec` (216 item, giudicati il 26 nov), con 18 per cella:

- 195 candidati su 216 (21 accettati dal giudice escono), **181 con almeno una correzione a
  pagamento**; 14 escono perche' le loro correzioni sono tutte locali o nessuna.
- 12 celle, da 8 a 18 per cella: lo squilibrio e' inevitabile, perche' il numero di coppie
  non accettate per cella varia (GENERATE/scatter ne ha 8).
- Famiglie da correggere: LAYOUT 51,9%, COLOR 37,6%, OVERGEN 30,9%, UNREQ 29,8%, TEXT 19,9%,
  LGND 19,3%, NOACT 9,4%, QUALITY 1,1%. Regole: RAC-001 su 177, VVC-002 su 54, TCV-001 su 36,
  TCV-002 su 2.
- Accuracy media del braccio CAF su queste 181: **1,751**, piu' bassa dell'1,98 del braccio
  intero, come deve essere dato che sono le non accettate.
- Preventivo: **11,67 $**. Catena provata con `ablation_run.py --arm fix --dry-run`: 181 item,
  12 celle, zero immagini di partenza mancanti.

### 17.5 Limiti da dichiarare

- **I fix locali non entrano mai.** VVC-001 normalizza la tela, ma il percorso di generazione
  di `ablation_run.py` ripristina gia' l'aspetto originale, quindi non c'e' niente da
  normalizzare: 0 su 181. Il braccio Fix qui e' interamente una passata di prompt.
- **TEXT senza OCR.** I modelli di TCV-001 vorrebbero i testi persi, che si otterrebbero
  confrontando l'OCR delle due immagini. Senza OCR il modello riceve la formulazione generica
  "the original labels", quindi TEXT e' corretta piu' debolmente delle altre famiglie. E'
  l'ipotesi H7.
- **Selezione condizionata**: i risultati non si estendono alle coppie accettate.
- **Una sola passata**: niente iterazione fino a convergenza, che e' la forma piena del loop.
  Si dichiara come limite e come lavoro futuro.

### 17.6 Comandi, come sono andati davvero

Lo script lavora su un prefisso del report del braccio CAF quando le celle sono bilanciate
(sez. 17.2), e si ferma se non lo sono. Non serve `ablation_manifest.py`: quello e' scritto
intorno ai 216 item del gold, mentre `fix_manifest.csv` porta gia' `before_path` (il BEFORE
del corpus, che e' quello che il giudice deve vedere) e `after_path`, cioe' le due colonne
che `evaluate_outputs.py` rinomina da se' in `original_image_path` e `output_path`.

    python ablation_fix.py                     # 1.060 coppie da 1.800, niente speso
    python ablation_run.py --arm fix --manifest analisi/ablation_fix/fix_manifest.csv \
        --out analisi/ablation_fix --input-col input_path --workers 12 --budget 72
    python evaluate_outputs.py --gold analisi/ablation_fix/fix_manifest.csv \
        --prompt-version v3 --backend vllm --host http://192.168.33.21:8000 --model judge \
        --workers 24 --out-dir analisi/ablation_fix/eval_fix --no-annotate --resume
    python analisi_fix.py

**Niente `--fewshot`**, come per il braccio CAF e per il pannello nudo: il corpus e'
etichettato con `fewshot: null` e `analisi_fix.py` si ferma se le tre configurazioni del
giudice non coincidono.

Generazione del 26 novembre: 1.060 immagini, **zero errori**, 23,7 minuti a 44,6 al minuto,
**68,37 $**. Le 740 coppie uscite dalle 1.800 selezionate "senza correzioni a pagamento"
sono esattamente i timeout del giudice (sez. 18), quindi il braccio ha usato solo verdetti
veri.

Sul gold, se serve una prova a 11,67 $ prima di impegnare il corpus, bastano
`--eval analisi/ablation/eval_exec --arm-results analisi/ablation/exec_results.csv
--manifest analisi/ablation/manifest_exec.csv --out analisi/ablation_fix_gold --per-cell 18`.


## 18. Il corpus risponde: effetti che cambiano segno, senza una legge che li predica (26 nov 2026)

Primo pezzo di corpus giudicato: **4.154 coppie appaiate pulite su 21.100**, 346 per cella,
prefisso stratificato del manifest (sez. 17.2). Non sono i numeri finali del paper: la run
completa stringe gli intervalli di circa 2,2 volte. Sono abbastanza per fissare i segni.

Il giudizio si e' interrotto perche' la VPN e' caduta: dalla coppia 4.155 in poi il report
porta 2.900 e piu' righe con `judge error: Read timed out`, tier UNCERTAIN e campi vuoti.
Quelle righe **non sono giudizi** e `--resume` le ri-giudica. Installata una guardia in
`evaluate_outputs.py`: `--max-errori-consecutivi` (40 per difetto) ferma la run quando il
server cade, invece di masticare il manifest per ore. La diagnosi si fa sui tier: se i tier
veri restano congelati mentre UNCERTAIN cresce uno a uno con le coppie, il server e' morto.

### 18.1 Quello che misura il corpus

Accuracy, CAF meno baseline, appaiata per item (intervalli al 95%):

| operazione | n | differenza |
|---|---|---|
| GENERATE | 1.376 | **+0,122 +/- 0,061** |
| DELETE | 1.389 | -0,045 +/- 0,043 |
| EDIT | 1.389 | **-0,341 +/- 0,068** |
| tutte | 4.154 | -0,089 +/- 0,034 |

Per cella, con l'Accuracy del baseline accanto:

| cella | baseline | CAF | differenza |
|---|---|---|---|
| GENERATE/line | 1,221 | 1,419 | +0,198 +/- 0,087 |
| GENERATE/pie | 1,609 | 1,802 | +0,192 +/- 0,118 |
| GENERATE/bar | 1,399 | 1,564 | +0,165 +/- 0,108 |
| EDIT/bar | 1,550 | 1,695 | +0,144 +/- 0,111 |
| EDIT/pie | 2,461 | 2,587 | +0,126 +/- 0,080 |
| DELETE/bar | 1,448 | 1,454 | +0,006 +/- 0,075 |
| DELETE/line | 1,591 | 1,562 | -0,029 +/- 0,094 |
| GENERATE/scatter | 2,802 | 2,739 | -0,063 +/- 0,158 |
| DELETE/scatter | 2,126 | 2,060 | -0,066 +/- 0,092 |
| DELETE/pie | 1,573 | 1,481 | -0,092 +/- 0,079 |
| EDIT/line | 1,683 | 1,584 | -0,099 +/- 0,146 |
| **EDIT/scatter** | **3,447** | **1,917** | **-1,530 +/- 0,116** |

Esecuzione e esito, in punti percentuali: su EDIT le clausole alzano l'esecuzione di
**+8,3 +/- 2,5** e abbassano l'esito positivo di **-22,3 +/- 2,7**. Il modello agisce di piu'
e sbaglia di piu': e' CAP-005 che funziona come scritto e danneggia come non previsto.

### 18.2 Il modo di fallire che si capisce

EDIT/scatter e' una richiesta sola, *Change only the colour of all points*, su 349 chart
diversi. Il baseline la risolve meglio di qualunque altra cella del corpus (3,447 su 4).
Con le clausole la famiglia COLOR passa dal **16% al 99%** degli output e l'Accuracy crolla
a 1,917. Le motivazioni del giudice dicono cosa accade: *the requested change to only
recolour the points was not carried out; instead, the chart was fundamentally altered with
incorrect axis labels, distorted point positions, added points*.

Lettura: le clausole di preservazione spingono il modello a **risintetizzare** il chart
invece di modificarlo, e la risintesi viola esattamente le proprieta' che le clausole
chiedevano di preservare. E' il meccanismo da nominare nel paper, ed e' il piu' grande
effetto singolo dell'esperimento.

### 18.3 Due leggi cercate e scartate, dichiarate

Nessuna delle due predice quali celle guadagnano. Si scrivono perche' un reviewer le
proverebbe, e perche' tacerle significherebbe presentare come scoperta la prima che regge.

**(a) "Le clausole aiutano dove il modello e' scarso."** Fra le 12 medie di cella, r fra
Accuracy del baseline e guadagno = **-0,759** (t = -3,69), pareggio a 1,74 su 4. Regge alla
regressione verso la media: stimando la difficolta' su una meta' degli item e misurando la
differenza sull'altra, r = -0,746 su 200 ripetizioni, intervallo [-0,802, -0,670]. **Non**
regge all'esclusione di una cella: senza EDIT/scatter, r = -0,346 (t = -1,11), e in
split-half -0,291 [-0,567, -0,008]. Su 12 celle e' un punto di leva, non una legge.

**(b) "Il danno scala col numero di marche da ridisegnare."** Suggerita dall'ordine delle
quattro richieste di EDIT: 4 barre +0,144, 8 fette +0,126, 8 linee -0,099, 100 punti -1,530.
Cade **dentro** le celle, dove non c'e' confondimento: nei quattro prompt di GENERATE il
numero di elementi e' dichiarato, e con N da 6 a 300 su scatter tutte le pendenze contengono
lo zero (scatter +0,00113 +/- 0,00301 per marca, r = +0,040). L'ordine su quattro punti era
un caso.

### 18.4 Che ne viene della contribuzione 2

Non "il CAF migliora i punteggi". Questo:

Il controllo a livello di prompt, cioe' la meta' Control piu' Avoid del framework, ha effetti
che **cambiano segno** nello spazio di disegno, e il segno **non e' predicibile** ne'
dall'operazione, ne' dalla complessita' dell'encoding, ne' dalla bravura del modello su quel
compito. Quindi un insieme di clausole non si consegna come prefisso uniforme: va validato
cella per cella, e la mappa su 21.100 coppie **e'** quella validazione. Piu' un modo di
fallire nominato e spiegato (sez. 18.2).

Questo rafforza la tesi del progetto invece di indebolirla: se non si puo' prevedere dove le
clausole danneggiano, serve il giudice nel ciclo. E' il braccio Fix (sez. 17) a rispondere, e
la sua cella piu' popolata e' proprio EDIT/scatter, 99 item su 1.060.

### 18.5 Conto con la preregistrazione (`docs/PREREGISTRAZIONE_GATE.md`)

- **H4 replica.** Segno positivo su GENERATE, negativo su EDIT: confermato con intervalli
  cinque volte piu' stretti di quelli dei 216 item.
- **La parte DELETE del gate e' smentita.** La regola preregistrata metteva le clausole su
  DELETE e GENERATE; sul corpus DELETE da' -0,045 +/- 0,043, cioe' un filo negativo. Il gate
  diventa "clausole su GENERATE". Non e' un ritaglio di celle a posteriori: e' l'esito di un
  test dichiarato prima, e si riporta come tale.
- **H1 e H2 vanno ricalcolati** sulla run completa, non su questo prefisso.
- Le stime dei 216 item su DELETE (+0,208 +/- 0,201) erano rumore: il corpus le azzera.


## 19. Il braccio Fix misurato: nessun recupero in media, e un motivo preciso (26 nov 2026)

1.060 coppie generate e giudicate il 26 novembre, **1.050 con le tre misure** appaiate
(scartate 9 per un UNCERTAIN del giudice sul Fix e 1 per la coppia che il CAF non chiude).
Configurazione del giudice identica nei tre pannelli, controllata da `analisi_fix.py`, che si
rifiuta di lavorare se divergono. Numeri rigenerabili con `python analisi_fix.py`, per coppia
in `analisi/ablation_fix/risultati_fix.csv`.

### 19.1 Le tre ipotesi

**H5 e' smentita.** Accuracy dopo il Fix meno braccio CAF, su tutte le coppie selezionate:
**-0,012 +/- 0,048**. A 1.050 item l'intervallo e' abbastanza stretto da escludere il
+0,21 del vecchio campione Gemini: quel seme non si conferma.

**H6 e' smentita e in parte rovesciata.** Il recupero per operazione: GENERATE +0,066 +/-
0,094, EDIT +0,005 +/- 0,083, **DELETE -0,114 +/- 0,065**, che esclude lo zero. Il recupero
non e' maggiore su EDIT, e su DELETE la passata di Fix **danneggia**.

**H7 non e' decidibile come scritta.** Le coppie con una famiglia a correzione diretta sono
1.003 su 1.050: senza contrasto non c'e' confronto. Il taglio informativo e' un altro, ed e'
sotto.

### 19.2 Dove il Fix fa qualcosa

| cella | nudo | CAF | Fix | Fix meno CAF | Fix meno nudo |
|---|---|---|---|---|---|
| EDIT/scatter | 3,434 | 1,929 | 2,232 | **+0,303 +/- 0,196** | -1,202 +/- 0,264 |
| GENERATE/pie | 1,640 | 1,697 | 1,933 | **+0,236 +/- 0,196** | +0,292 +/- 0,213 |
| EDIT/pie | 2,444 | 2,545 | 2,242 | **-0,303 +/- 0,124** | -0,202 +/- 0,182 |
| DELETE/scatter | 2,115 | 1,897 | 1,731 | **-0,167 +/- 0,149** | -0,385 +/- 0,224 |
| DELETE/bar | 1,476 | 1,393 | 1,250 | **-0,143 +/- 0,116** | -0,226 +/- 0,121 |

Sulla cella che le clausole distruggono il Fix **recupera, e si misura**: da 1,929 a 2,232,
cioe' il **20% del crollo** rispetto al 3,434 del prompt nudo. Resta 1,202 sotto il prompt
nudo: il ciclo attenua il danno delle clausole, non lo annulla. E su EDIT/pie, una cella dove
le clausole avevano guadagnato, il Fix la riporta indietro.

### 19.3 Perche' su DELETE peggiora: una regola che contraddice la richiesta

Delle 333 coppie di DELETE, **72 peggiorano**, e l'**89%** di quelle ha LAYOUT nel verdetto,
cioe' ha ricevuto **RAC-001**, *Restore the original layout: same canvas size, positions,
sizes, axes, gridlines and frame as before the edit*. Su una cancellazione quell'istruzione
dice al modello di riportare il chart com'era, mentre la richiesta dice che un elemento non
ci deve essere piu': le due cose si contraddicono, e il modello ridisegna l'elemento o
l'impalcatura intorno. RAC-001 e' proposta su **1.033 coppie su 1.050** e il suo effetto
complessivo e' **-0,004 +/- 0,048**, cioe' niente.

Il taglio che separa qualcosa e' la famiglia del problema, non la regola:

| | n | recupero |
|---|---|---|
| il verdetto segnalava COLOR (VVC-002 proposta) | 385 | **+0,161 +/- 0,083** |
| non lo segnalava | 665 | **-0,113 +/- 0,056** |

**Non attribuire questo alla clausola VVC-002.** 377 di quelle 385 coppie portano anche
RAC-001, quindi i due insiemi non isolano una regola: dicono che il Fix aiuta dove il
problema era di colore e danneggia dove non lo era. E il recupero di EDIT/scatter non viene
da quel sottoinsieme (+0,462 +/- 0,489 con VVC-002, +0,247 +/- 0,202 senza: intervalli
sovrapposti), quindi nemmeno li' la correzione del colore spiega il guadagno.

### 19.4 Esito positivo sulle coppie selezionate

Quota accettata dal giudice, sulle stesse 1.050: **prompt nudo 13,9%**, braccio CAF 0,0% per
costruzione, **dopo il Fix 5,6%**. Il Fix riporta 59 coppie ad accettazione piena partendo da
zero, ma su quelle stesse coppie il prompt nudo ne accettava 146. Il confronto e' condizionato
all'esito e **non si riporta come "il CAF e' peggio di niente"**: per quello serve il corpus
intero, dove il braccio CAF non e' selezionato sui propri fallimenti.

### 19.5 Limiti, oltre a quelli della sez. 17.5

- **Una passata sola, con tutte le correzioni insieme**: era la forma chiesta dall'autore
  senior, e mescola una regola che non fa niente su quasi tutte le coppie (RAC-001) con il
  resto. Una versione selettiva e' un'altra cosa e andrebbe preregistrata prima di provarla,
  su coppie non usate qui.
- **Zero fix locali applicati** (0 su 1.060): il braccio e' interamente una passata di prompt.
- **Selezione condizionata all'esito**, dichiarata: i risultati non si estendono alle coppie
  che il giudice aveva accettato.
- Il giudice non e' ancora validato contro la crowd. Vale per tutte le sezioni da 15 a 19.

### 19.6 Cosa ne viene per il paper

Le due meta' del framework falliscono per la stessa ragione, e la ragione e' il contributo.
Le clausole (Control piu' Avoid) cambiano segno fra le celle; la passata di Fix non recupera
in media e danneggia DELETE con una regola che contraddice la richiesta. Entrambe sono
**applicate uniformemente**, ed e' l'uniformita' il difetto, non le singole regole: RAC-001
su una cancellazione e' sbagliata per costruzione, non per caso. Quello che l'esperimento
consegna e' la **mappa di dove ogni regola aiuta e dove danneggia**, su 21.100 coppie per le
clausole e 1.050 per il Fix, e la conseguenza di disegno: un loop che sceglie la regola per
operazione, invece di applicarle tutte.

## 20. Il braccio completo: cinque celle su dodici guadagnano, una porta il segno (27 nov 2026)

Il giudizio del braccio e' finito il 27 novembre alle 04:18, e il recupero delle coppie
fallite alle 09:41. **21.080 coppie appaiate pulite su 21.100**: 19 senza verdetto sul lato
CAF, quelle che il giudice non chiude nemmeno al secondo tentativo (timeout a 180 secondi),
1 senza verdetto sul lato baseline. Tutto quello che segue esce da
`python analisi_corpus_caf.py`, che scrive `risultati_caf.csv`, `per_cella.csv` e
`tabella_caf.tex`: i conti a mano del 26 novembre (sez. 18) sono sostituiti, non corretti.

### 20.1 Il numero complessivo, e il numero che lo spiega

Accuracy, CAF meno baseline, appaiata per item:

| insieme | n | differenza |
|---|---|---|
| tutte le 12 celle | 21.080 | **-0,068 +/- 0,015** |
| **senza EDIT/scatter** | 19.322 | **+0,056 +/- 0,014** |
| senza tutto EDIT | 14.055 | +0,058 +/- 0,016 |

Una cella su dodici cambia il segno dell'esperimento. Non e' un motivo per toglierla: e' il
risultato, e si riporta in questo ordine, prima il totale e poi la cella.

Per operazione: **GENERATE +0,126 +/- 0,026** (n = 7.019), **EDIT -0,320 +/- 0,030**
(n = 7.025), DELETE -0,010 +/- 0,020 (n = 7.036, contiene lo zero).

La media nasconde una redistribuzione: **26,1% delle coppie migliora, 26,0% peggiora, 47,9%
resta identica**. Le clausole non spostano quasi la metà del corpus e spostano il resto nei
due versi, quasi in parti uguali.

### 20.2 Esecuzione e esito, in punti percentuali

| | esecuzione | esito positivo |
|---|---|---|
| tutte | **+4,1 +/- 0,6** | **-7,3 +/- 0,5** |
| GENERATE | +1,4 +/- 0,7 | +0,1 +/- 0,9 |
| EDIT | **+8,6 +/- 1,1** | **-22,2 +/- 1,2** |
| DELETE | +2,2 +/- 1,4 | +0,1 +/- 0,5 |

CAP-005 fa quello che dichiara: il modello agisce piu' spesso, su EDIT quasi nove punti piu'
spesso. L'esito pero' peggiora di ventidue punti sulla stessa operazione. **Il mandato
compra esecuzione e la paga in esito**, ed e' la frase che il paper deve portare.

### 20.3 Le dodici celle

| cella | nudo | CAF | differenza | esecuzione |
|---|---|---|---|---|
| GENERATE/line | 1,212 | 1,448 | **+0,237 +/- 0,041** | -1,0 |
| GENERATE/pie | 1,594 | 1,796 | **+0,202 +/- 0,047** | +5,2 |
| EDIT/pie | 2,444 | 2,606 | **+0,162 +/- 0,036** | +1,6 |
| EDIT/bar | 1,518 | 1,638 | **+0,120 +/- 0,048** | +23,7 |
| GENERATE/bar | 1,405 | 1,501 | **+0,096 +/- 0,045** | +1,3 |
| DELETE/line | 1,590 | 1,613 | +0,023 +/- 0,041 | +3,9 |
| DELETE/bar | 1,479 | 1,489 | +0,010 +/- 0,033 | +4,7 |
| DELETE/scatter | 2,150 | 2,131 | -0,018 +/- 0,043 | +0,5 |
| GENERATE/scatter | 2,775 | 2,745 | -0,030 +/- 0,069 | +0,2 |
| DELETE/pie | 1,534 | 1,478 | **-0,056 +/- 0,039** | -0,2 |
| EDIT/line | 1,736 | 1,609 | **-0,127 +/- 0,065** | +6,6 |
| **EDIT/scatter** | **3,361** | **1,927** | **-1,434 +/- 0,054** | +2,4 |

**Cinque celle guadagnano** con intervallo sopra lo zero, **tre perdono**, quattro non si
distinguono dallo zero. Le cinque che guadagnano sono tre celle di GENERATE su quattro e due
di EDIT su quattro: la lettura "le clausole aiutano le aggiunte e danneggiano le modifiche"
regge come tendenza e non come legge, perche' EDIT/pie e EDIT/bar guadagnano.

Su EDIT/scatter la famiglia COLOR passa dal **17,3% al 98,5%** degli output: la risintesi,
descritta in sez. 18.2, si conferma su 1.758 coppie invece di 346.

### 20.4 Le famiglie di errore, su tutto il braccio

Quota di coppie in cui la famiglia compare, baseline verso CAF: **LGND 32,5% -> 23,1%**
(-9,5), **TEXT 24,6% -> 19,7%** (-4,9), LAYOUT 54,1% -> 51,0%, NOACT 13,0% -> 10,3%,
UNREQ 33,0% -> 31,9%, QUALITY 2,8% -> 1,5%, **COLOR 35,4% -> 38,7%** (+3,3).

Le clausole riducono sette famiglie su otto e ne alzano una. Il guadagno sulle legende e sui
testi e' il piu' grande e non si vede nell'Accuracy complessiva, perche' l'Accuracy pesa
l'esecuzione della richiesta piu' della conservazione del contorno.

### 20.5 Le due leggi, misurate sul braccio intero

**(a) "Le clausole aiutano dove il modello e' scarso."** Fra le 12 medie di cella,
r = **-0,732** (t = -3,40); split-half su 200 ripetizioni con seme 42, r = -0,731,
intervallo [-0,758, -0,694]; **senza EDIT/scatter r = -0,267** (t = -0,83). Resta quello che
era sul prefisso: un punto di leva, non una legge.

**(b) "Il danno scala col numero di marche."** Dentro le celle, dove N e' dichiarato nel
prompt: **10 pendenze su 12 contengono lo zero**, 2 lo escludono, entrambe nella direzione
prevista, EDIT/line -0,0357 +/- 0,0187 per marca e GENERATE/scatter -0,00101 +/- 0,00101.
Su dodici test al 95% il caso ne darebbe 0,6, quindi due non bastano a sostenere la legge;
pero' la pendenza di GENERATE/scatter, su N da 5 a 2.000, vale **due punti di Accuracy
sull'intero intervallo**, e tacerla sarebbe comodo. **Correzione a sez. 18.3**: la legge (b)
era stata dichiarata caduta dentro le celle sul prefisso, dove la pendenza di
GENERATE/scatter era +0,00113 +/- 0,00301. Sul braccio intero cambia segno. La formulazione
corretta e': debole, locale, non refutata.

### 20.6 Quello che questa sezione NON dice

L'ordinamento delle celle non replica lo studio umano preliminare: Spearman fra le 12 celle
umane della Figura 1 e le 12 del judge vale **-0,158** (p = 0,62), misurato il 26 novembre.
Replica solo DELETE ultima per entrambi. Il braccio misura l'effetto delle clausole dentro lo
stesso giudice, e quella e' la sua portata.

## 21. E1: il loop iterato non recupera, e il perche' si misura su 413 correzioni (27 nov 2026)

Eseguito il 27 novembre fra le 09:30 e le 10:13, preregistrato in
`docs/PREREGISTRAZIONE_FINALE.md` sez. 1 e 5.1. Tre giri, una correzione per giro scelta
dall'ordine di priorita' fissato prima dei dati, uscita a Accuracy >= 3, sulle 216 coppie
zero-shot del gold. Costo: **26,83 $** in tutto (10,00 + 8,77 + 8,06), 416 immagini.

### 21.1 La curva, e le tre ipotesi

Ultimo valore portato avanti, n = 216 a ogni giro:

| giro | Accuracy media | usciti nel giro | usciti cumulati |
|---|---|---|---|
| 0 (braccio Control) | 2,014 | 53 | 24,5% |
| 1 | 2,000 | 13 | 30,6% |
| 2 | **2,051** | 7 | 33,8% |
| 3 | 2,014 | 1 | 34,3% |

**H8 cade.** Accuracy al giro 3 meno giro 0, appaiata: **+0,000 +/- 0,104** su 216 item, e
**+0,000 +/- 0,139** sui soli 163 che il giro 0 non aveva accettato. Il loop non converge su
questo materiale, e il paper lo scrive come ha scritto il resto.

Per operazione: GENERATE +0,028 +/- 0,201, EDIT +0,194 +/- 0,207,
**DELETE -0,222 +/- 0,104**, l'unica che esclude lo zero, e nel verso sbagliato.

**H9 cade, con un massimo.** La curva non e' monotona: sale al giro 2 (2,051) e scende al
giro 3 (2,014). La lettura dichiarata prima era questa: si riporta il punto di massimo e si
dice che oltre quel punto il loop danneggia. **Il massimo e' al secondo giro.**

**H10 regge solo nella forma cumulata.** La quota di usciti cresce, 24,5% -> 30,6% -> 33,8%
-> 34,3%, ma il rendimento per giro crolla: 13 usciti, poi 7, poi 1. Un quarto giro non
avrebbe prodotto niente.

### 21.2 Il perche': 413 correzioni, una per volta

Ogni correzione applicata nei tre giri, con l'Accuracy prima e dopo nello stesso giro:

| regola o famiglia | n | effetto |
|---|---|---|
| RAC-001 (tutte le operazioni) | 384 | +0,003 +/- 0,064 |
| VVC-002 | 29 | -0,034 +/- 0,315 |
| famiglia LAYOUT | 163 | -0,043 +/- 0,097 |
| famiglia OVERGEN | 119 | +0,067 +/- 0,098 |
| famiglia NOACT | 45 | +0,156 +/- 0,215 |
| famiglia COLOR | 47 | -0,064 +/- 0,218 |
| famiglia LGND | 10 | **-0,400 +/- 0,320** |
| **DELETE con correzione LAYOUT** | **107** | **-0,131 +/- 0,090** |
| **EDIT con correzione OVERGEN** | **31** | **+0,194 +/- 0,191** |

Effetto medio di una correzione su 413: **+0,000**. La media e' la somma di una perdita dove
la regola contraddice l'operazione e di un guadagno dove non la contraddice. Il caso che si
legge nel prompt: su una cancellazione la correzione scelta e' RAC-001, *Restore the original
layout: same canvas size, positions, sizes, axes, gridlines and frame as before the edit.
Keep only this change: Remove the bar with id=2*. Ripristinare e cancellare nella stessa
frase, e il modello obbedisce alla prima metà. **Terza misura indipendente dello stesso
meccanismo**, dopo la passata unica (sez. 19) e il braccio sul corpus (sez. 20).

### 21.3 Limiti di questa sezione

- **8 item su 216 non ricevono nessuna proposta** dalla mappa al giro 1, e restano fermi al
  valore del giro 0. Sono dichiarati nel conteggio, non esclusi.
- Due coppie al giro 1 e una al giro 2 non ricevono verdetto (timeout del giudice): il valore
  portato avanti e' quello del giro precedente, convenzione dichiarata nello script.
- Il manifest dei giri e' **ordinato per cella** e non intercalato, quindi un giro interrotto
  a metà non sarebbe un campione del disegno. Nessuno dei tre giri si e' interrotto.
- Dentro la famiglia scelta, la correzione e' la prima della mappa di `caf_engine.fix`. La
  mappa non e' stata toccata dopo aver visto i verdetti: sarebbe uno dei salvataggi vietati
  della preregistrazione sez. 4.
- Il giudice non e' validato contro la crowd. Vale qui come per le sezioni da 15 a 20.

## 22. E3: la politica selettiva regge, e non e' rumore (27 nov 2026)

La regola era scritta prima: una cella riceve le clausole **solo se** la sua differenza
appaiata ha IC 95% interamente sopra lo zero (preregistrazione sez. 3). Questa sezione la
mette alla prova. Tutto da `python ablation_selettivo.py`, per coppia in
`analisi/ablation_corpus/selettivo.csv`. **Costo: zero.**

### 22.1 Deviazione dal disegno, e perche' e' piu' severa e non meno

La preregistrazione prevedeva **360 coppie mai usate**, fuori dal prefisso di 4.154 allora
giudicato. Quelle coppie **non esistono**: il braccio ha coperto tutte le 21.100 coppie
zero-shot del corpus, e la verifica e' nel manifest (`corpus_manifest.csv` ha 21.100 righe,
tutte di regime zero, e tutte stanno nel braccio). Misurare la politica sulle stesse coppie
che hanno scelto le celle sarebbe circolare.

La separazione si ottiene **dividendo il campione**: le celle si scelgono sulla meta' **A**,
la politica si misura sulla meta' **B**, divisione stratificata per cella con **seme 42**.
Da' quello che la preregistrazione cercava, dati disgiunti fra scelta e verifica, su
**10.543 coppie di verifica invece di 360**, nello stesso regime e senza spendere. La
deviazione si dichiara qui e nel paper.

### 22.2 La scelta sulla meta' A

Le celle accese dalla sola meta' A sono **cinque, le stesse** del braccio intero:
GENERATE/pie +0,216, GENERATE/line +0,201, EDIT/pie +0,146, EDIT/bar +0,133, GENERATE/bar
+0,097. Spente le altre sette, EDIT/scatter compresa (-1,451 su A).

### 22.3 H12 e H13 sulla meta' B

| misura su B (n = 10.543) | valore |
|---|---|
| **selettivo meno baseline (H12)** | **+0,070 +/- 0,012** |
| solo le celle accese (n = 4.389) | +0,168 +/- 0,028 |
| braccio uniforme sulle stesse coppie | -0,065 +/- 0,021 |
| **selettivo meno uniforme (H13), appaiato** | **+0,135 +/- 0,018** |

**H12 regge.** **H13 regge**, e in forma piu' forte di quella dichiarata: il confronto e'
appaiato sulle stesse coppie invece di non appaiato contro il -0,089 del prefisso.

Per operazione, braccio selettivo su B: GENERATE +0,139 +/- 0,028, EDIT +0,071 +/- 0,022,
DELETE +0,000 (tutte le celle spente, zero per costruzione).

Nelle celle spente la differenza e' zero **per costruzione e non per misura**: il braccio
selettivo in quelle celle *e'* la richiesta nuda. Il guadagno complessivo e' quindi il
guadagno delle celle accese diluito dagli zeri, ed e' la lettura conservativa.

### 22.4 Tre controlli, perche' cinque celle su dodici si scelgono anche per caso

1. **Sensibilita' alla divisione.** Su 200 divisioni alternative (seme 43): differenza media
   **+0,0663**, intervallo [+0,0576, +0,0740], **200 su 200 positive**. Le celle scelte sono
   identiche alla primaria in **157 divisioni su 200**, e il numero di celle accese va da 4 a
   6: la regola e' stabile, non appesa a una divisione fortunata.
2. **Politica casuale.** Accendendo **cinque celle a caso** su dodici, 200 volte: mediana
   **+0,0069**, intervallo [-0,1204, +0,0525], e **0 su 200** arrivano al +0,0700 della
   politica vera. La selezione porta informazione, non e' il numero di celle accese a
   produrre il guadagno.
3. **Tetto dell'oracolo.** Scegliendo le celle su B e misurandole su B, cioe' barando:
   **+0,0700 con cinque celle**, identico alla politica onesta. **Il divario di ottimismo e'
   nullo**: le celle che A sceglie sono quelle che l'oracolo sceglierebbe su B.

### 22.5 Cosa consegna, e cosa no

Consegna la **contribuzione 3**: la mappa per cella non e' una descrizione a posteriori, e'
una **politica applicabile** che, su dati disgiunti da quelli che l'hanno prodotta, trasforma
una perdita di -0,065 in un guadagno di **+0,070**, cioe' uno spostamento di **+0,135** sulla
stessa coppia. Il valore sta nel sapere **dove non applicare** le clausole, non nelle
clausole.

Non consegna una grande magnitudine: +0,070 su una scala di 4 punti e' **l'1,8% della
scala**, e il guadagno nelle celle accese, +0,168, e' il 4,2%. Non consegna nemmeno la
validita' esterna: la politica e' derivata e verificata nello stesso regime zero-shot, sullo
stesso modello e con lo stesso giudice, che resta non validato contro la crowd. La prova
prospettica sul regime three-shot, 150 coppie mai toccate per circa 9,7 $, e' il passo che
mancherebbe.

## 23. H14: la politica trasferisce al three-shot, e la deriva vale quanto l'effetto (27 nov 2026)

Prova prospettica dichiarata in `docs/PREREGISTRAZIONE_FINALE.md` sez. 3.1 **prima di
generare**. 150 coppie three-shot, 30 per cella nelle cinque celle che la politica accende,
prese in ordine di manifest dal seme 20261125. Generazione 9,68 $, giudizio sul box, baseline
ritagliato dai verdetti archiviati del labeling (150 su 150 trovati, stessa configurazione di
giudice). Tutto da `analisi_corpus_caf.py` sui report di `analisi/e3_prospettivo/`.

### 23.1 Il numero nominale

| misura, n = 150 | valore |
|---|---|
| **clausole meno archivio (H14)** | **+0,413 +/- 0,184** |
| GENERATE (n = 90) | +0,411 +/- 0,259 |
| EDIT (n = 60) | +0,417 +/- 0,248 |
| esecuzione | +10,7 +/- 8,1 punti |
| esito positivo | +6,7 +/- 6,6 punti |

Per cella: GENERATE/pie **+0,667**, GENERATE/line **+0,633**, EDIT/pie **+0,433**, EDIT/bar
**+0,400**, tutte con intervallo sopra lo zero; GENERATE/bar -0,067, che contiene lo zero.
**Quattro celle su cinque** confermano il segno che lo zero-shot aveva dato, e tutte e otto le
famiglie di errore scendono, fra -0,7 e -27,3 punti.

Le clausole partono da piu' in basso in questo regime: le stesse cinque celle hanno baseline
1,10 a 2,03 contro 1,21 a 2,44 nello zero-shot, cioe' **gli esempi nel prompt peggiorano il
materiale**, terza conferma di un risultato vecchio.

### 23.2 La deriva, misurata, e perche' questo numero non si puo' rivendicare

Il confondimento era dichiarato prima: il baseline e' archiviato (marzo 2026), il braccio e'
generato oggi. Finora era dichiarato in punti di esito (+13,9 su 36 coppie). **In Accuracy, che
e' la scala di tutti i numeri del paper, vale +0,278 +/- 0,363** (36 coppie del controllo di
deriva, richiesta nuda, archivio 1,778 contro 2,056 di oggi; 9 migliorate, 23 identiche, 4
peggiorate).

**+0,278 su +0,413.** Sottraendo la stima puntuale resta **+0,135**, e l'intervallo della
deriva e' cosi' largo che non si puo' escludere che la trasferibilita' sia tutta deriva. H14
**regge come test preregistrato** e **non regge come claim**: si scrive cosi', con i due numeri
accanto.

### 23.3 Lo stesso problema tocca la sezione 20, e si chiude con 29 $

La deriva non riguarda solo H14: **ogni** differenza della sez. 20 confronta un braccio
generato a novembre con un archivio di marzo, e la politica della sez. 22 e' costruita su
quelle differenze. Con la stima puntuale della deriva, il guadagno delle celle accese sullo
zero-shot (+0,168) sarebbe interamente assorbito. La sez. 22 ne e' colpita meno: H13 confronta
selettivo e uniforme, dove la deriva sta **dentro entrambi** i bracci sulle celle accese e
sopravvive solo sulle spente, nel verso che rende il +0,135 una **sottostima**.

La chiusura pulita non e' un'analisi, e' una generazione, e costa poco:

1. **richiesta nuda rigenerata oggi sulle stesse 150 coppie three-shot**: 150 immagini,
   **9,68 $**. Rende H14 un confronto appaiato dello stesso giorno, senza deriva.
2. **richiesta nuda rigenerata oggi su 300 coppie zero-shot del braccio**, 25 per cella sulle
   12: 300 immagini, **19,35 $**. Da' una stima di deriva con intervallo intorno a +/- 0,12
   invece di +/- 0,363, e la sez. 20 si corregge con quella.

**29 $ in tutto**, meno dello 0,6% di quanto l'esperimento e' costato finora, per togliere il
confondimento dal numero centrale del paper. Decisione dell'autore, e finche' non e' fatta
**ogni numero contro l'archivio porta la deriva accanto**.

## 24. Il controllo dello stesso giorno: la mappa regge, il trasferimento no (27 nov 2026)

450 richieste nude rigenerate il 27 novembre, **29,03 $**: 150 three-shot sulle stesse coppie
della prova prospettica e 300 zero-shot, 25 per cella su dodici, prese in ordine di manifest
(campione stratificato dal seme 20261125). Giudicate sul box con la stessa configurazione.
Numeri da `analisi_corpus_caf.py` sui report di `analisi/deriva_27nov/`.

### 24.1 La deriva misurata due volte, e non e' la stessa nei due regimi

| regime | n | nuda di oggi meno archivio di marzo |
|---|---|---|
| three-shot | 149 | **+0,242 +/- 0,163** |
| zero-shot | 300 | +0,087 +/- 0,116 (contiene lo zero) |

Nello **zero-shot la deriva non si distingue da zero**; nel three-shot si distingue. La
differenza fra i due regimi vale +0,155 con intervallo di circa +/- 0,20, quindi **non e'
risolta**: si riportano le due stime, non la loro differenza. Per operazione, nello zero-shot:
GENERATE +0,050 +/- 0,213, EDIT +0,060 +/- 0,239, DELETE +0,150 +/- 0,140, l'unica che
esclude lo zero. Il controllo del 20 novembre, 36 coppie, dava +0,278 +/- 0,363: compatibile
con entrambe e troppo largo per servire.

### 24.2 La sezione 20 regge, confrontata nello stesso giorno

Braccio CAF di novembre meno **richiesta nuda di oggi**, sulle 300 coppie zero-shot, accanto a
quello che la sez. 20 aveva misurato contro l'archivio su 21.080:

| misura | stesso giorno, n = 300 | contro archivio, n = 21.080 |
|---|---|---|
| tutte | -0,100 +/- 0,124 | **-0,068 +/- 0,015** |
| GENERATE | +0,130 +/- 0,202 | **+0,126 +/- 0,026** |
| EDIT | **-0,330 +/- 0,269** | **-0,320 +/- 0,030** |
| DELETE | -0,100 +/- 0,149 | -0,010 +/- 0,020 |
| esecuzione | +2,7 +/- 5,3 punti | +4,1 +/- 0,6 |
| esito | **-8,3 +/- 4,6** | **-7,3 +/- 0,5** |
| esito su EDIT | **-22,0 +/- 10,6** | **-22,2 +/- 1,2** |

Le stime puntuali coincidono quasi cifra per cifra, con intervalli dieci volte piu' larghi
perche' le coppie sono settanta volte meno. **Il confondimento esisteva e nello zero-shot non
morde**: la mappa della sez. 20 e la politica della sez. 22, che ne discende, restano in piedi.
Per cella il controllo non decide, perche' 25 coppie danno intervalli da +/- 0,25 a +/- 0,64:
l'unica cella che esclude lo zero e' DELETE/line a -0,440, che sull'archivio valeva +0,023.

### 24.3 H14 ridimensionata, e la parte che resta

Clausole di oggi meno nuda di oggi, 149 coppie three-shot:

| misura | valore | contro archivio |
|---|---|---|
| tutte | **+0,174 +/- 0,179** (contiene lo zero) | +0,413 +/- 0,184 |
| GENERATE | **+0,281 +/- 0,256** | +0,411 +/- 0,259 |
| EDIT | +0,017 +/- 0,226 | +0,417 +/- 0,248 |
| esito | +6,0 +/- 6,0 | +6,7 +/- 6,6 |

0,174 piu' 0,242 fa 0,416: l'aritmetica della deriva torna. **H14 non regge** come test pulito.
Quello che trasferisce al three-shot e' **GENERATE**, +0,281, mentre su EDIT non resta niente,
e sono proprio le due celle di EDIT che la politica accende sullo zero-shot. Lettura
dichiarata prima: la politica **non e' indipendente dal regime di prompting**, e il paper dice
questo invece di un trasferimento che non c'e'.

### 24.4 Cosa consegna al paper

1. **Una difesa**: il risultato centrale non e' un artefatto dell'archivio, e c'e' il
   controllo appaiato dello stesso giorno che lo dice.
2. **Un limite quantificato** al posto di uno dichiarato: la deriva vale +0,087 +/- 0,116
   nello zero-shot e +0,242 +/- 0,163 nel three-shot, non piu' "il modello potrebbe essere
   cambiato".
3. **Una regola di metodo**, che in un venue di visualization vale una sottosezione: valutare
   editing generativo contro output archiviati non e' sicuro, e la correzione non e' una
   costante, perche' la deriva cambia con il regime di prompting e con l'operazione.
4. **Un confine alla politica**: derivata sullo zero-shot, trasferisce solo sulle celle di
   GENERATE.

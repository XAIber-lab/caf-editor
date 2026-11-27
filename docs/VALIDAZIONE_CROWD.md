# Risultati della crowd validation

Scritto il **26 novembre 2026**, quando il primo scaglione si e' chiuso. Tutti i numeri
si rigenerano con i due comandi in fondo. Rigore su cosa e' questo documento: una
**lettura pre-chiusura**. Il piano (`docs/PIANO_ANALISI_CROWD.md` §2) fissa la chiusura
al **27 novembre 2026, 22:59:59 UTC**, e l'unica chiusura anticipata ammessa e' il
target di disegno, 40 rater che hanno finito. Siamo a 20. Quindi l'analisi primaria e'
quella di domani con `--cutoff`, e questi numeri sono stati visti prima: si dichiara,
perche' il piano chiede di dichiararlo e perche' la chiusura e' fissa a prescindere dai
risultati, quindi vederli non la cambia.

## 1. Cosa ha raccolto lo strumento

| | |
|---|---|
| rater entrati | 36 |
| rater che hanno finito il blocco base | **20** |
| giudizi gold | 247 |
| giudizi sui controlli di attenzione | 20 |
| occorrenze di difetto classificate | 729 |
| coppie con k >= 5 | **48 su 96** (41 a cinque, 7 a sei) |
| tempo mediano per coppia | 100,1 s |
| lingua dello strumento | 240 giudizi in italiano, 27 in inglese |

Il primo scaglione da 48 coppie e' completo, cioe' la regola su k del piano (§4) seleziona
il ramo **k >= 5**. L'app ha aperto da sola il secondo scaglione. Con 48 coppie si hanno
2 coppie per cella: nessuna analisi per cella, solo marginali descrittivi.

## 2. L'accordo judge-umani: il gate non passa

Entrano nell'analisi **41 coppie, 21 rater, 235 giudizi**. Le 7 coppie che mancano
all'appello e i 12 giudizi scartati sono un rater uscito per il controllo di attenzione
(criterio largo, piano §3: chi fallisce esce con tutti i suoi giudizi), che ha portato
quelle coppie sotto k = 5.

### 2.1 Accordo fra gli umani

Alfa di Krippendorff: **0,37** su Accuracy (ordinale), **0,34** sull'esito binario.
Il tetto umano leave-one-out appaiato, cioe' il QWK di un singolo rater contro il consenso
degli altri quattro, vale **0,51**.

Due letture, entrambe vere. La prima: il bersaglio e' rumoroso, quindi nessuno strumento
puo' avvicinarsi a 1. La seconda: **l'accettabilita' di una modifica a un chart non e' un
fatto, e' un giudizio**, e questo e' il punto di partenza dell'argomento UCD, non un
incidente della raccolta.

### 2.2 Le sei configurazioni del judge

| judge | QWK | IC 95% | esatto | adiacente | MAE | LOO judge | SMD | adeguato |
|---|---|---|---|---|---|---|---|---|
| locale_zero (Qwen3-VL-30B) | 0,05 | -0,11 / 0,23 | 0,22 | 0,56 | 1,24 | 0,08 | -0,73 | no |
| locale_few | -0,04 | -0,27 / 0,17 | 0,15 | 0,56 | 1,34 | -0,07 | -0,35 | no |
| luna_zero (gpt-5.6-luna) | 0,13 | 0,03 / 0,24 | 0,17 | 0,73 | 1,10 | 0,16 | -1,86 | no |
| luna_few | 0,10 | -0,02 / 0,23 | 0,20 | 0,76 | 1,07 | 0,13 | -1,82 | no |
| terra_zero (gpt-5.6-terra) | 0,14 | 0,01 / 0,28 | 0,24 | 0,80 | 0,95 | 0,17 | -1,64 | no |
| terra_few | 0,13 | -0,02 / 0,27 | 0,27 | 0,80 | 0,93 | 0,16 | -1,61 | no |

Tetto umano LOO: 0,51 per tutte le righe, perche' il bersaglio e' lo stesso.

I tre criteri di adeguatezza del piano (§6) sono **QWK >= 0,70**, **degradazione dal
tetto umano <= 0,10**, **|SMD| <= 0,15**. Nessuna configurazione passa nessuno dei tre.
La degradazione migliore e' 0,34 (terra_zero), tre volte e mezzo la soglia. Il judge
scelto dalla regola §5 resta **locale_zero**: i QWK sono statisticamente pari fra loro
(IC bootstrap appaiato dello scarto che contiene 0) e l'ordine di preferenza mette primo
il modello a pesi aperti e a costo zero sui 42k.

Dichiarazione: il piano §5 elencava cinque candidati perche' il locale few-shot allora
aveva 75 righe tutte in errore. Oggi e' completo, 432 coppie e zero errori, quindi entra;
nell'ordine di preferenza l'ho messo secondo, dietro al locale zero-shot, per lo stesso
motivo di costo che il piano usa per ordinare gli altri.

### 2.3 L'esito binario non salva niente

Sull'esito (Accuracy >= 3) il judge locale zero-shot fa **kappa 0,15** e F1 0,47. Le
**quattro configurazioni OpenAI fanno kappa 0,000 e F1 0,000**: non assegnano mai un
esito positivo, quindi non c'e' varianza da accordare. Era noto prima della crowd che non
danno mai Accuracy 4 (`docs/REGISTRO_ESPERIMENTI.md` §3.3); adesso si vede l'effetto, che
non e' severita' ma degenerazione.

### 2.4 La forma del disaccordo, che e' la cosa interessante

Matrice di confusione del judge scelto, righe = consenso umano, colonne = judge:

| umani \ judge | 1 | 2 | 3 | 4 | totale |
|---|---|---|---|---|---|
| **1** | 2 | 1 | 0 | 0 | 3 |
| **2** | 5 | 4 | 0 | 2 | 11 |
| **3** | **15** | 2 | 3 | 6 | 26 |
| **4** | 1 | 0 | 0 | 0 | 1 |
| totale | 23 | 7 | 3 | 8 | 41 |

Gli umani stanno **tutti nel 3**: 26 coppie su 41, e 27 su 41 sono accettabili (>= 3).
Il judge e' **bimodale**: 23 coppie a 1 e 8 a 4, solo 10 nel mezzo. **Quindici delle
ventisei coppie che i designer votano 3 prendono 1 dal judge.** Due distribuzioni di
questa forma non possono correlare: ecco da dove viene QWK 0,05 con MAE 1,24.

Conseguenza diretta sul corpus: il **58,0% di auto_reject** sui 42.190
(`docs/REGISTRO_ESPERIMENTI.md`, memoria sul labeling) **non misura quanto output un
designer rifiuterebbe**. Su queste 41 coppie il judge boccia il 56% e gli umani
accettano il 66%.

### 2.5 Per famiglia: non e' solo il voto, e' anche di cosa si parla

Judge scelto, 41 coppie. Le famiglie con meno di 10 positivi umani restano descrittive
per regola (piano §7).

| famiglia | prevalenza umana | prevalenza judge | kappa | precisione | richiamo | alfa umani |
|---|---|---|---|---|---|---|
| TEXT | **0,925** | **0,250** | 0,05 | **1,00** | **0,27** | 0,12 |
| LAYOUT | 0,341 | 0,488 | -0,08 | 0,30 | 0,43 | 0,13 |
| COLOR | 0,268 | 0,390 | -0,03 | 0,25 | 0,36 | 0,50 |
| LGND | 0,171 | 0,195 | 0,10 | 0,25 | 0,29 | 0,47 |
| UNREQ | 0,073 | 0,244 | 0,22 | 0,20 | 0,67 | 0,26 |
| NOACT | 0,073 | 0,146 | -0,11 | 0,00 | 0,00 | 0,25 |
| OVERGEN | **0,000** | **0,171** | 0,00 | 0,00 | n/d | 0,01 |
| QUALITY | 0,000 | 0,000 | n/d | n/d | n/d | n/d |

Tre fatti si leggono qui.

1. **Il judge non vede il difetto dominante.** Gli umani segnano TEXT su 37 coppie su 40,
   il judge su 10. Precisione 1,00 e richiamo 0,27: quando lo dice ha ragione, e lo dice
   un quarto delle volte. TEXT e' anche la famiglia piu' frequente in assoluto, 315
   occorrenze su 729.
2. **Il judge segnala cose che gli umani non segnalano.** OVERGEN: zero positivi umani,
   17% dal judge. UNREQ: 7% contro 24%. LAYOUT e COLOR sopra di 15 e 12 punti.
3. **Anche dove entrambi segnalano, non e' sulle stesse coppie.** COLOR kappa -0,03,
   LAYOUT -0,08, NOACT -0,11. Il disaccordo non e' di soglia, e' di oggetto.

QUALITY e' una famiglia morta: 1 occorrenza su 729 in tutta la raccolta, zero su queste
41 coppie da entrambe le parti.

## 3. Perche', secondo i rater stessi

141 dei 267 giudizi (52,8%) portano un commento, 2.222 parole, 18 rater su 22. Piu' 39
testi di chi ha scelto "Other", piu' 2 commenti finali: **180 testi**. I conteggi che
seguono sono **limiti inferiori** con le regex pubblicate in `analisi_commenti_crowd.py`.

**Il voto misura l'esecuzione, non il risultato.** Venti testi su 180 scontano
esplicitamente un difetto che hanno appena elencato: "but ok", "quasi perfetto",
"overall makes sense", "but the request was good". Un rater chiede una scala piu' fine
("se si potesse mettere 3.5 come valore lo metterei"). Un 4 viene assegnato cosi':
"Perfect edits; the layout of the axes changed, together with the font which is bigger,
some values are missing in y axis, but overall makes sense". Il voto a 4 punti sta
portando due costrutti insieme, e il rater risolve il conflitto a favore dell'esecuzione.

**Il difetto onnipresente viene normalizzato.** "as usual the x axis values are
unreadable", "il solito testo e' rotto", "i testi sbagliati come sempre", "text traash,
but ok", e perfino un sarcastico "y axis is now finally intact". Sommato al richiamo 0,27
del judge su TEXT: la famiglia piu' frequente e' quella che gli umani perdonano e che il
judge non vede. I due errori vanno in direzioni opposte e nessuno dei due e' rumore.

**Una parte del disaccordo e' colpa nostra.** Sei testi dubitano del prompt, e il gruppo
DELETE/line/zero e' netto: cinque commenti, tutti con Accuracy 1, tutti per una linea non
rimossa, e due nominano la clausola condizionale: "Line not removed (was that because
'if the chart has fewer than 5 lines, do not remove...)", "the line was not removed (was
it an error in the prompt?)". Su quelle coppie **i rater puniscono il modello per avere
obbedito**, e lo sospettano mentre lo fanno. E' il numero sbagliato nei prompt, gia' noto
e gia' dichiarato: qui si vede che arriva fino alle etichette umane.

**Il ridisegno da zero si vede a occhio nudo.** "Vorrei dire nothing changed, ma in
realta' ha ricreato l'immagine base, ma male"; "la generazione ha creato nuove linee che
non partivano dal punto originale"; "Ha deciso di rimuovere i puntini e fare tutto linee".
E' **lo stesso meccanismo che l'ablation ha misurato** sul corpus (EDIT/scatter -1,530 con
COLOR dal 16% al 99%, `docs/PROTOCOLLO_ABLATION_CAF.md` §18): le clausole di
preservazione inducono la ri-sintesi, che viola proprio le proprieta' che dovevano
preservare. I rater lo descrivono senza avere una casella per dirlo.

## 4. La tassonomia: cosa manca davvero e cosa e' solo mal collocato

39 testi "Other" su 729 occorrenze, il 5,3%. Letti uno per uno, si dividono in tre, e
solo il primo gruppo chiede categorie nuove: **8 buchi, 26 mal collocati, 5 non difetti**.

La codifica autoritativa e' **per singolo testo** e sta in
`analisi/codifica_doppia/codifica_A.csv`, prodotta da `codifica_doppia.py`, dove ogni voce
e' agganciata a una sottostringa che compare in uno e un solo testo. La tabella `DESTINO`
di `analisi_commenti_crowd.py` resta come lettura per sottotipo e assegna "misto" dove i
testi di uno stesso sottotipo vanno in direzioni diverse, quindi **non si cita come conteggio**.

**I 39 testi sono stati codificati due volte.** Ordine dichiarato: A ha codificato per
primo, mentre scriveva questa analisi, quindi A non e' indipendente da essa; B, il secondo
autore, ha codificato alla cieca su `analisi/codifica_doppia/scheda.html`, testi mescolati
con seme 20261126 e nessuna traccia della codifica di A. Risultati al §4.4, rigenerabili con
`python codifica_doppia.py --confronta`.

### 4.1 Buchi veri

- **Cancellare piu' del richiesto, ed esecuzione parziale.** OVERGEN ha **un solo
  sottotipo**, `OVERGEN_TME`, "More elements added than requested": parla di aggiunte.
  DELETE e' un terzo del corpus e non ha dove andare. Nove testi: "rimossi due elementi
  invece di uno", "Sono stati rimossi piu' punti di quelli richiesti", "ha rimosso 2 barre
  da ogni gruppo", "The model deleted more than the single slice requested", "2 slices
  removed out of 3". Caso a parte, ancora senza casella: "rimossa parte della seconda
  colonna", cioe' l'operazione applicata a una frazione del bersaglio.
- **Ri-sintesi.** Il modello ridisegna invece di modificare, e tutte le proprieta' di
  identita' si spostano insieme. Oggi si sbriciola in COLOR, TEXT, LAYOUT e NOACT come
  marche separate, **gonfiando i conteggi per famiglia e nascondendo la causa unica**.
- **Operazione invertita.** "Sembrano piu' i punti tolti che quelli aggiunti" su una
  GENERATE; "points seem less, not more" con Accuracy 1. Nessun sottotipo dice "ha fatto
  l'inverso".
- **Dati non piu' coerenti fra loro.** Otto testi sulla somma delle percentuali che non fa
  100 dopo l'aggiunta o la rimozione di una fetta, e un rater che ci arriva da solo prima
  di guardare: "by adding a slice, one would expect the other percents to change". La
  tassonomia marca `data_integrity` su cinque sottotipi ma non ha un sottotipo per
  **l'insieme dei valori che diventa aritmeticamente invalido**.
- **La scala dell'asse che smette di essere una scala.** Otto testi: "x axis has two 60s",
  "two consecutive 250 instead of 200, 250", "asse y 30, 30", "asse x 20, 15, 20", "two 0,
  2, 2, 3, 4, 5.... 8???". `TEXT_VAL` copre "testo leggibile, contenuto cambiato", ma qui
  il difetto e' che **l'asse non e' piu' monotono**, cioe' il chart non e' piu' uno
  strumento di misura. Per una venue di visualization e' piu' interessante di "testo
  cambiato", ed e' verificabile a macchina.
- **Stile del segno.** Nove testi: un pieno diventato gradiente, stelle che prendono un
  outline grigio, un segno a rombo non richiesto. `LAYOUT_SCH` e' "shape or mark type
  changed", che non copre fill e stroke.
- **Contrasto perso.** `COLOR_IND` e' "categories no longer distinguishable", categoria
  contro categoria. Qui e' testo contro fondo: "strange full white color added, also if the
  text underneath is white it is not readable", "some fonts are now white". E' un difetto
  di accessibilita', e in questa raccolta un rater dichiara un deficit di visione dei
  colori.
- **Testo che esce dal suo contenitore.** "text goes outside the label's rectangle",
  "text inside legend goes outside it". `TEXT_MOV` e' "moved or detached", `LAYOUT_CRP` e'
  il bordo dell'immagine.

### 4.2 Mal collocati, e non a caso

Ventisei testi avevano una casella e hanno preso "Other", e l'errore ha una regola:
**i rater classificano per intenzione della richiesta, non per oggetto danneggiato.**
Chi vede "ha cambiato le dimensioni quando avevo chiesto solo i colori" pensa "non ha
fatto quello che ho chiesto" e va su NOACT, dove `NOACT_IGN` dice esattamente "Requested
change missing, other things changed" ma il sottotipo dell'oggetto sta in LAYOUT. Chi vede
la legenda tagliata o sovradimensionata resta in LGND, dove la geometria non abita.

La tassonomia **ha gia' i due assi dentro**: la colonna `place` separa `execution` da
`side`, cioe' "cosa non ha fatto" da "cosa ha rotto per strada". Lo strumento, invece,
presenta una lista piatta di otto famiglie e costringe a scegliere un asse solo. Il
rimedio e' di disegno dello strumento, non di categorie nuove: far marcare **l'operazione
e l'oggetto separatamente**.

### 4.3 Non difetti

Due testi marcano un'occorrenza e poi la scusano: "The position of bars changed, but I
think it was a necessary modification due to the requests of the prompts", "the chart
slightly changed proportions, but the marks 'tendency' is kept right". Manca l'opzione
**"cambiato ma lecito"**, e senza di essa i conteggi di difetto includono conseguenze
necessarie della richiesta. Piu' i testi sul numero sbagliato nei prompt, che sono difetti
dello stimolo e non del modello.

### 4.4 La doppia codifica, e cosa dice della tassonomia

**Destinazione**, sui 39 testi: accordo grezzo **76,9%**, kappa di Cohen **0,400**.
**Sottotipo**, sui 26 testi che entrambi chiamano collocati: accordo **53,8%**, kappa
**0,502**, e 5 dei disaccordi restano dentro la stessa famiglia mentre 7 la attraversano.
Due autori che conoscono la tassonomia e l'hanno costruita scelgono la stessa casella **poco
piu' di una volta su due**. Questo e' il numero piu' severo che abbiamo sullo strumento.

**Il disaccordo e' a senso unico.** Tutti e nove i disaccordi sulla destinazione hanno la
stessa forma: A dice buco o non difetto, B dice collocato. Nessuno va nel verso opposto.
Non e' rumore, e' una regola di codifica diversa, e le note di B la rendono esplicita: su 4
dei 35 testi che chiama collocati la nota **nega la copertura** che il codice afferma, per
esempio *"Servirebbe una categoria nuova, UNREQUESTED COLOR... tuttavia, forse COLOR_WHP e'
quello che si avvicina di piu"* e *"questo errore e' troppo particolare per farne una
categoria; ho scelto quella semanticamente piu' vicina"*. La scheda offriva "collocato" per
due cose diverse, **la casella esiste** e **ho scelto la piu' vicina**, e non le separava:
e' un difetto dello strumento di codifica, si dichiara, e un disegno futuro mette la terza
opzione.

**Il risultato vero sta nelle note, non nel kappa.** I due codificatori arrivano **alla
stessa lacuna strutturale da due direzioni opposte**.

- B la nomina: **UNREQUESTED REMOVAL**, su entrambi i testi che tutti e due chiamiamo buco.
- A la deduce dalla tassonomia: `OVERGEN_TME` e' *"More elements added than requested"*, e
  UNREQ contiene `NCE` nuovi elementi, `NTA` nuovo testo, `NDE` nuove decorazioni.

**Le due famiglie dell'eccesso sono definite solo per le aggiunte, mentre una delle tre
operazioni e' la cancellazione.** Un terzo del corpus non ha dove andare quando il modello
toglie piu' del richiesto o toglie quello che non doveva.

B aggiunge una lacuna che A aveva mancato, **UNREQUESTED COLOR**, su 3 testi: `COLOR_ECE` e'
*"Elements outside the target recoloured"* e presuppone che la richiesta fosse di
ricolorare, quindi su una DELETE o una GENERATE non c'e' nessun bersaglio da cui stare
fuori, e il colore che cambia senza che nessuno l'abbia chiesto resta senza casella.

**La generalizzazione che tiene insieme le due.** Diversi sottotipi **presuppongono quale
operazione sia stata chiesta**: ECE presuppone il ricolorare, TME e UNREQ presuppongono
l'aggiungere. E' lo stesso difetto del §4.2 visto dall'altro lato: la tassonomia mescola
*che difetto e'* con *cosa era stato chiesto*, e quando le due cose non coincidono il
sottotipo non calza. Due codificatori indipendenti ci arrivano per strade diverse, che e'
evidenza piu' forte di un kappa alto.

## 5. Cosa ne consegue per la submission

Proposte, non decisioni: la prosa e l'impostazione sono dell'autore.

1. **Il contributo 1 cambia verso.** Non "abbiamo validato un judge VLM" ma: *un judge VLM
   di frontiera e i designer non concordano sulla qualita' delle modifiche ai chart, e il
   disaccordo e' strutturato*. Il judge e' bimodale dove i designer sono tolleranti; non
   vede il difetto dominante (TEXT, richiamo 0,27 con precisione 1,00) e segnala
   sovra-generazione dove gli umani non ne vedono. Per EuroVis e' un risultato, perche'
   dice alla comunita' che oggi un judge VLM non sostituisce un designer su questo compito.
2. **I numeri del corpus restano, con una qualificazione precisa.** Il labeling dei
   42.190, l'ablation e il braccio Fix sono misure **interne allo strumento**. Restano
   valide come confronti **appaiati fra bracci**, perche' lo stesso strumento misura i due
   lati e il suo bias si cancella nella differenza, a meno che il bias interagisca col
   braccio. Non si possono riportare come "il CAF cambia cosa un designer accetterebbe".
   Il 58,0% di auto_reject va riportato come tasso di rifiuto del judge, mai come tasso di
   fallimento percepito.
3. **L'evidenza umana del paper diventa lo studio GUI e questa analisi qualitativa.** Tre
   partecipanti, CAF alza l'accuratezza accettata in 3 su 3: e' poco, ed e' tutto quello
   che abbiamo di ancorato agli umani. Insieme ai 180 testi.
4. **Alfa 0,37 e' un argomento, non un imbarazzo.** Se i designer concordano poco su cosa
   sia accettabile, allora un sistema che converge a "quanto chiesto dall'utente" ha
   bisogno dell'utente nel ciclo. E' la tesi CAF, e arriva dal fallimento del gate.
5. **La tassonomia si chiude con il §4**, non con nuove famiglie a tavolino: due assi
   separati nello strumento, i sei buchi del §4.1 come sottotipi nuovi, QUALITY da fondere
   o togliere, un'opzione "cambiato ma lecito".

## 6. Limiti di questa lettura

- **41 coppie.** Gli intervalli sono larghi e nessun numero per cella e' leggibile.
- **Lettura pre-chiusura.** La primaria e' il 27 novembre dopo le 22:59:59 UTC con
  `--cutoff`. Non ci si aspetta che cambi il verdetto: da 0,05 a 0,70 non si arriva con
  due o tre rater in piu'.
- **Codifica a due, con ordine dichiarato.** A ha codificato per primo mentre scriveva
  questa analisi, quindi A non e' indipendente da essa; B ha codificato alla cieca. Kappa
  0,400 sulla destinazione e 0,502 sul sottotipo (§4.4): i conteggi del §4 vanno letti come
  la lettura di A, con quelli di B accanto, non come una codifica consensuale.
- **Lo strumento di codifica non separava "la casella esiste" da "ho scelto la piu'
  vicina"**, e quattro note di B mostrano che la differenza conta. Il disaccordo a senso
  unico e' in buona parte questo.
- **La ri-sintesi come buco della tassonomia poggia su un testo solo** alla grana
  dell'item ("Vorrei dire nothing changed, ma in realta' ha ricreato l'immagine base, ma
  male"). Gli altri due testi che la nominano descrivono difetti che un sottotipo copre,
  `LAYOUT_SCH` per il tipo di segno e `LAYOUT_VAL` per i valori inventati. Il **meccanismo**
  resta sostenuto dall'ablation, dove COLOR passa dal 16% al 99% su EDIT/scatter, che e'
  evidenza indipendente e forte; **la richiesta di un sottotipo nuovo per la ri-sintesi**, no.
- **I conteggi del §3 sono limiti inferiori** da regex bilingui, non stime.
- **Il numero sbagliato nei prompt** contamina un sottoinsieme identificabile delle
  etichette umane.
- Un rater escluso dal controllo di attenzione; la sensibilita' col criterio stretto e
  le altre del piano §3 girano con `analisi_chiusura.py` alla chiusura.

## 7. Come si rifanno i numeri

```
python analisi_agreement.py --crowd risultati_crowd/2026-11-26_chiusura/export.csv \
  --judge locale_zero=gold_eval_v3_nofewshot/eval_report.csv \
  --judge locale_few=gold_eval_v3_fewshot/eval_report.csv \
  --judge luna_zero=gold_eval_v3_openai_luna_zero/eval_report.csv \
  --judge luna_few=gold_eval_v3_openai_luna_few/eval_report.csv \
  --judge terra_zero=gold_eval_v3_openai_terra_zero/eval_report.csv \
  --judge terra_few=gold_eval_v3_openai_terra_few/eval_report.csv \
  --prefer locale_zero,locale_few,luna_zero,luna_few,terra_zero,terra_few \
  --out analisi/agreement_prechiusura_26nov

python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura \
  --out analisi/commenti_crowd
```

## 8. La chiusura, 27 novembre 2026

**Nessun rater e' arrivato dopo il 26 novembre.** Allo scatto dell'analisi, 36 rater entrati,
**20 che hanno finito il blocco base**, 247 risposte gold, 729 occorrenze, 48 coppie su 96 con
k >= 5. La chiusura preregistrata restava il 27 alle 23:59 e l'autore ha deciso di considerare
chiusa la raccolta in anticipo, visto che il flusso era a zero da ventiquattro ore: l'analisi
primaria e' girata sull'export del **27 novembre alle 13:28**
(`risultati_crowd/2026-11-27_chiusura/export.csv`, fuori da git), con
`python analisi_chiusura.py --crowd ... --out analisi/chiusura_27nov`. Deviazione dichiarata:
l'ora del taglio e' quella, non le 23:59.

### 8.1 L'accordo, tabella primaria

48 coppie con cinque giudizi o piu', 235 giudizi nel tetto umano.

| giudice | QWK | IC 95% | kappa sull'esito | esatto | MAE |
|---|---|---|---|---|---|
| box zero-shot | +0,045 | [-0,108, +0,214] | +0,136 | 0,229 | 1,229 |
| box few-shot | -0,051 | [-0,258, +0,157] | +0,002 | 0,146 | 1,375 |
| luna zero-shot | +0,135 | [+0,029, +0,245] | 0,000 | 0,167 | 1,083 |
| luna few-shot | +0,091 | [-0,027, +0,228] | 0,000 | 0,208 | 1,042 |
| **terra zero-shot** | **+0,164** | **[+0,038, +0,298]** | 0,000 | 0,229 | 0,938 |
| terra few-shot | +0,110 | [-0,025, +0,244] | 0,000 | 0,271 | 0,938 |
| **tetto umano, leave-one-out** | **0,499** | | | | |

**Il gate resta fallito**, e la formulazione precisa e' questa: la configurazione migliore
arriva a **un terzo del tetto umano**, e due configurazioni su sei hanno l'intervallo che
**esclude lo zero** (luna e terra zero-shot). Non e' assenza di segnale, e' un segnale debole
e misurato. Il giudice del box, che ha etichettato i 42.190, e' fra i peggiori: QWK +0,045 con
intervallo che contiene lo zero.

Il kappa sull'esito e' zero per quattro giudici su sei: su PASS/FAIL i giudici OpenAI non
aggiungono niente al caso, mentre il box ne ha un po' (+0,136).

### 8.2 Le tre sensibilita' preregistrate, tutte concordi

| variante | QWK, da / a | tetto umano |
|---|---|---|
| primaria | -0,051 / +0,164 | 0,499 |
| controllo di attenzione stretto | -0,051 / +0,164 | 0,560 |
| solo rater con il controllo superato | -0,051 / +0,164 | 0,501 |
| k alternativo (41 coppie) | -0,044 / +0,142 | 0,508 |

Nessuna variante muove la conclusione: i filtri sui controlli di attenzione cambiano il tetto
umano fra 0,499 e 0,560 e lasciano i giudici dove sono. **La misura e' robusta al modo di
contare**, ed e' quello che la rende pubblicabile come risultato negativo.

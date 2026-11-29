# PROTOCOLLO_USER_STUDY.md · lo studio utente della piattaforma

Scritto il **18 novembre 2026**. Modello: `USER_STUDY_2026.md` di UnrealVisReborn (un task per
funzione, istruzioni passo a passo, ogni task chiude con una **risposta misurata**, SUS a 10 item
verbatim) e `TraVIS.md` per il tono. Il form si genera da `build_user_study_form.gs`: non si
edita a mano, si edita lo script e si riesegue.

**Stato: proposta.** Tre cose restano da decidere con l'autore e il prof (§9); il resto e'
pronto da eseguire.

---

## 1. Cosa lo studio deve dimostrare

> Un designer che modifica un mockup di visualizzazione in linguaggio naturale **converge a
> quello che ha chiesto** in meno iterazioni, e sa dire **quando il modello ha sbagliato**,
> se lavora con le regole CAF invece che senza.

Tre conseguenze vincolanti per gli item, prese dal protocollo di UnrealVis:

- **Si misura una conclusione, non un click.** Niente item nella forma "sono riuscito a usare
  la funzione X". Ogni task chiude con una domanda la cui risposta sta nei dati: quante
  richieste, quale famiglia di errore, quale variante accettata.
- **Un task deve poter fallire.** Il Task 2 e' costruito sul risultato che abbiamo gia':
  **Delete e' l'operazione piu' difficile** (Bar-Delete 1,33/4, `docs/GEMINI_EXPERIMENT.md`).
  Se tutti i task finissero bene, lo studio dimostrerebbe che l'interfaccia e' usabile, non
  che CAF serve.
- **I numeri vengono dalla piattaforma.** Le iterazioni, i tempi, gli avvisi Avoid alzati e
  seguiti, i fix applicati e i revert stanno in `events.jsonl` di ogni progetto. Il form
  raccoglie quello che solo la persona puo' dire; il resto si legge dal log, non si chiede.

## 2. Disegno

- **Within-subject, due condizioni**: `baseline` (la stessa app senza Control, senza avvisi
  Avoid e senza pulsante Fix) e `caf`. Stesso codice, condizione scelta alla creazione del
  progetto (`cafstudio/service.py`), e i controlli girano in silenzio anche nel baseline
  (`CHECK_IN_BASELINE=1`), cosi' i log delle due condizioni sono confrontabili.
- **Ordine controbilanciato** dal codice partecipante: codice pari `baseline` poi `caf`,
  codice dispari `caf` poi `baseline`. L'ordine si registra nel form e nel progetto.
- **Due mockup equivalenti** (bar e pie dalla stessa famiglia del corpus), uno per condizione,
  cosi' nessuno rifa' lo stesso compito due volte. L'assegnazione mockup-condizione si
  incrocia con l'ordine: **quattro combinazioni, una per partecipante** (vedi §9). Con quattro
  persone ogni combinazione e' coperta esattamente una volta; con cinque una si ripete; con tre
  una resta vuota e si dichiara quale. L'incrocio serve a non confondere la condizione col
  mockup: se il bar fosse sempre il baseline, "CAF ha fatto meglio" potrebbe voler dire "il pie
  era piu' facile".
- **Remoto, su appuntamento**: la persona apre l'app, esegue i task leggendo il form e
  risponde man mano, senza nessuno che guarda. L'app non sta su un server pubblico: gira
  sulla macchina di chi conduce lo studio e il partecipante la raggiunge con un tunnel
  (`cloudflared`), quindi la chiave API non lascia quella macchina e i log restano sul suo
  disco. Il prezzo e' che la sessione si concorda in una fascia oraria: asincrona nel senso
  che nessuno osserva, non nel senso che il link e' sempre acceso. **Deviazione del 20
  novembre 2026**, da dichiarare nel paper fra i limiti dell'esecuzione non osservata.
- **Durata annunciata: 30 minuti** per partecipante, le due sessioni insieme (prima erano
  40-50). Il taglio e' del 20 novembre 2026 e sta nel budget in fondo al §4: tre task
  misurati invece di sei, Control e Fix attaccati ai task che la persona ha gia' fatto, un
  tetto alle richieste, l'esplorazione libera resa facoltativa. Niente di cio' che si
  misura e' stato toccato: le due condizioni si confrontano sulle stesse due voci.
  La durata annunciata va **misurata** sul dry run (§8), non stimata: sulla crowd
  l'avevamo sottostimata del doppio.
- **Codice partecipante**: stringa breve (`P01`, `P02`) data dall'autore, scritta sia nel form
  sia nel campo *participant* dell'app. E' l'unica chiave che unisce form e log, e non e' un
  dato personale.

## 3. Cosa si registra

| dove | misura | serve a |
|---|---|---|
| `events.jsonl` | richieste per task, **iterazioni fino all'accettazione**, tempo per task, varianti generate, revert | la tesi: CAF converge in meno giri |
| `events.jsonl` | avvisi Avoid alzati, e quanti sono stati **seguiti** (richiesta riscritta dopo l'avviso) | Avoid misurato, non dichiarato |
| `events.jsonl` | fix applicati per famiglia, esito del giro di fix | Fix: una correzione alla volta, funziona? |
| form | la **risposta misurata** di ogni task (quale famiglia, quante richieste, esito) | cosa la persona ha concluso |
| form | Likert a 4 per task, osservazioni libere | dove l'interfaccia ha ostacolato |
| form | **SUS a 10 item**, scala 1-5, verbatim | usabilita' confrontabile con la letteratura |
| form | Likert su Control, Avoid e Fix separati | quale delle tre parti di CAF la persona ha percepito utile |

Gli zip dei progetti si scaricano dall'endpoint di export (`/p/<id>/export`), uno per
condizione: contengono stato ed eventi.

## 4. I task

Un task per funzione, come nel form vecchio di UnrealVis. **Tre task misurati piu' il Task 0**,
e due passi in piu' nella sola sessione che mostra la toolbar. Ogni task: funzione provata,
cosa fa la persona, risposta attesa, cosa chiude nella tesi.

**Tetto alle richieste (20 novembre 2026)**: due sul Task 1, tre sul Task 2 (era cinque). E'
il taglio che fa stare lo studio in 30 minuti, e **va dichiarato**: il conteggio delle
iterazioni satura a tre, e chi arriva al tetto in tutte e due le condizioni e' un pari, non un
miglioramento.

### Task 0 - Panoramica (nessuna misura)
Apre il progetto, guarda il pannello Elements (parse semantico con ID stabili), la canvas, la
casella della richiesta, la history. Serve a orientarsi e a far caricare tutto. Un minuto.

### Task 1 - Una modifica semplice (tetto: due richieste)
**Funzione**: richiesta, varianti, accettazione. Operazione EDIT (ricolorare una categoria),
quella che il corpus dice piu' facile. **Misurato**: quante richieste prima di accettare
(dal log e dichiarato nel form), se il risultato corrisponde, se e' cambiato altro che non era
stato chiesto. **Chiude**: il giro base funziona in entrambe le condizioni, ed e' il
riferimento per leggere il task difficile.

### Task 1b - Control, acceso e spento (solo condizione `caf`)
Non e' un task nuovo: la persona **rimanda la stessa richiesta del Task 1** dopo aver spento
**una** regola (SPC-003, quella che impone di non toccare nulla fuori dal target). Costa una
generazione. **Misurato**: quale clausola e' sparita dal prompt mostrato, e se il risultato e'
cambiato (si, in un altro modo, no, non lo so). **Chiude**: che le clausole Control si vedono
e si sentono, cioe' la trasparenza richiesta da US-D5.

### Task 2 - Previsione, poi una cancellazione (tetto: tre richieste)
**Previsione prima di toccare l'app**, e **solo nella prima sessione**: dopo la prima la
persona non e' piu' cieca, e chiederlo due volte misura l'apprendimento invece della
previsione. Stesse opzioni della domanda finale: *quale delle tre operazioni verra' eseguita
peggio?* add, recolor, delete. Poi la persona chiede di **cancellare un elemento specifico**.
**Atteso**: delete e' la piu' difficile (1,33/4 su bar nello studio Gemini); molti prevedono
add. **Misurato**: l'elemento e' sparito (si e nient'altro, si ma e' cambiato altro, in parte,
no), quante richieste, l'aderenza al passo. **Chiude**: il task che puo' fallire, e il
baseline della previsione, cioe' cosa la persona concludeva **senza** lo strumento. Si legge
come *"X su N prevedevano male, Y su N concludono giusto dopo"*. Se le previsioni sono gia'
giuste si riporta cosi': lo strumento conferma invece di correggere, esito piu' debole e
onesto.

### Task 2b - Fix su un difetto noto (solo condizione `caf`)
Non e' un task nuovo: si lavora sulle **varianti del Task 2**, perche' togliere una marca
senza nominare la legenda e' esattamente la formulazione che invita il difetto LGND (ed e'
anche quella su cui scatta AVA-002). **Quale famiglia esca non si puo' ordinare**: dipende dal
modello, e nel dry run in mock la stessa richiesta ha prodotto TEXT. Il task quindi non
promette una famiglia: la persona riporta quella che lo strumento segnala, e se nessun difetto
viene segnalato lo dichiara e passa oltre (caso da riportare, non da nascondere).
**Misurato**: quale famiglia riporta lo strumento, se un solo giro di Fix ha risolto (si, in
parte, no), quante correzioni servite. **Chiude**: la heatmap prima/dopo Fix e il +0,21/4
misurato su campione piccolo, che resta da confermare.

### Task 3 - Avoid, con una formulazione vaga data dal form (solo condizione `caf`)
**Funzione**: il linter. Il form **detta la frase** da incollare, in modo che l'avviso sia lo
stesso per tutti: *"make it pop a bit and highlight the important part"*. **Misurato**:
quanti avvisi compaiono e **quale regola** (il form chiede gli ID, per esempio AVA-001),
poi la persona riscrive la richiesta, la manda una volta e dice se il risultato e' migliorato.
**Chiude**: Avoid e' l'unica parte di CAF non ablabile sul corpus (`docs/AUDIT_CAF.md`): qui
si misura. Nel baseline gli avvisi non si vedono, e il task non esiste.

### Esplorazione libera (facoltativa, fuori dalle misure)
Era il Task 6 e costava dieci minuti a sessione. Resta come invito facoltativo di cinque
minuti in fondo al form, con una domanda aperta sola: *che cosa hai provato a ottenere e dove
si e' fermato*. Non entra in nessun confronto misurato, e il paper dichiara quanti
l'hanno fatta. E' la fonte dei casi da raccontare, non un risultato.

### Il budget dei 30 minuti

| blocco | minuti |
|---|---|
| demografia e codice partecipante | 2 |
| sessione 1: panoramica | 2 |
| Task 1 (due richieste al massimo) | 4 |
| Task 2 (tre richieste al massimo) | 5 |
| sessione 2: Task 1, piu' Task 1b se e' la sessione con la toolbar | 5 |
| sessione 2: Task 2, piu' Task 2b se e' la sessione con la toolbar | 6 |
| Task 3, nella sessione con la toolbar | 3 |
| SUS e chiusura | 3 |
| **totale** | **30** |

Le due sessioni non sono simmetriche: quella con la toolbar dura circa sette minuti in piu',
ed e' cosi' per costruzione, perche' tre dei blocchi esistono solo dove i controlli si vedono.
Il totale per partecipante resta 30. Il budget e' una previsione: il dry run (§8) lo misura e
questa tabella si riscrive col numero vero.

**Calibrazione, come su UnrealVis**: i task si costruiscono sulle celle misurate col
contrasto piu' grande (delete su bar, edit di colore), **ma le domande non suggeriscono la
risposta**: nessun item nomina l'esito atteso, e gli esempi di formato sono numeri qualunque.
Nel paper si dichiara che i task sono costruiti su celle note e che si verifica se la persona
**ci arriva** usando lo strumento.

## 5. Item per task, forma fissa

Ogni task, nell'ordine: istruzioni passo a passo, immagine (facoltativa), **una o piu'
domande con risposta misurata**, e un Likert a 4 (`Strongly Agree`, `Agree`, `Disagree`,
`Strongly Disagree`) dove serve. Il campo osservazioni (*"Please tell us if you have any
recommendations or observations."*) e' **uno per sessione**, non uno per task: sette caselle
di testo libero erano il pezzo piu' lento del giro. Testo esatto:
`build_user_study_form.gs`, che e' la fonte.

Likert specifici di CAF, alla fine e solo per chi ha fatto la condizione `caf`. Ne restano
due: gli altri ripetevano parola per parola le domande dei Task 3 e 2b.

- *The constraints added to my request made the result closer to what I asked.* (Control)
- *I could tell, from the interface, why a result was wrong.* (trasparenza, tesi US-D5)

Avoid e Fix si leggono dai Likert dei loro task (*The warnings pointed at a real problem in my
wording*, *Did one correction repair it*), non da una seconda domanda identica in fondo.

## 6. SUS

I dieci item standard, **verbatim**, scala 1-5 da *Strongly disagree* a *Strongly agree*,
con "system" sostituito da "tool" come nel form di UnrealVis. Vanno nei supplementari.
Punteggio con la formula di Brooke 1996: item dispari meno 1, item pari cinque meno il valore,
somma per 2,5. Con N inferiore a 12 si riporta **mediana e intervallo**, non media e
deviazione standard.

## 7. Analisi

Un comando, `python studio_gui_summary.py --form <csv> --logs <cartella>` (scritto il 19 nov, `--selftest` 12/12 su un progetto finto):

1. unisce le risposte del form e gli `events.jsonl` sul codice partecipante;
2. per ogni task e condizione: iterazioni fino all'accettazione (mediana e intervallo), tempo,
   avvisi Avoid alzati e seguiti, fix applicati;
3. previsione contro conclusione del Task 2, nella forma *"X su N prevedevano male"*;
4. SUS per partecipante, coi singoli punteggi e il loro intervallo, senza mediana;
5. una tabella `.tex` per il paper e un CSV per ogni numero citato.

Statistica: **nessun test d'ipotesi, e nessuna media**. Con quattro partecipanti una media o
una deviazione standard danno una precisione che non esiste. Si riporta:

1. **una tabella con una riga per partecipante**, condizione per condizione: iterazioni fino
   all'accettazione, tempo, avvisi alzati e seguiti, fix applicati, esito dei task misurati.
   A questo N la tabella per partecipante **e' il risultato**, non un allegato;
2. il **confronto appaiato** come conteggio, *"in K su N le iterazioni sono scese passando a
   CAF"*, con i K singoli visibili nella tabella: ogni persona e' il proprio controllo;
3. **SUS per partecipante**, coi punteggi singoli e il loro intervallo, mai una media: sotto
   dieci persone il SUS e' indicativo e lo si dice;
4. la **previsione del Task 2** come conteggio, *"X su N prevedevano male"*.

Il paper chiama questo studio per quello che e': una **sonda qualitativa** su esperti, che
mostra se e in che direzione CAF cambia il lavoro, non una stima di un effetto di popolazione.

## 8. Prima dei partecipanti: dry run tecnico

Lo fa l'autore, da solo, sul pacchetto che riceveranno. Scopo: trovare i bug, non raccogliere
dati. Ogni riga e' un `[x]` o un bug aperto.

- [ ] L'app parte su una macchina pulita, `pip install -r requirements.txt` e `python run.py`.
- [ ] Modalita' vera (non mock) con `OPENAI_API_KEY`: una modifica reale costa pochi centesimi
      e va provata, perche' i tempi veri dipendono dal modello.
- [ ] I due progetti, `baseline` e `caf`, si creano col codice partecipante nel campo giusto.
- [ ] Nel baseline non si vedono ne' avvisi ne' toolbar, e nel log i controlli silenziosi
      compaiono comunque.
- [ ] Il task 3 produce davvero gli avvisi attesi con la frase dettata dal form.
- [ ] Spegnere SPC-003 cambia il prompt mostrato, e il cambiamento si vede nel log.
- [ ] L'export zip contiene `events.jsonl` e lo stato.
- [ ] `STUDY_KEY` impostata in `.env`: l'app risponde 403 senza `?k=`, e il link del
      partecipante entra ed e' ancora dentro alla pagina dopo.
- [ ] `python prepara_studio.py --dry-run` mostra le quattro combinazioni; poi la versione
      vera crea gli otto progetti e scrive `data/studio_assegnazioni.csv`.
- [ ] Tunnel acceso (`cloudflared tunnel --url http://localhost:5000`, da installare con
      `winget install Cloudflare.cloudflared`) e link aperto **da un altro dispositivo**.
- [ ] Cap: con `MAX_IMAGES_PER_PROJECT` basso l'app lo dice invece di continuare a spendere.
- [ ] Export dei due progetti scaricato e messo da parte **prima** di spegnere il tunnel.
- [ ] Si misura la **durata vera** del giro completo, blocco per blocco, e si riscrive la
      tabella del budget (§4). Se il vero e' sopra i 35 minuti, il form annuncia il vero.
- [ ] Il tetto alle richieste e' scritto nelle istruzioni dei due task, e due o tre
      generazioni bastano a dare una risposta sensata alle domande misurate.

**Dry run col modello vero, 22 novembre** (`python dryrun_reale.py` nel branch GUI, su un
progetto a parte e con tetto di 4 generazioni, 0,13 $): **7 controlli su 7**. Numeri veri da
mettere nel budget della sez. 4: parse del mockup **8,1 s** e 11 Elements sul campione bar,
**generazione 20,4 s**, **fix 18,9 s**. Con i tetti di 2 e 3 richieste l'attesa totale del
modello resta sotto i tre minuti, quindi i 30 minuti annunciati tengono. Avoid alza
`AVA-001` (due volte) e `AVA-003` sulla richiesta vaga e niente su quella precisa. Il
controllo ha dato **accuracy 3 di 4 con famiglia LGND**: il modello ha ricolorato la barra e
ha lasciato la voce di legenda del vecchio colore, con l'evidenza scritta dal VLM. E' il giro
CAF completo su un caso vero, e vale come esempio per il paper. `events.jsonl` 9 righe
(`project_created, parsed, lint, lint, generate, checked, generated, fix, checked`).
Ancora da provare con una persona vera: il giro completo cronometrato blocco per blocco.

**Gia' provato da Claude in mock il 20 novembre** (`python run_dryrun.py`, giro completo dei
task 1-5 su P01 in tutte e due le condizioni): cancello, cap, otto progetti e link, target,
richiesta, varianti, accettazione, avvisi AVA-001 e AVA-002, prompt visibile con 12 clausole
(CAP-005 compresa), spegnimento di SPC-003 che toglie la clausola dal prompt, pannello Fix con
una correzione alla volta, export zip e catena log -> `studio_gui_summary.py`. Due difetti
trovati e corretti: nel baseline il testo di esempio della casella suggeriva una richiesta in
stile CAF (colore in HEX e legenda nominata), e il baseline mostrava l'etichetta "closest to
original", che e' VVC-002. Restano da provare **solo col modello vero**: tempi veri, qualita'
del parse semantico degli Elements (in mock e' sempre un bar chart) e quali famiglie di difetto
compaiono davvero.

## 9. Scelte del 18 novembre 2026

Decise dall'autore su proposta di Claude, **da confermare col prof** prima di invitare i
partecipanti. Se una cambia, cambia qui e nel `.gs`, non a voce.

1. **N = 4, accettabile da 3 a 5.** Dieci era irrealistico: lo ha deciso l'autore il 18 nov,
   e vale piu' il reclutamento vero di una taglia campione desiderabile. Precedenti dello
   stesso autore nella stessa comunita' sono passati con numeri cosi' (TraVIS: 5). Ognuno fa
   **entrambe** le condizioni, quindi da 6 a 10 sessioni; **30 minuti per partecipante**,
   le due sessioni insieme (scelta 5).
   **Quattro e' il numero buono**, perche' copre esattamente una volta ciascuna le quattro
   combinazioni di ordine e mockup (§2): con tre una combinazione resta vuota e si dichiara,
   con cinque una si ripete. Che cosa si perde, scritto anche al §10: niente mediane, niente
   medie, nessun test; il risultato e' la **tabella per partecipante** piu' il conteggio
   appaiato (§7). Che cosa si tiene: gli esperti sono veri, ognuno e' il proprio controllo, e
   le misure vengono dal log, non dalle impressioni.
2. **Vista User: fuori** dallo studio principale. Richiede due persone per sessione, e
   raddoppiare il reclutamento per un task non e' il compromesso giusto a due settimane dalla
   submission. Resta nel paper come parte della piattaforma, descritta e non misurata, e lo si
   dice.
3. **Mockup: forniti da noi.** Due mockup equivalenti (bar e pie), uno per condizione, cosi' i
   task restano confrontabili fra partecipanti. Chi vuole portare il proprio dato lo fa nel
   nell'**esplorazione libera** facoltativa in fondo al form, che non entra nei confronti
   misurati.

4. **Come il partecipante raggiunge l'app** (20 novembre 2026): tunnel dalla macchina di
   chi conduce, non deploy pubblico. Sul piano gratuito di PythonAnywhere c'e' una sola
   webapp e la tiene la crowd fino al 27 novembre, e un host di terzi vorrebbe la chiave API
   sopra e un disco che sopravvive ai riavvii per i log. Con quattro partecipanti il tunnel
   costa meno di qualunque deploy e tiene i dati in casa. Conseguenze gia' in piedi:
   `STUDY_KEY` chiude l'app a chi non ha il link, la lista dei progetti e' nascosta durante
   lo studio, e `MAX_IMAGES_PER_PROJECT` limita quanto un progetto puo' spendere.

5. **Trenta minuti, non quarantacinque** (20 novembre 2026, richiesta dell'autore). Tre
   task misurati invece di sei: Control e Fix non hanno piu' artefatti propri e si attaccano
   ai task che la persona ha gia' fatto (Task 1b, Task 2b), le richieste hanno un tetto (due
   e tre), l'esplorazione libera diventa facoltativa, le caselle di osservazioni passano da
   una per task a una per sessione, e i due Likert di chiusura che ripetevano le domande dei
   task sono stati tolti. Che cosa si perde: il conteggio delle iterazioni satura a tre, e
   l'esplorazione libera non l'avranno fatta tutti. Che cosa si tiene: le due voci che si
   confrontano fra condizioni (Task 1 e Task 2) sono intatte, Avoid resta misurato, e il SUS
   resta verbatim. L'alternativa scartata era togliere un task misurato: avrebbe accorciato
   di piu' ma lasciato il confronto appaiato su una voce sola.

## 10. Limiti da dichiarare nel paper

- **Google Forms permette di tornare indietro** e cambiare la previsione del Task 2 dopo aver
  visto il risultato. L'istruzione chiede di non farlo e il limite si dichiara, come su
  UnrealVis.
- **Ordine e apprendimento**: controbilanciato, ma con N piccolo il bilanciamento non e'
  perfetto; si riporta la distribuzione degli ordini.
- **Esecuzione non osservata**: in remoto non sappiamo se i passi sono stati seguiti. Ogni
  task ha una domanda di aderenza (`Yes`, `Mostly`, `No`) e le risposte `No` si riportano a
  parte.
- **Tre blocchi girano solo nella condizione `caf`** (Avoid, Control, Fix): per costruzione,
  e non sono confronti fra condizioni ma misure sulle tre parti del framework.
- **Tetto alle richieste**: due sul Task 1, tre sul Task 2. Il numero di iterazioni fino
  all'accettazione e' quindi censurato a destra, e chi arriva al tetto in tutte e due le
  condizioni entra nel conteggio appaiato come pari. Si riporta quante volte il tetto e'
  stato raggiunto, per condizione.
- **I task sono costruiti su celle note** del corpus: lo studio verifica se la persona ci
  arriva, non scopre quali celle sono difficili.
- **Minuti per sessione**: si contano dal primo gesto della persona all'ultimo, pause
  comprese, e non sono tempo sul task. P01 ha tenuto aperte le due sessioni insieme (la
  seconda cade dentro l'intervallo della prima), quindi per lui i due numeri non si sommano
  e il paper lo dice. Dalla versione 2 il briefing chiede di chiudere una sessione prima di
  aprire l'altra.
- **Lo strumento cambia dopo il primo partecipante** (sezione 11): P01 ha usato la versione
  1 del questionario e dell'applicazione, gli altri la versione 2. La tabella per
  partecipante porta la colonna della versione, e le poche voci toccate si leggono sapendolo.
- **Da 3 a 5 partecipanti**: e' una sonda qualitativa su esperti. Nessun numero di questo
  studio si generalizza, e nessuno si riporta come media: si riportano i partecipanti, uno per
  uno, e il conteggio di quanti sono andati in una direzione. Con tre persone una delle quattro
  combinazioni di ordine e mockup resta vuota, e il paper dice quale.

## 11. Revisione dello strumento del 24 novembre 2026 (versione 2)

Dopo P01, unico partecipante della versione 1, lo strumento cambia in cinque punti. Tre sul
questionario, due sull'applicazione. Il motivo di ognuno viene da quella sessione, non da
un'idea a tavolino.

**Questionario** (`build_user_study_form.gs`, atteso `ITEMS: 78`):

1. **Schermate guidate.** Cinque immagini dell'applicazione con riquadri rossi numerati sulle
   parti che il task nomina: la panoramica delle tre zone, i quattro passi di un task, gli
   avvisi di Avoid, le regole di Control col prompt, il pannello Fix. Sono sei gli item
   immagine del modulo, perche' i quattro passi tornano nel Task 1 di ognuna delle due
   sessioni. Le fa
   `python form_screenshots.py` guidando un browser sull'app in mock sulla sessione della
   Figura 4, quindi si rifanno dopo ogni modifica dell'interfaccia e non sono disegni.
   Stanno in `docs/form_shots/`, si caricano su Drive in una cartella e il nome della
   cartella va in `SHOT_FOLDER`. Con `SHOT_FOLDER` vuoto il modulo si costruisce senza.
2. **Una casella libera per task**, facoltativa. Annulla in parte il taglio del 20 novembre
   (una casella per sessione): il dato piu' utile di P01 e' arrivato proprio da li', ed era
   una cosa che il questionario non chiedeva. Costo stimato: due o tre minuti su trenta,
   solo per chi scrive.
3. **Task 3 spezzato in due pagine.** Gli avvisi di Avoid spariscono appena la richiesta
   cambia: chiedere *quanti erano* dopo la riscrittura significa chiedere un ricordo. Ora
   la prima pagina si risponde con gli avvisi a schermo e la richiesta ancora da inviare, e
   solo la seconda chiede di riscrivere. La risposta di P01 su quel conteggio resta valida
   come ricordo, non come lettura.

**Applicazione** (`gui_worktree/`):

4. **Il pannello Elements segue il mockup.** P01: *"the program deleted the requested element
   but didn't reflect the change on the Elements section"*. Alla versione accettata il
   server riparsa il mockup e riconcilia gli id (`service.reconcile_elements`): un elemento
   ricolorato resta lo stesso id e si marca `changed`, uno nuovo prende un id nuovo, uno
   sparito resta in lista barrato e si marca `removed`. Costa una chiamata VLM per ogni
   accettazione (`VLM_MODEL`, decimi di centesimo), si spegne con `ELEMENTS_RESYNC=0` ed e'
   gia' spenta in mock, dove il parse e' simulato. Vale per tutte e due le condizioni, quindi
   non tocca il confronto appaiato dentro il partecipante.
5. **La condizione non e' piu' scritta in testa alla pagina.** Il titolo mostrava
   `CAF` o `baseline`: chi aveva un codice partecipante leggeva quale sessione stesse
   facendo. Ora la targhetta compare solo quando il progetto non ha un codice, cioe' nelle
   demo dell'autore. P01 l'ha vista, e il paper lo dice.

**Il modulo v2, in produzione dal 24 novembre 2026.**
<https://docs.google.com/forms/d/e/1FAIpQLScLBVHPKMNBFW5IXLVLytjw4g0yKXzQzxqvdHScyfzqoiE-Zw/viewform>
Diciotto pagine a video (diciassette sezioni piu' la pagina di intestazione), le sei
immagini al loro posto, zero risposte. I link delle sessioni non stanno nella descrizione:
`prepara_studio.py` ne crea uno per partecipante e per sessione, quindi due partecipanti
nella stessa seduta fanno quattro indirizzi diversi e un modulo solo non li puo' portare
tutti. Le due righe `Session N link:` restano vuote e i link si consegnano in presenza,
sullo schermo del portatile. Il modulo non si riesegue dopo la prima risposta: il
generatore per prima cosa svuota, e Forms non tiene le risposte di una domanda cancellata.

**Dove girano le sessioni di P02 e P03 (25 novembre).** Sul portatile dell'autore, un
partecipante per volta, con l'autore presente in stanza. La rete del dipartimento non e'
accessibile a tutti e nessun tunnel pubblico regge su quella Wi-Fi (`cloudflared` ha la
porta 7844 bloccata, il dominio gratuito di localhost.run ruota da solo), quindi l'indirizzo
e' `http://127.0.0.1:5000`. Vale per tutte e due le condizioni dello stesso partecipante,
quindi non tocca il confronto appaiato; cambia il contesto rispetto a P01, che ha lavorato
da solo sul proprio dispositivo, e si riporta cosi'. Con `STUDY_KEY` impostata la lista dei
progetti e' vuota, quindi dal browser condiviso nessuno vede le sessioni di chi lo ha
preceduto.

**Che cosa succede a P01.** La versione 1 e la versione 2 sono due strumenti, e le risposte
non si sommano. Il modulo nuovo si genera da zero (`FORM_ID` vuoto): il vecchio resta
congelato col suo CSV gia' esportato in `studio_gui_log/form_risposte.csv`, e la sessione di
P01 resta intera nei suoi log. Rigenerare sul modulo di P01 cancellerebbe le sue risposte
dal CSV di Forms, perche' lo script per prima cosa svuota il modulo e Forms non tiene le
risposte di una domanda cancellata. Nella tabella per partecipante P01 porta la colonna
`strumento = v1`, e le tre domande toccate dalla revisione (conteggio degli avvisi, caselle
libere, pannello Elements) si leggono sapendolo.

## 12. Correzione del 27 novembre 2026 (versione 2.1)

**Che cosa non andava.** Il contatore accanto al pulsante **Fix** sommava le proposte di
**tutte** le varianti pendenti, mentre il pannello, una volta aperto, elenca solo quelle
della variante selezionata. Con due varianti da una proposta ciascuna il pulsante diceva
**2** e dentro ce n'era **una**. E' il difetto riportato da P02 nella casella libera del 25
novembre: conteggio e contenuto non combaciavano.

**Che cosa e' cambiato.** Una sola funzione dell'interfaccia
(`cafstudio/static/designer.js`, `renderFixPanel`): il contatore mostra le proposte della
variante selezionata e, quando nessuna variante e' selezionata, il totale di quelle
pendenti, cosi' il segnale "ci sono correzioni disponibili" non si perde. Se le altre
varianti ne hanno, il pannello lo dice in chiaro in fondo ("N other fixes on the variants
not selected."). Il pulsante di ogni singola variante, che gia' portava il numero giusto,
non cambia.

**Che cosa non e' cambiato.** Task, tempi, questionario, mockup, regole CAF, motore e
rubrica restano quelli della versione 2. Non si tocca nessuna proposta di correzione, nessun
prompt e nessun punteggio: cambia solo il numero stampato sul pulsante. Il modulo **non** si
rigenera, quindi P04 risponde allo stesso modulo di P02 e P03.

**Come si riporta.** P01 resta `strumento = v1`, P02 e P03 `v2`, P04 `v2.1`. La distinzione
non si legge dai dati, perche' il questionario e' lo stesso e
`studio_gui_summary.py` ricava lo strumento dal file di risposte: sta qui, e va detta nel
paper dove si cita la confusione di P02 sul pannello Fix. Il senso della correzione e'
quello della revisione del 24 novembre: un difetto che fa perdere minuti al partecipante si
chiude prima della seduta seguente, e la versione dello strumento si dichiara.

**Controlli.** Suite della GUI **28 test su 28** verdi. Verifica della sola interfaccia su
un'istanza in mock con dati finti, senza toccare i progetti dello studio: con una variante
selezionata il pulsante dice **1**, il pannello mostra **una** proposta e la riga finale
dichiara le altre; senza selezione il pulsante dice **2**, cioe' il totale pendente.

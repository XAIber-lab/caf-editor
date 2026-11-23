# Piano di analisi della crowd (fissato prima dei dati)

Scritto il **18 novembre 2026**, con la raccolta aperta da un giorno: 41 giudizi gold, nessuna
coppia con più di 2 giudizi. **Stato: congelato il 18 novembre 2026** col commit che porta
questo file e gli script citati sotto. Le decisioni del §13 sono chiuse: la 1 dall'autore, le
2-6 delegate a Claude dall'autore lo stesso giorno. Da qui in avanti ogni cambiamento va nella
tabella del §14, con data e motivo, e dice se i dati erano già stati visti.

Strumenti, con le regole scritte come costanti in testa ai file (se cambiano lì, cambiano qui):

- `analisi_agreement.py`: una analisi (consenso, accordo, tetto umano, scelta, adeguatezza);
- `analisi_chiusura.py`: analisi primaria più tutte le sensibilità, un comando;
- `paper/figures/make_fig_agreement.py`: la figura, che stampa ogni numero che disegna.

## 0. Cosa si era già visto quando il piano è stato scritto

- **Visti:** i conteggi di `/admin/status`, l'avanzamento per rater, i tempi, le righe dei
  controlli di attenzione e la distribuzione grezza delle Accuracy date dai primi 5 rater.
- **Mai calcolati:** accordo judge-umani e accordo fra umani. Le prove della pipeline sui dati
  veri girano con `--quiet`, che non stampa numeri. Unica eccezione: nel collaudo del 18 nov è
  comparso a video il campo "judge scelto" su 40 coppie con un giudizio ciascuna (k = 1). Era
  il primo dell'ordine di preferenza (§5), quindi non porta informazione, ma si dichiara.
- **Noto prima della crowd** (`docs/REGISTRO_ESPERIMENTI.md` §3.3-3.4): le quattro
  configurazioni OpenAI non danno mai Accuracy 4 e segnalano LAYOUT su 431 coppie su 432; il
  judge locale usa tutta la scala. Le regole del §7 sulle famiglie costanti e la scelta
  dell'ordinale come metrica primaria tengono conto di questo, e sono fissate prima di vedere
  le etichette umane.

## 1. Domande

- **D1 (primaria).** Quanto concorda ciascuna configurazione del judge con il consenso umano su
  Accuracy 1-4? Metrica: QWK, con IC 95% bootstrap sulle coppie.
- **D2.** La configurazione scelta è uno strumento di misura adeguato? Criterio al §6.
- **D3.** Per famiglia di errore: kappa di Cohen, PABAK, prevalenze, P, R, F1 (§7).
- **D4.** Quanto concordano gli umani fra loro: alfa di Krippendorff (ordinale su Accuracy,
  nominale su esito e famiglie) e tetto umano leave-one-out appaiato.
- Tutto il resto è esplorativo (§9).

## 2. Chiusura della raccolta

- **Chiusura fissa: 27 novembre 2026, 23:59:59 ora di Roma (22:59:59 UTC)**, qualunque sia
  il numero di rater (decisione dell'autore, 18 nov, §14). Nessuna proroga, nessuna chiusura
  anticipata in base ai risultati: l'unica chiusura anticipata possibile è il raggiungimento
  del target di disegno, 40 rater che hanno finito il blocco base.
  Il server salva `created` in UTC: verificato il 18 nov confrontando i timestamp del 17 con
  lo stato annotato alle 17:46 ora italiana.
- **Se alla chiusura effettiva i rater che hanno finito sono meno di 20** (e quindi nessuno
  scaglione completo): si analizza con la regola su k del §4, i numeri entrano come
  descrittivi, il paper dice che la validazione resta parziale e i numeri del corpus sono
  stime del judge. La submission non dipende dal numero di rater: dipende dal dichiararlo.
- Chiusura anticipata solo al raggiungimento del target di disegno (40 rater che hanno finito
  il blocco base), mai in base ai risultati.
- L'export si scarica dopo la chiusura; lo script ne registra lo sha256. I giudizi con
  `created` oltre la chiusura sono esclusi (`--cutoff`). Il sito può restare aperto: i giudizi
  arrivati dopo non entrano nell'analisi della submission e, se usati più avanti, si
  riportano come analisi separata.
- Perché il 27: è l'ultima data che lascia cinque giorni interi. Dopo la chiusura servono
  l'export, l'analisi, il labeling dei 42.550 (circa 19 ore sul box, da rifare da zero se
  cade come il 5 nov), i risultati, il testo e il controllo finale, tutto entro il 2 dicembre.
  Chiudere il 29 lascerebbe 3 giorni e metterebbe le 19 ore di labeling sulla stessa notte in
  cui si scrivono i risultati.

## 3. Rater e giudizi inclusi

- Solo la raccolta principale (`pilot = 0`).
- **Controllo di attenzione, criterio largo (primario):** superato se NOACT è l'unica famiglia
  segnata, qualunque sia il sottotipo. **Criterio stretto** (il verdetto salvato dall'app, che
  vuole anche il sottotipo NOACT_NMA) come sensibilità. Chi fallisce un controllo esce con
  tutti i suoi giudizi.
- **Deviazione dichiarata.** L'app usa il criterio stretto dal lancio. Il 18 nov il terzo rater
  ad aver finito risultava bocciato: aveva segnato solo NOACT, con sottotipo NOACT_OTHER, e
  aveva commentato "Sembra come se le due immagini siano identiche". Aveva visto che non era
  cambiato nulla. Il criterio stretto misura la scelta del sottotipo, non l'attenzione. Il
  cambio è deciso dopo aver visto questo caso, ma prima di qualunque accordo judge-umani; nel
  paper si dichiara e si riporta anche la sensibilità col criterio stretto. Il verdetto online
  resta com'è, così tutti i rater sono giudicati dalla stessa app.
- **Rater che si fermano a metà:** inclusi, perché ogni giudizio è completo coppia per coppia e
  l'assegnazione libera le coppie abbandonate (`PENDING_HOURS`). Sensibilità: solo i rater
  arrivati al controllo (`--require-check`).
- **Tempo:** nessuna esclusione nella primaria. Sensibilità: fuori i rater col tempo mediano per
  coppia sotto i 60 secondi (otto domande sì/no più il voto non si leggono in meno; i mediani
  osservati al 18 nov stanno fra 165 e 320 secondi).

## 4. Consenso, coppie analizzate e k

- **Consenso per coppia.** Accuracy = mediana dei k giudizi, arrotondata per difetto quando
  cade a metà (scelta conservativa); famiglia = maggioranza stretta, con i pareggi esclusi per
  quella famiglia; esito = Accuracy ≥ 3.
- **Regola su k** (`--min-k auto`): se almeno **48 coppie** hanno k ≥ 5 (primo scaglione
  completo) si analizzano le coppie con k ≥ 5; altrimenti quelle con k ≥ 3, il pavimento del
  charter (sotto 3 non ci sono né maggioranza né tetto umano). L'altra soglia è una sensibilità.
- **Insufficienza:** se meno di **24 coppie** (una per cella) hanno k ≥ 3, i numeri si
  riportano solo come descrittivi: niente scelta di configurazione, niente claim di validazione.
- Con 48 coppie si hanno 2 coppie per cella: nessuna analisi per cella, e per operazione,
  encoding e shot solo marginali descrittivi (§9).

## 5. Configurazioni candidate e regola di scelta

- **Candidati:** le configurazioni col prompt v3 (stesse domande della crowd app) con un
  verdetto valido su tutte le 432 coppie del gold alla chiusura. Oggi sono cinque: judge
  locale (Qwen3-VL-30B) zero-shot, gpt-5.6-luna zero-shot e few-shot, gpt-5.6-terra zero-shot e
  few-shot (`docs/REGISTRO_ESPERIMENTI.md` §3.3). Il judge locale few-shot v3 entra solo se
  completato prima della chiusura (oggi 75 righe, tutte in errore). Varianti validate dopo la
  chiusura si riportano come esplorative e non partecipano alla scelta.
- Le due run v2 (`gold_eval/`, `gold_eval_nofewshot/`) hanno domande diverse da quelle della
  crowd: solo baseline esplorativa.
- **Regola.** Vince il QWK più alto sulle coppie comuni a tutti i candidati. Per ogni altra
  configurazione si calcola lo scarto dal migliore con bootstrap appaiato sulle coppie (2.000
  ricampionamenti, seed 42): se l'IC 95% dello scarto contiene 0, la configurazione è "pari".
  Fra i pari vince la prima in quest'ordine: **judge locale** (pesi aperti, riproducibile,
  costo zero sui 42k), poi luna zero-shot, luna few-shot, terra zero-shot, terra few-shot
  (costo per coppia crescente, `docs/costi_api.csv`).
- Uscite: `selection.csv` e `chosen_judge` in `summary.json`.

## 6. Adeguatezza: quando il judge è uno strumento di misura

- **Adeguato** su Accuracy se valgono **tutti e tre** i criteri: **QWK ≥ 0,70**,
  **degradazione ≤ 0,10** e **|SMD| ≤ 0,15**. Degradazione = QWK del singolo umano contro il
  consenso degli altri, meno il QWK del judge contro lo stesso bersaglio (leave-one-out
  appaiato). SMD = differenza media standardizzata fra i punteggi del judge e quelli umani
  sulle stesse coppie, scarto delle medie diviso la deviazione standard aggregata: misura il
  bias sistematico di scala, quello che il QWK non vede. Sono i tre criteri dello scoring
  automatico in ambito educativo: Williamson, Xi, Breyer 2012, *A Framework for Evaluation and
  Use of Automated Scoring*, EM:IP 31(1) 2-13, DOI 10.1111/j.1745-3992.2011.00223.x (DOI
  verificato su Crossref il 18 nov; le tre soglie 0,70 / 0,10 / 0,15 risultano da fonti
  secondarie che citano l'articolo, **da ricontrollare sul testo originale prima della
  submission**; lavori recenti usano a volte 0,10 per l'SMD, soglia più severa che non adottiamo).
- **Perché il terzo criterio conta qui.** Dal registro (§3.3) le quattro configurazioni OpenAI
  non danno mai Accuracy 4: un judge che comprime la scala può avere un QWK alto e restare
  spostato in media, quindi sottostimare l'Accuracy in tutte le celle. I tre criteri si
  riportano separati, così il lettore vede quale cade.
- **Se cade solo l'SMD** (QWK e degradazione passano): i numeri del corpus si riportano come
  **confronti fra celle** (operazione, encoding, shot) e non come livelli assoluti di
  Accuracy, perché un bias di scala quasi costante sposta tutte le celle nella stessa
  direzione ma lascia leggibile l'ordine. Lo si dice nel testo, accanto all'SMD misurato.
- **Se la configurazione scelta è adeguata:** labeling dei 42k con quella, e i numeri del
  corpus si riportano come misure validate, con l'accordo accanto.
- **Se non è adeguata** (proposta, decide l'autore col prof): il labeling dei 42k si fa lo
  stesso, ma i numeri del corpus si presentano come stime del judge con l'accordo misurato
  accanto, mai come verità; "il judge non raggiunge il tetto umano" si riporta come risultato.
- **Politica di fiducia per tier** (charter §4.5: automatico solo nei tier con accuratezza
  ≥ 95%): applicabile solo a tier con almeno 20 coppie analizzate; sotto, i tier sono
  descrittivi.

## 7. Famiglie di errore

- Per ogni famiglia: kappa di Cohen con IC bootstrap, **PABAK** accanto (paradosso della
  prevalenza, `docs/DIMENSIONAMENTO_CROWD.md`), prevalenza umana e del judge, P, R, F1, e il
  kappa del singolo umano sugli stessi bersagli leave-one-out.
- **Solo descrittiva**, senza claim di accordo, se nelle coppie analizzate ha meno di 10
  positivi umani, oppure se il judge la segnala in più del 95% o in meno del 5% delle coppie
  (una costante ha kappa vicino a 0 per costruzione).
- Le famiglie non entrano nella scelta della configurazione: decide solo l'Accuracy (§5).

## 8. Esito binario

- `OUTCOME_T = 3` (charter §2.1) per umani e judge, **congelata**: nessuna soglia scelta sui
  dati. La matrice 4×4 (`confusion_<judge>.csv`) va nei supplementari, così ogni altra soglia
  si legge da lì. Il registro (§3.3) aveva lasciato aperta la soglia per i punteggi macchina:
  questo piano la chiude a 3.

## 9. Analisi esplorative (etichettate così nel paper)

- Accordo per operazione, encoding e shot (marginali, senza test).
- Tier di confidenza del judge; baseline v2; sottotipi, grana e maschere del pennello;
  dispositivo (`vw`, `touch`); canale (`src`); durata delle sessioni.
- Nessuna è un test d'ipotesi: escono senza p-value, quindi senza correzioni per confronti
  multipli.

## 10. Sensibilità (tutte da `analisi_chiusura.py`)

| variante | cosa cambia rispetto alla primaria |
|---|---|
| `sens_controllo_stretto` | controllo di attenzione col criterio stretto (§3) |
| `sens_solo_con_controllo` | solo i rater arrivati al controllo (§3) |
| `sens_k_alternativo` | l'altra soglia di k (3 se la primaria usa 5, 5 se usa 3) (§4) |
| `sens_tempo` | fuori i rater col tempo mediano per coppia sotto i 60 secondi (§3) |
| `esplorativa_judge_v2` | le due run v2 al posto dei candidati v3 (§5) |

Se in una sensibilità la configurazione scelta cambia, o l'adeguatezza si ribalta, lo si dice
nel testo.

## 11. Cosa va nel paper

- **Tabella:** `paper/tables/agreement.tex` (`analisi_chiusura.py --paper`), con `% source:`,
  sha256 dell'export, chiusura, criterio del controllo e judge scelto nei commenti.
- **Figura:** `paper/figures/agreement.pdf`. Pannello (a): QWK di ogni configurazione con IC,
  tetto umano e soglia 0,70. Pannello (b): kappa per famiglia, judge scelto contro singolo
  umano sugli stessi bersagli; famiglie solo descrittive vuote.
- **Testo:** le regole di questo piano, la deviazione del §3 e quanto dichiarato al §0.

## 12. Il giorno della chiusura

**In un comando: `python chiudi.py`.** Scarica l'export (prende il token dal `.env`
e lo traduce in `PA_API_TOKEN`), lancia l'analisi primaria e le sensibilita', la
figura, le macro dei numeri del paper e l'audit delle fonti, poi stampa il verdetto
sui tre criteri e dice se parte il labeling dei 42k. `python chiudi.py --dry-run`
prova la catena su dati sintetici senza toccare `paper/`. I passi sotto restano
scritti perche' vanno capiti, non perche' vadano lanciati a mano.

1. 28 novembre, mattina: `python -m crowd_app.scarica_risultati` (vuole `PA_API_TOKEN`; il
   token sta in `.env` come `PYTHONANYWHERE_API_KEY`).
2. `python analisi_chiusura.py --crowd risultati_crowd/<cartella>/export.csv --paper`. Il
   collaudo con 300 ricampionamenti ha richiesto qualche minuto; con 2.000 conviene lanciarlo
   in background.

**Collaudo del 18 nov** (export sintetico nel formato di `/admin/export`, 40 rater, 96 coppie,
k = 5, 10 righe datate dopo la chiusura, un rater con NOACT_OTHER e uno disattento): la
chiusura esclude le righe tardive, il criterio largo tiene dentro il primo e butta fuori il
secondo, lo stretto li butta fuori entrambi, la regola su k sceglie k ≥ 5, tutte e sei le
varianti girano e la figura si genera. Sui dati veri, con `--quiet`: le 40 coppie giudicate
si agganciano a tutti e cinque i candidati, nessuna mancante; oggi l'analisi si ferma, come
deve, perché nessuna coppia ha 3 giudizi.
3. `python paper/figures/make_fig_agreement.py`.
3bis. `python numeri_paper.py --chiusura analisi/agreement/primaria`: scrive le macro di
   `paper/numbers.tex` (i numeri della crowd e dell'accordo) e la loro riga in
   `docs/NUMERI_DEL_PAPER.md`. Nel testo si scrivono le macro, non i numeri a mano, e i
   dati sintetici non entrano mai in `paper/`.
4. Se la configurazione scelta è adeguata (o se l'autore decide così al §6), labeling dei 42k:
   judge locale con `judge_v3_batch.ps1 -Include42k`; configurazione API solo con preventivo
   e ok sulla spesa.
5. Voce in `docs/DIARIO.md` e in `docs/REGISTRO_ESPERIMENTI.md`.

## 13. Decisioni chiuse il 18 novembre 2026

| # | decisione | esito | chi |
|---|---|---|---|
| 1 | data di chiusura | **27 nov 2026, 23:59 ora di Roma**, fissa, nessuna proroga (§2, rivista lo stesso giorno: §14) | autore |
| 2 | criterio del controllo nella primaria | largo; stretto come sensibilità, deviazione dichiarata (§3) | delegata a Claude |
| 3 | soglie di adeguatezza | tre criteri: QWK ≥ 0,70, degradazione ≤ 0,10, \|SMD\| ≤ 0,15; se cade solo l'SMD i numeri del corpus sono confronti fra celle (§6) | delegata a Claude |
| 4 | 42k se nessuna configurazione è adeguata | labeling lo stesso col judge locale (costo zero), numeri come stime col loro accordo accanto; "il judge non raggiunge il tetto umano" è un risultato | delegata a Claude |
| 5 | soglia dell'esito | `OUTCOME_T = 3`, congelata; matrice 4×4 nei supplementari (§8) | delegata a Claude |
| 6 | ordine di preferenza fra pari | judge locale, poi per costo crescente (§5) | delegata a Claude |

Motivo della delega: l'autore segue più progetti in parallelo e ha chiesto a Claude di chiudere
le decisioni 2-6 con l'occhio del revisore EuroVis. Sono tutte decise **prima** di qualunque
calcolo di accordo (§0) e tutte verificabili negli script, dove vivono come costanti.

## 14. Deviazioni dopo il congelamento

| data | cosa cambia | perché | i dati erano già stati visti? |
|---|---|---|---|
| 2026-11-18 | la chiusura passa da "25 nov con una proroga condizionata al 27" a **27 nov fissa** | scelta dell'autore poche ore dopo il congelamento: una data sola è più semplice da comunicare ai rater e da difendere di una regola condizionata, e il 27 è comunque il muro oltre il quale il labeling dei 42k non starebbe in piedi | no: nessun accordo judge-umani era stato calcolato (§0), e il cambiamento riguarda solo il calendario della raccolta |
| 2026-11-22 | i 42.550 del corpus si etichettano con una configurazione **locale** del judge **prima** della chiusura, e non dopo | il run costa zero in denaro (judge sul box, nessuna chiamata a pagamento) e 19 ore, che dopo il 27 novembre starebbero sul percorso critico. Non introduce una scelta nuova: il piano preferisce gia' il judge locale a parita' (decisione 6) e lo impone nel ramo in cui nessuna configurazione e' adeguata (decisione 4) | no, e non li vedra': nessun aggregato del corpus viene calcolato o letto prima che l'accordo sia chiuso |

**Le tre condizioni della pre-etichettatura del 22 novembre.** La regola dell'autore era
"mai labeling di massa prima della validazione", e il motivo non e' il costo: e' che una
configurazione gia' girata attira la scelta a se'. Le condizioni che la neutralizzano, scritte
prima che il run parta:

1. **Il pre-run non e' un argomento.** La configurazione resta scelta dalla regola del §5, il
   QWK piu' alto contro il consenso della crowd, con le parita' rotte come dice la decisione 6.
   Che un braccio sia gia' etichettato non entra nel confronto.
2. **Nessun aggregato prima dell'accordo.** Il run si lancia con `--no-annotate` e non si
   riassume: nessuna media, nessun tasso, nessuna tabella sui 42k finche' l'accordo non e'
   chiuso. I verdetti stanno su disco e si contano dopo.
3. **Se vince un'altra configurazione, il pre-run si butta.** Non si riporta, non si cita come
   sensibilita' e non si usa per "confermare" niente. Se vince quella pre-girata, il run si
   riusa com'e', con `fingerprint` e `commit` dalla riga di `docs/registro_run.csv`.

Le due configurazioni locali costano zero entrambe e 19 ore ciascuna: se il calendario lo
permette si pre-etichettano tutte e due, cosi' la condizione 3 scatta solo se vince una delle
quattro a pagamento.

**Quale delle due locali, e perche' lo decide il calendario e non i dati.** Si pre-etichetta
la **zero-shot**. Non e' una preferenza: il few-shot manda 16 immagini di esempio a ogni
chiamata e sul gold ha girato a **4,9 s per coppia** (432 coppie in 35 minuti), che sui 42.550
vuol dire circa **58 ore** e non sta prima del 27; la zero-shot gira a 1,6 s per coppia,
cioe' **18,9 ore**. Il comando e' `judge_v3_batch.ps1 -Include42k`, che per i due blocchi del
corpus non passa `--fewshot`. Se la configurazione scelta dall'accordo risultasse la
few-shot, vale la condizione 3: il pre-run si butta e si rietichetta con quella, dichiarando
il tempo che costa.

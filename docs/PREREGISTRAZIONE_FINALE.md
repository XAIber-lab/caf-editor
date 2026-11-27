# Preregistrazione degli ultimi esperimenti

Scritta il **26 novembre 2026, sera**, e **congelata col commit che la porta**. Vale per i
tre esperimenti che restano prima della submission del 2 dicembre. Si affianca a
`docs/PREREGISTRAZIONE_GATE.md` e a `docs/PIANO_ANALISI_CROWD.md`, che restano validi: nessuna
regola gia' fissata li' viene cambiata qui.

## 0. Cosa era gia' stato visto quando questa e' stata scritta

Dichiarazione necessaria, perche' questi esperimenti nascono dopo i risultati del 26 novembre.

**Gia' visto:** l'accordo judge-crowd e il suo fallimento su tutte e sei le configurazioni
(`docs/VALIDAZIONE_CROWD.md`); l'ablation sul prefisso di 4.154 coppie del corpus, con
l'effetto che cambia segno fra le celle (GENERATE +0,122, EDIT -0,341, EDIT/scatter -1,530);
il braccio Fix a passata unica su 1.050 coppie, con recupero -0,012 e DELETE -0,114; i 180
testi liberi della crowd.

**Mai calcolato:** qualunque cosa sul loop iterato, sul judge ancorato agli umani e sul
braccio selettivo. Nessuno dei tre e' mai stato eseguito in nessuna forma.

**Perche' E1 non e' un salvataggio post-hoc.** Il paper descrive il Fix come
*"runs the Fix loop of Section 4.5, one correction at a time"* (sez. 6.3) e dichiara la tesi
misurabile come *"iterations of this loop converge to the requested design"* (sez. 4.5). La
passata unica del 26 novembre era una semplificazione chiesta in corso d'opera. E1 esegue il
disegno che il paper gia' descriveva prima di qualunque risultato.

## 1. E1, il loop Fix iterato

**Materiale.** Le 216 coppie zero-shot del gold dell'ablation, 18 per cella su 12 celle.
Giro 0 = uscita del braccio Control, gia' generata e congelata
(`analisi/ablation/control_results.csv`).

**Procedura.** A ogni giro il judge valuta l'immagine corrente e produce Accuracy e famiglie.
Se Accuracy >= 3 l'item **esce** e non riceve altre correzioni. Altrimenti la mappa
deterministica famiglia-correzione (Tab. 2 del paper) seleziona **una sola** correzione, quella
della famiglia con la priorita' piu' alta nell'ordine fissato qui: NOACT, OVERGEN, UNREQ,
LAYOUT, COLOR, LGND, TEXT, QUALITY. Si genera la variante, si rigiudica, si passa al giro
successivo. **Massimo 3 giri.** Stesso judge, stessa configurazione, stesso seme e temperatura
0 di tutto il resto del progetto, e **senza few-shot**, perche' il corpus e' etichettato
`fewshot: null` e la comparabilita' lo impone.

**Ipotesi, scritte prima.**

- **H8 (primaria).** La differenza appaiata di Accuracy fra il giro di uscita e il giro 0 e'
  positiva: IC 95% normale sulle differenze per item, interamente sopra 0.
- **H9.** La curva per giro e' monotona non decrescente: la media di Accuracy al giro 1 non
  e' inferiore a quella al giro 0, e cosi' al 2 e al 3.
- **H10.** La quota di item che escono cresce fra il giro 1 e il giro 3.

**Letture dichiarate prima.** Se H8 cade, il loop non converge su questo materiale e il paper
lo scrive, come ha scritto il resto. Se H8 regge ma H9 no, il guadagno e' concentrato in un
giro e il loop non e' quello che lo produce. Se la curva sale e poi scende, si riporta il
punto di massimo e si dice che oltre quel punto il loop danneggia.

**Grana di lettura.** Primaria sul totale; per operazione come secondaria preregistrata; per
cella solo descrittiva, perche' 18 item per cella non reggono un intervallo.

**Costo dichiarato.** Al massimo 648 immagini a 0,0645 $, cioe' **circa 42 $**. Il giudizio
e' sul box e non costa. Se gli item escono presto, costa meno.

## 2. E2, il judge ancorato agli umani

**Materiale.** Le 41 coppie con consenso umano a k >= 5 della chiusura.

**Procedura.** Si costruiscono esemplari few-shot dal **consenso umano**, non dalle etichette
del judge: per ogni esemplare, l'immagine prima e dopo, la richiesta, l'Accuracy di consenso e
le famiglie di maggioranza. **Validazione incrociata a 5 pieghe**, seme 42, pieghe fissate
prima e salvate: gli esemplari di una piega di test vengono solo dalle altre quattro, 8
esemplari per volta, bilanciati sui livelli di Accuracy presenti. Si valuta sulla piega tenuta
fuori. Configurazioni: il judge locale e, se i crediti lo permettono, `gpt-5.6-terra`
zero-shot, che nel confronto di oggi aveva il QWK piu' alto.

**Ipotesi.**

- **H11 (primaria).** Il QWK del judge ancorato, aggregato sulle pieghe, e' superiore a quello
  della stessa configurazione senza ancoraggio, con IC 95% bootstrap appaiato sulle coppie che
  esclude 0.

**Letture dichiarate prima.** Se H11 regge, il paper riporta che l'allineamento col giudizio
umano si compra con esemplari umani, con il guadagno misurato, e la lettura resta
**esplorativa** perche' le pieghe vengono da 41 coppie. Se H11 cade, il negativo diventa piu'
forte: non e' questione di prompting. **I tre criteri di adeguatezza restano quelli del piano**
(QWK >= 0,70, degradazione <= 0,10, |SMD| <= 0,15) e non si abbassano qui per nessun motivo.

**Vincolo sulla circolarita'.** Nessun numero di E2 entra nella scelta della configurazione
che etichetta il corpus: quella e' gia' fissata dal piano ed e' `locale_zero`. E2 e' una
misura a se'.

## 3. E3, il CAF selettivo

**Regola di selezione, fissata ora e mai piu' toccata.** Dalla lettura per cella del prefisso
di 4.154 coppie del corpus: una cella riceve le clausole di Control **solo se** la differenza
appaiata CAF meno baseline su quella cella ha IC 95% interamente sopra 0. Con i numeri di oggi
questo accende le celle di GENERATE e spegne tutto EDIT. Le regole Fix seguono la stessa
regola per operazione, e **RAC-001 resta spenta su DELETE**, dove la mappa mostra -0,114 con il
meccanismo identificato.

**Materiale.** 360 coppie **mai usate**: fuori dalle 216 gold, fuori dal prefisso di 4.154 e
fuori dalle 1.050 del braccio Fix. 30 per cella, intercalate per cella con seme dichiarato,
cosi' che ogni prefisso resti un campione.

**Ipotesi.**

- **H12 (primaria).** La differenza appaiata fra il braccio selettivo e il baseline sulle
  stesse 360 coppie e' positiva, con IC 95% sopra 0.
- **H13.** Quella differenza e' superiore alla differenza del braccio uniforme misurata sul
  corpus, -0,089, confronto non appaiato e dichiarato come tale.

**Letture dichiarate prima.** Se H12 regge, il contributo 3 ha la sua verifica: la mappa non
e' una descrizione, e' una politica che si applica. Se cade, il paper riporta che neppure la
selezione per cella recupera, e la conclusione diventa che su questo materiale le clausole non
sono lo strumento giusto.

**Separazione dichiarata.** I dati che scelgono le regole e i dati che le testano sono
disgiunti, e la regola di selezione e' scritta sopra prima di generare qualunque immagine.

**Costo dichiarato.** 360 immagini, **circa 23 $**.
**Deviazione sul materiale, 27 novembre 2026, dichiarata appena scoperta.** Le 360 coppie mai
usate non esistono: il braccio ha coperto **tutte** le 21.100 coppie zero-shot del corpus. La
separazione fra i dati che scelgono le regole e quelli che le testano si ottiene dividendo il
campione a meta' con seme dichiarato, celle scelte su A e politica misurata su B. Resta la
separazione che questa sezione chiedeva, su 10.543 coppie di verifica invece di 360, e il
costo scende a zero. La prova prospettica sul regime three-shot, che la divisione non copre,
resta possibile a 9,7 $ e si dichiarerebbe come prova di trasferimento fra regimi, non come
H12. Esito in PROTOCOLLO sez. 22.


**Applicazione della regola ai numeri completi, 27 novembre 2026, prima di generare.** La
regola di sopra e' una regola, non una lista di celle: si applica alla stima migliore
disponibile, che dal 27 novembre e' il braccio intero (21.080 coppie appaiate, sez. 20.3) e
non il prefisso di 4.154. Le celle con IC 95% interamente sopra lo zero sono **cinque**:
GENERATE/line, GENERATE/pie, GENERATE/bar, EDIT/pie, EDIT/bar. Si spengono GENERATE/scatter,
EDIT/line, EDIT/scatter e tutte e quattro le celle di DELETE. **Deviazione dichiarata**: la
parentesi del 26 novembre prevedeva "accende GENERATE e spegne tutto EDIT", e sul braccio
intero EDIT/pie e EDIT/bar sono accese mentre GENERATE/scatter e' spenta. La regola non
cambia, cambia il suo esito con dieci volte piu' dati.

**Conseguenza sul disegno e sul costo.** Nelle celle spente il braccio selettivo *e'* la
richiesta nuda, quindi l'uscita e' quella archiviata del corpus e la differenza su quelle
celle e' zero per costruzione, non per misura: si dichiara e non si rigenera, perche'
rigenerarla misurerebbe la deriva del modello (+13,9 punti di esito in otto mesi, sez. 6) e
non la politica. Si generano solo le cinque celle accese, **150 coppie delle 360**, circa
**9,7 $** invece di 23. H12 resta il test primario sulle 360, con i 210 zeri dentro: e' la
lettura conservativa, perche' la politica deve vincere diluita.

**Le regole Fix nel braccio selettivo.** RAC-001 resta spenta su DELETE, come scritto sopra.
Il numero che lo giustifica e' ora diretto: -0,131 +/- 0,090 su **107 correzioni applicate**
(sez. 21.2), non piu' il -0,114 della passata unica.


### 3.1 La prova prospettica fra regimi, dichiarata il 27 novembre 2026 alle 11:30

Scritta **prima di generare**, dopo che la divisione a meta' campione ha dato il suo esito
(PROTOCOLLO sez. 22) e prima che esista una sola immagine di questa prova.

**Materiale.** Le **cinque celle accese** dalla politica, che sono GENERATE/bar,
GENERATE/line, GENERATE/pie, EDIT/bar, EDIT/pie, nel **regime three-shot**, mai toccato dal
braccio. Dal manifest di `corpus_manifest.py --method three` (seme 20261125, celle
intercalate e mescolate dentro la cella), si prendono le **prime 30 coppie per cella in
ordine di manifest**: 150 coppie. L'ordine e' fissato dal seme, quindi e' un campione
stratificato e non una scelta.

**Ipotesi.**

- **H14.** La differenza appaiata fra il braccio con le clausole e il baseline archiviato, su
  queste 150 coppie three-shot, e' positiva con IC 95% sopra lo zero.

**Letture dichiarate prima.** Se H14 regge, la politica derivata sullo zero-shot **trasferisce**
al three-shot, e il paper lo dice come prova di trasferimento fra regimi, **non** come H12, che
e' gia' deciso dalla divisione a meta' campione. Se cade, la politica e' specifica del regime
in cui e' stata derivata, e il paper lo scrive: una mappa per regime, non una mappa sola.

**Confondimento noto, dichiarato ora e non dopo.** Il baseline three-shot e' archiviato
(marzo 2026), il braccio con le clausole si genera oggi: una differenza positiva mescola
politica e **deriva del modello**, che il controllo del 20 novembre ha misurato in +13,9 punti
di esito su 36 coppie a richiesta nuda. Vale per tutti i confronti di questo progetto contro
l'archivio, la sez. 20 compresa, ed e' il terzo limite del paper. La correzione pulita e'
rigenerare oggi anche la richiesta nuda sulle stesse 150 coppie, altre 150 immagini e circa
9,7 $: se si fa, il confronto diventa appaiato nello stesso giorno e la deriva esce dal
conto. **H14 si legge con il confondimento dentro** fino a quel momento.

**Costo.** 150 immagini, **9,68 $**. Il giudizio e' sul box e non costa.

## 4. Salvataggi vietati, per tutti e tre

1. Non si cambia la metrica primaria dopo aver visto i numeri.
2. Non si aggiungono giri, celle o coppie per spostare un intervallo.
3. Non si sceglie la grana di lettura dopo il risultato: il totale e' primario, l'operazione e'
   secondaria, la cella e' descrittiva.
4. Non si esclude una cella o un item perche' il risultato non piace. Le esclusioni sono solo
   quelle tecniche gia' in uso, cioe' errori del judge e item senza le tre misure, e si
   contano nel report.
5. Non si abbassano le soglie di adeguatezza del judge.
6. Un esperimento che fallisce si riporta. Non sparisce dal paper.

## 5. Come si rifanno

I comandi esatti entrano qui sotto quando gli script sono scritti, prima di lanciarli, insieme
al seme e al commit che li ha prodotti.

### 5.1 E1, il loop Fix iterato

Scritto il **27 novembre 2026**, nel commit che porta questo paragrafo, prima di qualunque
immagine generata. Lo script della preparazione non chiama l'API: legge il giudizio del giro
precedente, scrive prompt e manifest del giro e stampa il preventivo.

    python ablation_fix_loop.py --prepara 1
    python ablation_run.py --arm fix --manifest analisi/e1_fix_loop/giro1/fix_manifest.csv         --out analisi/e1_fix_loop/giro1 --input-col input_path --workers 12 --budget 11
    python evaluate_outputs.py --gold analisi/e1_fix_loop/giro1/fix_manifest.csv         --prompt-version v3 --backend vllm --host http://192.168.33.21:8000 --model judge         --out-dir analisi/e1_fix_loop/giro1/eval --no-annotate --resume --workers 2
    python ablation_fix_loop.py --stato

Gli stessi tre comandi con `2` e poi `3` al posto di `1`. Il giudizio e' sul box, senza
few-shot, temperatura 0, seme 42, template `f7f7b5fcc48e`, la configurazione di tutto il
resto del progetto.

**Due scelte di attuazione, dichiarate prima di lanciare.** (1) Dentro la famiglia scelta, la
correzione e' la **prima** della mappa di `caf_engine.fix` per quella famiglia: la mappa e'
deterministica e l'ordine delle sue voci e' quello del codice, non una scelta fatta sui dati.
(2) La normalizzazione della tela (**VVC-001**, locale, gratuita, idempotente) si applica
quando la tela non torna e **non consuma il giro**, perche' non e' una correzione semantica.
E' la stessa scelta del braccio Fix a passata unica (PROTOCOLLO sez. 17), e tenerla uguale e'
quello che rende confrontabili la passata unica e il loop.

**Stato del giro 1, misurato prima di spendere.** Dei 216 item del gold, **53 escono subito**
perche' il giro 0 li ha giudicati sopra la soglia, **8** non ricevono nessuna proposta dalla
mappa, **155** entrano nel giro 1. Famiglia scelta: LAYOUT 61, OVERGEN 45, COLOR 22, NOACT 15,
UNREQ 7, LGND 5. Preventivo del giro 1: **155 x 0,0645 $ = 10,00 $**; i giri successivi
costano meno, perche' gli item che escono non tornano.

### 5.2 Il braccio CAF sul corpus, giudicato per intero

Non e' un esperimento nuovo ma la lettura del braccio finito, e sostituisce i conti a mano del
26 novembre. Ogni numero della tabella del paper esce da qui:

    python analisi_corpus_caf.py

Scrive `analisi/ablation_corpus/risultati_caf.csv` (una riga per coppia appaiata),
`per_cella.csv` e `tabella_caf.tex`. Lo split-half della legge (a) usa il seme 42 e 200
ripetizioni.

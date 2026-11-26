# Runbook: il braccio CAF sul corpus

Scritto il 25 nov 2026 per la sera dello stesso giorno. Si lancia da `.`.
Disegno e razionale: `docs/PROTOCOLLO_ABLATION_CAF.md` sezione 12. Quadro generale e modifiche
al paper: `docs/PIANO_PROF_25NOV.md`.

Quello che segue e' gia' pronto e verificato a secco. **Niente e' stato speso.** Serve solo
lanciare, nell'ordine.

## 0. Prima di toccare qualcosa

- `.env` con `OPENAI_API_KEY` nella radice del progetto. Senza, lo script si ferma e lo dice.
- Crediti: 4.955 $ residui. Il braccio costa **1.361 $**, il loop Fix circa 1.263 $.
- Il box serve solo per giudicare, **dopo**. La generazione non lo tocca.

## 1. Il materiale, se manca (gratis, due minuti)

`corpus_manifest.csv` e' fuori da git perche' pesa 18 MB e si rigenera. Se non c'e':

    python corpus_manifest.py --method zero

Atteso, parola per parola: `totale: 21100 coppie, 12 celle, per cella da 1758 a 1759
(ratio 1.00)`, `BEFORE non trovati su questo disco: 0`, e il prefisso a `[10]` per cella.
Se il numero di coppie non e' 21.100, **fermati**: il manifest non e' quello del charter.

I prompt del braccio stanno in `analisi/ablation_corpus/exec_prompts.csv` (46 MB, fuori da
git). Se mancano:

    python ablation_caf.py --arm exec --manifest corpus_manifest.csv --method zero --out analisi/ablation_corpus

Atteso: `item (zero): 21100`, 11 clausole su 11 righe a `21100/21100`, CNA-001 assente,
preventivo `1360.95 $`.

## 2. Primo lotto, per leggere il ritmo (3,10 $)

    python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero --out analisi/ablation_corpus --workers 12 --budget 1400 --limit 48

48 immagini, quattro per cella. **La riga che conta e' l'ultima**, quella con `immagini al
minuto`. Le immagini restano nel braccio: non sono una prova buttata.

**Misurato il 25 nov alle 23:03**, a 12 paralleli, sulle prime 40 immagini: latenza mediana
**15,8 s** per immagine, **zero errori**, ritmo osservato 50,8 al minuto sulla finestra e
**44,2 al minuto** in regime (12 worker diviso la latenza media). A questo ritmo il braccio da
21.100 immagini vale **circa 8 ore**, e le 40.680 fra braccio e loop Fix valgono 15,4 ore.
Con zero errori a 12 worker c'e' margine per salire, ma per una run che gira di notte la
stabilita' conta piu' della velocita': 8 ore stanno nella notte.

Lettura del ritmo, su 40.680 immagini fra braccio e loop Fix:

| immagini al minuto | quanto dura | cosa farne |
|---|---|---|
| 40 o piu' | 17 h | si lancia tutto, chiude il 26 |
| 20 | 34 h | si lancia tutto, chiude il 27 |
| 12 | 56 h | si lancia tutto, chiude il 28, margine stretto |
| sotto 12 | oltre 56 h | si lancia lo stesso con `--stop-at`, si riporta il prefisso |

Se il ritmo e' basso, prima di rassegnarsi conviene provare `--workers 20`: il limite potrebbe
essere il parallelismo e non l'API. Se invece compaiono errori di rate limit, si scende a 8.

## 3. La run vera

    python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero --out analisi/ablation_corpus --workers 12 --budget 1400 --stop-at "2026-12-01 09:00"

Riprende da dove il lotto da 48 si e' fermato: un item con il PNG gia' scritto viene saltato.

Tre condizioni la fermano, tutte fissate prima e scritte nel registro: il tetto di spesa, l'ora
e il tasso di errore sopra il 10%. Quando si ferma scrive `FERMATA:` e il motivo. **Si riparte
con lo stesso comando**, sempre, anche dopo una caduta di rete.

Mentre gira, da un'altra finestra:

    python -c "import csv; r=list(csv.DictReader(open('analisi/ablation_corpus/exec_results.csv',encoding='utf-8'))); print(len(r),'righe,',sum(1 for x in r if x['error']),'errori')"

## 4. Il giorno dopo: giudizio

Il braccio si fa giudicare senza toccare il judge, passandogli un manifest nella forma che
gia' legge:

    python ablation_manifest.py --arm exec --manifest corpus_manifest.csv --dir analisi/ablation_corpus
    python preflight_42k.py
    python evaluate_outputs.py --gold analisi/ablation_corpus/manifest_exec.csv --prompt-version v3 --backend vllm --out-dir analisi/ablation_corpus/eval_exec --no-annotate --resume

Il box vuole la VPN su e l'attivita' "AiAM judge" avviata. `preflight_42k.py` deve dare 5
controlli su 5 prima di lanciare: se il judge non risponde, il batch non parte e lo dice.
A 1,6 s per coppia il braccio da 21.100 vale circa 9,5 ore.

**Niente `--fewshot`.** Il corpus e' stato etichettato con `fewshot: null`, temperatura 0,
seme 42, template `f7f7b5fcc48e`. Il braccio va giudicato con la stessa configurazione, o i
due pannelli della heatmap non si sottraggono. `baseline_corpus.py` confronta le due
configurazioni e lo dice (PROTOCOLLO sez. 15).

Il giudice del routing e' quello locale sul box. La configurazione validata arriva con la
chiusura della crowd del 27 nov, e i risultati finali si rigiudicano con quella: rigiudicare
non costa niente.

## 5. Quello che non e' ancora costruito

**Il report baseline del braccio: fatto il 26 nov.** `baseline_corpus.py` ritaglia i verdetti
del corpus sulle coppie del braccio e scrive
`analisi/ablation_corpus/eval_baseline/eval_report.csv`, 21.099 righe su 21.100. Gira in un
minuto, non chiama niente:

    python baseline_corpus.py

Il pannello e i suoi controlli stanno in PROTOCOLLO sez. 15.

**Il loop Fix.** Esiste sul gold, non ancora sul corpus. Vuole il routing dal giudice, quindi
parte dopo la sezione 4.

**La figura.** `paper/figures/make_fig_ablation_heatmap.py` non esiste: due pannelli piu' la
differenza, stessa forma della Fig. 1 dello studio preliminare.

## 6. Se qualcosa va storto

| sintomo | cosa fare |
|---|---|
| `manca OPENAI_API_KEY in .env` | metti la chiave, rilancia lo stesso comando |
| la run si ferma con `FERMATA: errori al ...%` | guarda la colonna `error` del CSV: se sono rate limit, scendi a `--workers 6` e rilancia |
| rete o corrente saltano | rilancia lo stesso comando, il resume tiene quello che c'e' |
| il ritmo crolla a meta' run | e' l'API, non il codice: abbassa i worker e lascia andare, il prefisso resta bilanciato |
| vuoi fermarti a mano | Ctrl+C; i PNG gia' scritti restano e il CSV ha una riga per ognuno |

## 7. Il resto della serata, fuori da questa catena

- Crowd: chiude il **27 nov alle 23:59**. Stamattina 29 entrati, 13 finiti, 163 risposte su
  480, zero coppie con cinque giudizi.
- Studio utente: **chiuso il 25 nov con tre partecipanti**, accuratezza accettata maggiore o
  uguale nel braccio CAF in 3 su 3. Un quarto resta possibile, non necessario.

## 8. Il portatile non deve addormentarsi

La run muore se Windows sospende. Prima di lasciarla sola, da un prompt amministratore:

    powercfg /change standby-timeout-ac 0
    powercfg /change hibernate-timeout-ac 0

Lo schermo puo' spegnersi, il sistema no. Se si addormenta lo stesso, non si perde niente:
i PNG gia' scritti restano e il comando riparte da li'.
- `sync_caf_framework.py --write` si rifa quando nasce il primo dato del braccio, non adesso.

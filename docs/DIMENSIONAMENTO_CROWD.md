# Dimensionamento dell'esperimento dei rater

**Progetto AiAM** · Matteo Filosa · 28 settembre 2026

> **Numeri di lancio superati da `DECISIONE_CROWD.md`** (6-8 ottobre): 60 utenti, 12 coppie a testa (blocco completo encoding × operazione), 5 giudizi per coppia, pool di 144 coppie. Questo documento resta il ragionamento di partenza (prevalenze, kappa, modello di abbandono); dove parla di blocco base da 8 e di 3 giudizi per coppia vale la decisione.

Quante coppie far giudicare, da quante persone, per quanto tempo. Tutti i numeri sono rigenerabili con `python crowd_sizing.py`: le prevalenze vengono dai dati che abbiamo già, la precisione su kappa da una simulazione, il carico da un modello di abbandono con due parametri che la dry run deve misurare.

## In sintesi

- Il numero di coppie NON lo decide il gold set: lo decide la famiglia di errore più rara. Con la prevalenza di pianificazione di **LGND** (6%) servono **330 coppie** per avere 20 casi positivi, **495** per averne 30.
- Sotto i **3 giudizi per coppia** non esiste né una maggioranza né un tetto umano con cui confrontare il judge: 3 è un pavimento, non un obiettivo negoziabile.
- Il prodotto coppie × giudizi è il costo: è la sola leva vera. Meglio **poche coppie giudicate bene** che molte giudicate una volta sola: con un giudizio per coppia non si misura niente.
- Conseguenza operativa già implementata: lo strumento lavora su un **pool attivo** (`crowd_app/config.py`, `POOL_SIZE`). Senza, 40 rater da 8 coppie danno 320 giudizi sparsi su 432 coppie, cioè 0,7 giudizi per coppia e **zero** coppie utilizzabili.
- Il pool si allarga a raccolta in corso senza buttare via nulla: conviene partire stretti e allargare se il reclutamento va bene.

## 1. Cosa deve reggere il numero

Tre obiettivi, tre vincoli diversi.

| Obiettivo | Statistica | Cosa lo vincola |
|---|---|---|
| Il judge concorda con gli umani, famiglia per famiglia | kappa di Cohen per famiglia | numero di casi POSITIVI della famiglia |
| Il judge concorda quanto concordano gli umani fra loro | tetto umano (uno contro il consenso degli altri) | giudizi per coppia (serve k >= 3) |
| Il judge ordina bene la qualità | QWK su Accuracy 1-4 | numero di coppie |

## 2. Prevalenza delle famiglie: le tre fonti che abbiamo

| Famiglia | Emilio (umano, 33 item) | judge three-shot (432 coppie) | judge zero-shot (432 coppie) | pianificazione | coppie per 20 positivi | se la prevalenza fosse la metà |
|---|---|---|---|---|---|---|
| LGND | 6.1% | 37% | 34% | **6.1%** | 330 | 660 |
| QUALITY | 9.1% | 26% | 0.7% | **9.1%** | 220 | 440 |
| OVERGEN | 12% | 29% | 26% | **12%** | 165 | 330 |
| NOACT | 15% | 0.5% | 5.3% | **15%** | 132 | 264 |
| TEXT | 15% | 56% | 36% | **15%** | 132 | 264 |
| UNREQ | 42% | 44% | 30% | **42%** | 48 | 95 |
| COLOR | 42% | 41% | 28% | **42%** | 48 | 95 |
| LAYOUT | 76% | 41% | 47% | **76%** | 27 | 53 |

Le tre fonti non concordano, e la cosa è informativa: il judge three-shot vede QUALITY nel 26% delle coppie e il judge zero-shot nello 0,7%; su NOACT succede il contrario. Sono etichette di macchina non validate: è esattamente il buco che questo esperimento chiude.

Per questo pianifichiamo sulla **codifica umana**, non sul judge: usare le etichette che l'esperimento deve validare per dimensionare l'esperimento stesso è circolare, e comunque le due configurazioni si contraddicono (LGND al 34-37% contro il 6% umano).

Avvertenza sulla fonte scelta: i 33 item di Emilio vengono dal precedente esperimento su Gemini 2.0 Flash, un modello più debole, e 33 item sono pochi (l'IC 95% su una prevalenza del 6% con n=33 va grosso modo dall'1% al 20%). Le prevalenze vere su gpt-image-1.5 sono plausibilmente più basse: l'ultima colonna della tabella dice quanto costerebbe se fossero la metà. La conclusione qualitativa non cambia, è LGND a comandare in ogni scenario.

## 3. Quante coppie: comanda la famiglia più rara

Casi positivi attesi per famiglia (ok = almeno 30, limite = almeno 20, no = sotto).

| Famiglia | prevalenza | N=144 | N=216 | N=288 | N=432 |
|---|---|---|---|---|---|
| LGND | 6.1% | 9 (no) | 13 (no) | 17 (no) | 26 (limite) |
| QUALITY | 9.1% | 13 (no) | 20 (limite) | 26 (limite) | 39 (ok) |
| OVERGEN | 12% | 17 (no) | 26 (limite) | 35 (ok) | 52 (ok) |
| NOACT | 15% | 22 (limite) | 33 (ok) | 44 (ok) | 65 (ok) |
| TEXT | 15% | 22 (limite) | 33 (ok) | 44 (ok) | 65 (ok) |
| UNREQ | 42% | 61 (ok) | 92 (ok) | 122 (ok) | 183 (ok) |
| COLOR | 42% | 61 (ok) | 92 (ok) | 122 (ok) | 183 (ok) |
| LAYOUT | 76% | 109 (ok) | 164 (ok) | 218 (ok) | 327 (ok) |

Semiampiezza dell'IC 95% su kappa, simulazione Monte Carlo con 8000 ripetizioni, judge con sensibilità e specificità 85% (soglia dichiarata: ±0.15).

| Famiglia | kappa atteso | N=144 | N=216 | N=288 | N=432 |
|---|---|---|---|---|---|
| LGND | 0.35 | ±0.20 | ±0.16 | ±0.14 | ±0.11 |
| QUALITY | 0.44 | ±0.19 | ±0.16 | ±0.13 | ±0.11 |
| OVERGEN | 0.50 | ±0.18 | ±0.15 | ±0.12 | ±0.10 |
| NOACT | 0.55 | ±0.16 | ±0.14 | ±0.12 | ±0.10 |
| TEXT | 0.55 | ±0.16 | ±0.14 | ±0.12 | ±0.09 |
| UNREQ | 0.70 | ±0.12 | ±0.10 | ±0.08 | ±0.07 |
| COLOR | 0.70 | ±0.12 | ±0.10 | ±0.08 | ±0.07 |
| LAYOUT | 0.63 | ±0.14 | ±0.11 | ±0.10 | ±0.08 |

Per Accuracy 1-4, con QWK atteso 0,70, la semiampiezza dell'IC 95% è ±0.08 a N=144, ±0.07 a N=216, ±0.06 a N=288, ±0.05 a N=432: l'ordinale è la parte facile, la satura anche un campione piccolo.

## 4. Quanti giudizi per coppia

Probabilità che il consenso colga la risposta giusta, se il singolo rater la coglie con probabilità 80%.

| giudizi per coppia | consenso corretto | maggioranza senza parità | tetto umano calcolabile |
|---|---|---|---|
| 1 | 80.0% | sì | no |
| 2 | 80.0% | no (parità possibile) | no |
| 3 | 89.6% | sì | sì |
| 4 | 89.6% | no (parità possibile) | sì |
| 5 | 94.2% | sì | sì |

Il salto vero è da 2 a 3; da 3 a 5 si guadagna poco e si paga il 67% in più. **3 giudizi per coppia**, con i giudizi in eccesso che restano utili (l'assegnazione breadth-first non si ferma al target).

## 5. Quanto dura una sessione

Il vincolo è il satisficing (Krosnick 1991): chi è stanco non abbandona, risponde peggio. Il modello di abbandono ha due parametri da misurare nella dry run: chi consente ma non arriva alla prima coppia (10% ipotizzato) e chi passa alla coppia successiva (98% ipotizzato); i blocchi opzionali da 5 coppie vengono accettati nel 35% dei casi.

| coppie nel blocco base | durata annunciata (1,5-2,5 min/coppia) | giudizi attesi (solo base) | giudizi attesi (con blocchi opzionali) |
|---|---|---|---|
| 6 | 12-18 min | 5.0 | 6.8 |
| 8 | 15-23 min | 6.6 | 8.3 |
| 10 | 18-28 min | 8.1 | 9.7 |
| 12 | 21-33 min | 9.5 | 11.1 |
| 16 | 27-43 min | 12.2 | 13.6 |

Con sottotipi e grana una coppia costa più di prima: la stima è 2 minuti, la dry run la sostituisce col mediano vero (`/admin/status` lo riporta). Blocco base impostato a **8 coppie** più un controllo di attenzione: 9 schermate, circa 21 minuti annunciati (il controllo non dà giudizi ma costa lo stesso tempo).

## 6. Il tradeoff: quanti rater servono

Blocco base di 8 coppie, 2 minuti per coppia, blocchi opzionali inclusi. Rater = persone reclutate, non sessioni complete: chi abbandona a metà lascia comunque le coppie già fatte.

| scenario | coppie | giudizi/coppia | giudizi totali | rater (blocco da 8) | ore-persona |
|---|---|---|---|---|---|
| A · gold intero | 432 | 3 | 1296 | 157 | 51 h |
| B · 12 per cella | 288 | 3 | 864 | 105 | 34 h |
| C · 9 per cella | 216 | 3 | 648 | 79 | 26 h |
| D · 6 per cella | 144 | 3 | 432 | 53 | 17 h |
| C con 2 giudizi | 216 | 2 | 432 | 53 | 17 h |
| C con 5 giudizi | 216 | 5 | 1080 | 131 | 43 h |

## 7. La tabella inversa: cosa ottieni con i rater che riesci a trovare

A 3 giudizi per coppia, blocco base di 8 coppie.

| rater reclutati (blocco da 8) | giudizi attesi | coppie coperte a 3 giudizi | coppie per cella | famiglie con >= 20 positivi |
|---|---|---|---|---|
| 10 | 83 | 27 | 1.1 | 1/8 |
| 20 | 166 | 55 | 2.3 | 3/8 |
| 30 | 249 | 82 | 3.4 | 3/8 |
| 40 | 331 | 110 | 4.6 | 3/8 |
| 60 | 497 | 165 | 6.9 | 6/8 |
| 80 | 663 | 220 | 9.2 | 7/8 |
| 120 | 994 | 331 | 13.8 | 8/8 |
| 160 | 1326 | 432 | 18.0 | 8/8 |
| 200 | 1657 | 432 | 18.0 | 8/8 |

Lettura: **con 40 rater** si coprono a 3 giudizi circa 110 coppie, 4-5 per cella. Bastano per l'accordo complessivo judge-umani, per il QWK sull'Accuracy e per un kappa sulle famiglie frequenti (LAYOUT, COLOR, UNREQ); non bastano per LGND, QUALITY e OVERGEN, che vanno riportate in forma descrittiva. Il salto di qualità sta fra 60 e 120 rater: è lì che le famiglie coperte passano da 3 a 8.

## 8. Raccomandazione: partire stretti e allargare

Il pool attivo si allarga a raccolta in corso senza invalidare un solo giudizio, quindi la scelta non è irreversibile. Piano in tre gradini, ognuno un risultato difendibile in sé:

| Gradino | pool | giudizi | rater | cosa si può dire |
|---|---|---|---|---|
| 1 · minimo sindacale | 144 (6/cella) | 432 | ~55 | accordo complessivo, QWK sull'Accuracy, tetto umano, kappa sulle famiglie frequenti |
| 2 · obiettivo | 216 (9/cella) | 648 | ~80 | come sopra con IC più stretti, e NOACT e TEXT sopra soglia |
| 3 · pieno | 432 (18/cella) | 1296 | ~160 | kappa su tutte e 8 le famiglie, LGND compresa (al limite: 26 positivi attesi) |

**Se l'obiettivo è il kappa per famiglia su tutte e otto**, il numero non è negoziabile: servono almeno 330 coppie, cioè il gold quasi intero, cioè circa 160 rater. Se i rater saranno 40-60, meglio decidere adesso di fermarsi a 144 coppie con 3 giudizi ciascuna che spalmarne 432 con un giudizio solo: un giudizio per coppia non è una misura, e il pool attivo serve proprio a rendere questa scelta esplicita invece che subirla.

Tre cose da dichiarare nel paper in ogni caso:

1. il **tetto umano** accanto a ogni kappa del judge (un rater contro il consenso degli altri due): è il confronto che regge una review anche con N contenuto, perché normalizza rispetto a quanto il compito è intrinsecamente ambiguo;
2. per LAYOUT, che la codifica umana dà al 76%, il **paradosso della prevalenza**: con marginali sbilanciati kappa crolla anche quando l'accordo grezzo è alto, quindi accanto va riportato PABAK o l'accordo per sottotipo;
3. che un IC stretto su un kappa vicino a zero (le famiglie rarissime) **non è precisione**, è una stima degenere: le due tabelle della §3 vanno lette insieme, mai la seconda da sola.

Opzione da valutare dopo la dry run: **arricchire** il pool con le coppie che il judge segnala nelle famiglie rare, ripesando poi le stime. Attenzione però: il judge segnala LGND nel 34-37% delle coppie contro un 6% umano, quindi l'arricchimento rischia di non alzare i positivi veri. Da decidere sui dati della dry run, non prima.

## 9. Cosa deve misurare la dry run

| Parametro | Valore ipotizzato | Come si misura |
|---|---|---|
| minuti per coppia | 2,0 | mediano di `seconds` in `/admin/export` |
| abbandono prima della prima coppia | 10% | rater senza risposte in `/admin/raters` |
| abbandono per coppia | 98% | curva delle risposte per posizione (`seq` nell'export) |
| accettazione dei blocchi opzionali | 35% | `blocks` in `/admin/raters` |
| fatica | - | tempo e quota di 'tutto No' per posizione (`seq`) |
| attenzione | - | `check_passed` sulle coppie con AFTER = BEFORE |

Con quei quattro numeri veri, `python crowd_sizing.py --write` riscrive questo documento e le tabelle diventano una previsione invece che una stima.

## Come rigenerare

```bash
python crowd_sizing.py --write
```

Fonti dei dati: `fewshot_pack/errors_matrix.csv` (codifica manuale di Emilio), `gold_eval/eval_report.csv` e `gold_eval_nofewshot/eval_report.csv` (run congelate del judge). Parametri e soglie in testa allo script.

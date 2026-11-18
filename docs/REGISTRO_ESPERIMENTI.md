# Registro degli esperimenti: dove sta ogni numero

Scritto il 16 novembre 2026. Serve a una cosa sola: quando si scrive il paper, ogni
numero deve avere il suo file, e ogni file deve dire da quale run viene e quanto è
costata. Niente numeri a memoria.

## 1. La regola

**Ogni run lascia una riga in `docs/registro_run.csv`**, e la lascia da sola:
`evaluate_outputs.py`, `tenuta_judge.py` e `probe_costi_api.py` chiamano `registro.append`
a fine run. La riga porta quando, blocco del piano, script, backend, modello, shot,
versione del prompt, numero di item, chiamate, token (totali, in cache, in uscita), costo
in dollari, secondi, **cartella di uscita**, fingerprint del template del judge e **commit
git**. Quindi da una riga si risale al codice esatto che l'ha prodotta.

```
python registro.py              # il registro
python registro.py --totali     # spesa per blocco e totale
```

Le **metriche di merito non stanno nel registro**: stanno nei CSV delle analisi. Il
registro dice dove guardare. Le prime nove righe sono state inserite a mano dai log delle
run precedenti al registro stesso, e lo dicono nella colonna `note`.

## 2. Mappa: claim del paper → file

| cosa si vuole affermare | da dove viene | con quale script |
|---|---|---|
| dimensionamento della crowd (40 utenti, 96 coppie, k = 5) | `docs/DECISIONE_CROWD.md`, `docs/DIMENSIONAMENTO_CROWD.md` | `crowd_sizing.py --decision`, `crowd_sim_reclutamento.py` |
| accordo judge contro umani (QWK, alfa, tetto umano) | `analisi/agreement/*.csv`, `table_agreement.tex` | `analisi_agreement.py --crowd ... --judge nome=...` |
| quanto la scelta del giudice cambia il verdetto | `confronto_giudici/per_giudice.csv`, `coppie.csv`, `summary.json` | `confronto_giudici.py` |
| affidabilità del giudice (autoconsistenza, ordine, riformulazione) | `tenuta_judge/summary.json`, `verdetti.csv` | `tenuta_judge.py --mode all` |
| verdetti per coppia di ogni configurazione | `gold_eval_v3_*/eval_report.csv` + `json/` | `evaluate_outputs.py --gold` |
| costo per coppia e per configurazione | `docs/costi_api.csv` | `probe_costi_api.py --image --write` |
| spesa totale e per blocco | `docs/registro_run.csv` | `registro.py --totali` |
| audit delle regole CAF | `docs/AUDIT_CAF.md` | lettura del codice + `audit_avoid.py` |
| Avoid non ablabile sul corpus | `docs/AUDIT_CAF.md` §6 | `audit_avoid.py` |
| disegno dell'ablation e suo costo | `docs/PROTOCOLLO_ABLATION_CAF.md` | — |
| tassonomia (29 sottotipi, 8 famiglie) | `crowd_app/taxonomy.py`, `docs/TASSONOMIA_ERRORI.docx` | `crowd_app.smoke_test` (blocca se divergono) |
| provenienza dei rater per canale | `raters.csv`, `export.csv`, colonna `src` | `crowd_app.scarica_risultati` |

## 3. Quello che è già misurato

### 3.1 Costi (misurati, `docs/costi_api.csv`)

Un giudizio v3 è un prompt di 9.226 caratteri più 2 immagini 1280x960 (1.200 patch
l'una): 5.151 token di input zero-shot, 30.087 few-shot con i 16 esempi. Per coppia, in
regime reale di run: **0,0019 $ con gpt-5.6-luna zero-shot**, 0,0065 few-shot,
**0,017 con gpt-5.6-terra zero-shot**, 0,067 few-shot. Una rigenerazione
`gpt-image-1.5` quality medium 1536x1024: **0,0645 $**.

### 3.2 Il prompt caching non si applica: correzione del 16 novembre

Il 14 novembre avevo misurato che la stessa chiamata ripetuta prendeva la cache e costava
un quarto, e il piano era costruito su quel numero. **Su una run vera la cache non entra
mai**: 432 coppie con luna zero-shot e 432 con luna few-shot, **0% di input in cache**
entrambe. Due ragioni distinte:

- **Zero-shot**: il caching lavora sul *prefisso*. Nel template del judge v3 le parti che
  cambiano per coppia (operazione, richiesta, regole) stanno **in testa** e il blocco
  invariante (tassonomia, grane, ancore di Accuracy, schema JSON, circa 4.000 token) sta
  dopo. Quindi non c'è prefisso comune. Il 14 novembre la cache entrava perché ripetevo la
  **stessa** coppia.
- **Few-shot**: i 16 esempi sono in testa ai messaggi proprio per questo, e la cache non
  entra comunque. Le immagini non vanno in cache.

Conseguenze sui preventivi, da tenere:

| | con cache (sbagliato) | misurato |
|---|---|---|
| gold 432, luna zero-shot | 0,68 $ | **0,84 $** |
| gold 432, luna few-shot | 0,51 $ | **2,79 $** |
| corpus 42.550, terra zero-shot | 590 $ | **circa 730 $** |
| corpus 42.550, terra few-shot | 650 $ | **circa 2.800 $** |

**Decisione: non si riordina il prompt adesso.** Spostare il blocco invariante in testa
renderebbe cacheabili circa 4.000 token per chiamata (circa 300 $ risparmiati sui 42.550
con terra), ma cambierebbe il prompt, cioè cambierebbe il judge, e due configurazioni
della griglia sono già girate con quello attuale. L'opzione resta aperta e costa poco:
rivalidare un judge riordinato richiede le **96 coppie** etichettate dalla crowd, non le
432, cioè circa 1,65 $ con terra. Si decide dopo l'agreement, se vince una configurazione
OpenAI e se si etichettano i 42.550 con l'API invece che sul box.

### 3.3 Quanto pesa la scelta del giudice: griglia P0 chiusa (`confronto_giudici/`)

Cinque configurazioni sulle stesse **432 coppie** del gold, prompt v3, effort low:

| configurazione | Accuracy media | quota esito positivo (≥ 3) | quota `executed` |
|---|---|---|---|
| box locale (Qwen3-VL-30B), zero-shot | 1,743 | **19,2%** | 0,725 |
| gpt-5.6-luna zero-shot | 1,588 | 2,3% | 0,711 |
| gpt-5.6-luna few-shot | 1,583 | 1,9% | 0,697 |
| gpt-5.6-terra zero-shot | 1,623 | 1,2% | 0,810 |
| gpt-5.6-terra few-shot | 1,625 | **0,7%** | 0,829 |

QWK su Accuracy fra configurazioni (`confronto_giudici/coppie.csv`):

| | luna_zero | luna_few | terra_zero | terra_few |
|---|---|---|---|---|
| **box_zero** | 0,239 | 0,218 | **0,134** | 0,150 |
| **luna_zero** | | 0,601 | 0,421 | 0,510 |
| **luna_few** | | | 0,558 | 0,616 |
| **terra_zero** | | | | 0,584 |

Alfa di Krippendorff fra le cinque: **0,402** su Accuracy ordinale, **0,049** sull'esito
binario.

Tre cose da portare nel paper, e una da tenere d'occhio:

1. **La frattura non è fra modelli di frontiera, è fra il giudice locale e la famiglia
   OpenAI.** Le quattro configurazioni OpenAI si somigliano fra loro (QWK 0,42-0,62) e
   divergono tutte dal box (0,13-0,24). Con un solo giudice non si saprebbe di stare su un
   lato di questa frattura.
2. **Sul `executed` concordano, sulla qualità no** (0,70-0,83 di esecuzione per tutti).
   Cioè: tutti vedono che la modifica è avvenuta, nessuno è d'accordo su come.
3. **Tutti sono severi, i modelli OpenAI molto più del box**: Accuracy media 1,58-1,74 su
   4, e la quota di esito positivo scende allo **0,7%** per terra few-shot contro il 19,2%
   del box. Per confronto, l'human-eval di Gemini dava 2,70-2,76 su un corpus diverso.
4. **Rischio da affrontare adesso, non il 25 novembre**: un giudice che dice "fallito" al
   99% delle coppie non porta informazione, e il QWK contro gli umani sarà vicino a zero
   qualunque sia l'ordinamento, perché la varianza non c'è. L'alfa 0,049 sull'esito binario
   è già questo fenomeno. Conseguenze: l'accordo si riporta **sull'ordinale (QWK su
   Accuracy)**, non sul binario, e la soglia `OUTCOME_T = 3` di `analisi_agreement.py`
   va rimessa in discussione per i punteggi macchina quando arrivano le etichette umane.
   Il giudice locale è l'unico con varianza usabile sul binario.

### 3.4 Il problema vero della griglia: due famiglie costanti e mezza scala

Distribuzione di Accuracy sulle 432 coppie, e famiglie più segnalate:

| configurazione | 1 | 2 | 3 | 4 | LAYOUT | TEXT |
|---|---|---|---|---|---|---|
| box locale, zero-shot | 245 | 104 | 32 | **51** | 254 | — |
| luna zero-shot | 188 | 234 | 10 | **0** | **431** | **395** |
| terra zero-shot | 168 | 259 | 5 | **0** | **431** | **428** |
| terra few-shot | 165 | 264 | 3 | **0** | **428** | **425** |

Le quattro configurazioni OpenAI **non usano mai il 4** e usano il 3 fra 3 e 10 volte su
432: di fatto hanno una scala a due punti. E segnalano **LAYOUT su 431 coppie su 432** e
TEXT su 395-428. Una famiglia segnalata nel 99,8% dei casi non è una misura, è una
costante: il kappa contro gli umani sarà vicino a zero per costruzione, qualunque cosa
dicano gli umani. Il giudice locale invece usa tutta la scala (51 volte il 4).

Due letture, e non si può scegliere da qui:

- **Il giudice ha ragione**: un modello immagine ri-disegna tutto il grafico, quindi testo
  e layout cambiano sempre un po', e a rigore la risposta è sì. L'human-eval di Gemini
  trovava spesso difetti di testo e layout.
- **Il giudice sovra-segnala**: la domanda di famiglia chiede se il problema *è presente*
  senza fissare una soglia di gravità, e qualunque differenza di pixel diventa un sì.

**Lo decide la crowd, ed è il motivo per cui la crowd vale più di qualunque lavoro sul
judge.** Se anche gli umani segnalano LAYOUT e TEXT quasi sempre, allora quelle due
famiglie non discriminano *nei dati*, non nel giudice, e si riportano come descrittive.

Conseguenza operativa, e qui sta il punto che rende tutto reversibile a costo basso: **le
etichette umane sono l'unico bene fisso, le varianti di judge si validano dopo e costano
poco.** Validare una variante nuova sulle 96 coppie etichettate costa 1,65 $ con terra.
Quindi non c'è nessuna urgenza di perfezionare il prompt adesso, e non c'è niente da
rifare della griglia: è il preventivo di 22 $ per la tenuta su terra che va spostato a
dopo il 25, perché caratterizzerebbe un giudice che potrebbe non vincere.

### 3.5 Il giudice non è deterministico

16 chiamate sulla stessa coppia, stesse impostazioni (14 novembre): 15 `executed=True`,
una `False`, e i token di reasoning variano del 50%. Per questo `tenuta_judge.py` misura
l'autoconsistenza su 5 passate e la confronta con l'alfa fra i 5 rater umani.

### 3.6 Audit CAF

Tutte e 22 le regole della tesi sono implementate; nessuna delle 8 famiglie di errore
resta senza fix. **Nessuna clausola Control impone l'esecuzione**, e NOACT (119 coppie su
432 con `executed=False`) è affrontata solo in Fix: `docs/AUDIT_CAF.md`. Avoid non è
ablabile sul corpus (210 avvisi su 210 dove il numero c'è già): `audit_avoid.py`.

## 4. Spesa a oggi

`python registro.py --totali`. Al 16 novembre, con la griglia P0 ancora in corso:
**circa 4,2 $** fra misure e prime due configurazioni. Il preventivo della griglia sale
da 15 $ a **circa 40 $** per effetto della cache che non entra (§3.2): luna 3,6 $, terra
zero-shot circa 7 $, terra few-shot circa 29 $. Sui 5.000 $ disponibili resta irrilevante,
ma è il doppio e mezzo di quanto detto il 14 novembre, quindi sta scritto qui.

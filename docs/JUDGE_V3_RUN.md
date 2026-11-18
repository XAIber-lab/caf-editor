# Judge v3: come lanciarlo (gold e 42k)

**Progetto AiAM** · 5 novembre 2026 · TODO.md, sezione B

Il judge v3 (`judge_v3.py`) fa al VLM le stesse domande della crowd app v2: le 8 famiglie
con le domande verbatim, i 29 sottotipi con la grana, la scala Accuracy 1-4 e le regole
sotto la richiesta (una sola esecuzione in three-shot, regola B su clausola e N,
pie-DELETE). Tutto è letto da `crowd_app/taxonomy.py` e `crowd_app/i18n.py`: se cambia la
tassonomia, cambia il judge. Ogni run scrive `judge_config.json` con l'impronta del
prompt (`template_fingerprint`), per sapere sempre con quale versione è stato prodotto
un numero.

Le run v2 di luglio (`gold_eval/`, `gold_eval_nofewshot/`) restano congelate: v3 scrive
in cartelle sue.

## Prima di tutto

1. FortiClient VPN accesa, poi RDP sul box e `vllm serve` attivo (`docs/BOX_GUIDE.md` §2;
   modello servito come `judge`).
2. Dal laptop (questo PC: i PNG del gold e dei 42k sono qui):
   `curl http://192.168.33.21:8000/v1/models` deve rispondere.
3. Prova su 3 coppie, guarda un JSON a mano (famiglie, occorrenze, accuracy):

```
python evaluate_outputs.py --gold gold_manifest.csv --backend vllm --host http://192.168.33.21:8000 --model judge --prompt-version v3 --sample 3 --out-dir gold_eval_v3_prova
```

## Tutto in una volta (consigliato)

```
powershell -ExecutionPolicy Bypass -File judge_v3_batch.ps1
```

Processo staccato (sopravvive alla chiusura del terminale): gold few-shot; i 42k delle
due run **solo con `-Include42k` e solo dopo la validazione** contro la crowd. Ogni passo
usa `--resume` e un secondo passaggio automatico sulle coppie finite in
"judge error". Log in `logs/judge_v3_<passo>.log`. Se il laptop va in sospensione o la VPN
cade, rilanciare lo stesso comando: riparte dalle coppie mancanti. **Il laptop deve restare
acceso e collegato alla VPN** (i PNG dei 42k sono qui).

**Velocità misurata (5 nov 2026, gold zero-shot):** 432 coppie in 11 min 41 s con 16
richieste parallele, cioè 1,6 s a coppia (circa 60 s in sequenza). Stima per i 42k: circa
19 ore a 16 richieste, meno con 24.

## Gold 432, due configurazioni (la scelta la fa il QWK contro la crowd)

```
python evaluate_outputs.py --gold gold_manifest.csv --backend vllm --host http://192.168.33.21:8000 --model judge --prompt-version v3 --workers 16 --resume
python evaluate_outputs.py --gold gold_manifest.csv --backend vllm --host http://192.168.33.21:8000 --model judge --prompt-version v3 --fewshot fewshot_pack/fewshot_examples.json --workers 16 --resume
```

Uscite: `gold_eval_v3_nofewshot/` e `gold_eval_v3_fewshot/`. Avvertenza: il few-shot pack
ha le famiglie rimappate in v3 ma **non i sottotipi** (TODO B, "few-shot pack ricodificato");
finché non è ricodificato, gli esempi mostrano occorrenze vuote e possono spingere il
modello a ometterle. Controllare in `eval_report.csv` la colonna `subtypes`.

## I 42k (labeling: SOLO dopo la validazione contro la crowd)

```
python evaluate_outputs.py --run bulk_seq_000200 --backend vllm --host http://192.168.33.21:8000 --model judge --prompt-version v3 --workers 24 --no-annotate --resume
python evaluate_outputs.py --run bulk_seq_001200 --backend vllm --host http://192.168.33.21:8000 --model judge --prompt-version v3 --workers 24 --no-annotate --resume
```

Uscite: `bulk_runs/<run>/_eval_v3/`. Con `--resume` si può interrompere e riprendere: le
coppie già giudicate non si ripagano, quelle finite in "judge error" si ritentano.
`--no-annotate` evita 42k PNG affiancati. Si lancia con la config **senza** few-shot
(nessuna dipendenza dal pack); se il QWK sceglie il few-shot, si rilancia quella.

**Regola** (`CLAUDE.md`, charter §4): la validazione contro le etichette umane viene PRIMA
di qualsiasi scoring di massa. I 42k si lanciano solo dopo che `analisi_agreement.py` ha
scelto la configurazione (ed eventualmente il prompt corretto) e fissato la politica di
fiducia: `powershell -ExecutionPolicy Bypass -File judge_v3_batch.ps1 -Include42k`.
(Il 5 nov era stato messo in coda per errore dietro al gold: fermato prima di partire.)

## Dopo la crowd

```
python analisi_agreement.py --crowd risultati_crowd/<cartella>/export.csv --judge v3=gold_eval_v3_nofewshot/eval_report.csv --judge v3fs=gold_eval_v3_fewshot/eval_report.csv --judge v2=gold_eval/eval_report.csv --out analisi/agreement
```

Tabella per il paper: `analisi/agreement/table_agreement.tex` (con `% source:`).

## Note

- `--workers`: vLLM mette in batch le richieste concorrenti. 16-24 è un punto di
  partenza; se compaiono timeout o "judge error", scendere a 8.
- Prova a vuoto della catena senza box (fatta il 5 nov): un finto server
  OpenAI-compatibile ha restituito JSON v3 su 40 coppie con 8 worker; report, ordine
  delle righe, `--resume` e lettura in `analisi_agreement.py` verificati. Il modello vero
  non è ancora stato provato col prompt v3.

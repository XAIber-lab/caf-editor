# Deploy della crowd app su PythonAnywhere

> **STATO: DEPLOYATA v2** su `https://caf.pythonanywhere.com` (account `caf`,
> free tier) il **2026-10-01** con `python -m crowd_app.deploy_pa`: verificata
> live (landing e `/pilot` 200, `/admin/taxonomy` 29 sottotipi, pool 216/432,
> 864/864 PNG serviti, DB vuoto). Storia: v1 2026-07-14, rework 2026-07-17
> (link unico, breadth-first, riquadri, EN/IT); v2 2026-09-28 (tassonomia v3 con
> 29 sottotipi e grana, **pennello**, controlli di attenzione, blocchi opzionali,
> **pool attivo**). Schema incompatibile: la v2 gira su `data/crowd_v2.db`; il
> vecchio `crowd.db` resta sul server e si può cancellare.
> Chiavi admin/secret in `instructions/crowd_admin.txt` (gitignored).
> Limiti free tier da sapere: 512 MB disco (usati ~210), 100 s CPU/giorno (ok per
> rating; le immagini sono servite come static), la webapp scade dopo 3 mesi senza
> login sul sito → rinnovarla dal dashboard.

## 1. Prepara gli asset in locale (una volta)
```
python prepare_crowd_assets.py
```
Crea `crowd_app/static/gold/` (864 PNG, fuori da git) e `crowd_app/data/gold_pairs.csv`.

## 2. Carica su PythonAnywhere
**Aggiornamento del codice (consigliato, da qualunque PC):**
```
python -m crowd_app.deploy_pa --dry-run   # elenco dei file, senza rete
python -m crowd_app.deploy_pa
```
Lancia lo smoke test, carica via API i file della crowd app tracciati da git
(codice, template, `data/gold_pairs.csv`; non le immagini, non i DB), ricarica la
webapp e verifica dal vivo che `/admin/taxonomy` abbia i 29 sottotipi di
`taxonomy.py`. Token API: pythonanywhere.com, Account, API token; salvarlo in
`instructions/pythonanywhere_token.txt` (gitignored) o in `PA_API_TOKEN`.

**Primo impianto (a mano, una volta):**
- Zip della cartella `crowd_app/` (con `static/gold/` dentro) → upload → unzip in
  `/home/<utente>/crowd_app`. In alternativa: git clone del repo + upload del solo zip
  delle immagini (poi `/admin/unzip?key=...` per scompattarli).
- Console Bash: `pip install --user flask` (o virtualenv dedicato).

## 3. Web app (tab "Web")
- Add a new web app → Manual configuration → Python 3.10+.
- Nel file WSGI (link nel tab Web) sostituisci tutto con:

```python
import os, sys
sys.path.insert(0, "/home/<utente>")          # cartella che CONTIENE crowd_app/
os.environ["CROWD_ADMIN_KEY"] = "<chiave-admin-lunga>"
os.environ["CROWD_FLASK_SECRET"] = "<segreto-di-sessione-lungo>"
from crowd_app.app import app as application
```

- Static files (stesso tab): URL `/static/` → Directory `/home/<utente>/crowd_app/static`
  (serve i PNG senza passare da Flask: molto piu' veloce).
- Reload.

## 4. Distribuzione e monitoraggio
- **Un solo link da distribuire a TUTTI i rater**: `https://<utente>.pythonanywhere.com/`
  Il rater accetta il consenso → nasce il suo token → riceve un blocco base di
  `PAIRS_PER_RATER` coppie (8) dal **pool attivo** (`POOL_SIZE`, 216), sempre le
  coppie col minor numero di giudizi, celle variate, più un controllo di
  attenzione → a fine blocco può farne altre 5 (fino a `MAX_BLOCKS`) → gli viene
  mostrato il **link personale di ripresa** `/r/<token>`.
- **Pilota**: stesso meccanismo su `https://<utente>.pythonanywhere.com/pilot`
  (identico, ma il rater è flaggato `pilot=1`; i suoi giudizi contano comunque
  per la copertura breadth-first).
- Monitor reclutamento: `.../admin/status?key=<chiave-admin>` → rater, rater che
  hanno finito il blocco base, scaglione aperto, risposte, istogramma copertura
  giudizi/coppia (target 5), coppie a target. Guida alla lettura dei risultati e
  script per scaricarli: `docs/CROWD_OPERATIVO.md`.
- Lista rater con progresso e link personali: `.../admin/raters?key=...` (CSV).
- Export risposte: `.../admin/export?key=...` → CSV con pair_id, strato, 8 famiglie
  (radici nuove), accuracy, **subtypes** (sottotipi spuntati), **mask** (maschera
  del pennello, 32x32 in esadecimale) e **mask_coverage**, **seq** (posizione
  nella sessione, per l'effetto fatica), **block**, **kind** e **check_passed**
  (controlli di attenzione), lang, pilot flag, tempo per coppia.
- Export occorrenze: `.../admin/occurrences?key=...` → una riga per occorrenza di
  difetto (famiglia, sottotipo, grana, testo "Other"): è l'unità di
  classificazione della tassonomia, quella su cui si fanno le analisi.
- Tassonomia caricata: `.../admin/taxonomy?key=...` → CSV dei 29 sottotipi con
  grane ammesse, luogo e flag di integrità dei dati. Serve a controllare che il
  deploy abbia la versione giusta.
- Export demographics (+ commento finale): `.../admin/demographics?key=...`.
- Azzeramento pre-lancio (rater+risposte+demographics, coppie intatte):
  `.../admin/reset?key=...&confirm=yes` — da NON usare a raccolta iniziata.

## 5. Note operative
- **Prima di ogni deploy**: `python -m crowd_app.smoke_test` dalla root del repo
  (43 controlli sul flusso completo, DB usa-e-getta, non tocca niente).
- Config carico rater: `crowd_app/config.py` — `PAIRS_PER_RATER` (blocco base),
  `EXTRA_BLOCK` e `MAX_BLOCKS` (blocchi opzionali), `TARGET_JUDGMENTS`,
  **`POOL_SIZE`** (su quante coppie gold concentrare i giudizi).
  `POOL_SIZE` si può alzare a raccolta in corso senza invalidare nulla: è
  l'unico parametro pensato per essere cambiato in corsa. Tutti gli altri:
  cambio a DB popolato ⇒ cancellare `crowd_app/data/crowd_v2.db` e rigenerare,
  SOLO prima del lancio, MAI a raccolta iniziata. I numeri da cui vengono
  stanno in `docs/DIMENSIONAMENTO_CROWD.md` (`python crowd_sizing.py`).
- La tassonomia sta in `crowd_app/taxonomy.py`, unica fonte di verità per
  strumento, export e judge v3: allineata a `docs/TASSONOMIA_ERRORI.md`, e lo
  smoke test fallisce se le due divergono.
- Le domande famiglia e le ancore Accuracy sono verbatim EN (strumento identico
  al judge v2): il toggle lingua cambia solo helper/istruzioni/consent/demographics
  (`crowd_app/i18n.py`).
- Backup: scaricare periodicamente `crowd_v2.db` o l'export CSV.

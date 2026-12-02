"""Configurazione della crowd app (validazione judge, Fase 1 del charter).

Protocollo: link pubblico unico, assegnazione breadth-first, un blocco base di
PAIRS_PER_RATER coppie più blocchi opzionali, obiettivo TARGET_JUDGMENTS
giudizi per coppia sulle 432 gold.

I numeri di carico (coppie per blocco, giudizi per coppia, rater necessari)
NON sono a naso: vengono da `crowd_sizing.py`, che li ricava dalla
prevalenza delle famiglie e dalla precisione richiesta su kappa. Vedi
`docs/DIMENSIONAMENTO_CROWD.md`. MINUTES_PER_PAIR è una stima da sostituire
col mediano misurato nella dry run (`/admin/status`).
"""
import os

PAIRS_PER_RATER = 12           # Q: blocco completo encoding x operazione, shot 6/6
                               # (decisione 6 ott, docs/DECISIONE_CROWD.md; la dry
                               # run verifica la durata)
EXTRA_BLOCK = 5                # coppie di ogni blocco opzionale
MAX_BLOCKS = 3                 # base + 2 opzionali al massimo
TARGET_JUDGMENTS = 5           # k: giudizi per coppia (almeno 5; 5 proposto, da
                               # confermare nel gruppo). r = 30 / k coppie per cella
# Pool attivo: su quante delle 432 coppie gold concentrare i giudizi. None =
# tutte. Con pochi rater serve un pool piccolo, altrimenti nessuna coppia
# arriva a TARGET_JUDGMENTS giudizi (vedi crowd_sizing.py). Qualunque
# prefisso dell'ordine `pairs.rank` è bilanciato sulle 24 celle. Si allarga
# a raccolta in corso senza perdere nulla: i giudizi già dati restano validi.
POOL_SIZE = 96                 # 24 x r, r = 4 con k = 5 (40 utenti x 12 = 480
                               # giudizi; 5 nov 2026, era 144 con 60 utenti);
                               # oltre i 40 ogni 8 utenti +1 giudizio a tutte
                               # le coppie (56 -> k = 7). None per tutte e 432
POOL_STAGE = 48                # scaglioni (8 ott): 2 coppie per cella alla volta;
                               # il successivo si apre quando tutte le coppie
                               # aperte hanno k giudizi. None = pool fisso
PENDING_HOURS = 3              # un'assegnazione senza risposta conta come
                               # giudizio in arrivo per queste ore, poi scade
ATTENTION_CHECK = True         # una coppia AFTER = BEFORE per blocco base
N_CHECK_PAIRS = 12             # quante coppie-controllo generare (seed 42)

MINUTES_PER_PAIR = 2.08        # annunciato nel consenso (13 x 2,08 + 3 = 30 min).
                               # Storia: 2,0 a priori; 1,55 la mattina del 17 nov
                               # (pilota, n = 1); la sera stessa i primi 2
                               # completamenti danno mediano 3,1 min/coppia e
                               # sessioni di 40 e 55 min. 30 min annunciati per
                               # scelta del gruppo (17 nov), sotto il misurato:
                               # nel paper si riporta il tempo vero dalla crowd.
FIXED_MINUTES = 3.0            # consenso + demographics + lettura istruzioni

MASK_GRID = 32                 # griglia della maschera del pennello (32x32)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GOLD_CSV = os.path.join(BASE_DIR, "data", "gold_pairs.csv")
# v2: schema nuovo (occorrenze, maschera, blocchi). Il v1 resta in crowd.db.
DB_PATH = os.path.join(BASE_DIR, "data", "crowd_v2.db")

# Su PythonAnywhere impostarle come env var nel file WSGI (vedi DEPLOY_PYTHONANYWHERE.md)
ADMIN_KEY = os.environ.get("CROWD_ADMIN_KEY", "change-me-admin")
FLASK_SECRET = os.environ.get("CROWD_FLASK_SECRET", "change-me-secret")

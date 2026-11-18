# Covariate del corpus

Generato da `python covariate_corpus.py`, dai prompt salvati nelle run.
Aggregato in `docs/covariate_corpus.csv`, una riga per coppia in
`analisi/covariate_pairs.csv` (fuori da git).

Righe nelle run: **42550**.
Con la clausola di salvaguardia: **27118** (63.7%).

## Clausola di salvaguardia

La clausola e' il blocco che inizia con IMPORTANT: spiega al modello che cosa fare
quando gli id non sono visibili nella figura.


La clausola non e' distribuita a caso: dipende dall'operazione e, dentro le
operazioni che la usano, dal momento della run.

| operazione | con clausola | senza |
|---|---|---|
| DELETE | 13559 | 626 |
| EDIT | 0 | 14184 |
| GENERATE | 13559 | 622 |

Lettura: in EDIT la clausola non c'e' mai, perche' non c'e' un id da identificare.
In DELETE e GENERATE manca su **1008** righe delle due run principali,
tutte all'inizio della prima: la clausola e' stata aggiunta mentre la run girava.
Quelle righe sono il solo contrasto con e senza clausola che il corpus contiene
da se'. **E' osservativo, non un esperimento**: e' confuso col momento della run,
quindi serve come controllo descrittivo, non come ablazione. L'ablazione del
braccio Control resta necessaria (`docs/PROTOCOLLO_ABLATION_CAF.md`).

## Versioni dentro la stessa cella

Le etichette `v1`, `v2`, `v3` valgono **dentro** una cella: fra celle il testo
cambia per forza, quindi non si confrontano. Celle per numero di template usati:

- 24 celle su 24 con 3 template distinti

## N dichiarato nel prompt contro N vero

Righe in cui il prompt dichiara un numero di elementi: **31912**.
Righe in cui quel numero non coincide con `total_elements` della run: **0**.

**Questo confronto non basta a chiudere la questione.** Il numero scritto nel
prompt e `total_elements` vengono dallo stesso conteggio automatico: se quel
conteggio era sbagliato, i due campi sono sbagliati insieme e coerenti fra loro.
L'unica misura che vale e' il ricontrollo a mano sulle immagini, sotto.

## Ricontrollo a mano di N sul pool

Coppie nel file: **72**, con verdetto: **69** (le altre restano aperte, segnate `?`).
Coppie in cui il conteggio annunciato nel prompt **non** era corretto: **41** su 69, cioe' il 59%.

Incrocio con la clausola di salvaguardia (campione piccolo, solo descrittivo):

| clausola | coppie | N sbagliato |
|---|---|---|
| sì | 24 | 24 |
| no | 45 | 17 |

La clausola non corregge il conteggio: dice al modello come procedere
quando gli id non sono visibili. L'incrocio serve a vedere se le due cose
capitano insieme, non a stimare un effetto.

Nel paper questo e' il limite da dichiarare, col numero sopra: il prompt
annunciava al modello un conteggio di elementi che su parte del pool non
corrispondeva alla figura. Il corpus non si rigenera, il limite si scrive.

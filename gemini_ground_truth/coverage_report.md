# Gemini 2.0 Flash — Ground-Truth Coverage Report

Generato da `build_gemini_ground_truth.py`. Nessuna chiamata API.

## Sintesi

- Immagini totali (output/): **378**
- Immagini con source_idx parsato: **371**
- Label numeriche fini (Pivot): **66** celle (encoding×instance×op×shot)
- Label per instance-op (CAF+summary): **33**
- Immagini nel validation set (con human_score): **204**
- Codici errore in tassonomia: **17** | occorrenze: **93**
- Regole CAF: **22**

## Copertura celle etichettate

- Celle label totali: **66**
- Celle label con immagini su disco: **59**
- Celle label senza match diretto: **7** (2 riconciliabili, 5 gap reali)

### Da riconciliare a mano (label esiste, immagini con naming anomalo)

La cartella ha file con prefisso non-intero: probabile instance mancante salvata con nome diverso. Confermare la mappatura prima di includerle.

- **SCATTER inst1 GENERATE THREE** ← candidati: `i-0.png, i-1.png, i-2.png, i.png` (prob. instance 1)
- **SCATTER inst1 GENERATE ZERO** ← candidati: `i-1.png, i-2.png, i-3.png` (prob. instance 1)

### Gap (label esiste, instance attesa assente dai file)

- **LINE inst3 COLOUR THREE** — instance 3 assente; la cartella contiene idx [1, 2] (verificare se 3 è stata salvata con un altro numero)
- **LINE inst3 COLOUR ZERO** — instance 3 assente; la cartella contiene idx [1, 2] (verificare se 3 è stata salvata con un altro numero)
- **PIE inst3 DELETE THREE** — instance 3 assente; la cartella contiene idx [1, 2, 4] (verificare se 3 è stata salvata con un altro numero)
- **SCATTER inst2 COLOUR THREE** — instance 2 assente; la cartella contiene idx [1] (verificare se 2 è stata salvata con un altro numero)
- **SCATTER inst2 COLOUR ZERO** — instance 2 assente; la cartella contiene idx [1] (verificare se 2 è stata salvata con un altro numero)

## Immagini per cella (chart × op × shot)

| encoding | op | shot | # immagini |
|---|---|---|---|
| BAR | COLOUR | THREE | 25 |
| BAR | COLOUR | ZERO | 27 |
| BAR | DELETE | THREE | 12 |
| BAR | DELETE | ZERO | 9 |
| BAR | GENERATE | THREE | 40 |
| BAR | GENERATE | ZERO | 33 |
| LINE | COLOUR | THREE | 8 |
| LINE | COLOUR | ZERO | 6 |
| LINE | DELETE | THREE | 11 |
| LINE | DELETE | ZERO | 9 |
| LINE | GENERATE | THREE | 12 |
| LINE | GENERATE | ZERO | 9 |
| PIE | COLOUR | THREE | 31 |
| PIE | COLOUR | ZERO | 29 |
| PIE | DELETE | THREE | 12 |
| PIE | DELETE | ZERO | 9 |
| PIE | GENERATE | THREE | 25 |
| PIE | GENERATE | ZERO | 36 |
| SCATTER | COLOUR | THREE | 4 |
| SCATTER | COLOUR | ZERO | 3 |
| SCATTER | DELETE | THREE | 8 |
| SCATTER | DELETE | ZERO | 6 |
| SCATTER | GENERATE | THREE | 8 |
| SCATTER | GENERATE | ZERO | 6 |

## Distribuzione human_score (Pivot)

- score 1: 13
- score 2: 12
- score 3: 21
- score 4: 20

## Assunzioni / caveat da verificare

- **source_idx del file == instance nel foglio label**: il file `output/<chart>/<op>/<shot>/N-*.png` si assume derivi dal chart sorgente `dataset/<chart>/N.png`, che corrisponde a `<encoding>_<N>` nei fogli. Solo instance 1–3 (scatter 1–2) sono etichettate: le immagini con idx>3 restano **non etichettate** (candidate a scoring del judge, non a validazione).
- **Grana del punteggio**: lo score umano è per *cella* (encoding×instance×op×shot), non per singola immagine. Tutte le immagini della stessa cella ereditano lo stesso `human_score`. Se serve la label per-immagine (quale variante era 'acceptable'), l'Excel non la registra: andrebbe ri-annotata a mano.
- **La colonna 'Image' nell'Excel è vuota**: nessun link file→riga era salvato; il binding qui è ricostruito per chiave semantica.
- **COLOUR == 'edit'** nella tassonomia dell'esperimento gpt-image-1.5 (GENERATE/EDIT/DELETE). Mappare COLOUR→EDIT se si unificano i dataset.
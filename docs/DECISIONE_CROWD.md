# Crowd: quante coppie, quanti utenti, quanto dura

**Progetto AiAM** · Matteo Filosa · 8 ottobre 2026, rivisto il 5 novembre · deciso: 40 utenti, 12 coppie a testa, 5 giudizi per coppia

Rigenerabile con `python crowd_sizing.py --decision`. Dettaglio e fonti: `DIMENSIONAMENTO_CROWD.md`.

## Perché erano 9

Fino all'8 ottobre: 9 schermate = 8 coppie gold + 1 controllo di attenzione. L'8 è un tetto di tempo (circa 21 minuti), non viene dal disegno: non bilancia le operazioni (3, 3, 2) e l'assegnazione non garantisce che ogni utente veda ogni encoding.

## Il razionale

**utenti = classi × r × k / Q**

- **classi = 24 celle** (4 encoding × 3 operazioni × 2 shot). La famiglia di errore non è una classe: è l'esito, non si campiona. Copertura *pura delle sottoclassi*: ogni encoding, operazione e famiglia coperti da soli, non ogni incrocio (encoding × LGND con 10 positivi ciascuno vorrebbe 660 coppie, il gold ne ha 432).
- **r = coppie per cella**, dalla statistica: r = 10 dà ±0,10 sull'accordo per encoding (la sottoclasse più piccola, 6r coppie); LGND (6,1%) vuole r ≥ 7 per 10 positivi, r ≥ 14 per 20 (kappa); il gold pone r ≤ 18.
- **k = giudizi per coppia**: 3 è il pavimento (con 2 un disaccordo resta un pareggio, con 3 c'è sempre una maggioranza); il prof ne chiede almeno 5 (Tabella 3).
- **Q = coppie per utente**, dal disegno: con Q = 12 ogni utente vede ogni encoding × operazione una volta (blocco completo, shot 6/6). Ogni 2 utenti = una replica completa delle 24 celle, quindi utenti = 2 × r × k.

## Tabella 1 · coppie per utente (Q)

| Q | bilancia encoding | bilancia operazione | bilancia shot | blocco completo | schermate | durata (1,5 / 2,0 min a coppia) |
|---|---|---|---|---|---|---|
| 8 | sì | no | sì | no | 9 | 16 / 21 min |
| 9 | no | sì | no | no | 10 | 18 / 23 min |
| **12** | sì | sì | sì | sì | 13 | 22 / 29 min |

## Tabella 2 · coppie per cella (r), con k = 3

| r | coppie (`POOL_SIZE`) | giudizi | utenti Q=12 | utenti Q=8 | ore-persona Q=12 / Q=8 | ± per encoding | positivi LGND | famiglie ≥ 20 positivi |
|---|---|---|---|---|---|---|---|---|
| 5 | 120 | 360 | 30 (33) | 45 (44) | 14 / 16 h | ±0,14 | 7 | 3/8 |
| 7 | 168 | 504 | 42 (46) | 63 (61) | 20 / 22 h | ±0,12 | 10 | 6/8 |
| 9 | 216 | 648 | 54 (59) | 81 (79) | 26 / 28 h | ±0,11 | 13 | 6/8 |
| 10 | 240 | 720 | 60 (66) | 90 (87) | 29 / 32 h | ±0,10 | 15 | 7/8 |
| 14 | 336 | 1008 | 84 (92) | 126 (122) | 41 / 44 h | ±0,09 | 20 | 8/8 |
| 18 | 432 | 1296 | 108 (118) | 162 (157) | 52 / 57 h | ±0,08 | 26 | 8/8 |

Utenti: formula semplice (tutti finiscono il blocco base); tra parentesi il modello di abbandono e blocchi opzionali del dimensionamento. Ore-persona a 2,0 min a coppia, controllo e consenso inclusi: Q = 12 costa meno ore di Q = 8 perché consenso e controllo si pagano una volta per utente.

## Tabella 3 · giudizi per coppia (k), con 40 utenti

Deciso il 6 ottobre con 60 utenti, ridotto a 40 il 5 novembre per i tempi della submission: 40 utenti × 12 coppie = 480 giudizi. Il budget è fisso, quindi r × k = 20: più giudizi per coppia vuol dire meno coppie.

| k | r | coppie (`POOL_SIZE`) | giudizi | utenti | ± per encoding | positivi LGND | maggioranza corretta (p = 0,80) |
|---|---|---|---|---|---|---|---|
| 3 | 6 | 144 | 432 | 36 | ±0,13 | 9 | 89,6% |
| 3 | 7 | 168 | 504 | 42 | ±0,12 | 10 | 89,6% |
| **5** | **4** | **96** | **480** | **40** | ±0,16 | 6 | 94,2% |
| 7 | 2 | 48 | 336 | 28 | ±0,23 | 3 | 96,7% |
| 7 | 3 | 72 | 504 | 42 | ±0,18 | 4 | 96,7% |
| 9 | 2 | 48 | 432 | 36 | ±0,23 | 3 | 98,0% |
| 9 | 3 | 72 | 648 | 54 | ±0,18 | 4 | 98,0% |

7 e 9 non dividono 480 giudizi in celle intere: servono gli utenti della riga. Maggioranza corretta: probabilità che la maggioranza dia l'etichetta giusta, con rater indipendenti e ciascuno nel giusto con probabilità p = 0,80 (ipotesi). Punti guadagnati da 3 a 5: +4,6; da 5 a 7: +2,5; da 7 a 9: +1,4: ritorni decrescenti, mentre ogni giudizio in più per coppia toglie coppie.

## Scelta

k = 5 (il minimo indicato dal prof, 8 ottobre), r = 4, Q = 12: 96 coppie, 480 giudizi, 40 utenti, circa 29 minuti a sessione (22 se una coppia ne costa 1,5). Costo rispetto a k = 3: ±0,16 per encoding invece di ±0,12, LGND a circa 6 positivi (sotto 10: famiglia rara solo descrittiva).

## k = 7 invece di 5: cosa cambia

Con 40 utenti k = 7 non divide 480 giudizi in celle intere: o si tengono le coppie e servono più utenti, o si tengono gli utenti e si tolgono coppie.

| opzione | k | coppie (`POOL_SIZE`) | giudizi | utenti (con abbandono) | ore-persona | ± per encoding | positivi LGND | maggioranza corretta (p = 0,80) |
|---|---|---|---|---|---|---|---|---|
| **scelta (k = 5)** | **5** | **96** | **480** | **40 (44)** | 19 h | ±0,16 | 6 | 94,2% |
| stesse coppie, più utenti | 7 | 96 | 672 | 56 (61) | 27 h | ±0,16 | 6 | 96,7% |
| meno coppie | 7 | 72 | 504 | 42 (46) | 20 h | ±0,18 | 4 | 96,7% |
| meno coppie | 7 | 48 | 336 | 28 (31) | 14 h | ±0,23 | 3 | 96,7% |

Con il pool fermo a 96 coppie l'assegnazione breadth-first dà a ogni nuovo utente le coppie con meno giudizi: ogni 8 utenti oltre i 40 aggiungono un giudizio a tutte le coppie (48 → k = 6, 56 → k = 7), senza toccare la configurazione (lo verifica lo smoke test). k = 5 è il pavimento: se il reclutamento va oltre 40, le stesse coppie salgono verso 7 da sole.

## La dry run verifica la durata di Q = 12

2 utenti su `/pilot`, con osservatore. Si misurano minuti per coppia (mediano), esperienza, dubbi.

- mediano ≤ 1,7 min: Q = 12 resta sotto i 25 minuti, si tiene.
- mediano > 1,7 min: Q = 12 con sessione più lunga, oppure Q = 8 (più utenti, blocco incompleto).

## Decisione

- [x] utenti: 40 (5 novembre; erano 60 dal 6 ottobre)
- [x] Q = 12 → `PAIRS_PER_RATER`
- [x] k = 5 (8 ottobre) → `TARGET_JUDGMENTS`
- [x] r = 20 / 5 = 4 → `POOL_SIZE` = 24 × 4 = 96
- [x] pool a scaglioni: 48 coppie alla volta (2 per cella), il successivo quando tutte hanno k giudizi (8 ottobre; `crowd_sim_reclutamento.py`) → `POOL_STAGE`
- [ ] durata annunciata: ___ min (dopo la dry run)

`assign_block` dà a ogni utente un blocco completo di 12 coppie (una per encoding × operazione, shot a scacchiera 6/6); online dall'8 ottobre.

Avvertenza: le prevalenze vengono dai 33 item di Emilio su Gemini 2.0 Flash (LGND 6,1%, IC 95% grosso modo 1-20%). Le righe che dipendono da LGND sono le più incerte.

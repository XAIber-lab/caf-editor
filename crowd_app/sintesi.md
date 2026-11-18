 - Corpus: 42.550 coppie before/after da gpt-image-1.5, 24 celle bilanciate; rubrica + tassonomia + regole CAF ereditate da esperimento Gemini.
  - Judge self-hosted: box 5090 + vLLM + Qwen3-VL-30B AWQ; 2 run complete (zero/few-shot) su gold set 432 coppie. Accordo config: PASS/FAIL 80,6%, tier
  58,6%. Nessuno score "vale" finché judge non validato vs umani.
  - Crowd app: Flask+SQLite su https://caf.pythonanywhere.com — rework 17/07 (protocollo meeting): **UN link pubblico unico** per tutti i rater
  (il token nasce al consenso, niente lista da distribuire), assegnazione **breadth-first** con target 3 giudizi/coppia (10 coppie/rater, celle
  variate), **riquadri "dov'è il problema"** disegnati sull'AFTER (JSON normalizzato in export), **toggle EN/IT** (domande verbatim EN fisse).
  crowd.db rigenerato, ri-deployata, pilota NON ancora partito.
  - **v2 (28/09; ONLINE dal 01/10, verificata live)**: tassonomia completa dentro lo strumento (8 famiglie con radici parlanti NOACT/OVERGEN/UNREQ/COLOR/
  LAYOUT/LGND/TEXT/QUALITY, 29 sottotipi che si aprono a ogni Yes, grana IMG/ELM/PAR per sottotipo), **pennello** al posto dei riquadri (maschera 32x32),
  controlli di attenzione, blocchi opzionali, **pool attivo**. Schema nuovo (`crowd_v2.db`), export per occorrenza, smoke test da 43 controlli.
  - **Dimensionamento** (`docs/DIMENSIONAMENTO_CROWD.md`, rigenerabile con `crowd_sizing.py`): comanda la famiglia rara (LGND al 6% -> ~330 coppie per
  20 positivi); 3 giudizi/coppia e' un pavimento; ~8 giudizi per persona reclutata, quindi 144 coppie = ~55 rater, 216 = ~80, 432 = ~160.
  - Paper: blueprint + 9 sezioni .tex in bozza, 22+ citazioni DOI-verificate, main.pdf compila pulito.

  Prossimi passi:

  1. Dry run nostra (link https://caf.pythonanywhere.com/pilot) → 2 utenti di prova → fissare POOL_SIZE → reclutamento col link unico https://caf.pythonanywhere.com (pool 216 ≈ 80 rater, docs/DIMENSIONAMENTO_CROWD.md). Dopo le prove: /admin/reset.
  2. Dati crowd → QWK vs judge, scelta config zero/few-shot, chiusura \todo in 06_evaluation.
  3. Check manuale autore su citazioni rosse \ccite; sweep letteratura 2025-2026.
  4. Figure paper: pipeline + tassonomia.
  5. Solo DOPO validazione → scoring di massa Fase 2 (42.550 coppie).

  Link PythonAnywhere (chiave in instructions/crowd_admin.txt, gitignored):

  - Link rater (unico, per tutti): https://caf.pythonanywhere.com — pilota: https://caf.pythonanywhere.com/pilot
  - Monitor copertura: https://caf.pythonanywhere.com/admin/status?key=<chiave-admin>
  - Rater e link personali: https://caf.pythonanywhere.com/admin/raters?key=<chiave-admin>
  - Export risposte (subtypes, mask, seq, check_passed, lang): https://caf.pythonanywhere.com/admin/export?key=<chiave-admin>
  - Guida completa: crowd_app/DEPLOY_PYTHONANYWHERE.md. Occhio free tier: webapp scade dopo 3 mesi senza login sul dashboard.

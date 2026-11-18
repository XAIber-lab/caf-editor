# fewshot_pack — materiale estratto dal workbook di Emilio (CHECKLIST 2c)

Generato da `extract_emilio_annotations.py` (root) — deterministico, rieseguibile,
nessuna API. Fonte: `Gemini 2.0 Flash (Image Generation) Experimental.xlsx` +
`gemini_manifest.csv` (immagini in `AI evaluation manual/`).

## File

| file | contenuto |
|---|---|
| `annotations_items.csv` | 33 item (11 stimoli × 3 operazioni): voti 3/0-shot e aggregato (1–4), Average WITH fix, variabilità, outcome (#accettabili/#test), flag CAF usati, subtype di errore osservati, testi di annotazione (summary + brief), n. immagini su disco |
| `errors_matrix.csv` | matrice lunga 561 righe: 17 subtype × 3 operazioni × 11 stimoli → True/False (93 True; media 8.45 errori/stimolo ≈ 8.5 dichiarata in `GEMINI_EXPERIMENT.md §3` ✓) |
| `error_subtypes_rules.csv` | i 17 subtype con descrizione + regole Control/Avoid/Fix e relativi ID (seme del mapping problema→fix, CHECKLIST 5b) |
| `candidates_by_family.csv` | per ognuna delle 8 famiglie: 1 candidato **BAD** + 1 **GOOD** con path immagini di esempio — **da validare a vista** |

## Regola di selezione dei candidati (deterministica)

- **BAD** = item con ≥1 subtype della famiglia flaggato; accuracy media (Pivot Table 1,
  zero+three) più bassa; tie-break: più subtype flaggati, poi più immagini su disco.
- **GOOD** = item con zero subtype della famiglia; stessa operazione del BAD se
  possibile; accuracy media più alta; ≥1 immagine su disco.

I voti sono a livello di **item** (stimolo × operazione × metodo), non di take:
la scelta del PNG specifico che mostra/non mostra l'errore va fatta **a occhio**
tra i take elencati in `gemini_manifest.csv`.

## Pack FINALE (2026-07-13): `fewshot_examples.json`

**16 esempi curati e verificati a vista uno per uno** (selezioni utente dalla
paginetta + audit visivo Claude; provenienza in `_provenance` di ogni voce).
Semantica: **BAD = l'errore della famiglia È presente** nell'AFTER (il judge deve
rispondere `true` alla domanda di famiglia), **GOOD = quella famiglia è pulita**
(anche se altri errori possono esserci — es. LEG_GOOD ha INC e TEX veri: insegna
a isolare la famiglia). Un esempio BAD può descrivere un take complessivamente
"quasi buono" e viceversa: i flag si riferiscono alla singola famiglia, non alla
qualità globale (quella è `accuracy` 1–4).

Lo skeleton auto-generato è archiviato in `fewshot_examples.skeleton.bak.json`;
`build_fewshot_skeleton.py` resta per rigenerarlo ma il pack finale è curato a mano.

## Nodi sciolti in validazione (2026-07-13)

1. **Naming dei file output NON affidabile**: `verify_gemini_naming.py` (match
   per contenuto, 64×64 L2 vs i 10 stimoli) → 31 file con stimolo diverso dal
   nome (`gemini_content_check.csv`); `gemini_manifest.csv` ora corregge con
   `stim_source=content` e la "contraddizione LEG" era in realtà un file
   (`linechart/colour/0-shot/2-2.png`) col contenuto dello stimolo 3.
2. **`i-*.png` = stimolo 1 di scatterplot** — risolto senza Emilio: `i.png`
   (3-shot) dista 0.4 dallo stimolo 1 (quasi identico) + è l'unico gruppo senza
   corrispondenza. Nel manifest: `stim_source=inferred`, voti agganciati ✓.
3. **Prompt colour/generate ricostruiti** (`reconstructed_prompts.md`), approvati
   dall'utente 2026-07-13.
4. Restano **6 item del workbook senza immagini su disco** (vedi output di
   `link_gemini_images.py`) — non bloccante; eventualmente chiedere a Emilio.

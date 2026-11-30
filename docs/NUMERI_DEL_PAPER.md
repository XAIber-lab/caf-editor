# Numeri del paper

Generato da `python numeri_paper.py --audit`. Una riga per frase del paper che
contiene numeri, con la fonte dichiarata nel `.tex` col commento `% source:`.
Serve a due cose: sapere che cosa si rompe quando arrivano i dati della crowd, e
passare il controllo finale (nessun numero senza fonte).

Frasi con numeri: **203**. Senza fonte dichiarata: **3**.

Stato: *fisso* = il numero non cambia piu'; *alla chiusura* = si rigenera dopo la
chiusura della crowd; *senza fonte* = da sistemare prima della submission.

## 00_abstract.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 4 | 42,190 | Designing an effective interactive visualization system requires tailoring it to its tasks and to its intended users. The User-Centered Design (UCD) methodology |  | **senza fonte** |
| 5 | 23 | To address these issues, we contribute CAF (Control, Avoid, Fix), a framework of 23 rules in three families: Control bounds the request before generation, Avoid |  | **senza fonte** |

## 01_introduction.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 63 | 2.0 | tasks: a manually evaluated study of \texttt{Gemini 2.0 Flash} and a scaled | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 64 | 1.5, 42,190 | study of \texttt{gpt-image-1.5} with 42,190 balanced before/after pairs, | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 69 | 1.48, 4 | \rev{Deletion is the hardest operation, at 1.48 of 4, for the judge and for the | python analisi_corpus_caf.py -> analisi/ablation_corpus_corretto/per_cella.csv | fisso |
| 72 | 0.05, 0.16 | grades sit from a crowd consensus, at 0.05 QWK for the configuration that labeled the corpus and 0.16 for the best of six, against a human ceiling of | python analisi_corpus_caf.py -> analisi/ablation_corpus_corretto/per_cella.csv | fisso |
| 73 | 0.50 | 0.50}; | python analisi_corpus_caf.py -> analisi/ablation_corpus_corretto/per_cella.csv | fisso |
| 77 | 21,096 | the catalog found missing for the most frequent failure. Measured on 21,096 | python analisi_corpus_caf.py -> analisi/ablation_corpus_corretto/per_cella.csv | fisso |
| 80 | 0.001, 0.014, 1.4, 100 | at $-0.001 \pm 0.014$, while the model acts on 1.4 more pairs per 100 and on | python analisi_corpus_caf.py -> analisi/ablation_corpus_corretto/per_cella.csv | fisso |
| 81 | 2.2 | 2.2 more in deletion, the hardest operation}; | python analisi_corpus_caf.py -> analisi/ablation_corpus_corretto/per_cella.csv | fisso |
| 88 | 4, 4, 4, 3, 1 | with the controls visible scored 4 of 4 for all three, against 4, 3, and 1 without them}. | python analisi_corpus_caf.py -> analisi/ablation_corpus_corretto/per_cella.csv | fisso |

## 02_related_work.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 114 | 26.4, 114, 432 | same judge disagree on 26.4\% of the PASS/FAIL outcomes (114 of 432). | gold_eval_v3_nofewshot/ vs gold_eval_v3_fewshot/ (prompt v3), confronto_giudici/coppie.csv | fisso |

## 03_design_process.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 14 | 42,190 | produced a corpus of 42,190 balanced before/after editing pairs on charts from | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; docs/CHARTER.md §5 | fisso |
| 25 | 2.0 | We first investigated the editing capabilities of \texttt{Gemini 2.0 Flash} (image | "AI evaluation manual"/main.py (edit(..., times = 3): un invio piu' tre nella | fisso |
| 29 | 24 | scatter), and two prompting regimes, for 24 design cells. \rev{In the zero-shot | "AI evaluation manual"/main.py (edit(..., times = 3): un invio piu' tre nella | fisso |
| 40 | 11 | \rev{The stimuli were 11 charts of increasing cardinality, each edited with | fewshot_pack/annotations_items.csv (image_id, n_tests); docs/GEMINI_EXPERIMENT.md §1 | fisso |
| 46 | 1, 4 | \textbf{Accuracy}, an ordinal scale from 1 (\textsc{bad}) to 4 | docs/GEMINI_EXPERIMENT.md §2 | fisso |
| 54 | 2.00, 3.23, 2.95 | mean Accuracy 2.00 against 3.23 for \textsc{generate} and 2.95 for color change | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 55 | 22, 11 | (22 gradings per operation, from 11 stimuli in two regimes), and the lowest | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 56 | 1.33 | cell is \textsc{delete} on bar charts at 1.33. | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 59 | 2.76, 2.70 | scored 2.76 against 2.70 for zero-shot overall, and lower on \textsc{generate} | make_fig_gemini.py; annotations_items.csv, colonna "summary" | fisso |
| 60 | 3.18, 3.27 | (3.18 against 3.27). The annotations attribute this to the conversation | make_fig_gemini.py; annotations_items.csv, colonna "summary" | fisso |
| 63 | 2.73, 2.94, 0.21 | Third, a post-generation Fix step raised item Accuracy from 2.73 to 2.94 (+0.21 | make_fig_gemini.py ("Fix: 2.73 -> 2.94 (+0.21), 9/33 improved, 0 regressed") | fisso |
| 64 | 1, 4, 9, 33 | on the 1--4 scale), with 9 of the 33 items improving and none regressing. On a | make_fig_gemini.py ("Fix: 2.73 -> 2.94 (+0.21), 9/33 improved, 0 regressed") | fisso |
| 96 | 29, 17 | The families contain 29 subtypes, extended from the 17 of the preliminary | docs/TASSONOMIA_ERRORI.md "In sintesi", §3.1, §3.2; crowd_app/taxonomy.py (SUBTYPE_CODES = | fisso |
| 109 | 729, 28 | iteration that closes the scheme. It produced 729 defect occurrences, and 28 of | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 110 | 29, 39 | the 29 subtypes were used at least once; the free text under Other carries 39 | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 111 | 5.3 | occurrences, 5.3\% of the total. | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 114 | 12 | additions, so the 12 texts reporting the model removing more than the request | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 125 | 3 | confirmation at scale. We therefore replicated the same $3\times4\times2$ | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 126 | 3, 4, 2, 1.5 | design (3 operations, 4 chart encodings, 2 prompting regimes) with \texttt{gpt-image-1.5}, fully automated. Source charts come from the | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 131 | 134,842 | leaves a pool of 134,842 images. Two properties decide the choice: its charts | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 151 | 42,190 | The two sequential production runs yielded 42,190 successful before/after pairs | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 152 | 1,755, 1,759, 7,090 | balanced by design cell (1,755--1,759 pairs per cell), drawn from 7,090 unique | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 164 | 1, 4 | replicates the human rubric (Accuracy 1--4 plus the eight family labels), and | docs/GEMINI_EXPERIMENT.md 4 (rubrica e otto famiglie); crowd_app/taxonomy.py The | fisso |

## 04_caf_framework.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 14 | 22 | visualization mockups reliable enough for iterative design. \rev{Of these, 22 | caf_engine/rules.py (23 regole: 12 Control, 6 Avoid, 5 Fix); python -m caf_engine.selftest | fisso |
| 54 | 001 | \rev{The target is what the designer selects, and SPC-001 names it while | ablation_caf.py (element_of); ablation_selftest.py (C1-C4); | fisso |
| 55 | 003 | SPC-003 freezes everything outside it, so the pair is only as good as the | ablation_caf.py (element_of); ablation_selftest.py (C1-C4); | fisso |
| 59 | 7,032, 21,100 | evaluation prompts did exactly that on 7,032 of 21,100 prompts, all of them | ablation_caf.py (element_of); ablation_selftest.py (C1-C4); | fisso |
| 63 | 001, 002 | marks that do not yet exist and leaves SPC-001 and SPC-002 out. A syntactic | ablation_caf.py (element_of); ablation_selftest.py (C1-C4); | fisso |
| 83 | 1.434 | clauses lose 1.434 points of Accuracy (Section~ ), and a | docs/GEMINI_EXPERIMENT.md §5 (AVOID); docs/CHARTER.md §6; analisi/ablation_corpus/per_cell | fisso |
| 125 | 001, 001, 001 | it, for example a wrong hue with SPC-001 plus CNA-001 and AVA-001.} | gui_worktree/cafstudio/caf/fix.py (FIX_MAP, proposals); make_tab_caf.py; docs/GEMINI_EXPER | fisso |
| 132 | 119, 432 | to touch nothing, and the judge marks 119 of the 432 gold pairs as not | docs/AUDIT_CAF.md §4 (colonna "prevenuta da (Control)" vuota per NOACT) | fisso |
| 136 | 005 | \rev{We therefore add one Control clause, CAP-005 Execution Mandate: the | caf_engine/rules.py (CAP-005, 20 nov 2026); docs/PROTOCOLLO_ABLATION_CAF.md §10 | fisso |
| 151 | 1, 4 | (Accuracy 1--4 plus family labels); if the result is below the acceptance | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10); | fisso |
| 160 | 3, 4 | is Accuracy 3 of 4 and the loop stops after three rounds, both fixed before any | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10); | fisso |

## 05_gui.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 111 | 11 | and the color, Control turns it into a bounded prompt of 11 clauses (b, | analisi/workflow_figura/session.json (11 clausole, due varianti 4/4) | fisso |
| 113 | 4, 4 | below), and two variants come back scored 4 of 4. The designer accepts one and | analisi/workflow_figura/session.json (11 clausole, due varianti 4/4) | fisso |
| 117 | 3 | corpus measures as the hardest. Here the two variants separate, one scored 3 of | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 118 | 4, 2, 4 | 4 with a layout flag and the other 2 of 4 with a color flag as well, so the | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 120 | 001 | correction on the first, RAC-001, redistributes the spacing (c), and that | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |

## 06_evaluation.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 31 | 432, 18 | \textbf{Design.} \rev{We froze a validation sample of 432 pairs, 18 per design | sample_gold.py -> gold_manifest.csv (seed 42); crowd_app/taxonomy.py; crowd_app/i18n.py; j | fisso |
| 36 | 1, 4 | seven families that leave a visible trace, and an Accuracy grade on the 1--4 | sample_gold.py -> gold_manifest.csv (seed 42); crowd_app/taxonomy.py; crowd_app/i18n.py; j | fisso |
| 41 | 12 | \rev{Each rater judges a block of 12 pairs, one per combination of encoding and | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, POOL_STAG | alla chiusura |
| 44 | 96 | per pair over a pool of 96 gold pairs, ordered so that every prefix is balanced | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, POOL_STAG | alla chiusura |
| 45 | 24, 48 | over the 24 design cells and opened in two stages of 48, which keeps the first | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, POOL_STAG | alla chiusura |
| 46 | 20 | stage complete if recruitment stops at 20 raters. The full procedure is in the | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, POOL_STAG | alla chiusura |
| 50 | 10 | \textbf{Participation.} \rev{Recruitment ran for 10 days and closed at a cutoff | risultati_crowd/2026-11-27_chiusura/raters.csv (36 righe non pilota, done >= 12 su 20); ex | alla chiusura |
| 51 | 36, 20 | declared before any agreement was computed. Of the 36 people who entered, 20 | risultati_crowd/2026-11-27_chiusura/raters.csv (36 righe non pilota, done >= 12 su 20); ex | alla chiusura |
| 52 | 13, 18 | completed the block of 13 items, 18 of them passing the attention check under | risultati_crowd/2026-11-27_chiusura/raters.csv (36 righe non pilota, done >= 12 su 20); ex | alla chiusura |
| 53 | 102 | the strict rule of the application, at a median of 102 seconds per pair. | risultati_crowd/2026-11-27_chiusura/raters.csv (36 righe non pilota, done >= 12 su 20); ex | alla chiusura |
| 54 | 48 | Completion covers the first stage of the pool: 48 pairs carry at least three | risultati_crowd/2026-11-27_chiusura/raters.csv (36 righe non pilota, done >= 12 su 20); ex | alla chiusura |
| 55 | 41, 235 | judgments and 41 of them carry five, and the primary analysis reads 235 | risultati_crowd/2026-11-27_chiusura/raters.csv (36 righe non pilota, done >= 12 su 20); ex | alla chiusura |
| 56 | 21, 48 | judgments from 21 raters on those 48 pairs.} | risultati_crowd/2026-11-27_chiusura/raters.csv (36 righe non pilota, done >= 12 su 20); ex | alla chiusura |
| 70 | 432 | \textbf{Judge configurations.} \rev{Six configurations graded all 432 gold | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 72 | 30, 4, 0 | (Qwen3-VL-30B-A3B-Instruct, AWQ 4-bit, temperature 0, frozen checkpoint) and | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 73 | 16 | two commercial models, each zero-shot and with 16 exemplars drawn from the | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 79 | 0.33, 0.06 | claim. Krippendorff's alpha over the six is 0.33 on the ordinal scale and 0.06 | python confronto_giudici.py -> confronto_giudici/{summary.json,per_giudice.csv,coppie.csv} | fisso |
| 81 | 431, 432 | while flagging the layout family on 431 of the 432 pairs. The configuration is | python confronto_giudici.py -> confronto_giudici/{summary.json,per_giudice.csv,coppie.csv} | fisso |
| 93 | 48 | \caption{Agreement with the crowd consensus on the 48 pairs of the first pool | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 99 | 95 | the judge columns against that same target, with the 95\% bootstrap interval in | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 101 | 0.15 | where a value below $-0.15$ marks a systematic bias, and families marked | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 102 | 10 | $\dagger$ carry fewer than 10 human positives.} | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 110 | 0.35 | to $\alpha = 0.35$ on Accuracy, and a single held-out rater reproduces the | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 111 | 0.50 | consensus of the others at QWK 0.50, which is the ceiling any instrument is | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 113 | 0.05, 0.11, 0.21 | self-hosted judge zero-shot, reaches 0.05 [$-0.11$, 0.21]. The highest of the | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 114 | 5.6, 0.16, 0.04, 0.30 | six, gpt-5.6-terra zero-shot, reaches 0.16 [0.04, 0.30], about one third of the | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 116 | 0.39 | ranking among them is not resolved, and all six carry an SMD between $-0.39$ | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 117 | 1.69 | and $-1.69$, that is, they grade lower than people by a wide and systematic | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 124 | 0.58, 0.48, 0.67, 0.59, 4, 7 | rater, NOACT at $\kappa = 0.58$ against 0.48 and LGND at 0.67 against 0.59 on 4 and 7 human positives, | analisi/chiusura_27nov/primaria/{overall.csv,summary.json} (terra_zero: adjacent 0.833, ex | fisso |
| 126 | 0.15 | within 0.15 of zero on every family. | analisi/chiusura_27nov/primaria/{overall.csv,summary.json} (terra_zero: adjacent 0.833, ex | fisso |
| 135 | 617 | attempt, and separating them changes what the failure means. On the 617 pairs | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 138 | 0.05, 30 | corpus is at chance, $\gamma = -0.05$, and resolves 30\% of those pairs; the | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 139 | 0.62, 0.61 | two strongest configurations reach $\gamma = 0.62$ and 0.61 and order correctly | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 140 | 81 | 81\% of the pairs they commit to, so their near-zero QWK comes from never using | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 141 | 65 | the upper half of the scale, where 65\% of the human consensus sits. An | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 145 | 0.73, 0.60, 0.86, 9.6 | ordering on 0.73 [0.60, 0.86] of the pairs it decides while abstaining on 9.6\% | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 146 | 0.93 | of them, against a leave-one-out human ceiling of 0.93 on the same task. It | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 148 | 0.19, 0.10 | is 0.19 where we had fixed 0.10. What separates it from the others is how much | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 149 | 0.66, 0.43 | it settles: it resolves 0.66 of all separable pairs, against 0.43 for the best | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 150 | 47, 0.30 | absolute configuration, which ties on 47\% of them, and 0.30 for the judge that | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 162 | 42,190 | The judge labels all 42,190 pairs with a cost-efficient cascade: | docs/EVALUATION.md (pipeline); docs/CHARTER.md §5 (cascata) | fisso |
| 169 | 42,183, 42,190 | \rev{The pass closed 42,183 of the 42,190 pairs, excluding seven the judge | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 170 | 1.73, 4 | never returns a parseable verdict for, at a mean Accuracy of 1.73 of 4. | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 171 | 24 | Figure~ gives the 24 cells, where the main reading of the | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 173 | 1.48, 1.60, 2.12 | at 1.48 against 1.60 for generation and 2.12 for color editing, and it is also | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 174 | 59.6 | the one the model most often declines, with an execution rate of 59.6\% against | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 175 | 91.3, 2.48 | 91.3\%. Scatter plots score highest at 2.48 and line and bar charts lowest, at | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 176 | 1.38, 1.39 | 1.38 and 1.39, an ordering the preliminary study does not share. The judge scores | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 177 | 1.56, 1.90, 16, 2.88, 1.75 | three-shot at 1.56 against 1.90 on the same stimuli and the same requests, while the 16 deletion pairs of the validation sample point the other way, 2.88 agains | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 178 | 58.0 | Routing follows: 58.0\% of the pairs fall in the tier the cascade rejects | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 179 | 28.9, 13.1 | without review, 28.9\% are marked for a human review that this paper does not run, and 13.1\% are accepted | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 185 | 400, 100 | Section~ on 400 deletion pairs, 100 per encoding, in | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 186 | 315, 363 | both orders. Zero-shot wins 315 of the 363 pairs the instrument decides, which | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 187 | 0.132, 0.101, 0.171 | leaves three-shot at 0.132 [0.101, 0.171], and it wins in all four encodings. | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 188 | 16, 400 | The opposite signal rested on 16 pairs and does not survive 400.} | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 191 | 58.0 | The 58.0\% above is what | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 194 | 3 | grade 3 to the definition the designers use in practice, a result that carries | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 195 | 32,294 | out the request and leaves minor collateral damage. On the 32,294 pairs the pass | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 196 | 24, 76.5 | reached before our credits ran out, which cover all 24 cells between 76.5\% and | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 197 | 76.6, 58.1, 24.9 | 76.6\%, the rejected share falls from 58.1\% to 24.9\%, and the same change | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 198 | 48 | doubles agreement with the designers on the 48 graded items, so it moves toward | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 200 | 75.1 | accepts almost nothing on its own and sends 75.1\% to review. Two independent | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 201 | 0.009 | passes of it sit 0.009 apart in total variation and reproduce the rejected share | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 202 | 0.2 | within 0.2 points, so neither figure rests on a single run.} | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 211 | 42,190 | hand, both prompting regimes pooled; (b) and (c) the 42,190 pairs of the | paper/figures/make_fig_corpus.py (stampa ogni numero della didascalia) | fisso |
| 213 | 1,758 | analysis corpus graded by the judge, about 1,758 per cell. Deletion is the | paper/figures/make_fig_corpus.py (stampa ogni numero della didascalia) | fisso |
| 226 | 21,096, 12 | The comparison is paired by identifier over 21,096 pairs and 12 cells, about | python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero; python ana | fisso |
| 227 | 1,758 | 1,758 per cell, and Figure~ puts the bare request, the CAF arm and | python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero; python ana | fisso |
| 234 | 12, 1,758 | \caption{\rev{The CAF arm on the 12 zero-shot design cells, about 1,758 paired | paper/figures/make_fig_ablation_heatmap.py <- analisi/ablation_corpus_corretto/per_cella.c | fisso |
| 239 | 0.25, 95 | clipped at 0.25 with open ends; bold marks the cells whose 95\% interval | paper/figures/make_fig_ablation_heatmap.py <- analisi/ablation_corpus_corretto/per_cella.c | fisso |
| 244 | 0.001, 0.014 | \rev{Over the whole arm the clauses change Accuracy by $-0.001 \pm 0.014$, | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 246 | 0.022, 0.025, 0.015, 0.028 | their intervals as well, $+0.022 \pm 0.025$ for generation, $-0.015 \pm 0.028$ | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 247 | 0.010, 0.020 | for color editing and $-0.010 \pm 0.020$ for deletion. Four of the twelve cells | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 249 | 0.138, 0.085 | gains 0.138 on scatter plots and generation gains 0.085 on pie charts, while | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 250 | 0.233, 0.056 | color editing loses 0.233 on line charts and deletion loses 0.056 on pie charts. | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 252 | 0.068, 1.434 | aggregate at $-0.068$ with a single cell falling 1.434, and that arm measured a | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 260 | 1.4, 100 | acts on 1.4 more pairs per 100, an interval that excludes zero, and the gain is | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 261 | 2.2, 100 | largest where the paper measures the hardest operation: 2.2 more per 100 on | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 262 | 1.2 | deletion and 1.2 on color editing. The share of pairs the cascade accepts falls | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 263 | 0.6 | by 0.6 points, which is also outside its interval, so the clauses buy execution | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 272 | 0.014 | there gains $+0.014$ on the held-out half, but a policy of one random cell | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; | fisso |
| 273 | 16, 200 | reaches that value in 16 of 200 draws, so on the corrected arm we do not claim | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; | fisso |
| 274 | 0.065 | it. On the earlier arm the same procedure turned a loss of 0.065 into a gain of | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; | fisso |
| 275 | 0.070 | 0.070 that random cells never reached, which is one more thing that belonged to | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; | fisso |
| 284 | 300 | We regenerated 300 zero-shot pairs with the bare request on the day of the | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 285 | 12 | ablation, over the same 12 cells, and against that baseline the arm reproduces | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 286 | 0.130, 0.202 | the estimates of the archive within their intervals: generation $+0.130 \pm 0.202$ | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 287 | 0.126, 0.330, 0.269, 0.320 | against $+0.126$, color editing $-0.330 \pm 0.269$ against $-0.320$. Drift | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 288 | 0.087, 0.116 | itself is $+0.087 \pm 0.116$ here, an interval that contains zero, and the map | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 290 | 0.242, 0.163 | On the three-shot regime the same control returns $+0.242 \pm 0.163$, | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 293 | 200 | their own day, 200 bare pairs over the eight editing and generation cells, | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 294 | 0.060, 0.161 | where the drift is $-0.060 \pm 0.161$ with no cell whose interval excludes | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 305 | 100 | 100 pairs per cell in both orders, a tie whenever the orders disagree. It reads | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 306 | 0.452, 0.401, 0.504 | editing as flat, 0.452 [0.401, 0.504] for the clauses against the bare request, | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 307 | 0.480, 0.429, 0.532 | and deletion as flat too, 0.480 [0.429, 0.532], which is the direction the local | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 308 | 0.010 | judge gives at $-0.010$. It also prices the contradiction we removed: the arm | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 309 | 0.312, 0.250, 0.382 | built with the earlier target rule sits at 0.312 [0.250, 0.382] on the same | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 310 | 49 | cells, and on scatter plots it wins none of the 49 pairs the instrument decides, | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 311 | 36, 77 | against 36 of 77 once the rule names the category the request names. The two | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 320 | 0.614 | instrument puts the clause set above the bare request on generation, 0.614 | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 321 | 0.561, 0.664, 400 | [0.561, 0.664] over 400 pairs, an interval that stays above the even split, and | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 322 | 76, 95 | on pie charts it wins 76 of 95. That arm carries a target reference, which the | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 326 | 216 | study does not have: our credits ended first, and on the 216 gold pairs | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 335 | 216 | \rev{The corpus arm measures the clause set as a block. On the 216 zero-shot | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 337 | 005 | Control clauses, the same clauses plus CAP-005, and the Fix loop of | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 339 | 3 | threshold at Accuracy 3 and a ceiling of three rounds. Avoid is evaluated with | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 343 | 209, 216 | names a color, and in 209 of the 216 requests the generator had added a | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 345 | 005 | CAP-005 contradicts.} | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 350 | 0.074, 0.139 | is compatible with zero for both, $+0.074 \pm 0.139$ for Control and | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 351 | 0.023, 0.152, 005 | $+0.023 \pm 0.152$ once CAP-005 is added. Under the earlier target rule the same | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 352 | 0.333, 0.260 | aggregate hid a gain on generation of $0.333 \pm 0.260$ against a loss on color | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 353 | 0.292, 0.330 | editing of $0.292 \pm 0.330$; with the rule corrected both move to the middle, | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 354 | 0.014, 0.224, 0.028, 0.289 | $-0.014 \pm 0.224$ and $+0.028 \pm 0.289$, so that pair of effects belonged to | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 356 | 0.208, 0.201 | where Control gains $\mathbf{+0.208 \pm 0.201}$ on the operation Section | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 358 | 005 | leaves untouched. Isolating CAP-005 names its price on that same operation: it | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 359 | 70.4, 73.6 | lifts the execution rate on editing from 70.4\% to 73.6\% while taking deletion | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 360 | 1.903, 1.736 | from 1.903 to 1.736, so the clause buys action and pays for it where the action | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 369 | 2.014, 2.000, 2.051, 2.014 | the arm from 2.014 to 2.000, 2.051, and 2.014. The cumulative share of items | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 370 | 24.5 | that reach the acceptance threshold and leave the loop grows from 24.5\% to | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 371 | 34.3 | 34.3\%, and the paired difference between the first and the last round is | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 372 | 0.000, 0.104 | $+0.000 \pm 0.104$: the loop redistributes grades without raising their mean, | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 375 | 413 | Reading the 413 individual corrections separates the cases: a deletion item | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 376 | 0.131, 0.090, 107 | corrected for a layout defect loses $0.131 \pm 0.090$ on 107 corrections, while | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 377 | 0.194, 0.191 | a color editing item corrected for over-generation gains $0.194 \pm 0.191$ on | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 378 | 31 | 31. The prescription that fires most often is the one that hurts, a property of | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 402 | 4, 4 | Table~ . The accepted result scores 4 of 4 with CAF for all | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 403 | 4, 3, 1 | three, against 4, 3, and 1 in the baseline, and the two participants | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 408 | 52.5 | followed in three of the four warnings it raised, and the SUS scores are 52.5, | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 409 | 90.0, 90.0 | 90.0, and 90.0. None predicted deletion as the operation most likely to fail, | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |

## 07_discussion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 19 | 0.16, 0.50 | reproduces the crowd consensus at QWK 0.16 against a human ceiling of 0.50, and | i numeri di questo paragrafo sono quelli della Sez. 6.1, analisi/chiusura_27nov/primaria/ | fisso |
| 22 | 0.35 | people themselves agree, at $\alpha = 0.35$, so part of the gap belongs to the | i numeri di questo paragrafo sono quelli della Sez. 6.1, analisi/chiusura_27nov/primaria/ | fisso |
| 33 | 0.661, 0.433 | correctly 0.661 of all the pairs, against 0.433 for the best absolute | Sez. 6.1 e 6.2; python valida_coppie.py; python confronta_etichette_corpus.py; | fisso |
| 34 | 0.298 | configuration and 0.298 for the one that labeled the corpus. On the scale, a single anchoring sentence doubles agreement | Sez. 6.1 e 6.2; python valida_coppie.py; python confronta_etichette_corpus.py; | fisso |
| 35 | 58.1 | with the designers and takes the share the cascade rejects from 58.1\% to | Sez. 6.1 e 6.2; python valida_coppie.py; python confronta_etichette_corpus.py; | fisso |
| 36 | 24.9 | 24.9\% on the same pairs, which is the measure of how much of a rejection rate | Sez. 6.1 e 6.2; python valida_coppie.py; python confronta_etichette_corpus.py; | fisso |
| 49 | 16 | check settles against the reading of a 16-pair sample. |  | **senza fonte** |
| 55 | 1.4 | model does, not how well it is graded for doing it: it acts on 1.4 more pairs | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 57 | 100, 2.2 | per 100 and on 2.2 more in deletion, while Accuracy over the whole corpus stays | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 58 | 0.001, 0.014 | at $-0.001 \pm 0.014$. An instruction to act is therefore worth having where the | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 61 | 0.233 | charts by 0.233. Our own measurable thesis asked whether the loop converges on | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 84 | 48, 96 | Human labels reached 48 of the 96 pooled gold pairs, | crowd_app/config.py (POOL_SIZE = 96, TARGET_JUDGMENTS = 5); docs/DECISIONE_CROWD.md; anali | alla chiusura |
| 104 | 69, 41 | count of the source chart, and a recheck of 69 pool pairs found 41 where that number | docs/COVARIATE_CORPUS.md; analisi/covariate_pairs.csv; pool_conteggi_n.csv; docs/PROTOCOLL | fisso |
| 106 | 209, 216 | 209 of the 216 ablation requests and leaves its own effect unmeasurable here.} | docs/COVARIATE_CORPUS.md; analisi/covariate_pairs.csv; pool_conteggi_n.csv; docs/PROTOCOLL | fisso |
| 113 | 003 | material, and one residue stays, since SPC-003 still guards an empty set when | ablation_caf.py (element_of); ablation_selftest.py (C1-C4, I5 7032 su 21100); | fisso |
| 119 | 216 | and the color clause never fires on these 216 items.} | docs/AUDIT_CAF.md; python audit_avoid.py; analisi/ablation/control_prompts.csv | fisso |
| 128 | 39 | Its empirical closure rests on 39 texts, and the | python codifica_doppia.py --confronta; docs/VALIDAZIONE_CROWD.md §4.4 | alla chiusura |

## 08_conclusion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 22 | 42,190 | 42,190 before/after pairs coded with a taxonomy of eight error families, where | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 23 | 1.48, 4 | deletion is the hardest operation at 1.48 of 4, for the judge and for the crowd. | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 24 | 23 | We proposed CAF, 23 identifier-coded rules that bound | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 26 | 21,096 | on 21,096 pairs of the same corpus, paired by item: they leave Accuracy where it | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 27 | 0.001, 0.014, 1.4, 100 | was, at $-0.001 \pm 0.014$, and make the model act on 1.4 more pairs per 100, | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 28 | 2.2 | with the largest gain on deletion at 2.2. Two of the twelve design cells gain | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |


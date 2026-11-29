# Numeri del paper

Generato da `python numeri_paper.py --audit`. Una riga per frase del paper che
contiene numeri, con la fonte dichiarata nel `.tex` col commento `% source:`.
Serve a due cose: sapere che cosa si rompe quando arrivano i dati della crowd, e
passare il controllo finale (nessun numero senza fonte).

Frasi con numeri: **167**. Senza fonte dichiarata: **0**.

Stato: *fisso* = il numero non cambia piu'; *alla chiusura* = si rigenera dopo la
chiusura della crowd; *senza fonte* = da sistemare prima della submission.

## 00_abstract.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 66 | 42,190, 23 | Designing an effective interactive visualization system requires tailoring it to its tasks and to its intended users. The User-Centered Design (UCD) methodology | testo estratto dal PDF di Overleaf del 28 nov 2026 (versione dell'autore, piu' | fisso |

## 01_introduction.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 65 | 2.0 | tasks: a manually evaluated study of \texttt{Gemini 2.0 Flash} and a scaled | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 66 | 1.5, 42,190 | study of \texttt{gpt-image-1.5} with 42,190 balanced before/after pairs, | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 71 | 1.48, 4 | \rev{Deletion is the hardest operation, at 1.48 of 4, and repeating the | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 74 | 0.16 | grades sit from a crowd consensus, at 0.16 QWK against a human ceiling of | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 75 | 0.50 | 0.50}; | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 79 | 21,080 | the catalog found missing for the most frequent failure. Measured on 21,080 | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 80 | 0.126 | paired pairs of the corpus, the rule set gains 0.126 of Accuracy on | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 81 | 0.320 | generation and loses 0.320 on color editing, and selecting the design cells | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 82 | 0.065, 0.070 | on one half of the corpus turns an overall loss of 0.065 into a gain of 0.070 | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |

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
| 111 | 5.3 | occurrences, 5.3\% of the total. Two of the authors coded those texts for | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 113 | 76.9, 0.400 | they agree on that question for 76.9\% of them, Cohen's $\kappa = 0.400$, and | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 114 | 53.8, 26 | on which subtype applies for 53.8\% of the 26 both call covered, | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 115 | 0.502 | $\kappa = 0.502$. Two coders who built the scheme pick the same box for about | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 118 | 12 | additions, so the 12 texts reporting the model removing more than the request | python analisi_commenti_crowd.py --crowd risultati_crowd/2026-11-26_chiusura; python codif | alla chiusura |
| 129 | 3 | confirmation at scale. We therefore replicated the same $3\times4\times2$ | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 130 | 3, 4, 2, 1.5 | design (3 operations, 4 chart encodings, 2 prompting regimes) with \texttt{gpt-image-1.5}, fully automated. Source charts come from the | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 135 | 134,842 | leaves a pool of 134,842 images. Two properties decide the choice: its charts | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 155 | 42,190 | The two sequential production runs yielded 42,190 successful before/after pairs | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 156 | 1,755, 1,759, 7,090 | balanced by design cell (1,755--1,759 pairs per cell), drawn from 7,090 unique | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 168 | 1, 4 | replicates the human rubric (Accuracy 1--4 plus the eight family labels), and | docs/GEMINI_EXPERIMENT.md 4 (rubrica e otto famiglie); crowd_app/taxonomy.py The | fisso |

## 04_caf_framework.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 14 | 22 | visualization mockups reliable enough for iterative design. \rev{Of these, 22 | caf_engine/rules.py (23 regole: 12 Control, 6 Avoid, 5 Fix); python -m caf_engine.selftest | fisso |
| 68 | 1.434 | clauses lose 1.434 points of Accuracy (Section~ ), and a | docs/GEMINI_EXPERIMENT.md §5 (AVOID); docs/CHARTER.md §6; analisi/ablation_corpus/per_cell | fisso |
| 110 | 001, 001, 001 | it, for example a wrong hue with SPC-001 plus CNA-001 and AVA-001.} | gui_worktree/cafstudio/caf/fix.py (FIX_MAP, proposals); make_tab_caf.py; docs/GEMINI_EXPER | fisso |
| 117 | 119, 432 | to touch nothing, and the judge marks 119 of the 432 gold pairs as not | docs/AUDIT_CAF.md §4 (colonna "prevenuta da (Control)" vuota per NOACT) | fisso |
| 121 | 005 | \rev{We therefore add one Control clause, CAP-005 Execution Mandate: the | caf_engine/rules.py (CAP-005, 20 nov 2026); docs/PROTOCOLLO_ABLATION_CAF.md §10 | fisso |
| 144 | 1, 4 | (Accuracy 1--4 plus family labels); if the result is below the acceptance | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10); | fisso |
| 153 | 3, 4 | is Accuracy 3 of 4 and the loop stops after three rounds, both fixed before any | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10); | fisso |

## 05_gui.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 110 | 11 | and the color, Control turns it into a bounded prompt of 11 clauses (b, | analisi/workflow_figura/session.json (11 clausole, due varianti 4/4) | fisso |
| 112 | 4, 4 | below), and two variants come back scored 4 of 4. The designer accepts one and | analisi/workflow_figura/session.json (11 clausole, due varianti 4/4) | fisso |
| 116 | 3 | corpus measures as the hardest. Here the two variants separate, one scored 3 of | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 117 | 4, 2, 4 | 4 with a layout flag and the other 2 of 4 with a color flag as well, so the | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 119 | 001 | correction on the first, RAC-001, redistributes the spacing (c), and that | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |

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
| 123 | 5.6 | the distance is in the spread: gpt-5.6-terra zero-shot lands within one grade | analisi/chiusura_27nov/primaria/{overall.csv,summary.json} (terra_zero: adjacent 0.833, ex | fisso |
| 124 | 83.3, 0.94 | of the consensus on 83.3\% of the pairs, with a mean absolute error of 0.94. | analisi/chiusura_27nov/primaria/{overall.csv,summary.json} (terra_zero: adjacent 0.833, ex | fisso |
| 126 | 0.58, 0.48, 0.67, 0.59 | rater, NOACT at $\kappa = 0.58$ against 0.48 and LGND at 0.67 against 0.59, | analisi/chiusura_27nov/primaria/{overall.csv,summary.json} (terra_zero: adjacent 0.833, ex | fisso |
| 128 | 0.15 | within 0.15 of zero on every family. | analisi/chiusura_27nov/primaria/{overall.csv,summary.json} (terra_zero: adjacent 0.833, ex | fisso |
| 138 | 42,190 | The judge labels all 42,190 pairs with a cost-efficient cascade: | docs/EVALUATION.md (pipeline); docs/CHARTER.md §5 (cascata) | fisso |
| 145 | 42,183, 42,190 | \rev{The pass closed 42,183 of the 42,190 pairs, excluding seven the judge | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 146 | 1.73, 4 | never returns a parseable verdict for, at a mean Accuracy of 1.73 of 4. | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 147 | 24 | Figure~ gives the 24 cells, where three readings of the | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 149 | 1.48, 1.60, 2.12 | at 1.48 against 1.60 for generation and 2.12 for color editing, and it is also | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 150 | 59.6 | the one the model most often declines, with an execution rate of 59.6\% against | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 151 | 91.3, 2.48 | 91.3\%. Scatter plots are the easiest encoding at 2.48 and line charts the | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 152 | 1.38 | hardest at 1.38. Repeating the instruction does not recover the gap, since | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 153 | 1.56, 1.90 | three-shot scores 1.56 against 1.90 on the same stimuli and the same requests. | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 154 | 58.0 | Routing follows: 58.0\% of the pairs fall in the tier the cascade rejects | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 155 | 28.9, 13.1 | without review, 28.9\% go to human review, and 13.1\% are accepted | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 164 | 42,190 | hand, both prompting regimes pooled; (b) and (c) the 42,190 pairs of the | paper/figures/make_fig_corpus.py (stampa ogni numero della didascalia) | fisso |
| 166 | 1,758 | analysis corpus graded by the judge, about 1,758 per cell. Deletion is the | paper/figures/make_fig_corpus.py (stampa ogni numero della didascalia) | fisso |
| 179 | 21,080, 12 | The comparison is paired by identifier over 21,080 pairs and 12 cells, about | python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero; python ana | fisso |
| 180 | 1,758 | 1,758 per cell, and Figure~ puts the bare request, the CAF arm and | python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero; python ana | fisso |
| 187 | 12, 1,758 | \caption{\rev{The CAF arm on the 12 zero-shot design cells, about 1,758 paired | paper/figures/make_fig_ablation_heatmap.py <- analisi/ablation_corpus/per_cella.csv | fisso |
| 192 | 0.25, 95 | clipped at 0.25 with open ends; bold marks the cells whose 95\% interval | paper/figures/make_fig_ablation_heatmap.py <- analisi/ablation_corpus/per_cella.csv | fisso |
| 197 | 0.068, 95 | \rev{Over the whole arm the clauses cost 0.068 points of Accuracy, with a 95\% | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 198 | 0.053, 0.083 | interval from 0.053 to 0.083. One cell carries that sign: color editing on scatter | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 199 | 1.434, 3.36, 1.93 | plots falls by 1.434, from 3.36 to 1.93, which is the highest cell of the bare | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 200 | 0.056 | panel and the one with the most to lose. Without it the same arm gains 0.056 | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 201 | 0.042, 0.070, 19,322 | [0.042, 0.070] on the remaining 19,322 pairs. Five cells gain with an interval | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 202 | 0.237 | above zero, led by generation on line charts at $+0.237$ and on pie charts at | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 203 | 0.202, 0.162 | $+0.202$, and including color editing on pie at $+0.162$ and on bar at | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 204 | 0.120 | $+0.120$. Three cells lose, and four are compatible with zero. | analisi/ablation_corpus/per_cella.csv; docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 | fisso |
| 206 | 0.126, 0.100, 0.152 | By operation the split is sharp: generation gains 0.126 [0.100, 0.152], | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 (per operazione e redistribuzione) | fisso |
| 207 | 0.010, 0.320, 0.290, 0.350 | deletion is flat at $-0.010$, and color editing loses 0.320 [0.290, 0.350]. | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 (per operazione e redistribuzione) | fisso |
| 208 | 26.1 | The average also hides a redistribution, since 26.1\% of the pairs improve, | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 (per operazione e redistribuzione) | fisso |
| 209 | 26.0, 47.9 | 26.0\% get worse, and 47.9\% keep the same grade.} | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.1 (per operazione e redistribuzione) | fisso |
| 213 | 4.1, 100 | mechanism. The model acts on 4.1 more pairs per 100 under the clauses, and on | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.2 e 20.4 | fisso |
| 214 | 8.6 | color editing it acts on 8.6 more, while the share of pairs at or above the | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.2 e 20.4 | fisso |
| 215 | 7.3, 22.2 | positive threshold drops by 7.3 points overall and by 22.2 points on color | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.2 e 20.4 | fisso |
| 217 | 9.5, 4.9 | legend defects fall by 9.5 points and text defects by 4.9, while color defects | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.2 e 20.4 | fisso |
| 218 | 3.3 | rise by 3.3.} | docs/PROTOCOLLO_ABLATION_CAF.md sez. 20.2 e 20.4 | fisso |
| 224 | 10,543 | the policy on the second: on 10,543 held-out pairs the same clauses that lose | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; docs/PROTOCOLLO_ABL | fisso |
| 225 | 0.065, 0.070, 0.058, 0.082 | 0.065 applied everywhere gain 0.070 [0.058, 0.082] applied where the first half | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; docs/PROTOCOLLO_ABL | fisso |
| 226 | 0.135 | points, a paired shift of 0.135 on the same pairs. Two controls bound the | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; docs/PROTOCOLLO_ABL | fisso |
| 227 | 200 | claim: five cells turned on at random reach that gain in zero of 200 draws, and | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; docs/PROTOCOLLO_ABL | fisso |
| 228 | 0.0700 | choosing the cells on the test half itself gains 0.0700, the same value, so the | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; docs/PROTOCOLLO_ABL | fisso |
| 235 | 300 | We regenerated 300 zero-shot pairs with the bare request on the day of the | python ablation_deriva.py; docs/PROTOCOLLO_ABLATION_CAF.md sez. 23 e 24 | fisso |
| 236 | 12 | ablation, over the same 12 cells, and against that baseline the arm reproduces | python ablation_deriva.py; docs/PROTOCOLLO_ABLATION_CAF.md sez. 23 e 24 | fisso |
| 237 | 0.130, 0.202 | the estimates of the archive digit for digit: generation $+0.130 \pm 0.202$ | python ablation_deriva.py; docs/PROTOCOLLO_ABLATION_CAF.md sez. 23 e 24 | fisso |
| 238 | 0.126, 0.330, 0.269, 0.320 | against $+0.126$, color editing $-0.330 \pm 0.269$ against $-0.320$. Drift | python ablation_deriva.py; docs/PROTOCOLLO_ABLATION_CAF.md sez. 23 e 24 | fisso |
| 239 | 0.087, 0.116 | itself is $+0.087 \pm 0.116$ here, an interval that contains zero, so the map | python ablation_deriva.py; docs/PROTOCOLLO_ABLATION_CAF.md sez. 23 e 24 | fisso |
| 241 | 0.242, 0.163 | corpus. On the three-shot regime the same control returns $+0.242 \pm 0.163$, | python ablation_deriva.py; docs/PROTOCOLLO_ABLATION_CAF.md sez. 23 e 24 | fisso |
| 249 | 216 | \rev{The corpus arm measures the clause set as a block. On the 216 zero-shot | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 251 | 005 | Control clauses, the same clauses plus CAP-005, and the Fix loop of | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 253 | 3 | threshold at Accuracy 3 and a ceiling of three rounds. Avoid is evaluated with | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 257 | 209, 216 | names a color, and in 209 of the 216 requests the generator had added a | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 259 | 005 | CAP-005 contradicts.} | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 264 | 0.083, 0.159 | is compatible with zero for both, $+0.083 \pm 0.159$ for Control and | python paper/tables/make_tab_ablation.py (stampa ogni numero); docs/PROTOCOLLO_ABLATION_CA | fisso |
| 265 | 0.042, 0.151, 005 | $+0.042 \pm 0.151$ once CAP-005 is added, because it averages a gain on | python paper/tables/make_tab_ablation.py (stampa ogni numero); docs/PROTOCOLLO_ABLATION_CA | fisso |
| 266 | 0.333, 0.260, 0.472, 0.282 | generation, $0.333 \pm 0.260$ and $0.472 \pm 0.282$, against a loss on color | python paper/tables/make_tab_ablation.py (stampa ogni numero); docs/PROTOCOLLO_ABLATION_CA | fisso |
| 267 | 0.292, 0.330, 0.394, 0.277, 005 | editing, $0.292 \pm 0.330$ and $0.394 \pm 0.277$. Isolating CAP-005 names its | python paper/tables/make_tab_ablation.py (stampa ogni numero); docs/PROTOCOLLO_ABLATION_CA | fisso |
| 268 | 77.8 | price: the clause raises the execution rate on color editing from 77.8\% to | python paper/tables/make_tab_ablation.py (stampa ogni numero); docs/PROTOCOLLO_ABLATION_CA | fisso |
| 269 | 85.9, 27.8, 19.7 | 85.9\% and moves the share at or above the threshold from 27.8\% to 19.7\% on | python paper/tables/make_tab_ablation.py (stampa ogni numero); docs/PROTOCOLLO_ABLATION_CA | fisso |
| 270 | 100 | the same items, the same trade the corpus measures at 100 times the sample.} | python paper/tables/make_tab_ablation.py (stampa ogni numero); docs/PROTOCOLLO_ABLATION_CA | fisso |
| 275 | 2.014, 2.000, 2.051, 2.014 | the arm from 2.014 to 2.000, 2.051, and 2.014. The cumulative share of items | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 276 | 24.5 | that reach the acceptance threshold and leave the loop grows from 24.5\% to | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 277 | 34.3 | 34.3\%, and the paired difference between the first and the last round is | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 278 | 0.000, 0.104 | $+0.000 \pm 0.104$: the loop redistributes grades without raising their mean, | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 281 | 413 | Reading the 413 individual corrections separates the cases: a deletion item | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 282 | 0.131, 0.090, 107 | corrected for a layout defect loses $0.131 \pm 0.090$ on 107 corrections, while | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 283 | 0.194, 0.191 | a color editing item corrected for over-generation gains $0.194 \pm 0.191$ on | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 284 | 31 | 31. The prescription that fires most often is the one that hurts, a property of | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 309 | 4, 4, 4, 3, 1 | three, at 4 of 4 against 4, 3, and 1 in the baseline, and the two participants | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 314 | 52.5 | followed in three of the four warnings it raised, and the SUS scores are 52.5, | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 315 | 90.0, 90.0 | 90.0, and 90.0. All three predicted that generation would be the operation most | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |

## 07_discussion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 19 | 0.16, 0.50 | reproduces the crowd consensus at QWK 0.16 against a human ceiling of 0.50, and | i numeri di questo paragrafo sono quelli della Sez. 6.1, analisi/chiusura_27nov/primaria/ | fisso |
| 22 | 0.35 | people themselves agree, at $\alpha = 0.35$, so part of the gap belongs to the | i numeri di questo paragrafo sono quelli della Sez. 6.1, analisi/chiusura_27nov/primaria/ | fisso |
| 25 | 83.3 | framework: it stays within one grade of the consensus on 83.3\% of the pairs, | i numeri di questo paragrafo sono quelli della Sez. 6.1, analisi/chiusura_27nov/primaria/ | fisso |
| 41 | 22.2 | often and the share of acceptable results falls, on color editing by 22.2 | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus/ | fisso |
| 45 | 0.065, 0.070 | a loss of 0.065 into a gain of 0.070 and which five random cells reach in none | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus/ | fisso |
| 46 | 200 | of 200 draws. What the framework contributes here is the knowledge of where not | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus/ | fisso |
| 65 | 48, 96 | Human labels reached 48 of the 96 pooled gold pairs, | crowd_app/config.py (POOL_SIZE = 96, TARGET_JUDGMENTS = 5); docs/DECISIONE_CROWD.md; anali | alla chiusura |
| 85 | 69, 41 | count of the source chart, and a recheck of 69 pool pairs found 41 where that number | docs/COVARIATE_CORPUS.md; analisi/covariate_pairs.csv; pool_conteggi_n.csv; docs/PROTOCOLL | fisso |
| 87 | 209, 216 | 209 of the 216 ablation requests and leaves its own effect unmeasurable here.} | docs/COVARIATE_CORPUS.md; analisi/covariate_pairs.csv; pool_conteggi_n.csv; docs/PROTOCOLL | fisso |
| 92 | 216 | and the color clause never fires on these 216 items.} | docs/AUDIT_CAF.md; python audit_avoid.py; analisi/ablation/control_prompts.csv | fisso |
| 101 | 39 | Its coding reliability rests on 39 texts and two coders, | python codifica_doppia.py --confronta; docs/VALIDAZIONE_CROWD.md §4.4 | alla chiusura |
| 102 | 0.128, 0.683 | with intervals from 0.128 to 0.683 on whether a subtype covers a text, and the | python codifica_doppia.py --confronta; docs/VALIDAZIONE_CROWD.md §4.4 | alla chiusura |

## 08_conclusion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 22 | 42,190 | 42,190 before/after pairs coded with a taxonomy of eight error families, where | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 23 | 1.48, 4 | deletion is the hardest operation at 1.48 of 4 and repeating the instruction | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 24 | 23 | does not recover the gap. We proposed CAF, 23 identifier-coded rules that bound | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 26 | 21,080, 0.126 | on 21,080 paired pairs of the same corpus: they gain 0.126 of Accuracy on | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 27 | 0.320, 0.068 | generation, lose 0.320 on color editing, and cost 0.068 overall, and selecting | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 28 | 0.070 | the cells on one half of the corpus turns that loss into a gain of 0.070 on the | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |


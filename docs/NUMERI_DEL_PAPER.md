# Numeri del paper

Generato da `python numeri_paper.py --audit`. Una riga per frase del paper che
contiene numeri, con la fonte dichiarata nel `.tex` col commento `% source:`.
Serve a due cose: sapere che cosa si rompe quando arrivano i dati della crowd, e
passare il controllo finale (nessun numero senza fonte).

Frasi con numeri: **186**. Senza fonte dichiarata: **2**.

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
| 108 | 11 | region and the color, Control turns it into a bounded prompt of 11 clauses (b, | analisi/workflow_figura/session.json (11 clausole, due varianti 4/4) | fisso |
| 110 | 4, 4 | below), and two variants come back scored 4 of 4. The second cycle asks to | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 112 | 3, 4, 2, 4 | and there the variants separate, 3 of 4 with a layout flag against 2 of 4 with | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 114 | 001 | variant and a worse one. One correction, RAC-001, redistributes the spacing | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |

## 06_evaluation.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 31 | 432 | \textbf{Design and participation.} \rev{We froze a validation sample of 432 | sample_gold.py -> gold_manifest.csv (seed 42); crowd_app/taxonomy.py; judge_v3.py; | fisso |
| 32 | 18 | pairs, 18 per design cell, stratified by encoding, operation and prompting | sample_gold.py -> gold_manifest.csv (seed 42); crowd_app/taxonomy.py; judge_v3.py; | fisso |
| 39 | 1, 4 | a visible trace, and an Accuracy grade on the 1--4 scale; the judge prompt is | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 41 | 12 | by construction. Each rater judges a block of 12 pairs, one per combination of | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 44 | 96, 24 | pair over a pool of 96, ordered so that every prefix is balanced over the 24 | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 45 | 48, 10 | cells and opened in two stages of 48. Recruitment ran for 10 days and closed at | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 46 | 36 | a cutoff declared before any agreement was computed: of 36 people who entered, | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 47 | 20, 18, 102 | 20 completed the block and 18 passed the check, at a median of 102 seconds per | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 48 | 48 | pair, which covers the first stage, where 48 pairs carry at least three | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 49 | 41, 235, 21 | judgments and 41 carry five. The primary analysis reads 235 judgments from 21 | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 50 | 48 | raters on those 48 pairs, and the full procedure is in the supplemental | risultati_crowd/2026-11-27_chiusura/{raters.csv,export.csv}; python analisi_chiusura.py | alla chiusura |
| 63 | 432 | configurations graded all 432 pairs before any human label existed: an | analisi_agreement.py (acc_consensus, fam_consensus, kripp_alpha, loo_matched); | alla chiusura |
| 64 | 30, 4 | open-weights, self-hosted VLM (Qwen3-VL-30B-A3B-Instruct, AWQ 4-bit, | analisi_agreement.py (acc_consensus, fam_consensus, kripp_alpha, loo_matched); | alla chiusura |
| 65 | 0 | temperature 0, frozen checkpoint) and two commercial models, each zero-shot and | analisi_agreement.py (acc_consensus, fam_consensus, kripp_alpha, loo_matched); | alla chiusura |
| 66 | 16 | with 16 exemplars from the preliminary study. A self-hosted judge is a | analisi_agreement.py (acc_consensus, fam_consensus, kripp_alpha, loo_matched); | alla chiusura |
| 71 | 0.33, 0.06 | claim. Alpha over the six is 0.33 on the ordinal scale and 0.06 on the binary | python confronto_giudici.py -> confronto_giudici/{summary.json,per_giudice.csv}; | fisso |
| 73 | 431, 432 | the layout family on 431 of the 432 pairs. The configuration is therefore a | python confronto_giudici.py -> confronto_giudici/{summary.json,per_giudice.csv}; | fisso |
| 85 | 48 | \caption{Agreement with the crowd consensus on the 48 pairs of the first pool | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 91 | 95 | the judge columns against that same target, with the 95\% bootstrap interval in | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 93 | 0.15 | where a value below $-0.15$ marks a systematic bias, and families marked | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 94 | 10 | $\dagger$ carry fewer than 10 human positives.} | paper/tables/make_tab_agreement.py <- analisi/chiusura_27nov/primaria/ | alla chiusura |
| 100 | 0.35 | the result. The raters agree with each other to $\alpha = 0.35$ on Accuracy, | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 101 | 0.50 | and a single held-out rater reproduces the consensus of the others at QWK 0.50, | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 103 | 0.05, 0.11, 0.21, 0.16, 0.04 | advance reaches 0.05 [$-0.11$, 0.21] and the highest of the six 0.16 [0.04, | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 104 | 0.30 | 0.30], about one third of that ceiling. The six differ by less than their | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 106 | 0.39, 1.69 | $-0.39$ and $-1.69$: they grade lower than people by a wide and systematic | analisi/chiusura_27nov/primaria/{overall.csv,selection.csv,table_agreement.tex}; sensibili | alla chiusura |
| 113 | 0.58, 0.48, 0.67, 0.59, 4, 7 | $\kappa = 0.58$ against 0.48 and LGND at 0.67 against 0.59 on 4 and 7 human | analisi/chiusura_27nov/primaria/{overall.csv,summary.json} (terra_zero: adjacent 0.833, ex | fisso |
| 123 | 617 | attempt, and separating them changes what the failure means. On the 617 pairs | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 125 | 0.05 | the corpus orders them at chance, $\gamma = -0.05$, while the two strongest | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 126 | 0.62, 0.61, 81 | reach $\gamma = 0.62$ and 0.61 and order correctly 81\% of the pairs they | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 128 | 65 | scale, where 65\% of the human consensus sits. An instrument asked to compare | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 131 | 0.73, 0.60, 0.86 | disagree, it matches the raters on 0.73 [0.60, 0.86] of the pairs it decides | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 132 | 0.93 | against a leave-one-out ceiling of 0.93, which still misses the preregistered | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 133 | 0.19, 0.10 | criterion by 0.19 where we had fixed 0.10. What sets it apart is how much it | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 134 | 0.66, 0.43 | settles: 0.66 of all separable pairs, against 0.43 for the best absolute | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 135 | 0.30 | configuration and 0.30 for the judge that labeled the corpus. Every comparison | docs/PREREGISTRAZIONE_STRUMENTO.md (disegno e soglie, congelate prima); | fisso |
| 146 | 42,190 | The judge labels all 42,190 pairs with a cost-efficient cascade: | docs/EVALUATION.md (pipeline); docs/CHARTER.md §5 (cascata) | fisso |
| 153 | 42,183, 42,190 | \rev{The pass closed 42,183 of the 42,190 pairs, excluding seven with no | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 154 | 1.73, 4 | parseable verdict, at a mean Accuracy of 1.73 of 4. | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 155 | 24 | Figure~ gives the 24 cells, where the main reading of the | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 157 | 1.48, 1.60, 2.12 | at 1.48 against 1.60 for generation and 2.12 for color editing, and the one the | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 158 | 59.6, 91.3 | model most often declines, at an execution rate of 59.6\% against 91.3\%. | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 159 | 2.48, 1.38, 1.39 | Scatter plots score highest at 2.48 and line and bar lowest, at 1.38 and 1.39, | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 160 | 1.56 | an ordering the preliminary study does not share. Three-shot scores 1.56 against | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 161 | 1.90, 16 | 1.90 on the same stimuli, while the 16 deletion pairs of the validation sample | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 162 | 2.88, 1.75, 58.0 | point the other way, 2.88 against 1.75. Routing follows: 58.0\% of the pairs | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 163 | 28.9 | fall in the tier the cascade rejects without review, 28.9\% go to a human review | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 164 | 13.1 | this paper does not run, and 13.1\% are accepted automatically.} | python paper/figures/make_fig_corpus.py (stampa ogni numero, dai due eval_report.csv del c | fisso |
| 169 | 400, 100 | Section~ on 400 deletion pairs, 100 per encoding, in | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 170 | 315, 363 | both orders. Zero-shot wins 315 of the 363 pairs the instrument decides, which | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 171 | 0.132, 0.101, 0.171 | leaves three-shot at 0.132 [0.101, 0.171], and it wins in all four encodings. | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 172 | 16, 400 | The opposite signal rested on 16 pairs and does not survive 400.} | python analisi_giudice_coppie.py analisi/giudice_coppie/regime_DELETE.jsonl | fisso |
| 175 | 58.0 | The 58.0\% above is what | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 178 | 3 | grade 3 to the definition the designers use in practice, a result that carries | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 179 | 32,294 | out the request and leaves minor collateral damage. On the 32,294 pairs the pass | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 180 | 24, 76.5 | reached before our credits ran out, which cover all 24 cells between 76.5\% and | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 181 | 76.6, 58.1, 24.9 | 76.6\%, the rejected share falls from 58.1\% to 24.9\%, and the same change | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 182 | 48 | doubles agreement with the designers on the 48 graded items, so it moves toward | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 184 | 75.1 | accepts almost nothing on its own and sends 75.1\% to review. Two independent | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 185 | 0.009 | passes of it sit 0.009 apart in total variation and reproduce the rejected share | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 186 | 0.2 | within 0.2 points, so neither figure rests on a single run.} | python confronta_etichette_corpus.py; python stabilita_judge_due_passate.py; | fisso |
| 195 | 42,190 | hand, both prompting regimes pooled; (b) and (c) the 42,190 pairs of the | paper/figures/make_fig_corpus.py (stampa ogni numero della didascalia) | fisso |
| 197 | 1,758 | analysis corpus graded by the judge, about 1,758 per cell. Deletion is the | paper/figures/make_fig_corpus.py (stampa ogni numero della didascalia) | fisso |
| 210 | 21,096, 12 | The comparison is paired by identifier over 21,096 pairs and 12 cells, about | python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero; python ana | fisso |
| 211 | 1,758 | 1,758 per cell, and Figure~ puts the bare request, the CAF arm and | python ablation_run.py --arm exec --manifest corpus_manifest.csv --method zero; python ana | fisso |
| 218 | 12, 1,758 | \caption{\rev{The CAF arm on the 12 zero-shot design cells, about 1,758 paired | paper/figures/make_fig_ablation_heatmap.py <- analisi/ablation_corpus_corretto/per_cella.c | fisso |
| 223 | 0.25, 95 | clipped at 0.25 with open ends; bold marks the cells whose 95\% interval | paper/figures/make_fig_ablation_heatmap.py <- analisi/ablation_corpus_corretto/per_cella.c | fisso |
| 228 | 0.001, 0.014 | \rev{Over the whole arm the clauses change Accuracy by $-0.001 \pm 0.014$, | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 230 | 0.022, 0.025, 0.015, 0.028 | their intervals as well, $+0.022 \pm 0.025$ for generation, $-0.015 \pm 0.028$ | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 231 | 0.010, 0.020 | for color editing and $-0.010 \pm 0.020$ for deletion. Four of the twelve cells | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 233 | 0.138, 0.085 | gains 0.138 on scatter plots and generation gains 0.085 on pie charts, while | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 234 | 0.233, 0.056 | color editing loses 0.233 on line charts and deletion loses 0.056 on pie charts. | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 236 | 0.068, 1.434 | aggregate at $-0.068$ with a single cell falling 1.434, and that arm measured a | python componi_braccio_corretto.py --bracci exec --totale 0 --write; python | fisso |
| 244 | 1.4, 100 | acts on 1.4 more pairs per 100, an interval that excludes zero, and the gain is | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 245 | 2.2, 100 | largest where the paper measures the hardest operation: 2.2 more per 100 on | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 246 | 1.2 | deletion and 1.2 on color editing. The share of pairs the cascade accepts falls | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 247 | 0.6 | by 0.6 points, which is also outside its interval, so the clauses buy execution | analisi/ablation_corpus_corretto/risultati_caf.csv (esecuzione ed esito per | fisso |
| 254 | 0.014 | \rev{Choosing the cells in advance, on one half of the corpus, gains $+0.014$ | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; | fisso |
| 255 | 16, 200 | on the other half, a value one random cell reaches in 16 of 200 draws, so on | python ablation_selettivo.py -> analisi/ablation_corpus/selettivo.csv; | fisso |
| 267 | 300, 12 | generated, judged with the same configuration: 300 pairs over the 12 cells for | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 268 | 0.087, 0.116, 200 | the first arm, where drift is $+0.087 \pm 0.116$, and 200 over the eight | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 269 | 0.060, 0.161 | regenerated cells for the corrected one, where it is $-0.060 \pm 0.161$ with no | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 270 | 0.242, 0.163 | cell excluding zero. On the three-shot regime it returns $+0.242 \pm 0.163$, | python ablation_run.py --arm drift (analisi/deriva_27nov/{zero,three}) poi | fisso |
| 281 | 100, 0.452, 0.401 | 100 pairs per cell in both orders. It reads editing as flat, 0.452 [0.401, | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 282 | 0.504 | 0.504] for the clauses against the bare request, and deletion as flat too, | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 283 | 0.480, 0.429, 0.532 | 0.480 [0.429, 0.532], the direction the local judge also gives. It prices the | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 284 | 0.312, 0.250, 0.382 | contradiction we removed: the earlier arm sits at 0.312 [0.250, 0.382] on the | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 285 | 49, 36, 77 | same cells, winning none of the 49 scatter pairs it decides against 36 of 77 | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_v2_EDIT.jsonl | fisso |
| 294 | 0.614 | instrument puts the clause set above the bare request on generation, 0.614 | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 295 | 0.561, 0.664, 400, 76 | [0.561, 0.664] over 400 pairs, an interval above the even split, winning 76 of | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 296 | 95 | 95 pie pairs. That arm carries a target reference, which the corrected rule | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 299 | 216 | study lacks, since our credits ended first; on the 216 gold pairs dropping the | python analisi_giudice_coppie.py analisi/giudice_coppie/caf_difettoso_GENERATE.jsonl; | fisso |
| 307 | 216 | \rev{The corpus arm measures the clause set as a block. On the 216 zero-shot | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 309 | 005 | Control clauses, the same clauses plus CAP-005, and the Fix loop of | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 311 | 3 | Accuracy 3 within three rounds. Avoid is evaluated with people in | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 315 | 209, 216 | color, and 209 of the 216 requests carry a safeguard sentence authorizing an | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 316 | 005 | untouched chart, which is what CAP-005 contradicts.} | docs/PROTOCOLLO_ABLATION_CAF.md sez. 12 e 14; python ablation_caf.py --arm control exec; a | fisso |
| 321 | 0.074, 0.139 | is compatible with zero for both, $+0.074 \pm 0.139$ for Control and | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 322 | 0.023, 0.152, 005 | $+0.023 \pm 0.152$ once CAP-005 is added. Under the earlier target rule it hid | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 323 | 0.333, 0.260 | a gain on generation of $0.333 \pm 0.260$ against a loss on color editing of | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 324 | 0.292, 0.330, 0.014, 0.224 | $0.292 \pm 0.330$; corrected, both move to the middle, $-0.014 \pm 0.224$ and | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 325 | 0.028, 0.289 | $+0.028 \pm 0.289$, so that pair of effects belonged to the rule. What survives | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 326 | 0.208, 0.201 | is deletion, where Control gains $\mathbf{+0.208 \pm 0.201}$ on prompts the | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 327 | 005 | correction leaves untouched. CAP-005 names its price there too: it lifts | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 328 | 70.4, 73.6, 1.903 | execution on editing from 70.4\% to 73.6\% while taking deletion from 1.903 to | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 329 | 1.736 | 1.736, so the clause buys action and pays for it where the action is a | python componi_braccio_corretto.py --bracci control,exec --totale 216 --write; python pape | fisso |
| 338 | 2.014, 2.000, 2.051, 2.014 | the arm from 2.014 to 2.000, 2.051, and 2.014. The cumulative share of items | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 339 | 24.5 | that reach the acceptance threshold and leave the loop grows from 24.5\% to | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 340 | 34.3 | 34.3\%, and the paired difference between the first and the last round is | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 341 | 0.000, 0.104 | $+0.000 \pm 0.104$: the loop redistributes grades without raising their mean, | python ablation_fix_loop.py -> analisi/e1_fix_loop/traiettorie.csv; docs/PROTOCOLLO_ABLATI | fisso |
| 344 | 413 | Reading the 413 individual corrections separates the cases: a deletion item | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 345 | 0.131, 0.090, 107 | corrected for a layout defect loses $0.131 \pm 0.090$ on 107 corrections, while | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 346 | 0.194, 0.191 | a color editing item corrected for over-generation gains $0.194 \pm 0.191$ on | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 347 | 31 | 31. The prescription that fires most often is the one that hurts, a property of | docs/PROTOCOLLO_ABLATION_CAF.md sez. 21.2 (413 correzioni, per famiglia e operazione) | fisso |
| 369 | 4, 4 | Table~ . The accepted result scores 4 of 4 with CAF for all | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 370 | 4, 3, 1 | three, against 4, 3, and 1 in the baseline, and the two participants | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 375 | 52.5 | followed in three of the four warnings it raised, and the SUS scores are 52.5, | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |
| 376 | 90.0, 90.0 | 90.0, and 90.0. None predicted deletion as the operation most likely to fail, | python studio_gui_summary.py -> analisi/studio_gui/{per_partecipante.csv,sus.csv}, paper/t | fisso |

## 07_discussion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 19 | 0.16, 0.50 | reproduces the crowd consensus at QWK 0.16 against a human ceiling of 0.50, and | i numeri di questo paragrafo sono quelli della Sez. 6.1, analisi/chiusura_27nov/primaria/ | fisso |
| 22 | 0.35 | people themselves agree, at $\alpha = 0.35$, so part of the gap belongs to the | i numeri di questo paragrafo sono quelli della Sez. 6.1, analisi/chiusura_27nov/primaria/ | fisso |
| 48 | 1.4 | model does, not how well it is graded for doing it: it acts on 1.4 more pairs | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 50 | 100, 2.2 | per 100 and on 2.2 more in deletion, while Accuracy over the corpus stays at | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 51 | 0.001, 0.014 | $-0.001 \pm 0.014$, and two of the twelve cells lose, color editing on line | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 52 | 0.233 | charts by 0.233. An instruction to act is therefore worth having where the | i numeri di questo paragrafo sono quelli della Sez. 6.3, analisi/ablation_corpus_corretto/ | fisso |
| 75 | 48, 96 | Human labels reached 48 of the 96 pooled gold pairs, | crowd_app/config.py (POOL_SIZE = 96, TARGET_JUDGMENTS = 5); docs/DECISIONE_CROWD.md; anali | alla chiusura |
| 95 | 69, 41 | count of the source chart, and a recheck of 69 pool pairs found 41 where that number | docs/COVARIATE_CORPUS.md; analisi/covariate_pairs.csv; pool_conteggi_n.csv; docs/PROTOCOLL | fisso |
| 97 | 209, 216 | 209 of the 216 ablation requests and leaves its own effect unmeasurable here.} | docs/COVARIATE_CORPUS.md; analisi/covariate_pairs.csv; pool_conteggi_n.csv; docs/PROTOCOLL | fisso |
| 104 | 003 | material, and one residue stays, since SPC-003 still guards an empty set when | ablation_caf.py (element_of); ablation_selftest.py (C1-C4, I5 7032 su 21100); | fisso |
| 110 | 216 | and the color clause never fires on these 216 items.} | docs/AUDIT_CAF.md; python audit_avoid.py; analisi/ablation/control_prompts.csv | fisso |
| 119 | 39 | Its empirical closure rests on 39 texts, and the | python codifica_doppia.py --confronta; docs/VALIDAZIONE_CROWD.md §4.4 | alla chiusura |

## 08_conclusion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 22 | 42,190 | 42,190 before/after pairs coded with a taxonomy of eight error families, where | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 23 | 1.48, 4 | deletion is the hardest operation at 1.48 of 4, for the judge and for the crowd. | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 24 | 23 | We proposed CAF, 23 identifier-coded rules that bound | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 26 | 21,096 | on 21,096 pairs of the same corpus, paired by item: they leave Accuracy where it | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 27 | 0.001, 0.014, 1.4, 100 | was, at $-0.001 \pm 0.014$, and make the model act on 1.4 more pairs per 100, | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |
| 28 | 2.2 | with the largest gain on deletion at 2.2. Two of the twelve design cells gain | ogni numero di questo paragrafo e' quello della Sez. 6, con la stessa stringa | fisso |


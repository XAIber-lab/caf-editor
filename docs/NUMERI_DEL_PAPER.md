# Numeri del paper

Generato da `python numeri_paper.py --audit`. Una riga per frase del paper che
contiene numeri, con la fonte dichiarata nel `.tex` col commento `% source:`.
Serve a due cose: sapere che cosa si rompe quando arrivano i dati della crowd, e
passare il controllo finale (nessun numero senza fonte).

Frasi con numeri: **102**. Senza fonte dichiarata: **0**.

Stato: *fisso* = il numero non cambia piu'; *alla chiusura* = si rigenera dopo la
chiusura della crowd; *senza fonte* = da sistemare prima della submission.

## 00_abstract.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 62 | 23 | To address these issues, we present CAF (Control, Avoid, Fix), a framework of 23 identifier-coded rules | build_recap.py -> bulk_runs/_recap/recap_outputs.csv | fisso |
| 67 | 42,190 | and four chart encodings: a manually graded study and a corpus of 42,190 | build_recap.py -> bulk_runs/_recap/recap_outputs.csv | fisso |
| 70 | 29 | coded with a taxonomy of eight error families and 29 subtypes. | crowd_app/taxonomy.py | fisso |

## 01_introduction.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 58 | 2.0 | tasks: a manually evaluated study of \texttt{Gemini 2.0 Flash} and a scaled | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 59 | 1.5, 42,190 | study of \texttt{gpt-image-1.5} with 42,190 balanced before/after pairs, | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |

## 02_related_work.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 109 | 26.4, 114, 432 | same judge disagree on 26.4\% of the PASS/FAIL outcomes (114 of 432). | gold_eval_v3_nofewshot/ vs gold_eval_v3_fewshot/ (prompt v3), confronto_giudici/coppie.csv | fisso |

## 03_design_process.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 14 | 42,190 | automated and scaled to a larger frontier model, producing a corpus of 42,190 | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; docs/CHARTER.md §5 | fisso |
| 27 | 2.0 | We first investigated the editing capabilities of \texttt{Gemini 2.0 Flash} (image | paper/BLUEPRINT.md (terminologia della tesi), docs/TESI_MARTINO.md | fisso |
| 31 | 24 | scatter), and two prompting regimes, for 24 design cells. \rev{In the zero-shot | paper/BLUEPRINT.md (terminologia della tesi), docs/TESI_MARTINO.md | fisso |
| 38 | 11 | \rev{The stimuli were 11 charts of increasing cardinality and complexity (three | fewshot_pack/annotations_items.csv (image_id, n_tests); docs/GEMINI_EXPERIMENT.md §1 | fisso |
| 39 | 6, 12 | per encoding, two for scatter), each edited with 6--12 repeated generations per | fewshot_pack/annotations_items.csv (image_id, n_tests); docs/GEMINI_EXPERIMENT.md §1 | fisso |
| 45 | 1, 4 | work: \textbf{Accuracy}, an ordinal scale from 1 (\textsc{bad}) to 4 | docs/GEMINI_EXPERIMENT.md §2 | fisso |
| 57 | 2.0 | \caption{Mean Accuracy of \texttt{Gemini 2.0 Flash} in the preliminary study, | paper/figures/make_fig_gemini.py <- fewshot_pack/annotations_items.csv | fisso |
| 65 | 2.00, 3.23, 2.95 | mean Accuracy 2.00 against 3.23 for \textsc{generate} and 2.95 for color change | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 66 | 22, 11 | (22 gradings per operation, from 11 stimuli in two regimes), and the lowest | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 67 | 1.33 | cell is \textsc{delete} on bar charts at 1.33. | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 70 | 2.76, 2.70 | scored 2.76 against 2.70 for zero-shot overall, and lower on \textsc{generate} | make_fig_gemini.py; annotations_items.csv, colonna "summary" | fisso |
| 71 | 3.18, 3.27 | (3.18 against 3.27). The annotations attribute this to the conversation | make_fig_gemini.py; annotations_items.csv, colonna "summary" | fisso |
| 74 | 2.73, 2.94, 0.21 | Third, a post-generation Fix step raised item Accuracy from 2.73 to 2.94 (+0.21 | make_fig_gemini.py ("Fix: 2.73 -> 2.94 (+0.21), 9/33 improved, 0 regressed") | fisso |
| 75 | 1, 4, 9, 33 | on the 1--4 scale), with 9 of the 33 items improving and none regressing. On a | make_fig_gemini.py ("Fix: 2.73 -> 2.94 (+0.21), 9/33 improved, 0 regressed") | fisso |
| 90 | 2.0 | (\texttt{Gemini 2.0 Flash}); each panel shows the chart before and after the | paper/figures/make_fig_taxonomy.py <- fewshot_pack/fewshot_examples.json (BAD exemplars) | fisso |
| 114 | 29, 17 | The families contain 29 subtypes, extended from the 17 of the preliminary | docs/TASSONOMIA_ERRORI.md "In sintesi", §3.1, §3.2; crowd_app/taxonomy.py (SUBTYPE_CODES = | fisso |
| 133 | 3 | confirmation at scale. We therefore replicated the same $3\times4\times2$ | docs/EXPERIMENT.md sez. 2 (pool e manifest, seed 42, slice disgiunte) | fisso |
| 134 | 3, 4, 2, 1.5 | design (3 operations, 4 chart encodings, 2 prompting regimes) with \texttt{gpt-image-1.5}, fully automated. Source charts come from the | docs/EXPERIMENT.md sez. 2 (pool e manifest, seed 42, slice disgiunte) | fisso |
| 142 | 134,842, 44,265, 41,874, 7,001, 41,702 | 134,842 chart images (44,265 bar, 41,874 line, 7,001 pie, 41,702 scatter). | docs/EXPERIMENT.md sez. 2 (pool e manifest, seed 42, slice disgiunte) | fisso |
| 147 | 24 | encodings are populated well enough to fill the 24 design cells from disjoint | docs/EXPERIMENT.md sez. 2 (pool e manifest, seed 42, slice disgiunte) | fisso |
| 167 | 42,190 | The two sequential production runs yielded 42,190 successful before/after pairs | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 168 | 1,755, 1,759, 7,090 | balanced by design cell (1,755--1,759 pairs per cell), drawn from 7,090 unique | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 175 | 1, 4 | replicates the human rubric (Accuracy 1--4 plus the eight family labels), and | docs/GEMINI_EXPERIMENT.md 4 (rubrica e otto famiglie); crowd_app/taxonomy.py The | fisso |

## 04_caf_framework.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 14 | 22 | visualization mockups reliable enough for iterative design. \rev{Of these, 22 | caf_engine/rules.py (23 regole: 12 Control, 6 Avoid, 5 Fix); python -m caf_engine.selftest | fisso |
| 35 | 005 | the way each rule acts in the platform. \rev{CAP-005 is the clause introduced | paper/tables/make_tab_caf.py <- caf_engine/rules.py, fix.py | fisso |
| 45 | 001 | (specificity and precision of target), such as SPC-001, addressing the target | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 47 | 001 | precision), such as CNA-001, specifying exact attribute values, for example | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 49 | 001 | CAP-001, an explicit limitation clause stating that only the requested change | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 50 | 001 | may be applied; and \textbf{QOT} (output quality), such as QOT-001, mandating | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 67 | 001 | as ``focus on'' or ``improve'' (AVA-001), actions left implicit, such as a | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 68 | 002 | legend update that the model will not infer (AVA-002), and generic aesthetic | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 69 | 003 | keywords such as ``minimal'' or ``detailed'' (AVA-003). \textbf{CBE} | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 71 | 001 | as ``like the other one'' (CBE-001), wording that implicitly invites the | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 72 | 002, 003 | removal of text (CBE-002), and over-simplification keywords (CBE-003). In the | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 85 | 001 | comparison), such as VVC-001, normalizes the canvas and compares element sizes | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 87 | 001 | verification), such as TCV-001, compares the output text (axes, labels, legend) | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 89 | 001 | as RAC-001, re-adds or repairs damaged elements, for example a lost legend, in | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 114 | 001 | correction, the normalization of the canvas to its original size (VVC-001), | gui_worktree/cafstudio/caf/fix.py (FIX_MAP, proposals); make_tab_caf.py ("8 families, 9 co | fisso |
| 120 | 001, 001 | wrong hue (family ) maps to SPC-001 plus CNA-001 on the | docs/GEMINI_EXPERIMENT.md §5 (pattern errore -> regola: INC_WHP -> SPC-001+CNA-001 / AVA-0 | fisso |
| 121 | 001 | Control side and AVA-001 on the Avoid side. | docs/GEMINI_EXPERIMENT.md §5 (pattern errore -> regola: INC_WHP -> SPC-001+CNA-001 / AVA-0 | fisso |
| 127 | 001 | study maps that family to CAP-001, which forbids changes beyond the requested | docs/AUDIT_CAF.md §4 (colonna "prevenuta da (Control)" vuota per NOACT) | fisso |
| 130 | 119, 432 | model to touch nothing, and the self-hosted judge marks 119 of the 432 gold | docs/AUDIT_CAF.md §4 (colonna "prevenuta da (Control)" vuota per NOACT) | fisso |
| 134 | 005 | \rev{We therefore add one Control clause, CAP-005 Execution Mandate: the | caf_engine/rules.py (CAP-005, 20 nov 2026); docs/PROTOCOLLO_ABLATION_CAF.md §10 | fisso |
| 157 | 1, 4 | (Accuracy 1--4 plus family labels); if the result is below the acceptance | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10) | fisso |

## 05_gui.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 118 | 11 | turns it into a bounded prompt of 11 clauses, which the preview under the | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 120 | 4, 4 | , both scored 4 of 4 with no family flagged, and the designer accepts one. | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 122 | 3, 4 | is hardest: here the two variants separate, one scored 3 of 4 with a layout | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 123 | 2, 4 | flag and the other 2 of 4 with a color flag as well, so the choice the panel | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |
| 125 | 001 | first, RAC-001, redistributes the spacing (c), and that mockup goes to the | analisi/workflow_figura/session.json (3 avvisi AVA-001, 11 clausole, 4/4 e 4/4 sul | fisso |

## 06_evaluation.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 19 | 42,190 | measurement instrument; (b) the labeling of the full 42,190-pair corpus with | build_recap.py -> bulk_runs/_recap/recap_outputs.csv (set di analisi) | fisso |
| 27 | 432, 18 | \textbf{Gold set.} We froze a validation sample of 432 pairs, 18 per design | sample_gold.py -> gold_manifest.csv (seed 42, 18 bin di quantile su total_elements); docs/ | fisso |
| 28 | 1.0 | cell (about 1.0\% of the analysis corpus), stratified by encoding, operation, | sample_gold.py -> gold_manifest.csv (seed 42, 18 bin di quantile su total_elements); docs/ | fisso |
| 40 | 32, 32 | image, the rater marks the affected area with a brush, stored as a 32 by 32 | crowd_app/taxonomy.py (PAINTABLE_CODES = 7 famiglie), crowd_app/config.py (MASK_GRID = 32) | fisso |
| 41 | 1, 4 | mask. An overall Accuracy grade on the 1--4 scale and an optional comment close | crowd_app/taxonomy.py (PAINTABLE_CODES = 7 famiglie), crowd_app/config.py (MASK_GRID = 32) | fisso |
| 50 | 12 | \textbf{Raters and assignment.} \rev{Each rater judges a block of 12 pairs, one | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, ATTENTION | alla chiusura |
| 54 | 13, 12 | sees 13 items, and the 12 pairs of the block are the ones that enter the | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, ATTENTION | alla chiusura |
| 55 | 40, 480, 96 | analysis. The design targets five judgments per pair. With 40 raters the 480 judgments cover a pool of 96 | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, ATTENTION | alla chiusura |
| 58 | 24 | The pool order interleaves the 24 design cells with a fixed seed, so every | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 59 | 48 | prefix of the pool is balanced, and the pool opens in two stages of 48 pairs. | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 60 | 20 | If recruitment stops at 20 raters, the first stage is complete, with five | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 61 | 48 | judgments on each of its 48 pairs. | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 78 | 29 | base block is 29 minutes.} | crowd_app/app.py (schema demographics/responses: seconds, vw, touch; raters.src); config.p | fisso |
| 96 | 16 | 16 exemplars derived from the expert annotations of the preliminary study, | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 99 | 30, 4 | (Qwen3-VL-30B-A3B-Instruct, AWQ 4-bit quantization) served with vLLM on a | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 100 | 5090, 32, 0 | single RTX 5090 GPU (32 GB), temperature 0, frozen checkpoint. | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 107 | 432 | \caption{The six judge configurations on the same 432 gold pairs, before any | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 108 | 30, 4 | human label. Local is Qwen3-VL-30B-A3B-Instruct, AWQ 4-bit, self-hosted; luna | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 109 | 5.6, 5.6 | and terra are gpt-5.6-luna and gpt-5.6-terra. Acc.\ is the mean ordinal | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 111 | 4 | share the judge reports as executed, $=$4 the count awarded the top score, and | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 118 | 432 | six configurations graded all 432 gold pairs, the self-hosted judge in both | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 121 | 0.42, 0.62, 96.5 | between 0.42 and 0.62 with each other and agree on the binary outcome for 96.5 | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 122 | 98.1 | to 98.1\% of the pairs. The self-hosted judge stands apart from that group, at | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 123 | 0.13, 0.24, 0.06, 0.10 | 0.13 to 0.24 against the commercial runs zero-shot and at 0.06 to 0.10 with | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 124 | 0.44 | exemplars, while its own two regimes reach 0.44. Over all six configurations | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 125 | 0.33, 0.06 | Krippendorff's alpha is 0.33 on the ordinal scale and 0.06 on the binary | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 127 | 4, 51, 132, 3, 32 | scale: Accuracy 4 grows from 51 pairs to 132 while Accuracy 3 falls from 32 to | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 128 | 11 | 11.} | python confronto_giudici.py (six --judge, one per configuration) -> confronto_giudici/{sum | fisso |
| 142 | 42,190 | The validated judge then labels all 42,190 pairs with a cost-efficient cascade: | docs/EVALUATION.md (pipeline); docs/CHARTER.md §5 (cascata) | fisso |
| 155 | 216, 18 | participants, on the 216 zero-shot pairs of the gold set (18 per combination of | python ablation_caf.py --arm control exec -> analisi/ablation/{control,exec}_prompts.csv | fisso |
| 160 | 005 | manifest. The execution arm adds CAP-005 and differs from the Control arm by | python ablation_caf.py --arm control exec -> analisi/ablation/{control,exec}_prompts.csv | fisso |
| 174 | 005 | precision of color attributes stays unmeasured on this material. CAP-005 | python ablation_caf.py --arm control exec -> analisi/ablation/{control,exec}_prompts.csv | fisso |
| 175 | 216 | enters all 216 items of the execution arm.} | python ablation_caf.py --arm control exec -> analisi/ablation/{control,exec}_prompts.csv | fisso |
| 178 | 140, 216 | 140 of the 216 requests the generator added a safeguard sentence that | analisi/ablation/exec_prompts.csv (140 base_request con la clausola di salvaguardia, 70 DE | fisso |
| 180 | 005 | identified, and CAP-005 forbids that outcome. The two groups are | analisi/ablation/exec_prompts.csv (140 base_request con la clausola di salvaguardia, 70 DE | fisso |
| 181 | 140 | reported apart: the 140 requests where the clause contradicts the safeguard, | analisi/ablation/exec_prompts.csv (140 base_request con la clausola di salvaguardia, 70 DE | fisso |
| 182 | 76, 72 | and the 76 where it stands alone, 72 of them edit requests, since the | analisi/ablation/exec_prompts.csv (140 base_request con la clausola di salvaguardia, 70 DE | fisso |
| 185 | 216 | \rev{The three arms that need no judge have been generated: 216 items for | python ablation_run.py -> analisi/ablation/{control,exec,drift}_results.csv; docs/registro | fisso |
| 186 | 216, 36 | Control, 216 for the execution arm and 36 for the drift control, with the | python ablation_run.py -> analisi/ablation/{control,exec,drift}_results.csv; docs/registro | fisso |

## 07_discussion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 26 | 96, 432 | \rev{First, the validation sample. Human labels cover 96 of the 432 gold pairs, | crowd_app/config.py (POOL_SIZE = 96, TARGET_JUDGMENTS = 5); docs/DECISIONE_CROWD.md | alla chiusura |
| 35 | 73.6 | of the same model agree on PASS/FAIL for 73.6\% of gold pairs, and repeated | gold_eval_v3_nofewshot/ vs gold_eval_v3_fewshot/ (evaluate_outputs.py --gold, prompt v3),  | fisso |
| 36 | 16, 15 | calls with identical settings can differ: 16 calls on one pair returned 15 | gold_eval_v3_nofewshot/ vs gold_eval_v3_fewshot/ (evaluate_outputs.py --gold, prompt v3),  | fisso |
| 41 | 4, 30 | beside the human alpha. The 4-bit AWQ quantization of the 30B judge was | docs/BOX_GUIDE.md; docs/DIARIO.md 2026-07-14 (scelta AWQ vs FP8) | fisso |
| 42 | 32 | dictated by the 32 GB VRAM budget of a single consumer GPU, and the full | docs/BOX_GUIDE.md; docs/DIARIO.md 2026-07-14 (scelta AWQ vs FP8) | fisso |
| 50 | 36 | eight months later, so a drift control regenerates 36 pairs at the bare request | docs/PROTOCOLLO_ABLATION_CAF.md section 6; analisi/ablation/drift_results.csv | fisso |
| 59 | 69, 41 | count of the source chart; a manual recheck of 69 pool pairs found 41 where | docs/COVARIATE_CORPUS.md; analisi/covariate_pairs.csv; pool_conteggi_n.csv | fisso |
| 70 | 216 | 216 ablation items does.} | docs/AUDIT_CAF.md; python audit_avoid.py; analisi/ablation/control_prompts.csv | fisso |


# Numeri del paper

Generato da `python numeri_paper.py --audit`. Una riga per frase del paper che
contiene numeri, con la fonte dichiarata nel `.tex` col commento `% source:`.
Serve a due cose: sapere che cosa si rompe quando arrivano i dati della crowd, e
passare il controllo finale (nessun numero senza fonte).

Frasi con numeri: **99**. Senza fonte dichiarata: **2**.

Stato: *fisso* = il numero non cambia piu'; *alla chiusura* = si rigenera dopo la
chiusura della crowd; *senza fonte* = da sistemare prima della submission.

## 00_abstract.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 60 | 22 | We present CAF (Control, Avoid, Fix), a framework of 22 identifier-coded rules | build_recap.py -> bulk_runs/_recap/recap_outputs.csv | fisso |
| 66 | 42,190 | and four chart encodings: a manually graded study and a corpus of 42,190 | build_recap.py -> bulk_runs/_recap/recap_outputs.csv | fisso |
| 69 | 29 | coded with a taxonomy of eight error families and 29 subtypes. | crowd_app/taxonomy.py | fisso |

## 01_introduction.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 59 | 2.0 | tasks: a manually evaluated study of \texttt{Gemini 2.0 Flash} and a scaled | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 60 | 1.5, 42,190 | study of \texttt{gpt-image-1.5} with 42,190 balanced before/after pairs, | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |
| 76 | 216 | 216 gold pairs, protocol in docs/PROTOCOLLO\_ABLATION\_CAF.md, to be | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; set di analisi: docs/CHARTER.md §5 | fisso |

## 02_related_work.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 113 | 19.4, 84, 432 | same judge disagree on 19.4\% of the PASS/FAIL outcomes (84 of 432). | gold_eval/ vs gold_eval_nofewshot/ (judge prompt v2); same base as the 80.6% of Sec. 6.1 | fisso |
| 122 | 14 | entry of -14, all still to verify).} | gold_eval/ vs gold_eval_nofewshot/ (judge prompt v2); same base as the 80.6% of Sec. 6.1 | fisso |

## 03_design_process.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 14 | 42,190 | automated and scaled to a larger frontier model, producing a corpus of 42,190 | build_recap.py -> bulk_runs/_recap/recap_outputs.csv; docs/CHARTER.md §5 | fisso |
| 26 | 2.0 | We first probed the editing capabilities of \texttt{Gemini 2.0 Flash} (image | paper/BLUEPRINT.md (terminologia della tesi), docs/TESI_MARTINO.md | fisso |
| 30 | 24 | scatter), and two prompting regimes, for 24 design cells. \rev{In the zero-shot | paper/BLUEPRINT.md (terminologia della tesi), docs/TESI_MARTINO.md | fisso |
| 37 | 11 | \rev{The stimuli were 11 charts of increasing cardinality and complexity (three | fewshot_pack/annotations_items.csv (image_id, n_tests); docs/GEMINI_EXPERIMENT.md §1 | fisso |
| 38 | 6, 12 | per encoding, two for scatter), each edited with 6--12 repeated generations per | fewshot_pack/annotations_items.csv (image_id, n_tests); docs/GEMINI_EXPERIMENT.md §1 | fisso |
| 44 | 1, 4 | work: \textbf{Accuracy}, an ordinal scale from 1 (\textsc{bad}) to 4 | docs/GEMINI_EXPERIMENT.md §2 | fisso |
| 56 | 2.0 | \caption{Mean Accuracy of \texttt{Gemini 2.0 Flash} in the preliminary study, | paper/figures/make_fig_gemini.py <- fewshot_pack/annotations_items.csv | fisso |
| 64 | 2.00, 3.23, 2.95 | mean Accuracy 2.00 against 3.23 for \textsc{generate} and 2.95 for color change | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 65 | 22, 11 | (22 gradings per operation, from 11 stimuli in two regimes), and the lowest | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 66 | 1.33 | cell is \textsc{delete} on bar charts at 1.33. | paper/figures/make_fig_gemini.py (stampa ogni numero); docs/GEMINI_EXPERIMENT.md §3 | fisso |
| 69 | 2.76, 2.70 | scored 2.76 against 2.70 for zero-shot overall, and lower on \textsc{generate} | make_fig_gemini.py; annotations_items.csv, colonna "summary" | fisso |
| 70 | 3.18, 3.27 | (3.18 against 3.27). The annotations attribute this to the conversation | make_fig_gemini.py; annotations_items.csv, colonna "summary" | fisso |
| 73 | 2.73, 2.94, 0.21 | Third, a post-generation Fix step raised item Accuracy from 2.73 to 2.94 (+0.21 | make_fig_gemini.py ("Fix: 2.73 -> 2.94 (+0.21), 9/33 improved, 0 regressed") | fisso |
| 74 | 1, 4, 9, 33 | on the 1--4 scale), with 9 of the 33 items improving and none regressing. On a | make_fig_gemini.py ("Fix: 2.73 -> 2.94 (+0.21), 9/33 improved, 0 regressed") | fisso |
| 100 | 29, 17 | The families contain 29 subtypes, extended from the 17 of the preliminary | docs/TASSONOMIA_ERRORI.md "In sintesi", §3.1, §3.2; crowd_app/taxonomy.py (SUBTYPE_CODES = | fisso |
| 115 | 7 | (docs/TASSONOMIA\_ERRORI.md §7).} | docs/TASSONOMIA_ERRORI.md "In sintesi", §3.1, §3.2; crowd_app/taxonomy.py (SUBTYPE_CODES = | fisso |
| 124 | 2.0 | (\texttt{Gemini 2.0 Flash}); each panel shows the chart before and after the | paper/figures/make_fig_taxonomy.py <- fewshot_pack/fewshot_examples.json (BAD exemplars) | fisso |
| 133 | 3 | confirmation at scale. We therefore replicated the same $3\times4\times2$ | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 134 | 1.5 | design with \texttt{gpt-image-1.5}, fully automated. Source charts come from the | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 142 | 134,842, 44,265, 41,874, 7,001, 41,702 | 134,842 chart images (44,265 bar, 41,874 line, 7,001 pie, 41,702 scatter). | dataset_cleaner.py (filtro su task1 chart_type di CHART-Synthetic); docs/EXPERIMENT.md §2 | fisso |
| 157 | 42,190 | The two sequential production runs yielded 42,190 successful before/after pairs | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 158 | 1,755, 1,759, 7,090 | balanced by design cell (1,755--1,759 pairs per cell), drawn from 7,090 unique | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 164 | 5.2 | active (docs/TASSONOMIA\_ERRORI.md §5.2).} | build_recap.py -> bulk_runs/_recap/recap_outputs.csv e recap_coverage.csv; ricontrollato i | fisso |
| 168 | 1, 4 | replicates the human rubric (Accuracy 1--4 plus the eight family labels), and | docs/GEMINI_EXPERIMENT.md 4 (rubrica e otto famiglie); crowd_app/taxonomy.py The | fisso |

## 04_caf_framework.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 29 | 11 | \caption{The CAF rule catalog: 11 Control, six Avoid, and five Fix rules, with | paper/tables/make_tab_caf.py <- gui_worktree/cafstudio/caf/rules.py, fix.py | fisso |
| 39 | 001 | (specificity and precision of target), such as SPC-001, addressing the target | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 41 | 001 | precision), such as CNA-001, specifying exact attribute values, for example | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 43 | 001 | CAP-001, an explicit limitation clause stating that only the requested change | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 44 | 001 | may be applied; and \textbf{QOT} (output quality), such as QOT-001, mandating | gui_worktree/cafstudio/caf/control.py, rules.py; paper/tables/make_tab_caf.py ("parameteri | fisso |
| 62 | 001 | as ``focus on'' or ``improve'' (AVA-001), actions left implicit, such as a | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 63 | 002 | legend update that the model will not infer (AVA-002), and generic aesthetic | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 64 | 003 | keywords such as ``minimal'' or ``detailed'' (AVA-003). \textbf{CBE} | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 66 | 001 | as ``like the other one'' (CBE-001), wording that implicitly invites the | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 67 | 002, 003 | removal of text (CBE-002), and over-simplification keywords (CBE-003). In the | gui_worktree/cafstudio/caf/avoid.py (liste e funzione lint); docs/TESI_MARTINO.md §1, Tabe | fisso |
| 81 | 001 | comparison), such as VVC-001, normalizes the canvas and compares element sizes | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 83 | 001 | verification), such as TCV-001, compares the output text (axes, labels, legend) | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 85 | 001 | as RAC-001, re-adds or repairs damaged elements, for example a lost legend, in | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 91 | 3, 001 | (docs/AUDIT\_CAF.md §3): VVC-001 compares the canvas and not the single | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 92 | 002 | elements, VVC-002 is a follow-up prompt and not a selection among variants, | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 93 | 001 | TCV-001 has no OCR behind it. Align the definitions with the platform, or | docs/GEMINI_EXPERIMENT.md §5 (FIX); docs/CHARTER.md §6 | fisso |
| 114 | 001 | correction, the normalization of the canvas to its original size (VVC-001), | gui_worktree/cafstudio/caf/fix.py (FIX_MAP, proposals); make_tab_caf.py ("8 families, 9 co | fisso |
| 120 | 001, 001 | wrong hue (family ) maps to SPC-001 plus CNA-001 on the | docs/GEMINI_EXPERIMENT.md §5 (pattern errore -> regola: INC_WHP -> SPC-001+CNA-001 / AVA-0 | fisso |
| 121 | 001 | Control side and AVA-001 on the Avoid side. | docs/GEMINI_EXPERIMENT.md §5 (pattern errore -> regola: INC_WHP -> SPC-001+CNA-001 / AVA-0 | fisso |
| 125 | 001, 002, 002 | to CAP-001, AVA-002 and VVC-002, while the audit of the clauses | docs/GEMINI_EXPERIMENT.md §5 (pattern errore -> regola: INC_WHP -> SPC-001+CNA-001 / AVA-0 | fisso |
| 126 | 4 | (docs/AUDIT\_CAF.md §4) finds that no Control clause tells the model that the | docs/GEMINI_EXPERIMENT.md §5 (pattern errore -> regola: INC_WHP -> SPC-001+CNA-001 / AVA-0 | fisso |
| 127 | 001 | edit must be performed, since CAP-001 only forbids additional changes. Either | docs/GEMINI_EXPERIMENT.md §5 (pattern errore -> regola: INC_WHP -> SPC-001+CNA-001 / AVA-0 | fisso |
| 147 | 1, 4 | (Accuracy 1--4 plus family labels); if the result is below the acceptance | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10) | fisso |
| 158 | 3 | Accuracy below 3) and the maximum number of Fix iterations (three). Then the | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10) | fisso |
| 160 | 0.21 | Fix per family; the +0.21 of the preliminary study | docs/CHARTER.md §6 (flusso e direttive del meeting 2026-07-10) | fisso |

## 06_evaluation.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 19 | 42,190 | measurement instrument; (b) the labeling of the full 42,190-pair corpus with | build_recap.py -> bulk_runs/_recap/recap_outputs.csv (set di analisi) | fisso |
| 27 | 432, 18 | \textbf{Gold set.} We froze a validation sample of 432 pairs, 18 per design | sample_gold.py -> gold_manifest.csv (seed 42, 18 bin di quantile su total_elements); docs/ | fisso |
| 28 | 1.0 | cell (about 1.0\% of the analysis corpus), stratified by encoding, operation, | sample_gold.py -> gold_manifest.csv (seed 42, 18 bin di quantile su total_elements); docs/ | fisso |
| 40 | 32, 32 | image, the rater marks the affected area with a brush, stored as a 32 by 32 | crowd_app/taxonomy.py (PAINTABLE_CODES = 7 famiglie), crowd_app/config.py (MASK_GRID = 32) | fisso |
| 41 | 1, 4 | mask. An overall Accuracy grade on the 1--4 scale and an optional comment close | crowd_app/taxonomy.py (PAINTABLE_CODES = 7 famiglie), crowd_app/config.py (MASK_GRID = 32) | fisso |
| 50 | 12 | \textbf{Raters and assignment.} \rev{Each rater judges a block of 12 pairs, one | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, ATTENTION | alla chiusura |
| 54 | 40, 480, 96 | five judgments per pair. With 40 raters the 480 judgments cover a pool of 96 | crowd_app/config.py (PAIRS_PER_RATER = 12, TARGET_JUDGMENTS = 5, POOL_SIZE = 96, ATTENTION | alla chiusura |
| 57 | 24 | The pool order interleaves the 24 design cells with a fixed seed, so every | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 58 | 48 | prefix of the pool is balanced, and the pool opens in two stages of 48 pairs. | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 59 | 20 | If recruitment stops at 20 raters, the first stage is complete, with five | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 60 | 48 | judgments on each of its 48 pairs. | crowd_app/app.py (_ranked, seed 42; open_pool, POOL_STAGE = 48); crowd_sim_reclutamento.py | alla chiusura |
| 77 | 29 | base block is 29 minutes.} | crowd_app/app.py (schema demographics/responses: seconds, vw, touch; raters.src); config.p | fisso |
| 82 | 5, 17 | opened on 5 Nov and recruitment starts on 17 Nov. Numbers from | crowd_app/app.py (schema demographics/responses: seconds, vw, touch; raters.src); config.p | fisso |
| 100 | 16 | 16 exemplars derived from the expert annotations of the preliminary study, | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 103 | 30, 4 | (Qwen3-VL-30B-A3B-Instruct, AWQ 4-bit quantization) served with vLLM on a | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 104 | 5090, 32, 0 | single RTX 5090 GPU (32 GB), temperature 0, frozen checkpoint. | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 109 | 432 | 432 pairs (self-hosted zero-shot; two commercial models, zero-shot and | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 112 | 2 | docs/REGISTRO\_ESPERIMENTI.md §2. None of these numbers is validated: until the | docs/BOX_GUIDE.md; fewshot_pack/fewshot_examples.json; gold_eval_v3_nofewshot/judge_config | fisso |
| 119 | 432 | few-shot, were run on all 432 gold pairs.} The two configurations agree on the | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 121 | 80.6, 348, 432 | PASS/FAIL outcome for 80.6\% of the gold pairs (348 of 432) and on the exact | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 122 | 58.6, 75 | confidence tier for 58.6\%. \rev{With exemplars the judge is stricter: 75 of | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 123 | 84 | the 84 changed outcomes move toward FAIL or UNCERTAIN, and the share of pairs | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 124 | 26.4, 35.2 | routed to human review grows from 26.4\% to 35.2\%. \textsc{generate} is the | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 125 | 30.6, 44, 144 | least stable operation, with 30.6\% of its pairs changing outcome (44 of 144), | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 126 | 13.2, 14.6 | against 13.2\% for \textsc{edit} and 14.6\% for \textsc{delete}.} | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 131 | 1 | {(1) Replace this paragraph with the same comparison on the | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 134 | 3.3 | (\texttt{confronto\_giudici.py}; docs/REGISTRO\_ESPERIMENTI.md §3.3). They stay | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 136 | 3 | configurations grade almost every pair below 3, so agreement is reported on the | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 138 | 2 | (2) Agreement table, the key deliverable: | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 142 | 5 | ceiling). Figure slot 5: judge against human ceiling per configuration. | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 143 | 3, 96 | (3) Judge robustness on the 96 crowd pairs, from \texttt{tenuta\_judge.py}: | evaluate_outputs.py --gold -> gold_eval/ vs gold_eval_nofewshot/ (commit c01f88b, prompt v | fisso |
| 150 | 42,190 | The validated judge then labels all 42,190 pairs with a cost-efficient cascade: | docs/EVALUATION.md (pipeline); docs/CHARTER.md §5 (cascata) | fisso |
| 158 | 24, 4 | 24 cells (figure slot 4, same form as Figure~ ), failure | docs/EVALUATION.md (pipeline); docs/CHARTER.md §5 (cascata) | fisso |
| 168 | 216, 18 | participants, on the 216 zero-shot pairs of the gold set (18 per combination of | docs/PROTOCOLLO_ABLATION_CAF.md (2026-11-16, DA APPROVARE); python audit_avoid.py; docs/AU | fisso |
| 182 | 10 | (docs/PROTOCOLLO\_ABLATION\_CAF.md §10). Results: mean Accuracy per arm with | docs/PROTOCOLLO_ABLATION_CAF.md (2026-11-16, DA APPROVARE); python audit_avoid.py; docs/AU | fisso |
| 186 | 001 | no textual fix without OCR, CNA-001 applied to a subset.} | docs/PROTOCOLLO_ABLATION_CAF.md (2026-11-16, DA APPROVARE); python audit_avoid.py; docs/AU | fisso |
| 192 | 8, 12 | To decide with the authors: N (8 to 12), in person or remote, with or without |  | **senza fonte** |
| 196 | 7 | items on Control, Avoid and Fix. Avoid is measured here. Figure slot 7.} |  | **senza fonte** |

## 07_discussion.tex

| riga | numeri | afferma | fonte | stato |
|---|---|---|---|---|
| 30 | 96, 432 | \rev{First, human labels cover 96 of the 432 gold pairs, four per design cell. | crowd_app/config.py (POOL_SIZE = 96, TARGET_JUDGMENTS = 5); docs/DECISIONE_CROWD.md | alla chiusura |
| 38 | 80.6 | configurations of the same model agree on PASS/FAIL for 80.6\% of gold | gold_eval/ vs gold_eval_nofewshot/ (evaluate_outputs.py --gold, prompt v2) | fisso |
| 46 | 4 | Third, hardware constraints shaped the judge: the 4-bit AWQ | docs/BOX_GUIDE.md; docs/DIARIO.md 2026-07-14 (scelta AWQ vs FP8) | fisso |
| 48 | 30, 32 | 30B judge model was dictated by the 32 GB VRAM budget of a single consumer GPU, | docs/BOX_GUIDE.md; docs/DIARIO.md 2026-07-14 (scelta AWQ vs FP8) | fisso |


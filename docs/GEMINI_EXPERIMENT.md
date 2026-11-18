# Prior Experiment — `Gemini 2.0 Flash` (Image Generation, Experimental)

First, smaller model study, **human-eval only**, that predates the `gpt-image-1.5`
run in `EXPERIMENT.md`. It is the origin of the **CAF framework**, the
**human-evaluation metrics**, and the **error taxonomy** now reused across the
project. Source: *AI-Assisted Mockupping extra material/* (deck *Evaluation of AI_*
+ workbook *Gemini 2.0 Flash (Image Generation) Experimental.xlsx*).

> Why it matters for the paper: it establishes the **manual, small-scale ground
> truth**. The `gpt-image-1.5` + VLM-judge work (`EVALUATION.md`) is the same
> evaluation *automated and scaled to 42k*. Together they are one narrative:
> *hand-validate the rubric small → automate it large*.

---

## 0. Local material (found 2026-07-13) — images + code

The full experiment folder is in-repo at **`AI evaluation manual/`**:

- `dataset/{barchart,linechart,piechart,scatterplot}/N.png` — the input stimuli
  (10 per encoding) + per-encoding `prompt.txt` edit-prompt templates.
- `output/{encoding}/{colour,delete,generate}/{0-shot,3-shot}/` — the **377
  generated images**. Naming: `S-T.png` = stimulus `S`, take `T`; in 3-shot,
  `S.png` is the first take of the batch (see `edit()` in `main.py`).
  **⚠ The naming is NOT reliable**: content-based verification
  (`verify_gemini_naming.py` → `gemini_content_check.csv`, 2026-07-13) found
  **31 files whose content belongs to a different stimulus** than the name says
  (e.g. `linechart/colour/0-shot/2-2.png` is stimulus 3). `gemini_manifest.csv`
  carries the corrected stimulus (`stim_source=content`). The `i-*.png` anomaly
  in `scatterplot/generate` is **resolved**: `i` = stimulus 1 (3-shot `i.png` is
  near-identical to it, L2 distance 0.4; `stim_source=inferred`).
- `output/{encoding}/JSON/N.txt` — the element-detection JSONs (IDs/hierarchy).
- `main.py` — the run script (`gemini-2.0-flash-preview-image-generation`);
  `text.txt` — the detection+editing system prompt.

**Join to the workbook grades**: `link_gemini_images.py` (repo root) matches every
output PNG to the item-level Accuracy in *Pivot Table 1* (`Image_ID × Task ×
Method`) and writes **`gemini_manifest.csv`** — 204 PNGs carry a grade; **59/66
workbook items are covered by ≥1 image**. Grades are per *item*, not per take:
picking the specific take that exhibits a given error family (few-shot pack)
still needs a human eye. Gaps: 7 workbook items have no images on disk;
stimuli 4–12 outputs (173 PNGs) were never graded.

---

## 1. Design

| Axis | Values |
|---|---|
| Model | `Gemini 2.0 Flash` (image-generation, experimental) |
| Operations (3) | **Color Change** (EDIT), **Generate** (add elements), **Delete** (remove element) |
| Encodings (4) | `pie`, `bar`, `line`, `scatter` |
| Prompting (2) | `zero-shot`, `three-shot` |
| Stimuli | ~3 images per encoding, increasing cardinality/complexity |
| Takes | 6–12 generations per (image, task) for repeatability |
| Scoring | **human eye** (no VLM) |

Same 3×4×2 skeleton later used at scale with `gpt-image-1.5` — so the two studies
are directly comparable by design cell.

---

## 2. Human-evaluation metrics (recover these — they are the rubric)

| Metric | Scale | Meaning |
|---|---|---|
| **Accuracy** | ordinal **1–4**: `BAD`(1) · `ALMOST BAD`(2) · `ALMOST GOOD`(3) · `COMPLETE`(4) | how well the requested op was executed |
| **Result Variability** | numeric / `LOW·MEDIUM·HIGH` | **repeatability** across the multiple takes (= *Multiplicity*); lower = more consistent |
| **Outcome** | `X / N` (→ %) | proportion of *acceptable* results over N takes |
| **Average WITH fix** | 1–4 | accuracy **after** applying a Fix step (post-processing / regenerate) |

These are exactly the metrics carried into `CHARTER.md §2.1`. The 1–4 Accuracy is
the recommended primary metric for the scaled study, so the VLM judge must emit the
same grade for continuity.

---

## 3. Results (recomputed from the workbook, item-level Accuracy 1–4)

**By operation** (n=22 items each; both shots pooled):

| operation | mean Accuracy | note |
|---|---|---|
| Generate | **3.23** | best — adding elements is the easiest op |
| Color Change | 2.95 | mostly ok; leaks to background/labels/structure |
| **Delete** | **2.00** | **worst** — removing exactly one element is the hard case |

**By encoding** (both shots pooled):

| encoding | mean Accuracy |
|---|---|
| Line | **3.11** |
| Scatter | 2.75 |
| Pie | 2.56 |
| Bar | 2.50 |

**By encoding × operation** (Accuracy 1–4):

| | Color | Generate | Delete |
|---|---|---|---|
| Bar | 3.17 | 3.00 | **1.33** |
| Pie | 2.67 | 3.33 | 1.67 |
| Line | 3.17 | 3.50 | 2.67 |
| Scatter | 2.75 | 3.00 | 2.50 |

**Zero-shot vs three-shot** — *not* the expected win for 3-shot:

| method | mean Accuracy |
|---|---|
| Zero-shot | 2.70 |
| Three-shot | 2.76 |

Three-shot is ~flat overall and **worse** on Generate (3.27 → 3.18): conversation
history dragged in unintended modifications ("high structural sensitivity"). Same
pattern later seen in notes for the large run.

**Fix effect (preliminary CAF evidence):** item Accuracy **2.73 → 2.94 with Fix**
(**+0.21** on the 1–4 scale); **9/33** items improved, none regressed. This is the
seed evidence that motivates the scaled CAF-on/off ablation (`CHARTER.md §7`, Phase 4).

**Error load:** 4–14 distinct errors logged per stimulus (mean 8.5, median 9),
heaviest on `bar_chart_3` (14) and scatter/pie complex cases.

---

## 4. Error taxonomy (8 families) — richer than the current judge codes

Observed failure modes, coded per output. This is finer than the 10 flat codes in
`evaluate_outputs.py` and should be **adopted / mapped** for the scaled evaluation.

| family | subtypes | ~maps to judge code |
|---|---|---|
| **URE** Unrequested Element Generation | new chart elements (`NCE`), new text/annotations (`NTA`), new details (`NDE`) | HALLUCINATION / COLLATERAL_EDIT |
| **INC** Incorrect Color | wrong hue/palette (`WHP`), incomplete application (`ICA`), external element recolored (`ECE`) | WRONG_TARGET / INCOMPLETE / COLLATERAL_EDIT |
| **LSE** Layout & Structural | image resized (`CIS`), element size (`CSE`), external size (`ESE`), font (`FCH`), grid/frame removal (`GFR`), shape (`SCH`) | STYLE_DRIFT / AXIS_LABEL_DAMAGE |
| **LEG** Legend | missing/outdated legend (`MO`) | AXIS_LABEL_DAMAGE |
| **TEX** Textual | labels disappeared/moved (`LDM`) | AXIS_LABEL_DAMAGE / ARTIFACT |
| **NOA** No Action | no modification applied (`NMA`) | NO_OP |
| **OVE** Overgeneration | too many elements (`TME`) | COUNT_MISMATCH / HALLUCINATION |
| **QIS** Quality Issues | loss of quality / artifacts (`LOL`) | ARTIFACT |

---

## 5. CAF rule taxonomy (the operational spec)

Each error family is countered by concrete **Control / Avoid / Fix** rules with IDs.
This is the mature, ID'd version of CAF (`CHARTER.md §6`).

**CONTROL** — say exactly what/where, preserve the rest:
- **SPC** Specificity & Precision of Target — `SPC-001` element/component targeting; `SPC-004` strict numerical max.
- **CNA** Content & Attribute Precision — `CNA-001` exact attributes (e.g. HEX colours).
- **CAP** Control of Action & Preservation — `CAP-001` explicit action limitation ("only the requested change").
- **QOT** Output Quality — `QOT-001` output-quality mandate (max resolution).

**AVOID** — remove ambiguity, enforce bounds:
- **AVA** Ambiguity & Vagueness Avoidance — `AVA-001` ban vague terms ("add more", "expand", "detailed", "clean", "minimal", "highlight").
- **CBE** Constraint & Boundary Enforcement — `CBE-001` no unbounded cross-references ("make it match …").

**FIX** — validate & repair post-generation:
- **VVC** Visual Validation & Comparison — `VVC-001` normalize canvas / compare sizes & bbox positions.
- **TCV** Textual & Content Verification — `TCV-001` OCR text compare to input.
- **RAC** Remedial Action & Correction — `RAC-001` re-add/repair damaged elements (e.g. legend) in post.

Error → rule pattern (examples): `INC_WHP` → SPC-001+CNA-001 / AVA-001; `LSE_CIS`
→ SPC-003 / AVA-001 / VVC-001; `TEX_LDM` → CAP-003 / CBE-002 / TCV-001; `NOA_NMA`
→ CAP-001 / AVA-002 / VVC-002.

---

## 6. Takeaways carried forward

1. **Delete is the hard operation** across models — worst cell Bar-Delete 1.33/4.
   The scaled study should expect the same and target CAF there first.
2. **More shots ≠ better.** Three-shot ≈ zero-shot (even worse on Generate) due to
   history-induced drift. Keep both arms in the scaled analysis.
3. **Fix already helps** (+0.21/4 on a tiny sample) → the CAF ablation is worth
   running at scale.
4. **Reuse the rubric**: Accuracy 1–4 + Variability + Outcome, and the 8-family
   error taxonomy + ID'd CAF rules — no need to reinvent for `gpt-image-1.5`.

See `CHARTER.md` for how this feeds the VLM-judge validation and the CAF ablation
plan; `EXPERIMENT.md` for the 42k `gpt-image-1.5` run this is compared against.

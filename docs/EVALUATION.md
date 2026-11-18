# Automated Evaluation — Local VLM Judge

Score the 42k before/after outputs without a human looking at each one. A local
vision-language model judges every pair; humans only inspect the uncertain
middle. Driver: `evaluate_outputs.py`.

---

## 1. What it does, per output

Input (all already in the run's `zero_results.csv` / `three_results.csv`):
`original_image_path` (BEFORE) · `output_path` (AFTER) · `prompt_text` ·
`category` · `chart_type` · `target_id` · `total_elements`.

1. **Pixel-diff signal** (model-free): change fraction + bounding boxes of
   changed regions. Cheap, deterministic, anchors the annotation and catches
   `NO_OP` (≈0% change) and `FULL_REDRAW` (>50% change) without a model.
2. **VLM verdict**: BEFORE + AFTER + structured prompt → strict JSON:
   `executed`, `confidence_tier`, `confirmed_regions[bbox,label]`,
   `problems[...]`, `rationale`.
3. **Annotated PNG**: side-by-side BEFORE|AFTER, gray = diff boxes, colored =
   model-confirmed regions, banner = tier + problem codes.
4. **Routing** by tier → `auto_accept` / `auto_reject` / `human_review`.

Outputs land in `bulk_runs/<run>/_eval/`:
`eval_report.csv`, `json/NNNNNN.json`, `annotated/NNNNNN.png`.

---

## 2. Problem taxonomy (fixed codes)

| code | meaning |
|------|---------|
| `NO_OP` | no visible change; refused / returned input |
| `WRONG_TARGET` | changed a different element than requested |
| `COLLATERAL_EDIT` | modified elements that should stay fixed |
| `COUNT_MISMATCH` | wrong resulting element count (removed ≠ 1, etc.) |
| `ARTIFACT` | smudges, garbled text, visual junk |
| `STYLE_DRIFT` | colour / border / layout / resolution drifted |
| `HALLUCINATION` | invented a new, unrequested element |
| `AXIS_LABEL_DAMAGE` | axes / legend / gridlines / labels broken |
| `FULL_REDRAW` | whole chart re-rendered instead of targeted edit |
| `INCOMPLETE` | only partially executed |

## 3. Confidence tiers → routing

| tier | route | human eye? |
|------|-------|-----------|
| `PASS_CONFIRMED` | auto_accept | **no** |
| `PASS_LIKELY` | human_review | yes |
| `UNCERTAIN` | human_review | yes |
| `FAIL_LIKELY` | human_review | yes |
| `FAIL_CONFIRMED` | auto_reject | **no** |

This is your "don't look at the confident ones" policy: only `*_CONFIRMED` are
trusted blindly. Widen the trusted set with `--auto-tiers` once you've spot-checked
agreement, e.g. `--auto-tiers PASS_CONFIRMED,PASS_LIKELY,FAIL_CONFIRMED`.

---

## 4. Model choice (Ollama / Hugging Face)

Best open VLMs for **region grounding / bounding boxes** (what this task needs):

| model | VRAM (q4) | where |
|-------|-----------|-------|
| `qwen2.5-vl:7b` | ~6 GB | **default** — fits your RTX 4070 8 GB |
| `minicpm-v` (8b) | ~7 GB | alt, strong OCR for labels |
| `llama3.2-vision:11b` | ~8 GB | tight, may spill to RAM |
| `qwen2.5-vl:32b` / `:72b` | 24 GB+ | remote big-VRAM box, best accuracy |

Qwen2.5-VL is the pick: it was trained for grounding and returns usable pixel
bboxes. HF equivalent: `Qwen/Qwen2.5-VL-7B-Instruct` (if you'd rather run
transformers/vLLM than Ollama).

### Install + serve (each remote machine, over VPN)
```bash
# install: https://ollama.com/download
ollama pull qwen2.5-vl:7b
# expose on the VPN interface (not just localhost):
OLLAMA_HOST=0.0.0.0:11434 ollama serve
```

---

## 5. Run

```bash
# smoke test, no model needed (pixel diff only):
python evaluate_outputs.py --run bulk_seq_000200 --backend heuristic --sample 20

# real judge, local GPU:
python evaluate_outputs.py --run bulk_seq_000200 --backend ollama --model qwen2.5-vl:7b --sample 300

# real judge, remote machine over VPN:
OLLAMA_HOST=http://10.8.0.2:11434 python evaluate_outputs.py --run bulk_seq_000200
```
`--sample 0` (default) = all rows. Re-running reuses the `_eval/` dir.

### Suggested workflow
1. Run `--sample 300` per run, hand-check ~30 annotated images against verdicts
   to measure judge agreement.
2. If `*_CONFIRMED` agreement is high, run full (`--sample 0`); review only the
   `human_review` queue (`eval_report.csv` → filter `route=human_review`).
3. Aggregate `eval_report.csv` by `category`/`chart_type`/`method` for the final
   capability comparison (zero vs three-shot success rate per cell).

---

## 6. Scaling / notes

- ~42k pairs. On one 7B model at ~3–6 s/pair that's hours; split rows across the
  remote machines (each runs its own `--run` slice or shard the CSV) — the
  pipeline is stateless per item and writes independent files.
- Distance metric is RGB threshold (`diff_signal`); tune `thresh` if anti-alias
  noise inflates change fraction.
- For higher trust, run two different models and keep only items where both land
  in the same `*_CONFIRMED` tier (cheap ensemble agreement).

# CAFE: the CAF Editor, code and data

# CAFE: Demo Video



https://github.com/user-attachments/assets/19e71696-11e7-40c8-863b-1f110d3cd06d



Replication material for the study on natural language editing of data visualization
mockups and the CAF loop (Control, Avoid, Fix), and for CAFE, the editor that puts the
loop in the hands of a designer. Submitted to EuroVis 2027, where the paper cites this
repository as `github.com/xaiberlab/caf-editor`.

This repository is generated from the private working repository. Do not edit files
here by hand: changes are overwritten at the next sync.

## The editor

`cafe/` is CAFE itself, the application the paper describes in Section 5: the Flask app
(`cafe/cafstudio/`), the CAF engine it runs on, the sample mockups, the tests, and the
scripts that prepare a study session. Start it with `pip install -r cafe/requirements.txt`
and `python cafe/run.py`, with an OpenAI key in `cafe/.env`; without a key the app runs in
mock mode. The projects of the user study are not here: they carry participant logs, and
publishing them is the authors' decision.

## What is here

| path | content |
|---|---|
| `bulk_zero_three_safe.py` | corpus generation, 24 cells (3 operations x 4 encodings x 2 prompting modes), resumable, manifest per run |
| `bulk_runs/` | run logs of the corpus: per pair records, manifests, run configs, cost sheets (CSV and JSON only) |
| `prompt_book.json`, `gold_manifest.csv` | prompts used for every cell and the 432 pair gold set |
| `evaluate_outputs.py`, `judge_v3.py` | VLM judge: pixel diff, 8 error families, 29 subtypes, Accuracy 1-4, local vLLM or OpenAI backend |
| `gold_eval*/`, `confronto_giudici/`, `tenuta_judge_luna_zero/` | judge verdicts on the gold set for every configuration, plus the repeat and swap robustness run |
| `crowd_app/` | Flask instrument used by the human raters, with the taxonomy as single source of truth (`taxonomy.py`) and its smoke test |
| `crowd_sizing.py`, `docs/DIMENSIONAMENTO_CROWD.md`, `docs/DECISIONE_CROWD.md` | design of the human study: pairs, judgments per pair, raters, staged pool |
| `docs/PIANO_ANALISI_CROWD.md` | analysis plan, fixed before the data were collected |
| `analisi_agreement.py`, `analisi_chiusura.py` | human to judge agreement (QWK, exact and adjacent, Krippendorff alpha, leave one out human ceiling, bootstrap intervals) and the closing pipeline with its sensitivity variants |
| `audit_avoid.py`, `docs/AUDIT_CAF.md`, `docs/PROTOCOLLO_ABLATION_CAF.md` | CAF rule audit and the ablation protocol |
| `fewshot_pack/`, `gemini_ground_truth/` | few-shot material and the human annotated ground truth of the earlier Gemini study |
| `docs/TASSONOMIA_ERRORI.md` | error taxonomy, method of Nickerson et al. 2013, 29 subtypes |
| `paper/figures/`, `paper/tables/` | scripts that produce every figure and table of the paper |
| `docs/REGISTRO_ESPERIMENTI.md`, `docs/registro_run.csv` | experiment register: each run records itself with cost, tokens and commit |

## What is not here

- The PNG corpus (42,550 before and after pairs, about 90 GB) and the filtered source
  dataset. The run CSVs are self contained: they carry prompt, cell, target and status
  for every pair.
- Credentials, deployment tokens, admin endpoints, rater level personal data.
- Internal planning notes, research diary, recruitment material.

Absolute paths of the machine that produced the runs were rewritten to repository
relative paths before publication.

## Reproducing

```
pip install -r crowd_app/requirements.txt
python -m crowd_app.smoke_test          # instrument and taxonomy consistency
python crowd_sizing.py --decision       # study design numbers
python analisi_agreement.py --help      # agreement on an export of the human study
python analisi_chiusura.py --help       # primary analysis and sensitivity variants
```

The judge needs an endpoint: `--backend vllm --host http://HOST:8000` for a local
server, or `--backend openai` with `OPENAI_API_KEY` in the environment.

## Status

Work in progress until the submission. Numbers in the paper come from the scripts in
this repository; every claim has its CSV.

# CAFE (CAF Editor)

Natural-language editing of data-visualization mockups, made reliable by the
**CAF framework (Control, Avoid, Fix)**. The designer asks for a change in plain
language; a generative image model applies it; CAF bounds the request, flags
wording that image models misread, and detects and repairs what went wrong.

> Working name. Research prototype for the user-centered design (UCD) of
> visualization systems: fewer manual mockup iterations per design cycle.

## Quick start

```bash
pip install -r requirements.txt
python samples/make_samples.py     # sample mockups: bar, line, pie, scatter, dashboard
python run.py                      # http://127.0.0.1:5000
```

Without `OPENAI_API_KEY` the app runs in **mock mode**: edits and checks are
simulated locally and nothing is billed. For real edits copy `.env.example` to
`.env` and set the key (`gpt-image-1.5` for editing, a vision model for parsing
and checks). The vision model can be any OpenAI-compatible endpoint, for example
a self-hosted Qwen3-VL served by vLLM (`VLM_BASE_URL`).

Tests (mock mode, no network): `python -m unittest discover -s tests -t .`

## What the designer sees

| zone | content |
|---|---|
| left | **Elements** of the mockup (semantic parse, stable IDs): click to make them targets. **Feedback** sent by the user, with its area on the canvas. |
| center | **CAF toolbar** (Control, Avoid, Fix), the mockup with **area selection** (the edit is restricted to it through a mask), the request box with live Avoid warnings and the exact prompt sent to the model, the **history** (click to revert). |
| right | **Variants** (1-3 per request) with estimated accuracy, detected problems, the variant closest to the original, Fix and Accept. |

The **user view** (`/u/<project>`) is the stakeholder side: point at an area,
say "change this" or "keep this", see the versions, approve.

## CAF in the code

| mode | module | what it does |
|---|---|---|
| Control | `cafstudio/caf/control.py` | appends one constraint per active rule (SPC, CNA, CAP, QOT), each tagged with its rule ID; color names become HEX (CNA-001); targets are referenced by element ID (SPC-002). Rules can be switched off. |
| Avoid | `cafstudio/caf/avoid.py` | lints the request: vague terms (AVA-001), implicit legend updates (AVA-002), aesthetic keywords (AVA-003), unbounded references (CBE-001), implicit text removal (CBE-002), over-simplification (CBE-003). |
| Fix | `cafstudio/caf/fix.py` | detects the eight error families (pixel signals + VLM check with the same questions used to validate the judge) and maps each family to fixed corrections, applied **one at a time** (one fix = one new variant). Canvas normalization (VVC-001) runs locally. |

Rule IDs and names follow E. Martino's thesis (2025). The eight error families
are the taxonomy used in the human validation study.

## Study support

- Each project has a **condition**: `caf` or `baseline` (raw prompt, no CAF
  interface). With `CHECK_IN_BASELINE=1` the same checks run silently in the
  baseline, so both conditions are measured with the same instrument.
- Every action is appended to `data/projects/<id>/events.jsonl` (requests,
  prompts, active rules, lint warnings, checks, fixes, accepts, reverts,
  feedback, approval) with timestamps.
- **Export** (US-D9) returns the final PNG, the structured history and the log.

## Running a session with a participant

The app runs on the machine of whoever runs the study and the participant reaches it
through a tunnel, so the API key never leaves that machine and the logs are written on
its disk. Design and tasks: `docs/PROTOCOLLO_USER_STUDY.md`.

```bash
# once: the key that closes the app, and the real-model settings
cp .env.example .env            # set OPENAI_API_KEY, SECRET_KEY, STUDY_KEY
python samples/make_samples.py  # the two study mockups: bar and pie

# at every session
python run.py                                     # terminal 1
cloudflared tunnel --url http://localhost:5000    # terminal 2, prints the public URL
python prepara_studio.py --base-url <that URL>    # prints one link per session
```

`prepara_studio.py` creates two projects per participant, crosses condition and mockup
as the protocol asks, and writes `data/studio_assegnazioni.csv`, the sheet that says
which session is which. Send a participant only their own link: the key travels in it,
the project list is hidden while `STUDY_KEY` is set, and `MAX_IMAGES_PER_PROJECT` caps
what one project can spend. After the session, download the export of both projects
and keep the zip: the tunnel address changes at the next restart, the data does not.

## Layout

```
cafstudio/
  caf/        rules.py control.py avoid.py fix.py taxonomy.py
  engine/     images.py (gpt-image-1.5 or mock)  vlm.py (parse + check, or mock)
  service.py  routes.py  store.py  config.py
  templates/  static/
samples/      tests/      run.py
```

#!/usr/bin/env python3
"""
evaluate_outputs.py - automated evaluation of GEN/EDIT/DELETE image outputs.

For each (before, after, prompt) triple recorded in a run's result CSVs it:
  1. Computes a model-free pixel-diff signal (changed-region boxes, change %).
  2. Asks a local vision-language model (Ollama, over VPN) to judge whether the
     requested operation was executed, localize the confirmed regions, tag any
     problems from a fixed taxonomy, and give a categorical confidence tier.
  3. Writes a per-item JSON verdict + an annotated PNG (before|after with boxes).
  4. Routes each item: auto-accept / auto-reject for confident verdicts, the
     uncertain middle goes to a human-review queue.

Backends:
  --backend ollama     VLM judge via Ollama (default). Needs Ollama running.
  --backend vllm       VLM judge via vLLM OpenAI-compatible server (box 5090).
  --backend openai     VLM judge via API OpenAI (gpt-5.6-*). Chiave in .env
                       (OPENAI_API_KEY). Spende crediti: a fine run stampa quanto.
  --backend heuristic  no model; verdict from pixel diff only (smoke test).

Prompt versions (--prompt-version, template versionato in prompt_book.json["JUDGE"]):
  v2 (default)  8 famiglie di errore della tesi (URE/INC/LSE/LEG/TEX/NOA/OVE/QIS)
                + Accuracy 1-4 - schema identico al questionario umano.
  v1            10 codici flat legacy (PROBLEM_TAXONOMY).

Input:
  --run <dir>            valuta le coppie di una run sotto bulk_runs/
  --gold gold_manifest.csv  valuta il gold set 432 (output con pair_id, per il
                            confronto ID-per-ID umano vs macchina, CHECKLIST 3a/3c)

Few-shot (dal pack della tesi, CHECKLIST 2c/2d):
  --fewshot fewshot_pack/fewshot_examples.json   coppie esempio buono/cattivo
             iniettate come turni user/assistant prima dell'item da giudicare.

Remote Ollama over VPN:   set OLLAMA_HOST=http://<vpn-ip>:11434
vLLM sul box 5090:        --backend vllm --host http://192.168.33.21:8000 \
                          --model Qwen/Qwen3-VL-30B-A3B-Instruct
Recommended model (grounding/bbox): qwen2.5-vl:7b  (fits ~8GB VRAM at q4).

Examples:
  python evaluate_outputs.py --run bulk_seq_000200 --sample 200
  python evaluate_outputs.py --gold gold_manifest.csv --backend vllm --fewshot fewshot_pack/fewshot_examples.json
  python evaluate_outputs.py --register-prompt   # scrive il template v2 in prompt_book.json

Griglia di giudici per l'agreement (docs/PIANO_CREDITI_API.md, blocco P0; circa 15 $
in tutto, i costi per configurazione stanno in docs/costi_api.csv). Ogni riga va in
una cartella sua, e `analisi_agreement.py --judge nome=percorso` le confronta:
  python evaluate_outputs.py --gold gold_manifest.csv --prompt-version v3 \
      --backend openai --model gpt-5.6-terra --reasoning-effort low --workers 8 \
      --no-annotate --resume --out-dir gold_eval_v3_openai_terra_zero
  ...e la stessa con --fewshot fewshot_pack/fewshot_examples.json e
  --out-dir gold_eval_v3_openai_terra_few (gli esempi vanno in testa ai messaggi,
  quindi il prefisso cade in cache e il few-shot costa come lo zero-shot).
"""
import argparse, base64, csv, io, json, os, random, sys, threading, time
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.abspath(__file__))
BULK = os.path.join(ROOT, "bulk_runs")

# ---------------------------------------------------------------- taxonomy ----
PROBLEM_TAXONOMY = {
    "NO_OP":             "No visible change; model refused or returned the input.",
    "WRONG_TARGET":      "Changed a different element than the one requested.",
    "COLLATERAL_EDIT":   "Modified elements that should have stayed fixed.",
    "COUNT_MISMATCH":    "Resulting element count is wrong (e.g. removed != 1).",
    "ARTIFACT":          "Visual artifacts, smudges, or garbled text.",
    "STYLE_DRIFT":       "Colour / border / layout / resolution drifted.",
    "HALLUCINATION":     "Invented a new element that was not requested.",
    "AXIS_LABEL_DAMAGE": "Axes, legend, gridlines, or labels broken.",
    "FULL_REDRAW":       "Whole chart re-rendered instead of a targeted edit.",
    "INCOMPLETE":        "Operation only partially executed.",
}
# 8 famiglie di errore della tesi (GEMINI_EXPERIMENT.md §4) - tassonomia decisa
# per questionario umano e judge (CHECKLIST 2b). NO_OP/FULL_REDRAW restano
# pre-filtri pixel-diff.
FAMILIES = {
    "URE": "Unrequested element generation — new elements, text, or details added",
    "INC": "Incorrect colour — wrong hues, partial application, external elements recoloured",
    "LSE": "Layout & structural — image/element size, font, grid/frame, shape changed",
    "LEG": "Legend — missing or not updated",
    "TEX": "Textual — labels/text disappeared, moved, or corrupted",
    "NOA": "No action — no modification applied at all",
    "OVE": "Overgeneration — far more elements than requested",
    "QIS": "Quality issues — blur, compression, artifacts",
}
# rimappa i 10 codici legacy sulle famiglie (per confronti con verdetti v1)
CODE_TO_FAMILIES = {
    "NO_OP": ["NOA"], "WRONG_TARGET": ["INC"], "COLLATERAL_EDIT": ["URE", "INC"],
    "COUNT_MISMATCH": ["OVE"], "ARTIFACT": ["QIS", "TEX"], "STYLE_DRIFT": ["LSE"],
    "HALLUCINATION": ["URE", "OVE"], "AXIS_LABEL_DAMAGE": ["LSE", "LEG", "TEX"],
    "FULL_REDRAW": ["LSE"], "INCOMPLETE": ["INC"],
}
# categorical confidence tiers
TIERS = ["PASS_CONFIRMED", "PASS_LIKELY", "UNCERTAIN", "FAIL_LIKELY", "FAIL_CONFIRMED"]
DEFAULT_AUTO = {"PASS_CONFIRMED", "FAIL_CONFIRMED"}   # confident -> no human eye

# ---------------------------------------------------------------- diff ---------
def load_rgb(path, size=None):
    im = Image.open(path).convert("RGB")
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return im

def diff_signal(before, after, thresh=28, min_box=64):
    """Return (change_fraction, [boxes]) from pixel difference."""
    a = np.asarray(before, dtype=np.int16)
    b = np.asarray(after, dtype=np.int16)
    mask = (np.abs(a - b).max(axis=2) > thresh)
    frac = float(mask.mean())
    boxes = []
    ys, xs = np.where(mask)
    if len(xs):
        # crude connected-region: grid the mask, merge dense cells into boxes
        H, W = mask.shape
        step = max(16, min(H, W) // 32)
        cells = set()
        for y, x in zip(ys, xs):
            cells.add((y // step, x // step))
        # bounding box per 4-connected cell cluster
        seen = set()
        for c in list(cells):
            if c in seen:
                continue
            stack, comp = [c], []
            while stack:
                cc = stack.pop()
                if cc in seen or cc not in cells:
                    continue
                seen.add(cc); comp.append(cc)
                cy, cx = cc
                stack += [(cy+1, cx), (cy-1, cx), (cy, cx+1), (cy, cx-1)]
            yy = [p[0] for p in comp]; xx = [p[1] for p in comp]
            x0, y0 = min(xx)*step, min(yy)*step
            x1, y1 = (max(xx)+1)*step, (max(yy)+1)*step
            if (x1-x0)*(y1-y0) >= min_box:
                boxes.append([int(x0), int(y0), int(min(x1, W)), int(min(y1, H))])
    return frac, boxes

# ---------------------------------------------------------------- prompt -------
JUDGE_INSTRUCTIONS = """You are a strict visual QA judge for chart-editing.
You are shown TWO images: IMAGE 1 = BEFORE, IMAGE 2 = AFTER.
The requested operation was:

  operation : {category}      (GENERATE = add an element, EDIT = modify an element, DELETE = remove an element)
  chart     : {chart}
  target_id : {target_id}     (the element the operation should affect; may be unlabeled)
  elements  : {total_elements} (count present BEFORE)
  prompt    : {prompt}

Decide whether the AFTER image correctly executes ONLY the requested operation,
without collateral changes. Reply with STRICT JSON, no prose:

{{
  "executed": true|false,
  "confidence_tier": one of {tiers},
  "confirmed_regions": [{{"bbox":[x0,y0,x1,y1],"label":"what changed here"}}],
  "problems": [list of codes from {codes}],
  "rationale": "one sentence"
}}
bbox coordinates are pixels in the AFTER image (top-left origin).
Use PASS_CONFIRMED only if the edit is clearly correct AND nothing else changed.
Use FAIL_CONFIRMED only if it clearly did the wrong thing or nothing.
Use UNCERTAIN when you cannot tell."""

# v2 - 8 famiglie + Accuracy 1-4, stesso schema del questionario umano
# (CHECKLIST 2b/2d). Il testo "ufficiale" vive in prompt_book.json["JUDGE"];
# questa costante è il default incorporato e la sorgente per --register-prompt.
JUDGE_INSTRUCTIONS_V2 = """You are a strict visual QA judge for chart-editing.
You are shown TWO images: IMAGE 1 = BEFORE, IMAGE 2 = AFTER.
The requested operation was:

  operation : {category}      (GENERATE = add an element, EDIT = modify an element, DELETE = remove an element)
  chart     : {chart}
  target_id : {target_id}     (the element the operation should affect; may be unlabeled)
  elements  : {total_elements} (count present BEFORE)
  request   : {prompt}

First answer 8 yes/no questions — one per error family. Answer true if the
problem IS present in the AFTER image, false otherwise:

  URE: were new elements, text, or details generated that were NOT requested?
  INC: is any colouring wrong (wrong hues, colour applied only partially, or elements outside the target recoloured)?
  LSE: did layout or structure change (image or element size, fonts, grid/frame removed, shapes altered)?
  LEG: is the legend missing, or not updated to reflect the change?
  TEX: did any labels or text disappear, move, or get corrupted?
  NOA: was NO modification applied at all (AFTER ~ BEFORE)?
  OVE: were far MORE elements added than requested?
  QIS: did the image lose quality (blur, compression, artifacts)?

Then grade how well the requested operation was executed — Accuracy 1-4:
  1 = BAD (not executed or wrong), 2 = ALMOST BAD (executed but major problems),
  3 = ALMOST GOOD (executed with minor problems), 4 = COMPLETE (executed cleanly).

Reply with STRICT JSON, no prose:

{{
  "executed": true|false,
  "accuracy": 1|2|3|4,
  "families": {{"URE": true|false, "INC": true|false, "LSE": true|false, "LEG": true|false,
                "TEX": true|false, "NOA": true|false, "OVE": true|false, "QIS": true|false}},
  "confidence_tier": one of {tiers},
  "confirmed_regions": [{{"bbox":[x0,y0,x1,y1],"label":"what changed here"}}],
  "rationale": "one sentence"
}}
bbox coordinates are pixels in the AFTER image (top-left origin).
Use PASS_CONFIRMED only if the edit is clearly correct AND nothing else changed.
Use FAIL_CONFIRMED only if it clearly did the wrong thing or nothing.
Use UNCERTAIN when you cannot tell."""

JUDGE_VERSION = "judge_v2_8fam"

# Ritentativi sulle chiamate API: coprono i buchi brevi del servizio senza che la
# run muoia e senza mai cambiare strumento. I buchi lunghi li copre il supervisore
# (`--supervisiona`), che rilancia la stessa riga di comando con --resume.
# Una sola run per cartella di uscita. Il 29 novembre 2026 due processi hanno
# etichettato lo stesso manifest nella stessa out-dir per cinque ore, ciascuno
# pagando le proprie chiamate: metà della spesa è andata a rifare lo stesso
# lavoro, e i crediti sono finiti a tre quarti del corpus. Il lucchetto porta il
# PID: se il processo che lo ha scritto è morto, si riparte; se è vivo, si rifiuta
# di partire. Il supervisore rilancia in sequenza, quindi non lo tocca mai.
LUCCHETTO = ".in_corso.json"


def prendi_lucchetto(out_dir, argv):
    """Rifiuta la partenza se un altro processo vivo scrive qui. Torna il path."""
    import atexit
    p = os.path.join(out_dir, LUCCHETTO)
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as fh:
                vecchio = json.load(fh)
        except (OSError, json.JSONDecodeError):
            vecchio = None
        pid = (vecchio or {}).get("pid")
        if pid and pid != os.getpid() and _vivo(pid):
            quando = (vecchio or {}).get("quando", "?")
            comando = (vecchio or {}).get("comando", "?")
            raise SystemExit("\n".join([
                "",
                f"out-dir occupata da un'altra run viva (pid {pid}, avviata {quando}).",
                f"  comando: {comando}",
                "Due processi sulla stessa cartella pagano due volte lo stesso lavoro.",
                "Aspetta che finisca, oppure usa un'altra --out-dir.",
                f"Se quel processo e' morto male, togli {p} a mano.",
            ]))
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"pid": os.getpid(), "quando": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "comando": " ".join(argv)}, fh, indent=2)

    def molla():
        try:
            with open(p, encoding="utf-8") as fh:
                if json.load(fh).get("pid") == os.getpid():
                    os.remove(p)
        except (OSError, json.JSONDecodeError):
            pass

    atexit.register(molla)
    return p


def _vivo(pid):
    """True se il processo esiste ancora. Senza dipendenze esterne."""
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        codice = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(codice))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and codice.value == 259          # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
    except (OSError, ValueError):
        return False
    return True


RETRY_API = 6
RETRY_BASE = 4.0
RETRY_MAX = 120.0

def load_judge_template(version):
    """v1 -> legacy incorporato; v2 -> prompt_book.json["JUDGE"] se registrato,
    altrimenti il default incorporato."""
    if version == "v1":
        return JUDGE_INSTRUCTIONS
    book_path = os.path.join(ROOT, "prompt_book.json")
    try:
        with open(book_path, encoding="utf-8") as f:
            return json.load(f)["JUDGE"][JUDGE_VERSION]["template"]
    except (OSError, KeyError, json.JSONDecodeError):
        return JUDGE_INSTRUCTIONS_V2

def register_prompt():
    """Versiona il template v2 in prompt_book.json (CHECKLIST 2d)."""
    book_path = os.path.join(ROOT, "prompt_book.json")
    with open(book_path, encoding="utf-8") as f:
        book = json.load(f)
    book.setdefault("JUDGE", {})[JUDGE_VERSION] = {
        "template": JUDGE_INSTRUCTIONS_V2,
        "families": FAMILIES,
        "accuracy_scale": {"1": "BAD", "2": "ALMOST BAD", "3": "ALMOST GOOD", "4": "COMPLETE"},
        "note": "8 famiglie della tesi + Accuracy 1-4; stesso schema del questionario umano.",
    }
    book["JUDGE"]["active"] = JUDGE_VERSION
    with open(book_path, "w", encoding="utf-8") as f:
        json.dump(book, f, indent=4, ensure_ascii=False)
    print(f"registrato {JUDGE_VERSION} in {book_path}")

def build_prompt(row, version):
    if version in ("v3", "v3a"):
        import judge_v3
        return judge_v3.build_prompt(row, TIERS, anchored=version == "v3a")
    return load_judge_template(version).format(
        category=row["category"], chart=row["chart_type"],
        target_id=row.get("target_id", "?"), total_elements=row.get("total_elements", "?"),
        prompt=(row.get("prompt_text", "") or "")[:600],
        tiers=TIERS, codes=list(PROBLEM_TAXONOMY),
    )

def load_fewshot(path, version="v2"):
    """Esempi dal pack della tesi: [{before, after, request, expected}, ...].
    I path sono relativi alla ROOT del repo; expected è il JSON atteso dal judge.
    Con v3 le famiglie si rimappano sulle sigle v3 (judge_v3.recode_fewshot_expected)."""
    with open(path, encoding="utf-8") as f:
        examples = json.load(f)
    if version == "v3":
        import judge_v3
    shots = []
    for ex in examples:
        before = load_rgb(os.path.join(ROOT, ex["before"]))
        after = load_rgb(os.path.join(ROOT, ex["after"]), size=before.size)
        expected = ex["expected"]
        if version == "v3":
            expected = judge_v3.recode_fewshot_expected(expected)
        shots.append({
            "user_text": ("Example — the requested operation was:\n"
                          f"  request : {ex['request']}\n"
                          "Judge BEFORE (IMAGE 1) vs AFTER (IMAGE 2) with the same JSON schema."),
            "images": [before, after],
            "assistant_text": json.dumps(expected),
        })
    return shots

def normalize_verdict(v, version="v2"):
    if version == "v3":
        import judge_v3
        return judge_v3.normalize(v, TIERS)
    v.setdefault("confidence_tier", "UNCERTAIN")
    if v["confidence_tier"] not in TIERS:
        v["confidence_tier"] = "UNCERTAIN"
    v.setdefault("confirmed_regions", [])
    v.setdefault("executed", None)
    v.setdefault("rationale", "")
    fams = v.get("families") or {}
    v["families"] = {k: bool(fams.get(k)) for k in FAMILIES}
    # continuita' col report v1: problems = famiglie presenti (o codici legacy)
    v.setdefault("problems", [k for k, on in v["families"].items() if on])
    acc = v.get("accuracy")
    v["accuracy"] = int(acc) if isinstance(acc, (int, float)) and 1 <= acc <= 4 else None
    return v

def b64(im):
    buf = io.BytesIO(); im.save(buf, format="PNG"); return base64.b64encode(buf.getvalue()).decode()

def judge_ollama(before, after, row, model, host, version="v2", fewshot=None, timeout=180):
    import requests
    messages = []
    for shot in fewshot or []:
        messages.append({"role": "user", "content": shot["user_text"],
                         "images": [b64(im) for im in shot["images"]]})
        messages.append({"role": "assistant", "content": shot["assistant_text"]})
    messages.append({"role": "user", "content": build_prompt(row, version),
                     "images": [b64(before), b64(after)]})
    payload = {
        "model": model, "stream": False, "format": "json",
        "options": {"temperature": 0},
        "messages": messages,
    }
    r = requests.post(f"{host}/api/chat", json=payload, timeout=timeout)
    r.raise_for_status()
    return normalize_verdict(json.loads(r.json()["message"]["content"]), version)

def judge_vllm(before, after, row, model, host, version="v2", fewshot=None, timeout=180):
    """vLLM (o qualunque server OpenAI-compatible): /v1/chat/completions con
    immagini come data-URI. Box 5090: --host http://192.168.33.21:8000."""
    import requests

    def content_block(text, images):
        return ([{"type": "text", "text": text}] +
                [{"type": "image_url",
                  "image_url": {"url": f"data:image/png;base64,{b64(im)}"}}
                 for im in images])

    messages = []
    for shot in fewshot or []:
        messages.append({"role": "user",
                         "content": content_block(shot["user_text"], shot["images"])})
        messages.append({"role": "assistant", "content": shot["assistant_text"]})
    messages.append({"role": "user",
                     "content": content_block(build_prompt(row, version), [before, after])})
    payload = {
        "model": model, "temperature": 0, "messages": messages,
        "response_format": {"type": "json_object"},
    }
    r = requests.post(f"{host}/v1/chat/completions", json=payload, timeout=timeout)
    r.raise_for_status()
    return normalize_verdict(json.loads(r.json()["choices"][0]["message"]["content"]), version)

# $ per 1M token (input, input in cache, output), tier standard, contesto corto.
# Fonte: developers.openai.com/api/docs/pricing, letta il 14 novembre 2026.
# Unica copia nel repo: `probe_costi_api.py` importa questa.
OPENAI_PRICES = {"gpt-5.6-luna": (0.20, 0.02, 1.20),
                 "gpt-5.6-terra": (2.00, 0.20, 12.00),
                 "gpt-5.6-sol": (4.00, 0.40, 20.00),
                 "gpt-5.5": (5.00, 0.50, 30.00),
                 "gpt-5.4-mini": (0.75, 0.075, 4.50)}
SPEND = {"calls": 0, "tok_in": 0, "cached": 0, "tok_out": 0, "cost": 0.0}
_spend_lock = threading.Lock()
_openai_client = None

def openai_client():
    """Un solo client per processo, così i worker riusano le connessioni."""
    global _openai_client
    if _openai_client is None:
        from dotenv import load_dotenv
        from openai import OpenAI
        load_dotenv(os.path.join(ROOT, ".env"))
        _openai_client = OpenAI()
    return _openai_client

def judge_openai(before, after, row, model, version="v2", fewshot=None,
                 timeout=180, effort="low", detail="high", prompt=None):
    """Judge via API OpenAI (gpt-5.6-*). Gli esempi few-shot stanno in TESTA ai messaggi
    perché il prefisso non cambia fra coppie e cade dentro il prompt caching: in cache la
    stessa chiamata costa un quarto (misure in `docs/costi_api.csv`, rigenerabili con
    `probe_costi_api.py`). Niente temperature: i modelli di reasoning la rifiutano.
    `prompt` sostituisce il testo del judge a parita' di schema: lo usa
    `tenuta_judge.py` per le riformulazioni (blocco P1 del piano)."""
    def content_block(text, images):
        return ([{"type": "text", "text": text}] +
                [{"type": "image_url",
                  "image_url": {"url": f"data:image/png;base64,{b64(im)}", "detail": detail}}
                 for im in images])

    messages = []
    for shot in fewshot or []:
        messages.append({"role": "user",
                         "content": content_block(shot["user_text"], shot["images"])})
        messages.append({"role": "assistant", "content": shot["assistant_text"]})
    messages.append({"role": "user",
                     "content": content_block(prompt or build_prompt(row, version),
                                              [before, after])})
    kw = {"reasoning_effort": effort} if effort and effort != "default" else {}
    # Ritenta gli errori di trasporto (429, 5xx, timeout) con attesa che raddoppia.
    # Il modello e il prompt NON cambiano mai: un corpus etichettato per meta' con
    # uno strumento e per meta' con un altro non misura niente. Esaurito il giro,
    # l'eccezione risale e la coppia resta segnata come errore, cosi' `--resume`
    # la ripesca al passaggio dopo.
    ultimo = None
    for tentativo in range(RETRY_API):
        try:
            r = openai_client().chat.completions.create(
                model=model, messages=messages,
                response_format={"type": "json_object"}, timeout=timeout, **kw)
            break
        except Exception as exc:                                    # noqa: BLE001
            ultimo = exc
            if tentativo == RETRY_API - 1:
                raise
            time.sleep(min(RETRY_BASE * (2 ** tentativo), RETRY_MAX))
    else:                                                           # pragma: no cover
        raise ultimo
    u = r.usage
    cached = getattr(getattr(u, "prompt_tokens_details", None), "cached_tokens", 0) or 0
    pin, pcache, pout = OPENAI_PRICES.get(model, (0.0, 0.0, 0.0))
    cost = ((u.prompt_tokens - cached) * pin + cached * pcache
            + u.completion_tokens * pout) / 1e6
    with _spend_lock:
        SPEND["calls"] += 1
        SPEND["tok_in"] += u.prompt_tokens
        SPEND["cached"] += cached
        SPEND["tok_out"] += u.completion_tokens
        SPEND["cost"] += cost
    return normalize_verdict(json.loads(r.choices[0].message.content), version)

def judge_heuristic(before, after, row, frac, boxes):
    """Model-free baseline from pixel diff only. NO_OP/FULL_REDRAW restano codici
    pre-filtro (decisione tassonomia: fuori dalle 8 famiglie del questionario)."""
    if frac < 0.001:
        return normalize_verdict(
            {"executed": False, "confidence_tier": "FAIL_CONFIRMED",
             "confirmed_regions": [], "problems": ["NO_OP"], "families": {"NOA": True},
             "rationale": f"change fraction {frac:.4f} ~ identical"})
    if frac > 0.5:
        return normalize_verdict(
            {"executed": None, "confidence_tier": "FAIL_LIKELY",
             "confirmed_regions": [{"bbox": b, "label": "changed"} for b in boxes[:5]],
             "problems": ["FULL_REDRAW"], "families": {"LSE": True},
             "rationale": f"change fraction {frac:.3f} too large for a targeted edit"})
    return normalize_verdict(
        {"executed": None, "confidence_tier": "UNCERTAIN",
         "confirmed_regions": [{"bbox": b, "label": "changed"} for b in boxes[:5]],
         "problems": [], "rationale": f"localized change fraction {frac:.3f}"})

# ---------------------------------------------------------------- annotate -----
def annotate(before, after, verdict, diff_boxes, out_path):
    W, H = after.size
    canvas = Image.new("RGB", (W * 2 + 30, H + 60), "white")
    canvas.paste(before, (10, 50)); canvas.paste(after, (W + 20, 50))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    tier = verdict.get("confidence_tier", "UNCERTAIN")
    color = {"PASS_CONFIRMED": "green", "PASS_LIKELY": "olive", "UNCERTAIN": "orange",
             "FAIL_LIKELY": "darkred", "FAIL_CONFIRMED": "red"}.get(tier, "black")
    d.text((10, 8), "BEFORE", fill="black", font=font)
    d.text((W + 20, 8), f"AFTER  [{tier}]  {','.join(verdict.get('problems', []))}",
           fill=color, font=font)
    d.text((10, 30), verdict.get("rationale", "")[:120], fill="gray", font=font)
    # diff boxes (gray) on AFTER
    for x0, y0, x1, y1 in diff_boxes:
        d.rectangle([W + 20 + x0, 50 + y0, W + 20 + x1, 50 + y1], outline="gray", width=1)
    # model-confirmed regions (tier color) on AFTER
    for reg in verdict.get("confirmed_regions", []):
        try:
            x0, y0, x1, y1 = reg["bbox"]
            d.rectangle([W + 20 + x0, 50 + y0, W + 20 + x1, 50 + y1], outline=color, width=2)
            d.text((W + 20 + x0, 50 + y0 - 14), str(reg.get("label", ""))[:30], fill=color, font=font)
        except Exception:
            pass
    canvas.save(out_path)

# ---------------------------------------------------------------- main ---------
PATH_COLS = ("original_image_path", "output_path", "source_image_path", "prompt_path")


def riancora_path(p):
    """Un path scritto da una run vecchia punta a dove stava il progetto allora.
    Se non esiste, si riancora sul segmento bulk_runs/ sotto la radice attuale."""
    if not p or os.path.exists(p):
        return p
    q = p.replace("\\", "/")
    i = q.lower().rfind("/bulk_runs/")
    if i < 0:
        return p
    cand = os.path.join(ROOT, q[i + 1:].replace("/", os.sep))
    return cand if os.path.exists(cand) else p


def iter_rows(run):
    for method, f in (("zero", "zero_results.csv"), ("three", "three_results.csv")):
        p = os.path.join(BULK, run, f)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("status") == "ok":
                    for c in PATH_COLS:
                        if r.get(c):
                            r[c] = riancora_path(r[c])
                    yield r

def iter_gold_rows(gold_path):
    """Righe dal gold_manifest.csv (432): path relativi alla ROOT, pair_id incluso."""
    with open(gold_path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            r["original_image_path"] = os.path.join(ROOT, r["before_path"])
            r["output_path"] = os.path.join(ROOT, r["after_path"])
            r["source_image_name"] = r.get("source_image_name", "")
            yield r

def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--run", help="run dir name under bulk_runs/")
    src.add_argument("--gold", help="path a gold_manifest.csv (validazione judge, 432 coppie)")
    ap.add_argument("--backend", choices=["ollama", "vllm", "openai", "heuristic"],
                    default="ollama")
    ap.add_argument("--model", default="qwen2.5-vl:7b",
                    help="con --backend openai e questo default si usa gpt-5.6-terra")
    ap.add_argument("--reasoning-effort", default="low",
                    choices=["low", "medium", "high", "default"],
                    help="solo --backend openai; 'default' lascia decidere al modello")
    ap.add_argument("--image-detail", default="high", choices=["low", "high", "auto"],
                    help="solo --backend openai; 'high' = 1.200 patch per immagine 1280x960")
    ap.add_argument("--host", default=os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    ap.add_argument("--prompt-version", choices=["v1", "v2", "v3", "v3a"], default="v2",
                    help="v3 = domande, sottotipi, grana e regole della crowd app v2 "
                         "(judge_v3.py); v2 = 8 famiglie v1 + Accuracy 1-4; v1 = 10 codici")
    ap.add_argument("--out-dir", help="cartella di uscita (default: gold_eval per --gold "
                    "v1/v2, gold_eval_v3_<fewshot|nofewshot> per --gold v3, "
                    "bulk_runs/<run>/_eval[_v3] per --run)")
    ap.add_argument("--workers", type=int, default=1,
                    help="richieste parallele al judge (vLLM le mette in batch; 16-32 sul box)")
    ap.add_argument("--no-annotate", action="store_true",
                    help="niente PNG affiancati (consigliato per i 42k)")
    ap.add_argument("--max-errori-consecutivi", type=int, default=40,
                    dest="max_errori_consecutivi",
                    help="si ferma dopo tanti judge error di fila: server caduto, "
                         "quello che segue non sarebbe un verdetto")
    ap.add_argument("--resume", action="store_true",
                    help="riusa i JSON già scritti in --out-dir (run lunghe, es. 42k)")
    ap.add_argument("--fewshot", help="path a fewshot_examples.json (pack della tesi)")
    ap.add_argument("--sample", type=int, default=0, help="0 = all")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--auto-tiers", default=",".join(DEFAULT_AUTO),
                    help="comma tiers handled WITHOUT human eye")
    ap.add_argument("--register-prompt", action="store_true",
                    help="scrive il template v2 in prompt_book.json ed esce")
    ap.add_argument("--blocco", default="", help="blocco del piano (es. P0, P2): "
                    "finisce nel registro delle run, docs/registro_run.csv")
    ap.add_argument("--nota", default="", help="nota libera per il registro")
    args = ap.parse_args()

    if args.register_prompt:
        register_prompt(); return
    if args.backend == "openai" and args.model == "qwen2.5-vl:7b":
        args.model = "gpt-5.6-terra"      # il default di Ollama non esiste sull'API
    if not (args.run or args.gold):
        ap.error("serve --run oppure --gold")

    auto = set(args.auto_tiers.split(","))
    v3 = args.prompt_version == "v3"
    fewshot = load_fewshot(args.fewshot, args.prompt_version) if args.fewshot else None
    if args.gold:
        default_dir = (os.path.join(ROOT, f"gold_eval_v3_{'fewshot' if fewshot else 'nofewshot'}")
                       if v3 else os.path.join(ROOT, "gold_eval"))
        rows = list(iter_gold_rows(args.gold))
        src_name = args.gold
    else:
        default_dir = os.path.join(BULK, args.run, "_eval_v3" if v3 else "_eval")
        rows = list(iter_rows(args.run))
        src_name = args.run
    out_dir = args.out_dir or default_dir
    if v3:
        import judge_v3
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "judge_config.json"), "w", encoding="utf-8") as f:
            json.dump({"version": judge_v3.JUDGE_VERSION,
                       "template_fingerprint": judge_v3.template_fingerprint(),
                       "backend": args.backend, "model": args.model, "host": args.host,
                       "fewshot": args.fewshot, "source": src_name, "sample": args.sample,
                       "seed": args.seed, "temperature": 0,
                       "reasoning_effort": (args.reasoning_effort
                                            if args.backend == "openai" else None),
                       "image_detail": (args.image_detail
                                        if args.backend == "openai" else None)}, f, indent=2)
    img_dir = os.path.join(out_dir, "annotated")
    json_dir = os.path.join(out_dir, "json")
    for d in (img_dir, json_dir):
        os.makedirs(d, exist_ok=True)
    prendi_lucchetto(out_dir, sys.argv)

    if args.sample and args.sample < len(rows):
        random.Random(args.seed).shuffle(rows)
        rows = rows[:args.sample]
    print(f"evaluating {len(rows)} outputs from {src_name} via {args.backend} "
          f"(prompt {args.prompt_version}, fewshot={'yes' if fewshot else 'no'})")

    report_path = os.path.join(out_dir, "eval_report.csv")
    fields = ["idx", "pair_id", "method", "category", "chart_type", "target_id",
              "confidence_tier", "executed", "accuracy", "families", "problems",
              "change_fraction", "route", "output_path", "annotated_path", "json_path"]
    if v3:
        fields[10:10] = ["subtypes", "data_integrity"]
    counts = Counter(); routes = Counter()

    def report_row(i, row, verdict, ap_path, jp):
        fams_on = [k for k, on in verdict.get("families", {}).items() if on]
        out = {"idx": i, "pair_id": row.get("pair_id", ""), "method": row["method"],
               "category": row["category"], "chart_type": row["chart_type"],
               "target_id": row.get("target_id"), "confidence_tier": verdict["confidence_tier"],
               "executed": verdict.get("executed"), "accuracy": verdict.get("accuracy"),
               "families": "|".join(fams_on),
               "problems": "|".join(verdict.get("problems", [])),
               "change_fraction": round(verdict.get("change_fraction", 0.0), 5),
               "route": verdict["route"], "output_path": row["output_path"],
               "annotated_path": "" if args.no_annotate else ap_path, "json_path": jp}
        if v3:
            out["subtypes"] = "|".join(sorted({o["subtype"] for o in
                                               verdict.get("occurrences", [])}))
            out["data_integrity"] = verdict.get("data_integrity", 0)
        return out

    def process(item):
        """One pair: reuse its JSON with --resume, otherwise judge it. Thread-safe."""
        i, row = item
        jp = os.path.join(json_dir, f"{i:06d}.json")
        ap_path = os.path.join(img_dir, f"{i:06d}.png")
        if args.resume and os.path.exists(jp):
            try:
                with open(jp, encoding="utf-8") as jf:
                    verdict = json.load(jf)
                if (verdict.get("output_path") == row["output_path"]
                        and "judge error" not in verdict.get("rationale", "")):
                    return i, report_row(i, row, verdict, ap_path, jp), verdict
            except (OSError, json.JSONDecodeError, KeyError):
                pass
        try:
            before = load_rgb(row["original_image_path"])
            after = load_rgb(row["output_path"], size=before.size)
        except Exception as e:
            print(f"  [{i}] load error: {e}")
            return i, None, None
        frac, boxes = diff_signal(before, after)
        try:
            if args.backend == "ollama":
                verdict = judge_ollama(before, after, row, args.model, args.host,
                                       args.prompt_version, fewshot)
            elif args.backend == "vllm":
                verdict = judge_vllm(before, after, row, args.model, args.host,
                                     args.prompt_version, fewshot)
            elif args.backend == "openai":
                verdict = judge_openai(before, after, row, args.model,
                                       args.prompt_version, fewshot,
                                       effort=args.reasoning_effort,
                                       detail=args.image_detail)
            else:
                verdict = judge_heuristic(before, after, row, frac, boxes)
        except Exception as e:
            verdict = normalize_verdict(
                {"executed": None, "confidence_tier": "UNCERTAIN",
                 "confirmed_regions": [], "problems": [],
                 "rationale": f"judge error: {e}"}, args.prompt_version)
        tier = verdict["confidence_tier"]
        route = ("auto_accept" if tier in auto and tier.startswith("PASS")
                 else "auto_reject" if tier in auto and tier.startswith("FAIL")
                 else "human_review")
        verdict.update(change_fraction=frac, route=route,
                       pair_id=row.get("pair_id", ""),
                       source=row.get("source_image_name"),
                       category=row["category"], chart=row["chart_type"],
                       method=row["method"], output_path=row["output_path"])
        with open(jp, "w", encoding="utf-8") as jf:
            json.dump(verdict, jf, indent=2)
        if not args.no_annotate:
            annotate(before, after, verdict, boxes, ap_path)
        return i, report_row(i, row, verdict, ap_path, jp), verdict

    from concurrent.futures import ThreadPoolExecutor
    errors = 0
    consecutivi = 0
    interrotto = False
    t_start = time.time()
    with open(report_path, "w", newline="", encoding="utf-8") as rep, \
            ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        w = csv.DictWriter(rep, fieldnames=fields); w.writeheader()
        for done, (i, out, verdict) in enumerate(pool.map(process, enumerate(rows)), 1):
            if out is None:
                continue
            w.writerow(out)
            counts[verdict["confidence_tier"]] += 1; routes[verdict["route"]] += 1
            fallita = "judge error" in verdict.get("rationale", "")
            errors += fallita
            consecutivi = consecutivi + 1 if fallita else 0
            if done % 25 == 0:
                rep.flush()
                print(f"  {done}/{len(rows)}  tiers={dict(counts)}  judge errors={errors}")
            if consecutivi >= args.max_errori_consecutivi:
                rep.flush()
                print(f"\nFERMO dopo {consecutivi} errori di fila alla coppia {done}: "
                      "il server non risponde piu'. Niente di quello che segue \n"
                      "sarebbe un verdetto. Rimetti in piedi il judge e ripeti lo \n"
                      "stesso comando con --resume: ri-giudica solo le fallite.")
                interrotto = True
                break
    if errors:
        print(f"\n{errors} judge errors: rerun with --resume to retry only those pairs")
    if interrotto:
        print("ATTENZIONE: report incompleto, interrotto dalla guardia. "
              "Non analizzarlo come se fosse finito.")

    print("\n=== tiers ===");  [print(f"  {t:15} {counts.get(t,0)}") for t in TIERS]
    print("=== routes ==="); [print(f"  {k:13} {v}") for k, v in routes.items()]
    human = routes.get("human_review", 0)
    print(f"\nhuman eye needed on {human}/{len(rows)} = "
          f"{100*human/max(1,len(rows)):.1f}%  (rest auto)")
    print(f"report: {report_path}")
    if SPEND["calls"]:
        s = SPEND
        print(f"\n=== spesa API ({args.model}) ===")
        print(f"  {s['calls']} chiamate, input {s['tok_in']} token "
              f"({100*s['cached']/max(1,s['tok_in']):.0f}% in cache), output {s['tok_out']}")
        print(f"  totale ${s['cost']:.2f} = ${s['cost']/s['calls']:.5f} per coppia "
              f"(con --resume conta solo le coppie nuove)")

    # Il registro delle run: una riga per esperimento, cosi' i numeri del paper si
    # ritrovano (docs/REGISTRO_ESPERIMENTI.md). Vale anche per i backend gratuiti.
    import registro
    fp = ""
    if v3:
        import judge_v3
        fp = judge_v3.template_fingerprint()
    p = registro.da_spend(
        args.blocco, "evaluate_outputs.py", out_dir, SPEND,
        secondi=time.time() - t_start, backend=args.backend, modello=args.model,
        shot="few-shot" if fewshot else "zero-shot",
        prompt_version=args.prompt_version, n_item=len(rows), fingerprint=fp,
        note=(args.nota or "") + (f" | {errors} judge errors" if errors else ""))
    if p:
        print(f"registro: riga aggiunta in {p}")

if __name__ == "__main__":
    main()

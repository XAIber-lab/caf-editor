#!/usr/bin/env python3
"""Measured cost of one judge v3 call and one image regeneration via the OpenAI API.

    python probe_costi_api.py                 # solo judge (pochi centesimi)
    python probe_costi_api.py --image         # aggiunge 1 rigenerazione gpt-image-1.5
    python probe_costi_api.py --write         # anche docs/costi_api.csv

Spende crediti veri: ogni riga della tabella e' una chiamata. Serve a dare numeri
rigenerabili al piano in `docs/PIANO_CREDITI_API.md` invece di stime a memoria.
Ogni configurazione viene chiamata due volte: la prima paga l'input pieno, la
seconda prende il prompt caching (il prefisso few-shot e la tassonomia non
cambiano fra coppie), che e' il regime vero di una run da centinaia di coppie.
"""
import argparse, csv, json, os, time

from dotenv import load_dotenv
from PIL import Image

import evaluate_outputs as ev
import registro

ROOT = os.path.dirname(os.path.abspath(__file__))

# I prezzi per 1M token stanno in `evaluate_outputs.OPENAI_PRICES`: una copia sola,
# nel modulo che spende. Qui restano solo quelli delle immagini.
PRICES = ev.OPENAI_PRICES
IMG_PRICES = {"gpt-image-1.5": (5.00, 8.00, 32.00)}   # testo in, immagine in, immagine out

GOLD = 432          # coppie del gold (gold_manifest.csv)
CROWD = 96          # coppie etichettate dalla crowd (config.POOL_SIZE)
CORPUS = 42550      # coppie dei run bulk


def blocks(text, images, detail="high"):
    return ([{"type": "text", "text": text}] +
            [{"type": "image_url",
              "image_url": {"url": "data:image/png;base64," + ev.b64(im), "detail": detail}}
             for im in images])


def judge_call(client, model, effort, row, shots):
    msgs = []
    for s in shots:                                    # prefisso stabile: va in cache
        msgs.append({"role": "user", "content": blocks(s["user_text"], s["images"])})
        msgs.append({"role": "assistant", "content": s["assistant_text"]})
    msgs.append({"role": "user",
                 "content": blocks(ev.build_prompt(row, "v3"),
                                   [ev.load_rgb(row["before_path"]),
                                    ev.load_rgb(row["after_path"])])})
    kw = {"reasoning_effort": effort} if effort else {}
    t0 = time.time()
    r = client.chat.completions.create(model=model, messages=msgs,
                                       response_format={"type": "json_object"}, **kw)
    dt = time.time() - t0
    u = r.usage
    cached = getattr(getattr(u, "prompt_tokens_details", None), "cached_tokens", 0) or 0
    reas = getattr(getattr(u, "completion_tokens_details", None), "reasoning_tokens", 0) or 0
    pin, pcache, pout = PRICES[model]
    cost = ((u.prompt_tokens - cached) * pin + cached * pcache
            + u.completion_tokens * pout) / 1e6
    try:
        v = ev.normalize_verdict(json.loads(r.choices[0].message.content), "v3")
        verdict = f'{v["confidence_tier"]}/exec={v["executed"]}'
    except Exception as e:
        verdict = f"PARSE FAIL: {type(e).__name__}"
    return dict(tok_in=u.prompt_tokens, cached=cached, tok_out=u.completion_tokens,
                reasoning=reas, seconds=round(dt, 1), cost=cost, verdict=verdict)


def image_call(client, row):
    """Una rigenerazione come quelle del corpus: gpt-image-1.5, quality medium."""
    prompt = ("Remove exactly one bar from this bar chart: the bar with id 1. Keep every "
              "other bar, the axes, the gridlines, the legend, the colours and the "
              "resolution identical to the input. Change nothing else.")
    t0 = time.time()
    with open(row["before_path"], "rb") as f:
        r = client.images.edit(model="gpt-image-1.5", image=f, prompt=prompt,
                               quality="medium", size="1536x1024")
    dt = time.time() - t0
    u, d = r.usage, getattr(r.usage, "input_tokens_details", None)
    txt, img = getattr(d, "text_tokens", 0) or 0, getattr(d, "image_tokens", 0) or 0
    ptxt, pimg, pout = IMG_PRICES["gpt-image-1.5"]
    cost = (txt * ptxt + img * pimg + u.output_tokens * pout) / 1e6
    return dict(tok_in=txt + img, cached=0, tok_out=u.output_tokens, reasoning=0,
                seconds=round(dt, 1), cost=cost, verdict="immagine generata")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", default="gold_manifest.csv")
    ap.add_argument("--fewshot", default="fewshot_pack/fewshot_examples.json")
    ap.add_argument("--image", action="store_true", help="aggiunge 1 rigenerazione (paga)")
    ap.add_argument("--write", action="store_true", help="scrive docs/costi_api.csv")
    args = ap.parse_args()

    load_dotenv(os.path.join(ROOT, ".env"))
    from openai import OpenAI
    client = OpenAI()

    row = next(iter(csv.DictReader(open(args.gold, encoding="utf-8"))))
    shots = ev.load_fewshot(args.fewshot, "v3")
    print(f"coppia {row['pair_id']} ({row['chart_type']}/{row['category']}), "
          f"immagini {ev.load_rgb(row['before_path']).size}, "
          f"prompt v3 {len(ev.build_prompt(row, 'v3'))} caratteri, "
          f"few-shot {len(shots)} esempi = {sum(len(s['images']) for s in shots)} immagini\n")

    plan = [(m, e, s) for m in ("gpt-5.6-luna", "gpt-5.6-terra")
            for e in ("low", None) for s in (False, True)]
    print(f"{'configurazione':38} {'in':>7} {'cache':>7} {'out':>6} {'s':>5} "
          f"{'$/coppia':>9} {'96':>8} {'432':>8} {'42550':>10}")
    out = []
    for model, effort, few in plan:
        name = f"{model} {effort or 'default'} {'few-shot' if few else 'zero-shot'}"
        try:
            for attempt in ("freddo", "in cache"):      # la seconda misura il regime vero
                m = judge_call(client, model, effort, row, shots if few else [])
                label = f"{name} ({attempt})"
                print(f"{label:38} {m['tok_in']:7} {m['cached']:7} {m['tok_out']:6} "
                      f"{m['seconds']:5} {m['cost']:9.5f} {m['cost']*CROWD:8.2f} "
                      f"{m['cost']*GOLD:8.2f} {m['cost']*CORPUS:10.2f}  {m['verdict']}")
                out.append(dict(configurazione=label, **m))
        except Exception as e:
            print(f"{name:38} ERRORE {type(e).__name__}: {str(e)[:120]}")
            out.append(dict(configurazione=name, tok_in=0, cached=0, tok_out=0,
                            reasoning=0, seconds=0, cost=0,
                            verdict=f"ERRORE {type(e).__name__}"))

    if args.image:
        m = image_call(client, row)
        print(f"\n{'gpt-image-1.5 medium 1536x1024':38} {m['tok_in']:7} {'':7} "
              f"{m['tok_out']:6} {m['seconds']:5} {m['cost']:9.5f}"
              f"   (960 immagini: ${m['cost']*960:.2f})")
        out.append(dict(configurazione="gpt-image-1.5 medium 1536x1024", **m))

    if args.write:
        p = os.path.join(ROOT, "docs", "costi_api.csv")
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0]))
            w.writeheader(); w.writerows(out)
        print(f"\nscritto {p}")
    registro.da_spend("misure", "probe_costi_api.py", "docs/costi_api.csv",
                      ev.SPEND, backend="openai", prompt_version="v3", n_item=1,
                      note="griglia di costo per configurazione"
                           + (" + 1 rigenerazione immagine" if args.image else ""))


if __name__ == "__main__":
    main()

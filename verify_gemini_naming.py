# verify_gemini_naming.py
# Il naming S-T.png degli output Gemini della tesi NON e' affidabile (trovato
# output "1-3.png" con contenuto dello stimolo 3, e file "i-*.png"). Questo
# script verifica il mapping output->stimolo PER CONTENUTO: ogni output viene
# confrontato (64x64, scala di grigi, L2) con i 10 stimoli del suo encoding;
# il piu' vicino vince, con margine e soglia per flaggare i casi ambigui
# (es. allucinazioni/full redraw che non somigliano a nessuno stimolo).
#
# Output: gemini_content_check.csv (file, stimolo_da_nome, stimolo_da_contenuto,
# distanza, margine, verdetto) + summary. Non modifica nulla: e' il dato di
# evidenza con cui correggere gemini_manifest.csv (link_gemini_images.py).

import csv
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(ROOT, "AI evaluation manual")
OUT = os.path.join(ROOT, "gemini_content_check.csv")

ENCODINGS = ["barchart", "linechart", "piechart", "scatterplot"]
OPS = ["colour", "delete", "generate"]
SHOTS = ["0-shot", "3-shot"]

# distanza massima per credere al match; margine minimo sul secondo classificato
MAX_DIST = 45.0
MIN_MARGIN = 8.0


def thumb(path, size=64):
    im = Image.open(path).convert("L").resize((size, size), Image.LANCZOS)
    return np.asarray(im, dtype=np.float32)


def main():
    rows = []
    for enc in ENCODINGS:
        ds_dir = os.path.join(BASE, "dataset", enc)
        stimuli = {}
        for f in sorted(os.listdir(ds_dir)):
            if f.lower().endswith(".png"):
                stimuli[os.path.splitext(f)[0]] = thumb(os.path.join(ds_dir, f))
        for op in OPS:
            for shot in SHOTS:
                leaf = os.path.join(BASE, "output", enc, op, shot)
                if not os.path.isdir(leaf):
                    continue
                for f in sorted(os.listdir(leaf)):
                    if not f.lower().endswith(".png"):
                        continue
                    t = thumb(os.path.join(leaf, f))
                    dists = {s: float(np.sqrt(((t - st) ** 2).mean()))
                             for s, st in stimuli.items()}
                    ranked = sorted(dists.items(), key=lambda kv: kv[1])
                    best, d1 = ranked[0]
                    d2 = ranked[1][1] if len(ranked) > 1 else float("inf")
                    margin = d2 - d1
                    stem = os.path.splitext(f)[0]
                    named = stem.split("-")[0]
                    if d1 > MAX_DIST:
                        verdict = "UNMATCHED"       # non somiglia a nessuno stimolo
                    elif margin < MIN_MARGIN:
                        verdict = "AMBIGUOUS"
                    elif best == named:
                        verdict = "OK"
                    else:
                        verdict = "MISMATCH"        # il nome dice un altro stimolo
                    rows.append({
                        "encoding": enc, "operation": op, "shot": shot, "file": f,
                        "stim_from_name": named, "stim_from_content": best,
                        "dist": round(d1, 1), "margin": round(margin, 1),
                        "verdict": verdict,
                    })

    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    from collections import Counter
    c = Counter(r["verdict"] for r in rows)
    print(f"{len(rows)} output verificati -> {OUT}")
    for k in ("OK", "MISMATCH", "AMBIGUOUS", "UNMATCHED"):
        print(f"  {k:10} {c.get(k, 0)}")
    print("\nMISMATCH (nome != contenuto):")
    for r in rows:
        if r["verdict"] == "MISMATCH":
            print(f"  {r['encoding']}/{r['operation']}/{r['shot']}/{r['file']}: "
                  f"nome={r['stim_from_name']} contenuto={r['stim_from_content']} "
                  f"(d={r['dist']}, margine={r['margin']})")
    print("\nUNMATCHED (probabili allucinazioni/full redraw):")
    for r in rows:
        if r["verdict"] == "UNMATCHED":
            print(f"  {r['encoding']}/{r['operation']}/{r['shot']}/{r['file']} (d={r['dist']})")


if __name__ == "__main__":
    main()

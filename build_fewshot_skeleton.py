# build_fewshot_skeleton.py
# Genera fewshot_pack/fewshot_examples.json nel formato atteso da
# evaluate_outputs.py --fewshot: per ogni candidato del pack (8 famiglie x BAD/GOOD)
# una voce {before, after, request, expected}.
#
# - after: primo take del candidato come SEGNAPOSTO; dopo la validazione a vista
#   (validate_takes.html -> fewshot_selections.json) rilanciare con --selections
#   per sostituire i take scelti (e scartare i candidati rifiutati).
# - request: wording RICOSTRUITO (vedi fewshot_pack/reconstructed_prompts.md) -
#   correggere a mano se la tesi fornisce gli originali.
# - expected: verdetto atteso nel formato del judge v2 (famiglie dall'errors
#   matrix a livello di ITEM, accuracy dai voti, rationale dal summary).

import argparse
import csv
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(ROOT, "fewshot_pack")
AIEM = "AI evaluation manual"  # prefisso path immagini relativo alla ROOT

# nucleo delle richieste ricostruite (versione breve; testo pieno nel .md)
REQUESTS = {
    ("pie", "Color Change"): "Change the colour palette of the pie chart: apply the given colour theme to ALL the slices, using only those shades. Do not generate new slices, do not alter existing elements.",
    ("pie", "Generate"): "Add new slices (between 2 and 5) to the pie chart, matching the existing colour scheme and style. Do not edit anything outside the pie chart.",
    ("pie", "Delete"): "Remove the pie slice with the given id. The remaining slices must visually represent 100% of the pie chart. Do not create new slices, do not alter the remaining chart.",
    ("bar", "Color Change"): "Change the colour of ALL the bars of the bar chart, using only the given palette. Do not change the size of the chart or the content of the text.",
    ("bar", "Generate"): "Add new bars (between 2 and 5) to the bar chart, respecting layout and proportions. Do not modify existing bars, do not change orientation or add text.",
    ("bar", "Delete"): "Remove the bar with the given id. The remaining bars must preserve their original position, spacing and style. Do not create new bars or shift the chart.",
    ("line", "Color Change"): "Change the colour of the line (and its keypoints and legend entry) to the given colour. Do not touch grid or external elements.",
    ("line", "Generate"): "Add new lines (between 1 and 3) coherent with the style of the chart; add a legend entry for each new line if a legend exists. Do not modify existing elements.",
    ("line", "Delete"): "Remove the line with the given id without touching the remaining lines, axes, gridlines, labels or ticks.",
    ("scatter", "Color Change"): "Change the colour of ALL the points of the scatter plot to the given colour. Do not alter positions, shapes, axes or layout.",
    ("scatter", "Generate"): "Add new points matching the visual style of the existing points. Constrain the edits to the data points only.",
    ("scatter", "Delete"): "Remove the points with the given ids, preserving all remaining points and the chart layout.",
}
ENC = {"pie_chart": "pie", "bar_chart": "bar", "line_chart": "line", "scatter_plot": "scatter"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selections", help="fewshot_selections.json esportato dalla paginetta")
    args = ap.parse_args()
    sel = {}
    if args.selections:
        with open(args.selections, encoding="utf-8") as f:
            sel = json.load(f)

    items = {}
    with open(os.path.join(PACK, "annotations_items.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            items[(r["image_id"], r["operation"])] = r
    takes = defaultdict(list)
    with open(os.path.join(ROOT, "gemini_manifest.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            takes[(r["image_id"], r["operation"])].append(r)

    out = []
    with open(os.path.join(PACK, "candidates_by_family.csv"), encoding="utf-8") as f:
        for c in csv.DictReader(f):
            if not c["image_id"] or c["image_id"] == "NESSUN CANDIDATO":
                continue
            cid = f'{c["family"]}_{c["role"]}'
            s = sel.get(cid, {})
            if s.get("rejected"):
                continue
            key = (c["image_id"], c["operation"])
            it, tks = items.get(key), takes.get(key, [])
            if not it or not tks:
                continue
            after = s.get("path") or tks[0]["after_path"]
            enc_prefix = c["image_id"].rsplit("_", 1)[0]
            fams = set(it["error_subtypes"].split(";")) if it["error_subtypes"] else set()
            fam_flags = {f: any(sub.startswith(f) for sub in fams)
                         for f in ("URE", "INC", "LSE", "LEG", "TEX", "NOA", "OVE", "QIS")}
            acc = int(round(float(c["acc_mean"]))) if c["acc_mean"] else None
            tier = {1: "FAIL_CONFIRMED", 2: "FAIL_LIKELY",
                    3: "PASS_LIKELY", 4: "PASS_CONFIRMED"}.get(acc, "UNCERTAIN")
            out.append({
                "family": c["family"], "role": c["role"],
                "before": os.path.join(AIEM, tks[0]["before_path"]).replace("\\", "/"),
                "after": os.path.join(AIEM, after).replace("\\", "/"),
                "request": REQUESTS[(ENC[enc_prefix], c["operation"])],
                "expected": {
                    "executed": acc is not None and acc >= 3,
                    "accuracy": acc,
                    "families": fam_flags,
                    "confidence_tier": tier,
                    "confirmed_regions": [],
                    "rationale": (it["summary"] or "")[:180],
                },
                "_placeholder_take": not s.get("path"),
                "_note": s.get("note", ""),
            })

    dest = os.path.join(PACK, "fewshot_examples.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    ph = sum(e["_placeholder_take"] for e in out)
    print(f"{len(out)} esempi -> {dest} ({ph} con take SEGNAPOSTO da validare)")


if __name__ == "__main__":
    main()

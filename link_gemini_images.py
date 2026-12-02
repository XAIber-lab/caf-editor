# link_gemini_images.py
# Collega le immagini generate dell'esperimento Gemini 2.0 Flash
# ("AI evaluation manual/output") ai voti item-level del workbook della tesi
# ("Gemini 2.0 Flash (Image Generation) Experimental.xlsx", foglio "Pivot Table 1").
#
# Output: gemini_manifest.csv - una riga per PNG generato, con path BEFORE
# (stimolo in dataset/) e Accuracy 1-4 dell'item (encoding x stimolo x task x metodo).
# I voti del workbook sono a livello di ITEM, non di singolo take: la colonna
# `accuracy_item` si applica a tutti i take dello stesso item.
#
# Deterministico, nessuna API. Rieseguibile: sovrascrive il CSV.

import csv
import os
import re
import openpyxl

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AI evaluation manual")
XLSX = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "Gemini 2.0 Flash (Image Generation) Experimental.xlsx")
OUT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gemini_manifest.csv")

ENC_MAP = {  # cartella -> prefisso Image_ID nel workbook
    "barchart": "bar_chart",
    "linechart": "line_chart",
    "piechart": "pie_chart",
    "scatterplot": "scatter_plot",
}
OP_MAP = {"colour": "Color Change", "generate": "Generate", "delete": "Delete"}
SHOT_MAP = {"0-shot": "Zero-Shot", "3-shot": "Three-Shot"}

ACC_LABEL = {1: "BAD", 2: "ALMOST BAD", 3: "ALMOST GOOD", 4: "COMPLETE"}


def load_grades():
    """(image_id, task, method) -> accuracy 1-4 dal foglio Pivot Table 1."""
    wb = openpyxl.load_workbook(XLSX, read_only=True)
    ws = wb["Pivot Table 1"]
    grades = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        image_id, _, task, method, score = row[0], row[1], row[2], row[3], row[4]
        if image_id and task and method and score is not None:
            grades[(str(image_id).strip(), str(task).strip(), str(method).strip())] = float(score)
    return grades


def parse_stem(stem):
    """'10-2' -> ('10', '2'); '1' -> ('1', 'base') (primo save di edit() in main.py).

    Caso anomalo: scatterplot/generate ha file 'i-*.png' (leak della variabile di
    loop). RISOLTO 2026-07-13 via content-check: i = stimolo 1 (i.png 3-shot ha
    distanza 0.4 dallo stimolo 1); il mapping avviene in main()."""
    m = re.fullmatch(r"([A-Za-z0-9]+?)(?:-(\d+))?", stem)
    if not m:
        return None, None
    return m.group(1), m.group(2) if m.group(2) is not None else "base"


def load_content_check():
    """gemini_content_check.csv (da verify_gemini_naming.py): il naming S-T.png
    NON e' affidabile (31 mismatch verificati). Chiave: (enc, op, shot, file)."""
    path = os.path.join(os.path.dirname(BASE), "gemini_content_check.csv")
    check = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                check[(r["encoding"], r["operation"], r["shot"], r["file"])] = r
    return check


def main():
    grades = load_grades()
    check = load_content_check()
    rows = []
    ungraded, missing_before = [], []

    for enc_dir, enc_id in ENC_MAP.items():
        for op_dir, task in OP_MAP.items():
            for shot_dir, method in SHOT_MAP.items():
                leaf = os.path.join(BASE, "output", enc_dir, op_dir, shot_dir)
                if not os.path.isdir(leaf):
                    continue
                for fname in sorted(os.listdir(leaf)):
                    if not fname.lower().endswith(".png"):
                        continue
                    stim, take = parse_stem(fname[:-4])
                    if stim is None:
                        continue
                    # correzione dal content-check: MISMATCH -> vince il contenuto;
                    # 'i' -> stimolo 1 (i.png 3-shot dista 0.4 dallo stimolo 1)
                    chk = check.get((enc_dir, op_dir, shot_dir, fname), {})
                    verdict = chk.get("verdict", "")
                    stim_source = "name"
                    if verdict == "MISMATCH":
                        stim, stim_source = chk["stim_from_content"], "content"
                    elif stim == "i":
                        stim, stim_source = "1", "inferred"
                    image_id = f"{enc_id}_{stim}"
                    acc = grades.get((image_id, task, method))
                    before = os.path.join(BASE, "dataset", enc_dir, f"{stim}.png")
                    if not os.path.isfile(before):
                        missing_before.append(os.path.join(leaf, fname))
                        before = ""
                    if acc is None:
                        ungraded.append((image_id, task, method))
                    rows.append({
                        "pair_id": f"gemini_{enc_dir}_{op_dir}_{shot_dir}_{stim}_{take}",
                        "encoding": enc_dir,
                        "image_id": image_id,
                        "stimulus": stim,
                        "operation": task,
                        "shot": method,
                        "take": take,
                        "before_path": os.path.relpath(before, BASE) if before else "",
                        "after_path": os.path.relpath(os.path.join(leaf, fname), BASE),
                        "accuracy_item": "" if acc is None else int(acc),
                        "accuracy_label": "" if acc is None else ACC_LABEL[int(acc)],
                        "stim_source": stim_source,
                        "naming_verdict": verdict,
                    })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # --- report di copertura ---
    graded_rows = [r for r in rows if r["accuracy_item"] != ""]
    items_with_imgs = {(r["image_id"], r["operation"], r["shot"]) for r in graded_rows}
    print(f"PNG generati totali:        {len(rows)}")
    print(f"  con voto item-level:      {len(graded_rows)}")
    print(f"  senza voto nel workbook:  {len(rows) - len(graded_rows)}")
    print(f"Item del workbook (66):     {len(items_with_imgs)} coperti da >=1 immagine")
    missing_items = set(grades) - items_with_imgs
    if missing_items:
        print("Item del workbook SENZA immagini:")
        for it in sorted(missing_items):
            print("  ", it)
    if ungraded:
        from collections import Counter
        print("Item con immagini ma senza voto (stimoli extra?):")
        for it, n in sorted(Counter(ungraded).items()):
            print(f"   {it}  x{n}")
    if missing_before:
        print("AFTER senza BEFORE in dataset/:")
        for p in missing_before:
            print("  ", p)
    print(f"\nManifest scritto: {OUT_CSV}")


if __name__ == "__main__":
    main()

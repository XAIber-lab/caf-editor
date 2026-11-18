#!/usr/bin/env python3
"""
build_gemini_ground_truth.py
============================

Rende machine-readable l'esperimento human-eval su **Gemini 2.0 Flash (Image
Generation)** e lo lega alle immagini in `AI evaluation manual/output/`, in modo
che le etichette umane siano usabili come *validation set* del judge VLM
(charter: la validazione contro etichette umane viene PRIMA dello scoring di
massa).

NON consuma API. Deterministico e rigenerabile (build_recap-style).

Sorgenti
--------
1. Filesystem  : AI evaluation manual/output/<chart>/<op>/<shot>/<idx>[-<var>].png
                 + before  = AI evaluation manual/dataset/<chart>/<idx>.png
                 + spec    = AI evaluation manual/output/<chart>/JSON/<idx>.txt
2. Excel       : Gemini 2.0 Flash (Image Generation) Experimental.xlsx
                 - "Pivot Table 1"     -> label per (encoding, instance, task, shot) score 1-4
                 - "Ordered by result" -> per (encoding, instance, op): MARK, CAF, #acceptable, summary
                 - "Errors table"      -> tassonomia errori + occorrenze per instance
                 - "Taxonomy of rules" -> regole Control / Avoid / Fix

Output (cartella gemini_ground_truth/)
--------------------------------------
- image_manifest.csv        ogni PNG con provenienza completa (cella, before, spec)
- human_labels_pivot.csv    66 label numeriche fini (con shot)   [validation grain]
- human_labels_instance.csv 33 label per instance-op (CAF + summary, aggregato shot)
- error_taxonomy.csv        definizioni codici errore + regole CAF collegate
- error_occurrences.csv     occorrenze errore in forma lunga (type x op x instance)
- caf_rules.csv             tassonomia regole Control/Avoid/Fix
- validation_set.csv        JOIN immagini <-> label (il set per validare il judge)
- coverage_report.md        cosa e' etichettato, cosa no, gap, assunzioni
"""

from __future__ import annotations

import csv
import re
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

warnings.filterwarnings("ignore")

try:
    import openpyxl
except ImportError:
    sys.exit("openpyxl mancante: pip install openpyxl")

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parent
XLSX = ROOT / "Gemini 2.0 Flash (Image Generation) Experimental.xlsx"
EVAL_DIR = ROOT / "AI evaluation manual"
OUTPUT_DIR = EVAL_DIR / "output"
DATASET_DIR = EVAL_DIR / "dataset"
OUT = ROOT / "gemini_ground_truth"


def rel(p: Path) -> str:
    """Path relativo alla root, forward-slash (portabile fra macchine)."""
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


# --------------------------------------------------------------------------- #
# Normalizzatori canonici (encoding / op / shot)
# --------------------------------------------------------------------------- #
ENCODING = {  # folder + label vocab -> canonico
    "barchart": "BAR", "bar chart": "BAR", "bar_chart": "BAR", "bar": "BAR",
    "linechart": "LINE", "line chart": "LINE", "line_chart": "LINE", "line": "LINE",
    "piechart": "PIE", "pie chart": "PIE", "pie_chart": "PIE", "pie": "PIE",
    "scatterplot": "SCATTER", "scatter plot": "SCATTER",
    "scatter_plot": "SCATTER", "scatter": "SCATTER",
}
OP = {  # folder + label vocab -> canonico
    "colour": "COLOUR", "color change": "COLOUR", "color": "COLOUR", "colour change": "COLOUR",
    "generate": "GENERATE",
    "delete": "DELETE",
}
SHOT = {
    "0-shot": "ZERO", "zero-shot": "ZERO", "zero shot": "ZERO", "0shot": "ZERO",
    "3-shot": "THREE", "three-shot": "THREE", "three shot": "THREE", "3shot": "THREE",
}
# nomi cartella su disco (per ricostruire i path)
ENC_FOLDER = {"BAR": "barchart", "LINE": "linechart", "PIE": "piechart", "SCATTER": "scatterplot"}


def norm(table: dict, val) -> str | None:
    if val is None:
        return None
    return table.get(str(val).strip().lower())


def parse_element(s):
    """'BAR.1' / 'scatter_plot_2' / 'pie_chart_1' -> (encoding, instance:int)."""
    if s is None:
        return None, None
    s2 = re.sub(r"[._]", " ", str(s).strip())        # underscore/punto -> spazio
    m = re.match(r"^(.+?)\s+(\d+)\s*$", s2)
    if m:
        return norm(ENCODING, m.group(1).strip()), int(m.group(2))
    return None, None


# --------------------------------------------------------------------------- #
# 1. IMAGE MANIFEST  (filesystem crawl)
# --------------------------------------------------------------------------- #
IMG_EXT = (".png", ".jpg", ".jpeg")
# prefisso alfanumerico + variante opzionale. Il prefisso NON e' sempre un intero
# (es. scatter/generate usa 'i-1.png'): lo si cattura comunque e si flagga.
FNAME_RE = re.compile(r"^([A-Za-z0-9]+?)(?:-(\d+))?\.(png|jpe?g)$", re.IGNORECASE)


def build_manifest() -> list[dict]:
    rows: list[dict] = []
    if not OUTPUT_DIR.is_dir():
        print(f"  ! output dir mancante: {OUTPUT_DIR}", file=sys.stderr)
        return rows
    for chart_dir in sorted(p for p in OUTPUT_DIR.iterdir() if p.is_dir()):
        enc = norm(ENCODING, chart_dir.name)
        if enc is None:
            continue
        for op_dir in sorted(p for p in chart_dir.iterdir() if p.is_dir()):
            op = norm(OP, op_dir.name)
            if op is None:  # es. cartella JSON
                continue
            for shot_dir in sorted(p for p in op_dir.iterdir() if p.is_dir()):
                shot = norm(SHOT, shot_dir.name)
                if shot is None:
                    continue
                for img in sorted(p for p in shot_dir.iterdir()
                                  if p.suffix.lower() in IMG_EXT):
                    m = FNAME_RE.match(img.name)
                    prefix = m.group(1) if m else img.stem.split("-")[0]
                    numeric = prefix is not None and prefix.isdigit()
                    idx = int(prefix) if numeric else None
                    var = int(m.group(2)) if (m and m.group(2) is not None) else None
                    before = DATASET_DIR / chart_dir.name / f"{idx}.png" if idx is not None else None
                    jsonf = chart_dir / "JSON" / f"{idx}.txt" if idx is not None else None
                    rows.append({
                        "path": rel(img),
                        "chart_folder": chart_dir.name,
                        "encoding": enc,
                        "op": op,
                        "shot": shot,
                        "source_idx": idx if idx is not None else "",
                        "raw_prefix": prefix or "",
                        "variant": var if var is not None else "",
                        "is_base": (m is not None and var is None),
                        "needs_reconcile": not numeric,   # prefisso non-intero -> da mappare a mano
                        "filename": img.name,
                        "before_path": rel(before) if before else "",
                        "before_exists": bool(before and before.exists()),
                        "json_path": rel(jsonf) if jsonf else "",
                        "json_exists": bool(jsonf and jsonf.exists()),
                    })
    return rows


# --------------------------------------------------------------------------- #
# Excel helpers
# --------------------------------------------------------------------------- #
def load_wb():
    if not XLSX.exists():
        sys.exit(f"Excel mancante: {XLSX}")
    return openpyxl.load_workbook(XLSX, data_only=True)


def cell(ws, r, c):
    return ws.cell(r, c).value


# --------------------------------------------------------------------------- #
# 2. human_labels_pivot  ("Pivot Table 1")  -- grana fine, con shot
# --------------------------------------------------------------------------- #
def build_pivot_labels(wb) -> list[dict]:
    ws = wb["Pivot Table 1"]
    rows = []
    for r in range(2, ws.max_row + 1):
        image_id = cell(ws, r, 1)
        if image_id is None:
            continue
        enc, inst = parse_element(image_id)
        op = norm(OP, cell(ws, r, 3))
        shot = norm(SHOT, cell(ws, r, 4))
        score = cell(ws, r, 5)
        if None in (enc, inst, op, shot) or score is None:
            continue
        rows.append({
            "image_id": str(image_id).strip(),
            "encoding": enc,
            "instance": inst,
            "op": op,
            "shot": shot,
            "accuracy_score": int(score) if float(score).is_integer() else float(score),
        })
    return rows


# --------------------------------------------------------------------------- #
# 3. human_labels_instance  ("Ordered by result")  -- CAF + summary, agg. shot
#    colonne A..K + blocco element in T..Y (20..25)
# --------------------------------------------------------------------------- #
def build_instance_labels(wb) -> list[dict]:
    ws = wb["Ordered by result"]
    rows = []
    for r in range(2, ws.max_row + 1):
        element = cell(ws, r, 21)   # 'BAR.1'
        if element is None:
            continue
        enc, inst = parse_element(element)
        op = norm(OP, cell(ws, r, 20)) or norm(OP, cell(ws, r, 1))
        mark = cell(ws, r, 22)
        if None in (enc, inst, op):
            continue
        mult = cell(ws, r, 11)      # '2/6'
        n_acc, n_tests = "", ""
        if isinstance(mult, str) and "/" in mult:
            a, b = mult.split("/", 1)
            n_acc, n_tests = a.strip(), b.strip()
        outcome = cell(ws, r, 8)    # ratio 0..1
        rows.append({
            "encoding": enc,
            "instance": inst,
            "op": op,
            "mark": int(mark) if isinstance(mark, (int, float)) and float(mark).is_integer() else mark,
            "control": bool(cell(ws, r, 2)),
            "avoid": bool(cell(ws, r, 3)),
            "fix": bool(cell(ws, r, 4)),
            "n_tests": n_tests or (int(cell(ws, r, 5)) if cell(ws, r, 5) else ""),
            "n_acceptable": n_acc,
            "acceptable_ratio": round(float(outcome), 4) if isinstance(outcome, (int, float)) else "",
            "accuracy_cat": cell(ws, r, 6) or "",
            "summary": (cell(ws, r, 7) or "").strip(),
        })
    return rows


# --------------------------------------------------------------------------- #
# 4. Errors table  -> definizioni + occorrenze long
#    Header col: 1 Cat_ID,2 Type_ID,3 Category,4 Subtype,5 Desc,6 CtrlRule,
#    7 CtrlIDs,8 AvoidRule,9 AvoidIDs,10 FixRule,11 FixIDs, 13 Activity,
#    14..24 instance flags, header names in row 1.
# --------------------------------------------------------------------------- #
INSTANCE_COLS = {  # header text -> (encoding, instance)
    "Piechart 1": ("PIE", 1), "Piechart 2": ("PIE", 2), "Piechart 3": ("PIE", 3),
    "Barchart 1": ("BAR", 1), "Barchart 2": ("BAR", 2), "Barchart 3": ("BAR", 3),
    "Linechart 1": ("LINE", 1), "Linechart 2": ("LINE", 2), "Linechart 3": ("LINE", 3),
    "Scatterplot 1": ("SCATTER", 1), "Scatterplot 2": ("SCATTER", 2),
}
ACTIVITY_TO_OP = {
    "changing colour theme of the chart": "COLOUR",
    "generating new elements of the chart": "GENERATE",
    "deleting element(s) of the chart": "DELETE",
}


def clean(v):
    if v is None:
        return ""
    s = str(v).replace("\n", " ").strip(" -\t")
    return re.sub(r"\s+", " ", s)


def build_errors(wb):
    """
    Struttura foglio: ogni error_type_id occupa 3 righe (una per activity).
    La PRIMA riga del gruppo porta la definizione completa (category, subtype,
    descrizione, regole CAF); le righe di continuazione hanno type_id = trattino
    e celle definizione vuote. => niente forward-fill fra gruppi diversi:
    la definizione si legge SOLO dalla riga d'intestazione del gruppo.
    """
    ws = wb["Errors table"]
    inst_col = {}
    for c in range(1, ws.max_column + 1):
        h = cell(ws, 1, c)
        if isinstance(h, str) and h.strip() in INSTANCE_COLS:
            inst_col[c] = INSTANCE_COLS[h.strip()]

    defs, occ = [], []
    cur_cat, cur_type = "", ""
    seen = set()
    for r in range(2, ws.max_row + 1):
        cc = clean(cell(ws, r, 1))   # clean('\n\n\n-') -> '' => continuazione
        ct = clean(cell(ws, r, 2))
        is_new_type = bool(ct) and ct != cur_type
        if cc:
            cur_cat = cc
        if ct:
            cur_type = ct

        # definizione: solo alla prima comparsa del type (letta da QUESTA riga)
        if is_new_type and cur_type not in seen:
            seen.add(cur_type)
            defs.append({
                "error_category_id": cur_cat,
                "error_type_id": cur_type,
                "category": clean(cell(ws, r, 3)),
                "subtype": clean(cell(ws, r, 4)),
                "description": clean(cell(ws, r, 5)),
                "control_rule": clean(cell(ws, r, 6)), "control_ids": clean(cell(ws, r, 7)),
                "avoid_rule": clean(cell(ws, r, 8)), "avoid_ids": clean(cell(ws, r, 9)),
                "fix_rule": clean(cell(ws, r, 10)), "fix_ids": clean(cell(ws, r, 11)),
            })

        activity = cell(ws, r, 13)
        op = ACTIVITY_TO_OP.get(clean(activity).lower()) if activity else None
        if op is None or not cur_type:
            continue
        for col, (enc, inst) in inst_col.items():
            flag = cell(ws, r, col)
            if flag is True or (isinstance(flag, str) and flag.strip().upper() == "TRUE"):
                occ.append({
                    "error_type_id": cur_type,
                    "error_category_id": cur_cat,
                    "op": op,
                    "encoding": enc,
                    "instance": inst,
                })
    return defs, occ


# --------------------------------------------------------------------------- #
# 5. Taxonomy of rules -> caf_rules.csv
#    3 blocchi affiancati: Control (col1/2), Avoid (col4/5), Fix (col7/8)
# --------------------------------------------------------------------------- #
def build_caf_rules(wb):
    ws = wb["Taxonomy of rules"]
    rows = []
    blocks = [("CONTROL", 1, 2), ("AVOID", 4, 5), ("FIX", 7, 8)]
    id_re = re.compile(r"^([A-Z]{3}-\d{3})\s*:?\s*(.*)$", re.DOTALL)
    for dim, fam_col, type_col in blocks:
        family = ""
        for r in range(3, ws.max_row + 1):
            fam = cell(ws, r, fam_col)
            typ = cell(ws, r, type_col)
            if fam:
                family = clean(fam).split(":")[0].strip()
            if not typ:
                continue
            t = str(typ).strip()
            m = id_re.match(t)
            if not m:
                continue
            rule_id = m.group(1)
            desc = re.sub(r"\s+", " ", m.group(2)).strip()
            rows.append({
                "dimension": dim,
                "family": family,
                "rule_id": rule_id,
                "description": desc,
            })
    return rows


# --------------------------------------------------------------------------- #
# 6. JOIN  ->  validation_set.csv
# --------------------------------------------------------------------------- #
def build_validation_set(manifest, pivot, instance):
    pv = {(r["encoding"], r["instance"], r["op"], r["shot"]): r for r in pivot}
    inst = {(r["encoding"], r["instance"], r["op"]): r for r in instance}
    rows = []
    for m in manifest:
        if m["source_idx"] == "":
            continue
        key = (m["encoding"], m["source_idx"], m["op"], m["shot"])
        lab = pv.get(key)
        if not lab:
            continue
        ir = inst.get((m["encoding"], m["source_idx"], m["op"]), {})
        rows.append({
            "path": m["path"],
            "before_path": m["before_path"],
            "encoding": m["encoding"],
            "instance": m["source_idx"],
            "op": m["op"],
            "shot": m["shot"],
            "variant": m["variant"],
            "is_base": m["is_base"],
            "human_score": lab["accuracy_score"],       # 1-4  <-- target del judge
            "control": ir.get("control", ""),
            "avoid": ir.get("avoid", ""),
            "fix": ir.get("fix", ""),
            "acceptable_ratio": ir.get("acceptable_ratio", ""),
            "instance_summary": ir.get("summary", ""),
        })
    return rows


# --------------------------------------------------------------------------- #
# writer
# --------------------------------------------------------------------------- #
def write_csv(name, rows, fieldnames=None):
    path = OUT / name
    if not rows:
        path.write_text("", encoding="utf-8")
        return path, 0
    fieldnames = fieldnames or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return path, len(rows)


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main():
    OUT.mkdir(exist_ok=True)
    print("build_gemini_ground_truth")
    print("=" * 60)

    manifest = build_manifest()
    wb = load_wb()
    pivot = build_pivot_labels(wb)
    instance = build_instance_labels(wb)
    err_defs, err_occ = build_errors(wb)
    caf = build_caf_rules(wb)
    valset = build_validation_set(manifest, pivot, instance)

    write_csv("image_manifest.csv", manifest)
    write_csv("human_labels_pivot.csv", pivot)
    write_csv("human_labels_instance.csv", instance)
    write_csv("error_taxonomy.csv", err_defs)
    write_csv("error_occurrences.csv", err_occ)
    write_csv("caf_rules.csv", caf)
    write_csv("validation_set.csv", valset)

    # ---------------- coverage report ---------------- #
    total_imgs = len(manifest)
    with_idx = [m for m in manifest if m["source_idx"] != ""]
    labeled_cells_present = {(r["encoding"], r["instance"], r["op"], r["shot"]) for r in pivot}
    # celle immagine effettivamente coperte da label
    img_cells = defaultdict(int)
    for m in with_idx:
        img_cells[(m["encoding"], m["source_idx"], m["op"], m["shot"])] += 1
    covered_cells = set(img_cells) & labeled_cells_present
    labels_without_images = labeled_cells_present - set(img_cells)

    # celle (enc,op,shot) che HANNO file con naming anomalo -> candidate a riconciliazione
    anomalous_folders = defaultdict(list)
    for m in manifest:
        if m["needs_reconcile"]:
            anomalous_folders[(m["encoding"], m["op"], m["shot"])].append(m["filename"])
    # indici numerici presenti per cartella (enc,op,shot)
    folder_idx = defaultdict(set)
    for m in with_idx:
        folder_idx[(m["encoding"], m["op"], m["shot"])].add(m["source_idx"])
    reconcile, genuine_gap = [], []
    for k in sorted(labels_without_images):
        enc, inst, op, shot = k
        anom = anomalous_folders.get((enc, op, shot))
        if anom:
            reconcile.append((k, sorted(set(anom))))
        else:
            genuine_gap.append((k, sorted(folder_idx.get((enc, op, shot), []))))

    per_cell = Counter((m["encoding"], m["op"], m["shot"]) for m in manifest)

    lines = []
    lines.append("# Gemini 2.0 Flash — Ground-Truth Coverage Report\n")
    lines.append("Generato da `build_gemini_ground_truth.py`. Nessuna chiamata API.\n")
    lines.append("## Sintesi\n")
    lines.append(f"- Immagini totali (output/): **{total_imgs}**")
    lines.append(f"- Immagini con source_idx parsato: **{len(with_idx)}**")
    lines.append(f"- Label numeriche fini (Pivot): **{len(pivot)}** celle (encoding×instance×op×shot)")
    lines.append(f"- Label per instance-op (CAF+summary): **{len(instance)}**")
    lines.append(f"- Immagini nel validation set (con human_score): **{len(valset)}**")
    lines.append(f"- Codici errore in tassonomia: **{len(err_defs)}** | occorrenze: **{len(err_occ)}**")
    lines.append(f"- Regole CAF: **{len(caf)}**\n")

    lines.append("## Copertura celle etichettate\n")
    lines.append(f"- Celle label totali: **{len(labeled_cells_present)}**")
    lines.append(f"- Celle label con immagini su disco: **{len(covered_cells)}**")
    lines.append(f"- Celle label senza match diretto: **{len(labels_without_images)}** "
                 f"({len(reconcile)} riconciliabili, {len(genuine_gap)} gap reali)")
    lines.append("")

    if reconcile:
        lines.append("### Da riconciliare a mano (label esiste, immagini con naming anomalo)\n")
        lines.append("La cartella ha file con prefisso non-intero: probabile instance mancante "
                     "salvata con nome diverso. Confermare la mappatura prima di includerle.\n")
        for (enc, inst, op, shot), files in reconcile:
            lines.append(f"- **{enc} inst{inst} {op} {shot}** ← candidati: `{', '.join(files)}` "
                         f"(prob. instance {inst})")
        lines.append("")
    if genuine_gap:
        lines.append("### Gap (label esiste, instance attesa assente dai file)\n")
        for (enc, inst, op, shot), present in genuine_gap:
            if present:
                lines.append(f"- **{enc} inst{inst} {op} {shot}** — instance {inst} assente; "
                             f"la cartella contiene idx {present} (verificare se {inst} è stata "
                             f"salvata con un altro numero)")
            else:
                lines.append(f"- **{enc} inst{inst} {op} {shot}** — nessun run salvato")
        lines.append("")

    lines.append("## Immagini per cella (chart × op × shot)\n")
    lines.append("| encoding | op | shot | # immagini |")
    lines.append("|---|---|---|---|")
    for k in sorted(per_cell):
        lines.append(f"| {k[0]} | {k[1]} | {k[2]} | {per_cell[k]} |")
    lines.append("")

    lines.append("## Distribuzione human_score (Pivot)\n")
    sc = Counter(r["accuracy_score"] for r in pivot)
    for s in sorted(sc):
        lines.append(f"- score {s}: {sc[s]}")
    lines.append("")

    lines.append("## Assunzioni / caveat da verificare\n")
    lines.append("- **source_idx del file == instance nel foglio label**: il file "
                 "`output/<chart>/<op>/<shot>/N-*.png` si assume derivi dal chart sorgente "
                 "`dataset/<chart>/N.png`, che corrisponde a `<encoding>_<N>` nei fogli. "
                 "Solo instance 1–3 (scatter 1–2) sono etichettate: le immagini con idx>3 "
                 "restano **non etichettate** (candidate a scoring del judge, non a validazione).")
    lines.append("- **Grana del punteggio**: lo score umano è per *cella* "
                 "(encoding×instance×op×shot), non per singola immagine. Tutte le immagini "
                 "della stessa cella ereditano lo stesso `human_score`. Se serve la label "
                 "per-immagine (quale variante era 'acceptable'), l'Excel non la registra: "
                 "andrebbe ri-annotata a mano.")
    lines.append("- **La colonna 'Image' nell'Excel è vuota**: nessun link file→riga era "
                 "salvato; il binding qui è ricostruito per chiave semantica.")
    lines.append("- **COLOUR == 'edit'** nella tassonomia dell'esperimento gpt-image-1.5 "
                 "(GENERATE/EDIT/DELETE). Mappare COLOUR→EDIT se si unificano i dataset.")
    (OUT / "coverage_report.md").write_text("\n".join(lines), encoding="utf-8")

    # ---------------- console summary ---------------- #
    print(f"  image_manifest.csv         {total_imgs:>5} rows")
    print(f"  human_labels_pivot.csv     {len(pivot):>5} rows")
    print(f"  human_labels_instance.csv  {len(instance):>5} rows")
    print(f"  error_taxonomy.csv         {len(err_defs):>5} rows")
    print(f"  error_occurrences.csv      {len(err_occ):>5} rows")
    print(f"  caf_rules.csv              {len(caf):>5} rows")
    print(f"  validation_set.csv         {len(valset):>5} rows")
    print(f"  coverage_report.md")
    print("=" * 60)
    print(f"  label cells: {len(labeled_cells_present)} | with images: {len(covered_cells)} "
          f"| labels w/o images: {len(labels_without_images)}")
    print(f"  output -> {rel(OUT)}/")


if __name__ == "__main__":
    main()

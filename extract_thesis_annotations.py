# extract_thesis_annotations.py
# Estrae dal workbook della tesi (Gemini 2.0 Flash ... Experimental.xlsx) tutto il
# materiale testuale/quantitativo che serve al few-shot pack del judge (CHECKLIST 2c):
#
#   fewshot_pack/annotations_items.csv   - 33 item (11 stimoli x 3 operazioni):
#                                          voti 3/0-shot, aggregato, variabilita',
#                                          outcome, testi di annotazione, flag errori
#   fewshot_pack/errors_matrix.csv       - matrice lunga: subtype x item -> True/False
#                                          + descrizioni + regole CAF associate (ID)
#   fewshot_pack/candidates_by_family.csv- per ognuna delle 8 famiglie: 1 candidato
#                                          BAD + 1 GOOD (selezione deterministica,
#                                          da validare A VISTA sui take)
#
# Fogli usati: Quantitative table (voti+summary), Errors table (matrice errori+regole),
# Brief Evaluation (testi Result/Variability), Pivot Table 1 (score numerici + with-fix),
# Ordered by result (outcome/acceptable). Nessuna API, deterministico, rieseguibile.

import csv
import os
from collections import defaultdict

import openpyxl

ROOT = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(ROOT, "Gemini 2.0 Flash (Image Generation) Experimental.xlsx")
MANIFEST = os.path.join(ROOT, "gemini_manifest.csv")
OUT_DIR = os.path.join(ROOT, "fewshot_pack")

# Ordine fisso degli 11 stimoli nelle colonne/blocchi del workbook
STIM_ORDER = [
    "pie_chart_1", "pie_chart_2", "pie_chart_3",
    "bar_chart_1", "bar_chart_2", "bar_chart_3",
    "line_chart_1", "line_chart_2", "line_chart_3",
    "scatter_plot_1", "scatter_plot_2",
]
OPS = ["Color Change", "Generate", "Delete"]  # ordine dentro ogni blocco/tripla
ACC_NUM = {"BAD": 1, "ALMOST BAD": 2, "ALMOST GOOD": 3, "COMPLETE": 4}
FAMILY_NAMES = {
    "URE": "Unrequested element generation", "INC": "Incorrect Color",
    "LSE": "Layout and Structural Errors", "LEG": "Legend Errors",
    "TEX": "Textual Errors", "NOA": "No Action",
    "OVE": "Overgeneration", "QIS": "Quality Issues",
}


def cellstr(v):
    return "" if v is None else str(v).strip()


def parse_quantitative(wb):
    """33 item: (stimolo, op) -> voti 3/0-shot, variabilita', CAF flags, summary."""
    ws = wb["Quantitative table"]
    grid = {r_i: row for r_i, row in enumerate(ws.iter_rows(values_only=True), 1)}
    items = {}
    for block, stim in enumerate(STIM_ORDER):
        for within, op in enumerate(OPS):
            r = 2 + block * 4 + within
            row = grid.get(r)
            if not row:
                continue
            items[(stim, op)] = {
                "activity": cellstr(row[0]),
                "acc_3shot": ACC_NUM.get(cellstr(row[2]), ""),
                "var_3shot": cellstr(row[3]),
                "acc_0shot": ACC_NUM.get(cellstr(row[7]), ""),
                "var_0shot": cellstr(row[8]),
                "caf_control": cellstr(row[12]), "caf_avoid": cellstr(row[13]),
                "caf_fix": cellstr(row[14]), "n_tests": cellstr(row[15]),
                "acc_aggregate": ACC_NUM.get(cellstr(row[16]), ""),
                "summary": cellstr(row[18]),
            }
    return items


def parse_errors_matrix(wb):
    """51 righe (17 subtype x 3 op) x 11 stimoli -> flag True/False + regole CAF."""
    ws = wb["Errors table"]
    rows = list(ws.iter_rows(values_only=True))
    subtypes, flags = {}, []  # subtype meta; righe lunghe (subtype, stim, op, flag)
    current_meta = None
    for r_i, row in enumerate(rows, 1):
        if r_i < 3 or r_i > 53:
            continue
        fam, sub = cellstr(row[0]), cellstr(row[1])
        if not sub:
            continue
        op = OPS[(r_i - 3) % 3]
        if (r_i - 3) % 3 == 0:  # riga capofila: porta descrizione + regole
            current_meta = {
                "family": fam, "subtype": sub,
                "detail": cellstr(row[3]), "description": cellstr(row[4]),
                "control_rules": cellstr(row[5]), "control_ids": cellstr(row[6]),
                "avoid_rules": cellstr(row[7]), "avoid_ids": cellstr(row[8]),
                "fix_rules": cellstr(row[9]), "fix_ids": cellstr(row[10]),
            }
            subtypes[sub] = current_meta
        for col, stim in enumerate(STIM_ORDER, start=13):
            v = row[col]
            flags.append({
                "family": fam, "subtype": sub, "image_id": stim, "operation": op,
                "flag": bool(v) if isinstance(v, bool) else cellstr(v) == "True",
            })
    return subtypes, flags


def parse_brief(wb):
    """Testi extra (Variability/Result/Summary). Blocchi: pie1=3 righe, poi 2 righe
    (colour, generate) per ciascuno dei 10 stimoli restanti, i delete mancano."""
    ws = wb["Brief Evaluation"]
    rows = [r for r in ws.iter_rows(min_row=2, values_only=True) if cellstr(r[0])]
    mapping, i = {}, 0
    for s_i, stim in enumerate(STIM_ORDER):
        n = 3 if s_i == 0 else 2
        for within in range(n):
            if i >= len(rows):
                break
            row = rows[i]
            mapping[(stim, OPS[within])] = {
                "brief_variability": cellstr(row[1]),
                "brief_result": cellstr(row[2]),
                "brief_summary": cellstr(row[4]) if len(row) > 4 else "",
            }
            i += 1
    return mapping


def parse_pivot(wb):
    """Score numerici per metodo + Average / Average WITH fix (valori cached)."""
    ws = wb["Pivot Table 1"]
    per_method, avg, avg_fix = {}, {}, {}
    task_of = {"Color Change": "Color Change", "Generate": "Generate", "Delete": "Delete"}
    for row in ws.iter_rows(min_row=2, values_only=True):
        stim, task, method, score = cellstr(row[0]), cellstr(row[2]), cellstr(row[3]), row[4]
        if not stim or task not in task_of:
            continue
        if score is not None:
            per_method[(stim, task, method)] = float(score)
        if len(row) > 5 and isinstance(row[5], (int, float)):
            avg[(stim, task)] = round(float(row[5]), 2)
        if len(row) > 6 and isinstance(row[6], (int, float)):
            avg_fix[(stim, task)] = round(float(row[6]), 2)
    return per_method, avg, avg_fix


def parse_outcome(wb):
    """Ordered by result, blocco destro: Element (es. LINE.3) + op -> MARK, outcome,
    n acceptable / n tests (blocco sinistro, stessa riga)."""
    ws = wb["Ordered by result"]
    el_map = {"PIE": "pie_chart", "BAR": "bar_chart", "LINE": "line_chart", "SCATTER": "scatter_plot"}
    op_map = {"COLOUR": "Color Change", "GENERATE": "Generate", "DELETE": "Delete"}
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if len(row) < 23:
            continue
        op, elem = cellstr(row[19]), cellstr(row[20])
        if op not in op_map or "." not in elem:
            continue
        enc, num = elem.split(".")
        stim = f"{el_map[enc.strip()]}_{num.strip()}"
        mark = row[21] if isinstance(row[21], (int, float)) else ""
        outcome = round(float(row[22]), 3) if isinstance(row[22], (int, float)) else ""
        n_tests = row[4] if isinstance(row[4], (int, float)) else ""
        n_ok = row[9] if isinstance(row[9], (int, float)) else ""
        out[(stim, op_map[op])] = {
            "mark_aggregate": mark, "outcome_ratio": outcome,
            "n_tests_obr": n_tests, "n_acceptable": n_ok,
            "multiplicity": cellstr(row[10]),
        }
    return out


def load_manifest_counts():
    """(image_id, operation) -> numero immagini e path di esempio (per shot)."""
    counts = defaultdict(lambda: {"n_png": 0, "paths": []})
    if not os.path.isfile(MANIFEST):
        return counts
    with open(MANIFEST, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["image_id"], row["operation"])
            counts[key]["n_png"] += 1
            if len(counts[key]["paths"]) < 4:
                counts[key]["paths"].append(row["after_path"])
    return counts


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    items = parse_quantitative(wb)
    subtypes, flags = parse_errors_matrix(wb)
    brief = parse_brief(wb)
    per_method, avg, avg_fix = parse_pivot(wb)
    outcome = parse_outcome(wb)
    imgs = load_manifest_counts()

    # --- errors_matrix.csv (formato lungo) ---
    with open(os.path.join(OUT_DIR, "errors_matrix.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["family", "subtype", "image_id", "operation", "flag"])
        w.writeheader()
        w.writerows(flags)

    # --- subtypes + regole CAF (per il mapping problema->fix, seme di 5b) ---
    with open(os.path.join(OUT_DIR, "error_subtypes_rules.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(next(iter(subtypes.values())).keys()))
        w.writeheader()
        w.writerows(subtypes.values())

    # --- annotations_items.csv (33 item) ---
    fam_by_item = defaultdict(set)
    for fl in flags:
        if fl["flag"]:
            fam_by_item[(fl["image_id"], fl["operation"])].add(fl["subtype"])
    rows_out = []
    for (stim, op), it in items.items():
        b = brief.get((stim, op), {})
        o = outcome.get((stim, op), {})
        im = imgs.get((stim, op), {"n_png": 0, "paths": []})
        errs = sorted(fam_by_item.get((stim, op), []))
        rows_out.append({
            "image_id": stim, "operation": op, "activity": it["activity"],
            "acc_3shot": it["acc_3shot"], "acc_0shot": it["acc_0shot"],
            "acc_aggregate": it["acc_aggregate"],
            "acc_avg": avg.get((stim, op), ""), "acc_avg_with_fix": avg_fix.get((stim, op), ""),
            "var_3shot": it["var_3shot"], "var_0shot": it["var_0shot"],
            "n_tests": it["n_tests"], "n_acceptable": o.get("n_acceptable", ""),
            "outcome_ratio": o.get("outcome_ratio", ""), "multiplicity": o.get("multiplicity", ""),
            "caf_control": it["caf_control"], "caf_avoid": it["caf_avoid"], "caf_fix": it["caf_fix"],
            "error_subtypes": ";".join(errs),
            "n_error_subtypes": len(errs),
            "summary": it["summary"],
            "brief_variability": b.get("brief_variability", ""),
            "brief_result": b.get("brief_result", ""),
            "brief_summary": b.get("brief_summary", ""),
            "n_images_on_disk": im["n_png"],
        })
    with open(os.path.join(OUT_DIR, "annotations_items.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)

    # --- candidates_by_family.csv: 1 BAD + 1 GOOD per famiglia (deterministico) ---
    # BAD  = item con >=1 subtype della famiglia, accuracy media piu' bassa,
    #        tie-break: piu' subtype flaggati, poi piu' immagini su disco.
    # GOOD = item senza NESSUN subtype della famiglia, stessa operazione del BAD
    #        se possibile, accuracy media piu' alta, >=1 immagine su disco.
    by_item = {(r["image_id"], r["operation"]): r for r in rows_out}
    fam_items = defaultdict(set)
    for fl in flags:
        if fl["flag"]:
            fam_items[fl["family"]].add((fl["image_id"], fl["operation"]))

    def acc_mean(key):
        v = [per_method.get((key[0], key[1], m)) for m in ("Zero-Shot", "Three-Shot")]
        v = [x for x in v if x is not None]
        return sum(v) / len(v) if v else None

    cand_rows = []
    for fam in FAMILY_NAMES:
        flagged = [k for k in fam_items.get(fam, ()) if k in by_item]
        clean = [k for k in by_item if k not in fam_items.get(fam, ())]
        bad = min(flagged, key=lambda k: (acc_mean(k) or 9,
                                          -by_item[k]["n_error_subtypes"],
                                          -by_item[k]["n_images_on_disk"]), default=None)
        good_pool = [k for k in clean if by_item[k]["n_images_on_disk"] > 0]
        if bad and any(k[1] == bad[1] for k in good_pool):
            good_pool = [k for k in good_pool if k[1] == bad[1]]
        good = max(good_pool, key=lambda k: (acc_mean(k) or 0,
                                             by_item[k]["n_images_on_disk"]), default=None)
        for role, key in (("BAD", bad), ("GOOD", good)):
            if key is None:
                cand_rows.append({"family": fam, "family_name": FAMILY_NAMES[fam],
                                  "role": role, "image_id": "NESSUN CANDIDATO"})
                continue
            r = by_item[key]
            subs = sorted(s for s in fam_by_item.get(key, ()) if s.startswith(fam))
            cand_rows.append({
                "family": fam, "family_name": FAMILY_NAMES[fam], "role": role,
                "image_id": key[0], "operation": key[1],
                "acc_mean": acc_mean(key), "subtypes_hit": ";".join(subs),
                "n_images_on_disk": r["n_images_on_disk"],
                "example_paths": " | ".join(imgs.get(key, {}).get("paths", [])),
                "summary": r["summary"],
            })
    fields = ["family", "family_name", "role", "image_id", "operation", "acc_mean",
              "subtypes_hit", "n_images_on_disk", "example_paths", "summary"]
    with open(os.path.join(OUT_DIR, "candidates_by_family.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in cand_rows:
            w.writerow({k: r.get(k, "") for k in fields})

    print(f"item estratti: {len(rows_out)} (attesi 33)")
    print(f"flag errori:   {len(flags)} (attesi 17x3x11=561), True: {sum(f['flag'] for f in flags)}")
    print(f"subtype:       {len(subtypes)} (attesi 17)")
    print(f"candidati:     {len(cand_rows)} righe (8 famiglie x BAD/GOOD)")
    for r in cand_rows:
        print(f"  {r['family']:>3} {r['role']:<4} -> {r.get('image_id','')} "
              f"{r.get('operation','')} acc={r.get('acc_mean','')} imgs={r.get('n_images_on_disk','')}")
    print(f"\nOutput in {OUT_DIR}")


if __name__ == "__main__":
    main()

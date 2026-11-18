#!/usr/bin/env python3
"""
build_recap.py - single authoritative recap of the GEN/EDIT/DELETE image experiment.

Scans filtered_dataset/ (source pool) and bulk_runs/*/{zero,three}_results.csv
(produced outputs) and writes two clean CSVs into bulk_runs/_recap/:

  1. recap_outputs.csv  -> one row per (run, method, category, chart) + TOTAL rows.
                           How many final outputs exist, by status.
  2. recap_coverage.csv -> one row per chart type: dataset size, unique source
                           images actually used, % of filtered_dataset covered.

Run:  python build_recap.py
"""
import csv, glob, os, sys
from collections import defaultdict

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(ROOT, "filtered_dataset")
BULK = os.path.join(ROOT, "bulk_runs")
OUT = os.path.join(BULK, "_recap")
os.makedirs(OUT, exist_ok=True)

CHARTS = ["bar", "line", "pie", "scatter"]

# ---- 1. dataset size per chart ----------------------------------------------
dataset_total = {}
for c in CHARTS:
    d = os.path.join(DATASET, c)
    dataset_total[c] = sum(1 for _ in glob.glob(os.path.join(d, "*"))) if os.path.isdir(d) else 0

# ---- 2. scan run result CSVs ------------------------------------------------
# rows[(run,method,cat,chart)] = {status: count}
rows = defaultdict(lambda: defaultdict(int))
# used[chart] = set of source image names seen (any run/method) -> coverage
used = defaultdict(set)
runs = sorted(
    os.path.basename(d) for d in glob.glob(os.path.join(BULK, "*"))
    if os.path.isdir(d) and os.path.exists(os.path.join(d, "zero_results.csv"))
)

for run in runs:
    for method, fname in (("zero", "zero_results.csv"), ("three", "three_results.csv")):
        p = os.path.join(BULK, run, fname)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                cat = r.get("category", "?")
                chart = r.get("chart_type", "?")
                status = r.get("status", "?") or "?"
                rows[(run, method, cat, chart)][status] += 1
                src = r.get("source_image_name", "")
                if src and chart in dataset_total:
                    used[chart].add(src)

# ---- 3. write recap_outputs.csv ---------------------------------------------
all_status = sorted({s for v in rows.values() for s in v})
out1 = os.path.join(OUT, "recap_outputs.csv")
with open(out1, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["run", "method", "category", "chart", "total"] + [f"status_{s}" for s in all_status])
    grand = defaultdict(int)
    per_run = defaultdict(lambda: defaultdict(int))
    for key in sorted(rows):
        run, method, cat, chart = key
        st = rows[key]
        tot = sum(st.values())
        w.writerow([run, method, cat, chart, tot] + [st.get(s, 0) for s in all_status])
        grand["total"] += tot
        per_run[run]["total"] += tot
        for s in all_status:
            grand[s] += st.get(s, 0)
            per_run[run][s] += st.get(s, 0)
    w.writerow([])
    for run in runs:
        w.writerow([run, "ALL", "ALL", "ALL", per_run[run]["total"]] + [per_run[run].get(s, 0) for s in all_status])
    w.writerow(["GRAND_TOTAL", "ALL", "ALL", "ALL", grand["total"]] + [grand.get(s, 0) for s in all_status])

# ---- 4. write recap_coverage.csv --------------------------------------------
out2 = os.path.join(OUT, "recap_coverage.csv")
with open(out2, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["chart", "dataset_images", "unique_sources_used", "coverage_pct"])
    td = tu = 0
    for c in CHARTS:
        n, u = dataset_total[c], len(used[c])
        td += n; tu += u
        pct = round(100 * u / n, 3) if n else 0.0
        w.writerow([c, n, u, pct])
    w.writerow(["TOTAL", td, tu, round(100 * tu / td, 3) if td else 0.0])

# ---- 5. echo summary --------------------------------------------------------
print(f"runs scanned: {runs}")
print(f"wrote {out1}")
print(f"wrote {out2}")
print(f"GRAND TOTAL outputs: {grand['total']}")
for c in CHARTS:
    print(f"  {c:8} dataset={dataset_total[c]:6}  used={len(used[c]):6}  "
          f"cov={100*len(used[c])/dataset_total[c]:.2f}%" if dataset_total[c] else c)

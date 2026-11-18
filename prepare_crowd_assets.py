#!/usr/bin/env python3
"""Prepara gli asset della crowd app dalle 432 coppie gold.

- Copia i PNG BEFORE/AFTER in crowd_app/static/gold/ con nomi normalizzati
  (<pair_id>_before.png / <pair_id>_after.png) - 864 file, esclusi da git.
- Scrive crowd_app/data/gold_pairs.csv (metadati + nomi immagine) che pilota
  l'app: e' l'unico legame col gold_manifest, l'app non tocca bulk_runs/.

Uso (dalla root del repo, dove sta gold_manifest.csv):
    python prepare_crowd_assets.py
"""
import csv
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(ROOT, "gold_manifest.csv")
OUT_IMG = os.path.join(ROOT, "crowd_app", "static", "gold")
OUT_CSV = os.path.join(ROOT, "crowd_app", "data", "gold_pairs.csv")

FIELDS = ["pair_id", "chart_type", "category", "method", "total_elements",
          "target_id", "prompt_text", "before_img", "after_img"]


def main():
    os.makedirs(OUT_IMG, exist_ok=True)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    rows, missing = [], []
    with open(MANIFEST, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pid = r["pair_id"]
            before_img, after_img = f"{pid}_before.png", f"{pid}_after.png"
            for src_rel, dst in ((r["before_path"], before_img),
                                 (r["after_path"], after_img)):
                src = os.path.join(ROOT, src_rel)
                if not os.path.exists(src):
                    missing.append(src_rel)
                    continue
                shutil.copyfile(src, os.path.join(OUT_IMG, dst))
            rows.append({k: r[k] for k in FIELDS[:7]} |
                        {"before_img": before_img, "after_img": after_img})
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"pairs: {len(rows)}  images copied to {OUT_IMG}")
    if missing:
        print(f"MISSING {len(missing)} files:", *missing[:10], sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()

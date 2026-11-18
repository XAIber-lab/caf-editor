# sample_gold.py
# Campionamento stratificato del GOLD SET per la validazione del judge (CHECKLIST 2a,
# CHARTER Fase 0): 18 coppie/cella x 24 celle (encoding x operazione x shot) = 432,
# ~1% del set di analisi (42.190), dalle sole 2 run sequenziali bilanciate.
#
# Massimizzazione della varianza intra-strato (senza pixel-diff, non ancora
# calcolato): ordino lo strato per total_elements (cardinalita' dello stimolo),
# lo divido in 18 bin di quantile e pesco 1 coppia per bin preferendo stimoli
# (source_image_name) non ancora usati nello strato -> spread di complessita'
# + massima diversita' di stimoli. Tie-break deterministico via seed.
#
# Output: gold_manifest.csv (da CONGELARE: committare e non rigenerare piu').
# Run pilota (bulk_5_per_group, bulk_10_per_group) escluse by design.

import csv
import hashlib
import os
import random

import pandas as pd

SEED = 42
PER_CELL = 18
ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = ["bulk_seq_000200", "bulk_seq_001200"]
OUT = os.path.join(ROOT, "gold_manifest.csv")

ABS_PREFIX = ""  # nei CSV i path sono assoluti


def relpath(p):
    return p[len(ABS_PREFIX):] if isinstance(p, str) and p.startswith(ABS_PREFIX) else p


def main():
    if os.path.exists(OUT):
        raise SystemExit(f"{OUT} esiste gia': il gold set e' CONGELATO. "
                         "Rimuovilo esplicitamente se davvero vuoi rigenerarlo.")
    frames = []
    for run in RUNS:
        for meth_file in ("zero_results.csv", "three_results.csv"):
            path = os.path.join(ROOT, "bulk_runs", run, meth_file)
            df = pd.read_csv(path, dtype=str)
            df["run_name"] = run
            frames.append(df)
    data = pd.concat(frames, ignore_index=True)
    ok = data[data["status"] == "ok"].copy()
    print(f"record totali: {len(data)}, status=ok: {len(ok)}")

    ok["total_elements_n"] = pd.to_numeric(ok["total_elements"], errors="coerce").fillna(-1)
    strata = ok.groupby(["chart_type", "category", "method"])
    print(f"strati: {len(strata)} (attesi 24)")

    rng = random.Random(SEED)
    rows_out = []
    for (chart, cat, meth), g in strata:
        g = g.sort_values(
            ["total_elements_n", "source_image_name", "run_name", "round_index"]
        ).reset_index(drop=True)
        n = len(g)
        # 18 bin di quantile sull'ordinamento per cardinalita'
        picked_idx, used_sources = [], set()
        for b in range(PER_CELL):
            lo, hi = round(b * n / PER_CELL), round((b + 1) * n / PER_CELL)
            bin_idx = list(range(lo, hi))
            # shuffle deterministico del bin, poi preferisci stimoli nuovi
            key = f"{SEED}:{chart}:{cat}:{meth}:{b}"
            bin_rng = random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:12], 16))
            bin_rng.shuffle(bin_idx)
            choice = next((i for i in bin_idx
                           if g.loc[i, "source_image_name"] not in used_sources), bin_idx[0])
            picked_idx.append(choice)
            used_sources.add(g.loc[choice, "source_image_name"])
        for rank, i in enumerate(sorted(picked_idx)):
            r = g.loc[i]
            rows_out.append({
                "pair_id": f"gold_{chart}_{cat}_{meth}_{rank:02d}",
                "chart_type": chart, "category": cat, "method": meth,
                "run_name": r["run_name"], "round_index": r["round_index"],
                "cell_index": r["cell_index"],
                "source_image_name": r["source_image_name"],
                "total_elements": r["total_elements"], "target_id": r["target_id"],
                "before_path": relpath(r["original_image_path"]),
                "after_path": relpath(r["output_path"]),
                "prompt_text": r["prompt_text"],
                "seed": SEED,
            })
        uniq = len({g.loc[i, 'source_image_name'] for i in picked_idx})
        spread = (g.loc[picked_idx, 'total_elements_n'].min(),
                  g.loc[picked_idx, 'total_elements_n'].max())
        print(f"  {chart:8s} {cat:8s} {meth:5s}: n={n:5d} -> 18 "
              f"(stimoli unici {uniq}/18, elements {int(spread[0])}–{int(spread[1])})")

    assert len(rows_out) == PER_CELL * 24, f"attese {PER_CELL*24} coppie, ho {len(rows_out)}"
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)
    print(f"\ngold_manifest.csv scritto: {len(rows_out)} coppie, seed={SEED}. CONGELARE (commit).")


if __name__ == "__main__":
    main()

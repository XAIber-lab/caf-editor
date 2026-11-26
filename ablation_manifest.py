#!/usr/bin/env python3
"""Turns one ablation arm into a manifest the judge already knows how to read.

    python ablation_manifest.py --arm control
    python ablation_manifest.py --all
        -> analisi/ablation/manifest_<arm>.csv

Then the arm is scored with the judge script unchanged, no new code path:

    python evaluate_outputs.py --gold analisi/ablation/manifest_control.csv \
        --prompt-version v3 --backend vllm --out-dir analisi/ablation/eval_control \
        --no-annotate --resume

Why a manifest and not a flag on the judge. `evaluate_outputs.py` reads either a
bulk run or a gold manifest, and the arms are neither. Writing the arm in the
manifest shape keeps the judge untouched, which matters because its prompt strings
are what make the earlier runs reproducible.

The one design decision in this file. The judge is shown the SAME request for every
arm: the base request of the corpus, never the arm's engineered prompt. The arms
differ by the clauses added for the image model, and if those clauses reached the
judge it would be told what to look for in exactly the arms that are supposed to win.
`base_request` in the arm's prompt file is identical to `prompt_text` in
`gold_manifest.csv` on all 216 items (asserted here), so the arms differ only by the
image produced. The arm's own prompt travels in `arm_prompt` for provenance, and the
judge never reads that column.

The baseline arm is the corpus itself: its 216 pairs are a subset of the 432 gold
pairs, so they are already scored inside the gold evaluation of every configuration.
`--arm baseline` writes the manifest anyway (for a rerun of the judge on its own
output directory), but `analisi_ablation.py` can take the gold report instead and
spend no call at all.
"""
import argparse
import io
import os
import re

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
ABL = os.path.join(ROOT, "analisi", "ablation")
# The generator wrote the safeguard in two shapes: "IMPORTANT:" in delete and generate
# requests, "IMPORTANT fallback:" in edit requests. Matching only the first one reads
# every edit request as having no safeguard, which it does have.
CLAUSE = re.compile(r"^IMPORTANT(?: fallback)?:", re.MULTILINE)
CLAUSE_FALLBACK = re.compile(r"^IMPORTANT fallback:", re.MULTILINE)
COLS = ["pair_id", "chart_type", "category", "method", "run_name", "source_image_name",
        "total_elements", "target_id", "before_path", "after_path", "prompt_text",
        "arm", "clauses", "n_clauses", "clausola_salvaguardia", "forma_salvaguardia",
        "arm_prompt"]
# arm -> (results file, prompts file or None for the arm that has no clauses)
ARMS = {"baseline": (None, None),
        "control": ("control_results.csv", "control_prompts.csv"),
        "exec": ("exec_results.csv", "exec_prompts.csv"),
        "drift": ("drift_results.csv", None),
        "caf": ("caf_results.csv", "caf_prompts.csv")}


def load_gold(path=None):
    g = pd.read_csv(path or os.path.join(ROOT, "gold_manifest.csv"), dtype=str)
    return g.drop_duplicates("pair_id", keep="last").set_index("pair_id")


def one_per_pair(df):
    """Resumed runs can hold a failed attempt and its retry: keep the good one."""
    df = df.copy()
    df["_bad"] = df["error"].notna() & (df["error"].astype(str).str.strip() != "")
    df = df.sort_values("_bad", kind="stable")              # good rows first
    df = df.drop_duplicates("pair_id", keep="first")
    left = df[df["_bad"]]
    assert left.empty, f"{len(left)} coppie senza output: {list(left['pair_id'])[:5]}"
    return df.drop(columns="_bad").set_index("pair_id")


def build(arm, gold, abl=None):
    abl = abl or ABL
    res_name, pr_name = ARMS[arm]
    if arm == "baseline":
        nome = ("exec_results.csv" if os.path.exists(os.path.join(abl, "exec_results.csv"))
                else "control_results.csv")
        ref = one_per_pair(pd.read_csv(os.path.join(abl, nome), dtype=str))
        ids = list(ref.index)
        rows = gold.loc[ids].reset_index()
        rows["arm"] = "baseline"
        rows["clauses"] = ""
        rows["arm_prompt"] = rows["prompt_text"]
    else:
        res = one_per_pair(pd.read_csv(os.path.join(abl, res_name), dtype=str))
        ids = list(res.index)
        missing = [i for i in ids if i not in gold.index]
        assert not missing, f"{len(missing)} pair_id fuori dal manifest: {missing[:5]}"
        rows = gold.loc[ids].reset_index()
        rows["after_path"] = [res.loc[i, "out_path"] for i in ids]
        rows["arm"] = arm
        rows["clauses"] = [res.loc[i, "clauses"] if pd.notna(res.loc[i, "clauses"]) else ""
                           for i in ids]
        rows["arm_prompt"] = [res.loc[i, "prompt"] for i in ids]
        if pr_name:
            pr = pd.read_csv(os.path.join(abl, pr_name), dtype=str)
            pr = pr.drop_duplicates("pair_id", keep="last").set_index("pair_id")
            base = pr["base_request"].reindex(ids).fillna("")
            same = (base.values == rows["prompt_text"].fillna("").values)
            assert same.all(), (f"{arm}: la richiesta di base non coincide col gold su "
                                f"{int((~same).sum())} item: il giudice vedrebbe testi diversi")

    rows["n_clauses"] = [len(c.split()) if c else 0 for c in rows["clauses"]]
    testo = rows["prompt_text"].fillna("")
    rows["clausola_salvaguardia"] = testo.str.contains(CLAUSE, regex=True).astype(int)
    rows["forma_salvaguardia"] = [
        "fallback" if CLAUSE_FALLBACK.search(x) else ("important" if CLAUSE.search(x) else "")
        for x in testo]
    for c in COLS:
        if c not in rows.columns:
            rows[c] = ""
    out = os.path.join(abl, f"manifest_{arm}.csv")
    rows[COLS].to_csv(out, index=False, encoding="utf-8", lineterminator="\n")
    miss = [p for p in rows["after_path"] if not os.path.exists(os.path.join(ROOT, p))]
    print(f"{arm:<9} {len(rows):>4} coppie, {int(rows['clausola_salvaguardia'].sum()):>3} "
          f"con la clausola di salvaguardia, {len(miss)} immagini mancanti "
          f"-> {os.path.relpath(out, ROOT)}")
    if miss:
        print("   mancano:", miss[:3])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=sorted(ARMS))
    ap.add_argument("--all", action="store_true", help="tutti i bracci generati")
    ap.add_argument("--manifest", default="",
                    help="gold_manifest.csv (default) oppure corpus_manifest.csv")
    ap.add_argument("--dir", default="",
                    help="cartella dei bracci, default analisi/ablation")
    args = ap.parse_args()
    abl = args.dir or ABL
    gold = load_gold(args.manifest or None)
    if args.all or not args.arm:
        done = [a for a in ("baseline", "control", "exec", "drift", "caf")
                if a == "baseline" or os.path.exists(os.path.join(abl, ARMS[a][0]))]
        print(f"bracci presenti: {', '.join(done)}")
        for a in done:
            build(a, gold, abl)
    else:
        build(args.arm, gold, abl)


if __name__ == "__main__":
    main()

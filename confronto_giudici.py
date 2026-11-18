#!/usr/bin/env python3
"""How much does the choice of judge configuration change the verdict?

    python confronto_giudici.py --judge box_zero=gold_eval_v3_nofewshot/eval_report.csv \
        --judge luna_zero=gold_eval_v3_openai_luna_zero/eval_report.csv \
        --out confronto_giudici

L'unica analisi disponibile PRIMA che arrivino le etichette umane: non dice chi ha
ragione, dice quanto le configurazioni si somigliano. Se due giudici eterogenei (uno
locale a pesi aperti, uno di frontiera) concordano, la scelta della configurazione pesa
poco e si puo' preferire quello riproducibile; se divergono, il QWK contro la crowd
decide tutto e va riportato con l'intervallo.

Metriche e soglie sono quelle di `analisi_agreement.py` (OUTCOME_T, ACC_LABELS, le 8
famiglie da `crowd_app/taxonomy.py`), cosi' l'alfa fra giudici si legge sulla stessa
scala dell'alfa fra i 5 rater umani. Solo letture: nessuna chiamata API.

Uscite in --out: per_giudice.csv, coppie.csv, summary.json.
"""
import argparse
import itertools
import json
import os

import pandas as pd

import analisi_agreement as ag


def load_executed(path):
    """`load_judge` non porta `executed`: qui serve, ed e' il segnale piu' grezzo."""
    j = pd.read_csv(path, dtype={"pair_id": str}).drop_duplicates("pair_id", keep="last")
    if "executed" not in j.columns:
        return None
    s = j.set_index("pair_id")["executed"].astype(str).str.strip().str.lower()
    return s.map({"true": 1, "1": 1, "false": 0, "0": 0})


def per_judge(name, df, executed):
    row = {"giudice": name, "n": len(df),
           "accuracy_media": round(float(df["accuracy"].mean()), 3),
           "quota_esito_positivo": round(float((df["accuracy"] >= ag.OUTCOME_T).mean()), 3)}
    if executed is not None:
        row["quota_executed"] = round(float(executed.reindex(df.index).mean()), 3)
    for f in ag.FAMILIES:
        row[f] = round(float(df[f].mean()), 3)
    if "tier" in df.columns:
        row["tier_piu_frequente"] = df["tier"].mode().iat[0]
        row["quota_UNCERTAIN"] = round(float((df["tier"] == "UNCERTAIN").mean()), 3)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", action="append", required=True, metavar="nome=percorso")
    ap.add_argument("--out", default="confronto_giudici")
    args = ap.parse_args()

    judges, execs = {}, {}
    for spec in args.judge:
        name, _, path = spec.partition("=")
        if not path:
            name, path = os.path.splitext(os.path.basename(spec))[0], spec
        judges[name] = ag.load_judge(path)
        execs[name] = load_executed(path)
    names = list(judges)
    common = set.intersection(*(set(d.index) for d in judges.values()))
    common = sorted(common)
    print(f"{len(names)} configurazioni, {len(common)} coppie in comune a tutte\n")

    rows = [per_judge(n, judges[n].loc[common], execs[n]) for n in names]
    pairs = []
    for a, b in itertools.combinations(names, 2):
        da, db = judges[a].loc[common], judges[b].loc[common]
        r = {"a": a, "b": b, "n": len(common),
             "qwk_accuracy": round(ag.qwk(da["accuracy"], db["accuracy"]), 3),
             "accordo_esatto_accuracy": round(
                 float((da["accuracy"] == db["accuracy"]).mean()), 3),
             "accordo_esito": round(float(((da["accuracy"] >= ag.OUTCOME_T)
                                           == (db["accuracy"] >= ag.OUTCOME_T)).mean()), 3)}
        if execs[a] is not None and execs[b] is not None:
            ea, eb = execs[a].reindex(common), execs[b].reindex(common)
            r["accordo_executed"] = round(float((ea == eb).mean()), 3)
        kappas = {f: ag.kappa(da[f], db[f]) for f in ag.FAMILIES}
        r["kappa_famiglie_media"] = round(
            float(pd.Series(kappas).dropna().mean()), 3)
        for f in ag.FAMILIES:
            r[f"kappa_{f}"] = round(kappas[f], 3) if kappas[f] == kappas[f] else ""
        pairs.append(r)

    # Alfa fra configurazioni: ogni giudice e' un "rater" sulla stessa coppia.
    units_acc = [[int(judges[n].at[p, "accuracy"]) for n in names
                  if judges[n].at[p, "accuracy"] == judges[n].at[p, "accuracy"]]
                 for p in common]
    summary = {
        "configurazioni": names, "coppie_comuni": len(common),
        "alpha_accuracy_ordinal_fra_giudici": round(
            ag.kripp_alpha(units_acc, "ordinal"), 3),
        "alpha_outcome_nominal_fra_giudici": round(ag.kripp_alpha(
            [[int(v >= ag.OUTCOME_T) for v in u] for u in units_acc], "nominal"), 3),
    }
    for f in ag.FAMILIES:
        summary[f"alpha_{f}_fra_giudici"] = round(ag.kripp_alpha(
            [[int(judges[n].at[p, f]) for n in names] for p in common], "nominal"), 3)

    os.makedirs(args.out, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "per_giudice.csv"), index=False)
    pd.DataFrame(pairs).to_csv(os.path.join(args.out, "coppie.csv"), index=False)
    with open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    cols = ["giudice", "n", "accuracy_media", "quota_esito_positivo", "quota_executed"]
    print(pd.DataFrame(rows)[[c for c in cols if c in rows[0]]].to_string(index=False))
    print()
    print(pd.DataFrame(pairs)[["a", "b", "qwk_accuracy", "accordo_esatto_accuracy",
                               "accordo_esito", "accordo_executed",
                               "kappa_famiglie_media"]].to_string(index=False))
    print(f"\nalfa fra configurazioni: Accuracy (ordinale) "
          f"{summary['alpha_accuracy_ordinal_fra_giudici']}, "
          f"esito (nominale) {summary['alpha_outcome_nominal_fra_giudici']}")
    print(f"uscite in {args.out}")


if __name__ == "__main__":
    main()

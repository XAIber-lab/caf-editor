#!/usr/bin/env python3
"""Agreement judge VLM vs crowd: la tabella che rende il judge uno strumento di
misura (charter §4, TODO.md sezione B).

Ingressi
  --crowd   export della crowd app (`/admin/export`, o `export.csv` scaricato da
            `python -m crowd_app.scarica_risultati`): un giudizio per riga.
  --judge   uno o più report del judge, `nome=percorso` (es. `fewshot=gold_eval/
            eval_report.csv`): colonne `pair_id`, `accuracy` (1-4), `families`
            (codici separati da |, v1 o v3: i v1 si rimappano con
            `taxonomy.LEGACY_FAMILY_MAP`), facoltativo `confidence_tier`.

Cosa calcola (per ogni judge)
  - consenso umano per coppia: Accuracy = mediana (k pari: mediana .5 arrotondata
    per difetto, scelta conservativa); famiglia = maggioranza stretta (pareggi
    esclusi per quella famiglia); Outcome = Accuracy >= 3 (charter §2.1).
  - accordo fra umani: alfa di Krippendorff (ordinale su Accuracy, nominale per
    famiglia e Outcome), implementato qui (nessuna dipendenza).
  - judge vs consenso: QWK, accordo esatto e adiacente, MAE, matrice di confusione,
    Outcome (accordo, kappa, F1), per famiglia (prevalenza, P, R, F1, kappa), per
    operazione / encoding / shot, per tier di confidenza.
  - tetto umano a confronto APPAIATO (leave-one-out): per ogni giudizio umano i,
    bersaglio = consenso degli altri k-1 sulla stessa coppia; si confrontano col
    medesimo bersaglio sia il rater i sia il judge. Così umano e judge sono misurati
    contro le stesse etichette.
  - IC 95% bootstrap sulle coppie (seed dichiarato).

Regole fissate prima dei dati (docs/PIANO_ANALISI_CROWD.md, 18 nov 2026)
  --min-k auto, --check-rule largo, --cutoff, scelta del judge col QWK più alto e,
  fra i pari (IC bootstrap appaiato dello scarto che contiene 0), il primo di --prefer;
  adeguatezza = QWK >= 0,70, scarto dal tetto umano LOO <= 0,10 e |SMD| <= 0,15
  (bias sistematico del judge). Famiglie con meno
  di 10 positivi umani o segnate dal judge in più del 95% (o meno del 5%) dei casi:
  solo descrittive. PABAK accanto a ogni kappa.

Uscite in --out: summary.json, overall.csv, by_family.csv, by_cell.csv, selection.csv,
confusion_<judge>.csv, tiers_<judge>.csv, pairs.csv, table_agreement.tex.
Le analisi di chiusura (primaria + sensibilità) le lancia `analisi_chiusura.py`.

Uso
  python analisi_agreement.py --crowd risultati_crowd/<cartella>/export.csv \\
      --judge fewshot=gold_eval/eval_report.csv \\
      --judge zeroshot=gold_eval_nofewshot/eval_report.csv \\
      --out analisi/agreement
  python analisi_agreement.py --simulate --judge fewshot=gold_eval/eval_report.csv \\
      --out <cartella di prova>      # dati SINTETICI, solo per provare la pipeline
"""
import argparse
import hashlib
import json
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, f1_score, precision_score, recall_score

from crowd_app import taxonomy as tx

FAMILIES = list(tx.FAMILY_CODES)
LEGACY = dict(tx.LEGACY_FAMILY_MAP)
ACC_LABELS = [1, 2, 3, 4]
OUTCOME_T = 3


# Regole fissate in docs/PIANO_ANALISI_CROWD.md (18 nov 2026): se cambiano qui,
# cambiano lì, con una riga nella tabella delle deviazioni.
AUTO_FULL_K, AUTO_FULL_PAIRS = 5, 48      # k >= 5 se almeno 48 coppie (scaglione 1)
AUTO_FLOOR_K, AUTO_MIN_PAIRS = 3, 24      # altrimenti k >= 3; sotto 24 coppie: insufficiente
QWK_MIN, MAX_DEGRADATION, MAX_SMD = 0.70, 0.10, 0.15   # adeguatezza, tre criteri
                                          # di Williamson, Xi, Breyer 2012
CONSTANT_PREV = 0.95                      # famiglia segnata dal judge > 95% o < 5%: costante
MIN_HUMAN_POS = 10                        # sotto 10 positivi umani: famiglia descrittiva


def check_passes(chk, rule):
    """Esito di ogni riga di controllo (AFTER = BEFORE).
    stretto: il verdetto salvato dall'app (`check_verdict`: NOACT unica famiglia
             E sottotipo NOACT_NMA).
    largo:   NOACT unica famiglia segnata, qualunque sottotipo. Misura l'attenzione
             (ha visto che non è cambiato niente), non la scelta del sottotipo."""
    if rule == "stretto":
        return ~chk["check_passed"].astype(str).str.lower().isin(["0", "0.0", "false"])
    fam = chk[FAMILIES].apply(pd.to_numeric, errors="coerce").fillna(0).astype(int)
    others = [f for f in FAMILIES if f != "NOACT"]
    return (fam["NOACT"] == 1) & (fam[others].sum(axis=1) == 0)


def load_crowd(path, include_pilot=False, drop_failed_check=True, check_rule="largo",
               require_check=False, cutoff=None, min_median_seconds=0.0):
    df = pd.read_csv(path, dtype={"token": str, "pair_id": str})
    n_rows_file = len(df)
    if cutoff:
        ts = pd.to_datetime(df["created"], errors="coerce")
        df = df[ts <= pd.Timestamp(cutoff)]
    if not include_pilot:
        df = df[df["pilot"].astype(int) == 0]
    chk = df[df["kind"] == "check"]
    failed, with_check = set(), set(chk["token"])
    if len(chk):
        ok = check_passes(chk, check_rule)
        failed = set(chk.loc[~ok, "token"])
    gold = df[df["kind"] == "gold"].copy()
    n_all = len(gold)
    excluded = {"failed_check": 0, "no_check": 0, "speeder": 0}
    if drop_failed_check:
        excluded["failed_check"] = int(gold["token"].isin(failed).sum())
        gold = gold[~gold["token"].isin(failed)]
    if require_check:
        excluded["no_check"] = int((~gold["token"].isin(with_check)).sum())
        gold = gold[gold["token"].isin(with_check)]
    speeders = set()
    if min_median_seconds > 0:
        med = gold.assign(s=pd.to_numeric(gold["seconds"], errors="coerce")) \
                  .groupby("token")["s"].median()
        speeders = set(med[med < min_median_seconds].index)
        excluded["speeder"] = int(gold["token"].isin(speeders).sum())
        gold = gold[~gold["token"].isin(speeders)]
    gold = gold[pd.to_numeric(gold["accuracy"], errors="coerce").notna()].copy()
    gold["accuracy"] = gold["accuracy"].astype(int)
    for f in FAMILIES:
        gold[f] = pd.to_numeric(gold[f], errors="coerce").fillna(0).astype(int)
    info = {"rows_in_file": int(n_rows_file), "cutoff_utc": cutoff,
            "judgments_gold_all": int(n_all), "judgments_used": int(len(gold)),
            "raters_used": int(gold["token"].nunique()),
            "n_raters_failed_check": len(failed), "n_raters_speeder": len(speeders),
            "judgments_excluded": excluded, "check_rule": check_rule,
            "pilot_included": bool(include_pilot),
            "failed_check_dropped": bool(drop_failed_check),
            "require_check": bool(require_check),
            "min_median_seconds": float(min_median_seconds)}
    return gold, info


def resolve_min_k(gold, min_k):
    """`auto` = regola del piano: k >= 5 se almeno 48 coppie ce l'hanno, altrimenti
    k >= 3; sotto 24 coppie a k >= 3 l'analisi gira ma è marcata insufficiente."""
    ks = gold.groupby("pair_id").size()
    if str(min_k) != "auto":
        k = int(min_k)
        return k, {"min_k_rule": "manual", "insufficient": False}
    if int((ks >= AUTO_FULL_K).sum()) >= AUTO_FULL_PAIRS:
        return AUTO_FULL_K, {"min_k_rule": "auto: full", "insufficient": False}
    n3 = int((ks >= AUTO_FLOOR_K).sum())
    return AUTO_FLOOR_K, {"min_k_rule": "auto: floor",
                          "insufficient": n3 < AUTO_MIN_PAIRS}


def load_judge(path):
    j = pd.read_csv(path, dtype={"pair_id": str})
    j = j.drop_duplicates("pair_id", keep="last").set_index("pair_id")
    out = pd.DataFrame(index=j.index)
    out["accuracy"] = pd.to_numeric(j["accuracy"], errors="coerce")
    for f in FAMILIES:
        out[f] = 0
    fams = j["families"] if "families" in j.columns else pd.Series("", index=j.index)
    for pid, s in fams.fillna("").astype(str).items():
        for code in filter(None, (c.strip() for c in s.split("|"))):
            code = LEGACY.get(code, code)
            if code in FAMILIES:
                out.at[pid, code] = 1
    if "confidence_tier" in j.columns:
        out["tier"] = j["confidence_tier"].astype(str)
    return out


def parse_judges(specs):
    judges = {}
    for s in specs:
        name, _, path = s.partition("=")
        if not path:
            name, path = os.path.splitext(os.path.basename(s))[0], s
        judges[name] = load_judge(path)
    return judges


# -------------------------------------------------------------- consensus ---
def acc_consensus(values):
    return int(math.floor(float(np.median(values))))


def fam_consensus(values):
    share = float(np.mean(values))
    if share > 0.5:
        return 1
    if share < 0.5:
        return 0
    return None                                   # pareggio: escluso


def consensus(gold, min_k):
    rows = []
    for pid, g in gold.groupby("pair_id"):
        if len(g) < min_k:
            continue
        r = {"pair_id": pid, "k": len(g), "chart_type": g["chart_type"].iloc[0],
             "category": g["category"].iloc[0], "method": g["method"].iloc[0],
             "acc_h": acc_consensus(g["accuracy"])}
        r["out_h"] = int(r["acc_h"] >= OUTCOME_T)
        for f in FAMILIES:
            r[f"{f}_h"] = fam_consensus(g[f])
        rows.append(r)
    return pd.DataFrame(rows).set_index("pair_id") if rows else pd.DataFrame()


# ------------------------------------------------------------ Krippendorff ---
def kripp_alpha(units, metric="nominal"):
    """units: liste di valori per unità (solo le unità con >= 2 valori contano)."""
    units = [list(u) for u in units if len(u) >= 2]
    if not units:
        return float("nan")
    vals = sorted({v for u in units for v in u})
    if len(vals) < 2:
        return float("nan")
    ix = {v: i for i, v in enumerate(vals)}
    V = len(vals)
    o = np.zeros((V, V))
    for u in units:
        cnt = np.zeros(V)
        for v in u:
            cnt[ix[v]] += 1
        o += (np.outer(cnt, cnt) - np.diag(cnt)) / (len(u) - 1)
    n_c = o.sum(axis=1)
    n = n_c.sum()
    d = np.zeros((V, V))
    for a in range(V):
        for b in range(V):
            if metric == "nominal":
                d[a, b] = 0.0 if a == b else 1.0
            elif metric == "ordinal":
                lo, hi = min(a, b), max(a, b)
                d[a, b] = (n_c[lo:hi + 1].sum() - (n_c[a] + n_c[b]) / 2) ** 2
            else:                                 # interval
                d[a, b] = (vals[a] - vals[b]) ** 2
    do = (o * d).sum() / n
    de = (np.outer(n_c, n_c) * d).sum() / (n * (n - 1))
    return float(1 - do / de) if de > 0 else float("nan")


def inter_rater(gold, pairs):
    g = gold[gold["pair_id"].isin(pairs)]
    by = g.groupby("pair_id")
    res = {"alpha_accuracy_ordinal": kripp_alpha(by["accuracy"].apply(list), "ordinal"),
           "alpha_outcome_nominal": kripp_alpha(
               by["accuracy"].apply(lambda s: [int(x >= OUTCOME_T) for x in s]), "nominal")}
    for f in FAMILIES:
        res[f"alpha_{f}"] = kripp_alpha(by[f].apply(list), "nominal")
    return res


# ---------------------------------------------------------------- metrics ---
def safe(fn, *a, **k):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")       # kappa indefinito -> nan, gestito
            v = fn(*a, **k)
        return float(v) if v is not None and np.isfinite(v) else float("nan")
    except (ValueError, ZeroDivisionError):
        return float("nan")


def qwk(a, b):
    return safe(cohen_kappa_score, a, b, weights="quadratic", labels=ACC_LABELS)


def kappa(a, b):
    return safe(cohen_kappa_score, a, b, labels=[0, 1])


def ordinal_block(h, m):
    h, m = np.asarray(h, int), np.asarray(m, int)
    if len(h) == 0:
        return {"n": 0}
    diff = np.abs(h - m)
    return {"n": int(len(h)), "qwk": qwk(h, m), "exact": float((diff == 0).mean()),
            "adjacent": float((diff <= 1).mean()), "mae": float(diff.mean())}


def binary_block(h, m):
    h, m = np.asarray(h, int), np.asarray(m, int)
    if len(h) == 0:
        return {"n": 0}
    agree = float((h == m).mean())
    return {"n": int(len(h)), "prevalence": float(h.mean()),
            "prevalence_judge": float(m.mean()),
            "agreement": agree, "kappa": kappa(h, m),
            "pabak": 2 * agree - 1,               # paradosso della prevalenza (LAYOUT)
            "precision": safe(precision_score, h, m, zero_division=np.nan),
            "recall": safe(recall_score, h, m, zero_division=np.nan),
            "f1": safe(f1_score, h, m, zero_division=np.nan)}


def bootstrap(fn, n_items, B, seed):
    if B <= 0 or n_items < 2:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(B):
        v = fn(rng.integers(0, n_items, n_items))
        if np.isfinite(v):
            vals.append(v)
    if len(vals) < B * 0.5:
        return (float("nan"), float("nan"))
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))


def loo_matched(gold, cons, jdf):
    """Leave-one-out appaiato: per ogni giudizio umano, bersaglio = consenso degli
    altri; si confrontano col bersaglio il rater e il judge."""
    acc_h, acc_m, acc_t = [], [], []
    fam = {f: ([], [], []) for f in FAMILIES}
    for pid, g in gold[gold["pair_id"].isin(cons.index)].groupby("pair_id"):
        if len(g) < 2:                            # niente "altri" con k = 1
            continue
        has_j = pid in jdf.index and np.isfinite(jdf.at[pid, "accuracy"])
        for i in range(len(g)):
            rest = g.drop(g.index[i])
            t = acc_consensus(rest["accuracy"])
            acc_t.append(t)
            acc_h.append(int(g["accuracy"].iloc[i]))
            acc_m.append(int(jdf.at[pid, "accuracy"]) if has_j else None)
            for f in FAMILIES:
                tf = fam_consensus(rest[f])
                if tf is None:
                    continue
                fam[f][0].append(tf)
                fam[f][1].append(int(g[f].iloc[i]))
                fam[f][2].append(int(jdf.at[pid, f]) if pid in jdf.index else None)
    out = {}
    t = np.array(acc_t, dtype=int)
    h = np.array(acc_h, dtype=int)
    ok = np.array([m is not None for m in acc_m], dtype=bool)
    m = np.array([x if x is not None else 0 for x in acc_m], dtype=int)
    out["human_vs_rest_acc"] = ordinal_block(t, h)
    out["judge_vs_rest_acc"] = ordinal_block(t[ok], m[ok])
    out["human_vs_rest_outcome"] = binary_block(t >= OUTCOME_T, h >= OUTCOME_T)
    out["judge_vs_rest_outcome"] = binary_block(t[ok] >= OUTCOME_T, m[ok] >= OUTCOME_T)
    for f in FAMILIES:
        tf, hf, mf = fam[f]
        okf = [x is not None for x in mf]
        out[f"human_vs_rest_{f}"] = binary_block(tf, hf)
        out[f"judge_vs_rest_{f}"] = binary_block(
            [a for a, k in zip(tf, okf) if k], [x for x, k in zip(mf, okf) if k])
    return out


def analyse_judge(name, gold, cons, jdf, B, seed):
    pairs = [p for p in cons.index if p in jdf.index and np.isfinite(jdf.at[p, "accuracy"])]
    c = cons.loc[pairs]
    j = jdf.loc[pairs]
    h_acc, m_acc = c["acc_h"].to_numpy(int), j["accuracy"].to_numpy(int)
    res = {"judge": name, "pairs_with_judge": len(pairs),
           "pairs_missing_judge": int(len(cons) - len(pairs))}
    res["accuracy"] = ordinal_block(h_acc, m_acc)
    res["accuracy"]["qwk_ci"] = bootstrap(
        lambda ix: qwk(h_acc[ix], m_acc[ix]), len(pairs), B, seed)
    h_out, m_out = (h_acc >= OUTCOME_T).astype(int), (m_acc >= OUTCOME_T).astype(int)
    res["outcome"] = binary_block(h_out, m_out)
    res["outcome"]["kappa_ci"] = bootstrap(
        lambda ix: kappa(h_out[ix], m_out[ix]), len(pairs), B, seed)
    res["families"] = {}
    for f in FAMILIES:
        hc = c[f"{f}_h"]
        keep = hc.notna().to_numpy()
        hf = hc[keep].astype(int).to_numpy()
        mf = j[f].to_numpy(int)[keep]
        blk = binary_block(hf, mf)
        blk["ties_excluded"] = int((~keep).sum())
        blk["kappa_ci"] = bootstrap(lambda ix: kappa(hf[ix], mf[ix]), len(hf), B, seed)
        prev_j = float(j[f].mean()) if len(j) else float("nan")
        blk["human_positives"] = int(hf.sum())
        blk["judge_constant"] = bool(prev_j > CONSTANT_PREV or prev_j < 1 - CONSTANT_PREV)
        blk["descriptive_only"] = bool(blk["human_positives"] < MIN_HUMAN_POS
                                       or blk["judge_constant"])
        res["families"][f] = blk
    res["by_cell"] = {}
    for col in ("category", "chart_type", "method"):
        for lvl, idx in c.groupby(col).groups.items():
            sub = [pairs.index(p) for p in idx]
            res["by_cell"][f"{col}={lvl}"] = ordinal_block(h_acc[sub], m_acc[sub])
    cm = pd.crosstab(pd.Series(h_acc, name="human"), pd.Series(m_acc, name="judge"))
    res["confusion"] = cm.reindex(index=ACC_LABELS, columns=ACC_LABELS, fill_value=0)
    if "tier" in j.columns:
        t = pd.DataFrame({"tier": j["tier"].to_numpy(), "h": h_out, "m": m_out})
        res["tiers"] = (t.groupby("tier")
                        .apply(lambda d: pd.Series({"n": len(d),
                                                    "outcome_agreement": (d.h == d.m).mean(),
                                                    "human_acceptable": d.h.mean()}),
                               include_groups=False)
                        .reset_index())
    res["loo"] = loo_matched(gold, c, jdf)
    lh = res["loo"]["human_vs_rest_acc"].get("qwk", float("nan"))
    lj = res["loo"]["judge_vs_rest_acc"].get("qwk", float("nan"))
    sm = smd(h_acc, m_acc)
    res["adequacy"] = {
        "qwk": res["accuracy"].get("qwk"), "qwk_min": QWK_MIN,
        "loo_human": lh, "loo_judge": lj, "degradation": lh - lj,
        "max_degradation": MAX_DEGRADATION, "smd": sm, "max_smd": MAX_SMD,
        "adequate": bool(np.isfinite(res["accuracy"].get("qwk", np.nan))
                         and res["accuracy"]["qwk"] >= QWK_MIN
                         and np.isfinite(lh - lj) and lh - lj <= MAX_DEGRADATION
                         and np.isfinite(sm) and abs(sm) <= MAX_SMD)}
    return res


def smd(h, m):
    """Differenza media standardizzata judge meno umani: scarto fra le medie
    diviso la deviazione standard aggregata. Cattura il bias sistematico di
    scala che il QWK non vede (un judge che non usa mai il 4)."""
    h, m = np.asarray(h, float), np.asarray(m, float)
    if len(h) < 2:
        return float("nan")
    sd = np.sqrt((h.var(ddof=1) + m.var(ddof=1)) / 2)
    if not np.isfinite(sd) or sd == 0:
        return float("nan")
    return float((m.mean() - h.mean()) / sd)


def select_config(cons, judges, results, prefer, B, seed):
    """Regola di scelta del piano (§5): il QWK più alto sulle coppie comuni a tutti
    i judge; ogni altro judge il cui scarto dal migliore ha IC 95% bootstrap appaiato
    che contiene 0 è "pari"; fra i pari vince il primo nell'ordine di preferenza
    (`--prefer`: locale a pesi aperti, poi dal più economico)."""
    common = [p for p in cons.index
              if all(p in j.index and np.isfinite(j.at[p, "accuracy"]) for j in judges.values())]
    if len(common) < 2:
        return pd.DataFrame(), None
    h = cons.loc[common, "acc_h"].to_numpy(int)
    m = {n: judges[n].loc[common, "accuracy"].to_numpy(int) for n in judges}
    q = {n: qwk(h, v) for n, v in m.items()}
    best = max(q, key=lambda n: -np.inf if not np.isfinite(q[n]) else q[n])
    adequacy = {r["judge"]: r["adequacy"] for r in results}
    rows = []
    for n in judges:
        lo, hi = bootstrap(lambda ix: qwk(h[ix], m[best][ix]) - qwk(h[ix], m[n][ix]),
                           len(common), B, seed) if n != best else (0.0, 0.0)
        rows.append({"judge": n, "n_common": len(common), "qwk_common": q[n],
                     "diff_vs_best": q[best] - q[n], "diff_ci_low": lo, "diff_ci_high": hi,
                     "tie_with_best": bool(n == best or (np.isfinite(lo) and lo <= 0)),
                     "adequate": adequacy[n]["adequate"],
                     "degradation": adequacy[n]["degradation"],
                     "smd": adequacy[n]["smd"]})
    sel = pd.DataFrame(rows)
    ties = set(sel.loc[sel["tie_with_best"], "judge"])
    order = [p for p in prefer if p in ties] + sorted(ties - set(prefer))
    return sel, (order[0] if order else best)


# ----------------------------------------------------------------- output ---
def fmt(x, nd=2):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "--"
    return f"{x:.{nd}f}"


def fmt_ci(ci):
    lo, hi = ci
    return "" if not np.isfinite(lo) else f" [{lo:.2f}, {hi:.2f}]"


def write_outputs(out, meta, ir, results, cons, sel=None):
    os.makedirs(out, exist_ok=True)
    cons.to_csv(os.path.join(out, "pairs.csv"))
    if sel is not None and len(sel):
        sel.to_csv(os.path.join(out, "selection.csv"), index=False)
    rows, fam_rows, cell_rows = [], [], []
    for r in results:
        n = r["judge"]
        a, o, loo = r["accuracy"], r["outcome"], r["loo"]
        rows += [
            {"judge": n, "metric": "accuracy_qwk", "value": a.get("qwk"),
             "ci_low": a["qwk_ci"][0], "ci_high": a["qwk_ci"][1], "n": a["n"]},
            {"judge": n, "metric": "accuracy_exact", "value": a.get("exact"), "n": a["n"]},
            {"judge": n, "metric": "accuracy_adjacent", "value": a.get("adjacent"), "n": a["n"]},
            {"judge": n, "metric": "accuracy_mae", "value": a.get("mae"), "n": a["n"]},
            {"judge": n, "metric": "outcome_kappa", "value": o.get("kappa"),
             "ci_low": o["kappa_ci"][0], "ci_high": o["kappa_ci"][1], "n": o["n"]},
            {"judge": n, "metric": "outcome_f1", "value": o.get("f1"), "n": o["n"]},
            {"judge": n, "metric": "loo_qwk_judge", "value": loo["judge_vs_rest_acc"].get("qwk"),
             "n": loo["judge_vs_rest_acc"]["n"]},
            {"judge": n, "metric": "loo_qwk_human", "value": loo["human_vs_rest_acc"].get("qwk"),
             "n": loo["human_vs_rest_acc"]["n"]},
        ]
        for f, b in r["families"].items():
            fam_rows.append({"judge": n, "family": f, **{k: v for k, v in b.items()
                                                       if k != "kappa_ci"},
                             "kappa_ci_low": b["kappa_ci"][0], "kappa_ci_high": b["kappa_ci"][1],
                             "loo_kappa_judge": loo[f"judge_vs_rest_{f}"].get("kappa"),
                             "loo_kappa_human": loo[f"human_vs_rest_{f}"].get("kappa"),
                             "alpha_humans": ir.get(f"alpha_{f}")})
        for cell, b in r["by_cell"].items():
            cell_rows.append({"judge": n, "cell": cell, **b})
        r["confusion"].to_csv(os.path.join(out, f"confusion_{n}.csv"))
        if "tiers" in r:
            r["tiers"].to_csv(os.path.join(out, f"tiers_{n}.csv"), index=False)
    pd.DataFrame(rows).to_csv(os.path.join(out, "overall.csv"), index=False)
    pd.DataFrame(fam_rows).to_csv(os.path.join(out, "by_family.csv"), index=False)
    pd.DataFrame(cell_rows).to_csv(os.path.join(out, "by_cell.csv"), index=False)

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items() if k not in ("confusion", "tiers")}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return None if not np.isfinite(o) else float(o)
        if isinstance(o, np.integer):
            return int(o)
        return o
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(clean({"meta": meta, "inter_rater": ir, "judges": results}), fh,
                  indent=2, ensure_ascii=False)
    write_tex(out, meta, ir, results)


def write_tex(out, meta, ir, results):
    """Tabella booktabs per il paper: umani (alfa, tetto LOO) e judge."""
    names = [r["judge"] for r in results]
    src = meta["command"]
    L = [f"% source: {src}",
         f"% {meta['pairs']} pairs with >= {meta['min_k']} judgments, "
         f"{meta['raters_used']} raters{' (SIMULATED DATA)' if meta.get('simulated') else ''}",
         f"% crowd export sha256: {meta.get('crowd_sha256')}, cutoff (UTC): "
         f"{meta.get('cutoff_utc')}, check rule: {meta.get('check_rule')}, "
         f"chosen judge: {meta.get('chosen_judge')}",
         "\\begin{tabular}{l" + "r" * (2 + len(names)) + "}", "\\toprule",
         "Target & $\\alpha$ humans & Human (LOO) & "
         + " & ".join(f"Judge {n}" for n in names) + " \\\\", "\\midrule"]

    def row(label, alpha, human, judges):
        return f"{label} & {fmt(alpha)} & {fmt(human)} & " + " & ".join(judges) + " \\\\"
    L.append(row("Accuracy 1--4 (QWK)", ir["alpha_accuracy_ordinal"],
                 results[0]["loo"]["human_vs_rest_acc"].get("qwk"),
                 [fmt(r["accuracy"].get("qwk")) + fmt_ci(r["accuracy"]["qwk_ci"])
                  for r in results]))
    L.append(row("Outcome $\\geq 3$ ($\\kappa$)", ir["alpha_outcome_nominal"],
                 results[0]["loo"]["human_vs_rest_outcome"].get("kappa"),
                 [fmt(r["outcome"].get("kappa")) for r in results]))
    L.append(row("SMD (judge vs humans)", None, None,
                 [fmt(r["adequacy"].get("smd")) for r in results]))
    L.append("\\midrule")
    for f in FAMILIES:
        L.append(row(f"\\texttt{{{f}}} ($\\kappa$)", ir[f"alpha_{f}"],
                     results[0]["loo"][f"human_vs_rest_{f}"].get("kappa"),
                     [fmt(r["families"][f].get("kappa")) for r in results]))
    L += ["\\bottomrule", "\\end{tabular}"]
    with open(os.path.join(out, "table_agreement.tex"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


# --------------------------------------------------------------- simulate ---
def simulate(judges, n_pairs=96, k=5, p=0.8, flip=0.1, seed=42):
    """Crowd SINTETICA dal primo judge: etichetta latente = judge con rumore,
    rater giusti con probabilità p (altrimenti ±1), famiglie invertite con
    probabilità flip. Serve solo a provare la pipeline."""
    rng = np.random.default_rng(seed)
    jdf = next(iter(judges.values()))
    ids = sorted(jdf.index[jdf["accuracy"].notna()])[:n_pairs]
    rows = []
    for pid in ids:
        parts = pid.split("_")
        latent = int(np.clip(jdf.at[pid, "accuracy"] + rng.choice([-1, 0, 0, 0, 1]), 1, 4))
        for r in range(k):
            acc = latent if rng.random() < p else int(np.clip(latent + rng.choice([-1, 1]), 1, 4))
            row = {"token": f"sim{r}_{pid}", "pilot": 0, "pair_id": pid, "kind": "gold",
                   "chart_type": parts[1], "category": parts[2], "method": parts[3],
                   "accuracy": acc, "check_passed": ""}
            for f in FAMILIES:
                v = int(jdf.at[pid, f])
                row[f] = 1 - v if rng.random() < flip else v
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--crowd", help="export.csv della crowd app")
    ap.add_argument("--judge", action="append", required=True, help="nome=percorso report judge")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-k", default="5",
                    help="giudizi minimi per coppia: un intero, o 'auto' (regola del piano)")
    ap.add_argument("--include-pilot", action="store_true")
    ap.add_argument("--keep-failed-check", action="store_true")
    ap.add_argument("--check-rule", choices=["largo", "stretto"], default="largo",
                    help="largo = NOACT unica famiglia; stretto = verdetto dell'app (+ NOACT_NMA)")
    ap.add_argument("--require-check", action="store_true",
                    help="escludi i rater che non sono arrivati al controllo")
    ap.add_argument("--cutoff", help="ultimo istante incluso, UTC, es. '2026-11-27 22:59:59'")
    ap.add_argument("--min-median-seconds", type=float, default=0.0,
                    help="escludi i rater col tempo mediano per coppia sotto questa soglia")
    ap.add_argument("--prefer", default="",
                    help="ordine di preferenza fra judge pari, separato da virgole")
    ap.add_argument("--quiet", action="store_true",
                    help="non stampa i numeri (prove della pipeline sui dati veri)")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--simulate", action="store_true", help="crowd sintetica (prova)")
    a = ap.parse_args()
    if not a.crowd and not a.simulate:
        ap.error("serve --crowd oppure --simulate")

    judges = parse_judges(a.judge)
    if a.simulate:
        gold = simulate(judges, seed=a.seed)
        info = {"judgments_gold_all": len(gold), "judgments_used": len(gold),
                "raters_used": int(gold["token"].nunique()), "n_raters_failed_check": 0,
                "pilot_included": False, "failed_check_dropped": True}
        sha = None
    else:
        gold, info = load_crowd(a.crowd, a.include_pilot, not a.keep_failed_check,
                                a.check_rule, a.require_check, a.cutoff,
                                a.min_median_seconds)
        with open(a.crowd, "rb") as fh:
            sha = hashlib.sha256(fh.read()).hexdigest()
    min_k, krule = resolve_min_k(gold, a.min_k)
    cons = consensus(gold, min_k)
    if cons.empty:
        sys.exit(f"nessuna coppia con almeno {min_k} giudizi "
                 f"({info['judgments_used']} giudizi usabili)")
    ir = inter_rater(gold, set(cons.index))
    meta = {**info, **krule, "crowd_sha256": sha, "pairs": int(len(cons)), "min_k": min_k,
            "k_distribution": {int(k): int(v) for k, v in cons["k"].value_counts().items()},
            "bootstrap": a.boot, "seed": a.seed, "simulated": bool(a.simulate),
            "outcome_threshold": OUTCOME_T,
            "command": "python " + " ".join([os.path.basename(sys.argv[0])] + sys.argv[1:])}
    results = [analyse_judge(n, gold, cons, j, a.boot, a.seed) for n, j in judges.items()]
    prefer = [p.strip() for p in a.prefer.split(",") if p.strip()]
    sel, chosen = select_config(cons, judges, results, prefer, a.boot, a.seed)
    meta["chosen_judge"] = chosen
    write_outputs(a.out, meta, ir, results, cons, sel)

    sys.stdout.reconfigure(encoding="utf-8")
    if a.quiet:
        print(f"ok: {len(results)} judge, file in {a.out} (numeri non stampati)")
        return
    if meta.get("insufficient"):
        print(f"ATTENZIONE: meno di {AUTO_MIN_PAIRS} coppie a k >= {AUTO_FLOOR_K}: "
              "insufficiente per la scelta del judge (piano §4)")
    tag = "  [DATI SINTETICI]" if a.simulate else ""
    print(f"coppie: {meta['pairs']} (k {meta['k_distribution']}), rater: "
          f"{meta['raters_used']}, giudizi: {meta['judgments_used']}{tag}")
    print(f"umani: alfa Accuracy {fmt(ir['alpha_accuracy_ordinal'])}, "
          f"alfa Outcome {fmt(ir['alpha_outcome_nominal'])}")
    for r in results:
        acc, loo = r["accuracy"], r["loo"]
        print(f"judge {r['judge']}: QWK {fmt(acc.get('qwk'))}{fmt_ci(acc['qwk_ci'])}, "
              f"esatto {fmt(acc.get('exact'))}, adiacente {fmt(acc.get('adjacent'))}, "
              f"MAE {fmt(acc.get('mae'))} | LOO judge {fmt(loo['judge_vs_rest_acc'].get('qwk'))}"
              f" vs umano {fmt(loo['human_vs_rest_acc'].get('qwk'))}"
              f" | SMD: {fmt(r['adequacy']['smd'])}"
              f" | adeguato: {'sì' if r['adequacy']['adequate'] else 'no'}")
    print(f"judge scelto (piano §5): {chosen}")
    print(f"uscite in {a.out}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Il braccio CAF contro il prompt nudo su tutte le coppie zero-shot del corpus.

    python analisi_corpus_caf.py

Confronto appaiato per `pair_id` fra due misure della stessa coppia, stesso giudice
e stessa configurazione (`fewshot: null`, temperatura 0, seme 42, template v3):

    baseline   il prompt del corpus da solo, ritagliato dal labeling dei 42.190
               da `baseline_corpus.py`
    CAF        lo stesso prompt piu' le clausole di Control e il mandato CAP-005

Le ipotesi, le soglie e la forma delle tabelle stanno in
`docs/PROTOCOLLO_ABLATION_CAF.md` sez. 12 (disegno) e 18 (lettura del prefisso).
Questo script sostituisce i conti a mano del 26 novembre: ogni numero citato nel
paper esce da qui.

Scrive, sotto `analisi/ablation_corpus/`:
    risultati_caf.csv   una riga per coppia appaiata
    per_cella.csv       le 12 celle, con esecuzione, esito e famiglie
    tabella_caf.tex     la tabella per il paper
"""
import argparse
import csv
import json
import math
import os
import random
from collections import Counter, defaultdict

from analisi_fix import acc, eseguito, intervallo, leggi, riga_ic

ROOT = os.path.dirname(os.path.abspath(__file__))
OPS = ("GENERATE", "EDIT", "DELETE")
FAMIGLIE = ("NOACT", "OVERGEN", "UNREQ", "COLOR", "LAYOUT", "LGND", "TEXT", "QUALITY")


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return float("nan"), float("nan")
    r = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)
    t = r * math.sqrt((n - 2) / (1 - r ** 2)) if abs(r) < 1 else float("inf")
    return r, t


def pendenza(xs, ys):
    """Minimi quadrati, con la semiampiezza al 95% sulla pendenza."""
    n = len(xs)
    if n < 10 or len(set(xs)) < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    res = [y - (my + b * (x - mx)) for x, y in zip(xs, ys)]
    s2 = sum(v * v for v in res) / (n - 2)
    return b, 1.96 * math.sqrt(s2 / sxx), n


def config_identica(*report):
    """Il giudice deve essere lo stesso, o i due pannelli non si sottraggono."""
    viste = {}
    for rep in report:
        jc = os.path.join(os.path.dirname(rep), "judge_config.json")
        if not os.path.exists(jc):
            print(f"  attenzione: manca {jc}")
            continue
        d = json.load(open(jc, encoding="utf-8"))
        viste[rep] = tuple((k, d.get(k)) for k in
                           ("version", "template_fingerprint", "fewshot",
                            "temperature", "seed", "model"))
    if len(set(viste.values())) > 1:
        for rep, v in viste.items():
            print(f"  {rep}: {dict(v)}")
        raise SystemExit("configurazioni di giudice diverse: non si sottraggono")
    if viste:
        print("  configurazione del giudice: identica nei due pannelli, "
              + ", ".join(f"{k}={v}" for k, v in next(iter(viste.values()))))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--caf", default="analisi/ablation_corpus/eval_exec/eval_report.csv")
    ap.add_argument("--baseline",
                    default="analisi/ablation_corpus/eval_baseline/eval_report.csv")
    ap.add_argument("--manifest", default="analisi/ablation_corpus/manifest_exec.csv")
    ap.add_argument("--out", default="analisi/ablation_corpus")
    ap.add_argument("--ripetizioni", type=int, default=200,
                    help="split-half per la legge (a)")
    ap.add_argument("--seme", type=int, default=42)
    a = ap.parse_args()

    for p in (a.caf, a.baseline, a.manifest):
        if not os.path.exists(p):
            raise SystemExit(f"manca {p}")
    config_identica(a.caf, a.baseline)

    caf, base, man = leggi(a.caf), leggi(a.baseline), leggi(a.manifest)
    print(f"verdetti: CAF {len(caf)}, baseline {len(base)}, manifest {len(man)}")

    righe, senza = [], Counter()
    for pid, m in man.items():
        rc, rb = caf.get(pid), base.get(pid)
        ac, ab = acc(rc), acc(rb)
        if ac is None or ab is None:
            senza["CAF" if ac is None else "baseline"] += 1
            continue
        try:
            n_el = int(float(m.get("total_elements") or 0))
        except ValueError:
            n_el = 0
        righe.append({
            "pair_id": pid,
            "category": m["category"],
            "chart_type": m["chart_type"],
            "total_elements": n_el,
            "acc_baseline": ab,
            "acc_caf": ac,
            "diff": ac - ab,
            "esec_baseline": int(eseguito(rb)),
            "esec_caf": int(eseguito(rc)),
            "esito_baseline": int(rb.get("route") == "auto_accept"),
            "esito_caf": int(rc.get("route") == "auto_accept"),
            "fam_baseline": rb.get("families", ""),
            "fam_caf": rc.get("families", ""),
            "forma_salvaguardia": m.get("forma_salvaguardia", ""),
            "n_clauses": m.get("n_clauses", ""),
        })
    print(f"coppie appaiate pulite: {len(righe)} su {len(man)}"
          + (f"  (senza verdetto: {dict(senza)})" if senza else ""))
    if len(righe) < 100:
        raise SystemExit("troppo poco per misurare")

    print("\n=== Accuracy, CAF meno baseline, appaiata per item ===")
    print(riga_ic("tutte", [r["diff"] for r in righe]))
    for op in OPS:
        print(riga_ic(op, [r["diff"] for r in righe if r["category"] == op]))

    print("\n=== Esecuzione e esito positivo, punti percentuali ===")
    for op in ("tutte",) + OPS:
        sel = righe if op == "tutte" else [r for r in righe if r["category"] == op]
        for nome, k in (("esecuzione", "esec"), ("esito", "esito")):
            d = [100 * (r[k + "_caf"] - r[k + "_baseline"]) for r in sel]
            print(riga_ic(f"{op} {nome}", d, dec=1))

    celle = defaultdict(list)
    for r in righe:
        celle[(r["category"], r["chart_type"])].append(r)
    print("\n=== Le 12 celle, ordinate per differenza ===")
    print(f"  {'cella':22s} {'n':>5s} {'nudo':>6s} {'CAF':>6s} {'diff':>8s} "
          f"{'+/-':>6s} {'esec':>7s} {'COLOR':>13s}")
    per_cella = []
    for c in sorted(celle, key=lambda k: -sum(r["diff"] for r in celle[k]) / len(celle[k])):
        v = celle[c]
        nb = sum(r["acc_baseline"] for r in v) / len(v)
        nc = sum(r["acc_caf"] for r in v) / len(v)
        md, hd, _ = intervallo([r["diff"] for r in v])
        de, he, _ = intervallo([100 * (r["esec_caf"] - r["esec_baseline"]) for r in v])
        cb = 100 * sum(1 for r in v if "COLOR" in r["fam_baseline"]) / len(v)
        cc = 100 * sum(1 for r in v if "COLOR" in r["fam_caf"]) / len(v)
        stella = "*" if abs(md) > hd else " "
        print(f"  {c[0] + '/' + c[1]:22s} {len(v):5d} {nb:6.3f} {nc:6.3f} "
              f"{md:+8.3f}{stella}{hd:5.3f} {de:+6.1f} {cb:5.1f}->{cc:5.1f}")
        per_cella.append({"category": c[0], "chart_type": c[1], "n": len(v),
                          "acc_baseline": round(nb, 4), "acc_caf": round(nc, 4),
                          "diff": round(md, 4), "ic95": round(hd, 4),
                          "esec_diff_pp": round(de, 2), "esec_ic95_pp": round(he, 2),
                          "color_baseline_pct": round(cb, 2),
                          "color_caf_pct": round(cc, 2)})
    print("  * la differenza esclude lo zero")

    print("\n=== Famiglie, quota di coppie in cui compaiono (tutte le celle) ===")
    for f in FAMIGLIE:
        qb = 100 * sum(1 for r in righe if f in r["fam_baseline"]) / len(righe)
        qc = 100 * sum(1 for r in righe if f in r["fam_caf"]) / len(righe)
        print(f"  {f:10s} {qb:5.1f}% -> {qc:5.1f}%   {qc - qb:+6.1f}")

    print("\n=== Legge (a): le clausole aiutano dove il modello e' scarso? ===")
    xs = [p["acc_baseline"] for p in per_cella]
    ys = [p["diff"] for p in per_cella]
    r, t = pearson(xs, ys)
    print(f"  fra le {len(xs)} medie di cella: r = {r:+.3f} (t = {t:+.2f})")
    rnd = random.Random(a.seme)
    rs = []
    for _ in range(a.ripetizioni):
        bx, by = [], []
        for c, v in celle.items():
            w = v[:]
            rnd.shuffle(w)
            mezzo = len(w) // 2
            if mezzo < 5:
                continue
            bx.append(sum(x["acc_baseline"] for x in w[:mezzo]) / mezzo)
            by.append(sum(x["diff"] for x in w[mezzo:]) / (len(w) - mezzo))
        rs.append(pearson(bx, by)[0])
    rs.sort()
    lo = rs[int(0.025 * len(rs))]
    hi = rs[min(len(rs) - 1, int(0.975 * len(rs)))]
    print(f"  split-half su {a.ripetizioni} ripetizioni (seme {a.seme}): "
          f"r = {sum(rs) / len(rs):+.3f}, intervallo [{lo:+.3f}, {hi:+.3f}]")
    peggiore = None
    for i in range(len(xs)):
        ri, ti = pearson(xs[:i] + xs[i + 1:], ys[:i] + ys[i + 1:])
        if peggiore is None or abs(ri) < abs(peggiore[1]):
            peggiore = (per_cella[i], ri, ti)
    p0, ri, ti = peggiore
    print(f"  togliendo {p0['category']}/{p0['chart_type']}: r = {ri:+.3f} (t = {ti:+.2f})")

    print("\n=== Legge (b): il danno scala col numero di marche? ===")
    for c in sorted(celle):
        v = [r for r in celle[c] if r["total_elements"] > 0]
        p = pendenza([r["total_elements"] for r in v], [r["diff"] for r in v])
        if p:
            b, h, n = p
            nota = "  <-- esclude lo zero" if abs(b) > h else ""
            print(f"  {c[0] + '/' + c[1]:22s} n={n:5d}  N da "
                  f"{min(r['total_elements'] for r in v):3d} a "
                  f"{max(r['total_elements'] for r in v):3d}  "
                  f"{b:+.5f} +/- {h:.5f} per marca{nota}")

    os.makedirs(a.out, exist_ok=True)
    p1 = os.path.join(a.out, "risultati_caf.csv")
    with open(p1, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(righe[0].keys()))
        w.writeheader()
        w.writerows(righe)
    p2 = os.path.join(a.out, "per_cella.csv")
    with open(p2, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_cella[0].keys()))
        w.writeheader()
        w.writerows(per_cella)

    p3 = os.path.join(a.out, "tabella_caf.tex")
    with open(p3, "w", encoding="utf-8") as fh:
        fh.write("% rigenerata da analisi_corpus_caf.py, non modificare a mano\n")
        fh.write("\\begin{tabular}{llrrrr}\n\\toprule\n")
        fh.write("operation & encoding & $n$ & bare & CAF & difference \\\\\n\\midrule\n")
        for op in OPS:
            for p in [x for x in per_cella if x["category"] == op]:
                fh.write(f"\\textsc{{{op.lower()}}} & {p['chart_type']} & {p['n']} & "
                         f"{p['acc_baseline']:.2f} & {p['acc_caf']:.2f} & "
                         f"${p['diff']:+.3f} \\pm {p['ic95']:.3f}$ \\\\\n")
        tot, htot, ntot = intervallo([r["diff"] for r in righe])
        fh.write("\\midrule\nall & all & " + str(ntot) + " & "
                 f"{sum(r['acc_baseline'] for r in righe) / ntot:.2f} & "
                 f"{sum(r['acc_caf'] for r in righe) / ntot:.2f} & "
                 f"${tot:+.3f} \\pm {htot:.3f}$ \\\\\n")
        fh.write("\\bottomrule\n\\end{tabular}\n")
    print(f"\nper coppia: {p1}\nper cella:  {p2}\ntabella:    {p3}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

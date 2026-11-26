#!/usr/bin/env python3
"""Il braccio Fix contro il braccio CAF e contro il prompt nudo, appaiato per item.

    python analisi_fix.py

Tre misure della stessa coppia, stesso giudice e stessa configurazione
(`fewshot: null`, temperatura 0, seme 42, template v3):

    baseline   il prompt del corpus da solo, ritagliato dal labeling dei 42.190
    CAF        il prompt del corpus piu' le clausole
    Fix        l'output del braccio CAF rimandato al modello con le correzioni
               che il verdetto del giudice ha indicato

La selezione e' condizionata all'esito: entrano solo le coppie che il giudice non
ha accettato nel braccio CAF, perche' dove non c'e' errore il Fix non ha niente da
correggere. Il confronto resta appaiato dentro quelle coppie e non si estende alle
altre. Dichiarato nel protocollo, sez. 17.2.

Ipotesi fissate prima dei dati (protocollo sez. 17.3):

    H5  l'Accuracy dopo il Fix e' maggiore di quella del braccio CAF
    H6  il recupero e' maggiore su EDIT che su GENERATE
    H7  il recupero e' maggiore dove il verdetto segnala famiglie con una
        correzione diretta (LAYOUT, COLOR, UNREQ, OVERGEN) che dove segnala TEXT

La domanda che decide la tesi del progetto non e' H5 ma questa: il Fix riporta il
braccio CAF sopra il prompt nudo nelle celle dove le clausole da sole lo avevano
affondato. Si legge nella tabella a tre colonne per cella.
"""
import argparse
import csv
import math
import os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
FAM_DIRETTE = ("LAYOUT", "COLOR", "UNREQ", "OVERGEN")


def leggi(path, chiave="pair_id"):
    with open(path, encoding="utf-8") as fh:
        return {r[chiave]: r for r in csv.DictReader(fh) if r.get(chiave)}


def acc(riga):
    """Accuracy, o None se il giudice non ha chiuso la coppia."""
    if riga is None:
        return None
    v = (riga.get("accuracy") or "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def eseguito(riga):
    return str(riga.get("executed", "")).strip().lower() in ("true", "1")


def intervallo(xs):
    """Media e semiampiezza al 95%, normale: i campioni qui sono a tre cifre."""
    n = len(xs)
    if n < 2:
        return (float("nan"), float("nan"), n)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return (m, 1.96 * sd / math.sqrt(n), n)


def riga_ic(etichetta, xs, dec=3, largh=26):
    m, h, n = intervallo(xs)
    if n < 2:
        return f"  {etichetta:{largh}s} n={n:5d}  troppo pochi"
    segno = "+" if m >= 0 else ""
    nota = "  <-- esclude lo zero" if abs(m) > h else ""
    return f"  {etichetta:{largh}s} n={n:5d}  {segno}{m:.{dec}f} +/- {h:.{dec}f}{nota}"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fix", default="analisi/ablation_fix/eval_fix/eval_report.csv")
    ap.add_argument("--caf", default="analisi/ablation_corpus/eval_exec/eval_report.csv")
    ap.add_argument("--baseline",
                    default="analisi/ablation_corpus/eval_baseline/eval_report.csv")
    ap.add_argument("--manifest", default="analisi/ablation_fix/fix_manifest.csv")
    ap.add_argument("--out", default="analisi/ablation_fix/risultati_fix.csv")
    a = ap.parse_args()

    for p in (a.fix, a.caf, a.baseline, a.manifest):
        if not os.path.exists(p):
            raise SystemExit(f"manca {p}")

    fix, caf, base = leggi(a.fix), leggi(a.caf), leggi(a.baseline)
    man = leggi(a.manifest)
    print(f"verdetti: Fix {len(fix)}, CAF {len(caf)}, baseline {len(base)}, "
          f"manifest {len(man)}")

    # La configurazione del giudice deve essere la stessa, o i tre pannelli
    # misurano con strumenti diversi.
    conf = {}
    for nome, rep in (("Fix", a.fix), ("CAF", a.caf), ("baseline", a.baseline)):
        jc = os.path.join(os.path.dirname(rep), "judge_config.json")
        if os.path.exists(jc):
            import json
            d = json.load(open(jc, encoding="utf-8"))
            conf[nome] = {k: d.get(k) for k in
                          ("version", "template_fingerprint", "fewshot", "temperature",
                           "seed", "model")}
    if len(conf) > 1:
        distinte = {tuple(sorted(v.items())) for v in conf.values()}
        print("configurazione del giudice:",
              "identica nei tre pannelli" if len(distinte) == 1 else "DIVERSA, fermati")
        if len(distinte) != 1:
            for nome, v in conf.items():
                print(f"  {nome}: {v}")
            return 1

    righe = []
    senza = Counter()
    for pid, m in man.items():
        af, ac, ab = acc(fix.get(pid)), acc(caf.get(pid)), acc(base.get(pid))
        if af is None or ac is None or ab is None:
            senza["Fix" if af is None else ("CAF" if ac is None else "baseline")] += 1
            continue
        fams = {f for f in (m.get("famiglie") or "").split("|") if f}
        righe.append({
            "pair_id": pid,
            "category": m["category"],
            "chart_type": m["chart_type"],
            "acc_baseline": ab,
            "acc_caf": ac,
            "acc_fix": af,
            "recupero": af - ac,
            "fix_meno_baseline": af - ab,
            "regole": m.get("regole", ""),
            "famiglie": m.get("famiglie", ""),
            "ha_diretta": any(f in fams for f in FAM_DIRETTE),
            "ha_text": "TEXT" in fams,
            "eseguito_fix": eseguito(fix[pid]),
            "esito_fix": fix[pid].get("route") == "auto_accept",
            "esito_caf": caf[pid].get("route") == "auto_accept",
            "esito_baseline": base[pid].get("route") == "auto_accept",
        })
    print(f"coppie con le tre misure: {len(righe)} su {len(man)}"
          + (f"  (scartate: {dict(senza)})" if senza else ""))
    if not righe:
        raise SystemExit("niente da misurare")

    print("\n=== H5: il Fix recupera? Accuracy dopo il Fix meno braccio CAF ===")
    print(riga_ic("tutte", [r["recupero"] for r in righe]))
    print("\n=== H6: il recupero per operazione ===")
    for op in ("GENERATE", "EDIT", "DELETE"):
        print(riga_ic(op, [r["recupero"] for r in righe if r["category"] == op]))

    print("\n=== Il confronto che decide: tre misure per cella ===")
    print(f"  {'cella':20s} {'n':>4s} {'nudo':>6s} {'CAF':>6s} {'Fix':>6s} "
          f"{'Fix-CAF':>9s} {'Fix-nudo':>10s}")
    celle = defaultdict(list)
    for r in righe:
        celle[(r["category"], r["chart_type"])].append(r)
    for c in sorted(celle, key=lambda k: -len(celle[k])):
        v = celle[c]
        nb = sum(r["acc_baseline"] for r in v) / len(v)
        nc = sum(r["acc_caf"] for r in v) / len(v)
        nf = sum(r["acc_fix"] for r in v) / len(v)
        mr, hr, _ = intervallo([r["recupero"] for r in v])
        mb, hb, _ = intervallo([r["fix_meno_baseline"] for r in v])
        stella = "*" if abs(mr) > hr else " "
        print(f"  {c[0]+'/'+c[1]:20s} {len(v):4d} {nb:6.3f} {nc:6.3f} {nf:6.3f} "
              f"{mr:+6.3f}{stella}{hr:5.3f}  {mb:+6.3f} {hb:5.3f}")
    print("  * la differenza Fix meno CAF esclude lo zero")

    print("\n=== H7: il recupero dipende dalla famiglia da correggere? ===")
    print(riga_ic("famiglia diretta",
                  [r["recupero"] for r in righe if r["ha_diretta"]]))
    print(riga_ic("TEXT senza famiglia diretta",
                  [r["recupero"] for r in righe if r["ha_text"] and not r["ha_diretta"]]))
    print("\n  per regola proposta:")
    for regola in sorted({x for r in righe for x in (r["regole"] or "").split("|") if x}):
        sel = [r["recupero"] for r in righe if regola in (r["regole"] or "")]
        if len(sel) >= 20:
            print(riga_ic("  " + regola, sel))

    print("\n=== Esito positivo, quota di coppie accettate dal giudice ===")
    for nome, chiave in (("prompt nudo", "esito_baseline"), ("braccio CAF", "esito_caf"),
                         ("dopo il Fix", "esito_fix")):
        q = sum(1 for r in righe if r[chiave])
        print(f"  {nome:14s} {q:4d}/{len(righe)} = {100*q/len(righe):.1f}%")
    print("  (il braccio CAF e' 0% per costruzione: entrano solo le non accettate)")

    campi = list(righe[0].keys())
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campi)
        w.writeheader()
        w.writerows(righe)
    print(f"\nper coppia: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

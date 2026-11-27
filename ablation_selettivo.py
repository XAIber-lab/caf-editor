#!/usr/bin/env python3
"""E3: il CAF selettivo, misurato a meta' campione. Questo script non spende.

    python ablation_selettivo.py

La regola di selezione, fissata in `docs/PREREGISTRAZIONE_FINALE.md` sez. 3: una cella
riceve le clausole (Control piu' il mandato CAP-005) **solo se** la differenza appaiata CAF
meno baseline su quella cella ha IC 95% interamente sopra lo zero. Nelle celle spente il
braccio selettivo e' la richiesta nuda, quindi la differenza e' zero per costruzione.

**Perche' a meta' campione.** La preregistrazione prevedeva 360 coppie mai usate, fuori dal
prefisso di 4.154. Quel prefisso non esiste piu': il braccio ha coperto **tutte** le 21.100
coppie zero-shot del corpus, quindi non c'e' una coppia zero-shot non usata, e misurare la
politica sulle stesse coppie che hanno scelto le celle sarebbe circolare. La separazione si
ottiene dividendo il campione: le celle si scelgono su una meta' (A) e la politica si misura
sull'altra (B), con seme dichiarato e divisione stratificata per cella. E' la stessa
separazione che la preregistrazione chiedeva, su piu' dati, e a costo zero. Deviazione
dichiarata nel protocollo sez. 22.

Ipotesi, dalla preregistrazione:

    H12  la differenza appaiata fra braccio selettivo e baseline sulla meta' B e'
         positiva, con IC 95% sopra lo zero
    H13  quella differenza e' superiore a quella del braccio uniforme. Qui il
         confronto e' appaiato sulle stesse coppie di B, meglio del confronto non
         appaiato che la preregistrazione dichiarava.
"""
import argparse
import csv
import os
import random
from collections import defaultdict

from analisi_fix import intervallo, riga_ic

ROOT = os.path.dirname(os.path.abspath(__file__))


def leggi(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return [r for r in csv.DictReader(fh) if r.get("pair_id")]


def celle_accese(righe):
    """Le celle con IC 95% della differenza appaiata interamente sopra lo zero."""
    per = defaultdict(list)
    for r in righe:
        per[(r["category"], r["chart_type"])].append(float(r["diff"]))
    accese, tabella = set(), []
    for c, v in sorted(per.items()):
        m, h, n = intervallo(v)
        on = m > h > 0
        if on:
            accese.add(c)
        tabella.append((c, n, m, h, on))
    return accese, tabella


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dati", default="analisi/ablation_corpus/risultati_caf.csv")
    ap.add_argument("--seme", type=int, default=42)
    ap.add_argument("--ripetizioni", type=int, default=200,
                    help="divisioni alternative, come sensibilita'")
    ap.add_argument("--out", default="analisi/ablation_corpus/selettivo.csv")
    a = ap.parse_args()

    righe = leggi(a.dati)
    print(f"coppie appaiate: {len(righe)} da {a.dati}")

    tutte, tab_tutte = celle_accese(righe)
    print("\n=== La regola sul braccio intero, per riferimento ===")
    for c, n, m, h, on in sorted(tab_tutte, key=lambda x: -x[2]):
        print(f"  {'ACCESA ' if on else 'spenta '} {c[0] + '/' + c[1]:20s} n={n:5d}  "
              f"{m:+.3f} +/- {h:.3f}")

    # divisione stratificata per cella, seme dichiarato
    rnd = random.Random(a.seme)
    per = defaultdict(list)
    for r in righe:
        per[(r["category"], r["chart_type"])].append(r)
    A, B = [], []
    for c in sorted(per):
        v = per[c][:]
        rnd.shuffle(v)
        meta = len(v) // 2
        A.extend(v[:meta])
        B.extend(v[meta:])
    print(f"\ndivisione con seme {a.seme}: A {len(A)} coppie, B {len(B)} coppie")

    accese, tab_A = celle_accese(A)
    print("\n=== Le celle scelte sulla meta' A, e solo su A ===")
    for c, n, m, h, on in sorted(tab_A, key=lambda x: -x[2]):
        print(f"  {'ACCESA ' if on else 'spenta '} {c[0] + '/' + c[1]:20s} n={n:5d}  "
              f"{m:+.3f} +/- {h:.3f}")
    print(f"  accese: {len(accese)} su 12")
    if accese == tutte:
        print("  stessa scelta del braccio intero")
    else:
        print(f"  DIVERSA dal braccio intero: solo su A "
              f"{sorted(x[0] + '/' + x[1] for x in accese - tutte)}, "
              f"solo sul tutto {sorted(x[0] + '/' + x[1] for x in tutte - accese)}")

    # la politica applicata a B: dove la cella e' spenta, l'uscita e' la richiesta nuda
    for r in B:
        on = (r["category"], r["chart_type"]) in accese
        r["acc_selettivo"] = float(r["acc_caf"]) if on else float(r["acc_baseline"])
        r["diff_selettivo"] = r["acc_selettivo"] - float(r["acc_baseline"])
        r["diff_uniforme"] = float(r["diff"])
        r["cella_accesa"] = int(on)

    print("\n=== H12: braccio selettivo meno baseline, sulla meta' B ===")
    print(riga_ic("tutte le coppie di B", [r["diff_selettivo"] for r in B]))
    print(riga_ic("  solo le celle accese", [r["diff_selettivo"] for r in B
                                             if r["cella_accesa"]]))
    print("  (nelle celle spente la differenza e' zero per costruzione, non per misura)")

    print("\n=== H13: selettivo meno uniforme, appaiato sulle stesse coppie di B ===")
    print(riga_ic("tutte le coppie di B", [r["diff_selettivo"] - r["diff_uniforme"]
                                           for r in B]))
    print(riga_ic("  braccio uniforme su B", [r["diff_uniforme"] for r in B]))

    print("\n=== Per operazione, braccio selettivo su B ===")
    for op in ("GENERATE", "EDIT", "DELETE"):
        print(riga_ic(op, [r["diff_selettivo"] for r in B if r["category"] == op]))

    print(f"\n=== Sensibilita': {a.ripetizioni} divisioni alternative ===")
    rnd2 = random.Random(a.seme + 1)
    ms, uguali, nsel = [], 0, []
    for _ in range(a.ripetizioni):
        A2, B2 = [], []
        for c in sorted(per):
            v = per[c][:]
            rnd2.shuffle(v)
            meta = len(v) // 2
            A2.extend(v[:meta])
            B2.extend(v[meta:])
        acc2, _ = celle_accese(A2)
        nsel.append(len(acc2))
        uguali += (acc2 == accese)
        d = [(float(r["acc_caf"]) if (r["category"], r["chart_type"]) in acc2
              else float(r["acc_baseline"])) - float(r["acc_baseline"]) for r in B2]
        ms.append(sum(d) / len(d))
    ms.sort()
    print(f"  differenza media: {sum(ms)/len(ms):+.4f}, "
          f"intervallo [{ms[int(0.025*len(ms))]:+.4f}, "
          f"{ms[min(len(ms)-1, int(0.975*len(ms)))]:+.4f}]")
    print(f"  divisioni che scelgono le stesse celle della primaria: "
          f"{uguali}/{a.ripetizioni}; celle accese per divisione, "
          f"da {min(nsel)} a {max(nsel)}")
    print(f"  divisioni con differenza positiva: "
          f"{sum(1 for m in ms if m > 0)}/{a.ripetizioni}")

    # due controlli che un revisore chiederebbe: una politica casuale con lo stesso
    # numero di celle accese, e la politica scelta su B stessa, che e' il tetto
    print("\n=== Controlli: politica casuale e tetto dell'oracolo ===")
    chiavi = sorted(per)
    rnd3 = random.Random(a.seme + 2)
    casuali = []
    for _ in range(a.ripetizioni):
        scelte = set(rnd3.sample(chiavi, len(accese)))
        d = [(float(r["acc_caf"]) if (r["category"], r["chart_type"]) in scelte
              else float(r["acc_baseline"])) - float(r["acc_baseline"]) for r in B]
        casuali.append(sum(d) / len(d))
    casuali.sort()
    vera = sum(r["diff_selettivo"] for r in B) / len(B)
    print(f"  politica casuale con {len(accese)} celle: mediana "
          f"{casuali[len(casuali)//2]:+.4f}, intervallo "
          f"[{casuali[int(0.025*len(casuali))]:+.4f}, "
          f"{casuali[min(len(casuali)-1, int(0.975*len(casuali)))]:+.4f}]")
    print(f"  casuali che arrivano alla politica vera ({vera:+.4f}): "
          f"{sum(1 for m in casuali if m >= vera)}/{a.ripetizioni}")
    oracolo, _ = celle_accese(B)
    d = [(float(r["acc_caf"]) if (r["category"], r["chart_type"]) in oracolo
          else float(r["acc_baseline"])) - float(r["acc_baseline"]) for r in B]
    print(f"  tetto dell'oracolo (celle scelte su B e misurate su B): "
          f"{sum(d)/len(d):+.4f} con {len(oracolo)} celle accese")

    campi = ["pair_id", "category", "chart_type", "cella_accesa", "acc_baseline",
             "acc_caf", "acc_selettivo", "diff_uniforme", "diff_selettivo"]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campi, extrasaction="ignore")
        w.writeheader()
        w.writerows(B)
    print(f"\nper coppia della meta' B: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

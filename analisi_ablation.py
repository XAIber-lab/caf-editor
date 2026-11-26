#!/usr/bin/env python3
"""The ablation, read from the judge verdicts of each arm.

    python analisi_ablation.py --selftest            # su dati finti, niente toccato
    python analisi_ablation.py --config box_few \
        --arm baseline=gold_eval_v3_fewshot/eval_report.csv \
        --arm control=analisi/ablation/eval_control/eval_report.csv \
        --arm exec=analisi/ablation/eval_exec/eval_report.csv \
        --arm drift=analisi/ablation/eval_drift/eval_report.csv

Uscite in --out (default analisi/ablation/risultati):
    per_braccio.csv   una riga per braccio e strato
    confronti.csv     le differenze che il paper riporta, in punti percentuali
    summary.json      tutto, piu' i parametri con cui e' stato prodotto
    paper/tables/ablation.tex   solo con dati veri

Che cosa misura. I bracci differiscono per le clausole messe nel prompt del modello
immagine, non per la domanda fatta al giudice (vedi ablation_manifest.py). Le
differenze che il protocollo dichiara:
    control - baseline   effetto delle clausole Control
    exec - control       effetto della sola CAP-005: i due prompt differiscono
                         per quella clausola e per nient'altro
    caf - exec           effetto del passo Fix
    drift - baseline     controllo di deriva, stesse 36 coppie e stesso prompt
                         della run originale, mesi dopo
La misura primaria di CAP-005 e' la quota di esecuzione, non l'Accuracy: la clausola
dice di non restituire l'immagine intatta.

Lo strato che conta. In 209 delle 216 richieste il generatore aveva aggiunto da se'
la clausola di salvaguardia che autorizza a non toccare niente, e CAP-005 la
contraddice; le 7 senza non bastano per un confronto. La clausola ha due forme,
"IMPORTANT:" nelle DELETE e GENERATE e "IMPORTANT fallback:" nelle EDIT, e la prima
da sola leggeva ogni EDIT come priva di salvaguardia (PROTOCOLLO sez. 14): lo strato
si legge dalla colonna forma_salvaguardia dei manifest, non dalla sola presenza. La
stratificazione e' stata fissata prima di qualunque punteggio e viene dai manifest,
non da qui.

Niente di questo script sa quale configurazione di giudice ha vinto. Configurazione,
soglia binaria e politica di fiducia sono parametri, non costanti: `--outcome-t` e'
congelata a 3 dalla decisione 5 del piano di analisi e il parametro esiste per la
matrice 4x4 di sensibilita' dei supplementari, non perche' la soglia sia aperta;
`--tiers` tiene solo i tier di confidenza di cui l'accordo sia dimostrato. Cambiarli
non obbliga a rietichettare: i verdetti sono grezzi, le soglie si applicano dopo.

Statistica: nessuna. Con 216 item per braccio il protocollo dichiara risolvibile una
differenza di circa 12 punti sulla quota di esecuzione; sotto quella soglia i numeri
si riportano come descrittivi (`--min-diff`). Fonte:
docs/PROTOCOLLO_ABLATION_CAF.md.
"""
import argparse
import io
import json
import os
import shutil
import sys
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import analisi_agreement as ag                                     # noqa: E402

ABL = os.path.join(ROOT, "analisi", "ablation")
ORDER = ["baseline", "control", "exec", "caf", "drift"]
PAIRS = [("control", "baseline", "clausole Control"),
         ("exec", "control", "solo CAP-005"),
         ("caf", "exec", "passo Fix"),
         ("drift", "baseline", "deriva del modello")]
LABEL = {"baseline": "Baseline (corpus prompt)", "control": "Control clauses",
         "exec": "Control + CAP-005", "caf": "Control + CAP-005 + Fix",
         "drift": "Drift control"}
STRATA = [("tutte", None), ("con clausola", 1), ("senza clausola", 0)]


# ------------------------------------------------------------------ lettura ----
def read_report(path):
    """I verdetti di un braccio, una riga per coppia, famiglie espanse."""
    df = pd.read_csv(path, dtype={"pair_id": str}).drop_duplicates("pair_id", keep="last")
    df["accuracy"] = pd.to_numeric(df["accuracy"], errors="coerce")
    fams = df["families"].fillna("").astype(str)
    for f in ag.FAMILIES:
        df[f] = fams.str.contains(rf"\b{f}\b", regex=True).astype(int)
    df["executed"] = (df["executed"].astype(str).str.strip().str.lower()
                      .map({"true": 1, "1": 1, "false": 0, "0": 0}))
    return df.set_index("pair_id")


def read_manifest(arm, abl=ABL):
    """pair_id -> strato. Il manifest e' la fonte della stratificazione."""
    path = os.path.join(abl, f"manifest_{arm}.csv")
    if not os.path.exists(path):
        return None
    m = pd.read_csv(path, dtype={"pair_id": str}).drop_duplicates("pair_id", keep="last")
    m["clausola_salvaguardia"] = pd.to_numeric(m["clausola_salvaguardia"], errors="coerce")
    return m.set_index("pair_id")


# ------------------------------------------------------------------- misure ----
def measure(df, outcome_t):
    row = {"n": int(len(df)),
           "quota_executed": float(df["executed"].mean()),
           "accuracy_media": float(df["accuracy"].mean()),
           "quota_esito_positivo": float((df["accuracy"] >= outcome_t).mean())}
    for f in ag.FAMILIES:
        row[f"fam_{f}"] = float(df[f].mean())
    return row


def by_strata(df, strato_di, outcome_t):
    out = []
    for nome, val in STRATA:
        sub = df if val is None else df[strato_di.reindex(df.index) == val]
        if len(sub) == 0:
            continue
        out.append(dict(measure(sub, outcome_t), strato=nome))
    return out


def by_category(df, outcome_t):
    out = []
    for cat, sub in df.groupby("category"):
        out.append(dict(measure(sub, outcome_t), strato=f"op {cat}"))
    return out


# ---------------------------------------------------------------- confronti ----
def compare(arms, rows, outcome_t, min_diff):
    """Le differenze dichiarate, sulle coppie in comune ai due bracci."""
    out = []
    for a, b, perche in PAIRS:
        if a not in arms or b not in arms:
            continue
        common = arms[a].index.intersection(arms[b].index)
        if len(common) == 0:
            continue
        da, db = arms[a].loc[common], arms[b].loc[common]
        for nome, val in STRATA:
            if val is None:
                ia, ib = da, db
            else:
                keep = rows.reindex(common)["clausola_salvaguardia"] == val
                ia, ib = da[keep.values], db[keep.values]
            if len(ia) == 0:
                continue
            d_exec = 100 * (ia["executed"].mean() - ib["executed"].mean())
            d_pass = 100 * ((ia["accuracy"] >= outcome_t).mean()
                            - (ib["accuracy"] >= outcome_t).mean())
            out.append({"braccio": a, "contro": b, "perche": perche, "strato": nome,
                        "n": int(len(ia)),
                        "delta_executed_pp": round(float(d_exec), 1),
                        "delta_esito_pp": round(float(d_pass), 1),
                        "delta_accuracy": round(float(ia["accuracy"].mean()
                                                      - ib["accuracy"].mean()), 3),
                        "risolvibile": bool(abs(d_exec) >= min_diff)})
    return out


# ------------------------------------------------------------------- tabella ----
def tex_table(per_arm, outcome_t):
    """Corpo della tabella: un braccio per riga, lo strato pulito a parte."""
    def pick(arm, strato):
        for r in per_arm:
            if r["braccio"] == arm and r["strato"] == strato:
                return r
        return None

    lines = []
    for arm in ORDER:
        tutte, pulito = pick(arm, "tutte"), pick(arm, "senza clausola")
        if tutte is None:
            continue
        cells = [LABEL[arm], str(tutte["n"]),
                 f"{100 * tutte['quota_executed']:.1f}",
                 f"{tutte['accuracy_media']:.2f}",
                 f"{100 * tutte['quota_esito_positivo']:.1f}"]
        cells.append(f"{100 * pulito['quota_executed']:.1f}" if pulito else "n/a")
        cells.append(f"{pulito['accuracy_media']:.2f}" if pulito else "n/a")
        lines.append(" & ".join(cells) + r" \\")
    head = (r"\begin{tabular}{lrrrrrr}" "\n" r"\toprule" "\n"
            r"& \multicolumn{4}{c}{All requests} & \multicolumn{2}{c}{No safeguard clause} \\"
            "\n" r"\cmidrule(lr){2-5} \cmidrule(lr){6-7}" "\n"
            r"Arm & $n$ & Exec. & Acc. & Pass & Exec. & Acc. \\" "\n" r"\midrule")
    return head + "\n" + "\n".join(lines) + "\n" + r"\bottomrule" "\n" + r"\end{tabular}" + "\n"


# ------------------------------------------------------------------ selftest ----
def selftest():
    """Misure e confronti su due bracci finti: nessun file del progetto toccato."""
    base = tempfile.mkdtemp(prefix="abl_")
    abl = os.path.join(base, "abl")
    os.makedirs(abl)
    ids = [f"p{i:03d}" for i in range(20)]
    # 10 coppie con la clausola, 10 senza; il braccio exec esegue 5 volte in piu'
    pd.DataFrame({"pair_id": ids, "clausola_salvaguardia": [1] * 10 + [0] * 10,
                  "category": ["DELETE"] * 10 + ["EDIT"] * 10}).to_csv(
        os.path.join(abl, "manifest_control.csv"), index=False)
    shutil.copy(os.path.join(abl, "manifest_control.csv"),
                os.path.join(abl, "manifest_exec.csv"))

    def report(executed, acc, path):
        pd.DataFrame({"pair_id": ids, "executed": executed, "accuracy": acc,
                      "families": ["LAYOUT"] * 20,
                      "category": ["DELETE"] * 10 + ["EDIT"] * 10}).to_csv(path, index=False)

    p1, p2 = os.path.join(abl, "c.csv"), os.path.join(abl, "e.csv")
    report([True] * 10 + [False] * 10, [2] * 20, p1)
    report([True] * 15 + [False] * 5, [3] * 20, p2)
    arms = {"control": read_report(p1), "exec": read_report(p2)}
    rows = read_manifest("control", abl)
    per_arm = []
    for a, df in arms.items():
        for r in by_strata(df, rows["clausola_salvaguardia"], 3):
            per_arm.append(dict(r, braccio=a))
    conf = compare(arms, rows, 3, 12.0)

    ok = 0
    def chk(cond, what):
        nonlocal ok
        assert cond, what
        ok += 1
        print(f"  ok  {what}")

    g = {(r["braccio"], r["strato"]): r for r in per_arm}
    chk(g[("control", "tutte")]["quota_executed"] == 0.5, "control esegue 10 su 20")
    chk(g[("exec", "tutte")]["quota_executed"] == 0.75, "exec esegue 15 su 20")
    chk(g[("control", "con clausola")]["n"] == 10, "lo strato con clausola e' 10 coppie")
    chk(g[("control", "tutte")]["quota_esito_positivo"] == 0.0, "accuracy 2 non passa la soglia 3")
    chk(g[("exec", "tutte")]["quota_esito_positivo"] == 1.0, "accuracy 3 passa la soglia 3")
    d = [c for c in conf if c["braccio"] == "exec" and c["strato"] == "tutte"][0]
    chk(d["delta_executed_pp"] == 25.0, "exec - control = 25 punti di esecuzione")
    chk(d["risolvibile"] is True, "25 punti sta sopra la soglia di risoluzione")
    dsenza = [c for c in conf if c["braccio"] == "exec" and c["strato"] == "senza clausola"][0]
    chk(dsenza["delta_executed_pp"] == 50.0, "nello strato senza clausola la differenza e' 50")
    chk(all(c["n"] <= 20 for c in conf), "i confronti stanno sulle coppie in comune")
    t = tex_table(per_arm, 3)
    chk(r"\toprule" in t and "Control clauses" in t, "la tabella si scrive")
    chk("n/a" not in t.split("Control clauses")[1].split(r"\\")[0], "lo strato pulito c'e'")
    # con una soglia diversa i numeri cambiano senza rietichettare
    alt = [r for r in by_strata(arms["exec"], rows["clausola_salvaguardia"], 4)
           if r["strato"] == "tutte"][0]
    chk(alt["quota_esito_positivo"] == 0.0, "con --outcome-t 4 l'accuracy 3 non passa piu'")
    shutil.rmtree(base, ignore_errors=True)
    print(f"\nselftest: {ok}/{ok} controlli passati, niente scritto nel progetto")
    return 0


# ---------------------------------------------------------------------- main ----
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", action="append", default=[], metavar="nome=eval_report.csv")
    ap.add_argument("--config", default="", help="etichetta della configurazione di giudice")
    ap.add_argument("--outcome-t", type=int, default=ag.OUTCOME_T,
                    help="soglia dell'esito positivo sull'Accuracy (ancora aperta)")
    ap.add_argument("--tiers", default="", help="tieni solo questi confidence_tier")
    ap.add_argument("--min-diff", type=float, default=12.0,
                    help="punti percentuali risolvibili con 216 item per braccio")
    ap.add_argument("--out", default=os.path.join("analisi", "ablation", "risultati"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.arm:
        ap.error("serve almeno un --arm nome=eval_report.csv (o --selftest)")

    arms, sorgenti = {}, {}
    for spec in a.arm:
        name, _, path = spec.partition("=")
        if name not in ORDER:
            ap.error(f"braccio sconosciuto: {name} (attesi {', '.join(ORDER)})")
        df = read_report(os.path.join(ROOT, path) if not os.path.isabs(path) else path)
        man = read_manifest("baseline" if name == "baseline" else name)
        if man is not None:
            df = df.loc[df.index.intersection(man.index)]
        if a.tiers and "confidence_tier" in df.columns:
            keep = [t.strip() for t in a.tiers.split(",") if t.strip()]
            df = df[df["confidence_tier"].isin(keep)]
        arms[name] = df
        sorgenti[name] = path
        print(f"{name:<9} {len(df):>4} coppie da {path}")

    strat = None
    for name in ("control", "exec", "caf", "baseline", "drift"):
        man = read_manifest("baseline" if name == "baseline" else name)
        if man is not None and "clausola_salvaguardia" in man.columns:
            strat = man if strat is None else pd.concat(
                [strat, man[~man.index.isin(strat.index)]])
    if strat is None:
        print("manifest assenti: lancia prima python ablation_manifest.py --all")
        return 1

    per_arm = []
    for name in ORDER:
        if name not in arms:
            continue
        df = arms[name]
        for r in by_strata(df, strat["clausola_salvaguardia"], a.outcome_t) + \
                by_category(df, a.outcome_t):
            per_arm.append(dict(r, braccio=name))
    conf = compare(arms, strat, a.outcome_t, a.min_diff)

    out_dir = os.path.join(ROOT, a.out)
    os.makedirs(out_dir, exist_ok=True)
    pd.DataFrame(per_arm).to_csv(os.path.join(out_dir, "per_braccio.csv"),
                                 index=False, lineterminator="\n")
    pd.DataFrame(conf).to_csv(os.path.join(out_dir, "confronti.csv"),
                              index=False, lineterminator="\n")
    summary = {"config_giudice": a.config, "outcome_t": a.outcome_t,
               "tiers_tenuti": a.tiers or "tutti", "min_diff_pp": a.min_diff,
               "sorgenti": sorgenti, "per_braccio": per_arm, "confronti": conf}
    io.open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8",
            newline="\n").write(json.dumps(summary, indent=2, ensure_ascii=False))

    if not a.config:
        print("\nsenza --config la tabella del paper NON viene scritta: "
              "la configurazione del giudice fa parte del numero")
    else:
        tex = os.path.join(ROOT, "paper", "tables", "ablation.tex")
        io.open(tex, "w", encoding="utf-8", newline="\n").write(
            tex_table(per_arm, a.outcome_t))
        print(f"\nscritta paper/tables/ablation.tex (giudice {a.config})")

    print(f"\n{'braccio':<9}{'n':>5}{'exec%':>8}{'acc':>6}{'pass%':>7}   strato")
    for r in per_arm:
        if r["strato"] in ("tutte", "senza clausola"):
            print(f"{r['braccio']:<9}{r['n']:>5}{100 * r['quota_executed']:>8.1f}"
                  f"{r['accuracy_media']:>6.2f}{100 * r['quota_esito_positivo']:>7.1f}"
                  f"   {r['strato']}")
    print("\ndifferenze dichiarate (punti percentuali sulla quota di esecuzione)")
    for c in conf:
        flag = "" if c["risolvibile"] else f"  (sotto {a.min_diff:g} punti: descrittiva)"
        print(f"  {c['braccio']} - {c['contro']:<9} {c['strato']:<15} "
              f"n={c['n']:<4} exec {c['delta_executed_pp']:+.1f}  "
              f"esito {c['delta_esito_pp']:+.1f}{flag}")
    print(f"\nuscite in {os.path.relpath(out_dir, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

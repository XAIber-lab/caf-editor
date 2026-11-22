"""Tiene sotto controllo i numeri del paper: audit delle fonti e macro per la chiusura.

Due usi, indipendenti.

  python numeri_paper.py --audit
      Legge paper/sections/*.tex e paper/main.tex, associa a ogni frase con numeri il
      commento `% source:` piu' vicino sopra di essa e scrive docs/NUMERI_DEL_PAPER.md:
      una riga per frase, in italiano, con i numeri, la fonte e lo stato. Esce con 1 se
      trova numeri senza fonte (il controllo finale della sezione F del TODO).

  python numeri_paper.py --chiusura <cartella di analisi_chiusura.py>
      Legge summary.json e selection.csv e scrive paper/numbers.tex: le macro con i
      numeri della crowd e dell'accordo, piu' la loro riga in docs/NUMERI_DEL_PAPER.md.
      Nel testo si scrive \\crowdRaters, non "40": alla chiusura cambia il valore, non
      il paper.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SECTIONS = os.path.join(ROOT, "paper", "sections")
MAIN_TEX = os.path.join(ROOT, "paper", "main.tex")
OUT_MD = os.path.join(ROOT, "docs", "NUMERI_DEL_PAPER.md")
OUT_TEX = os.path.join(ROOT, "paper", "numbers.tex")

# numeri che non sono claim: misure di figura, versioni, indici di nota
NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?%?")
SKIP_LINE = re.compile(r"^\s*\\(begin|end|includegraphics|label|input|usepackage|"
                       r"documentclass|caption\*?\{?\s*$|vspace|hspace|setlength|"
                       r"bibliography|newcommand|def|section|subsection|paragraph|"
                       r"ccsdesc|keywords|teaser|CCScatlist|maketitle)")
# le note \todo e \todo[inline] non sono prosa: fuori prima di cercare i numeri
TODO_SPAN = re.compile(r"\\todo(?:\[[^\]]*\])?\{(?:[^{}]|\{[^{}]*\})*\}", re.DOTALL)
SKIP_SPAN = re.compile(r"\\(ccite|cite|ref|autoref|Cref|cref|label|includegraphics|"
                       r"todo|rev|linewidth|textwidth|columnwidth)\s*\{[^}]*\}"
                       r"|\d+(?:\.\d+)?\\(linewidth|textwidth|columnwidth|cm|pt|in)"
                       r"|\\[a-zA-Z]+\s*\[[^\]]*\]"
                       r"|\\[a-zA-Z]+\s*\{[^}]*\.(pdf|png|jpg)\}")
# numeri che non sono claim: anni, e rimandi interni (issue 1, Sec. 2, Fig. 3)
SKIP_NUMBER = re.compile(r"(?:19|20)\d\d(?:\s*[-–]\s*(?:19|20)?\d\d)?"
                         r"|(?:issue|issues|Sec\.?|Section|Fig\.?|Figure|Tab\.?|Table|"
                         r"item|step|stage|phase|point|R)\s*~?\s*\d+"
                         # richiami ai sottolabel di una figura, es. "Zone (1)": sono
                         # etichette, non misure, e pretendere una fonte spinge a inventarla
                         r"|\(\d\)")
COMMENT = re.compile(r"(?<!\\)%")
# numeri che arrivano solo alla chiusura: la riga va rigenerata
PENDING = re.compile(r"crowd(?!_app)|agreement|accordo|analisi_chiusura|analisi_agreement|"
                     r"numbers\.tex|selection\.csv|judge_v3_batch", re.IGNORECASE)
MACRO = re.compile(r"\\[a-zA-Z]+")


def paragraphs(lines):
    """Blocchi separati da righe vuote, con i numeri di riga originali."""
    block, start = [], 1
    for i, raw in enumerate(lines, start=1):
        if raw.strip():
            if not block:
                start = i
            block.append((i, raw.rstrip()))
        elif block:
            yield start, block
            block = []
    if block:
        yield start, block


def claims(path):
    """Frasi con numeri di un .tex, con la fonte dichiarata nello stesso blocco.

    Convenzione del paper: il commento `% source:` sta subito DOPO la frase che
    documenta, dentro lo stesso paragrafo."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    # le note \todo possono occupare piu' righe: si svuotano tenendo i numeri di riga
    text = TODO_SPAN.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    lines = text.splitlines()
    out = []
    for _, block in paragraphs(lines):
        # il paper usa "% source:" nella prosa e "% script:" nei blocchi di figura
        tagged = [(i, ln.split(tag, 1)[1].strip())
                  for i, ln in block for tag in ("source:", "script:")
                  if ln.lstrip().startswith("%") and tag in ln]
        in_ccs = False
        for i, line in block:
            if "\\begin{CCSXML}" in line:
                in_ccs = True
            if "\\end{CCSXML}" in line:
                in_ccs = False
                continue
            if in_ccs or line.lstrip().startswith("%") or SKIP_LINE.match(line):
                continue
            # la fonte piu' vicina, preferendo quella subito sotto la frase
            after = [(j - i, s) for j, s in tagged if j >= i]
            before = [(i - j, s) for j, s in tagged if j < i]
            source = min(after)[1] if after else (min(before)[1] if before else None)
            body = SKIP_NUMBER.sub(" ", SKIP_SPAN.sub(" ", COMMENT.split(line)[0]))
            nums = NUMBER.findall(body)
            if not nums:
                continue
            out.append({"file": os.path.basename(path), "line": i, "numbers": nums,
                        "text": " ".join(body.split())[:160], "source": source,
                        "macros": sorted(set(MACRO.findall(body)))})
    return out


def audit():
    # solo le sezioni: main.tex e' preambolo, autori e affiliazioni, non claim
    files = [os.path.join(SECTIONS, f) for f in sorted(os.listdir(SECTIONS))
             if f.endswith(".tex")]
    rows = [c for f in files for c in claims(f)]
    orphans = [r for r in rows if not r["source"]]

    L = ["# Numeri del paper",
         "",
         "Generato da `python numeri_paper.py --audit`. Una riga per frase del paper che",
         "contiene numeri, con la fonte dichiarata nel `.tex` col commento `% source:`.",
         "Serve a due cose: sapere che cosa si rompe quando arrivano i dati della crowd, e",
         "passare il controllo finale (nessun numero senza fonte).",
         "",
         f"Frasi con numeri: **{len(rows)}**. Senza fonte dichiarata: **{len(orphans)}**.",
         "",
         "Stato: *fisso* = il numero non cambia piu'; *alla chiusura* = si rigenera dopo la",
         "chiusura della crowd; *senza fonte* = da sistemare prima della submission.",
         ""]
    for f in sorted({r["file"] for r in rows}):
        L += [f"## {f}", "", "| riga | numeri | afferma | fonte | stato |",
              "|---|---|---|---|---|"]
        for r in [x for x in rows if x["file"] == f]:
            if not r["source"]:
                state = "**senza fonte**"
            elif PENDING.search(r["source"]) or any(m in ("\\crowdRaters", "\\judgeQwk")
                                                    for m in r["macros"]):
                state = "alla chiusura"
            else:
                state = "fisso"
            text = r["text"].replace("|", " ")
            src = (r["source"] or "").replace("|", " ")[:90]
            L.append(f"| {r['line']} | {', '.join(r['numbers'][:6])} | {text} | {src} | {state} |")
        L.append("")
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")

    print(f"frasi con numeri: {len(rows)}  senza fonte: {len(orphans)}")
    for r in orphans[:15]:
        print(f"  {r['file']}:{r['line']}  {r['text'][:90]}")
    print(f"scritto {os.path.relpath(OUT_MD, ROOT)}")
    return 1 if orphans else 0


def tex_macro(name, value):
    return "\\newcommand{\\" + name + "}{" + value + "}"


def num(x, nd=2):
    if x is None:
        return "n/d"
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    return f"{v:.{nd}f}" if v != int(v) or nd == 0 else f"{int(v)}"


def chiusura(out_dir):
    with open(os.path.join(out_dir, "summary.json"), encoding="utf-8") as fh:
        s = json.load(fh)
    meta, ir = s["meta"], s["inter_rater"]
    chosen = meta.get("chosen_judge")
    block = next((j for j in s["judges"] if j["judge"] == chosen), s["judges"][0])
    acc, adq = block["accuracy"], block["adequacy"]
    desc = [f for f, b in block["families"].items() if b.get("descriptive_only")]

    vals = [
        ("crowdRaters", str(meta.get("raters_used", "n/d"))),
        ("crowdJudgments", str(meta.get("judgments_used", "n/d"))),
        ("crowdPairs", str(meta.get("pairs", "n/d"))),
        ("crowdK", str(meta.get("min_k", "n/d"))),
        ("crowdFailedCheck", str(meta.get("n_raters_failed_check", 0))),
        ("crowdCutoff", str(meta.get("cutoff_utc") or "n/d")),
        ("crowdCheckRule", str(meta.get("check_rule") or "largo")),
        ("crowdSha", str(meta.get("crowd_sha256") or "n/d")[:12]),
        ("alphaAccuracy", num(ir.get("alpha_accuracy_ordinal"))),
        ("alphaOutcome", num(ir.get("alpha_outcome_nominal"))),
        ("chosenJudge", str(chosen).replace("_", " ")),
        ("judgeQwk", num(acc.get("qwk"))),
        ("judgeQwkLow", num((acc.get("qwk_ci") or [None, None])[0])),
        ("judgeQwkHigh", num((acc.get("qwk_ci") or [None, None])[1])),
        ("judgeExact", num(100 * acc["exact"], 1) if acc.get("exact") is not None else "n/d"),
        ("judgeAdjacent", num(100 * acc["adjacent"], 1) if acc.get("adjacent") is not None else "n/d"),
        ("judgeMae", num(acc.get("mae"))),
        ("judgeSmd", num(adq.get("smd"))),
        ("judgeDegradation", num(adq.get("degradation"))),
        ("humanCeiling", num(adq.get("loo_human"))),
        ("judgeAdequate", "adequate" if adq.get("adequate") else "not adequate"),
        ("familiesDescriptive", str(len(desc))),
    ]
    # dati sintetici: mai in paper/, altrimenti finiscono nel PDF
    simulated = bool(meta.get("simulated"))
    out_tex = (os.path.join(out_dir, "numbers_SIMULATO.tex") if simulated else OUT_TEX)
    L = [f"% generato da numeri_paper.py --chiusura {os.path.basename(out_dir)}",
         f"% source: {meta.get('command')}",
         f"% export sha256: {meta.get('crowd_sha256')}, cutoff UTC: {meta.get('cutoff_utc')}",
         "% nel testo si usano le macro, non i numeri scritti a mano"]
    if simulated:
        L.insert(0, "% ATTENZIONE: DATI SINTETICI, non entrano nel paper")
    L += [tex_macro(n, v) for n, v in vals]
    with open(out_tex, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    if simulated:
        print(f"DATI SINTETICI: scritte {len(vals)} macro in "
              f"{out_tex}, paper/ non toccato")
        return 0

    rows = ["", "## Numeri della chiusura (macro di `paper/numbers.tex`)", "",
            "Nel testo si scrive la macro, mai il numero. Si rigenerano con",
            f"`python numeri_paper.py --chiusura {os.path.basename(out_dir)}`.", "",
            "| macro | valore | che cosa e' |", "|---|---|---|"]
    glossa = {
        "crowdRaters": "rater inclusi nell'analisi",
        "crowdJudgments": "giudizi usati",
        "crowdPairs": "coppie analizzate",
        "crowdK": "giudizi minimi per coppia",
        "crowdFailedCheck": "rater esclusi dal controllo di attenzione",
        "crowdCutoff": "chiusura della raccolta (UTC)",
        "crowdCheckRule": "criterio del controllo nella primaria",
        "crowdSha": "sha256 dell'export, primi 12 caratteri",
        "alphaAccuracy": "accordo fra umani su Accuracy (alfa ordinale)",
        "alphaOutcome": "accordo fra umani sull'esito",
        "chosenJudge": "configurazione scelta dalla regola del piano",
        "judgeQwk": "accordo judge-umani su Accuracy (QWK)",
        "judgeQwkLow": "estremo basso dell'IC 95%",
        "judgeQwkHigh": "estremo alto dell'IC 95%",
        "judgeExact": "percentuale di accordo esatto",
        "judgeAdjacent": "percentuale entro un punto",
        "judgeMae": "errore medio assoluto in punti di Accuracy",
        "judgeSmd": "bias sistematico, soglia 0,15",
        "judgeDegradation": "scarto dal tetto umano, soglia 0,10",
        "humanCeiling": "tetto umano (un umano contro gli altri)",
        "judgeAdequate": "verdetto sui tre criteri",
        "familiesDescriptive": "famiglie riportate come solo descrittive",
    }
    for n, v in vals:
        rows.append(f"| `\\{n}` | {v} | {glossa.get(n, '')} |")
    with open(OUT_MD, "a", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")

    print(f"scritte {len(vals)} macro in {os.path.relpath(OUT_TEX, ROOT)}")
    print(f"aggiunta la tabella a {os.path.relpath(OUT_MD, ROOT)}")
    print("nel main.tex serve una riga: " + "\\input{numbers}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true", help="elenco dei numeri e delle fonti")
    ap.add_argument("--chiusura", metavar="DIR", help="cartella di analisi_chiusura.py")
    a = ap.parse_args()
    if not a.audit and not a.chiusura:
        ap.error("serve --audit o --chiusura")
    rc = audit() if a.audit else 0
    if a.chiusura:
        rc = chiusura(a.chiusura) or rc
    return rc


if __name__ == "__main__":
    sys.exit(main())

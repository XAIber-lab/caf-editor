#!/usr/bin/env python3
"""Can the Avoid linter be ablated on the corpus prompts? Measured answer: no.

    python audit_avoid.py

The Avoid rules (CAF, thesis Table 4.2) are guardrails on a DESIGNER's request.
The corpus requests are machine generated and already quantified, so the linter
fires on them without having anything to fix. This prints the numbers quoted in
`docs/AUDIT_CAF.md` §7, which is why the ablation drops the Control+Avoid arm and
Avoid moves to the GUI user study, where requests are written by people.
"""
import collections
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "gui_worktree", "cafstudio"))
from caf import avoid                                             # noqa: E402

# Encoding che si assumono con legenda: il linter chiede a chi lo chiama se la legenda
# c'e' (AVA-002) e il default True e' quello che genera il rumore. ASSUNZIONE da
# verificare su un campione di immagini: nel dataset CHART-Synthetic non tutte le pie
# e le line hanno una legenda disegnata.
WITH_LEGEND = {"pie", "line", "scatter"}


def main(gold=os.path.join(ROOT, "gold_manifest.csv")):
    rows = [r for r in csv.DictReader(open(gold, encoding="utf-8"))
            if r["method"] == "zero"]
    words = collections.Counter()
    n_warned = quant = 0
    ava2_default = ava2_real = 0
    for r in rows:
        text = r["prompt_text"]
        warns = avoid.lint(text)
        n_warned += bool(warns)
        for w in warns:
            if w["rule"] == "AVA-001":
                words[w["match"].lower()] += 1
                quant += bool(re.search(r"\d", text))
            if w["rule"] == "AVA-002":
                ava2_default += 1
        has_legend = r["chart_type"] in WITH_LEGEND
        ava2_real += sum(1 for w in avoid.lint(text, has_legend=has_legend)
                         if w["rule"] == "AVA-002")

    print(f"item zero-shot del gold: {len(rows)}")
    print(f"item con almeno un avviso Avoid: {n_warned} "
          f"({100 * n_warned / len(rows):.0f}%)")
    print(f"AVA-001 (termini vaghi): {sum(words.values())} avvisi, "
          f"{quant} su prompt che contengono gia' un numero "
          f"({100 * quant / max(1, sum(words.values())):.0f}%)")
    print(f"  parole che lo fanno scattare: "
          f"{', '.join(f'{w} x{n}' for w, n in words.most_common())}")
    print(f"AVA-002 (comando implicito sulla legenda): {ava2_default} avvisi col default "
          f"has_legend=True, {ava2_real} passando la legenda per encoding")
    print("\nConclusione (docs/AUDIT_CAF.md §7): AVA-001 e' rumore su questo materiale, "
          "AVA-002 ha ragione ma chiede\nquello che la clausola Control CAP-004 dice gia', "
          "quindi il braccio Control+Avoid non e'\nidentificabile sul corpus: Avoid si misura "
          "nello user study, su richieste scritte da persone.")


if __name__ == "__main__":
    main(*sys.argv[1:])

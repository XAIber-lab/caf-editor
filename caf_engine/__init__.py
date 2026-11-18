"""Motore CAF: un solo Control, un solo Avoid, un solo Fix.

Lo usano sia la GUI (`cafstudio`, branch GUI) sia l'ablation sul corpus
(`ablation_caf.py`): le regole, le clausole e la mappa famiglia-correzione vivono qui e
in nessun altro posto, cosi' quello che l'ablation misura e' quello che la GUI applica.

API minima:

    from caf_engine import control, avoid, fix, rules

    out = control.build(request, targets=..., elements=..., rules=...)
    #  -> {"prompt": str, "clauses": [{"rule": "SPC-003", "text": "..."}], ...}
    warnings = avoid.lint(request)
    #  -> [{"rule": "AVA-001", "match": "...", "suggestion": "..."}]
    flags = fix.detect(pixel_signals, vlm_check)
    actions = fix.proposals(flags, request)

La tassonomia delle otto famiglie arriva da `crowd_app/taxonomy.py` quando e'
importabile (vedi `taxonomy.py`). Verifica: `python -m caf_engine.selftest`.
"""

from . import avoid, control, fix, rules, taxonomy  # noqa: F401

__all__ = ["avoid", "control", "fix", "rules", "taxonomy"]

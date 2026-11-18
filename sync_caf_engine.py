"""Porta il motore CAF di `caf_engine/` dentro la GUI, come copia generata.

  python sync_caf_engine.py            # dice cosa cambierebbe
  python sync_caf_engine.py --write    # scrive in gui_worktree/cafstudio/

Il branch `GUI` e' orfano: non condivide la storia con `main`, quindi non puo' importare
`caf_engine/` da qui. La fonte di verita' resta `caf_engine/` su main; la GUI ne riceve
una copia con l'intestazione che dice di non modificarla, e i suoi vecchi moduli
`cafstudio/caf/*.py` diventano shim che reimportano dalla copia. Cosi' il codice della
GUI non cambia una riga e il motore e' uno solo.

Dopo lo `--write`: dal worktree, `python -m unittest discover -s tests -t .`
(i test girano in modalita' mock, nessuna rete e nessuna spesa).
"""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "caf_engine")
GUI = os.path.join(ROOT, "gui_worktree", "cafstudio")
DST = os.path.join(GUI, "caf_engine")
SHIM_DIR = os.path.join(GUI, "caf")
MODULES = ["rules", "control", "avoid", "fix", "taxonomy"]

BANNER = "\n".join([
    "# COPIA GENERATA da caf_engine/ sul branch main: non modificarla qui.",
    "# Si rigenera con `python sync_caf_engine.py --write` dalla repo di lavoro.",
    "# La fonte di verita' del motore CAF, e dei suoi test, sta su main.",
    "", ""])

SHIM = ('"""Shim: il motore CAF vive in `cafstudio/caf_engine/`, copia generata da\n'
        '`caf_engine/` sul branch main. Questo file esiste perche\' il resto della GUI\n'
        'importa `cafstudio.caf.{mod}` da prima che il motore fosse unico.\n'
        '"""\n'
        'from ..caf_engine.{mod} import *  # noqa: F401,F403\n')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    if not os.path.isdir(GUI):
        return int(bool(print("manca gui_worktree/cafstudio: "
                              "git worktree add gui_worktree GUI")))
    planned = []
    for mod in MODULES:
        planned.append((os.path.join(SRC, mod + ".py"),
                        os.path.join(DST, mod + ".py"), "copia"))
        planned.append((None, os.path.join(SHIM_DIR, mod + ".py"), "shim"))
    planned.append((os.path.join(SRC, "selftest.py"),
                    os.path.join(DST, "selftest.py"), "copia"))

    for src, dst, kind in planned:
        print(f"  {kind:6} {os.path.relpath(dst, ROOT)}")
    if not a.write:
        print("\ndry run: niente scritto (usa --write)")
        return 0

    os.makedirs(DST, exist_ok=True)
    with open(os.path.join(DST, "__init__.py"), "w", encoding="utf-8") as fh:
        fh.write(BANNER + "\nfrom . import avoid, control, fix, rules, taxonomy  "
                           "# noqa: F401\n")
    for src, dst, kind in planned:
        if kind == "copia":
            text = open(src, encoding="utf-8").read()
            # l'intestazione va dopo il docstring originale, che resta leggibile
            with open(dst, "w", encoding="utf-8") as fh:
                fh.write(BANNER + "\n" + text)
        else:
            mod = os.path.splitext(os.path.basename(dst))[0]
            with open(dst, "w", encoding="utf-8") as fh:
                fh.write(SHIM.format(mod=mod))
    print(f"\nscritto in {os.path.relpath(DST, ROOT)} e shim in "
          f"{os.path.relpath(SHIM_DIR, ROOT)}")
    print("ora, dal worktree: python -m unittest discover -s tests -t .")
    return 0


if __name__ == "__main__":
    sys.exit(main())

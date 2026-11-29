"""Shim: il motore CAF vive in `cafstudio/caf_engine/`, copia generata da
`caf_engine/` sul branch main. Questo file esiste perche' il resto della GUI
importa `cafstudio.caf.taxonomy` da prima che il motore fosse unico.
"""
from ..caf_engine.taxonomy import *  # noqa: F401,F403

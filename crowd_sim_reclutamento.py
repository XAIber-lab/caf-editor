#!/usr/bin/env python3
"""Sotto-reclutamento: quante coppie arrivano a k giudizi se gli utenti sono
meno di 60? Confronta il pool fisso a 144 (`POOL_STAGE = None`) con il pool a
scaglioni della crowd app (`POOL_STAGE = 48`: 48 -> 96 -> 144, cioè 2, 4, 6
coppie per cella), usando l'assegnazione vera (`assign_block`, `open_pool`)
su DB usa-e-getta. Ogni utente simulato finisce il blocco base. Non tocca
`crowd_app/data/crowd_v2.db`.

Uso (dalla root del repo):   python crowd_sim_reclutamento.py
"""
import os
import sqlite3
import sys
import tempfile

os.environ.setdefault("CROWD_ADMIN_KEY", "sim")
from crowd_app import config                                    # noqa: E402

config.DB_PATH = os.path.join(tempfile.mkdtemp(), "init.db")
from crowd_app import app as A                                  # noqa: E402

K = config.TARGET_JUDGMENTS
Q = config.PAIRS_PER_RATER
FULL = config.POOL_SIZE                       # 144
STAGE = config.POOL_STAGE                     # 48 coppie, 2 per cella
STOPS = (20, 30, 40, 50, 60)


def run(stage):
    config.POOL_STAGE = stage
    config.DB_PATH = os.path.join(tempfile.mkdtemp(), "sim.db")
    A.init_db()
    db = sqlite3.connect(config.DB_PATH)
    db.row_factory = sqlite3.Row
    out = {}
    for i in range(max(STOPS)):
        A.assign_block(db, f"u{i}", 0, Q, with_check=True)
        db.execute("INSERT INTO responses (token, pair_id, seq) SELECT token, "
                   "pair_id, seq FROM assignments WHERE token=?", (f"u{i}",))
        if i + 1 in STOPS:
            cov = A._coverage(db, "responses")
            out[i + 1] = sum(c for n, c in cov.items() if n >= K)
    db.close()
    config.POOL_STAGE = STAGE
    return out


def main():
    per_stage = STAGE * K // Q                 # utenti che riempiono uno scaglione
    fixed = run(None)
    staged = run(STAGE)
    print(f"coppie con >= {K} giudizi (pool {FULL}; scaglioni da {STAGE}, "
          f"uno ogni {per_stage} utenti)")
    print("| utenti | pool fisso | pool a scaglioni |")
    print("|---|---|---|")
    for s in STOPS:
        print(f"| {s} | {fixed[s]} | {staged[s]} |")


if __name__ == "__main__":
    sys.exit(main())

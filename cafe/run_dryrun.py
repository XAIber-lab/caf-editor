"""Avvia l'app in mock, senza nessuna chiamata API: provare e guardare non costa.

    python run_dryrun.py                        # dry run: http://127.0.0.1:5050/?k=dryrun
    python run_dryrun.py <cartella> [porta]     # apre i progetti che ci sono gia'

Senza argomenti e' il dry run dello studio: i progetti finiscono in `data_dryrun/` e il
cancello `STUDY_KEY` e' acceso, cosi' si prova anche quello. Con una cartella di dati
apre quei progetti in sola lettura di fatto (mock: generare non chiama l'API e non
costa) e lascia la lista visibile, per guardare una sessione gia' fatta, per esempio
`analisi/workflow_figura/data`. Per le sessioni vere si usa `run.py`.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VISTA = len(sys.argv) > 1

os.environ["MOCK"] = "1"
os.environ["MOCK_DELAY"] = "0.2"
os.environ["CHECK_IN_BASELINE"] = "1"
os.environ["SECRET_KEY"] = "dryrun-secret"
os.environ["DATA_DIR"] = sys.argv[1] if VISTA else str(ROOT / "data_dryrun")
# Nel dry run il cancello serve, perche' e' una delle cose da provare. In vista si
# guarda una sessione in locale, quindi la lista dei progetti resta visibile.
os.environ["STUDY_KEY"] = "" if VISTA else "dryrun"

from cafstudio import create_app  # noqa: E402

if __name__ == "__main__":
    porta = int(sys.argv[2]) if len(sys.argv) > 2 else 5050
    coda = "" if VISTA else "/?k=dryrun"
    print(f"mock, nessuna spesa: http://127.0.0.1:{porta}{coda}")
    print(f"dati: {os.environ['DATA_DIR']}")
    if not VISTA:
        print("progetti di prova: python prepara_studio.py "
              f"--base-url http://127.0.0.1:{porta}")
    create_app().run(port=porta, use_reloader=False)

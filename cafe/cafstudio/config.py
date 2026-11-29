"""Configuration, read from environment variables (and an optional .env file).

MOCK=1 runs the whole application without any API call: image edits and VLM
answers are simulated locally. It is the default when OPENAI_API_KEY is missing.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
MOCK = os.environ.get("MOCK", "1" if not OPENAI_API_KEY else "0") == "1"

# Image editing (same defaults as the 42k experiment: bulk_zero_three_safe.py)
IMAGE_MODEL = os.environ.get("IMAGE_MODEL", "gpt-image-1.5")
IMAGE_TOOL_MODEL = os.environ.get("IMAGE_TOOL_MODEL", "gpt-4.1-mini")
IMAGE_QUALITY = os.environ.get("IMAGE_QUALITY", "medium")

# Vision-language model for semantic parsing and edit checks. Any
# OpenAI-compatible endpoint works (e.g. the lab vLLM box with Qwen3-VL).
VLM_BASE_URL = os.environ.get("VLM_BASE_URL", "") or None
VLM_API_KEY = os.environ.get("VLM_API_KEY", "") or OPENAI_API_KEY or "none"
VLM_MODEL = os.environ.get("VLM_MODEL", "gpt-4.1-mini")

DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
MAX_VARIANTS = int(os.environ.get("MAX_VARIANTS", "3"))
MOCK_DELAY = float(os.environ.get("MOCK_DELAY", "0.4"))   # seconds, to feel the wait

# Study sessions run on a link sent to the participant, so the app can be closed to
# everyone without the key and the paid generations of one project can be capped.
# STUDY_KEY empty = open, which is the right setting on a laptop and the wrong one
# on any address a stranger can reach.
STUDY_KEY = os.environ.get("STUDY_KEY", "")
MAX_IMAGES_PER_PROJECT = int(os.environ.get("MAX_IMAGES_PER_PROJECT", "60"))

# The element list is parsed once when the project is created. With this on, it is
# parsed again on every accepted version, so a removed or recoloured element shows
# in the left panel too. One VLM call per accept (VLM_MODEL, a few tenths of a cent).
# 'auto' = on with a real key, off in mock, where the parse is simulated and would
# overwrite the elements of a session prepared in advance.
ELEMENTS_RESYNC = os.environ.get("ELEMENTS_RESYNC", "auto").strip().lower()
# Only for a demo in mock: makes the simulated parse answer differently per image.
MOCK_PARSE_DRIFT = os.environ.get("MOCK_PARSE_DRIFT", "0") == "1"


def elements_resync():
    if ELEMENTS_RESYNC in ("1", "true", "on", "yes"):
        return True
    if ELEMENTS_RESYNC in ("0", "false", "off", "no"):
        return False
    return not MOCK

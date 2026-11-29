"""Projects on disk: one folder per project with state.json, images and an
append-only event log (events.jsonl) used for the user study analysis.

Versions form a tree: every generated image is a version with a parent. The
`timeline` is the sequence of versions the designer accepted (or reverted to);
`current` is its last element.
"""
import json
import threading
import time
import uuid
from pathlib import Path

from . import config

_LOCK = threading.RLock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def new_id(prefix):
    return f"{prefix}{uuid.uuid4().hex[:8]}"


def project_dir(pid):
    return Path(config.DATA_DIR) / "projects" / pid


def image_path(pid, vid):
    return project_dir(pid) / "images" / f"{vid}.png"


def load(pid):
    path = project_dir(pid) / "state.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save(state):
    with _LOCK:
        d = project_dir(state["id"])
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / "state.json.tmp"
        tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(d / "state.json")


def log(pid, etype, **data):
    with _LOCK:
        d = project_dir(pid)
        d.mkdir(parents=True, exist_ok=True)
        rec = {"t": time.time(), "ts": now(), "type": etype, **data}
        with open(d / "events.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def list_projects():
    root = Path(config.DATA_DIR) / "projects"
    if not root.exists():
        return []
    out = []
    for d in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        st = load(d.name)
        if st:
            out.append({k: st.get(k) for k in ("id", "name", "condition", "created",
                                               "participant", "approved")})
    return out


def create(name, condition, participant, png_bytes, size):
    pid = new_id("p")
    vid = new_id("v")
    state = {"id": pid, "name": name or "Untitled mockup", "condition": condition,
             "participant": participant, "created": now(), "canvas": list(size),
             "elements": [], "versions": {}, "timeline": [vid], "current": vid,
             "feedback": [], "approved": False}
    state["versions"][vid] = {"vid": vid, "parent": None, "kind": "upload",
                              "created": now(), "request": None, "prompt": None,
                              "clauses": [], "checks": None, "proposals": []}
    save_image(pid, vid, png_bytes)
    save(state)
    log(pid, "project_created", condition=condition, participant=participant,
        name=state["name"], vid=vid)
    return state


def save_image(pid, vid, png_bytes):
    p = image_path(pid, vid)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(png_bytes)


def add_version(state, parent, kind, png_bytes, **fields):
    vid = new_id("v")
    save_image(state["id"], vid, png_bytes)
    state["versions"][vid] = {"vid": vid, "parent": parent, "kind": kind, "created": now(),
                              "checks": None, "proposals": [], **fields}
    return vid


def descendants(state, vid):
    """Pending variants of `vid`: its children and their fixes, not yet accepted."""
    out, frontier = [], [vid]
    while frontier:
        cur = frontier.pop()
        for v in state["versions"].values():
            if v["parent"] == cur and v["vid"] not in state["timeline"]:
                out.append(v)
                frontier.append(v["vid"])
    return out

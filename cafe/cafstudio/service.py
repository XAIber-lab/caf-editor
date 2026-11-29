"""Application logic between the HTTP routes and the CAF engine.

Two study conditions share the same code: 'caf' (Control enrichment, Avoid lint,
Fix proposals visible) and 'baseline' (the raw request goes to the image model;
checks still run silently when CHECK_IN_BASELINE=1, so both conditions are
measured with the same instrument).
"""
import io
import os

from PIL import Image

from . import config, store
from .caf import avoid, control, fix
from .caf.taxonomy import CODES
from .engine import images, vlm

CHECK_IN_BASELINE = os.environ.get("CHECK_IN_BASELINE", "1") == "1"


def _bill(state, n):
    """Count the generations that cost money and stop at the cap of the project.

    Counted before the call, so a crash or a retry storm cannot run past the cap.
    Mock mode bills nothing.
    """
    if config.MOCK:
        return
    done = int(state.get("paid_images", 0))
    if done + n > config.MAX_IMAGES_PER_PROJECT:
        raise UserError(
            f"this project has used its {config.MAX_IMAGES_PER_PROJECT} generations "
            f"({done} so far). Tell the person running the study.")
    state["paid_images"] = done + n
    store.save(state)
CONDITIONS = ("caf", "baseline")


class UserError(ValueError):
    pass


def _to_png(raw):
    try:
        im = Image.open(io.BytesIO(raw))
        im.load()
    except Exception as exc:                       # noqa: BLE001
        raise UserError("the file is not a readable image") from exc
    im = im.convert("RGBA")
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue(), im.size


def create_project(raw, name, condition, participant=""):
    if condition not in CONDITIONS:
        raise UserError(f"condition must be one of {CONDITIONS}")
    png, size = _to_png(raw)
    state = store.create(name, condition, participant, png, size)
    vid = state["current"]
    try:
        parsed = vlm.parse(store.image_path(state["id"], vid))
    except Exception as exc:                       # noqa: BLE001
        parsed = {"chart_type": "unknown", "has_legend": True, "elements": [], "texts": [],
                  "error": str(exc)}
    state.update({"elements": parsed["elements"], "chart_type": parsed.get("chart_type"),
                  "has_legend": parsed.get("has_legend", True),
                  "texts": parsed.get("texts", [])})
    store.save(state)
    store.log(state["id"], "parsed", n_elements=len(parsed["elements"]),
              error=parsed.get("error"))
    return state


def get(pid):
    st = store.load(pid)
    if not st:
        raise UserError("unknown project")
    return st


def _base_of(state, vid):
    """Nearest ancestor that is on the accepted timeline (the edit's BEFORE)."""
    v = state["versions"][vid]
    while v["parent"] and v["vid"] not in state["timeline"]:
        v = state["versions"][v["parent"]]
    return v["vid"]


def lint(state, request):
    if state["condition"] != "caf":
        return []
    w = avoid.lint(request, state.get("has_legend", True))
    store.log(state["id"], "lint", request=request, warnings=[x["rule"] for x in w])
    return w


def preview(state, request, targets, rules, has_mask):
    if state["condition"] != "caf":
        return {"base": request, "prompt": request, "clauses": []}
    return control.build(request, targets, state.get("elements"), rules, has_mask)


def _run_checks(state, vid, request, mask_png):
    pid = state["id"]
    base = _base_of(state, vid)
    bpath, apath = store.image_path(pid, base), store.image_path(pid, vid)
    px = fix.pixel_signals(bpath, apath, mask_png)
    try:
        vc = vlm.check(bpath, apath, request)
    except Exception as exc:                       # noqa: BLE001
        vc = {"families": {}, "accuracy": None, "error": str(exc)}
    flags = fix.detect(px, vc)
    lost = fix.lost_texts(vc.get("texts_before"), vc.get("texts_after"))
    v = state["versions"][vid]
    v["checks"] = {"pixel": px, "flags": flags, "accuracy": fix.accuracy_estimate(flags, vc),
                   "lost_text": lost, "error": vc.get("error")}
    v["proposals"] = fix.proposals(flags, request, lost)
    store.log(pid, "checked", vid=vid, base=base, accuracy=v["checks"]["accuracy"],
              flags=[c for c in CODES if flags[c]["flag"]],
              changed_fraction=px["changed_fraction"], visible=state["condition"] == "caf")


def generate(state, request, targets=None, rules=None, n=1, mask_png=None, mode="basic"):
    request = (request or "").strip()
    if not request:
        raise UserError("write a request first")
    pid, parent = state["id"], state["current"]
    if state["condition"] == "caf":
        built = control.build(request, targets, state.get("elements"), rules, bool(mask_png))
        warnings = avoid.lint(request, state.get("has_legend", True))
    else:
        built, warnings = {"base": request, "prompt": request, "clauses": []}, []
    src = store.image_path(pid, parent).read_bytes()
    store.log(pid, "generate", parent=parent, request=request, prompt=built["prompt"],
              rules=[c["rule"] for c in built["clauses"]], targets=targets or [], n=n,
              mask=bool(mask_png), mode=mode, lint=[w["rule"] for w in warnings])
    _bill(state, n)
    outs = images.edit(src, built["prompt"], n=n, mask_png=mask_png)
    vids = []
    for png in outs:
        vid = store.add_version(state, parent, "edit", png, request=request,
                                prompt=built["prompt"], clauses=built["clauses"],
                                targets=targets or [], mask=bool(mask_png))
        if mask_png:
            store.image_path(pid, f"{vid}_mask").write_bytes(mask_png)
        vids.append(vid)
    if state["condition"] == "caf" or CHECK_IN_BASELINE:
        for vid in vids:
            _run_checks(state, vid, request, mask_png)
        _rank_similarity(state, vids)
    store.save(state)
    store.log(pid, "generated", parent=parent, vids=vids)
    return vids


def _rank_similarity(state, vids):
    """VVC-002: the variant that changed least outside the target is marked."""
    scored = []
    for vid in vids:
        px = (state["versions"][vid].get("checks") or {}).get("pixel") or {}
        scored.append((px.get("changed_outside", px.get("changed_fraction", 1.0)), vid))
    if len(scored) > 1:
        best = min(scored)[1]
        for _, vid in scored:
            state["versions"][vid]["closest"] = vid == best


def apply_fix(state, vid, proposal_id):
    pid = state["id"]
    v = state["versions"].get(vid)
    if not v:
        raise UserError("unknown variant")
    prop = next((p for p in v.get("proposals", []) if p["id"] == proposal_id), None)
    if not prop:
        raise UserError("unknown fix")
    request = v.get("request") or ""
    store.log(pid, "fix", vid=vid, proposal=proposal_id, rule=prop["rule"],
              family=prop["family"], kind=prop["kind"])
    if prop["kind"] == "local":
        png = fix.normalize_canvas(store.image_path(pid, vid), state["canvas"])
        if png is None:
            raise UserError("the canvas already has the original size")
    else:
        _bill(state, 1)
        png = images.edit(store.image_path(pid, vid).read_bytes(), prop["prompt"], n=1)[0]
    mask_path = store.image_path(pid, f"{vid}_mask")
    mask_png = mask_path.read_bytes() if mask_path.exists() else None
    new = store.add_version(state, vid, "fix", png, request=request, prompt=prop["prompt"],
                            clauses=[], fix={"rule": prop["rule"], "family": prop["family"],
                                             "label": prop["label"]},
                            targets=v.get("targets", []), mask=bool(mask_png))
    if mask_png:
        store.image_path(pid, f"{new}_mask").write_bytes(mask_png)
    _run_checks(state, new, request, mask_png)
    store.save(state)
    return new


def accept(state, vid):
    if vid not in state["versions"]:
        raise UserError("unknown variant")
    state["timeline"].append(vid)
    state["current"] = vid
    store.save(state)
    v = state["versions"][vid]
    store.log(state["id"], "accept", vid=vid, kind=v["kind"],
              accuracy=(v.get("checks") or {}).get("accuracy"))
    resync_elements(state)


def revert(state, vid):
    if vid not in state["timeline"]:
        raise UserError("you can only revert to an accepted version")
    state["timeline"].append(vid)
    state["current"] = vid
    store.save(state)
    store.log(state["id"], "revert", vid=vid)
    resync_elements(state)


# ------------------------------------------------------- elements, kept in step ---
def _norm(text):
    return " ".join((text or "").lower().split())


def _next_ids(elements, n):
    used = set()
    for e in elements:
        eid = str(e.get("id") or "")
        if eid[:1] == "E" and eid[1:].isdigit():
            used.add(int(eid[1:]))
    start = max(used) + 1 if used else 1
    return [f"E{start + i}" for i in range(n)]


def _differs(old, new):
    if _norm(old.get("label")) != _norm(new.get("label")):
        return True
    a, b = old.get("attributes") or {}, new.get("attributes") or {}
    return any(_norm(str(a.get(k, ""))) != _norm(str(b.get(k, "")))
               for k in ("color", "text", "value"))


def reconcile_elements(old, new):
    """Carry the ids already on screen onto a fresh parse of the mockup.

    Matching order: same type and label, then same type and position, then first
    free element of the same type. What the new parse does not claim is gone from
    the mockup; what it adds gets a fresh id. Returns (elements, sync).
    """
    free = [dict(e) for e in old]
    taken = [False] * len(free)
    out, added_slots, changed = [], [], []

    def take(pred):
        for i, o in enumerate(free):
            if not taken[i] and pred(o):
                taken[i] = True
                return o
        return None

    for e in new:
        t, lbl, pos = e.get("type"), _norm(e.get("label")), _norm(e.get("position"))
        match = None
        if lbl:
            match = take(lambda o: o.get("type") == t and _norm(o.get("label")) == lbl)
        if match is None and pos:
            match = take(lambda o: o.get("type") == t and _norm(o.get("position")) == pos)
        if match is None:
            match = take(lambda o: o.get("type") == t)
        item = dict(e)
        if match is None:
            added_slots.append(len(out))
            item["id"] = None
        else:
            item["id"] = match.get("id")
            if _differs(match, e):
                changed.append(item["id"])
        out.append(item)

    for slot, eid in zip(added_slots, _next_ids(old, len(added_slots))):
        out[slot]["id"] = eid
    kept = {e["id"] for e in out}
    removed = [{"id": o.get("id"), "label": o.get("label") or o.get("type")}
               for o in old if o.get("id") not in kept]
    sync = {"added": [out[i]["id"] for i in added_slots], "removed": removed,
            "changed": changed, "at": store.now()}
    return out, sync


def resync_elements(state):
    """Parse the accepted mockup again so the left panel follows the canvas.

    Off in mock, where the parse is simulated: see config.elements_resync.
    A failed parse leaves the previous elements in place.
    """
    if not config.elements_resync():
        return None
    pid = state["id"]
    try:
        parsed = vlm.parse(store.image_path(pid, state["current"]))
    except Exception as exc:                       # noqa: BLE001
        store.log(pid, "elements_resync", vid=state["current"], error=str(exc))
        return None
    elements, sync = reconcile_elements(state.get("elements") or [], parsed["elements"])
    state["elements"] = elements
    state["chart_type"] = parsed.get("chart_type") or state.get("chart_type")
    state["has_legend"] = parsed.get("has_legend", state.get("has_legend", True))
    state["texts"] = parsed.get("texts") or state.get("texts", [])
    state["elements_sync"] = sync
    store.save(state)
    store.log(pid, "elements_resync", vid=state["current"], n_elements=len(elements),
              added=sync["added"], removed=[r["id"] for r in sync["removed"]],
              changed=sync["changed"])
    return sync


def add_feedback(state, author, kind, comment, box):
    fid = store.new_id("f")
    item = {"id": fid, "author": author, "kind": kind, "comment": (comment or "").strip(),
            "box": box, "vid": state["current"], "status": "open", "created": store.now()}
    state["feedback"].append(item)
    store.save(state)
    store.log(state["id"], "feedback", fid=fid, author=author, kind=kind, box=box)
    return item


def set_feedback_status(state, fid, status):
    for f in state["feedback"]:
        if f["id"] == fid:
            f["status"] = status
            store.save(state)
            store.log(state["id"], "feedback_status", fid=fid, status=status)
            return f
    raise UserError("unknown feedback")


def approve(state, who):
    state["approved"] = True
    state["approved_vid"] = state["current"]
    store.save(state)
    store.log(state["id"], "approve", vid=state["current"], who=who)


def public_state(state):
    """What the browser needs (no prompts hidden from baseline participants)."""
    s = {k: state[k] for k in ("id", "name", "condition", "canvas", "timeline", "current",
                               "feedback", "approved", "participant")}
    s["chart_type"] = state.get("chart_type")
    s["elements"] = state.get("elements", [])
    s["elements_sync"] = state.get("elements_sync")
    show = state["condition"] == "caf"
    vers = {}
    for vid, v in state["versions"].items():
        d = {k: v.get(k) for k in ("vid", "parent", "kind", "created", "request", "targets",
                                   "mask", "fix", "closest")}
        if show:
            d.update({k: v.get(k) for k in ("prompt", "clauses", "checks", "proposals")})
        vers[vid] = d
    s["versions"] = vers
    order = {vid: i for i, vid in enumerate(state["versions"])}   # insertion order
    s["variants"] = sorted((v["vid"] for v in store.descendants(state, state["current"])),
                           key=order.get)
    return s

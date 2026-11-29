# COPIA GENERATA da caf_engine/ sul branch main: non modificarla qui.
# Si rigenera con `python sync_caf_engine.py --write` dalla repo di lavoro.
# La fonte di verita' del motore CAF, e dei suoi test, sta su main.


"""FIX: detect what went wrong in an edit and propose one correction at a time.

Detection combines model-free signals (pixel difference, canvas size) with the
VLM check on the eight error families. The mapping family -> fix is
deterministic: for a detected family the interface always proposes the same
fix(es), applied one at a time (one fix = one new variant), as in the
per-mitigation ablation.
"""
import io

import numpy as np
from PIL import Image

from .taxonomy import CODES, LABEL

NOOP_THRESHOLD = 0.002      # share of changed pixels below which nothing happened
REDRAW_THRESHOLD = 0.60     # share above which the whole chart was redrawn
PIXEL_DELTA = 24            # per-channel difference that counts as a change


def _arr(img, size=None):
    im = img if isinstance(img, Image.Image) else Image.open(img)
    im = im.convert("RGB")
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im, dtype=np.int16)


def mask_region(mask_png, size):
    """Boolean array, True where the designer allowed the edit (transparent pixels)."""
    if not mask_png:
        return None
    m = Image.open(io.BytesIO(mask_png)).convert("RGBA").resize(size, Image.NEAREST)
    return np.asarray(m)[:, :, 3] < 128


def pixel_signals(before_path, after_path, mask_png=None):
    before = Image.open(before_path)
    after = Image.open(after_path)
    size = before.size
    a, b = _arr(before), _arr(after, size)
    changed = (np.abs(a - b).max(axis=2) > PIXEL_DELTA)
    region = mask_region(mask_png, size)
    out = {"changed_fraction": float(changed.mean()),
           "size_before": list(size), "size_after": list(after.size),
           "size_mismatch": after.size != size}
    if region is not None and region.any() and (~region).any():
        out["changed_inside"] = float(changed[region].mean())
        out["changed_outside"] = float(changed[~region].mean())
    return out


# family -> proposals (rule, label, kind, prompt template). kind 'local' runs
# without the image model; 'prompt' is a follow-up edit on the variant.
FIX_MAP = {
    "NOACT": [("RAC-001", "Re-issue the request with stronger control", "prompt",
               "The requested change was NOT applied. Apply exactly this change and nothing "
               "else: {request}")],
    "OVERGEN": [("RAC-001", "Remove the extra elements", "prompt",
                 "Too many elements were added. Keep exactly the quantity requested in: "
                 "'{request}'. Remove every additional element and keep everything else "
                 "unchanged.")],
    "UNREQ": [("VVC-002", "Revert unrequested content", "prompt",
               "Remove every element, text or detail that was not requested. The only "
               "allowed change with respect to the original chart is: {request}")],
    "COLOR": [("RAC-001", "Restore the colors", "prompt",
               "Restore the original colors of every element that was not a target of the "
               "request '{request}'. Targets keep the requested color; categories must "
               "stay clearly distinguishable.")],
    "LAYOUT": [("VVC-001", "Normalize the canvas to the original size", "local", ""),
               ("RAC-001", "Restore the original layout", "prompt",
                "Restore the original layout: same canvas size, positions, sizes, axes, "
                "gridlines and frame as before the edit. Keep only this change: {request}")],
    "LGND": [("RAC-001", "Update the legend", "prompt",
              "Update the legend so that it matches the marks of the chart exactly (one entry "
              "per category, same colors and names). Change nothing else.")],
    "TEXT": [("TCV-001", "Restore the damaged text", "prompt",
              "Restore these texts exactly as in the original chart, same font and position: "
              "{lost_text}. Change nothing else.")],
    "QUALITY": [("TCV-002", "Regenerate at higher quality", "prompt",
                 "Re-render this chart identically at the highest quality: crisp edges, sharp "
                 "text, no blur, noise or compression artifacts. Change nothing else.")],
}


def detect(pixel, vlm_check):
    """Merge model-free signals and the VLM answer into family flags."""
    flags = {c: {"flag": False, "source": None, "evidence": ""} for c in CODES}
    for c in CODES:
        v = (vlm_check or {}).get("families", {}).get(c)
        if v and v.get("flag"):
            flags[c] = {"flag": True, "source": "vlm", "evidence": v.get("evidence", "")}
    frac = pixel.get("changed_inside", pixel["changed_fraction"])
    if frac < NOOP_THRESHOLD:
        flags["NOACT"] = {"flag": True, "source": "pixel",
                          "evidence": f"only {frac:.2%} of the pixels changed"}
    if pixel["size_mismatch"]:
        flags["LAYOUT"] = {"flag": True, "source": "pixel",
                           "evidence": f"canvas {pixel['size_after']} instead of "
                                       f"{pixel['size_before']}"}
    if pixel["changed_fraction"] > REDRAW_THRESHOLD and not flags["LAYOUT"]["flag"]:
        flags["LAYOUT"] = {"flag": True, "source": "pixel",
                           "evidence": f"{pixel['changed_fraction']:.0%} of the chart redrawn"}
    return flags


def proposals(flags, request, lost_text=None):
    out = []
    for c in CODES:
        if not flags[c]["flag"]:
            continue
        for i, (rule, label, kind, tpl) in enumerate(FIX_MAP[c]):
            if kind == "local" and not (c == "LAYOUT" and "canvas" in flags[c]["evidence"]):
                continue
            text = tpl.format(request=request or "",
                              lost_text="; ".join(f"'{t}'" for t in (lost_text or []))
                              or "the original labels")
            out.append({"id": f"{c}:{i}", "family": c, "family_label": LABEL[c],
                        "rule": rule, "label": label, "kind": kind, "prompt": text})
    return out


def normalize_canvas(after_path, size):
    """VVC-001, local: bring the edited image back to the original canvas size."""
    im = Image.open(after_path).convert("RGBA")
    if list(im.size) == list(size):
        return None
    im = im.resize(tuple(size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def lost_texts(text_before, text_after):
    """TCV-001: strings present before and missing after (case-insensitive)."""
    after = {t.strip().lower() for t in text_after or []}
    return [t for t in text_before or [] if t.strip() and t.strip().lower() not in after]


def accuracy_estimate(flags, vlm_check):
    """1-4 score: the VLM grade if present, capped by the detected families."""
    grade = (vlm_check or {}).get("accuracy")
    n = sum(1 for c in CODES if flags[c]["flag"])
    if flags["NOACT"]["flag"]:
        return 1
    if grade is None:
        grade = 4 if n == 0 else 3 if n == 1 else 2
    return int(max(1, min(4, grade)))

# COPIA GENERATA da caf_engine/ sul branch main: non modificarla qui.
# Si rigenera con `python sync_caf_engine.py --write` dalla repo di lavoro.
# La fonte di verita' del motore CAF, e dei suoi test, sta su main.


"""CONTROL: turn the designer's request into a bounded task prompt.

Deterministic and transparent: every clause added to the request is returned
with the rule that produced it, so the interface can show the diff and the
designer can switch rules off (thesis US-D5).
"""
import re

from .rules import ALL, DEFAULT_CONTROL

# CNA-001: color names -> HEX (Material palette, mid tones). Deterministic.
COLOR_HEX = {
    "red": "#E53935", "dark red": "#B71C1C", "light red": "#EF9A9A",
    "orange": "#FB8C00", "yellow": "#FDD835", "gold": "#FFC107",
    "green": "#43A047", "dark green": "#1B5E20", "light green": "#A5D6A7",
    "teal": "#00897B", "cyan": "#00ACC1", "blue": "#1E88E5", "dark blue": "#0D47A1",
    "light blue": "#90CAF9", "navy": "#1A237E", "purple": "#8E24AA", "violet": "#7E57C2",
    "pink": "#D81B60", "magenta": "#C2185B", "brown": "#6D4C41", "grey": "#757575",
    "gray": "#757575", "light grey": "#BDBDBD", "light gray": "#BDBDBD",
    "dark grey": "#424242", "dark gray": "#424242", "black": "#000000", "white": "#FFFFFF",
}
_HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")


def find_colors(text):
    """Color names in the request (longest match first), excluding explicit HEX."""
    found, low = [], text.lower()
    for name in sorted(COLOR_HEX, key=len, reverse=True):
        for m in re.finditer(rf"\b{re.escape(name)}\b", low):
            if not any(m.start() < e and m.end() > s for s, e, _ in found):
                found.append((m.start(), m.end(), name))
    return [n for _, _, n in sorted(found)]


def describe_targets(targets, elements):
    by_id = {e.get("id"): e for e in elements or []}
    names, specs = [], []
    for t in targets or []:
        e = by_id.get(t)
        if not e:
            continue
        label = e.get("label") or e.get("type", "element")
        names.append(f"{label} ({t})")
        attrs = e.get("attributes") or {}
        attr_s = ", ".join(f"{k}={v}" for k, v in attrs.items() if v not in (None, ""))
        specs.append(f"{t}: {e.get('type', 'element')} at {e.get('position', '?')}"
                     + (f" [{attr_s}]" if attr_s else ""))
    return names, specs


def build(request, targets=None, elements=None, rules=None, has_mask=False):
    """Return {'base', 'prompt', 'clauses': [{'rule','name','text'}]}."""
    request = (request or "").strip()
    rules = DEFAULT_CONTROL if rules is None else rules
    names, specs = describe_targets(targets, elements)
    clauses = []

    def add(rid, text):
        clauses.append({"rule": rid, "name": ALL[rid]["name"], "text": text})

    for rid in [r for r in DEFAULT_CONTROL if r in rules]:
        tpl = ALL[rid]["clause"]
        if rid == "SPC-001":
            if names:
                add(rid, tpl.format(targets="; ".join(names)))
            elif has_mask:
                add(rid, "Apply the change only inside the transparent area of the mask.")
        elif rid == "SPC-002":
            if specs:
                add(rid, tpl.format(target_specs="; ".join(specs)))
        elif rid == "CNA-001":
            colors = [c for c in find_colors(request)]
            if colors and not _HEX_RE.search(request):
                add(rid, tpl.format(colors=", ".join(f"{c} = {COLOR_HEX[c]}" for c in colors)))
        else:
            add(rid, tpl)
    prompt = request
    if clauses:
        prompt = request.rstrip(".") + ".\n\nConstraints:\n" + "\n".join(
            f"- {c['text']}" for c in clauses)
    return {"base": request, "prompt": prompt, "clauses": clauses}

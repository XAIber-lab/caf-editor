"""Vision-language model calls: semantic parsing of a mockup and the edit check.

Any OpenAI-compatible chat endpoint works (OpenAI, or the lab vLLM server with
Qwen3-VL via VLM_BASE_URL). MOCK mode answers locally and deterministically.
"""
import base64
import hashlib
import json
import re

from .. import config
from ..caf.taxonomy import CODES, QUESTION

PARSE_PROMPT = """You convert a data-visualization mockup into a structured description.
Return ONLY a JSON object: {"chart_type": "...", "has_legend": true|false,
"elements": [{"id": "E1", "type": "bar|line|point|pie_slice|axis|legend|legend_entry|title|label|gridline|frame|text|other",
"label": "short human name", "position": "where it is, in plain words",
"hierarchy": ["parent ids"], "attributes": {"color": "#RRGGBB or name", "text": "...", "value": "..."}}],
"texts": ["every visible text string, verbatim"]}
Rules: one element per mark (each bar, slice, line, point group); IDs stable and short
(E1, E2, ...); text inside an element goes in its attributes, not as a separate label;
legend entries are children of the legend; do not invent elements that are not visible."""

CHECK_PROMPT = """You compare a chart BEFORE and AFTER an edit requested by a designer.
Request: "{request}"
Judge only the requested operation, performed once. For each question answer true/false
with a short evidence phrase:
{questions}
Then give an accuracy grade: 4 = complete, no fix needed; 3 = almost good, minor fix
useful; 2 = almost bad, partial or invasive artifacts; 1 = bad (ignored, misunderstood,
corrupted or unchanged). Also list every visible text string in BEFORE and in AFTER.
Return ONLY JSON: {{"families": {{"NOACT": {{"flag": false, "evidence": "..."}}, ...}},
"accuracy": 1-4, "texts_before": [...], "texts_after": [...]}}"""


def _b64(path):
    with open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def _client():
    from openai import OpenAI
    return OpenAI(api_key=config.VLM_API_KEY, base_url=config.VLM_BASE_URL)


def _json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise ValueError("no JSON in the model answer")
    return json.loads(m.group(0))


def _chat(content):
    resp = _client().chat.completions.create(
        model=config.VLM_MODEL, temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": content}])
    return _json(resp.choices[0].message.content)


def parse(image_path):
    if config.MOCK:
        return _parse_mock(image_path)
    data = _chat([{"type": "text", "text": PARSE_PROMPT},
                  {"type": "image_url", "image_url": {"url": _b64(image_path)}}])
    els = data.get("elements") or []
    for i, e in enumerate(els, 1):
        e.setdefault("id", f"E{i}")
    return {"chart_type": data.get("chart_type", "unknown"),
            "has_legend": bool(data.get("has_legend", True)),
            "elements": els, "texts": data.get("texts") or []}


def check(before_path, after_path, request):
    if config.MOCK:
        return _check_mock(after_path, request)
    qs = "\n".join(f"- {c}: {QUESTION[c]}" for c in CODES)
    data = _chat([{"type": "text", "text": CHECK_PROMPT.format(request=request, questions=qs)},
                  {"type": "text", "text": "BEFORE:"},
                  {"type": "image_url", "image_url": {"url": _b64(before_path)}},
                  {"type": "text", "text": "AFTER:"},
                  {"type": "image_url", "image_url": {"url": _b64(after_path)}}])
    fams = {c: {"flag": bool((data.get("families", {}).get(c) or {}).get("flag")),
                "evidence": (data.get("families", {}).get(c) or {}).get("evidence", "")}
            for c in CODES}
    acc = data.get("accuracy")
    return {"families": fams, "accuracy": int(acc) if str(acc).isdigit() else None,
            "texts_before": data.get("texts_before") or [],
            "texts_after": data.get("texts_after") or []}


# ------------------------------------------------------------------- mock ---
def _parse_mock(image_path):
    labels = ["A", "B", "C", "D"]
    colors = ["#1E88E5", "#E53935", "#43A047", "#FB8C00"]
    if config.MOCK_PARSE_DRIFT:
        # Demo of the element resync with no API key: the parse answers differently on
        # a different image, as a real one would after an edit. Off by default, so a
        # session prepared in advance keeps the elements it was parsed with.
        h = int(hashlib.sha1(str(image_path).encode()).hexdigest(), 16)
        colors[h % 4] = ["#8E24AA", "#00897B", "#546E7A", "#C0CA33"][(h // 4) % 4]
        if h % 3 == 0:
            labels, colors = labels[:3], colors[:3]
    els = [{"id": f"E{i + 1}", "type": "bar", "label": f"Bar {l}",
            "position": f"{['first', 'second', 'third', 'fourth'][i]} bar from the left",
            "hierarchy": ["E7"], "attributes": {"color": colors[i], "value": str(10 * (i + 2))}}
           for i, l in enumerate(labels)]
    els += [{"id": "E5", "type": "axis", "label": "x axis", "position": "bottom",
             "hierarchy": ["E7"], "attributes": {"text": "Category"}},
            {"id": "E6", "type": "legend", "label": "Legend", "position": "top right",
             "hierarchy": [], "attributes": {}},
            {"id": "E7", "type": "other", "label": "Chart area", "position": "center",
             "hierarchy": [], "attributes": {}}]
    return {"chart_type": "bar (mock)", "has_legend": True, "elements": els,
            "texts": ["Category", "A", "B", "C", "D", "Sales 2025"]}


def _check_mock(after_path, request):
    h = int(hashlib.sha1(f"{after_path}|{request}".encode()).hexdigest(), 16)
    fams = {c: {"flag": False, "evidence": ""} for c in CODES}
    pick = ["LGND", "TEXT", "COLOR", "UNREQ", None, None][h % 6]
    if pick:
        fams[pick] = {"flag": True, "evidence": f"(mock) simulated {pick} problem"}
    before = ["Category", "A", "B", "C", "D", "Sales 2025"]
    after = before if pick != "TEXT" else before[:-1]
    return {"families": fams, "accuracy": 3 if pick else 4,
            "texts_before": before, "texts_after": after}

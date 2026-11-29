# COPIA GENERATA da caf_engine/ sul branch main: non modificarla qui.
# Si rigenera con `python sync_caf_engine.py --write` dalla repo di lavoro.
# La fonte di verita' del motore CAF, e dei suoi test, sta su main.


"""AVOID: lint the designer's request before generation.

Each warning carries the rule, the matched words and a concrete suggestion.
Vocabulary from the Avoid rules of the CAF framework (thesis Table 4.2) and the
failure modes they were derived from (e.g. 'focus on' read as a zoom, LSE_CIS).
"""
import re

AVA_001 = {  # vague or subjective terms
    "focus on": "say what changes on the target (color, size, label) instead of 'focus on'",
    "highlight": "state the exact change, e.g. 'color bar B #E53935, others unchanged'",
    "improve": "state which attribute changes and to what value",
    "enhance": "state which attribute changes and to what value",
    "better": "state the measurable change you expect",
    "nicer": "state the measurable change you expect",
    "make it pop": "state the exact color or size change",
    "a bit": "give a number or a range",
    "slightly": "give a number or a range",
    "some": "give the exact number",
    "more": "give the exact number or range",
    "fewer": "give the exact number",
    "expand": "state the target size or the number of elements",
    "describe": "image models draw text when asked to 'describe': state the visual change",
    "detail": "state the exact elements to add",
    "adjust": "state the attribute and its new value",
    "fix it": "name the defect and the expected result",
}
AVA_003 = ["minimal", "minimalist", "sketch", "sketchy", "detailed", "elegant", "modern",
           "professional", "fancy", "artistic", "beautiful", "stylish", "clean look"]
CBE_001 = ["like the other one", "like the others", "similar to", "the same as",
           "as before", "like before", "as usual", "that one"]
CBE_002 = ["declutter", "remove clutter", "less text", "fewer labels", "clean up",
           "tidy up", "lighter"]
CBE_003 = ["simplify", "simpler", "simplified", "reduce complexity", "streamline"]
ADD_DEL = re.compile(r"\b(add|insert|remove|delete|drop|erase)\b", re.I)


def _find(text, phrase):
    return re.search(rf"(?<![\w-]){re.escape(phrase)}(?![\w-])", text, re.I)


def lint(request, has_legend=True):
    text = request or ""
    warnings = []

    def warn(rule, match, message, suggestion):
        warnings.append({"rule": rule, "match": match, "message": message,
                         "suggestion": suggestion})

    for phrase, sugg in AVA_001.items():
        m = _find(text, phrase)
        if m:
            warn("AVA-001", m.group(0), f"Vague term '{m.group(0)}'.", sugg)
    for phrase in AVA_003:
        m = _find(text, phrase)
        if m:
            warn("AVA-003", m.group(0), f"Generic aesthetic keyword '{m.group(0)}'.",
                 "describe the concrete attributes (font, stroke, palette) instead")
    for phrase in CBE_001:
        m = _find(text, phrase)
        if m:
            warn("CBE-001", m.group(0), f"Unbounded reference '{m.group(0)}'.",
                 "name the referenced element and the attribute to copy")
    for phrase in CBE_002:
        m = _find(text, phrase)
        if m:
            warn("CBE-002", m.group(0), f"'{m.group(0)}' can make the model drop text.",
                 "say which text stays and which (if any) is removed")
    for phrase in CBE_003:
        m = _find(text, phrase)
        if m:
            warn("CBE-003", m.group(0), f"'{m.group(0)}' invites structural loss.",
                 "list the elements to remove and the ones to keep")
    m = ADD_DEL.search(text)
    if m and has_legend and not re.search(r"\blegend\b", text, re.I):
        warn("AVA-002", m.group(0), "Adding or removing marks implies a legend update that "
             "the model will not infer.",
             "add: 'update the legend accordingly' (or 'keep the legend unchanged')")
    return warnings

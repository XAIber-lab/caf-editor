"""CAF rule catalog (Control, Avoid, Fix).

Rule IDs, families and names follow E. Martino's thesis (2025), Tables 4.1-4.3.
`clause` is the text that Control appends to the designer's request; Avoid
rules are linters (see avoid.py); Fix rules are corrective actions (see fix.py).
`default` = enabled when a project starts in the CAF condition.
"""

CONTROL = [
    {"id": "SPC-001", "family": "SPC", "name": "Element & Component Targeting",
     "description": "Name the target elements explicitly.", "default": True,
     "clause": "Apply the change only to the following target(s): {targets}."},
    {"id": "SPC-002", "family": "SPC", "name": "Dynamic Variable / ID Referencing",
     "description": "Refer to targets through the stable IDs of the semantic parse.",
     "default": True,
     "clause": "Target reference (element IDs from the chart description): {target_specs}."},
    {"id": "SPC-003", "family": "SPC", "name": "Boundary Definition",
     "description": "State what must stay untouched.", "default": True,
     "clause": "Everything outside the target(s) must remain exactly as in the input image: "
               "all other marks, colors, text, axes, gridlines, legend, layout and canvas size."},
    {"id": "SPC-004", "family": "SPC", "name": "Quantitative Specification",
     "description": "Bind quantities to explicit numbers or ranges.", "default": True,
     "clause": "Use exactly the quantities stated in the request; do not add or remove any "
               "other element."},
    {"id": "CNA-001", "family": "CNA", "name": "Attribute Precision",
     "description": "Turn color names into exact HEX values.", "default": True,
     "clause": "Use these exact colors: {colors}."},
    {"id": "CNA-002", "family": "CNA", "name": "Style / Visual Adherence",
     "description": "New elements follow the existing visual style.", "default": True,
     "clause": "Any new element must match the existing style: same font, stroke width, "
               "marker shape and palette."},
    {"id": "CAP-001", "family": "CAP", "name": "Explicit Action Limitation",
     "description": "Only the requested change, no implicit changes.", "default": True,
     "clause": "Perform only the requested change and make no implicit or additional change."},
    {"id": "CAP-002", "family": "CAP", "name": "Structural Element Preservation",
     "description": "Keep axes, grid, frame and chart structure.", "default": True,
     "clause": "Preserve axes, tick marks, gridlines, frame and the overall chart structure."},
    {"id": "CAP-003", "family": "CAP", "name": "Textual Component Preservation",
     "description": "Keep every existing text verbatim.", "default": True,
     "clause": "Preserve every existing text (title, axis labels, tick values, legend entries, "
               "annotations) character by character, in the same font and position."},
    {"id": "CAP-004", "family": "CAP", "name": "Comprehensive Application Mandate",
     "description": "Apply to all relevant elements, legend included.", "default": True,
     "clause": "If the change concerns a category of elements, apply it to all of them and "
               "update the legend accordingly."},
    {"id": "QOT-001", "family": "QOT", "name": "Output Quality Mandate",
     "description": "Highest resolution, crisp rendering.", "default": True,
     "clause": "Render at the highest quality: crisp edges, sharp text, no blur or "
               "compression artifacts."},
]

AVOID = [
    {"id": "AVA-001", "family": "AVA", "name": "Vague Term Avoidance",
     "description": "No generic or subjective terms (e.g. 'focus on', 'improve')."},
    {"id": "AVA-002", "family": "AVA", "name": "Implicit Command Avoidance",
     "description": "State every desired action explicitly (e.g. legend updates)."},
    {"id": "AVA-003", "family": "AVA", "name": "Aesthetic Reference Avoidance",
     "description": "No generic style keywords ('minimal', 'sketch', 'detailed')."},
    {"id": "CBE-001", "family": "CBE", "name": "Unbounded Reference Avoidance",
     "description": "No cross-references without a precise bound ('like the other one')."},
    {"id": "CBE-002", "family": "CBE", "name": "Text Removal Command Avoidance",
     "description": "No wording that implicitly suggests removing text."},
    {"id": "CBE-003", "family": "CBE", "name": "Over-Simplification Keyword Avoidance",
     "description": "No 'simplify'-style keywords that invite structural loss."},
]

FIX = [
    {"id": "VVC-001", "family": "VVC", "name": "Dimensional & Positional Comparison",
     "description": "Compare and normalize canvas size and element geometry."},
    {"id": "VVC-002", "family": "VVC", "name": "Output Similarity Filtering",
     "description": "Prefer the variant closest to the input outside the target."},
    {"id": "TCV-001", "family": "TCV", "name": "OCR & Text Comparison",
     "description": "Compare text before and after; restore damaged text."},
    {"id": "TCV-002", "family": "TCV", "name": "Visual Noise & Detail Check",
     "description": "Detect blur, noise and artifacts."},
    {"id": "RAC-001", "family": "RAC", "name": "Post-processing Element Adjustment",
     "description": "Follow-up correction of missing or damaged elements (e.g. legend)."},
]

ALL = {r["id"]: {**r, "mode": mode} for mode, rules in
       (("control", CONTROL), ("avoid", AVOID), ("fix", FIX)) for r in rules}
DEFAULT_CONTROL = [r["id"] for r in CONTROL if r["default"]]

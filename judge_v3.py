"""Judge v3: the VLM answers exactly what the human raters answer.

Questions, subtypes, grains, the Accuracy 1-4 anchors and the rules shown under
the request (single execution in three-shot, rule B on the safety clause and on
N, pie-DELETE) are read from `crowd_app/taxonomy.py` and `crowd_app/i18n.py`,
the single source of truth for instrument, export and judge (CLAUDE.md). If
the taxonomy changes, the judge changes with it; `python judge_v3.py` prints the
prompt of one pair per operation for inspection.

Used by `evaluate_outputs.py --prompt-version v3`. Output JSON per pair:
families (8 booleans, v3 codes), occurrences (family, subtype, grain), accuracy,
executed, confidence_tier, rationale.
"""
import hashlib
import re
import sys

from crowd_app import i18n
from crowd_app import taxonomy as tx

JUDGE_VERSION = "judge_v3_taxonomy_v3"
FAMILY_CODES = list(tx.FAMILY_CODES)
LEGACY = dict(tx.LEGACY_FAMILY_MAP)
PROMPT_CHARS = 2400          # three-shot requests repeat the instruction three times


def _plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


def _families_block():
    lines = []
    for f in tx.FAMILIES:
        lines.append(f"{f['code']}: {f['question_en']}")
        for code, name, help_, grains in f["subtypes"]:
            lines.append(f"    - {code} ({name}; grain {'/'.join(grains)}): {help_['en']}")
    return "\n".join(lines)


GRAINS_TEXT = "; ".join(f"{g} = {d['en']}" for g, _, d in tx.GRAINS)
ACCURACY_TEXT = "\n".join(f"  {n} = {label}: {d['en']}"
                          for n, label, _, d in i18n.ACCURACY_SCALE)
JSON_FAMILIES = ", ".join(f'"{c}": true|false' for c in FAMILY_CODES)

TEMPLATE = """You are a strict visual QA judge for chart editing.
IMAGE 1 = BEFORE, IMAGE 2 = AFTER. A generative image model received BEFORE and
the request below, and produced AFTER.

Operation: {category} (GENERATE = add elements, EDIT = modify an element,
DELETE = remove an element) on a {chart} chart.
Request given to the image model:
\"\"\"{prompt}\"\"\"

Rules (the same the human raters follow):
{rules}

Step 1. Answer the eight questions; true = the problem IS present in AFTER. For
every family you answer true, list each occurrence of a defect: the subtype code
and its grain (use only the grains listed for that subtype). Use the subtype
ending in _OTHER only if no other subtype fits.
{families}
Grain: {grains}

Step 2. Grade how well the requested operation was carried out, Accuracy 1-4:
{accuracy}

Reply with STRICT JSON only, no prose:
{{"families": {{{json_families}}},
  "occurrences": [{{"family": "<CODE>", "subtype": "<SUBTYPE>", "grain": "IMG|ELM|PAR"}}],
  "accuracy": 1|2|3|4,
  "executed": true|false,
  "confidence_tier": one of {tiers},
  "rationale": "one sentence"}}
Use PASS_CONFIRMED only if the edit is clearly correct AND nothing else changed;
FAIL_CONFIRMED only if it clearly did the wrong thing or nothing; UNCERTAIN when
you cannot tell."""


def rules_for(category, chart):
    """The rules the crowd app shows under the request for this cell."""
    rules = [_plain(i18n.UI["request_rule"]["en"])]
    if category in ("DELETE", "GENERATE"):
        rules.append(_plain(i18n.UI["request_rule_count"]["en"]))
    if category == "DELETE" and chart == "pie":
        rules.append(_plain(i18n.UI["request_rule_pie"]["en"]))
    return "\n".join(f"- {r}" for r in rules)


# v3a: the one declared change of E9 (docs/PREREGISTRAZIONE_STRUMENTO.md sec. 2).
# The 48 items the designers graded put 30 of them at 3, while every judge
# configuration answers the eight defect questions first and then grades 1 or 2:
# the checklist drives the grade. This block says what the grade is for and
# anchors the 3 where the raters put it. Nothing else changes, not even the word
# "strict", so the comparison with v3 has one variable.
ANCHOR_TEXT = """The grade answers one question only: was the change the request
asked for carried out? The families of Step 1 record what else happened in the
image, and a family marked true does not by itself lower the grade. A result
that carries out the request and leaves minor collateral damage is a 3. Reserve
1 for a result where the requested change was not made, or where a different
change was made instead."""


def build_prompt(row, tiers, anchored=False):
    out = TEMPLATE.format(
        category=row["category"], chart=row["chart_type"],
        prompt=(row.get("prompt_text", "") or "")[:PROMPT_CHARS],
        rules=rules_for(row["category"], row["chart_type"]),
        families=_families_block(), grains=GRAINS_TEXT, accuracy=ACCURACY_TEXT,
        json_families=JSON_FAMILIES, tiers=tiers)
    if anchored:
        out = out.replace(ACCURACY_TEXT, ACCURACY_TEXT + "\n" + ANCHOR_TEXT, 1)
    return out


def template_fingerprint(anchored=False):
    """Hash of the generic prompt (taxonomy + rules): logged with every run."""
    probe = "\n".join(build_prompt({"category": c, "chart_type": ch,
                                    "prompt_text": "<request>"}, ["T"], anchored)
                      for c in ("GENERATE", "EDIT", "DELETE")
                      for ch in ("bar", "pie"))
    return hashlib.sha1(probe.encode("utf-8")).hexdigest()[:12]


def normalize(v, tiers):
    v.setdefault("confidence_tier", "UNCERTAIN")
    if v["confidence_tier"] not in tiers:
        v["confidence_tier"] = "UNCERTAIN"
    v.setdefault("executed", None)
    v.setdefault("rationale", "")
    v.setdefault("confirmed_regions", [])
    occ = []
    for o in v.get("occurrences") or []:
        if not isinstance(o, dict):
            continue
        sub = str(o.get("subtype", "")).strip().upper()
        if sub not in tx.SUBTYPE_FAMILY:
            continue
        grain = str(o.get("grain", "")).strip().upper()
        if grain not in tx.SUBTYPE_GRAINS[sub]:
            grain = tx.SUBTYPE_GRAINS[sub][0]
        occ.append({"family": tx.SUBTYPE_FAMILY[sub], "subtype": sub, "grain": grain})
    fams = {LEGACY.get(k, k): bool(on) for k, on in (v.get("families") or {}).items()}
    v["families"] = {c: bool(fams.get(c)) or any(o["family"] == c for o in occ)
                     for c in FAMILY_CODES}
    v["occurrences"] = occ
    v["problems"] = [c for c, on in v["families"].items() if on]
    v["data_integrity"] = int(any(o["subtype"] in tx.DATA_INTEGRITY for o in occ))
    acc = v.get("accuracy")
    v["accuracy"] = int(acc) if isinstance(acc, (int, float)) and 1 <= acc <= 4 else None
    return v


def recode_fewshot_expected(expected):
    """Few-shot pack (v2 sigle) -> v3 families. Subtypes are NOT in the pack:
    occurrences stay empty until the pack is recoded by hand (TODO.md, B)."""
    out = {k: v for k, v in expected.items() if k not in ("families", "problems")}
    out["families"] = {c: False for c in FAMILY_CODES}
    for k, on in (expected.get("families") or {}).items():
        code = LEGACY.get(k, k)
        if code in out["families"]:
            out["families"][code] = bool(on)
    out.setdefault("occurrences", [])
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for cat, chart in (("EDIT", "bar"), ("DELETE", "pie")):
        print(f"===== {cat} {chart} =====")
        print(build_prompt({"category": cat, "chart_type": chart,
                            "prompt_text": "<request text>"},
                           ["PASS_CONFIRMED", "PASS_LIKELY", "UNCERTAIN", "FAIL_LIKELY",
                            "FAIL_CONFIRMED"]))
    print("fingerprint", template_fingerprint())

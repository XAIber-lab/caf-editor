#!/usr/bin/env python3
"""Figure: one design session on the platform, step by step (Sec. 5).

    python paper/figures/make_fig_workflow.py --session       # first iteration, spends
    python paper/figures/make_fig_workflow.py --delete-step   # second iteration, spends
    python paper/figures/make_fig_workflow.py                 # -> paper/figures/workflow.pdf

The figure walks the loop of Section 4 through a scenario, and every panel is an artifact
of a real session of the platform: the warnings come from the Avoid linter, the clause
list from Control, the scores and the flagged families from the check the platform runs
on each variant, and the four images from `gpt-image-1.5` through the same path as the
corpus. The two spending phases run that session once and cache it in
analisi/workflow_figura/ (session.json plus the PNGs); without them the script only
composes, so the layout can be changed for free.

Scenario, fictional and declared as such in the caption: a designer prepares a mockup for
a stakeholder review, the stakeholder asks for the weakest region to stand out, and then
asks for a discontinued region to go. The first wording is the vague one the study form
dictates, which is what Avoid is for; the deletion is the operation the corpus says is
hardest, which is what Fix is for.

Cost: two generations in the first phase and three in the second, at 0.0645 $ each, plus
the parse and the checks, which are cents (docs/costi_api.csv). Both phases register
themselves in docs/registro_run.csv.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
GUI = ROOT / "gui_worktree"
CACHE = ROOT / "analisi" / "workflow_figura"
MOCKUP = GUI / "samples" / "bar.png"

VAGUE = "make it pop a bit and highlight the weakest region"
REQUEST = "Color the bar of region West #E53935 and update the legend accordingly."
DELETE_REQUEST = "Remove the bar of region South and update the legend accordingly."
COST_PER_IMAGE = 0.0645


# ------------------------------------------------------------------ session ---
def _env():
    """Environment of the real session: real model, figure data kept apart."""
    for key in ("MOCK", "DATA_DIR", "CHECK_IN_BASELINE"):
        os.environ.pop(key, None)
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("manca OPENAI_API_KEY: la sessione vera non puo' partire")
    os.environ["MOCK"] = "0"
    os.environ["DATA_DIR"] = str(CACHE / "data")


def _info(state, vid):
    v = state["versions"][vid]
    checks = v.get("checks") or {}
    flags = [c for c, f in (checks.get("flags") or {}).items() if f.get("flag")]
    return {"vid": vid, "accuracy": checks.get("accuracy"), "families": flags,
            "proposals": [{"id": p["id"], "rule": p["rule"], "family": p["family"],
                           "label": p["label"]} for p in v.get("proposals", [])]}


def _registra(fase, uscita, n):
    sys.path.insert(0, str(ROOT))
    import registro                                             # noqa: E402
    registro.append("figura workflow", f"make_fig_workflow.py {fase}", uscita,
                    backend="openai", modello="gpt-image-1.5", shot="zero", n_item=n,
                    chiamate=n, costo_usd=round(n * COST_PER_IMAGE, 4),
                    note="figura del workflow, sessione vera della piattaforma")


def run_session():
    """First iteration: the vague wording, the bounded request, two variants."""
    _env()
    sys.path.insert(0, str(GUI))
    from cafstudio import service, store                        # noqa: E402
    from cafstudio.caf import avoid                             # noqa: E402

    CACHE.mkdir(parents=True, exist_ok=True)
    state = service.create_project(MOCKUP.read_bytes(), "workflow figure", "caf", "FIG")
    pid = state["id"]

    warnings = avoid.lint(VAGUE, state.get("has_legend", True))
    target = [e["id"] for e in state.get("elements", [])
              if "west" in (e.get("label", "") + e.get("position", "")).lower()][:1]

    vids = service.generate(state, REQUEST, targets=target, n=2)
    state = service.get(pid)
    variants = [_info(state, v) for v in vids]
    final = max(variants, key=lambda v: v["accuracy"] or 0)["vid"]
    service.accept(service.get(pid), final)

    built = service.preview(service.get(pid), REQUEST, target, None, False)
    shutil.copy(MOCKUP, CACHE / "before.png")
    for name, vid in (("variant_a", variants[0]["vid"]),
                      ("variant_b", variants[1]["vid"] if len(variants) > 1 else None)):
        if vid:
            shutil.copy(store.image_path(pid, vid), CACHE / f"{name}.png")
    shutil.copy(store.image_path(pid, final), CACHE / "accepted.png")

    session = {"pid": pid, "vague": VAGUE, "request": REQUEST,
               "warnings": [{"rule": w["rule"], "message": w["message"]} for w in warnings],
               "clauses": [{"rule": c["rule"], "text": c["text"]} for c in built["clauses"]],
               "prompt": built["prompt"], "variants": variants, "final": final,
               "targets": target}
    (CACHE / "session.json").write_text(json.dumps(session, indent=1), encoding="utf-8")
    _registra("--session", str((CACHE / "session.json").relative_to(ROOT)), 2)
    print(f"sessione cachata in {CACHE}")
    return session


def run_accept(vid):
    """Accept another variant of the first iteration and make it the one the figure shows.

    The designer chooses among the variants, and the second iteration starts from what
    was accepted: changing it here keeps panel D and panels E, F on the same chain.
    """
    session = json.loads((CACHE / "session.json").read_text(encoding="utf-8"))
    _env()
    sys.path.insert(0, str(GUI))
    from cafstudio import service, store                        # noqa: E402

    pid = session["pid"]
    if vid not in [v["vid"] for v in session["variants"]]:
        raise SystemExit(f"{vid} non e' una variante della prima iterazione")
    service.accept(service.get(pid), vid)
    shutil.copy(store.image_path(pid, vid), CACHE / "accepted.png")
    session["final"] = vid
    (CACHE / "session.json").write_text(json.dumps(session, indent=1), encoding="utf-8")
    print(f"accettata {vid}: niente spesa, la seconda iterazione ripartira' da qui")
    return session


def run_delete_step():
    """Second iteration on the cached session: deleting is the hard operation.

    The first iteration came back clean, so the Fix step would not have shown. This one
    uses the operation the corpus says is hardest, starts from the accepted variant and
    stops after one correction, as the platform does.
    """
    session = json.loads((CACHE / "session.json").read_text(encoding="utf-8"))
    _env()
    sys.path.insert(0, str(GUI))
    from cafstudio import service, store                        # noqa: E402

    pid = session["pid"]
    state = service.get(pid)
    target = [e["id"] for e in state.get("elements", [])
              if "south" in (e.get("label", "") + e.get("position", "")).lower()][:1]
    vids = service.generate(state, DELETE_REQUEST, targets=target, n=2)
    state = service.get(pid)
    cut = [_info(state, v) for v in vids]

    flagged = next((v for v in cut if v["families"] and v["proposals"]), None)
    fixed = None
    if flagged:
        new = service.apply_fix(state, flagged["vid"], flagged["proposals"][0]["id"])
        state = service.get(pid)
        fixed = _info(state, new)
        fixed["fix"] = flagged["proposals"][0]
        service.accept(service.get(pid), new)
    chosen = flagged or cut[0]
    shutil.copy(store.image_path(pid, chosen["vid"]), CACHE / "cut.png")
    if fixed:
        shutil.copy(store.image_path(pid, fixed["vid"]), CACHE / "cut_fixed.png")

    session["delete"] = {"request": DELETE_REQUEST, "variants": cut, "chosen": chosen,
                         "fixed": fixed, "targets": target}
    (CACHE / "session.json").write_text(json.dumps(session, indent=1), encoding="utf-8")
    _registra("--delete-step", str((CACHE / "session.json").relative_to(ROOT)),
              2 + (1 if fixed else 0))
    for v in cut:
        print(f"  cut {v['vid']}: accuracy {v['accuracy']}  "
              f"families {v['families'] or 'none'}")
    if fixed:
        print(f"  dopo {fixed['fix']['rule']}: accuracy {fixed['accuracy']}  "
              f"families {fixed['families'] or 'none'}")
    else:
        print("  nessuna famiglia segnalata: niente passo Fix da mostrare")
    return session


# ------------------------------------------------------------------- figure ---
def wrap(text, width):
    out, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 > width:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        out.append(line)
    return out


def compose(session, out_path):
    """Six panels, one per step of the session, from A to F."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec

    plt.rcParams.update({"font.size": 6.4, "font.family": "sans-serif"})
    fig = plt.figure(figsize=(7.0, 3.6))
    gs = GridSpec(2, 3, figure=fig, hspace=0.34, wspace=0.10,
                  left=0.010, right=0.990, top=0.915, bottom=0.055)

    def panel(cell, letter, title):
        ax = fig.add_subplot(cell)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#b9c0c7")
            sp.set_linewidth(0.6)
        ax.set_title(f"{letter}  {title}", fontsize=7.0, fontweight="bold", loc="left",
                     pad=3.0)
        return ax

    def text_block(ax, lines, y=0.93, step=0.082):
        for i, (txt, style) in enumerate(lines):
            ax.text(0.045, y - i * step, txt, transform=ax.transAxes, va="top",
                    fontsize=style.get("size", 6.0), color=style.get("color", "#1d2530"))

    def image(ax, name, caption, color="#1f4e79"):
        ax.imshow(mpimg.imread(str(CACHE / name)))
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel(caption, fontsize=5.9, color=color, labelpad=1.5)

    delete = session.get("delete") or {}
    chosen = delete.get("chosen") or {}
    fixed = delete.get("fixed") or {}
    accepted = next((v for v in session["variants"] if v["vid"] == session["final"]),
                    session["variants"][0])

    # A: what the designer starts from
    ax = panel(gs[0, 0], "A", "Brief: the mockup to revise")
    image(ax, "before.png", "the current design", color="#444c56")

    # B: the first wording, and what Avoid says about it
    ax = panel(gs[0, 1], "B", "Avoid: the wording is caught")
    lines = [(piece, {"color": "#444c56", "size": 6.2})
             for piece in wrap(f'"{session["vague"]}"', 46)]
    for w in session["warnings"][:3]:
        head = w["message"].split(". Try")[0].split(".")[0]
        lines.append((f'{w["rule"]}  {wrap(head, 40)[0]}', {"color": "#b14b00",
                                                            "size": 5.9}))
    lines.append((f'{len(session["warnings"])} warnings, none blocking',
                  {"color": "#6b7681", "size": 5.9}))
    text_block(ax, lines)

    # C: the rewritten request, bounded by Control
    ax = panel(gs[0, 2], "C", "Control: the request is bounded")
    lines = [(piece, {"color": "#444c56", "size": 5.7})
             for piece in wrap(f'"{session["request"]}"', 42)]
    for c in session["clauses"][:5]:
        short = c["text"].split(":")[0].split(";")[0].rstrip(".")
        cut = wrap(short, 34)[0]
        lines.append((f'{c["rule"]}  {cut}' + ("..." if cut != short else ""),
                      {"color": "#1f4e79", "size": 5.9}))
    rest = len(session["clauses"]) - 5
    if rest > 0:
        lines.append((f"and {rest} more clauses", {"color": "#6b7681", "size": 5.9}))
    text_block(ax, lines)

    # D: the variant the designer keeps
    ax = panel(gs[1, 0], "D", "Generate: the variant kept")
    image(ax, "accepted.png",
          f'accuracy {accepted["accuracy"]}/4, no family flagged', color="#1a7f37")

    # E: the next request, the hard operation, and what the check says
    ax = panel(gs[1, 1], "E", "Next request: a deletion, flagged")
    fams = ", ".join(chosen.get("families") or []) or "no family"
    image(ax, "cut.png", f'accuracy {chosen.get("accuracy")}/4, {fams}', color="#b00020")

    # F: one correction, then the mockup that goes to the review
    ax = panel(gs[1, 2], "F", "Fix: one correction, then accept")
    rule = (fixed.get("fix") or {}).get("rule", "")
    still = ", ".join(fixed.get("families") or []) or "no family"
    image(ax, "cut_fixed.png",
          f'{rule} applied, accuracy {fixed.get("accuracy")}/4, {still}')

    fig.savefig(out_path, dpi=400)
    print(f"written {out_path}")
    print(f"  clauses in the bounded prompt: {len(session['clauses'])}  "
          f"Avoid warnings: {len(session['warnings'])}")
    for v in session["variants"]:
        print(f"  recolor {v['vid']}: accuracy {v['accuracy']}  "
              f"families {v['families'] or 'none'}")
    for v in delete.get("variants", []):
        print(f"  delete  {v['vid']}: accuracy {v['accuracy']}  "
              f"families {v['families'] or 'none'}")
    if fixed:
        print(f"  after {rule}: accuracy {fixed.get('accuracy')}  "
              f"families {fixed.get('families') or 'none'}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", action="store_true",
                    help="prima iterazione vera (circa 0,13 $) e cache")
    ap.add_argument("--delete-step", action="store_true",
                    help="seconda iterazione sulla sessione cachata (circa 0,19 $)")
    ap.add_argument("--accept", default="",
                    help="accetta un'altra variante della prima iterazione, gratis")
    ap.add_argument("--out", default=str(Path(__file__).parent / "workflow.pdf"))
    a = ap.parse_args()

    path = CACHE / "session.json"
    if a.session:
        session = run_session()
    elif a.accept:
        session = run_accept(a.accept)
    elif a.delete_step:
        session = run_delete_step()
    elif path.exists():
        session = json.loads(path.read_text(encoding="utf-8"))
    else:
        raise SystemExit(f"manca {path}: lancia prima --session")
    compose(session, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Table: one design session on the platform, round by round, from its event log.

    python paper/tables/make_tab_casestudy.py --project studio_gui_log/p26747d8a
        -> paper/tables/case_study.tex

The platform appends every action of a project to events.jsonl: the parse, each lint
with the rules it fired, each request with the prompt actually sent, the variants and
their checks, fixes, accepts, and the feedback the stakeholder leaves on an area with
its later status. The table is that log read in order, so the case study of
Section 5.1 reports what the session did and not what it was meant to do.

A round opens with a request and closes with what the designer accepts. Warnings are
the ones Avoid raised on the wording that was sent, clauses the ones Control appended
to it, and the accuracy is the estimate the platform attaches to each variant, which
comes from the same instrument as the judge and carries its limits.

Run it on the project directory of the recorded session. With no stakeholder in the
log the feedback rows are absent and the table still builds, which is how it is tested
on the sessions of the user study.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUOLO = {"user": "stakeholder", "stakeholder": "stakeholder", "designer": "designer"}


def tex(s, n=38):
    s = (s or "").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_")
    return (s[: n - 1] + "\\ldots") if len(s) > n else s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="cartella del progetto CAFE")
    ap.add_argument("--out", default=os.path.join(ROOT, "paper", "tables", "case_study.tex"))
    a = ap.parse_args()

    path = os.path.join(ROOT, a.project, "events.jsonl") if not os.path.isabs(a.project) \
        else os.path.join(a.project, "events.jsonl")
    if not os.path.exists(path):
        sys.exit(f"manca {path}")
    ev = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    t0 = ev[0]["t"]

    righe, giro, ultimo_lint, acc_var = [], 0, None, {}
    for e in ev:
        t = (e["t"] - t0) / 60.0
        tipo = e.get("type")
        if tipo == "lint":
            ultimo_lint = e
        elif tipo == "feedback":
            righe.append((giro, RUOLO.get(e.get("author"), "stakeholder"),
                          "feedback: " + tex(e.get("comment")), "", "", f"{t:.1f}"))
        elif tipo == "feedback_status":
            righe.append((giro, "stakeholder", "marks feedback " + tex(e.get("status"), 14),
                          "", "", f"{t:.1f}"))
        elif tipo == "generate":
            giro += 1
            n_warn = len((ultimo_lint or {}).get("warnings") or [])
            n_cla = len(e.get("clauses") or []) or ((e.get("prompt") or "").count("\n- "))
            righe.append((giro, "designer",
                          f"request, {n_warn} warnings, {n_cla} clauses",
                          "", "", f"{t:.1f}"))
        elif tipo == "generated":
            righe[-1] = righe[-1][:3] + (str(len(e.get("vids") or [])), "", righe[-1][5])
        elif tipo == "checked":
            acc_var[e.get("vid")] = (e.get("accuracy"), e.get("flags") or [])
        elif tipo == "fix":
            righe.append((giro, "designer", f"fix {tex(e.get('rule'), 12)} on "
                          + tex(e.get("family"), 10), "", "", f"{t:.1f}"))
        elif tipo == "accept":
            acc, fl = acc_var.get(e.get("vid"), (e.get("accuracy"), []))
            righe.append((giro, "designer", "accepts variant", "",
                          f"{acc}" + (", " + "/".join(fl) if fl else ""), f"{t:.1f}"))

    if not righe:
        sys.exit("nessun evento utile nel log")
    print(f"{len(ev)} eventi, {giro} giri, durata {(ev[-1]['t'] - t0) / 60.0:.1f} min")
    for r in righe:
        print("  " + " | ".join(str(x) for x in r))

    out = ["\\begin{tabular}{rllrll}", "\\toprule",
           "Round & Actor & Action & Var. & Accepted & Min. \\\\", "\\midrule"]
    for r in righe:
        out.append(" & ".join(str(x) if x != "" else "--" for x in r) + " \\\\")
    out += ["\\bottomrule", "\\end{tabular}", ""]
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("% rigenerata da paper/tables/make_tab_casestudy.py, non modificare a mano\n")
        fh.write(f"% fonte: {a.project}/events.jsonl\n")
        fh.write("\n".join(out))
    print(f"\nscritta {os.path.relpath(a.out, ROOT)}")


if __name__ == "__main__":
    main()

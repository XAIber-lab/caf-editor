"""HTTP routes: three pages (projects, designer, user) and a small JSON API."""
import base64
import io
import json
import zipfile

from flask import (Blueprint, abort, jsonify, redirect, render_template, request,
                   send_file, session, url_for)

from . import config, service, store
from .caf.rules import AVOID, CONTROL, DEFAULT_CONTROL, FIX
from .caf.taxonomy import FAMILIES

bp = Blueprint("caf", __name__)


@bp.before_request
def _gate():
    """With STUDY_KEY set, only a link carrying the key opens the app.

    The key arrives once in the query string of the participant link and then lives
    in the session cookie, so the pages the interface opens on its own keep working.
    Static files are served outside this blueprint and stay reachable.
    """
    if not config.STUDY_KEY or session.get("study_ok"):
        return None
    if request.args.get("k") == config.STUDY_KEY:
        session["study_ok"] = True
        session.permanent = True
        return None
    abort(403)


def _err(exc, code=400):
    return jsonify({"error": str(exc)}), code


def _mask_from(data_url):
    if not data_url:
        return None
    head, _, b64 = data_url.partition(",")
    if "base64" not in head:
        raise service.UserError("mask must be a base64 data URL")
    return base64.b64decode(b64)


@bp.errorhandler(service.UserError)
def user_error(exc):
    return _err(exc)


# ------------------------------------------------------------------ pages ---
@bp.get("/")
def index():
    # During a study the list is hidden: a participant opens their own project from the
    # link and must not see, or open, the projects of the others.
    projects = [] if config.STUDY_KEY else store.list_projects()
    return render_template("index.html", projects=projects, mock=config.MOCK)


@bp.post("/projects")
def create_project():
    f = request.files.get("mockup")
    if not f:
        abort(400, "upload a mockup image")
    st = service.create_project(f.read(), request.form.get("name", ""),
                                request.form.get("condition", "caf"),
                                request.form.get("participant", ""))
    return redirect(url_for("caf.designer", pid=st["id"]))


@bp.get("/p/<pid>")
def designer(pid):
    st = service.get(pid)
    return render_template("designer.html", pid=pid, condition=st["condition"],
                           name=st["name"], mock=config.MOCK,
                           participant=st.get("participant", ""),
                           rules={"control": CONTROL, "avoid": AVOID, "fix": FIX},
                           default_rules=DEFAULT_CONTROL, families=FAMILIES)


@bp.get("/u/<pid>")
def user_view(pid):
    st = service.get(pid)
    return render_template("user.html", pid=pid, name=st["name"])


@bp.get("/img/<pid>/<vid>.png")
def image(pid, vid):
    p = store.image_path(pid, vid)
    if not p.exists():
        abort(404)
    return send_file(p, mimetype="image/png", max_age=3600)


# -------------------------------------------------------------------- API ---
@bp.get("/api/p/<pid>")
def api_state(pid):
    return jsonify(service.public_state(service.get(pid)))


@bp.post("/api/p/<pid>/lint")
def api_lint(pid):
    body = request.get_json(force=True)
    return jsonify({"warnings": service.lint(service.get(pid), body.get("request", ""))})


@bp.post("/api/p/<pid>/preview")
def api_preview(pid):
    b = request.get_json(force=True)
    return jsonify(service.preview(service.get(pid), b.get("request", ""), b.get("targets"),
                                   b.get("rules"), bool(b.get("mask"))))


@bp.post("/api/p/<pid>/generate")
def api_generate(pid):
    b = request.get_json(force=True)
    st = service.get(pid)
    try:
        vids = service.generate(st, b.get("request", ""), b.get("targets"), b.get("rules"),
                                int(b.get("n", 1)), _mask_from(b.get("mask")),
                                b.get("mode", "basic"))
    except service.UserError:
        raise
    except Exception as exc:                       # noqa: BLE001
        store.log(pid, "error", where="generate", error=str(exc))
        return _err(f"generation failed: {exc}", 502)
    return jsonify({"vids": vids, "state": service.public_state(st)})


@bp.post("/api/p/<pid>/fix")
def api_fix(pid):
    b = request.get_json(force=True)
    st = service.get(pid)
    try:
        vid = service.apply_fix(st, b["vid"], b["proposal"])
    except service.UserError:
        raise
    except Exception as exc:                       # noqa: BLE001
        store.log(pid, "error", where="fix", error=str(exc))
        return _err(f"fix failed: {exc}", 502)
    return jsonify({"vid": vid, "state": service.public_state(st)})


@bp.post("/api/p/<pid>/accept")
def api_accept(pid):
    st = service.get(pid)
    service.accept(st, request.get_json(force=True)["vid"])
    return jsonify(service.public_state(st))


@bp.post("/api/p/<pid>/revert")
def api_revert(pid):
    st = service.get(pid)
    service.revert(st, request.get_json(force=True)["vid"])
    return jsonify(service.public_state(st))


@bp.post("/api/p/<pid>/feedback")
def api_feedback(pid):
    b = request.get_json(force=True)
    st = service.get(pid)
    item = service.add_feedback(st, b.get("author", "user"), b.get("kind", "change"),
                                b.get("comment", ""), b.get("box"))
    return jsonify(item)


@bp.post("/api/p/<pid>/feedback/<fid>")
def api_feedback_status(pid, fid):
    st = service.get(pid)
    return jsonify(service.set_feedback_status(st, fid,
                                               request.get_json(force=True)["status"]))


@bp.post("/api/p/<pid>/approve")
def api_approve(pid):
    st = service.get(pid)
    service.approve(st, request.get_json(force=True).get("who", "user"))
    return jsonify(service.public_state(st))


@bp.post("/api/p/<pid>/event")
def api_event(pid):
    """Interface events for the study log (rule toggles, panel opens, ...)."""
    service.get(pid)
    b = request.get_json(force=True)
    etype = str(b.get("type", "ui"))[:40]
    store.log(pid, "ui_" + etype, **{k: v for k, v in (b.get("data") or {}).items()})
    return jsonify({"ok": True})


@bp.get("/api/p/<pid>/export")
def api_export(pid):
    """US-D9: final mockup + structured history + event log, as a zip."""
    st = service.get(pid)
    d = store.project_dir(pid)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(store.image_path(pid, st["current"]), "final.png")
        hist = [st["versions"][v] for v in st["timeline"]]
        z.writestr("history.json", json.dumps({"project": {k: st[k] for k in (
            "id", "name", "condition", "participant", "created", "canvas", "approved")},
            "timeline": hist, "feedback": st["feedback"]}, indent=2, ensure_ascii=False))
        if (d / "events.jsonl").exists():
            z.write(d / "events.jsonl", "events.jsonl")
    buf.seek(0)
    store.log(pid, "export")
    return send_file(buf, mimetype="application/zip", as_attachment=True,
                     download_name=f"{st['name'].replace(' ', '_')}_{pid}.zip")

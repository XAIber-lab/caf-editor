#!/usr/bin/env python3
"""Screenshots of the platform, with red callouts, for the user study questionnaire.

    python form_screenshots.py            # -> docs/form_shots/*.png

Five images, taken from the running application so they are redone after any change to
the interface, never drawn by hand:

  zones.png     the three zones of the workspace (Session overview page)
  request.png   where the target, the request, Generate and Accept are (Task 1 and Task 2)
  avoid.png     the warnings a vague wording raises (Task 3)
  control.png   the Control rules and the prompt they build (Task 1b)
  fix.png       the problems reported on a variant and their corrections (Task 2b)

The app runs in mock mode on a copy of the session of Figure 4 (analisi/workflow_figura),
so the mockups and the scores on screen are real and nothing is generated: no API call,
no cost. The copy is what gets driven, so the session of the paper figure is untouched.
zones.png and request.png are taken with the condition forced to baseline, because they
describe what both sessions have: the toolbar belongs to the other three.

Upload the folder docs/form_shots to Drive with its name, then run
build_user_study_form.gs with SHOT_FOLDER set to it.

Needs playwright with chromium (pip install playwright && playwright install chromium).
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GUI = ROOT / "gui_worktree"
SESSION = ROOT / "analisi" / "workflow_figura" / "data"
OUT = ROOT / "docs" / "form_shots"

PROJECT = "p69332e3d"
BASE_VERSION = "v22192426"
VAGUE = "make it pop a bit and highlight the important part"
REQUEST = "Color the bar of region West #E53935 and update the legend accordingly."
TARGET_LABEL = "West"

RED = (211, 47, 47)
SCALE = 2            # device_scale_factor of the capture


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_app(port, data_dir):
    os.environ.update({"MOCK": "1", "MOCK_DELAY": "0", "STUDY_KEY": "", "SECRET_KEY": "shots",
                       "DATA_DIR": str(data_dir), "ELEMENTS_RESYNC": "0"})
    sys.path.insert(0, str(GUI))
    from cafstudio import config, create_app                   # noqa: E402

    config.MOCK, config.MOCK_DELAY, config.DATA_DIR = True, 0.0, Path(data_dir)
    config.STUDY_KEY, config.ELEMENTS_RESYNC = "", "0"
    app = create_app()
    threading.Thread(target=lambda: app.run(port=port, use_reloader=False),
                     daemon=True).start()
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), 0.2):
                return
        except OSError:
            time.sleep(0.1)
    raise SystemExit("the app did not start")


def set_condition(data_dir, condition):
    path = Path(data_dir) / "projects" / PROJECT / "state.json"
    st = json.loads(path.read_text(encoding="utf-8"))
    st["condition"] = condition
    path.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")


# ----------------------------------------------------------------- drawing ---
def font(size):
    from PIL import ImageFont
    from matplotlib import font_manager
    return ImageFont.truetype(font_manager.findfont("DejaVu Sans:bold"), size)


def annotate(shot_png, boxes, out_path, crop=None, pad=14, crop_pad=(24, 95, 6, 24)):
    """Red rectangle and numbered label on each box, then crop and save.

    boxes: list of (bounding_box, label). Coordinates come from the DOM in CSS
    pixels, so they are multiplied by the capture scale.
    """
    from PIL import Image, ImageDraw

    im = Image.open(shot_png).convert("RGB")
    d = ImageDraw.Draw(im)
    f = font(26)
    # The crop is decided first, so a label is never written where the crop cuts it.
    if crop:
        cl, ct, cr, cb = crop_pad
        view = (max(0, int(min(b["x"] for b in crop) * SCALE - cl)),
                max(0, int(min(b["y"] for b in crop) * SCALE - ct)),
                min(im.width, int(max(b["x"] + b["width"] for b in crop) * SCALE + cr)),
                min(im.height, int(max(b["y"] + b["height"] for b in crop) * SCALE + cb)))
    else:
        view = (0, 0, im.width, im.height)
    for i, (b, label, *rest) in enumerate(boxes, 1):
        pos = rest[0] if rest else "auto"
        x0, y0 = b["x"] * SCALE - pad, b["y"] * SCALE - pad
        x1, y1 = x0 + b["width"] * SCALE + 2 * pad, y0 + b["height"] * SCALE + 2 * pad
        d.rounded_rectangle([x0, y0, x1, y1], radius=10, outline=RED, width=5)
        text = f"{i}. {label}"
        tw, th = d.textbbox((0, 0), text, font=f)[2:]
        h = b["height"] * SCALE
        if pos == "auto":
            # A tall box has room inside; a thin one would have its content covered, so
            # the label goes beside it; anything else gets it above, on the left.
            pos = "inside-left" if h > 600 else ("above-right" if h < 130 else "above-left")
        above = pos.startswith("above")
        tx = (x1 - tw - 24) if pos.endswith("right") else (x0 + (0 if above else 10))
        ty = y0 - th - 14 if above else y0 + 10
        if ty < 4:                       # no room above: put the label inside the box
            ty = y0 + 6
        tx = min(max(tx, view[0] + 6), view[2] - tw - 20)
        d.rounded_rectangle([tx, ty, tx + tw + 14, ty + th + 10], radius=6, fill=RED)
        d.text((tx + 7, ty + 4), text, font=f, fill="white")
    im = im.crop(view)
    im.save(out_path)
    print(f"  {out_path.name}  {im.width}x{im.height}")


# ------------------------------------------------------------------ shots ---
def run(port, data_dir, tmp):
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    url = f"http://127.0.0.1:{port}/p/{PROJECT}"
    full = tmp / "full.png"

    def box(page, sel):
        b = page.locator(sel).first.bounding_box()
        if not b:
            raise SystemExit(f"element not found: {sel}")
        return b

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(viewport={"width": 1500, "height": 1270},
                                   device_scale_factor=SCALE).new_page()

        # --- the two images that describe what both sessions have
        set_condition(data_dir, "baseline")
        page.goto(url)
        page.wait_for_selector("#elements li")
        # The mock badge says nothing to a participant: the real session has no such label.
        page.add_style_tag(content=".pill.warn { display: none !important; }")
        page.evaluate("""async (vid) => {
            await fetch(location.pathname.replace('/p/', '/api/p/') + '/revert', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({vid})});
        }""", BASE_VERSION)
        page.reload()
        page.wait_for_selector(".variant")
        page.add_style_tag(content=".pill.warn { display: none !important; }")
        page.click(f"#elements li:has-text('{TARGET_LABEL}')")
        page.fill("#req", REQUEST)
        page.wait_for_timeout(900)
        page.screenshot(path=str(full))

        zones = [(box(page, ".col.left .zone"), "Elements: click one to target it"),
                 (box(page, "#stage"), "The mockup"),
                 (box(page, ".request"), "Your request"),
                 (box(page, ".col.right"), "Variants, and the buttons to accept one")]
        annotate(full, zones, OUT / "zones.png", crop=[b for b, _ in zones])

        # The same frame as zones.png, labelled as the four steps of a task.
        steps = [(box(page, ".col.left .zone"), "Click the element you want to change"),
                 (box(page, "#req"), "Type the change, naming it exactly"),
                 (box(page, "#generate"), "Generate"),
                 (box(page, ".variant .primary"), "Accept the variant you keep")]
        annotate(full, steps, OUT / "request.png", crop=[b for b, _ in zones])

        # --- the three images of the session with the toolbar
        set_condition(data_dir, "caf")
        page.goto(url)
        page.wait_for_selector(".caf-toolbar")
        # These three images are about the controls, not the canvas: the mockup is shrunk
        # so that the toolbar, the request and the prompt fit one legible picture.
        page.add_style_tag(content=".pill.warn { display: none !important; }"
                           " #stage { height: auto !important; }"
                           " #mainimg { max-height: 190px; width: auto; }")
        page.fill("#req", VAGUE)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(full))
        region = [box(page, "#caftoolbar"), box(page, ".request")]
        annotate(full, [
            (box(page, "#inlinewarn"), "What the tool says about your wording"),
            (box(page, ".caf.avoid"), "Avoid, with how many warnings you have"),
        ], OUT / "avoid.png", crop=region)

        page.fill("#req", REQUEST)
        page.click(".caf.control")
        page.wait_for_timeout(900)
        page.screenshot(path=str(full))
        region = [box(page, "#panel-control"), box(page, ".request")]
        annotate(full, [
            (box(page, ".rule:has-text('SPC-003')"), "Switch a rule off here"),
            (box(page, "#promptpreview"), "The prompt that is sent, rule by rule"),
        ], OUT / "control.png", crop=region)

        page.click(".caf.control")                 # close Control before opening Fix
        page.locator(".variant button:has-text('Fix')").first.click()
        page.wait_for_timeout(900)
        page.screenshot(path=str(full))
        annotate(full, [
            (box(page, ".caf.fix"), "Fix, with how many problems were found", "above-left"),
            (box(page, "#panel-fix"),
             "What is wrong, and one correction for it", "inside-right"),
        ], OUT / "fix.png",
            crop=[box(page, "#panel-fix"), box(page, "#panel-fix .proposal"),
                  box(page, "#caftoolbar")], pad=26, crop_pad=(24, 95, 30, 24))
        browser.close()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="formshots_"))
    data_dir = tmp / "data"
    shutil.copytree(SESSION, data_dir)
    try:
        port = free_port()
        start_app(port, data_dir)
        run(port, data_dir, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"written in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

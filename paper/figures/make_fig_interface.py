#!/usr/bin/env python3
"""Figure: the platform as the designer sees it (Sec. 5).

    python paper/figures/make_fig_interface.py        # -> paper/figures/interface.pdf

Screenshots of the running application, taken by the script so the figure can be redone
after any change to the interface: it starts the app on a free port in mock mode, points
it at the session of analisi/workflow_figura/ (the real one of Figure 4, so the mockups
and the scores on screen are real), drives a browser through three states and composes
them. Mock mode means no API call and no cost: the session already exists, the script
only looks at it.

Three states, which are the three modes of the framework where they act:
  (a) the whole workspace with a bounded request, its Control clauses listed, and the
      variants with their scores on the right;
  (b) the request box with the vague first wording and the Avoid warnings it raises;
  (c) the Fix panel on a flagged variant, with one correction per detected family.

The mock badge is hidden before the shot: it marks how the figure is produced, not the
product, and a designer with a key never sees it. Nothing else is touched, so the app on
screen is the one in `gui_worktree/`, with the name it carries today.

Needs playwright with chromium (`pip install playwright && playwright install chromium`).
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
GUI = ROOT / "gui_worktree"
SESSION = ROOT / "analisi" / "workflow_figura" / "data"
SHOTS = ROOT / "analisi" / "workflow_figura" / "shots"

PROJECT = "p69332e3d"          # the session of Figure 4
BASE_VERSION = "v22192426"     # accepted recolor: its variants are the pending ones
VAGUE = "make it pop a bit and highlight the weakest region"
REQUEST = "Color the bar of region West #E53935 and update the legend accordingly."
TARGET_LABEL = "West"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_app(port):
    """The application in mock mode on the session data, in a thread."""
    os.environ["MOCK"] = "1"
    os.environ["MOCK_DELAY"] = "0"
    os.environ["STUDY_KEY"] = ""
    os.environ["SECRET_KEY"] = "figure"
    os.environ["DATA_DIR"] = str(SESSION)
    sys.path.insert(0, str(GUI))
    from cafstudio import create_app                           # noqa: E402

    app = create_app()
    t = threading.Thread(target=lambda: app.run(port=port, use_reloader=False),
                         daemon=True)
    t.start()
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), 0.2):
                return
        except OSError:
            time.sleep(0.1)
    raise SystemExit("l'app non si e' alzata")


def shoot(port):
    from playwright.sync_api import sync_playwright

    SHOTS.mkdir(parents=True, exist_ok=True)
    url = f"http://127.0.0.1:{port}/p/{PROJECT}"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(viewport={"width": 1500, "height": 1270},
                                   device_scale_factor=2).new_page()
        # The mock badge says how the screenshot was taken, not what the application
        # is: it exists only because the figure runs without a key, and the deployed
        # app never shows it. Hidden in the page, not removed from the template, so
        # gui_worktree/ stays as the author committed it.
        page.add_init_script("""
            document.addEventListener('DOMContentLoaded', () => {
                const s = document.createElement('style');
                s.textContent = 'header .pill.warn { display: none !important; }';
                document.head.appendChild(s);
            });
        """)
        page.goto(url)
        page.wait_for_selector("#elements li")
        # Put the session back on the version whose variants are still pending, so the
        # right column shows what the designer sees after a request.
        page.evaluate("""async (vid) => {
            await fetch(location.pathname.replace('/p/', '/api/p/') + '/revert', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({vid})});
        }""", BASE_VERSION)
        page.reload()
        page.wait_for_selector(".variant")

        # (a) the whole workspace, with the bounded request and its clauses
        page.click(f"#elements li:has-text('{TARGET_LABEL}')")
        page.fill("#req", REQUEST)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SHOTS / "overview.png"))

        # (b) the first wording, and the warnings Avoid raises on it
        page.fill("#req", VAGUE)
        page.wait_for_timeout(1200)
        page.locator(".request").screenshot(path=str(SHOTS / "avoid.png"))

        # (c) the Fix panel on the flagged variant
        page.locator(".variant button:has-text('Fix')").first.click()
        page.wait_for_timeout(600)
        page.locator("#panel-fix").screenshot(path=str(SHOTS / "fix.png"))
        browser.close()
    print(f"screenshot in {SHOTS}")


def compose(out_path):
    """(a) the workspace on the left, (b) Avoid and (c) Fix stacked on the right."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec

    plt.rcParams.update({"font.size": 6.4, "font.family": "sans-serif"})

    # The overview is cut under the request box: panel (b) shows that part from close up,
    # and the figure has no room for it twice.
    over = mpimg.imread(str(SHOTS / "overview.png"))
    over = over[: int(over.shape[0] * 0.615)]
    avoid = mpimg.imread(str(SHOTS / "avoid.png"))
    fixp = mpimg.imread(str(SHOTS / "fix.png"))

    width = 7.0
    left_w = width * 0.615
    height = left_w * over.shape[0] / over.shape[1] + 0.42
    fig = plt.figure(figsize=(width, height))
    gs = GridSpec(2, 2, figure=fig, width_ratios=[0.615, 0.385],
                  height_ratios=[avoid.shape[0] / avoid.shape[1],
                                 fixp.shape[0] / fixp.shape[1] * 1.15],
                  hspace=0.14, wspace=0.035,
                  left=0.008, right=0.992, top=0.935, bottom=0.015)

    def shot(cell, img, title):
        ax = fig.add_subplot(cell)
        ax.imshow(img)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#b9c0c7")
            sp.set_linewidth(0.6)
        ax.set_title(title, fontsize=7.0, fontweight="bold", loc="left", pad=3.0)
        return ax

    ax = shot(gs[:, 0], over, "(a)  The designer view: four zones")
    for x, y, n in ((0.032, 0.80, "1"), (0.46, 0.975, "2"), (0.46, 0.55, "3"),
                    (0.925, 0.93, "4")):
        ax.text(x, y, n, transform=ax.transAxes, fontsize=6.4, fontweight="bold",
                color="#fff", ha="center", va="center",
                bbox={"boxstyle": "circle,pad=0.24", "facecolor": "#1E88E5",
                      "edgecolor": "none"})
    ax.set_xlabel("1 elements and feedback   2 CAF toolbar   3 canvas with area selection"
                  "   4 variants with their scores",
                  fontsize=6.0, color="#444c56", labelpad=2.0)

    shot(gs[0, 1], avoid, "(b)  Avoid, while the request is typed")
    shot(gs[1, 1], fixp, "(c)  Fix, one correction at a time")

    fig.savefig(out_path, dpi=400)
    print(f"written {out_path}  ({width:.1f} x {height:.1f} in)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).parent / "interface.pdf"))
    ap.add_argument("--no-shoot", action="store_true",
                    help="ricompone dagli screenshot gia' presi")
    a = ap.parse_args()
    if not a.no_shoot:
        port = free_port()
        start_app(port)
        shoot(port)
    compose(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

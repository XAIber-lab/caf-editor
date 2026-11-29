"""End-to-end tests through the Flask test client, in MOCK mode (no API calls)."""
import base64
import io
import json
import os
import tempfile
import unittest
import zipfile

os.environ["MOCK"] = "1"
os.environ["MOCK_DELAY"] = "0"
os.environ["DATA_DIR"] = tempfile.mkdtemp()

from PIL import Image  # noqa: E402

from cafstudio import config, create_app, store  # noqa: E402
from tests.test_caf import chart  # noqa: E402

config.MOCK, config.MOCK_DELAY, config.DATA_DIR = True, 0.0, os.environ["DATA_DIR"]
# The suite must not read the .env of the running study: it sets a key and two variants.
config.STUDY_KEY, config.MAX_VARIANTS = "", 3


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def mask_data_url(size, box):
    m = Image.new("RGBA", size, (255, 255, 255, 255))
    m.paste((0, 0, 0, 0), box)
    return "data:image/png;base64," + base64.b64encode(png_bytes(m)).decode()


class TestApp(unittest.TestCase):
    def setUp(self):
        self.c = create_app().test_client()

    def new_project(self, condition):
        r = self.c.post("/projects", data={"mockup": (io.BytesIO(png_bytes(chart())), "c.png"),
                                           "name": "Test", "condition": condition,
                                           "participant": "P00"},
                        content_type="multipart/form-data")
        self.assertEqual(r.status_code, 302)
        return r.headers["Location"].rsplit("/", 1)[-1]

    def post(self, pid, path, body):
        r = self.c.post(f"/api/p/{pid}{path}", json=body)
        return r.status_code, r.get_json()

    def test_caf_full_loop(self):
        pid = self.new_project("caf")
        self.assertEqual(self.c.get(f"/p/{pid}").status_code, 200)
        self.assertEqual(self.c.get(f"/u/{pid}").status_code, 200)
        st = self.c.get(f"/api/p/{pid}").get_json()
        self.assertTrue(st["elements"])
        code, lint = self.post(pid, "/lint", {"request": "Remove bar C"})
        self.assertIn("AVA-002", [w["rule"] for w in lint["warnings"]])
        code, prev = self.post(pid, "/preview", {"request": "Color bar B red", "targets": ["E2"]})
        self.assertIn("SPC-001", [c["rule"] for c in prev["clauses"]])
        code, out = self.post(pid, "/generate", {"request": "Color bar B red", "targets": ["E2"],
                                                 "n": 3, "mask": mask_data_url((400, 300),
                                                                               (100, 50, 200, 250))})
        self.assertEqual(code, 200, out)
        self.assertEqual(len(out["vids"]), 3)
        s = out["state"]
        self.assertEqual(s["variants"], out["vids"])
        v = s["versions"][out["vids"][0]]
        self.assertIn("checks", v)
        self.assertIn("Constraints", v["prompt"])
        self.assertEqual(sum(1 for x in out["vids"] if s["versions"][x].get("closest")), 1)
        # apply a fix on the first variant that has one
        with_fix = [x for x in out["vids"] if s["versions"][x]["proposals"]]
        to_accept = out["vids"][1]
        if with_fix:
            vid = with_fix[0]
            prop = s["versions"][vid]["proposals"][0]
            code, fx = self.post(pid, "/fix", {"vid": vid, "proposal": prop["id"]})
            self.assertEqual(code, 200, fx)
            self.assertEqual(fx["state"]["versions"][fx["vid"]]["kind"], "fix")
            self.assertIn(fx["vid"], fx["state"]["variants"])
            to_accept = fx["vid"]                  # a fix has no pending children
        code, s = self.post(pid, "/accept", {"vid": to_accept})
        self.assertEqual(s["current"], to_accept)
        self.assertEqual(s["variants"], [])
        code, s = self.post(pid, "/revert", {"vid": s["timeline"][0]})
        self.assertEqual(s["current"], s["timeline"][0])
        code, fb = self.post(pid, "/feedback", {"author": "user", "kind": "change",
                                                "comment": "make bar A green",
                                                "box": {"x": .1, "y": .2, "w": .2, "h": .5}})
        self.assertEqual(fb["status"], "open")
        code, fb2 = self.post(pid, f"/feedback/{fb['id']}", {"status": "done"})
        self.assertEqual(fb2["status"], "done")
        code, s = self.post(pid, "/approve", {"who": "user"})
        self.assertTrue(s["approved"])
        r = self.c.get(f"/api/p/{pid}/export")
        z = zipfile.ZipFile(io.BytesIO(r.data))
        self.assertEqual(sorted(z.namelist()), ["events.jsonl", "final.png", "history.json"])
        events = [json.loads(line)["type"] for line in
                  (store.project_dir(pid) / "events.jsonl").read_text().splitlines()]
        for e in ("project_created", "parsed", "generate", "checked", "accept", "revert",
                  "feedback", "approve"):
            self.assertIn(e, events)

    def test_baseline_hides_caf(self):
        pid = self.new_project("baseline")
        code, lint = self.post(pid, "/lint", {"request": "Remove bar C"})
        self.assertEqual(lint["warnings"], [])
        code, out = self.post(pid, "/generate", {"request": "Color bar B red", "n": 1})
        v = out["state"]["versions"][out["vids"][0]]
        self.assertNotIn("prompt", v)                      # nothing CAF reaches the browser
        self.assertNotIn("checks", v)
        st = store.load(pid)
        self.assertEqual(st["versions"][out["vids"][0]]["prompt"], "Color bar B red")
        self.assertIsNotNone(st["versions"][out["vids"][0]]["checks"])   # silent checks

    def test_errors(self):
        pid = self.new_project("caf")
        code, out = self.post(pid, "/generate", {"request": "  "})
        self.assertEqual(code, 400)
        code, out = self.post(pid, "/accept", {"vid": "nope"})
        self.assertEqual(code, 400)
        self.assertEqual(self.c.get("/api/p/unknown").status_code, 400)


class TestElementResync(unittest.TestCase):
    """The left panel follows the canvas: ids stay, what left the mockup is marked."""

    def test_reconcile_keeps_ids_and_reports_the_difference(self):
        from cafstudio import service
        old = [{"id": "E1", "type": "bar", "label": "Bar A", "position": "first from the left",
                "attributes": {"color": "#1E88E5"}},
               {"id": "E2", "type": "bar", "label": "Bar B", "position": "second from the left",
                "attributes": {"color": "#E53935"}},
               {"id": "E3", "type": "legend", "label": "Legend", "position": "top right",
                "attributes": {}}]
        new = [{"type": "bar", "label": "Bar A", "position": "first from the left",
                "attributes": {"color": "#8E24AA"}},
               {"type": "legend", "label": "Legend", "position": "top right",
                "attributes": {}},
               {"type": "label", "label": "Total", "position": "above the bars",
                "attributes": {"text": "Total"}}]
        els, sync = service.reconcile_elements(old, new)
        self.assertEqual([e["id"] for e in els], ["E1", "E3", "E4"])
        self.assertEqual(sync["changed"], ["E1"])          # same bar, new colour
        self.assertEqual(sync["added"], ["E4"])
        self.assertEqual([r["id"] for r in sync["removed"]], ["E2"])

    def test_accept_reparses_the_mockup(self):
        drift, mode = config.MOCK_PARSE_DRIFT, config.ELEMENTS_RESYNC
        config.MOCK_PARSE_DRIFT, config.ELEMENTS_RESYNC = True, "1"
        try:
            c = create_app().test_client()
            r = c.post("/projects", data={"mockup": (io.BytesIO(png_bytes(chart())), "c.png"),
                                          "name": "Resync", "condition": "caf",
                                          "participant": "T"})
            pid = r.headers["Location"].rstrip("/").split("/")[-1]
            before = [e["id"] for e in store.load(pid)["elements"]]
            out = json.loads(c.post(f"/api/p/{pid}/generate", json={"request": "Remove bar B",
                                                                   "n": 1}).data)
            st = json.loads(c.post(f"/api/p/{pid}/accept",
                                   json={"vid": out["vids"][0]}).data)
            self.assertIsNotNone(st["elements_sync"])
            kept = [e["id"] for e in st["elements"]]
            self.assertEqual(len(kept), len(set(kept)))    # no id handed out twice
            self.assertEqual(sorted(set(kept) - set(before)),
                             sorted(st["elements_sync"]["added"]))
            events = [json.loads(l) for l in
                      (store.project_dir(pid) / "events.jsonl").read_text().splitlines()]
            self.assertIn("elements_resync", [e["type"] for e in events])
        finally:
            config.MOCK_PARSE_DRIFT, config.ELEMENTS_RESYNC = drift, mode


if __name__ == "__main__":
    unittest.main()

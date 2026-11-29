"""Unit tests of the CAF engine (no network)."""
import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from cafstudio.caf import avoid, control, fix
from cafstudio.caf.rules import ALL, DEFAULT_CONTROL
from cafstudio.caf.taxonomy import CODES


def chart(color=(30, 136, 229), size=(400, 300)):
    im = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(im)
    for i in range(4):
        d.rectangle([40 + i * 80, 250 - 40 * (i + 1), 90 + i * 80, 250], fill=color)
    return im


class TestControl(unittest.TestCase):
    ELEMENTS = [{"id": "E2", "type": "bar", "label": "Bar B", "position": "second bar",
                 "attributes": {"color": "#E53935"}}]

    def test_default_rules_produce_constraints(self):
        out = control.build("Color bar B red", ["E2"], self.ELEMENTS)
        rules = [c["rule"] for c in out["clauses"]]
        self.assertIn("SPC-001", rules)
        self.assertIn("SPC-002", rules)
        self.assertIn("CNA-001", rules)
        self.assertIn("#E53935", out["prompt"])
        self.assertTrue(out["prompt"].startswith("Color bar B red"))

    def test_rules_can_be_switched_off(self):
        out = control.build("Color bar B red", ["E2"], self.ELEMENTS, rules=[])
        self.assertEqual(out["clauses"], [])
        self.assertEqual(out["prompt"], "Color bar B red")

    def test_hex_already_given_skips_cna(self):
        out = control.build("Color bar B #112233", ["E2"], self.ELEMENTS)
        self.assertNotIn("CNA-001", [c["rule"] for c in out["clauses"]])

    def test_mask_without_targets(self):
        out = control.build("Make this area green", [], [], has_mask=True)
        self.assertTrue(any("mask" in c["text"] for c in out["clauses"]))

    def test_color_names_longest_match(self):
        self.assertEqual(control.find_colors("use dark blue and red"), ["dark blue", "red"])

    def test_catalog(self):
        # 11 della tesi piu' CAP-005, la clausola di esecuzione aggiunta il 20 nov 2026.
        self.assertEqual(len([r for r in ALL.values() if r["mode"] == "control"]), 12)
        self.assertIn("CAP-005", DEFAULT_CONTROL)
        self.assertTrue(set(DEFAULT_CONTROL) <= set(ALL))


class TestAvoid(unittest.TestCase):
    def rules(self, text, legend=True):
        return [w["rule"] for w in avoid.lint(text, legend)]

    def test_vague_terms(self):
        self.assertIn("AVA-001", self.rules("Focus on the second bar"))
        self.assertIn("AVA-003", self.rules("Make it minimal"))
        self.assertIn("CBE-003", self.rules("Simplify the chart"))
        self.assertIn("CBE-001", self.rules("Color it like the other one"))

    def test_implicit_legend(self):
        self.assertIn("AVA-002", self.rules("Remove the bar of category C"))
        self.assertNotIn("AVA-002", self.rules("Remove bar C and update the legend accordingly"))
        self.assertNotIn("AVA-002", self.rules("Remove bar C", legend=False))

    def test_clean_request(self):
        self.assertEqual(self.rules("Color bar B #E53935 and keep the legend unchanged"), [])

    def test_no_false_match_inside_words(self):
        self.assertNotIn("AVA-001", self.rules("Set the somewhat-fixed axis title to 'Year'"))


class TestFix(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def save(self, im, name):
        p = self.tmp / name
        im.save(p)
        return p

    def test_noop_detected(self):
        a = self.save(chart(), "a.png")
        b = self.save(chart(), "b.png")
        px = fix.pixel_signals(a, b)
        flags = fix.detect(px, None)
        self.assertTrue(flags["NOACT"]["flag"])
        self.assertEqual(fix.accuracy_estimate(flags, None), 1)

    def test_change_and_size_mismatch(self):
        a = self.save(chart(), "a.png")
        b = self.save(chart((229, 57, 53), size=(420, 300)), "b.png")
        px = fix.pixel_signals(a, b)
        flags = fix.detect(px, {"families": {"LGND": {"flag": True, "evidence": "x"}}})
        self.assertFalse(flags["NOACT"]["flag"])
        self.assertTrue(flags["LAYOUT"]["flag"])
        props = fix.proposals(flags, "color bars red")
        rules = [(p["family"], p["rule"], p["kind"]) for p in props]
        self.assertIn(("LAYOUT", "VVC-001", "local"), rules)
        self.assertIn(("LGND", "RAC-001", "prompt"), rules)
        png = fix.normalize_canvas(b, [400, 300])
        self.assertEqual(Image.open(io.BytesIO(png)).size, (400, 300))

    def test_every_family_has_a_fix(self):
        self.assertEqual(set(fix.FIX_MAP), set(CODES))

    def test_lost_text(self):
        self.assertEqual(fix.lost_texts(["Sales", "2024", "A"], ["sales", "A"]), ["2024"])


if __name__ == "__main__":
    unittest.main()

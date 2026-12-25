"""Check the cell sampler against a private Rex server."""

from math import isfinite
import unittest
from unittest.mock import patch

from cells import run
from smoke import Lab


class CellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run()

    def test_pages_and_motion(self):
        pages = self.result["pages"]
        self.assertEqual([page["page"] for page in pages], list(range(1, 9)))
        for number, page in enumerate(pages, 1):
            with self.subTest(page=number):
                self.assertEqual(page["text"].splitlines()[0], f"P{number} #{5 * number}")
                self.assertTrue(isfinite(page["median_ms"]))
                self.assertTrue(isfinite(page["max_ms"]))
                self.assertGreater(page["median_ms"], 0)
                self.assertGreaterEqual(page["max_ms"], page["median_ms"])
                self.assertGreater(page["bytes"], 0)
                raw_vt = page["vt"].replace("<ESC>", "\x1b")
                self.assertEqual(page["bytes"], len(raw_vt.encode("utf-8")))
        self.assertIn("[x] [~] [ ]", pages[2]["text"])
        self.assertEqual(self.result["exercise"], {"selected": True, "moved": True})
        motion = self.result["motion"]
        self.assertIn("Select", motion["selected_text"].splitlines()[3])
        selected_row = motion["selected_vt"].splitlines()[3]
        self.assertIn("<ESC>[7m", selected_row)
        self.assertNotEqual(selected_row, pages[3]["vt"].splitlines()[3])
        self.assertIn("[~] 100%", motion["final_text"].splitlines()[5])
        self.assertEqual(motion["steps"], 4)
        self.assertEqual(motion["idle_requests"], 0)
        seen = [sample["step"] for sample in motion["observations"]]
        self.assertEqual(seen, sorted(set(seen)))
        self.assertEqual(seen[-1], 4)
        self.assertEqual(sorted([*seen, *motion["skipped"]]), [1, 2, 3, 4])
        self.assertIs(self.result["cleanup"], True)

    def test_styles(self):
        styles = self.result["report"]["styles"]
        style_ids = [f"S{number:02}" for number in range(1, 18)]
        self.assertEqual([style["id"] for style in styles], style_ids)
        effects = self.result["style_effects"]
        self.assertEqual(set(effects), set(style_ids))
        self.assertFalse(set(effects["S01"]["sgr"]) - {"0", "39", "49"})
        self.assertIn("48;2;32;64;96", effects["S05"]["sgr"])
        self.assertIn("9", effects["S10"]["sgr"])
        self.assertTrue({"1", "38;2;255;204;51", "48;2;32;64;96"} <= set(effects["S13"]["sgr"]))
        style_page = self.result["pages"][0]
        labels = [line.split()[0] for line in style_page["text"].splitlines()[1:18]]
        self.assertEqual(labels, style_ids)
        self.assertIn("<ESC>[9m", style_page["vt"].splitlines()[10])
        rgb_row = style_page["vt"].splitlines()[13]
        self.assertIn("38;2;255;204;51", rgb_row)
        self.assertIn("48;2;32;64;96", rgb_row)
        for style in styles:
            style_id = style["id"]
            with self.subTest(style=style_id):
                self.assertIn(style["status"], {"accepted", "rejected"})
                effect = effects[style_id]
                baseline = "S05" if style_id == "S17" else "S01"
                self.assertEqual(effect["baseline"], baseline)
                verdict = "unchanged" if effect["sgr"] == effects[baseline]["sgr"] else "changed"
                if style["status"] == "rejected":
                    verdict = "rejected"
                self.assertEqual(effect["verdict"], verdict)
        for style_id in ("S01", "S05", "S10", "S13"):
            style = styles[style_ids.index(style_id)]
            self.assertEqual(style["status"], "accepted")

    def test_geometry(self):
        geometry = self.result["report"]["geometry"]
        sizes = [(20, 24), (32, 24), (48, 24), (80, 24), (120, 24), (1, 1), (20, 1)]
        self.assertEqual([(frame["width"], frame["height"]) for frame in geometry], sizes)
        pending = "Compare the narrow display with the full width checklist"
        for frame in geometry:
            width, height, lines = frame["width"], frame["height"], frame["lines"]
            with self.subTest(width=width, height=height):
                self.assertEqual(len(lines), height)
                self.assertTrue(all(line.isascii() and len(line) <= width for line in lines))
                if height == 1:
                    self.assertEqual(lines, ["Unavailable"[:width]])
                    continue
                self.assertEqual(lines[:5], ["", "  Inset", "", "-" * width, ""])
                self.assertEqual(len(lines[5]), width)
                center = (width + 1) // 2 - 1
                self.assertEqual((lines[5][0], lines[5][center], lines[5][-1]), ("L", "C", "R"))
                self.assertEqual(lines[6:9], ["outer [inner]", "Z", pending[:width].rstrip()])
                wrapped = [line for line in lines[9:] if line]
                self.assertTrue(all(line.startswith("    ") for line in wrapped))
                self.assertEqual(" ".join(line.strip() for line in wrapped), pending)
                self.assertEqual(len(wrapped) > 1, width - 4 < len(pending))

    def test_symbols(self):
        symbols = self.result["report"]["symbols"]
        expected = [
            ("tick", "✓"), ("circles", "○●◔◑◕"), ("box", "┌─┐"), ("dots", "⠿"),
            ("bars", "▏▌█"), ("emoji", "🚀"), ("wide", "東京"), ("accent", "e\u0301"),
            ("rtl", "שלום"),
        ]
        self.assertEqual([(sample["label"], sample["text"]) for sample in symbols], expected)
        self.assertTrue(all(type(sample["width"]) is int and sample["width"] > 0
                            for sample in symbols))
        for (label, symbol), line in zip(expected, self.result["pages"][2]["text"].splitlines()[1:10]):
            self.assertTrue(line.startswith(f"{label} {symbol} "), line)

    def test_rasters(self):
        raster_pairs = set()
        for page in self.result["pages"][4:]:
            with self.subTest(page=page["page"]):
                self.assertEqual(page["text"].splitlines()[18], "50%")
                lines = page["vt"].splitlines()
                raster_pairs.add(tuple(lines[2:8] + lines[10:16]))
        self.assertEqual(len(raster_pairs), 4)
        loss = self.result["report"]["loss"]
        self.assertEqual(set(loss), {"5", "6", "7", "8"})
        for values in loss.values():
            self.assertEqual(len(values), 2)
            self.assertTrue(all(isfinite(value) and 0 <= value <= 255 for value in values))
        self.assertEqual(loss["7"][1], 0)
        self.assertGreater(loss["7"][0], 0)

    def test_stable_text_and_geometry(self):
        repeated = run()
        self.assertEqual([page["text"] for page in repeated["pages"]],
                         [page["text"] for page in self.result["pages"]])
        self.assertEqual(repeated["report"]["geometry"], self.result["report"]["geometry"])
        self.assertIs(repeated["cleanup"], True)


class FailureTests(unittest.TestCase):
    def test_capture_failure_stops_lab_and_removes_private_files(self):
        injected = RuntimeError("injected capture failure")
        stopped = []
        original_stop = Lab.stop

        def stop(lab):
            original_stop(lab)
            stopped.append(lab)

        with patch.object(Lab, "capture", side_effect=injected), patch.object(Lab, "stop", stop):
            with self.assertRaises(RuntimeError) as raised:
                run()
        self.assertIs(raised.exception, injected)
        self.assertEqual(len(stopped), 1)
        lab, = stopped
        self.assertIsNotNone(lab.server.poll())
        self.assertFalse(lab.root.exists())
        self.assertFalse((lab.root / "sock").exists())


if __name__ == "__main__":
    unittest.main()

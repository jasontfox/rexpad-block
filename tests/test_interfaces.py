import re
import unittest
from unittest.mock import patch

from interfaces import run
from smoke import Lab


CANDIDATES = set("""
image bitmap texture canvas pixels buffer bytes png draw_image place_image
kitty raw write blit clip region theme scale width height cell_width_px cell_height_px
""".split())
SIZE = {"columns": 26, "rows": 11, "cell_width_px": 10, "cell_height_px": 20}
CONTEXTS = {
    "config": {"rex", "tui"},
    "create": {"rex", "tui", "self"},
    "draw": {"rex", "tui", "self", "frame"},
    "key": {"rex", "tui", "self", "event"},
}


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.labs = []
        start = Lab.start

        def track_start(lab, *args, **kwargs):
            self.labs.append(lab)
            return start(lab, *args, **kwargs)

        patcher = patch.object(Lab, "start", track_start)
        patcher.start()
        self.addCleanup(patcher.stop)

    def assert_clean(self, expected_runs):
        self.assertEqual(len(self.labs), expected_runs)
        for lab in self.labs:
            self.assertIsNotNone(lab.server.poll())
            self.assertFalse(lab.root.exists())
            self.assertFalse((lab.root / "sock").exists())

    def assert_inventory(self, inventory):
        self.assertTrue({"direct", "index", "index_type", "dynamic"} <= inventory.keys())
        self.assertIsInstance(inventory["index_type"], str)
        for key in ("direct", "index"):
            entries = inventory[key]
            self.assertTrue(CANDIDATES <= entries.keys(), CANDIDATES - entries.keys())
            self.assertTrue(all(isinstance(value, str) for value in entries.values()))

    def assert_report(self, report):
        for context, objects in CONTEXTS.items():
            with self.subTest(context=context):
                self.assertTrue(objects <= report[context].keys())
                for name in objects:
                    inventory = report[context][name]
                    self.assert_inventory(inventory)
                    if name != "frame":
                        self.assertEqual(inventory["dynamic"], {})

        style = report["draw"]["tui"]
        self.assertIn("function", (style["direct"].get("style"), style["index"].get("style")))
        geometry = report["draw"]["frame"]["dynamic"]
        self.assertEqual(set(geometry), {"width", "height"})
        for value in geometry.values():
            self.assertIn(type(value), (int, float))
            self.assertGreater(value, 0)

        self.assertIn("PROBE-0", report["before"])
        self.assertNotIn("PROBE-1", report["before"])
        self.assertIn("PROBE-1", report["after"])
        self.assertNotIn("PROBE-0", report["after"])
        self.assertTrue(report["vt"])
        for entry in report["vt"]:
            self.assertRegex(entry, r"^[0-9;:]+$")
        self.assertTrue(any(re.search(r"(^|;)1(;|$)", entry) for entry in report["vt"]))
        self.assertTrue(any(re.search(r"38(?:;2;255;204;51|:2::?255:204:51)", entry)
                            for entry in report["vt"]))

        terminal = report["resize"]["terminal"]
        native = report["resize"]["native"]
        for result in (terminal, native):
            for point in ("before", "after"):
                self.assertEqual(set(result[point]), SIZE.keys())
                self.assertTrue(all(type(value) is int for value in result[point].values()))
        self.assertEqual(terminal["status"], "applied")
        self.assertEqual(terminal["after"], SIZE)
        self.assertIn(native["status"], ("conflict", "applied"))
        self.assertEqual(native["after"], native["before"] if native["status"] == "conflict" else SIZE)
        self.assertIs(report["cleanup"], True)

    def test_real_runs_are_repeatable_and_clean(self):
        first, second = run(), run()
        self.assert_clean(2)
        for report in (first, second):
            self.assert_report(report)
        for context, objects in CONTEXTS.items():
            for name in objects:
                for sample in ("direct", "index", "index_type"):
                    self.assertEqual(first[context][name][sample], second[context][name][sample])
        for key in ("vt", "before", "after"):
            self.assertEqual(first[key], second[key])

    def test_capture_failure_propagates_and_cleans_up(self):
        with patch.object(Lab, "capture", side_effect=RuntimeError("forced capture failure")) as capture:
            with self.assertRaisesRegex(RuntimeError, "forced capture failure"):
                run()
        capture.assert_called_once()
        self.assert_clean(1)


if __name__ == "__main__":
    unittest.main()

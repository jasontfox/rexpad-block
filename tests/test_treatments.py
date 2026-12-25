"""Verify checklist treatments against disposable native Rex servers."""

import re
import statistics
import unittest
from unittest.mock import patch

from smoke import Lab
from treatments import run


MODES = ("baseline", "quiet", "mark", "shade", "gap", "circle", "right", "indent",
         "restrained", "rich")
WIDTHS = ("20", "32", "48", "80", "120")
FULL_MODES = ("baseline", "restrained", "rich")
CHECKS = ("scroll", "follow", "active_change", "search", "cycle", "escape", "warning",
          "recovery")
BAR = re.compile(r"\[[#-]{5}\]")
UNSAFE = re.compile(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]")
SGR = re.compile(r"<ESC>\[([0-9;:]*)m")


class TreatmentTests(unittest.TestCase):
    def setUp(self):
        self.labs = []
        start = Lab.start

        def track_start(lab, *args, **kwargs):
            self.labs.append(lab)
            return start(lab, *args, **kwargs)

        patcher = patch.object(Lab, "start", track_start)
        patcher.start()
        self.addCleanup(patcher.stop)

    def assert_clean(self, runs):
        self.assertEqual(len(self.labs), runs)
        for lab in self.labs:
            self.assertIsNotNone(lab.server.poll())
            self.assertFalse(lab.root.exists())
            self.assertFalse((lab.root / "sock").exists())

    def assert_metrics(self, name, record):
        widths = record["widths"]
        self.assertEqual(set(widths), set(WIDTHS))
        for width, sample in widths.items():
            with self.subTest(width=width):
                self.assertEqual(set(sample), {"lines", "complete", "wrapped", "continuations"})
                lines = sample["lines"]
                self.assertIsInstance(lines, list)
                self.assertTrue(0 < len(lines) <= 12)
                for line in lines:
                    self.assertIsInstance(line, str)
                    self.assertNotRegex(line, UNSAFE)
                for key in ("complete", "wrapped", "continuations"):
                    self.assertIs(type(sample[key]), int)
                    self.assertGreaterEqual(sample[key], 0)
                self.assertLessEqual(sample["wrapped"], sample["continuations"])
                if name == "long":
                    self.assertTrue(0 < sample["complete"] < 45)
                    self.assertEqual(lines[-1], "...")
                else:
                    self.assertTrue(0 < sample["complete"] <= 4)
                    self.assertLessEqual(sample["wrapped"], 4)
        self.assertGreater(widths["20"]["continuations"], 0)
        if name == "short":
            self.assertEqual(widths["120"]["complete"], 4)
            self.assertEqual(widths["120"]["wrapped"], 0)
            self.assertEqual(widths["120"]["continuations"], 0)

    def assert_timing(self, timing):
        self.assertEqual(set(timing), {"samples_ms", "median_ms", "max_ms", "over_one_second",
                                       "vt_bytes"})
        samples = timing["samples_ms"]
        self.assertEqual(len(samples), 5)
        self.assertTrue(all(type(sample) in (int, float) and 0 < sample <= 5000
                            for sample in samples), samples)
        self.assertEqual(timing["median_ms"], statistics.median(samples))
        self.assertEqual(timing["max_ms"], max(samples))
        self.assertEqual(timing["over_one_second"], sum(sample > 1000 for sample in samples))
        self.assertIs(type(timing["vt_bytes"]), int)
        self.assertGreater(timing["vt_bytes"], 0)

    def test_treatments(self):
        report = run()
        self.assert_clean(len(MODES))
        self.assertIs(report["cleanup"], True)
        modes = report["modes"]
        self.assertEqual(tuple(modes), MODES)
        grid = modes["baseline"]["short"]["grid"]
        self.assertEqual((grid["columns"], grid["rows"]), (80, 24))
        for mode, samples in modes.items():
            with self.subTest(mode=mode):
                for name in ("short", "long"):
                    with self.subTest(feed=name):
                        record = samples[name]
                        self.assertEqual(record["grid"], grid)
                        self.assertNotRegex(record["text"], UNSAFE)
                        self.assertNotRegex(record["vt"], UNSAFE)
                        self.assertIn(f"{name}-0 Read notes", record["text"])
                        self.assertIn(f"{name}-0 Read notes", record["vt"])
                        self.assertTrue(SGR.search(record["vt"]))
                        self.assert_metrics(name, record)
                        for sample in record["widths"].values():
                            lines = sample["lines"]
                            self.assertIn("50%", next(line for line in lines if "Review" in line))
                            if name == "short":
                                self.assertIn("0%", next(line for line in lines if "Delivery" in line))
                            if mode in ("right", "restrained", "rich"):
                                self.assertFalse(any(BAR.search(line) for line in lines))
                        if name == "long":
                            wide = record["widths"]["80"]["lines"]
                            for title in ("Empty", "Pinned"):
                                self.assertIn("0%", next(line for line in wide if title in line))
                            for word in ("Cafe\u0301", "東京", "🚀", "שלום"):
                                self.assertIn(word, record["text"])
                if mode in FULL_MODES:
                    self.assert_timing(samples["timing"])
                    self.assertEqual(set(samples["checks"]), set(CHECKS))
                    for check in CHECKS:
                        self.assertIs(samples["checks"][check], True, check)

        short = {mode: modes[mode]["short"]["widths"]["32"]["lines"] for mode in MODES}
        narrow_long = modes["baseline"]["long"]["widths"]["20"]
        self.assertTrue(narrow_long["lines"][-2].startswith("[x] 1 Cafe\u0301"))
        self.assertEqual(narrow_long["complete"], 3)
        self.assertEqual(short["quiet"], short["baseline"])
        self.assertEqual(short["shade"], short["baseline"])
        self.assertEqual(short["gap"], short["baseline"][:-2] + [""] + short["baseline"][-2:])
        self.assertEqual(short["mark"], [line.replace("[~]", " > ") for line in short["baseline"]])
        self.assertIn("◑", short["circle"][0])
        self.assertIn("○", next(line for line in short["circle"] if "Delivery" in line))
        self.assertEqual(short["right"][0], "Review" + " " * 23 + "50%")
        for mode, markers in (("indent", "x>-"), ("restrained", "x>-"), ("rich", "✓▶○")):
            lines = short[mode]
            self.assertIn(f"{markers[0]} short-0 Read notes", lines)
            self.assertIn(f"{markers[1]} Check rendering", lines)
            self.assertTrue(any(line.startswith(f"{markers[2]} Compare") for line in lines))
            self.assertTrue(any(line.startswith("  ") and not line.startswith("   ") for line in lines))
            if mode != "indent":
                self.assertEqual(lines[lines.index(f"{markers[2]} Save evidence") - 2], "")

        for mode in ("quiet", "restrained", "rich"):
            done = next(line for line in modes[mode]["short"]["vt"].splitlines()
                        if "short-0 Read notes" in line)
            self.assertIn("<ESC>[2m", done, mode)
        for mode in ("shade", "rich"):
            active = next(line for line in modes[mode]["short"]["vt"].splitlines()
                          if "Check rendering" in line)
            self.assertRegex(active, r"38(?:;2;255;204;51|:2::?255:204:51)")
            self.assertRegex(active, r"48(?:;2;32;64;96|:2::?32:64:96)")

    def test_capture_failure_propagates_and_cleans_up(self):
        with patch.object(Lab, "capture", side_effect=RuntimeError("forced capture failure")) as capture:
            with self.assertRaisesRegex(RuntimeError, "forced capture failure"):
                run()
        capture.assert_called_once()
        self.assert_clean(1)


if __name__ == "__main__":
    unittest.main()

"""Verify image route reports and cleanup on private Rex servers."""

import hashlib
import json
from pathlib import Path
import re
import struct
import unittest
from unittest.mock import patch
import zlib

from graphics_fixtures import pattern
from image_routes import run as run_viewer
from kitty_routes import png, run as run_terminal
from smoke import Lab, SOURCE


NATIVE_NAMES = set("image image_clipped draw_image bitmap texture canvas place_image pixels kitty".split())
NATIVE_FIELDS = {"size", "alpha", "scaling", "replacement", "invalidation", "lifetime"}


class PNGTests(unittest.TestCase):
    def test_fixture_png_chunks_and_rgba(self):
        for name in ("A", "B"):
            for counter in (0, 1):
                with self.subTest(name=name, counter=counter):
                    self.assert_png(name, counter)

    def assert_png(self, name, counter):
        image = png(name, counter)
        self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
        chunks = []
        offset = 8
        while offset < len(image):
            self.assertGreaterEqual(len(image) - offset, 12)
            length, kind = struct.unpack_from(">I4s", image, offset)
            payload_end = offset + 8 + length
            self.assertLessEqual(payload_end + 4, len(image))
            payload = image[offset + 8:payload_end]
            crc, = struct.unpack_from(">I", image, payload_end)
            self.assertEqual(crc, zlib.crc32(kind + payload))
            chunks.append((kind, payload))
            offset = payload_end + 4

        self.assertEqual([kind for kind, _ in chunks], [b"IHDR", b"IDAT", b"IEND"])
        self.assertEqual(struct.unpack(">IIBBBBB", chunks[0][1]), (32, 24, 8, 6, 0, 0, 0))
        self.assertEqual(chunks[-1][1], b"")

        pixels = pattern(name, counter)
        expected = b"".join(b"\0" + pixels[start:start + 128]
                            for start in range(0, len(pixels), 128))
        inflater = zlib.decompressobj()
        self.assertEqual(inflater.decompress(chunks[1][1]) + inflater.flush(), expected)
        self.assertTrue(inflater.eof)
        self.assertEqual(inflater.unused_data, b"")


class ImageRoutesTests(unittest.TestCase):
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

    def assert_report(self, report):
        self.assertIs(report["cleanup"], True)
        updates = report["updates"]
        self.assertEqual(updates["count"], 100)
        self.assertEqual(updates["peer_checks"], 100)
        self.assertIs(updates["survivor"], True)
        for point in ("first", "last"):
            observations = updates[point]
            self.assertEqual(set(observations), {"A", "B"})
            for observation in observations.values():
                self.assertIsInstance(observation, str)
                self.assertTrue(observation.strip())
        self.assertEqual(json.loads(json.dumps(report, allow_nan=False)), report)
        self.assert_sanitized(report)
        memory = report["memory"]
        self.assertEqual(set(memory), {"baseline", "after_updates", "after_close"})
        for rss in memory.values():
            self.assertIs(type(rss), int)
            self.assertGreater(rss, 0)

    def assert_sanitized(self, value):
        if isinstance(value, dict):
            for key, item in value.items():
                self.assert_sanitized(key)
                self.assert_sanitized(item)
        elif isinstance(value, list):
            for item in value:
                self.assert_sanitized(item)
        elif isinstance(value, str):
            self.assertIsNone(re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", value))
            for path in (Path.home(), SOURCE, *(lab.root for lab in self.labs)):
                self.assertNotIn(str(path), value)
            self.assertNotRegex(value, r"(?:/home/|/Users/|/root/|[A-Za-z]:\\Users\\)")

    def test_terminal_route(self):
        report = run_terminal()
        self.assert_clean(1)
        self.assertEqual(set(report), {"control", "updates", "memory", "cleanup"})
        self.assert_report(report)
        control = report["control"]
        self.assertTrue({"query", "rgb", "rgba", "png", "crop", "replace",
                         "delete_check", "render"} <= control.keys())
        for reply in ("query", "rgb", "placement", "replace", "replace_place"):
            self.assertEqual(control[reply], "OK")
        self.assertRegex(control["delete_check"], r"^E[A-Z0-9_]+$")
        self.assertEqual(control["replies"]["delete_check"],
                         {"i": 7, "p": 3, "code": control["delete_check"]})
        updates = report["updates"]
        self.assertEqual(updates["first"], {"A": "A-1", "B": "B-0"})
        self.assertEqual(updates["last"], {"A": "A-50", "B": "B-49"})
        self.assertEqual(updates["reload"], "continuous")
        self.assertEqual(len(updates["updates"]), 100)
        successful = 0
        for index, record in enumerate(updates["updates"]):
            role, sequence = ("A", index // 2 + 1) if index % 2 == 0 else ("B", index // 2)
            self.assertEqual((record["pane"], record["sequence"]), (role, sequence))
            self.assertEqual(record["sha256"],
                             hashlib.sha256(pattern(role, sequence % 2)).hexdigest())
            successful += record["upload"]["code"] == record["placement"]["code"] == "OK"
        self.assertEqual(updates["successful"], successful)
        for operation in ("upload", "placement"):
            self.assertEqual(updates["survivor_reply"][operation]["code"], "OK")

    def test_viewer_and_lua_routes(self):
        report = run_viewer()
        self.assert_clean(1)
        self.assertEqual(set(report), {"lua", "native", "viewer", "updates", "render", "memory", "cleanup"})
        self.assert_report(report)
        lua = report["lua"]
        self.assertIs(lua["before"], True)
        self.assertIs(lua["after"], True)
        self.assertIn("BEFORE", lua["capture"])
        self.assertIn("AFTER", lua["capture"])
        self.assertIs(lua["command_text_survived"],
                      "Ga=t,f=24,s=1,v=1,i=23,q=2;/wAA" in lua["capture"])
        self.assertEqual(lua["portable"]["rows"],
                         ["50% ◐ Check rendering", "○     Check rendering", "50% * Check rendering"])
        self.assertEqual(set(report["render"]), {"180", "520"})
        for width, samples in report["render"].items():
            self.assertEqual(len(samples), 5)
            for sample in samples:
                self.assertEqual(sample["width"], int(width) * 2)
                self.assertIs(type(sample["height"]), int)
                self.assertGreater(sample["height"], 0)
                self.assertEqual(sample["height"], samples[0]["height"])
                self.assertGreater(sample["elapsed_ms"], 0)
        native = report["native"]
        self.assertEqual(native["status"], "no verified binding")
        self.assertEqual(native["fields"], dict.fromkeys(NATIVE_FIELDS, "untested"))
        self.assertEqual(set(native["inventory"]), {"rex", "tui", "frame"})
        for inventory in native["inventory"].values():
            self.assertEqual(set(inventory), NATIVE_NAMES)
            for entry in inventory.values():
                self.assertIn(entry["access"], {"direct", "visible-index", "unavailable"})
                self.assertNotEqual(entry["type"], "function")
        for key in ("access", "gap", "retest"):
            self.assertTrue(native[key])
        self.assertIn("visible index", native["access"])
        self.assertIn("hidden entries untested", native["access"])
        self.assertGreater(native["previous_inventory_entries_matched"], 0)

        viewer = report["viewer"]
        lifecycle = viewer["lifecycle"]
        self.assertEqual(lifecycle["file_reload_identity"], "continued")
        self.assertEqual(set(lifecycle["config_reload"]), {"A", "B"})
        self.assertTrue(all(result == "continued" or result.startswith("recreated; verified ")
                            for result in lifecycle["config_reload"].values()))
        self.assertIs(lifecycle["neighbor_reopened"], True)
        self.assertIs(lifecycle["reopened_closed"], True)
        self.assertEqual(set(lifecycle["fresh_cli"]), {"A", "B"})
        generated = report["render"]["520"][-1]
        rendered_dimensions = f'{generated["width"]} x {generated["height"]}'
        self.assertEqual(viewer["generated"]["header"], f"rexpad-render.png image {rendered_dimensions}")
        sentinel = viewer["dimension_sentinel"]
        self.assertEqual(sentinel["after_reload"], f"pattern-A.png image {rendered_dimensions}")
        self.assertEqual(sentinel["restored"], "pattern-A.png image 32 x 24")
        for header, stale in (("after_replace", "immediately_stale"),
                              ("after_one_second", "stale_after_one_second")):
            self.assertIn(sentinel[header], (sentinel["restored"], sentinel["after_reload"]))
            self.assertIs(sentinel[stale], sentinel[header] == sentinel["restored"])
        self.assertEqual(viewer["client_pixels"], "untested")
        self.assertEqual(set(viewer["stages"]), {"initial", "atomic_replace", "file_reload",
                                                "focus", "config_reload", "neighbor_closed",
                                                "neighbor_reopened"})

        updates = report["updates"]
        self.assertEqual(updates["capture_changes"] + updates["capture_unchanged"], 100)
        self.assertEqual(updates["observed_pixel_refresh"], "unknown")
        for point in ("first", "last", "last_file_digests"):
            digests = updates[point]
            self.assertEqual(set(digests), {"A", "B"})
            self.assertNotEqual(digests["A"], digests["B"])
            for digest in digests.values():
                self.assertRegex(digest, r"^[a-f0-9]{64}$")

    def test_terminal_capture_failure_cleans_up(self):
        self.assert_capture_failure(run_terminal)

    def test_viewer_capture_failure_cleans_up(self):
        self.assert_capture_failure(run_viewer)

    def assert_capture_failure(self, run):
        with patch.object(Lab, "capture", side_effect=RuntimeError("forced capture failure")) as capture:
            with self.assertRaisesRegex(RuntimeError, "forced capture failure"):
                run()
        capture.assert_called_once()
        self.assert_clean(1)


if __name__ == "__main__":
    unittest.main()

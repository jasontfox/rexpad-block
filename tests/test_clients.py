"""Check private client review lifecycle and saved performance measurements."""

import json
import math
from pathlib import Path
import re
import statistics
import unittest
from unittest.mock import patch

from smoke import KIND, snapshot
from viewer import (blocks, check_log, has, highlighted, keypress, on_start,
                    production_lab)


PERF_REPORT = Path(__file__).resolve().parents[1] / "docs/graphics/client-perf.json"
STYLES = {
    "Current": ("[x]", "[~]", "[ ]"),
    "Restrained": ("x", ">", "-"),
    "Rich": ("✓", "▶", "○"),
    "Plain": ("x", ">", "-"),
    "Split Current": ("[x]", "[~]", "[ ]"),
    "Split Restrained": ("x", ">", "-"),
}
DIM = re.compile(r"\x1b\[(?:[0-9]+;)*2(?:;[0-9]+)*m")
BOLD = re.compile(r"\x1b\[(?:[0-9]+;)*1(?:;[0-9]+)*m")
FOREGROUND = re.compile(r"38(?:;2;255;204;51|:2::?255:204:51)")
BACKGROUND = re.compile(r"48(?:;2;32;64;96|:2::?32:64:96)")
SEARCH_FOOTER = re.compile(r"\b1/([1-9][0-9]*) notes\b")


def capture_vt(lab, pane):
    return lab.rx("block", "capture", *lab.target(pane), "--format=vt", "--trim")


class ReviewTests(unittest.TestCase):
    def assert_reference(self, lab, pane):
        self.assertIn(pane[2], {row["block_id"] for row in blocks(lab, pane[0])})
        self.assertEqual(lab.info(pane)["list"], "original")
        has(lab, pane, "[ ] Original notes")
        self.assert_search(lab, pane)
        keypress(lab, pane, "escape")

    def assert_search(self, lab, pane, matches=1):
        keypress(lab, pane, "ctrl+f", "n", "o", "t", "e", "s")
        frame = has(lab, pane, f"1/{matches} notes")
        self.assertEqual(int(SEARCH_FOOTER.search(frame)[1]), matches)
        self.assertEqual(highlighted(lab, pane), "notes")

    def assert_styles(self, lab, panes, pending):
        for label, pane in panes.items():
            with self.subTest(window=label):
                done, active, waiting = STYLES[label]
                text = has(lab, pane, f"{done} Read notes", f"{active} Check rendering",
                           f"{waiting} {pending[:20]}")
                heading = next(line for line in text.splitlines() if "Review" in line)
                if label in ("Current", "Split Current"):
                    self.assertRegex(heading, r"^\d+% \[[#-]{5}\] Review")
                else:
                    self.assertRegex(heading, r"Review +\d+%$")
                vt = capture_vt(lab, pane)
                heading = next(line for line in vt.splitlines() if "Review" in line)
                done_row = next(line for line in vt.splitlines() if "Read notes" in line)
                active_row = next(line for line in vt.splitlines() if "Check rendering" in line)
                self.assertRegex(heading, BOLD)
                self.assertRegex(active_row, BOLD)
                if label in ("Restrained", "Rich", "Split Restrained"):
                    self.assertRegex(done_row, DIM)
                else:
                    self.assertNotRegex(done_row, DIM)
                if label == "Rich":
                    self.assertRegex(active_row, FOREGROUND)
                    self.assertRegex(active_row, BACKGROUND)
                else:
                    self.assertNotRegex(active_row, r"(?:38|48)[;:]2[;:]")

    def assert_identities(self, lab, session, panes):
        rows = blocks(lab, session)
        self.assertCountEqual([row["block_id"] for row in rows],
                              [pane[2] for pane in panes.values()])
        windows = json.loads(lab.rx("window", "list", "-s", session, "--json"))["windows"]
        self.assertEqual(len(windows), 5)
        by_block = {row["block_id"]: row for row in rows}
        for label, pane in panes.items():
            window = label
            flavor = label
            if label.startswith("Split "):
                window, flavor = label.split()
            row = by_block[pane[2]]
            self.assertEqual(row["flavor"], f"local.graphicsreview.{flavor.lower()}")
            self.assertEqual(row["window_id"], next(
                item["window_id"] for item in windows if item["label"] == window))

    def test_private_review_lifecycle(self):
        from client_review import change, cleanup, collect, setup

        with production_lab() as lab:
            baseline = lab.config.read_bytes()
            reference_module = lab.module.read_bytes()
            lab.write(snapshot("Original", ("Original notes",)), key="original")
            original = lab.pane(key="original")
            self.assert_reference(lab, original)
            manifest = setup(lab)
            try:
                self.assertEqual(set(manifest["blocks"]), set(STYLES))
                session = manifest["session"]
                panes = {label: (session, None, ident)
                         for label, ident in manifest["blocks"].items()}
                writer = lab.folder / f'{manifest["list"]}.json'
                fixture = writer.read_bytes()
                items = [item for group in json.loads(fixture)["groups"] for item in group["items"]]
                self.assertGreaterEqual(len(items), 30)
                pending = next(item["text"] for item in items if item["status"] == "pending")
                matches = sum(bool(re.search(r"n.*o.*t.*e.*s", item["text"], re.I))
                              for item in items)
                self.assertGreater(matches, 1)
                self.assertEqual(writer.stat().st_mode & 0o777, 0o600)
                self.assert_identities(lab, session, panes)
                self.assert_reference(lab, original)
                self.assert_styles(lab, panes, pending)
                captures = collect(lab)
                self.assertEqual(set(captures), set(STYLES))
                for frames in captures.values():
                    self.assertEqual(set(frames), {"text", "vt", "html"})
                    for frame in frames.values():
                        self.assertIn("Check rendering", frame)

                plain = panes["Plain"]
                self.assert_search(lab, plain, matches)
                keypress(lab, plain, "enter", "n")
                has(lab, plain, f"2/{matches} notes")
                self.assertEqual(highlighted(lab, plain), "notes")
                keypress(lab, plain, "escape")
                keypress(lab, plain, "end")
                has(lab, plain, items[-1]["text"], absent=("Check rendering", "Read notes"))
                keypress(lab, plain, "f")
                has(lab, plain, "> Check rendering")

                change(lab, "update")
                for pane in panes.values():
                    has(lab, pane, "FINAL ACTIVE", absent=("Read notes",))
                change(lab, "warn")
                for pane in panes.values():
                    has(lab, pane, "Unavailable", "FINAL ACTIVE")
                    self.assertEqual(lab.info(pane)["status"], "unavailable")
                change(lab, "restore")
                self.assertEqual(writer.read_bytes(), fixture)
                for pane in panes.values():
                    has(lab, pane, "Check rendering", absent=("Unavailable", "FINAL ACTIVE"))
                    self.assertEqual(lab.info(pane)["status"], "ready")

                self.assert_search(lab, plain, matches)
                module = lab.root / "graphicsreview.lua"
                installed = module.read_bytes()
                try:
                    module.write_bytes(installed + b"\n-- private reload check\n")
                    lab.rx("config", "reload")
                    has(lab, plain, "Check rendering", absent=(f"/{matches} notes",))
                    self.assert_identities(lab, session, panes)
                    self.assert_reference(lab, original)
                    self.assert_search(lab, plain, matches)
                finally:
                    module.write_bytes(installed)

                before_restart = lab.server
                lab.stop()
                self.assertEqual(before_restart.returncode, 0)
                check_log(lab)
                on_start(lab)
                self.assertNotEqual(lab.server.pid, before_restart.pid)
                self.assert_styles(lab, panes, pending)
                has(lab, plain, "Check rendering", absent=(f"/{matches} notes",))
                self.assert_identities(lab, session, panes)
                for pane in panes.values():
                    info = lab.info(pane)
                    self.assertEqual(info["list"], manifest["list"])
                    self.assertEqual(info["state_home"], str(lab.writer))
                self.assert_reference(lab, original)
            finally:
                cleanup(lab)
            self.assertEqual(lab.config.read_bytes(), baseline)
            self.assertEqual(lab.module.read_bytes(), reference_module)
            self.assertFalse(writer.exists())
            self.assertFalse(module.exists())
            self.assertFalse((lab.root / "manifest.json").exists())
            sessions = json.loads(lab.rx("session", "list", "--json"))["sessions"]
            self.assertNotIn(session, {item["session_id"] for item in sessions})
            self.assertNotIn("local.graphicsreview.", lab.rx("block", "types"))
            self.assertIn(str(lab.module), lab.rx("config", "check", str(lab.config)))
            self.assertRegex(lab.rx("block", "types"), rf"{re.escape(KIND)}[^\n]*\bavailable\b")
            self.assert_reference(lab, original)

    def test_module_collision_preserves_existing_state(self):
        from client_review import setup

        with production_lab() as lab:
            baseline = lab.config.read_bytes()
            module = lab.root / "graphicsreview.lua"
            module.write_text("-- pre-existing module\n")
            writer_entries = set(lab.folder.iterdir())
            with self.assertRaises(RuntimeError):
                setup(lab)
            self.assertEqual(lab.config.read_bytes(), baseline)
            self.assertEqual(module.read_text(), "-- pre-existing module\n")
            self.assertEqual(set(lab.folder.iterdir()), writer_entries)
            self.assertNotIn("local.graphicsreview.", lab.rx("block", "types"))

    def test_live_adapter_reference_keys_on_private_socket(self):
        from client_review import Live

        with production_lab() as lab:
            lab.write(snapshot("Original", ("Original notes", "Other notes")))
            pane = lab.pane()
            has(lab, pane, "Original notes")
            # Bypass the constructor's shared-server context lookup.
            adapter = object.__new__(Live)
            adapter.socket = lab.rex[2]
            keypress(adapter, pane, "ctrl+f", "n", "o", "t", "e", "s", "enter")
            has(lab, pane, "1/2 notes")
            keypress(adapter, pane, "n")
            has(lab, pane, "2/2 notes", absent=("1/2 notes",))
            self.assertEqual(highlighted(lab, pane), "notes")

    def test_failed_registration_rolls_back_and_keeps_config_edit(self):
        from client_review import ReviewError, reference, setup

        with production_lab() as lab:
            baseline = lab.config.read_bytes()
            lab.config.chmod(0o640)
            comment = b"-- concurrent config edit\n"
            lab.write(snapshot("Original", ("Original notes",)), key="original")
            original = lab.pane(key="original")
            writer_entries = set(lab.folder.iterdir())

            def fail_first_reference(adapter, manifest):
                if reference_check.call_count == 1:
                    self.assertIn("local.graphicsreview.", lab.rx("block", "types"))
                    with lab.config.open("ab") as config:
                        config.write(comment)
                    raise ReviewError("Injected reference failure")
                return reference(adapter, manifest)

            with patch("client_review.reference", side_effect=fail_first_reference) as reference_check:
                with self.assertRaisesRegex(ReviewError, "Injected reference failure"):
                    setup(lab)
            self.assertEqual(reference_check.call_count, 2)
            self.assertEqual(lab.config.read_bytes(), baseline + comment)
            self.assertEqual(lab.config.stat().st_mode & 0o777, 0o640)
            self.assertEqual(set(lab.folder.iterdir()), writer_entries)
            self.assertFalse((lab.root / "graphicsreview.lua").exists())
            self.assertFalse((lab.root / "manifest.json").exists())
            self.assertNotIn("Rexpad Graphics", lab.rx("session", "list", "--json"))
            self.assertNotIn("local.graphicsreview.", lab.rx("block", "types"))
            self.assert_reference(lab, original)


class TimingTests(unittest.TestCase):
    def assert_summary(self, record):
        samples = record["samples_ms"]
        self.assertEqual(len(samples), 30)
        for sample in samples:
            self.assertIn(type(sample), (int, float))
            self.assertTrue(math.isfinite(sample))
            self.assertGreaterEqual(sample, 0)
        self.assertEqual(record["median_ms"], statistics.median(samples))
        self.assertEqual(record["p95_ms"], sorted(samples)[28])
        self.assertEqual(record["max_ms"], max(samples))
        self.assertIs(type(record["at_least_1000"]), int)
        self.assertEqual(record["at_least_1000"], sum(sample >= 1000 for sample in samples))

    @unittest.skipUnless(PERF_REPORT.is_file(), "run client_perf.py to create the timing report")
    def test_saved_performance_evidence(self):
        report = json.loads(PERF_REPORT.read_bytes())
        self.assertIs(report["cleanup"], True)
        conditions = report["conditions"]
        self.assertEqual(set(conditions),
                         {f"{mode}-{count}" for mode in ("baseline", "restrained", "rich")
                          for count in (1, 8)})
        phases = {"before_open", "idle_start", "idle_end", "active_end", "closed",
                  "cycle_1_open", "cycle_1_closed", "cycle_2_open", "cycle_2_closed"}
        for name, record in conditions.items():
            with self.subTest(condition=name):
                for metric in ("rpc", "capture"):
                    self.assert_summary(record[metric])
                self.assertEqual(len(record["vt_bytes"]), 30)
                for count in record["vt_bytes"]:
                    self.assertIs(type(count), int)
                    self.assertGreater(count, 0)
                for metric in ("idle_redraws", "active_redraws"):
                    deltas = record[metric]
                    self.assertEqual(len(deltas), int(name.rsplit("-", 1)[1]))
                    for delta in deltas:
                        self.assertIs(type(delta), int)
                        self.assertGreaterEqual(delta, 0)
                self.assertIsInstance(record["flags"], list)
                self.assertTrue(all(isinstance(flag, str) for flag in record["flags"]))
                for metric in ("rpc", "capture"):
                    if record[metric]["p95_ms"] >= 1000:
                        self.assertIn(f"{metric} p95 reached 1000 ms", record["flags"])
                if any(record["idle_redraws"]):
                    self.assertIn("Idle explicit redraw requests", record["flags"])
                if any(delta != 30 for delta in record["active_redraws"]):
                    self.assertIn("Unexpected active explicit redraw count", record["flags"])
                readings = record["resources"]["phases"]
                self.assertEqual(set(readings), phases)
                for phase in readings.values():
                    for process in ("server", "helpers"):
                        self.assertTrue(math.isfinite(phase[process]["cpu_seconds"]))
                        self.assertGreaterEqual(phase[process]["cpu_seconds"], 0)
                        self.assertIs(type(phase[process]["rss_bytes"]), int)
                        self.assertGreaterEqual(phase[process]["rss_bytes"], 0)
                    for metric in ("count", "launches_lower_bound"):
                        self.assertIs(type(phase["helpers"][metric]), int)
                        self.assertGreaterEqual(phase["helpers"][metric], 0)
                for name in ("closed", "cycle_1_closed", "cycle_2_closed"):
                    survivors = readings[name]["helpers"]["survivors"]
                    self.assertIs(type(survivors), int)
                    self.assertGreaterEqual(survivors, 0)
                    if survivors:
                        self.assertIn(f"Additional helper processes after {name}", record["flags"])


if __name__ == "__main__":
    unittest.main()

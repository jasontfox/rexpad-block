import base64
import textwrap
import unittest

from graphics_fixtures import feed, packet, pattern


class FeedTests(unittest.TestCase):
    def test_shared_review_items_and_ids(self):
        for name, group_count, item_count in (("short", 2, 4), ("long", 3, 45)):
            for counter in (0, 1):
                with self.subTest(name=name, counter=counter):
                    records = feed(name, counter)
                    self.assertEqual(set(records), {"groups", "next_id"})
                    groups = records["groups"]
                    self.assertEqual(len(groups), group_count)
                    items = [item for group in groups for item in group["items"]]
                    self.assertEqual(records["next_id"], item_count + 1)
                    self.assertEqual([item["id"] for item in items], list(range(1, item_count + 1)))
                    self.assertTrue(all(type(item["id"]) is int for item in items))
                    self.assertEqual(groups[0], {
                        "title": "Review",
                        "items": [
                            {"id": 1, "status": "done", "text": f"{name}-{counter} Read notes"},
                            {"id": 2, "status": "active", "text": "Check rendering"},
                            {"id": 3, "status": "pending",
                             "text": "Compare the narrow display with the full width checklist"},
                        ],
                    })
                    self.assertEqual(len(textwrap.wrap(items[2]["text"], width=32)), 2)

    def test_short_delivery_and_long_pinned_unicode(self):
        self.assertEqual(feed("short", 0)["groups"][1], {
            "title": "Delivery",
            "items": [{"id": 4, "status": "pending", "text": "Save evidence"}],
        })
        empty, pinned = feed("long", 0)["groups"][1:]
        self.assertEqual(empty, {"title": "Empty", "items": []})
        self.assertEqual(pinned, {
            "title": "Pinned",
            "progress": 0,
            "items": [
                {"id": number + 3, "status": "done" if number % 2 else "pending",
                 "text": f"{number} " + "Cafe\u0301 東京 🚀 שלום " * 4}
                for number in range(1, 43)
            ],
        })

    def test_counter_changes_only_the_first_label_and_feeds_are_fresh(self):
        for name in ("short", "long"):
            with self.subTest(name=name):
                initial = feed(name, 0)
                updated = feed(name, 1)
                updated["groups"][0]["items"][0]["text"] = f"{name}-0 Read notes"
                self.assertEqual(updated, initial)
                initial["groups"][0]["items"].clear()
                self.assertEqual(feed(name, 0), updated)


class PatternTests(unittest.TestCase):
    def test_pixels(self):
        white = bytes((255, 255, 255, 255))
        transparent = bytes(4)
        green = bytes((0, 255, 0, 255))
        glyphs = (
            (2, 2, ("010", "110", "010", "010", "111")),
            (27, 2, ("111", "001", "111", "100", "111")),
            (27, 17, ("111", "001", "111", "001", "111")),
            (2, 17, ("101", "101", "111", "001", "001")),
        )
        white_pixels = {
            (x, y) for y in range(24) for x in range(32)
            if x in (0, 31) or y in (0, 23)
        }
        white_pixels.update(
            (left + x, top + y) for left, top, rows in glyphs
            for y, row in enumerate(rows) for x, value in enumerate(row) if value == "1"
        )

        for name, interior in (("A", bytes((255, 0, 0, 255))), ("B", bytes((0, 0, 255, 255)))):
            for counter in (0, 1):
                with self.subTest(name=name, counter=counter):
                    raw = pattern(name, counter)
                    self.assertIsInstance(raw, bytes)
                    self.assertEqual(len(raw), 32 * 24 * 4)
                    expected = dict.fromkeys(white_pixels, white)
                    expected[15, 12] = transparent
                    if counter == 1:
                        expected[16, 12] = green
                    for y in range(24):
                        for x in range(32):
                            start = (y * 32 + x) * 4
                            self.assertEqual(raw[start:start + 4], expected.get((x, y), interior),
                                             msg=f"pixel ({x}, {y})")

    def test_packet_contains_one_transmit_and_display_command(self):
        for name in ("A", "B"):
            for counter in (0, 1):
                with self.subTest(name=name, counter=counter):
                    command, terminator, marker = packet(name, counter).partition(b"\x1b\\")
                    self.assertEqual(terminator, b"\x1b\\")
                    self.assertEqual(marker, f"{name}-{counter}\r\n".encode("ascii"))
                    header, separator, payload = command.partition(b";")
                    self.assertEqual(header, b"\x1b_Ga=T,f=32,s=32,v=24,i=7,q=2")
                    self.assertEqual(separator, b";")
                    self.assertEqual(len(payload), 4096)
                    self.assertEqual(base64.b64decode(payload, validate=True), pattern(name, counter))


if __name__ == "__main__":
    unittest.main()

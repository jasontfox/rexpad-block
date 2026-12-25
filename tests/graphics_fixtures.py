"""Synthetic checklist and Kitty terminal fixtures for the graphics controls."""

import argparse
import base64
from pathlib import Path
import sys
import time


WIDTH = 32
HEIGHT = 24
WHITE = bytes((255, 255, 255, 255))
COLORS = {"A": bytes((255, 0, 0, 255)), "B": bytes((0, 0, 255, 255))}
CORNERS = (
    (2, 2, (2, 6, 2, 2, 7)),
    (27, 2, (7, 1, 7, 4, 7)),
    (27, 17, (7, 1, 7, 1, 7)),
    (2, 17, (5, 5, 7, 1, 1)),
)


def feed(name, counter):
    if name not in ("short", "long"):
        raise ValueError(f"Unknown checklist fixture {name!r}")
    groups = [{
        "title": "Review",
        "items": [
            {"id": 1, "status": "done", "text": f"{name}-{counter} Read notes"},
            {"id": 2, "status": "active", "text": "Check rendering"},
            {
                "id": 3,
                "status": "pending",
                "text": "Compare the narrow display with the full width checklist",
            },
        ],
    }]
    if name == "short":
        groups.append({
            "title": "Delivery",
            "items": [{"id": 4, "status": "pending", "text": "Save evidence"}],
        })
    else:
        groups.extend((
            {"title": "Empty", "items": []},
            {
                "title": "Pinned",
                "progress": 0,
                "items": [
                    {
                        "id": number + 3,
                        "status": "done" if number % 2 else "pending",
                        "text": f"{number} " + "Cafe\u0301 東京 🚀 שלום " * 4,
                    }
                    for number in range(1, 43)
                ],
            },
        ))
    return {
        "next_id": 1 + sum(len(group["items"]) for group in groups),
        "groups": groups,
    }


def pattern(name, counter):
    pixels = bytearray(COLORS[name] * (WIDTH * HEIGHT))

    def set_pixel(x, y, color):
        offset = 4 * (y * WIDTH + x)
        pixels[offset:offset + 4] = color

    for x in range(WIDTH):
        set_pixel(x, 0, WHITE)
        set_pixel(x, HEIGHT - 1, WHITE)
    for y in range(1, HEIGHT - 1):
        set_pixel(0, y, WHITE)
        set_pixel(WIDTH - 1, y, WHITE)
    for x, y, rows in CORNERS:
        for dy, mask in enumerate(rows):
            for dx in range(3):
                if mask & (4 >> dx):
                    set_pixel(x + dx, y + dy, WHITE)

    set_pixel(15, 12, bytes(4))
    if counter == 1:
        set_pixel(16, 12, bytes((0, 255, 0, 255)))
    return bytes(pixels)


def packet(name, counter):
    payload = base64.b64encode(pattern(name, counter))
    marker = f"{name}-{counter}\r\n".encode("ascii")
    return b"\x1b_Ga=T,f=32,s=32,v=24,i=7,q=2;" + payload + b"\x1b\\" + marker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=tuple(COLORS))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    trigger = args.directory / f"{args.name}.go"
    output = sys.stdout.buffer

    output.write(packet(args.name, 0))
    output.flush()
    while not trigger.exists():
        time.sleep(0.05)
    output.write(packet(args.name, 1))
    output.flush()
    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()

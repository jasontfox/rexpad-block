"""Probe Kitty replies and pane isolation on a disposable Rex server."""

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import struct
import sys
import tempfile
import termios
import time
import tty
import zlib

from graphics_fixtures import HEIGHT, WIDTH, feed, pattern
from graphics import TERMINAL, blocks
from interfaces import REQUESTED_SIZE, resize, size
from smoke import KIND, Lab, SOURCE, until


IMAGE = 7
PLACEMENT = 3
APC = b"\x1b_G"
END = b"\x1b\\"
CONTROL_STAGES = ("rgb", "rgba", "png", "render", "crop", "replace", "0")
MARKER = re.compile(r"[AB]-(?:ready|\d+|rgb|rgba|png|render|crop|replace)")


def png(name, counter):
    """Encode the reference RGBA fixture as a filter-zero PNG."""
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))

    rgba = pattern(name, counter % 2)
    stride = WIDTH * 4
    scanlines = b"".join(b"\0" + rgba[start:start + stride]
                         for start in range(0, len(rgba), stride))
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(scanlines)) + chunk(b"IEND", b""))


def atomic_json(path, data):
    pending = path.with_suffix(".incoming")
    pending.write_text(json.dumps(data))
    pending.replace(path)


class Protocol:
    def __init__(self):
        self.input = bytearray()

    @staticmethod
    def write(data):
        deadline = time.monotonic() + 2
        while data:
            left = max(0, deadline - time.monotonic())
            if not select.select([], [1], [], left)[1]:
                raise TimeoutError("PTY write")
            try:
                data = data[os.write(1, data):]
            except BlockingIOError:
                continue

    def send(self, fields, payload=b""):
        self.write(APC + fields.encode("ascii") + b";" + payload + END)

    def reply(self, image, placement=None):
        deadline = time.monotonic() + 2
        expected = {"i": image}
        if placement is not None:
            expected["p"] = placement
        while time.monotonic() < deadline:
            start = self.input.find(APC)
            end = self.input.find(END, start + len(APC)) if start >= 0 else -1
            if end >= 0:
                packet = self.input[start + len(APC):end].decode("ascii", "replace")
                del self.input[:end + len(END)]
                keys, _, content = packet.partition(";")
                fields = {key: int(value) for key, value in
                          (field.split("=", 1) for field in keys.split(",") if "=" in field)
                          if key in ("i", "p") and re.fullmatch(r"[0-9]{1,10}", value)}
                if all(fields.get(key) == value for key, value in expected.items()):
                    code = content.split(":", 1)[0]
                    fields["code"] = code if re.fullmatch(r"OK|E[A-Z0-9_]{2,30}", code) else "unknown"
                    return fields
                continue
            if len(self.input) > 8192:
                del self.input[:-3]
            if not select.select([0], [], [], max(0, deadline - time.monotonic()))[0]:
                break
            data = os.read(0, 4096)
            if not data:
                break
            self.input.extend(data)
        return {**expected, "code": "timeout"}

    def upload(self, data, form, image=IMAGE, query=False):
        payload = base64.b64encode(data)
        action = "q" if query else "t"
        fields = f"a={action},t=d,i={image},f={form},q=0"
        if form != 100:
            fields += f",s={WIDTH},v={HEIGHT}"
        chunks = range(0, len(payload), 4096)
        for offset in chunks:
            more = int(offset + 4096 < len(payload))
            control = f"{fields},m={more}" if offset == 0 else f"m={more}"
            self.send(control, payload[offset:offset + 4096])
        return self.reply(image)

    def place(self, extra=""):
        self.send(f"a=p,i={IMAGE},p={PLACEMENT},c=16,r=6,q=0{extra}")
        return self.reply(IMAGE, PLACEMENT)

    def marker(self, marker):
        self.write(f"\r{marker}\r\n".encode("ascii"))


def control_stage(terminal, name, root, stage):
    rgba = pattern(name, 0)
    if stage == "rgb":
        rgb = bytes(channel for index, channel in enumerate(rgba) if index % 4 != 3)
        return {"query": terminal.upload(rgb, 24, image=99, query=True),
                "rgb": terminal.upload(rgb, 24), "placement": terminal.place()}
    if stage == "rgba":
        return {"rgba": terminal.upload(rgba, 32), "rgba_place": terminal.place()}
    if stage == "png":
        return {"png": terminal.upload(png(name, 0), 100), "png_place": terminal.place()}
    if stage == "render":
        return {"render": terminal.upload((root / "render.png").read_bytes(), 100),
                "render_place": terminal.place()}
    if stage == "crop":
        source = terminal.upload(png(name, 0), 100)
        crop = terminal.place(",x=2,y=2,w=16,h=12,z=-1,C=1")
        terminal.marker("LAYER")
        for line in range(1, 31):
            terminal.marker(f"SCROLL-{line:02}")
        return {"crop_source": source, "crop": crop}
    if stage == "replace":
        return {"replace": terminal.upload(pattern(name, 1), 32),
                "replace_place": terminal.place()}
    assert stage == "0"
    terminal.send(f"a=d,d=I,i={IMAGE},q=2")
    return {"delete_check": terminal.place()}


def child(name, root):
    original = termios.tcgetattr(0)
    blocking = os.get_blocking(1)
    terminal = Protocol()
    try:
        tty.setraw(0)
        os.set_blocking(1, False)
        terminal.marker(f"{name}-ready")
        sequence = 0
        stages = iter(CONTROL_STAGES if name == "A" else ())
        stage = next(stages, None)
        while True:
            token = stage if stage is not None else sequence
            path = root / f"{name}-{token}"
            trigger = path.with_suffix(".go")
            if not trigger.exists():
                time.sleep(0.01)
                continue
            operation = json.loads(trigger.read_text())
            if operation == "stop":
                break
            if stage is not None:
                assert operation == "control"
                result = control_stage(terminal, name, root, stage)
                stage = next(stages, None)
                if stage is None:
                    sequence = 1
            else:
                assert operation == "update"
                rgba = pattern(name, sequence % 2)
                result = {"sequence": sequence, "sha256": hashlib.sha256(rgba).hexdigest(),
                          "upload": terminal.upload(rgba, 32), "placement": terminal.place()}
                sequence += 1
            terminal.marker(path.name)
            atomic_json(path.with_suffix(".json"), result)
    finally:
        os.set_blocking(1, blocking)
        termios.tcsetattr(0, termios.TCSANOW, original)
    atomic_json(root / f"{name}.stopped", True)
    # Let the controller explicitly close the live terminal after restoration.
    signal.pause()


def rss(lab):
    status = Path(f"/proc/{lab.server.pid}/status").read_text()
    return int(re.search(r"^VmRSS:\s+(\d+) kB$", status, re.M)[1])


def marker(lab, pane):
    return next((line.strip() for line in reversed(lab.capture(pane).splitlines())
                 if MARKER.fullmatch(line.strip())), None)


def wait_marker(lab, pane, expected):
    until(f"capture marker {expected}", lambda: marker(lab, pane),
          lambda value: value == expected, 10)


def submit(lab, pane, name, sequence, operation):
    path = lab.root / f"{name}-{sequence}"
    atomic_json(path.with_suffix(".go"), operation)
    output = path.with_suffix(".json")

    def sample():
        if output.exists() and marker(lab, pane) == path.name:
            return json.loads(output.read_text())
        return None

    return until(f"{operation} {path.name}", sample, lambda result: result is not None, 10)


def resize_cycle(lab, pane):
    shrunk = resize(lab, pane, "terminal")
    large = {**REQUESTED_SIZE, "columns": 80, "rows": 24}
    lab.rx("api", "call", "-s", pane[0], "com.superlogical.terminal.resize",
           json.dumps({"block_id": pane[2], "args": large}))
    expanded = until("terminal expansion", lambda: size(lab, pane),
                     lambda dimensions: dimensions == large, 10)
    return {"shrink": shrunk, "expand": expanded}


def observe(lab, memory):
    lab.write(feed("short", 0))
    render = lab.root / "render.png"
    started = time.monotonic()
    lab.pad("render", "--theme", "dark", "--width", "180", "-o", str(render))
    render_ms = round((time.monotonic() - started) * 1000, 2)
    payload = render.read_bytes()
    assert payload.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    dimensions = struct.unpack(">II", payload[16:24])
    assert all(dimensions)
    chunks = (len(base64.b64encode(payload)) + 4095) // 4096
    assert chunks > 1

    def command(name):
        return sys.executable, str(Path(__file__).resolve()), name, str(lab.root)

    session = lab.rx("new", "kitty-routes", "--shell=none", "--", *command("A"))
    (anchor,) = blocks(lab, session)
    second = lab.rx("split", "-s", session, "-b", anchor, "--split=right",
                    "--shell=none", "--", *command("B"))
    panes = {"A": (session, anchor, anchor), "B": (session, anchor, second)}
    original = {anchor: TERMINAL, second: TERMINAL}
    assert anchor != second and blocks(lab, session) == original
    for name, pane in panes.items():
        wait_marker(lab, pane, f"{name}-ready")

    # Baseline in A, then replace and place overlapping IDs in both panes.
    replies = {}
    for stage in CONTROL_STAGES:
        replies.update(submit(lab, panes["A"], "A", stage, "control"))
    control = {name: reply["code"] for name, reply in replies.items()}
    for name in ("query", "rgb", "placement", "replace", "replace_place"):
        assert control[name] == "OK", (name, control[name])
    assert control["delete_check"].startswith("E"), control["delete_check"]
    control["replies"] = replies
    control["render_input"] = {"width": dimensions[0], "height": dimensions[1],
                               "sha256": hashlib.sha256(payload).hexdigest(),
                               "ms": render_ms, "chunks": chunks, "bytes": len(payload)}
    control["placement_cells"] = [16, 6]
    control["crop_source_pixels"] = {"x": 2, "y": 2, "width": 16, "height": 12}
    control["crop_z"] = -1
    control["scroll_tail_captured"] = "SCROLL-30" in lab.capture(panes["A"]).splitlines()
    control["layer_marker_sent"] = True
    control["scroll_lines_sent"] = 30
    control["visible_layering_and_scroll"] = "unknown"

    current = {"A": "A-0", "B": "B-ready"}
    sequence = {"A": 1, "B": 0}
    first = {}
    records = []
    for name, peer in (("A", "B"), ("B", "A")) * 50:
        assert marker(lab, panes[peer]) == current[peer], f"{peer} marker before update"
        result = submit(lab, panes[name], name, sequence[name], "update")
        assert marker(lab, panes[peer]) == current[peer], f"{peer} marker after update"
        assert result["sequence"] == sequence[name]
        assert result["upload"]["code"] == result["placement"]["code"] == "OK", result
        rgba = pattern(name, sequence[name] % 2)
        assert result["sha256"] == hashlib.sha256(rgba).hexdigest()
        current[name] = f"{name}-{sequence[name]}"
        first.setdefault(name, current[name])
        sequence[name] += 1
        records.append({"pane": name, **result})

    memory["after_updates"] = rss(lab)
    resizes = {name: [resize_cycle(lab, pane) for _ in range(2)]
               for name, pane in panes.items()}
    fresh_cli = all(marker(lab, pane) == current[name] for name, pane in panes.items())
    assert fresh_cli
    assert blocks(lab, session) == original
    lab.rx("config", "reload")
    assert blocks(lab, session) == original
    for name, pane in panes.items():
        wait_marker(lab, pane, current[name])

    def close(name, next_sequence):
        atomic_json(lab.root / f"{name}-{next_sequence}.go", "stop")
        until(f"{name} terminal restoration", (lab.root / f"{name}.stopped").exists, bool, 10)
        lab.close(panes[name])

    close("A", sequence["A"])
    assert blocks(lab, session) == {second: TERMINAL}
    assert marker(lab, panes["B"]) == current["B"]
    survivor = submit(lab, panes["B"], "B", sequence["B"], "update")
    assert survivor["upload"]["code"] == survivor["placement"]["code"] == "OK"
    close("B", sequence["B"] + 1)
    time.sleep(1)
    memory["after_close"] = rss(lab)
    return control, {
        "count": len(records), "peer_checks": len(records), "first": first,
        "last": current, "successful": sum(record["upload"]["code"] == "OK"
                                            and record["placement"]["code"] == "OK"
                                            for record in records),
        "updates": records, "resizes": resizes, "fresh_cli": fresh_cli,
        "client_reconnect": "untested", "reload": "continuous", "survivor": True,
        "termios_restored": True,
        "survivor_reply": survivor,
    }


def run():
    """Run private terminal probes and return a JSON-compatible record."""
    with tempfile.TemporaryDirectory(prefix="rexpad-kitty-") as directory:
        root = Path(directory)
        lab = Lab(root)
        shutil.copyfile(SOURCE / "rexpad.lua", lab.module)
        lab.start()
        try:
            until("plugin availability", lambda: lab.rx("block", "types"),
                  lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                                    for line in types.splitlines()), 10)
            memory = {"baseline": rss(lab)}
            control, updates = observe(lab, memory)
        finally:
            lab.stop()
            assert lab.server.poll() is not None
    assert not root.exists() and not (root / "sock").exists()
    return {"control": control, "updates": updates, "memory": memory, "cleanup": True}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in ("A", "B"):
        child(sys.argv[1], Path(sys.argv[2]))
    else:
        print(json.dumps(run(), sort_keys=True))

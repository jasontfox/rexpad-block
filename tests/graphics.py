"""Record comparable graphics controls on a private headless Rex server."""

import argparse
import base64
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zlib

from graphics_fixtures import feed, packet, pattern
from smoke import KIND, Lab, SOURCE, until


CHECKLISTS = ("short", "long")
PATTERNS = ("A", "B")
TERMINAL = "com.superlogical.terminal.shell"
FIXTURE = Path(__file__).with_name("graphics_fixtures.py").resolve()
KITTY = re.compile(rb"\x1b_G([^;\x1b]*)(?:;([^\x1b]*))?\x1b\\")
PROC = Path("/proc")


def image_record(image_id, width, height, rgba):
    assert width > 0 and height > 0 and len(rgba) == width * height * 4
    return {"id": image_id, "width": width, "height": height,
            "sha256": hashlib.sha256(rgba).hexdigest()}


def upstream_image(transcript):
    """Find the first complete upload placed in this slice of the stream."""
    pending = None
    completed = {}
    for command in KITTY.finditer(transcript):
        fields = dict(token.split(b"=", 1) for token in command[1].split(b","))
        action = fields.get(b"a")
        if action == b"t":
            pending = (fields, bytearray())
        elif action is not None or b"m" not in fields:
            pending = None
        if pending is not None:
            upload, payload = pending
            payload.extend(command[2] or b"")
            if fields[b"m"] == b"0":
                completed[upload[b"i"]] = pending
                pending = None
        if action == b"d":
            completed.clear()
        if action == b"p" and fields.get(b"i") in completed:
            upload, payload = completed[fields[b"i"]]
            assert upload[b"f"] == b"32" and upload[b"o"] == b"z"
            rgba = zlib.decompress(base64.b64decode(payload, validate=True))
            return image_record(int(upload[b"i"]), int(upload[b"s"]), int(upload[b"v"]), rgba)
    return None


def process_stat(pid):
    try:
        fields = (PROC / str(pid) / "stat").read_bytes().rsplit(b")", 1)[1].split()
    except FileNotFoundError:
        return None
    return int(fields[1]), int(fields[19])


def sha256_file(path):
    with path.open("rb") as binary:
        return hashlib.file_digest(binary, "sha256").hexdigest()


class Inventory:
    def __init__(self, lab, hashes):
        self.lab = lab
        self.hashes = hashes
        self.tracked = {}
        self.binaries = {
            role: Path(shutil.which(binary)).resolve()
            for role, binary in (("cli", "rex"), ("writer", "rexpad"), ("tee", "tee"))
        }
        self.binaries["shell"] = Path("/bin/sh").resolve()
        self.binaries["pattern"] = Path(sys.executable).resolve()
        hashes["cli"] = sha256_file(self.binaries["cli"])

    def role(self, pid):
        path = PROC / str(pid)
        exe = Path(os.readlink(path / "exe"))
        argv = (path / "cmdline").read_bytes().split(b"\0")
        if pid == self.lab.server.pid and exe == self.binaries["cli"]:
            return "server"
        if exe == self.binaries["cli"] and argv[1:3] == [b"__internal", b"lua-plugin"]:
            return "helper"
        for role in ("writer", "pattern", "shell", "tee"):
            if exe != self.binaries[role]:
                continue
            if role == "writer" and any(
                argv[1:-1] == [b"--list", name.encode(), b"view", b"--theme", b"dark"]
                for name in CHECKLISTS
            ):
                return role
            if role == "pattern" and argv[1:2] == [os.fsencode(FIXTURE)]:
                return role
            if role in ("shell", "tee"):
                return role
        return "unexpected"

    def snapshot(self):
        entries = {}
        children = {}
        for path in PROC.iterdir():
            if path.name.isdecimal():
                pid = int(path.name)
                stat = process_stat(pid)
                if stat is not None:
                    entries[pid] = stat
                    children.setdefault(stat[0], []).append(pid)

        roles = {}
        todo = [self.lab.server.pid]
        for pid in todo:
            todo.extend(children.get(pid, ()))
            if pid not in entries:
                continue
            identity = pid, entries[pid][1]
            try:
                role = self.role(pid)
                if role in ("server", "helper", "writer"):
                    digest = sha256_file(PROC / str(pid) / "exe")
                    assert self.hashes.setdefault(role, digest) == digest
            except (FileNotFoundError, ProcessLookupError):
                role = "unavailable"
            if process_stat(pid) == entries[pid]:
                roles[pid] = role
                self.tracked[identity] = role

        return sorted(
            ({"role": role, "parent_role": roles.get(entries[pid][0])}
             for pid, role in roles.items()),
            key=lambda item: (item["role"], item["parent_role"] or ""),
        )

    def survivors(self):
        survivors = []
        for (pid, start), role in self.tracked.items():
            stat = process_stat(pid)
            if stat is not None and stat[1] == start:
                survivors.append(role)
        return sorted(survivors)


def blocks(lab, session):
    return {block["block_id"]: block["flavor"]
            for block in json.loads(lab.rx("block", "list", "-s", session, "--json"))["blocks"]}


def capture(lab, pane, flavor):
    text = lab.capture(pane)
    text = "".join(char for char in text if char == "\n" or not unicodedata.category(char).startswith("C"))
    grid = "unknown"
    if flavor == TERMINAL:
        size = json.loads(lab.rx("block", "call", *lab.target(pane), "size"))
        grid = {key: size[key] for key in ("columns", "rows", "cell_width_px", "cell_height_px")}
    return {"flavor": flavor, "grid": grid, "text": text}


class Controls:
    def __init__(self, lab, report, inventory):
        self.lab = lab
        self.report = report
        self.inventory = inventory
        self.native = {}
        self.terminal = {}
        self.last = {}
        self.stage = "launch"
        self.taps = {name: lab.root / f"{name}.tap" for name in CHECKLISTS + PATTERNS}

    def pipeline(self, name):
        if name in CHECKLISTS:
            command = ("env", f"XDG_STATE_HOME={self.lab.writer}",
                       "rexpad", "--list", name, "view", "--theme", "dark")
        else:
            command = (sys.executable, str(FIXTURE), name, str(self.lab.root))
        return "/bin/sh", "-c", f"{shlex.join(command)} | {shlex.join(('tee', str(self.taps[name])))}"

    def launch(self):
        lab = self.lab
        for name in CHECKLISTS:
            lab.write(feed(name, 0), name)
        for name in CHECKLISTS + ("patterns",):
            first = "A" if name == "patterns" else name
            session = lab.rx("new", name, "--shell=none", "--", *self.pipeline(first))
            (anchor,) = blocks(lab, session)
            self.terminal[first] = (session, anchor, anchor)
            if name in CHECKLISTS:
                pane = lab.open_pane(session, anchor, name, lab.writer)
                self.native[name] = pane
                assert blocks(lab, session) == {anchor: TERMINAL, pane[2]: KIND}
            else:
                second = lab.rx("split", "-s", session, "-b", anchor, "--split=right",
                                "--shell=none", "--", *self.pipeline("B"))
                self.terminal["B"] = (session, anchor, second)
                assert blocks(lab, session) == {anchor: TERMINAL, second: TERMINAL}

    def transcript(self, name):
        try:
            return self.taps[name].read_bytes()
        except FileNotFoundError:
            return b""

    def checklist(self, name, marker, offset):
        expected = [f"[x] {marker} Read notes", "[~] Check rendering", "50% [###--] Review"]
        if name == "short":
            expected.append("0% [-----] Delivery")
        native = until("native marker", lambda: capture(self.lab, self.native[name], KIND),
                       lambda surface: all(part in surface["text"] for part in expected), 10)
        peer = "long" if name == "short" else "short"
        if offset:
            assert capture(self.lab, self.native[peer], KIND) == self.last[peer]["native"]
        image = until("upstream upload and placement",
                      lambda: upstream_image(self.transcript(name)[offset:]), bool, 10)
        if offset:
            assert capture(self.lab, self.native[peer], KIND) == self.last[peer]["native"]
        return native, image

    def pattern(self, name, counter, marker):
        expected = b"".join(packet(name, i) for i in range(counter + 1))
        until("exact pattern packet sequence", lambda: self.transcript(name),
              lambda data: data == expected, 10)
        terminal = until("pattern terminal marker",
                         lambda: capture(self.lab, self.terminal[name], TERMINAL),
                         lambda surface: any(line.strip() == marker
                                             for line in surface["text"].splitlines()), 10)
        assert self.transcript(name) == expected
        if counter:
            peer = "B" if name == "A" else "A"
            assert self.transcript(peer) == b"".join(
                packet(peer, i) for i in range(self.last[peer]["counter"] + 1)
            )
        return terminal, image_record(7, 32, 24, pattern(name, counter))

    def observe(self, name, counter):
        marker = f"{name}-{counter}"
        self.stage = marker
        native = None
        if name in CHECKLISTS:
            value = feed(name, counter)
            offset = len(self.transcript(name)) if counter else 0
            if counter:
                self.lab.write(value, name)
            native, image = self.checklist(name, marker, offset)
            terminal = capture(self.lab, self.terminal[name], TERMINAL)
        else:
            if counter:
                (self.lab.root / f"{name}.go").touch()
            terminal, image = self.pattern(name, counter, marker)
            value = image["sha256"]
        observation = {"name": name, "counter": counter, "input": value, "marker": marker,
                       "native": native, "terminal": terminal, "image": image}
        self.report["observations"].append(observation)
        self.last[name] = observation

    def record_processes(self):
        processes = self.inventory.snapshot()
        self.report["processes"] = processes
        assert Counter((entry["role"], entry["parent_role"]) for entry in processes) == {
            ("server", None): 1, ("helper", "server"): 1, ("shell", "server"): 4,
            ("writer", "shell"): 2, ("pattern", "shell"): 2, ("tee", "shell"): 4,
        }

    def run(self):
        self.launch()
        for counter in range(2):
            for name in CHECKLISTS + PATTERNS:
                self.observe(name, counter)
            self.stage = f"processes-{counter}"
            self.record_processes()


def run(out):
    out.mkdir(mode=0o700)
    report = {
        "environment": {
            "platform": platform.platform(),
            "version": "unknown",
            "sha256": {},
            "client": dict.fromkeys(("build", "transport", "grid", "scale", "theme"), "unknown"),
        },
        "processes": [],
        "observations": [],
        "cleanup": {"root_removed": False, "socket_removed": False, "survivors": []},
        "error": None,
    }
    stage = "preflight"
    root = None
    controls = None
    try:
        if os.geteuid() == 0 or not __debug__ or not PROC.is_dir():
            raise RuntimeError("Requires Linux /proc, an unprivileged user and enabled assertions.")
        with tempfile.TemporaryDirectory(prefix="rexpad-graphics-") as temp:
            root = Path(temp)
            lab = Lab(root)
            inventory = Inventory(lab, report["environment"]["sha256"])
            report["environment"]["version"] = lab.run("rex", "version")
            shutil.copyfile(SOURCE / "rexpad.lua", lab.module)
            stage = "registration"
            lab.start()
            try:
                until("plugin availability", lambda: lab.rx("block", "types"),
                      lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                                        for line in types.splitlines()), 10)
                inventory.snapshot()
                controls = Controls(lab, report, inventory)
                controls.run()
            finally:
                try:
                    inventory.snapshot()
                finally:
                    lab.stop()
                    try:
                        until("private process exit", inventory.survivors, lambda roles: not roles, 5)
                    finally:
                        report["cleanup"]["survivors"] = inventory.survivors()
    except BaseException as error:
        report["error"] = {"stage": controls.stage if controls else stage,
                           "type": type(error).__name__}
    finally:
        if root is not None:
            report["cleanup"]["root_removed"] = not root.exists()
            report["cleanup"]["socket_removed"] = not (root / "sock").exists()
        if report["error"] is None and (
            not report["cleanup"]["root_removed"] or not report["cleanup"]["socket_removed"]
        ):
            report["error"] = {"stage": "cleanup", "type": "AssertionError"}
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if report["error"]:
        error = report["error"]
        raise SystemExit(f"Graphics controls failed at {error['stage']} ({error['type']}).")
    print("Eight graphics checkpoints and private server cleanup passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)


if __name__ == "__main__":
    main()

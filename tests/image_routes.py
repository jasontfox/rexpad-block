"""Exercise the Lua frame and built-in file viewer on a disposable Rex server."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import time
import zlib

from graphics_fixtures import feed
from interfaces import REQUESTED_SIZE, size
from smoke import Lab, SOURCE
from viewer import anchor, ready


FLAVOR = "com.superlogical.viewer.file"
TERMINAL = "com.superlogical.terminal.shell"
PROBE = SOURCE / "tests/image_routes.lua"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
ROLES = ("A", "B")
TASK_ROWS = ("50% ◐ Check rendering", "○     Check rendering", "50% * Check rendering")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def rss(lab):
    status = Path(f"/proc/{lab.server.pid}/status").read_text()
    return int(re.search(r"^VmRSS:\s+(\d+) kB$", status, re.MULTILINE)[1])


def error_code(error):
    match = re.search(r"\(status=\d+ code=([a-z_]+)\)", error.stderr)
    return match[1] if match else type(error).__name__


def call(lab, pane, method, *args):
    return json.loads(lab.rx("block", "call", *lab.target(pane), method, *args))


def settle(sample, accepts, stage):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        observed = sample()
        if accepts(observed):
            return observed
        time.sleep(0.025)
    raise AssertionError(f"{stage}: timed out")


def lua_trial(lab):
    pane = lab.pane()
    capture = settle(lambda: lab.capture(pane), lambda text: "AFTER" in text, "Lua markers")
    assert "BEFORE" in capture
    portable = [row for row in capture.split("\n") if "Check rendering" in row]
    assert portable == list(TASK_ROWS)
    assert all(len(row) <= 32 for row in portable)
    vt = lab.rx("block", "capture", *lab.target(pane), "--format=vt", "--trim")
    assert re.search(r"\x1b\[[0-9;:]+m50% ◐", vt)
    inventory = call(lab, pane, "report")
    lab.close(pane)
    lab.close((pane[0], pane[1], pane[1]))

    runtime = json.loads((SOURCE / "docs/graphics/runtime.json").read_text())["draw"]
    matched = 0
    for scope, names in inventory.items():
        for name, result in names.items():
            for space in ("direct", "index"):
                previous = runtime[scope][space].get(name)
                if previous is None:
                    continue
                now = result["type"] if result["access"] == (
                    "direct" if space == "direct" else "visible-index"
                ) else "absent"
                assert now == previous
                matched += 1
    static = (SOURCE / "docs/graphics/static.md").read_text()
    assert "internal/tui/screen.Row.Print" in static and "No exact direct edge" in static
    assert all(result["type"] != "function"
               for names in inventory.values() for result in names.values())

    return {
        "before": True,
        "after": True,
        "command_text_survived": "Ga=t,f=24,s=1,v=1,i=23,q=2;/wAA" in capture,
        "capture": "".join(char if char.isprintable() else f"\\x{ord(char):02x}"
                           for char in capture),
        "portable": {"rows": portable, "column_budget": 32, "styled_indicator": True,
                     "client_scale": "untested", "layering": "untested"},
        "transport": "no verified raw output",
        "write_method": "typed input",
    }, {
        "status": "no verified binding",
        "inventory": inventory,
        "previous_inventory_entries_matched": matched,
        "access": "raw values and visible index tables only; dynamic and hidden entries untested",
        "gap": "No verified Lua operation that accepts image payloads and places them on a frame",
        "static_endpoint": "internal/tui/screen.Row.Print",
        "fields": dict.fromkeys(("size", "alpha", "scaling", "replacement", "invalidation",
                                "lifetime"), "untested"),
        "retest": (
            "Require a live callable, documented payload and argument contract, and verified Lua "
            "dispatch. Check documented RGBA, PNG and private path forms, two sizes, transparency, "
            "replacement, redraw, deletion, reopen and paired lifecycle."
        ),
    }


def dimensions(path):
    data = path.read_bytes()
    assert data[:16] == PNG_SIGNATURE + b"\0\0\0\rIHDR"
    width, height = struct.unpack_from(">II", data, 16)
    assert width > 0 and height > 0
    return width, height


def render_trial(lab):
    path = lab.root / "rexpad-render.png"
    samples = {}
    for input_width in (180, 520):
        samples[str(input_width)] = []
        for number in range(5):
            lab.write(feed("short", number % 2))
            start = time.monotonic()
            lab.pad("render", "--theme", "dark", "--width", str(input_width), "-o", str(path))
            elapsed_ms = (time.monotonic() - start) * 1000
            width, height = dimensions(path)
            samples[str(input_width)].append({
                "elapsed_ms": round(elapsed_ms, 2), "width": width, "height": height,
            })
    return samples, path


def sequenced_png(role, variant, sequence):
    from kitty_routes import png

    # Ancillary text identifies each write independently of the two pixel variants.
    data = png(role, variant)
    text = b"Sequence\0" + str(sequence).encode("ascii")
    chunk = b"tEXt" + text
    return data[:-12] + struct.pack(">I", len(text)) + chunk + struct.pack(
        ">I", zlib.crc32(chunk)
    ) + data[-12:]


def replace(path, data):
    stage = path.with_suffix(".incoming")
    stage.write_bytes(data)
    os.replace(stage, path)


def list_roles(lab, session):
    rows = json.loads(lab.rx("block", "list", "-s", session, "--json"))["blocks"]
    assert len({row["block_id"] for row in rows}) == len(rows)
    return {row["block_id"]: row["flavor"] for row in rows}


def capture_image(lab, pane, path):
    width, height = dimensions(path)
    marker = re.compile(rf"^{re.escape(path.name)}\s+image\s+{width} x {height}$")
    return settle(lambda: lab.capture(pane),
                  lambda text: marker.fullmatch(text.partition("\n")[0]), "picture header")


def picture(lab, pane, path):
    capture = capture_image(lab, pane, path)
    assert call(lab, pane, "title")["title"] == path.name
    status = call(lab, pane, "program_status")
    assert isinstance(status["records"], list)
    return {"header": " ".join(capture.partition("\n")[0].split()),
            "capture": digest(capture.encode()),
            "program_status_records": len(status["records"])}


def open_file(lab, session, base, path):
    ident = lab.rx("block", "new", "-s", session, "-b", base, FLAVOR,
                   json.dumps({"path": str(path)}))
    pane = session, base, ident
    lab.rx("block", "send-key", *lab.target(pane), "r")
    return pane


def hex_check(lab, pane, path):
    call(lab, pane, "toggle_hex")
    text = settle(lambda: lab.capture(pane),
                  lambda text: bool(re.search(r"\bhex\s+\d+%", text.partition("\n")[0])),
                  "hex view")
    shown = b"".join(bytes.fromhex(match) for match in re.findall(
        r"^[0-9a-f]{8}\s+([0-9a-f ]+)\|", text, re.MULTILINE
    ))
    assert shown.startswith(PNG_SIGNATURE)
    assert path.read_bytes().startswith(shown)
    call(lab, pane, "toggle_hex")
    capture_image(lab, pane, path)
    return {"matching_prefix_bytes": len(shown), "whole_file": shown == path.read_bytes()}


def resize_viewer(lab, pane):
    before = size(lab, pane)
    results = []
    for _ in range(2):
        for target in (REQUESTED_SIZE, before):
            current = size(lab, pane)
            try:
                lab.rx("api", "call", "-s", pane[0], "com.superlogical.terminal.resize",
                       json.dumps({"block_id": pane[2], "args": target}))
            except subprocess.CalledProcessError as error:
                code = error_code(error)
                assert code == "conflict" and size(lab, pane) == current
                results.append(code)
            else:
                settle(lambda: size(lab, pane), lambda dims: dims == target, "viewer resize")
                results.append("applied")
    return {"before": before, "after": size(lab, pane), "attempts": results}


def check_pair(lab, session, base, panes):
    expected = {base: TERMINAL}
    for pane in panes.values():
        assert pane[0] == session and pane[2] not in expected
        expected[pane[2]] = FLAVOR
    assert list_roles(lab, session) == expected


def reload_config(lab, session, base, panes, paths):
    check_pair(lab, session, base, panes)
    lab.rx("config", "reload")
    rows = list_roles(lab, session)
    assert rows.pop(base) == TERMINAL
    remaining = set(rows)
    changes = {}
    for role, pane in panes.items():
        if pane[2] in rows:
            assert rows[pane[2]] == FLAVOR
            remaining.remove(pane[2])
            changes[role] = "continued"
    for role in panes.keys() - changes.keys():
        candidates = []
        for ident in sorted(remaining):
            assert rows[ident] == FLAVOR
            candidate = session, base, ident
            lab.rx("block", "send-key", *lab.target(candidate), "r")
            if call(lab, candidate, "title")["title"] == paths[role].name:
                candidates.append(candidate)
        assert len(candidates) == 1
        (candidate,) = candidates
        picture(lab, candidate, paths[role])
        hex_check(lab, candidate, paths[role])
        size(lab, candidate)
        remaining.remove(candidate[2])
        panes[role] = candidate
        changes[role] = "recreated; verified private filename and hex prefix"
    assert not remaining
    check_pair(lab, session, base, panes)
    return changes


def updates_trial(lab, paths, panes, first):
    previous = dict(first)
    files = {role: digest(path.read_bytes()) for role, path in paths.items()}
    seen = set(files.values())
    changed = 0
    peer_checks = 0
    for sequence in range(100):
        start = time.monotonic()
        role, peer = ROLES[sequence % 2], ROLES[1 - sequence % 2]
        path = paths[role]
        current = sequenced_png(role, (sequence // 2) % 2, sequence + 2)
        files[role] = digest(current)
        assert files[role] not in seen
        seen.add(files[role])
        replace(path, current)
        assert path.read_bytes() == current
        assert digest(paths[peer].read_bytes()) == files[peer]
        peer_checks += 1
        observed = picture(lab, panes[role], path)
        changed += observed["capture"] != previous[role]["capture"]
        previous[role] = observed
        assert time.monotonic() - start < 10
    return {"count": 100, "peer_checks": peer_checks,
            "first": {role: first[role]["capture"] for role in ROLES},
            "last": {role: previous[role]["capture"] for role in ROLES},
            "capture_changes": changed, "capture_unchanged": 100 - changed,
            "observed_pixel_refresh": "unknown",
            "observation": "first ready picture capture after each write",
            "last_file_digests": files}


def viewer_trial(lab, generated, memory):
    session, base = anchor(lab)
    paths = {role: lab.root / f"pattern-{role}.png" for role in ROLES}
    for role, path in paths.items():
        replace(path, sequenced_png(role, 0, 0))
    b = open_file(lab, session, base, paths["B"])
    b_size = size(lab, b)
    a = open_file(lab, session, base, paths["A"])
    pair = {"A": a, "B": b}
    check_pair(lab, session, base, pair)
    assert size(lab, b) == b_size

    methods = lab.rx("block", "inspect", "-s", session, a[2])
    api = lab.rx("api", "list", "--quiet").splitlines()
    assert all(re.search(rf"^{method}\s", methods, re.MULTILINE)
               for method in ("reload", "toggle_hex", "show_view", "program_status"))
    assert "com.superlogical.viewer.reload" in api

    def stage():
        return {role: picture(lab, pair[role], paths[role]) for role in ROLES}

    stages = {"initial": stage()}
    for role, path in paths.items():
        replace(path, sequenced_png(role, 1, 1))
    stages["atomic_replace"] = stage()
    for pane in pair.values():
        call(lab, pane, "reload")
    check_pair(lab, session, base, pair)
    assert size(lab, b) == b_size
    stages["file_reload"] = stage()
    for pane in pair.values():
        lab.rx("block", "focus", "-s", session, pane[2])
        window = json.loads(lab.rx("window", "list", "-s", session, "--json"))["windows"]
        assert len(window) == 1 and window[0]["focused_block_id"] == pane[2]
    stages["focus"] = stage()
    hex_results = {role: hex_check(lab, pair[role], paths[role]) for role in ROLES}
    updates = updates_trial(lab, paths, pair, stage())
    memory["after_updates"] = rss(lab)

    # A changed size has an unambiguous text marker even when picture cells are opaque.
    original = paths["A"].read_bytes()
    replace(paths["A"], generated.read_bytes())
    header = " ".join(lab.capture(a).partition("\n")[0].split())
    new_width, new_height = dimensions(paths["A"])
    new_header = f"{paths['A'].name} image {new_width} x {new_height}"
    assert header in (stages["focus"]["A"]["header"], new_header)
    sentinel = {"after_replace": header, "immediately_stale": header != new_header}
    time.sleep(1)
    delayed_header = " ".join(lab.capture(a).partition("\n")[0].split())
    assert delayed_header in (stages["focus"]["A"]["header"], new_header)
    sentinel["after_one_second"] = delayed_header
    sentinel["stale_after_one_second"] = delayed_header != new_header
    call(lab, a, "reload")
    sentinel["after_reload"] = picture(lab, a, paths["A"])["header"]
    check_pair(lab, session, base, pair)
    assert size(lab, b) == b_size
    picture(lab, b, paths["B"])
    replace(paths["A"], original)
    call(lab, a, "reload")
    sentinel["restored"] = picture(lab, a, paths["A"])["header"]

    resize = {role: resize_viewer(lab, pane) for role, pane in pair.items()}

    # Every lab.rx call starts a new CLI process.
    check_pair(lab, session, base, pair)
    fresh = stage()
    config = reload_config(lab, session, base, pair, paths)
    stages["config_reload"] = stage()

    b = pair["B"]
    b_size = size(lab, b)
    closed = pair.pop("A")
    lab.close(closed)
    check_pair(lab, session, base, pair)
    assert size(lab, b) == b_size
    stages["neighbor_closed"] = {"B": picture(lab, b, paths["B"])}
    pair["A"] = open_file(lab, session, base, paths["A"])
    assert pair["A"][2] != closed[2]
    check_pair(lab, session, base, pair)
    assert size(lab, b) == b_size
    stages["neighbor_reopened"] = stage()
    lab.close(pair.pop("A"))
    check_pair(lab, session, base, pair)
    assert size(lab, b) == b_size
    picture(lab, b, paths["B"])
    updates["survivor"] = True
    lab.close(pair.pop("B"))
    check_pair(lab, session, base, pair)

    generated_pane = open_file(lab, session, base, generated)
    generated_result = picture(lab, generated_pane, generated)
    lab.close(generated_pane)
    check_pair(lab, session, base, {})
    return {"stages": stages, "generated": generated_result, "hex": hex_results,
            "resize": resize, "dimension_sentinel": sentinel,
            "methods": ["title", "size", "program_status", "reload",
                                           "toggle_hex", "show_view"],
            "lifecycle": {"file_reload_identity": "continued", "config_reload": config,
                          "fresh_cli": fresh, "neighbor_reopened": True, "reopened_closed": True},
            "client_pixels": "untested"}, updates


def run():
    if os.geteuid() == 0:
        raise RuntimeError("Run the image route probe as an unprivileged user.")
    with tempfile.TemporaryDirectory(prefix="rexpad-images-") as temp:
        root = Path(temp)
        lab = Lab(root)
        shutil.copyfile(PROBE, lab.module)
        try:
            lab.start()
            ready(lab)
            lua, native = lua_trial(lab)
            render, generated = render_trial(lab)
            memory = {"baseline": rss(lab)}
            viewer, updates = viewer_trial(lab, generated, memory)
            time.sleep(1)
            memory["after_close"] = rss(lab)
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                assert lab.server.poll() is not None
    assert not root.exists() and not (root / "sock").exists()
    return {"lua": lua, "native": native, "viewer": viewer, "updates": updates,
            "render": render, "memory": memory, "cleanup": True}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))

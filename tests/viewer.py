"""Exercise viewer input, ownership and recovery on a disposable Rex server."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import fcntl
import json
import os
import re
import runpy
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch
import uuid

from smoke import KIND, SOURCE, Lab, snapshot, until


COMMAND = SOURCE / "rexpad-block"


def full_id(kind):
    return f"{kind}:{uuid.uuid4()}"


def invocation(lab, target, action="show", key="alpha"):
    session, anchor = target
    return str(COMMAND), action, "-S", lab.rex[2], "-s", session, "-b", anchor, "--list", key


def manage(lab, target, action="show", key="alpha", *, env=None, ok=True):
    result = subprocess.run(invocation(lab, target, action, key), cwd=lab.root,
                            env=lab.env if env is None else env, capture_output=True,
                            text=True, timeout=17)
    assert (result.returncode == 0) == ok, result
    return result.stdout.strip() if ok else result.stderr


def blocks(lab, session):
    return json.loads(lab.rx("block", "list", "-s", session, "--json"))["blocks"]


def viewers(lab, target):
    return {row["block_id"] for row in blocks(lab, target[0]) if row["flavor"] == KIND}


def anchor(lab):
    session = lab.rx("new", "viewer", "--shell=none", "--", "/bin/sleep", "600")
    return session, blocks(lab, session)[0]["block_id"]


def window(lab, session):
    response = json.loads(lab.rx("window", "list", "-s", session, "--json"))
    return response["windows"][0]


def mock_management(lab, target, *, owner=True, count=0, remote=False):
    """Run the real CLI entry point with controlled filesystem or Rex responses."""
    session, anchor_id = target
    host = full_id("host")
    window_id = full_id("window")
    base = {"window_id": window_id, "host_id": host, "placement": "placed"}
    rows = [{**base, "block_id": anchor_id, "flavor": "com.superlogical.terminal.shell"}]
    rows.extend({**base, "block_id": full_id("block"), "flavor": KIND} for _ in range(count))
    if remote:
        rows[-1]["host_id"] = full_id("host")
    binding = {"anchor": anchor_id, "list": "alpha", "state_home": str(lab.writer),
               "status": "waiting"}
    calls = []

    def reply(args, **kwargs):
        method = tuple(args[args.index("--autostart=false") + 1:])
        calls.append(method[:2])
        values = {
            ("server", "status"): {"host_id": host},
            ("window", "list"): {"session_id": session, "windows": [{"window_id": window_id}]},
            ("block", "list"): {"session_id": session, "blocks": rows},
            ("block", "call"): binding,
        }
        assert method[:2] in values, f"Unexpected Rex call {args!r}"
        return subprocess.CompletedProcess(args, 0, json.dumps(values[method[:2]]), "")

    actual = os.fstat

    def fstat(fd):
        stat = actual(fd)
        if stat.st_ino == lab.folder.stat().st_ino:
            return os.stat_result((*stat[:4], os.geteuid() + 1, *stat[5:]))
        return stat

    with patch.dict(os.environ, lab.env, clear=True), patch("sys.argv", list(invocation(lab, target))):
        with patch("subprocess.run", side_effect=reply), patch("os.fstat", side_effect=actual if owner else fstat):
            with tempfile.TemporaryFile(mode="w+") as err, patch("sys.stderr", err):
                try:
                    runpy.run_path(str(COMMAND), run_name="__main__")
                except SystemExit as result:
                    assert result.code
                else:
                    raise AssertionError("Management unexpectedly succeeded")
                err.seek(0)
                diagnostic = err.read()
    if count == 2:
        assert calls.count(("block", "call")) >= 2, calls
    if count == 33 or remote:
        assert ("block", "list") in calls and ("block", "call") not in calls, calls
    if not owner:
        assert not calls, calls
    if remote:
        assert "remote" in diagnostic, diagnostic
    elif count == 2:
        assert "Multiple viewers" in diagnostic, diagnostic
    elif count == 33:
        assert "32" in diagnostic, diagnostic
    assert diagnostic, count


def ownership(lab, target):
    folder = lab.folder
    moved = folder.with_name("moved")
    folder.rename(moved)
    try:
        assert manage(lab, target, ok=False)
        folder.symlink_to(moved, target_is_directory=True)
        try:
            assert manage(lab, target, ok=False)
        finally:
            folder.unlink()
    finally:
        moved.rename(folder)
    folder.chmod(0o755)
    try:
        assert manage(lab, target, ok=False)
    finally:
        folder.chmod(0o700)
    mock_management(lab, target, owner=False)
    mock_management(lab, target, count=1, remote=True)
    for count in (2, 33):
        mock_management(lab, target, count=count)
    assert not viewers(lab, target)

    session, first = target
    focused = window(lab, session)["focused_block_id"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: manage(lab, target), range(2)))
    ident = results[0]
    assert ident == results[1] and ident.startswith("block:"), results
    assert window(lab, session)["focused_block_id"] == focused
    assert lab.info((*target, ident))["anchor"] == first

    second = lab.rx("split", "-s", session, "-b", first, "--split=below", "--shell=none",
                    "--", "/bin/sleep", "600")
    other = manage(lab, (session, second))
    assert other != ident
    manual = lab.open_pane(session, first)
    assert "anchor" not in lab.info(manual)
    assert manage(lab, (full_id("session"), first), "hide", ok=False)
    assert manage(lab, target, "hide", key="../alpha", ok=False)
    assert manage(lab, target, "hide", key="beta") == ""
    assert viewers(lab, target) == {ident, other, manual[2]}
    for _ in range(2):
        assert manage(lab, target, "hide") == ""
        assert viewers(lab, target) == {other, manual[2]}
    keypress(lab, (session, second, other), "q")
    until("q closes selected viewer", lambda: viewers(lab, target), lambda ids: ids == {manual[2]})
    lab.close(manual)


def ready(lab):
    until("viewer plugin available", lambda: lab.rx("block", "types"),
          lambda kinds: any(KIND in line and re.search(r"\bavailable\b", line)
                            for line in kinds.splitlines()), 10)


def on_start(lab):
    lab.start(restore=True)
    ready(lab)


@contextmanager
def production_lab(*, tiny=False):
    with tempfile.TemporaryDirectory(prefix="rexpad-viewer-") as temp:
        lab = Lab(Path(temp))
        shutil.copyfile(SOURCE / "rexpad.lua", lab.module)
        if tiny:
            (lab.root / "tiny.lua").write_text(TINY_FRAME)
            with lab.config.open("a") as config:
                config.write('rex.plugin {name = "tiny", module = "tiny"}\n')
        try:
            on_start(lab)
            yield lab
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                check_log(lab)


def check_log(lab):
    errors = [line for line in lab.log.read_text().splitlines()
              if re.search(r"\b(error|panic|traceback)\b", line, re.I)]
    assert not errors, errors


def interrupting_rex(lab, mode):
    """Forward every request except creation, which follows a controlled fault."""
    wrapper = lab.root / "wrapper"
    wrapper.mkdir(exist_ok=True)
    script = wrapper / "rex"
    script.write_text("""#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import time
from pathlib import Path

argv = [os.environ["VIEWER_REAL_REX"], *sys.argv[1:]]
if not any(argv[i:i + 2] == ["block", "new"] for i in range(1, len(argv))):
    os.execv(argv[0], argv)
request = Path(os.environ["VIEWER_REX_REQUEST"])
temporary = request.with_suffix(".tmp")
temporary.write_text(json.dumps({"argv": argv, "pid": os.getpid()}))
temporary.replace(request)
if os.environ["VIEWER_REX_MODE"] == "lost":
    subprocess.run(argv, stdout=subprocess.DEVNULL, check=True, timeout=4)
    sys.exit(1)
time.sleep(30)
""")
    script.chmod(0o700)
    request = lab.root / f"request-{mode}"
    return {**lab.env, "PATH": f'{wrapper}:{lab.env["PATH"]}',
            "VIEWER_REAL_REX": shutil.which("rex", path=lab.env["PATH"]),
            "VIEWER_REX_REQUEST": str(request), "VIEWER_REX_MODE": mode}, request


def pending(lab, error):
    markers = list(lab.folder.glob(".pending-*"))
    assert len(markers) == 1 and str(markers[0]) in error, (markers, error)
    marker = markers[0]
    assert marker.stat().st_mode & 0o777 == 0o600 and marker.read_bytes() == b""
    return marker


def recovery(lab, target):
    for mode in ("lost", "delayed", "stopped"):
        env, request = interrupting_rex(lab, mode)
        if mode == "stopped":
            with subprocess.Popen(invocation(lab, target), cwd=lab.root, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as cli:
                payload = until("wrapper waiting before dispatch",
                                lambda: json.loads(request.read_text()) if request.exists() else None,
                                bool)
                os.kill(payload["pid"], signal.SIGTERM)
                _, error = cli.communicate(timeout=17)
                assert cli.returncode
        else:
            error = manage(lab, target, env=env, ok=False)
        marker = pending(lab, error)

        if mode != "lost":
            assert not viewers(lab, target)
            for action in ("show", "hide"):
                assert pending(lab, manage(lab, target, action, ok=False)) == marker
                assert not viewers(lab, target)
        if mode == "delayed":
            argv = json.loads(request.read_text())["argv"]
            reply = json.loads(lab.run(*argv))
            assert viewers(lab, target) == {reply["block_ids"][0]}
        if mode == "stopped":
            lab.stop()
            old_pid = lab.server.pid
            check_log(lab)
            on_start(lab)
            assert lab.server.pid != old_pid
            until("restored anchor", lambda: blocks(lab, target[0]),
                  lambda rows: any(row["block_id"] == target[1] for row in rows))
            assert not viewers(lab, target)
            assert pending(lab, manage(lab, target, ok=False)) == marker
            fd = os.open(lab.folder, os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                marker.unlink()
            finally:
                os.close(fd)
        prior = viewers(lab, target)
        if mode != "stopped":
            assert len(prior) == 1, prior
        ident = manage(lab, target)
        assert (not prior or prior == {ident}) and viewers(lab, target) == {ident}
        assert not marker.exists()
        assert manage(lab, target, "hide") == ""


def keypress(lab, pane, *keys):
    lab.rx("block", "send-key", *lab.target(pane), *keys)


def paste(lab, pane, value, *, event=False):
    if event or any(char in value for char in "\r\n\t\x00\x1b\x7f"):
        payload = {"session_id": pane[0], "block_id": pane[2],
                   "event": {"type": "paste", "payload": {"text": value}}}
        lab.rx("api", "call", "block.event", json.dumps(payload))
    else:
        lab.rx("block", "send", *lab.target(pane), value)


def screen(lab, pane, description, accepts):
    def capture():
        # A headless pane acquires its screen lazily when it receives input.
        try:
            value = lab.capture(pane)
        except subprocess.CalledProcessError:
            keypress(lab, pane, "r")
            raise
        if not value:
            keypress(lab, pane, "r")
        return value

    return until(description, capture, accepts)


def has(lab, pane, *parts, absent=()):
    return screen(lab, pane, f"screen elements {parts!r}, excluding {absent!r}",
                  lambda value: all(part in value for part in parts)
                  and all(part not in value for part in absent))


def styled_chars(vt):
    """Yield characters and their underline/reverse state in a Rex VT dump."""
    underline = reverse = False
    for part in re.split(r"(\x1b\[[0-?]*[ -/]*[@-~])", vt):
        if part.startswith("\x1b["):
            if part.endswith("m"):
                for code in (part[2:-1] or "0").split(";"):
                    if code in ("0", "24"):
                        underline = False
                    if code in ("0", "27"):
                        reverse = False
                    if code == "4":
                        underline = True
                    if code == "7":
                        reverse = True
        else:
            yield from ((char, underline, reverse) for char in part)


def highlighted(lab, pane):
    vt = lab.rx("block", "capture", *lab.target(pane), "--format=vt", "--trim")
    return "".join(char for char, underlined, reversed_ in styled_chars(vt)
                   if underlined and reversed_)


def number_range(value):
    numbers = [int(num) for num in re.findall(r"[○▶] Task (\d\d)", value)]
    return (numbers[0], numbers[-1]) if numbers else (None, None)


def movement(lab, pane):
    def write(active):
        data = snapshot("Navigation", tuple(f"Task {i:02}" for i in range(1, 61)))
        data["groups"][0]["items"][active - 1]["status"] = "active"
        lab.write(data)

    def rows(label, first, last):
        return screen(lab, pane, label, lambda value: number_range(value) == (first, last))

    write(1)
    initial = has(lab, pane, "Navigation", "▶ Task 01", "...")
    first, last = number_range(initial)
    assert first == 1 and 2 <= last < 58, initial
    keypress(lab, pane, "j", "down")
    rows("one-line keys", 2, last + 2)
    keypress(lab, pane, "k", "up")
    rows("reverse one-line keys", 1, last)
    lab.rx("block", "send", *lab.target(pane), "\x1b[<65;10;5M")
    rows("wheel advances one line", 1, last + 1)
    keypress(lab, pane, "home")
    rows("Home restores beginning", 1, last)

    keypress(lab, pane, "space")
    page = screen(lab, pane, "Space advances a page",
                  lambda value: (number_range(value)[0] or 0) > 2)
    keypress(lab, pane, "b")
    rows("b reverses one page", 1, last)
    keypress(lab, pane, "pagedown")
    rows("Page Down shares Space distance", *number_range(page))
    keypress(lab, pane, "pageup")
    rows("Page Up restores beginning", 1, last)

    keypress(lab, pane, "end")
    bottom = has(lab, pane, "○ Task 60", absent=("...", "Navigation"))
    keypress(lab, pane, "g")
    rows("g restores beginning", 1, last)
    keypress(lab, pane, "shift+g")
    rows("G jumps to end", *number_range(bottom))

    write(30)
    has(lab, pane, "▶ Task 30")
    keypress(lab, pane, "home")
    rows("manual scroll suspends follow", 1, last)
    keypress(lab, pane, "f")
    has(lab, pane, "▶ Task 30")
    keypress(lab, pane, "home")
    rows("manual scroll suspends follow again", 1, last)
    write(55)
    has(lab, pane, "▶ Task 55", absent=("Task 01",))
    keypress(lab, pane, "home", "[Slash]")
    paste(lab, pane, "task 42")
    has(lab, pane, "○ Task 42", "1/1 task 42", absent=("Task 41",))
    keypress(lab, pane, "escape")
    has(lab, pane, "○ Task 42", "○ Task 43", absent=("1/1 task 42", "Task 01"))


def search(lab, pane):
    long = "A " + "wrap " * 16 + " Zulu"
    data = snapshot("Release Queue", ("Build Alpha", "build bravo", "Build Charlie",
                                      "İ CAFÉ", long, "qr label"))
    group = data["groups"][0]
    group["items"][4]["status"] = "done"
    lab.write(data)
    keypress(lab, pane, "g")
    has(lab, pane, "Release Queue", "Build Alpha")

    keypress(lab, pane, "[Slash]", "enter")
    has(lab, pane, "Build Alpha", absent=("0/0", "No matches"))
    keypress(lab, pane, "ctrl+f")
    paste(lab, pane, "bld")
    filtered = has(lab, pane, "1/3 bld", "17%", "Release Queue", "Build Alpha",
                   "build bravo", "Build Charlie", absent=("CAFÉ",))
    assert re.fullmatch(r"Release Queue +17%", filtered.splitlines()[0]), filtered
    assert "Bld" in highlighted(lab, pane), highlighted(lab, pane)
    keypress(lab, pane, "ctrl+n")
    has(lab, pane, "2/3 bld")
    keypress(lab, pane, "ctrl+p")
    has(lab, pane, "1/3 bld")
    keypress(lab, pane, "down")
    has(lab, pane, "2/3 bld")
    keypress(lab, pane, "up", "enter")
    has(lab, pane, "1/3 bld")
    for command, expected in (("n", 2), ("n", 3), ("n", 1), ("shift+n", 3), ("shift+n", 2)):
        keypress(lab, pane, command)
        has(lab, pane, f"{expected}/3 bld")

    def replace(query):
        keypress(lab, pane, "[Slash]")
        paste(lab, pane, query)

    replace("B")
    has(lab, pane, "1/2 B", "Build Alpha", "Build Charlie", absent=("build bravo",))
    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "Bld")
    has(lab, pane, "1/2 Bld", "Build Alpha", "Build Charlie", absent=("build bravo",))
    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "alpha build")
    has(lab, pane, "1/1 alpha build", "Build Alpha", absent=("Build Charlie",))
    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "queue build")
    has(lab, pane, "No matches", absent=("Build Alpha",))
    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "alpha charlie")
    has(lab, pane, "No matches", absent=("Build Alpha", "Build Charlie"))
    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "i café")
    has(lab, pane, "1/1 i café", "İ CAFÉ")
    assert "İCAFÉ" in highlighted(lab, pane), highlighted(lab, pane)

    paste(lab, pane, "x" * 257, event=True)
    has(lab, pane, "Limit", "i café", "İ CAFÉ")
    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "w " * 17, event=True)
    has(lab, pane, "Limit")
    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "alpha\r\n\x00bu\tild\x7f")
    has(lab, pane, "1/1 alpha", "bu ild", "Build Alpha", absent=("Limit",))
    keypress(lab, pane, "ctrl+u", "q", "r")
    has(lab, pane, "1/1 qr", "qr label")
    keypress(lab, pane, "backspace")
    has(lab, pane, "1/2 q", "qr label")

    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "azulu")
    has(lab, pane, "1/1 azulu", "✓ A", "Zulu")
    assert "AZulu" in highlighted(lab, pane), highlighted(lab, pane)

    keypress(lab, pane, "ctrl+u")
    paste(lab, pane, "bld")
    has(lab, pane, "1/3 bld")
    keypress(lab, pane, "down")
    has(lab, pane, "2/3 bld")
    items = group["items"]
    items.insert(0, items.pop(1))
    lab.write(data)
    has(lab, pane, "1/3 bld")
    assert "bld" in highlighted(lab, pane), highlighted(lab, pane)
    keypress(lab, pane, "up")
    has(lab, pane, "3/3 bld")
    del items[2]
    lab.write(data)
    has(lab, pane, "2/2 bld", absent=("Build Charlie",))
    keypress(lab, pane, "escape")
    has(lab, pane, "Build Alpha", absent=("1/2 bld", "2/2 bld"))


def reload_and_restore(lab, pane):
    def write(title, prefix):
        lab.write(snapshot(title, tuple(f"{prefix} Task {i:02}" for i in range(1, 61))))

    def scroll_with_query(prefix):
        keypress(lab, pane, "[Slash]")
        paste(lab, pane, "task")
        has(lab, pane, "1/60 task")
        keypress(lab, pane, "enter", "end")
        has(lab, pane, f"○ {prefix} Task 60", "1/60 task", absent=(f"{prefix} Task 01",))

    def restored(title, prefix, stale_prefix):
        capture = has(lab, pane, title, f"○ {prefix} Task 01",
                      absent=("1/60 task", f"{prefix} Task 60", f"{stale_prefix} Task"))
        first, second, *_ = capture.splitlines()
        assert first.startswith(title) and second == f"○ {prefix} Task 01", capture

    write("Before reload", "Live")
    has(lab, pane, "Before reload")
    scroll_with_query("Live")
    with lab.module.open("a") as module:
        module.write("\n-- viewer reload\n")
    write("After reload", "Reloaded")
    lab.rx("config", "reload")
    restored("After reload", "Reloaded", "Live")
    assert lab.info(pane)["anchor"] == pane[1]
    scroll_with_query("Reloaded")

    lab.stop()
    check_log(lab)
    write("After restart", "Offline")
    on_start(lab)
    restored("After restart", "Offline", "Reloaded")
    info = lab.info(pane)
    assert info["anchor"] == pane[1] and info["list"] == "alpha", info
    assert info["state_home"] == str(lab.writer), info
    assert manage(lab, pane[:2]) == pane[2]

    session, original, ident = pane
    wrong_bindings = set()
    for key, root in (("beta", lab.writer), ("alpha", lab.wrong_root)):
        binding = {"anchor": original, "list": key, "state_home": str(root)}
        block = lab.rx("block", "new", "-s", session, "-b", original, KIND, json.dumps(binding))
        wrong_bindings.add(block)
    assert manage(lab, pane[:2]) == ident
    assert viewers(lab, pane[:2]) == wrong_bindings | {ident}

    replacement = lab.rx("split", "-s", session, "-b", original, "--split=below", "--shell=none",
                         "--", "/bin/sleep", "600")
    lab.rx("block", "close", "-s", session, original)
    original_viewers = viewers(lab, pane[:2])
    assert original_viewers == wrong_bindings | {ident}
    for action in ("show", "hide"):
        assert "anchor is missing" in manage(lab, pane[:2], action, ok=False)
        assert viewers(lab, pane[:2]) == original_viewers
    new = manage(lab, (session, replacement))
    assert new not in original_viewers
    assert lab.info((session, replacement, new))["anchor"] == replacement
    assert viewers(lab, pane[:2]) == original_viewers | {new}


TINY_FRAME = """
local nav = require("rexpad_nav")
local self = {
    cache = { status = "ready", groups = {{ title = "Tiny", items = {} }} },
    redraw = function() end,
}
local frame = { width = 1, height = 1, count = 0 }
function frame:print(x, y, text)
    assert(x == 1 and y == 1)
    self.count = self.count + 1
    self.text = text
end
nav.draw(self, frame)
assert(frame.count == 1)
frame.count = 0
nav.input(self, "key", { key = "/", text = "/" })
nav.draw(self, frame)
assert(frame.count == 1 and frame.text == "0")
frame.count = 0
self.cache.status = "unavailable"
nav.draw(self, frame)
assert(frame.count == 1 and frame.text == "U")
rex.block_type { name = "test.viewer.tiny", title = "Tiny test" }
"""


def main():
    with production_lab() as lab:
        target = anchor(lab)
        ownership(lab, target)
        print("Viewer ownership and concurrency passed.", flush=True)
        recovery(lab, target)
        print("Uncertain creation and recovery passed.", flush=True)
    with production_lab(tiny=True) as lab:
        assert "test.viewer.tiny" in lab.rx("block", "types")
        target = anchor(lab)
        pane = (*target, manage(lab, target))
        movement(lab, pane)
        print("Navigation and follow passed.", flush=True)
        search(lab, pane)
        print("Search and VT styling passed.", flush=True)
        reload_and_restore(lab, pane)
        print("Viewer reload and restoration passed.", flush=True)


if __name__ == "__main__":
    main()

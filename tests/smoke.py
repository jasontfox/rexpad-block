"""Run the native checklist smoke suite against a private Rex server."""

import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time


SOURCE = Path(__file__).resolve().parents[1]
KIND = "local.rexpad.tasks"
MARKER = "SMOKE_REFRESH"
CLOSE_MARKER = "SMOKE_CLOSE_REFRESH"

INSTRUMENT = """
local view = require("rexpad_view")
local groups = {{title = "Work", progress = 0.25, items = {}}}
assert(view.layout(groups, 20)[1].text == "Work" .. string.rep(" ", 13) .. "25%")
assert(view.layout(groups, 19)[1].text == "Work" .. string.rep(" ", 12) .. "25%")
assert(view.layout(groups, 1)[1].text == "2")
for _, size in ipairs({{1, 1}, {0, 1}, {1, 0}}) do
    local frame = {width = size[1], height = size[2], count = 0}
    function frame:print(x, y)
        assert(x >= 1 and x <= self.width and y >= 1 and y <= self.height)
        self.count = self.count + 1
    end
    view.draw(frame, view.layout(groups, 1), "ready")
    assert(frame.count == frame.width * frame.height)
end
local feed = require("rexpad_feed")
local register, refresh = rex.block_type, feed.refresh
local creating, close_instance
feed.refresh = function(reader)
    print(creating and "SMOKE_CLOSE_REFRESH" or "SMOKE_REFRESH")
    local changed, status, groups = refresh(reader)
    if creating then close_instance(creating) end
    return changed, status, groups
end
rex.block_type = function(spec)
    local create = spec.create
    close_instance = spec.close
    spec.create = function(self)
        if self.options.list == "close-during-refresh" then creating = self end
        create(self)
        creating = nil
    end
    return register(spec)
end
"""


def until(description, sample, accepts, seconds=5):
    deadline = time.monotonic() + seconds
    last = None
    while time.monotonic() < deadline:
        try:
            last = sample()
        except subprocess.CalledProcessError as error:
            last = error.stderr
        else:
            if accepts(last) and time.monotonic() <= deadline:
                return last
        time.sleep(0.025)
    raise AssertionError(f"{description} after {seconds}s, last sample {last!r}")


def snapshot(title="Work", texts=("A",)):
    return {
        "next_id": len(texts) + 1,
        "groups": [{
            "title": title,
            "items": [{"id": i, "status": "pending", "text": value}
                      for i, value in enumerate(texts, 1)],
        }],
    }


class Lab:
    def __init__(self, root):
        self.root = root
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("REX", "XDG_"))}
        for key, name in (
            ("HOME", "home"), ("XDG_STATE_HOME", "writer"),
            ("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"),
            ("XDG_CACHE_HOME", "cache"), ("XDG_RUNTIME_DIR", "runtime"),
        ):
            directory = root / name
            directory.mkdir(mode=0o700)
            self.env[key] = str(directory)
        self.writer = root / "writer"
        self.folder = self.writer / "rexpad"
        self.folder.mkdir(mode=0o700)
        self.wrong_root = root / "other"
        (self.wrong_root / "rexpad").mkdir(parents=True, mode=0o700)
        self.config = root / "init.lua"
        self.config.write_text('rex.plugin {name = "rexpad", module = "rexpad"}\n')
        for filename in ("rexpad.lua", "rexpad_feed.lua", "rexpad_view.lua", "rexpad_nav.lua"):
            shutil.copyfile(SOURCE / filename, root / filename)
        self.module = root / "rexpad.lua"
        self.module.write_text(INSTRUMENT + self.module.read_text())
        self.log = root / "server.log"
        self.rex = ("rex", "-S", f"unix://{root}/sock", "--autostart=false",
                    "--timeout=2s")

    def run(self, *args, stdin=None, env=None):
        result = subprocess.run(args, env=self.env if env is None else env,
                                cwd=self.root, input=stdin, text=True,
                                capture_output=True, timeout=3)
        result.check_returncode()
        return result.stdout.strip()

    def rx(self, *args):
        return self.run(*self.rex, *args)

    def pad(self, *args, key="alpha", stdin=None, root=None):
        return self.run("rexpad", "--list", key, *args, stdin=stdin,
                        env={**self.env, "XDG_STATE_HOME": str(root or self.writer)})

    def start(self, restore=False):
        report = self.rx("config", "check", str(self.config))
        assert str(self.module) in report, report
        with self.log.open("w") as log:
            self.server = subprocess.Popen(
                ("rex", "server", "run", "--listen", self.rex[2],
                 "--state-dir", str(self.root / "state"), f"--restore={str(restore).lower()}",
                 "--config", str(self.config)),
                cwd=self.root, env=self.env, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True,
            )

    def stop(self):
        try:
            self.rx("server", "stop")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if self.server.poll() is None:
                self.server.terminate()
        try:
            self.server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(self.server.pid, signal.SIGKILL)
            self.server.wait(timeout=5)

    def pane(self, key="alpha", root=None):
        # Keep each pane on its own anchor to avoid shrinking the captured frame.
        session = self.rx("new", "lab", "--shell=none", "--", "/bin/sleep", "600")
        blocks = json.loads(self.rx("block", "list", "-s", session, "--json"))
        anchor = blocks["blocks"][0]["block_id"]
        return self.open_pane(session, anchor, key, root)

    def open_pane(self, session, anchor, key="alpha", root=None):
        block = self.rx("block", "new", "-s", session, "-b", anchor, KIND,
                        json.dumps({"list": key, "state_home": str(root or self.writer)}))
        pane = (session, anchor, block)
        self.rx("block", "send-key", *self.target(pane), "r")
        return pane

    @staticmethod
    def target(pane):
        return "-s", pane[0], "-b", pane[2]

    def close(self, pane):
        self.rx("block", "close", "-s", pane[0], pane[2])

    def info(self, pane):
        return json.loads(self.rx("block", "call", *self.target(pane), "info"))

    def capture(self, pane):
        return self.rx("block", "capture", *self.target(pane), "--trim")

    def expect(self, pane, status, *, first=None, parts=(), absent=(), rows=None, percent=None, seconds=5):
        def matches(sample):
            info, screen = sample
            lines = screen.splitlines()
            positions = [screen.find(part) for part in parts]
            return (info["status"] == status
                    and (first is None or (lines and lines[0] == first))
                    and (percent is None or (lines and lines[0].endswith(f" {percent}%")))
                    and (rows is None or tuple(lines[1:]) == rows)
                    and all(pos >= 0 for pos in positions)
                    and positions == sorted(positions)
                    and all(part not in screen for part in absent))

        return until(f"{status} {first} {parts}", lambda: (self.info(pane), self.capture(pane)),
                     matches, seconds)

    def write(self, value, key="alpha"):
        if not isinstance(value, bytes):
            value = json.dumps(value).encode()
        dest = self.folder / f"{key}.json"
        fd = os.open(dest.with_suffix(".incoming"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as incoming:
            incoming.write(value)
        dest.with_suffix(".incoming").replace(dest)

    def count(self, marker):
        return len(re.findall(rf"\b{marker}\b", self.log.read_text()))


def idle(lab, *panes):
    before = [lab.info(pane) for pane in panes]
    time.sleep(2)
    after = [lab.info(pane) for pane in panes]
    for old, new in zip(before, after):
        assert 3 <= new["polls"] - old["polls"] <= 5, (old, new)
        assert new["changes"] == old["changes"], (old, new)


def bindings(lab):
    lab.pad("set", stdin="# Wrong\n- [ ] Other root\n", root=lab.wrong_root)
    alpha = lab.pane()
    lab.expect(alpha, "waiting", first="Waiting for list", absent=("Other root",))
    for pane in (lab.pane(root=lab.wrong_root), lab.pane("../alpha")):
        info, _ = lab.expect(pane, "invalid", first="Invalid binding", absent=("Other root",))
        assert info["polls"] == 1, info
        time.sleep(0.6)
        assert lab.info(pane) == info
        lab.close(pane)

    (lab.folder / "link.json").symlink_to(lab.wrong_root / "rexpad" / "alpha.json")
    os.mkfifo(lab.folder / "pipe.json", mode=0o600)
    for key in ("link", "pipe"):
        pane = lab.pane(key)
        lab.expect(pane, "unavailable", first="Unavailable", absent=("Other root",))
        lab.close(pane)

    pane = lab.pane("close-during-refresh")
    before = lab.info(pane)
    assert before["polls"] == 1 and before["changes"] == 0, before
    markers = lab.count(CLOSE_MARKER)
    assert markers == 1, markers
    time.sleep(2)
    assert lab.info(pane) == before
    assert lab.count(CLOSE_MARKER) == markers
    lab.close(pane)
    return alpha


def cli_transitions(lab, pane):
    changes = (
        (("set",), "# Work\n- [ ] A\n", 0, ("[ ] A",)),
        (("add", "B"), None, 0, ("[ ] A", "[ ] B")),
        (("start", "1"), None, 25, ("[~] A", "[ ] B")),
        (("next",), None, 75, ("[x] A", "[~] B")),
        (("done", "2"), None, 100, ("[x] A", "[x] B")),
        (("edit", "2", "C"), None, 100, ("[x] A", "[x] C")),
        (("rm", "2"), None, 100, ("[x] A",)),
        (("progress", "Work", "0"), None, 0, ("[x] A",)),
    )
    flags = {"pending": "[ ]", "active": "[~]", "done": "[x]"}
    markers = {"[ ]": "○", "[~]": "▶", "[x]": "✓"}
    for command, stdin, percent, expected in changes:
        lab.pad(*command, stdin=stdin)
        saved = json.loads(lab.pad("get", "--json"))
        assert len(saved["groups"]) == 1, saved
        items = saved["groups"][0]["items"]
        assert tuple(f'{flags[item["status"]]} {item["text"]}' for item in items) == expected
        rows = tuple(f"{markers[row[:3]]}{row[3:]}" for row in expected)
        lab.expect(pane, "ready", parts=("Work", *rows),
                   absent=("Unavailable",), rows=rows, percent=percent)
    lab.pad("clear")
    lab.expect(pane, "empty", first="Empty list", absent=("✓ A",))


def format_and_recovery(lab, alpha):
    file = lab.folder / "alpha.json"
    for value in ({"next_id": 1}, {"next_id": 1, "groups": None},
                  {"next_id": 1, "groups": {}}):
        lab.write(value)
        lab.expect(alpha, "empty", first="Empty list")
    lab.write({"next_id": 1, "groups": [{"title": "Null Items", "items": None}]})
    lab.expect(alpha, "ready", parts=("Null Items",), percent=0)

    lab.write(snapshot("Wide 🐈", ("雪 αβ " + "wrap " * 24, *("overflow" for _ in range(50)))))
    _, screen = lab.expect(alpha, "ready", parts=("Wide 🐈", "○ 雪 αβ", "\n  wrap", "..."))
    assert screen.splitlines()[-1] == "...", screen
    lab.write(snapshot("Title\n\x00\x1b\x7f\x85End", ("Task\n\x00\x1b\x7f\x85End",)))
    lab.expect(alpha, "ready", parts=("Title     End", "○ Task     End"))

    byte_cap = 1_048_576
    encoded = json.dumps(snapshot("Padded")).encode()
    group_cap = {"next_id": 1, "groups": [{"title": "Groups"}] * 64}
    item_cap = snapshot("Items", ("A",) * 512)
    field_cap = snapshot("Field", ("F" * 4096,))
    text_cap = snapshot("Combined", ("C" * 4096,) * 15 + ("C" * (4096 - len("Combined")),))
    boundaries = (
        ("Groups", group_cap, {"next_id": 1, "groups": group_cap["groups"] + [{"title": "extra"}]}),
        ("Items", item_cap, snapshot("Items", ("A",) * 513)),
        ("Field", field_cap, snapshot("Field", ("F" * 4097,))),
        ("Combined", text_cap, snapshot("Combined", ("C" * 4096,) * 15 + ("C" * (4097 - len("Combined")),))),
        ("Padded", encoded.ljust(byte_cap), encoded.ljust(byte_cap + 1)),
    )
    for label, good, _ in boundaries:
        lab.write(good)
        lab.expect(alpha, "ready", parts=(label,))

    lab.pad("set", stdin="# Work\n- [ ] A\n")
    exact = file.read_bytes()
    lab.expect(alpha, "ready", parts=("Work", "○ A"))
    duplicate = snapshot(texts=("A", "B"))
    duplicate["groups"][0]["items"][1]["id"] = 1
    invalid_status = snapshot()
    invalid_status["groups"][0]["items"][0]["status"] = "other"
    fractional = snapshot()
    fractional["groups"][0]["items"][0]["id"] = 1.5
    progress = snapshot()
    progress["groups"][0]["progress"] = 1.01
    bad_values = [bad for _, _, bad in boundaries] + [
        b"{", duplicate, invalid_status, fractional, {**snapshot(), "version": 1},
        {**snapshot(), "schema_version": 1}, progress,
        {**snapshot(), "next_id": 0},
    ]

    def recover():
        lab.expect(alpha, "unavailable", first="Unavailable", parts=("Work", "○ A"))
        lab.write(exact)
        lab.expect(alpha, "ready", parts=("Work", "○ A"), absent=("Unavailable",))

    for value in bad_values:
        lab.write(value)
        recover()
    file.unlink()
    recover()
    file.chmod(0)
    recover()


def lifecycle(lab, alpha):
    second = lab.pane()
    lab.pad("set", stdin="# Work\n- [ ] Separate\n", key="beta")
    beta = lab.pane("beta")
    lab.expect(beta, "ready", parts=("○ Separate",))
    lab.pad("add", "Sequential one")
    lab.pad("add", "Sequential two")
    for pane in (alpha, second):
        lab.expect(pane, "ready", parts=("○ A", "○ Sequential one", "○ Sequential two"))
    for i in range(40):
        lab.write(snapshot(texts=(f"Rapid marker {i}",)))
    for pane in (alpha, second):
        lab.expect(pane, "ready", parts=("○ Rapid marker 39",))
    lab.expect(beta, "ready", parts=("○ Separate",), absent=("Rapid marker",))
    idle(lab, alpha, second, beta)

    lab.close(second)
    lab.close(beta)
    start = time.monotonic()
    lab.write(snapshot(texts=("Timed update",)))
    try:
        until("active capture latency", lambda: lab.capture(alpha),
              lambda screen: "○ Timed update" in screen,
              1 - (time.monotonic() - start))
    except AssertionError as error:
        observed = lab.expect(alpha, "ready", parts=("○ Timed update",))
        raise AssertionError(f"Timing check failed, eventual capture was {observed!r}") from error
    print(f"Active capture latency {(time.monotonic() - start) * 1000:.0f} ms", flush=True)

    for i in range(2):
        before = lab.info(alpha)
        with lab.module.open("a") as module:
            module.write(f"\n-- smoke reload {i}\n")
        lab.rx("config", "reload")
        fresh = until("reload resets counters on the original block", lambda: lab.info(alpha),
                      lambda info: info["status"] == "ready" and info["polls"] < before["polls"])
        assert fresh["list"] == "alpha" and fresh["state_home"] == str(lab.writer), fresh
        assert fresh["changes"] == 1, fresh
        lab.rx("block", "send-key", *lab.target(alpha), "r")
        lab.expect(alpha, "ready", parts=("○ Timed update",))
        idle(lab, alpha)

    for i in range(2):
        markers = lab.count(MARKER)
        until("refresh marker while open", lambda: lab.count(MARKER), lambda count: count > markers)
        lab.close(alpha)
        time.sleep(1)
        markers = lab.count(MARKER)
        time.sleep(2)
        assert lab.count(MARKER) == markers, "refresh continued after closing all viewers"
        lab.pad("set", stdin=f"# Work\n- [ ] Written while closed {i}\n")
        alpha = lab.open_pane(*alpha[:2])
        info, _ = lab.expect(alpha, "ready", parts=(f"○ Written while closed {i}",))
        assert info["list"] == "alpha" and info["changes"] == 1, info
        idle(lab, alpha)


def main():
    if os.geteuid() == 0:
        raise SystemExit("Run as an unprivileged user to test denied reads.")
    with tempfile.TemporaryDirectory(prefix="rexpad-smoke-") as temp:
        lab = Lab(Path(temp))
        lab.start()
        try:
            until("plugin availability", lambda: lab.rx("block", "types"),
                  lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                                    for line in types.splitlines()), 10)
            alpha = bindings(lab)
            cli_transitions(lab, alpha)
            print("Bindings and CLI transitions passed.", flush=True)
            format_and_recovery(lab, alpha)
            print("Display, schema limits and recovery passed.", flush=True)
            lifecycle(lab, alpha)
        except Exception as error:
            if isinstance(error, subprocess.CalledProcessError):
                print(error.stderr)
            print(lab.log.read_text()[-6000:])
            raise
        finally:
            lab.stop()
        log = lab.log.read_text()
        errors = [line for line in log.splitlines()
                  if re.search(r"\b(error|panic|traceback)\b", line, re.I)]
        assert not errors, errors
    print("Rexpad smoke checks passed.")


if __name__ == "__main__":
    main()

"""Temporary Rex checklist review on a private Lab or the explicitly selected live server."""

import argparse
from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import stat
import subprocess
import sys
from tempfile import NamedTemporaryFile
import time

from smoke import KIND, SOURCE, Lab, until
from viewer import keypress


NAME = "graphicsreview"
SESSION = "Rexpad Graphics"
FLAVORS = {label: f"local.{NAME}.{label.lower()}" for label in
           ("Current", "Restrained", "Rich", "Plain")}
MODES = {"Current": "baseline", "Restrained": "restrained", "Rich": "rich", "Plain": "plain"}
BLOCK_MODES = {**FLAVORS, "Split Current": FLAVORS["Current"],
               "Split Restrained": FLAVORS["Restrained"]}
STATE_HOME = (SOURCE / "rexpad_feed.lua").read_text().split(
    "local function canonical_root", 1)[0].split("local function state_home()", 1)[1]
INITIAL = "Check rendering"
FINAL = "FINAL ACTIVE"


class ReviewError(RuntimeError):
    """A review setup, safety check or rollback could not be completed."""


def digest(data):
    return sha256(data).hexdigest()


def directory(path):
    if (not path.is_absolute() or path.resolve() != path or not path.is_dir()
            or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o022):
        raise ReviewError("Expected a canonical owner-controlled directory")
    return path


def file_data(path):
    directory(path.parent)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise ReviewError("Expected an owner-controlled regular file")
        return source.read(), stat.S_IMODE(info.st_mode), (info.st_dev, info.st_ino)


def exists(path):
    return os.path.lexists(path)


def exclusive(path, data, mode=0o600):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode), "wb") as output:
        output.write(data)


def replace(path, data, expected):
    with NamedTemporaryFile(dir=path.parent, prefix=f".{NAME}-", delete=False) as output:
        staged = Path(output.name)
        try:
            os.fchmod(output.fileno(), expected[1])
            output.write(data)
            output.close()
            if file_data(path) != expected:
                raise ReviewError("File changed during review operation")
            staged.replace(path)
        finally:
            staged.unlink(missing_ok=True)


def remove(path, expected):
    if file_data(path) != expected:
        raise ReviewError("File changed during review cleanup")
    path.unlink()


def manifest_path(lab):
    return directory(lab.root) / "manifest.json"


def load(lab):
    path = manifest_path(lab)
    data, mode, _ = file_data(path)
    if mode != 0o600:
        raise ReviewError("Recovery manifest must be private")
    m = json.loads(data)
    if m["config"] != str(lab.config) or m["writer"] != str(lab.writer):
        raise ReviewError("Recovery adapter differs from the original review")
    return m


def save(lab, m, create=False):
    path = manifest_path(lab)
    data = json.dumps(m, indent=2).encode()
    if create:
        exclusive(path, data)
    else:
        replace(path, data, file_data(path))


def source_module():
    def source(name):
        return (SOURCE / name).read_text()

    nav = source("rexpad_nav.lua").replace('local view = require("rexpad_view")', "", 1)
    treatment = source("tests/treatment_view.lua").replace(
        'rich or mode == "restrained"', 'rich or mode == "restrained" or mode == "plain"', 1
    ).replace('quiet and item.status == "done"', 'quiet and mode ~= "plain" and item.status == "done"', 1)
    viewer = source("rexpad.lua").replace('local feed = require("rexpad_feed")', "", 1).replace(
        'local nav = require("rexpad_nav")', 'local nav = make_nav(treat(base, mode))', 1
    ).replace('name = "local.rexpad.tasks"', 'name = flavor', 1)
    declarations = (
        f"local feed = (function()\n{source('rexpad_feed.lua')}\nend)()\n"
        f"local base = (function()\n{source('rexpad_view.lua')}\nend)()\n"
        f"local treat = (function()\n{treatment}\nend)()\n"
        f"local function make_nav(view)\n{nav}\nend\n"
        f"local function register(flavor, mode)\n{viewer}\nend\n"
    )
    return (declarations + "".join(
        f'register("{flavor}", "{MODES[label]}")\n' for label, flavor in FLAVORS.items()
    )).encode()


def fixture(action):
    if action == "warn":
        return b"{"
    if action not in ("restore", "update"):
        raise ValueError(f"Unknown review action {action!r}")
    updated = action == "update"
    return json.dumps({
        "next_id": 34,
        "groups": [{
            "title": "Review",
            "progress": 0.33 if updated else 0.25,
            "items": [
                {"id": 1, "status": "done", "text": "Read notes"},
                {"id": 2, "status": "done" if updated else "active", "text": INITIAL},
                {"id": 3, "status": "pending", "text": "Compare the narrow display with the full width checklist"},
            ],
        }, {
            "title": "Pinned",
            "progress": 0.50,
            "items": [
                {"id": number, "status": "active" if updated and number == 33
                 else ("done" if number % 2 == 0 else "pending"),
                 "text": FINAL if updated and number == 33 else f"Review notes {number:02d}"}
                for number in range(4, 34)
            ],
        }],
    }).encode()


def call(lab, *args):
    index = args.index("--") if "--" in args else len(args)
    return json.loads(lab.rx(*args[:index], "--json", *args[index:]))


def sessions(lab):
    rows = call(lab, "session", "list")["sessions"] or []
    return {row["session_id"]: row["label"] for row in rows}


def placements(lab, ident):
    rows = call(lab, "block", "list", "-s", ident)["blocks"] or []
    return {row["block_id"]: [row["flavor"], row.get("window_id")] for row in rows}


def inventory(lab):
    return {ident: placements(lab, ident) for ident in sessions(lab)}


def originals(lab, m):
    current = inventory(lab)
    if any(ident not in current or any(current[ident].get(block) != role
                                      for block, role in blocks.items())
           for ident, blocks in m["originals"].items()):
        raise ReviewError("Original block identities changed")


def types(lab):
    creators = call(lab, "block", "types")["creators"]
    return {flavor["flavor"] for creator in creators for flavor in creator["flavors"] or []}


def registration(lab, present):
    def matches(available):
        review = {item for item in available if item.startswith(f"local.{NAME}.")}
        return KIND in available and review == (set(FLAVORS.values()) if present else set())
    until("expected reference and review registration", lambda: matches(types(lab)), bool)


def diagnostics(report):
    return sorted([item["severity"], item["message"]] for item in report.get("diagnostics") or [])


def config_check(lab, expected, present):
    report = call(lab, "config", "check", str(lab.config))
    plugins = [p for p in report["plugins"] or [] if p["name"] == NAME or p.get("module") == NAME]
    module = lab.config.with_name(f"{NAME}.lua")
    valid = (len(plugins) == 1 and plugins[0]["enabled"] and plugins[0]["name"] == NAME
             and plugins[0].get("module") == NAME and plugins[0].get("module_file") == str(module))
    if (diagnostics(report) != expected or report.get("plugins_incomplete")
            or report["path"] != str(lab.config) or not report["exists"]
            or (not valid if present else bool(plugins))):
        raise ReviewError("Config diagnostics or review registration differ from the expected state")
    return report


def reload(lab, m):
    result = call(lab, "config", "reload")
    if diagnostics(result) != m["diagnostics"]:
        raise ReviewError("Unexpected diagnostics after config reload")


def options(lab, m):
    return json.dumps({"list": m["list"], "state_home": str(lab.writer)})


def capture(lab, m, block, fmt="text"):
    return lab.rx("block", "capture", "-s", m["session"], "-b", block, f"--format={fmt}", "--trim")


def expect_text(lab, m, block, marker):
    return until(f"synthetic marker {marker!r}", lambda: marker in capture(lab, m, block), bool)


def remember_window(lab, m, label, window):
    m["windows"][label] = window["window_id"]
    m["anchors"][label], = window["block_ids"]
    m["pending"] = None
    save(lab, m)


def new_window(lab, m, label):
    m["pending"] = f"create window {label}"
    save(lab, m)
    window = call(lab, "window", "new", "-s", m["session"], label,
                  "--focus=false", "--shell=none", "--", "/bin/sleep", "1800")
    remember_window(lab, m, label, window)


def new_block(lab, m, label, flavor, anchor, ratio=50):
    m["pending"] = f"create block {label}"
    save(lab, m)
    m["blocks"][label] = lab.rx("block", "new", "-s", m["session"], "-b", anchor,
                                "--focus=false", "--ratio", str(ratio), flavor, options(lab, m))
    m["pending"] = None
    save(lab, m)
    return m["blocks"][label]


def close_block(lab, m, block):
    lab.rx("block", "close", "-s", m["session"], block)


def close_reference(lab, m):
    if "Reference check" not in m["windows"]:
        return
    check_owned(lab, m)
    actual = placements(lab, m["session"])
    for block in (m["blocks"].get("Reference"), m["anchors"]["Reference check"]):
        if block in actual:
            close_block(lab, m, block)
    m["blocks"].pop("Reference", None)
    del m["anchors"]["Reference check"], m["windows"]["Reference check"]
    save(lab, m)


def reference(lab, m):
    # The production flavor is exercised only with the same synthetic review list.
    close_reference(lab, m)
    new_window(lab, m, "Reference check")
    anchor = m["anchors"]["Reference check"]
    try:
        block = new_block(lab, m, "Reference", KIND, anchor, ratio=75)
        pane = m["session"], anchor, block
        keypress(lab, pane, "r")
        expect_text(lab, m, block, "Read notes")
        keypress(lab, pane, "ctrl+f", "n", "o", "t", "e", "s", "enter")
        expect_text(lab, m, block, "1/32 notes")
        keypress(lab, pane, "n")
        expect_text(lab, m, block, "2/32 notes")
    finally:
        close_reference(lab, m)


def owned_placements(m):
    anchors = {block: ["com.superlogical.terminal.shell", m["windows"][label]]
               for label, block in m["anchors"].items()}
    panes = {}
    for label, block in m["blocks"].items():
        window = label.split(" ")[0] if label.startswith("Split ") else label
        if label == "Reference":
            window = "Reference check"
        panes[block] = [BLOCK_MODES.get(label, KIND), m["windows"][window]]
    return {**anchors, **panes}


def check_owned(lab, m, complete=False):
    if m["pending"] is not None:
        raise ReviewError("A Rex operation has an unknown outcome. Recovery metadata retained")
    if m["session"] not in sessions(lab):
        if complete:
            raise ReviewError("Review session is missing")
        return False
    actual = placements(lab, m["session"])
    expected = owned_placements(m)
    if any(expected.get(block) != role for block, role in actual.items()):
        raise ReviewError("Review session contains foreign or moved blocks. Recovery metadata retained")
    if complete and set(actual) != {m["blocks"][label] for label in BLOCK_MODES}:
        raise ReviewError("Review block identities changed")
    return True


def list_path(lab, m):
    return directory(lab.writer / "rexpad") / f"{m['list']}.json"


def replace_list(lab, m, action):
    path = list_path(lab, m)
    previous = file_data(path)
    if previous[1] != 0o600 or digest(previous[0]) not in m["list_digests"]:
        raise ReviewError("Synthetic writer file was changed externally")
    data = fixture(action)
    m["list_digests"] = [digest(previous[0]), digest(data)]
    save(lab, m)
    replace(path, data, previous)
    m["list_digests"] = [digest(data)]
    m["action"] = action
    save(lab, m)


def preflight(lab):
    if exists(manifest_path(lab)):
        raise ReviewError("A review recovery record already exists")
    directory(lab.writer / "rexpad")
    config = file_data(lab.config)
    module = lab.config.with_name(f"{NAME}.lua")
    if exists(module) or NAME.encode() in config[0]:
        raise ReviewError("Review plugin name collides with an existing file or registration")
    if getattr(lab, "live", False):
        default = call(lab, "config", "check")
        if default["path"] != str(lab.config):
            raise ReviewError("Rex default config path differs from the review config")
    report = call(lab, "config", "check", str(lab.config))
    prior = diagnostics(report)
    if any(not (getattr(lab, "live", False) and severity == "warning"
                and "0.20.2" in message and "leaf" in message.lower()
                and "no such file or directory" in message.lower())
           for severity, message in prior):
        raise ReviewError("Baseline config has unexpected diagnostics")
    config_check(lab, prior, False)
    registration(lab, False)
    if SESSION in sessions(lab).values():
        raise ReviewError("Review session label collides with an existing session")
    return config, prior


def setup(lab):
    config, prior = preflight(lab)
    module = lab.config.with_name(f"{NAME}.lua")
    unique = secrets.token_hex(12)
    line = f'rex.plugin {{name = "{NAME}", module = "{NAME}"}} -- {unique}\n'
    bundle = source_module()
    data = fixture("restore")
    m = {"config": str(lab.config), "writer": str(lab.writer),
         "config_digest": digest(config[0]), "module_digest": None,
         "line": line, "separator": "" if not config[0] or config[0].endswith(b"\n") else "\n",
         "diagnostics": prior, "registration_written": False, "reload_pending": False,
         "originals": inventory(lab), "session": None, "blocks": {}, "anchors": {},
         "windows": {}, "list": f"{NAME}-{unique}", "list_digests": [], "action": "restore",
         "pending": None, "phase": "install", "started": time.time()}
    save(lab, m, create=True)
    try:
        exclusive(list_path(lab, m), data)
        m["list_digests"] = [digest(data)]
        save(lab, m)
        m["pending"] = "create review session"
        save(lab, m)
        session = call(lab, "new", SESSION, "--window", "Current", "--shell=none",
                       "--", "/bin/sleep", "1800")
        m["session"] = session["session_id"]
        remember_window(lab, m, "Current", session["initial_windows"][0])
        exclusive(module, bundle)
        m["module_digest"] = digest(bundle)
        m["registration_written"] = True
        save(lab, m)
        replace(lab.config, config[0] + (m["separator"] + line).encode(), config)
        config_check(lab, prior, True)
        m["reload_pending"] = True
        save(lab, m)
        reload(lab, m)
        registration(lab, True)
        reference(lab, m)
        originals(lab, m)
        for label in (*FLAVORS, "Split"):
            if label != "Current":
                new_window(lab, m, label)
            anchor = m["anchors"][label]
            if label == "Split":
                split = new_block(lab, m, "Split Current", FLAVORS["Current"], anchor)
                new_block(lab, m, "Split Restrained", FLAVORS["Restrained"], split)
            else:
                new_block(lab, m, label, FLAVORS[label], anchor)
            close_block(lab, m, anchor)
        check_owned(lab, m, complete=True)
        for label in BLOCK_MODES:
            keypress(lab, (m["session"], None, m["blocks"][label]), "r")
            expect_text(lab, m, m["blocks"][label], INITIAL)
        m["phase"] = "ready"
        save(lab, m)
        return m
    except BaseException:
        cleanup(lab)
        raise


def cleanup(lab):
    if not exists(manifest_path(lab)):
        return
    m = load(lab)
    session_exists = check_owned(lab, m)
    module = lab.config.with_name(f"{NAME}.lua")
    if m["module_digest"] is not None and exists(module):
        if digest(file_data(module)[0]) != m["module_digest"]:
            raise ReviewError("Review module changed externally. Recovery metadata retained")

    m["phase"] = "cleanup"
    save(lab, m)
    if session_exists and m["reload_pending"]:
        if m["action"] != "restore":
            replace_list(lab, m, "restore")
        if "Cleanup" not in m["windows"]:
            new_window(lab, m, "Cleanup")
        for block in set(placements(lab, m["session"])) & {
                m["blocks"][label] for label in BLOCK_MODES if label in m["blocks"]}:
            close_block(lab, m, block)

    if m["registration_written"]:
        config = file_data(lab.config)
        line = m["line"].encode()
        lines = config[0].splitlines(keepends=True)
        if lines.count(line) == 1:
            index = lines.index(line)
            del lines[index]
            if m["separator"] and index == len(lines):
                lines[-1] = lines[-1][:-1]
            replace(lab.config, b"".join(lines), config)
        elif NAME.encode() in config[0] or lines.count(line) > 1:
            raise ReviewError("Appended review line changed externally. Recovery metadata retained")
        m["registration_written"] = False
        save(lab, m)

    if m["reload_pending"]:
        config_check(lab, m["diagnostics"], False)
        reload(lab, m)
        registration(lab, False)
        m["reload_pending"] = False
        m["reference_pending"] = session_exists
        save(lab, m)
    if m.get("reference_pending") and session_exists:
        reference(lab, m)
        m["reference_pending"] = False
        save(lab, m)

    if check_owned(lab, m):
        lab.rx("session", "kill", m["session"])
        if m["session"] in sessions(lab):
            raise ReviewError("Review session remained after cleanup")
    if m["module_digest"] is not None and exists(module):
        current = file_data(module)
        if digest(current[0]) != m["module_digest"]:
            raise ReviewError("Review module changed externally. Recovery metadata retained")
        remove(module, current)
    path = list_path(lab, m)
    if m["list_digests"] and exists(path):
        current = file_data(path)
        if current[1] != 0o600 or digest(current[0]) not in m["list_digests"]:
            raise ReviewError("Synthetic writer file changed externally. Recovery metadata retained")
        remove(path, current)

    registration(lab, False)
    try:
        originals(lab, m)
    finally:
        path = manifest_path(lab)
        remove(path, file_data(path))


def change(lab, action):
    payload = fixture(action)
    m = load(lab)
    check_owned(lab, m, complete=True)
    # Inspect each loaded pane before and after the atomic write. Manual scroll
    # and active searches can intentionally keep the active row out of view.
    def changes(block):
        info = call_info(lab, m, block)
        return info["changes"], info["status"]

    status = "unavailable" if action == "warn" else "ready"
    changed = digest(payload) not in m["list_digests"]
    before = {label: changes(block)[0] for label, block in m["blocks"].items() if label in BLOCK_MODES}
    replace_list(lab, m, action)
    for label, count in before.items():
        block = m["blocks"][label]
        until("updated review pane", lambda: changes(block),
              lambda sample: sample[1] == status and (not changed or sample[0] > count))
        frame = capture(lab, m, block)
        if not frame or (("Unavailable" in frame) != (action == "warn")):
            raise ReviewError("Review capture did not reflect the writer status")
    return action


def call_info(lab, m, block):
    return json.loads(lab.rx("block", "call", "-s", m["session"], "-b", block, "info"))


def collect(lab):
    m = load(lab)
    check_owned(lab, m, complete=True)
    return {
        label: {fmt: capture(lab, m, m["blocks"][label], fmt) for fmt in ("text", "vt", "html")}
        for label in BLOCK_MODES
    }


class Live:
    live = True
    target = staticmethod(Lab.target)
    socket = "unix:///run/rex/server.sock"

    def __init__(self, root):
        self.root = directory(root)
        if stat.S_IMODE(root.stat().st_mode) != 0o700:
            raise ReviewError("The private root must have mode 0700")
        default = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "rex" / "init.lua"
        self.config = Path(os.environ.get("REX_CONFIG") or default)
        # Use the same server-side environment lookup as rexpad_feed.lua.
        code = "local function state_home()" + STATE_HOME + '\nreturn state_home()'
        home = call(self, "do", "-s", "49d68f", "-b", "1f67c2", "-e", code)
        if not isinstance(home, str):
            raise ReviewError("The server did not provide a canonical writer root")
        self.writer = directory(Path(home))

    def rx(self, *args):
        timeout = 10 if args[0] == "config" else 3
        command = ("rex", "-S", self.socket, "--autostart=false", f"--timeout={timeout - 1}s", *args)
        try:
            result = subprocess.run(command, timeout=timeout, check=True,
                                    capture_output=True, text=True)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            raise ReviewError(f"Rex {' '.join(args[:2])} failed or timed out") from None
        return result.stdout.strip()


@contextmanager
def live_lock(root):
    path = directory(root) / ".lock"
    with os.fdopen(os.open(path, os.O_CREAT | os.O_NOFOLLOW | os.O_RDWR, 0o600), "r+") as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise ReviewError("Review lock must be a regular file")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("action", choices=("setup", "update", "warn", "restore", "collect", "cleanup"))
    args = parser.parse_args()
    try:
        with live_lock(args.root):
            lab = Live(args.root)
            if args.action == "setup":
                setup(lab)
            elif args.action == "cleanup":
                cleanup(lab)
            elif args.action == "collect":
                evidence = collect(lab)
                path = lab.root / f"capture-{time.time_ns()}.json"
                exclusive(path, json.dumps(evidence, ensure_ascii=False, indent=2).encode())
                print(f"Synthetic text, VT and HTML saved to {path.name}.")
                return
            else:
                change(lab, args.action)
            print(f"Review {args.action} verified.")
    except ReviewError as error:
        sys.exit(str(error))
    except (OSError, ValueError, KeyError, AssertionError):
        sys.exit("Review operation failed. Check the private root for recovery state.")


if __name__ == "__main__":
    main()

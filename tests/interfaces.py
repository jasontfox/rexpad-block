"""Probe graphics interfaces on a private headless Rex server."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from smoke import KIND, Lab, SOURCE, until


PROBE = SOURCE / "tests/interfaces.lua"
REQUESTED_SIZE = {"columns": 26, "rows": 11, "cell_width_px": 10, "cell_height_px": 20}


def size(lab, pane):
    response = json.loads(lab.rx("block", "call", *lab.target(pane), "size"))
    result = {key: response[key] for key in REQUESTED_SIZE}
    if any(type(value) is not int for value in result.values()):
        raise ValueError("Non-integer size field")
    return result


def resize(lab, pane, role):
    before = after = "unknown"
    try:
        before = size(lab, pane)
        try:
            lab.rx("api", "call", "-s", pane[0], "com.superlogical.terminal.resize",
                   json.dumps({"block_id": pane[2], "args": REQUESTED_SIZE}))
        except subprocess.CalledProcessError as error:
            after = size(lab, pane)
            if (role != "native" or "(status=409 code=conflict)" not in error.stderr
                    or after != before):
                raise
            status = "conflict"
        else:
            def sample():
                nonlocal after
                try:
                    after = size(lab, pane)
                except subprocess.CalledProcessError as error:
                    # A failed size request must abort rather than be retried by until.
                    return error
                return after

            observed = until(f"{role} resize", sample,
                             lambda value: isinstance(value, Exception)
                             or value == REQUESTED_SIZE, 10)
            if isinstance(observed, Exception):
                raise observed
            status = "applied"
    except Exception as error:
        raise RuntimeError(f"{role} resize ({type(error).__name__}) with "
                           f"before={before}, after={after}") from None
    return {"before": before, "after": after, "status": status}


def observe(lab):
    until("plugin availability", lambda: lab.rx("block", "types"),
          lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                            for line in types.splitlines()), 10)
    session = lab.rx("new", "interfaces", "--shell=none", "--", "/bin/sleep", "600")
    anchor, = json.loads(lab.rx("block", "list", "-s", session, "--json"))["blocks"]
    anchor = anchor["block_id"]
    block = lab.rx("block", "new", "-s", session, "-b", anchor, KIND,
                   json.dumps({"list": "interfaces", "state_home": str(lab.writer)}))
    pane = (session, anchor, block)

    config = json.loads(lab.run(
        *lab.rex, "do", "-s", session, "-", "--json",
        stdin="local config_probe = true\n" + PROBE.read_text(),
    ))
    lab.rx("block", "send-key", *lab.target(pane), "r")
    before = until("initial marker", lambda: lab.capture(pane),
                   lambda screen: "PROBE-0" in screen, 10)
    lab.rx("block", "send-key", *lab.target(pane), "j")
    after = until("changed marker", lambda: lab.capture(pane),
                  lambda screen: "PROBE-1" in screen, 10)
    styled = lab.rx("block", "capture", *lab.target(pane), "--format=vt", "--trim")
    vt = re.findall(r"\x1b\[([0-9;:]+)m", styled)
    contexts = json.loads(lab.rx("block", "call", *lab.target(pane), "report"))
    for name in ("create", "draw", "key"):
        if name not in contexts:
            raise AssertionError(f"Missing {name} callback inventory")
    for context in (config, *contexts.values()):
        for inventory in context.values():
            if inventory["dynamic"] == []:
                inventory["dynamic"] = {}

    return {
        "config": config, **contexts, "before": before, "after": after, "vt": vt,
        "resize": {
            "native": resize(lab, pane, "native"),
            "terminal": resize(lab, (session, anchor, anchor), "terminal"),
        },
    }


def run():
    if os.geteuid() == 0:
        raise RuntimeError("Run the interface probe as an unprivileged user.")
    with tempfile.TemporaryDirectory(prefix="rexpad-interfaces-") as temp:
        root = Path(temp)
        lab = Lab(root)
        shutil.copyfile(PROBE, lab.module)
        try:
            lab.start()
            report = observe(lab)
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                if lab.server.poll() is None:
                    raise RuntimeError("Private Rex server still running.")
    if root.exists() or (root / "sock").exists():
        raise RuntimeError("Private Rex state was not removed.")
    report["cleanup"] = True
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))

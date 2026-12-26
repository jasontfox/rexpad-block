"""Measure synthetic checklist updates on four private Linux Rex servers."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event, Lock, Thread
from time import monotonic, sleep

from graphics_fixtures import feed
from smoke import KIND, SOURCE, Lab, until
from viewer import check_log


CADENCE = 0.025
WAIT = 5
UPDATES = 30
FULL = ("current", "rich")
VIEW_BLOBS = {
    "current": "4d2b30e825d822b0bcba137302bf62f09634c382",
    "rich": "3aa131336aee46fe17bf778311d0c2035a3bfd1d",
}
PROC = Path("/proc")
TICKS = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")


def install(lab, mode):
    view = lab.root / "rexpad_view.lua"
    for name in ("rexpad.lua", "rexpad_feed.lua", "rexpad_nav.lua"):
        shutil.copyfile(SOURCE / name, lab.root / name)
    if mode == "current":
        view.write_bytes(subprocess.check_output(
            ("git", "show", "f5336e4:rexpad_view.lua"), cwd=SOURCE, timeout=3))
    elif mode == "rich":
        shutil.copyfile(SOURCE / view.name, view)
    else:
        raise ValueError(f"Unknown viewer mode {mode!r}")
    blob = subprocess.check_output(("git", "hash-object", str(view)), cwd=SOURCE,
                                   text=True, timeout=3).strip()
    assert blob == VIEW_BLOBS[mode], (mode, blob)


def instrument(lab):
    replacements = {
        "rexpad.lua": (
            ("        poll(self, cache.token)", "        cache.redraws = 0\n        poll(self, cache.token)"),
            ("        self:redraw()", "        cache.redraws = cache.redraws + 1\n        self:redraw()"),
            ("                changes = cache.changes,", "                changes = cache.changes,\n"
             "                redraws = cache.redraws,"),
        ),
        "rexpad_nav.lua": (
            ("    self:redraw()", "    self.cache.redraws = self.cache.redraws + 1\n    self:redraw()"),
        ),
    }
    for name, sites in replacements.items():
        path = lab.root / name
        source = path.read_text()
        for old, new in sites:
            assert source.count(old) == 1, (name, old)
            source = source.replace(old, new)
        path.write_text(source)


def stat(pid):
    try:
        fields = (PROC / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()
    except (FileNotFoundError, ProcessLookupError):
        return None
    return {
        "key": (pid, int(fields[19])),
        "parent": int(fields[1]),
        "cpu_seconds": (int(fields[11]) + int(fields[12])) / TICKS,
        "rss_bytes": int(fields[21]) * PAGE,
    }


def descendants(pid):
    # Linux builds can omit /proc/<pid>/task/<tid>/children.
    children = {}
    for entry in PROC.iterdir():
        if entry.name.isdecimal() and (sample := stat(int(entry.name))):
            children.setdefault(sample["parent"], []).append(sample)
    pending = [pid]
    found = {}
    while pending:
        for child in children.get(pending.pop(), ()):
            identity = child["key"]
            if identity not in found:
                found[identity] = child
                pending.append(identity[0])
    return found


class ProcessSamples:
    def __init__(self, pid):
        self.pid = pid
        self.seen = {}
        self.stop = Event()
        self.lock = Lock()
        self.error = None
        self.thread = Thread(target=self.observe)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()

    def observe(self):
        try:
            while not self.stop.is_set():
                self.sample()
                self.stop.wait(CADENCE)
        except Exception as error:
            self.error = error

    def sample(self):
        with self.lock:
            if self.error:
                raise self.error
            helpers = descendants(self.pid)
            for key, sample in helpers.items():
                self.seen[key] = sample["cpu_seconds"]
            return helpers, self.seen.copy()

    def phase(self):
        helpers, seen = self.sample()
        server = stat(self.pid)
        assert server is not None, "Private server exited during sampling"
        return {
            "server": {key: server[key] for key in ("cpu_seconds", "rss_bytes")},
            "helpers": {
                "count": len(helpers),
                "cpu_seconds": sum(sample["cpu_seconds"] for sample in helpers.values()),
                "rss_bytes": sum(sample["rss_bytes"] for sample in helpers.values()),
                "sampled_cpu_seconds_lower_bound": sum(seen.values()),
                "launches_lower_bound": len(seen),
            },
        }, set(helpers)


def open_panes(lab, count):
    panes = [lab.pane() for _ in range(count)]
    for pane in panes:
        lab.rx("block", "close", "-s", pane[0], pane[1])
    return panes


def close_panes(lab, panes):
    for pane in panes:
        lab.close(pane)
    def visible():
        return {block["block_id"] for pane in panes
                for block in json.loads(lab.rx("block", "list", "-s", pane[0], "--json"))["blocks"]}

    until("closed viewer blocks", visible, lambda ids: not any(pane[2] in ids for pane in panes))


def ready(lab, panes, index):
    for pane in panes:
        lab.expect(pane, "ready", parts=(f"short-{index} Read notes",))


def poll(sample, accepts, started, description):
    deadline = started + WAIT
    while monotonic() < deadline:
        value = sample()
        received = monotonic()
        if accepts(value) and received <= deadline:
            return (received - started) * 1000
        sleep(CADENCE)
    raise AssertionError(f"Missing {description} within {WAIT}s")


def timings(lab, panes, initial):
    rpc, capture, vt = [], [], []
    with ThreadPoolExecutor(max_workers=len(panes) + 1) as executor:
        for index in range(1, UPDATES + 1):
            update = feed("short", index)
            label, previous = (f"short-{i} Read notes" for i in (index, index - 1))

            def rpc_wait(pane, before):
                def changed(info):
                    assert info["status"] == "ready", (index, info["status"])
                    assert before <= info["changes"] <= before + 1, (index, info["changes"])
                    return info["changes"] == before + 1

                return poll(lambda: lab.info(pane), changed, started, "info.changes")

            def capture_wait(pane):
                return poll(lambda: lab.capture(pane),
                            lambda frame: label in frame and previous not in frame,
                            started, "plain frame")

            def converge(pane, before):
                rpc_wait(pane, before)
                capture_wait(pane)

            started = monotonic()
            lab.write(update)
            first_rpc = executor.submit(rpc_wait, panes[0], initial[0]["changes"] + index - 1)
            first_capture = executor.submit(capture_wait, panes[0])
            others = [executor.submit(converge, pane, info["changes"] + index - 1)
                      for pane, info in zip(panes[1:], initial[1:])]
            rpc.append(first_rpc.result())
            capture.append(first_capture.result())
            for result in others:
                result.result()

            sample = subprocess.run((*lab.rex, "block", "capture", *lab.target(panes[0]),
                                     "--format=vt", "--trim"),
                                    env=lab.env, cwd=lab.root, capture_output=True,
                                    check=True, timeout=3).stdout
            assert label.encode() in sample and previous.encode() not in sample, "Stale VT capture"
            vt.append(len(sample))
    return summarize(rpc), summarize(capture), vt


def summarize(samples):
    assert len(samples) == UPDATES
    return {
        "samples_ms": samples,
        "median_ms": median(samples),
        "p95_ms": sorted(samples)[28],
        "max_ms": max(samples),
        "at_least_1000": sum(sample >= 1000 for sample in samples),
    }


def changes(before, after, field):
    return [new[field] - old[field] for old, new in zip(before, after)]


def measure(lab, count, process):
    phases, flags = {}, []
    started = monotonic()

    def phase(name):
        phases[name], keys = process.phase()
        phases[name]["elapsed_seconds"] = monotonic() - started
        return keys

    baseline_helpers = phase("before_open")
    lab.write(feed("short", 0))
    panes = open_panes(lab, count)
    ready(lab, panes, 0)
    before_idle = [lab.info(pane) for pane in panes]
    phase("idle_start")
    sleep(3)
    phase("idle_end")
    after_idle = [lab.info(pane) for pane in panes]
    idle = changes(before_idle, after_idle, "redraws")
    assert changes(before_idle, after_idle, "changes") == [0] * count
    assert all(delta >= 1 for delta in changes(before_idle, after_idle, "polls")), "Idle polls missing"
    if any(idle):
        flags.append("Idle explicit redraw requests")

    rpc, capture, vt = timings(lab, panes, after_idle)
    phase("active_end")
    after_active = [lab.info(pane) for pane in panes]
    active = changes(after_idle, after_active, "redraws")
    if active != [UPDATES] * count:
        flags.append("Unexpected active explicit redraw count")
    for metric, values in (("rpc", rpc), ("capture", capture)):
        if values["p95_ms"] >= 1000:
            flags.append(f"{metric} p95 reached 1000 ms")

    closed_rss = []
    for cycle in range(3):
        if cycle:
            panes = open_panes(lab, count)
            ready(lab, panes, UPDATES)
            phase(f"cycle_{cycle}_open")
        close_panes(lab, panes)
        sleep(1)
        name = f"cycle_{cycle}_closed" if cycle else "closed"
        survivors = phase(name) - baseline_helpers
        phases[name]["helpers"]["survivors"] = len(survivors)
        if survivors:
            flags.append(f"Additional helper processes after {name}")
        closed_rss.append(phases[name]["server"]["rss_bytes"])
    sleep(10)
    survivors = phase("final_idle") - baseline_helpers
    phases["final_idle"]["helpers"]["survivors"] = len(survivors)
    if survivors:
        flags.append("Additional helper processes after final idle")
    if closed_rss[0] < closed_rss[1] < closed_rss[2]:
        flags.append("Server RSS grew after each reopen/close cycle")

    return {"rpc": rpc, "capture": capture, "vt_bytes": vt, "idle_redraws": idle,
            "active_redraws": active, "resources": {"phases": phases}, "flags": flags}


def run():
    version = subprocess.run(("rex", "version"), capture_output=True, check=True,
                             text=True, timeout=3).stdout.strip()
    assert version.startswith("rex 1.1.0-preview.4\n") and "api: revision 69 " in version
    conditions = {}
    for mode in FULL:
        for count in (1, 8):
            condition = f"{mode}-{count}"
            print(f"Measuring {condition}", file=sys.stderr, flush=True)
            with TemporaryDirectory(prefix="rexpad-rich-perf-") as temp:
                root = Path(temp)
                lab = Lab(root)
                failures = []
                seen = {}
                try:
                    install(lab, mode)
                    instrument(lab)
                    lab.start()
                    until("private plugin availability", lambda: lab.rx("block", "types"),
                          lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                                            for line in types.splitlines()))
                    with ProcessSamples(lab.server.pid) as process:
                        try:
                            conditions[condition] = measure(lab, count, process)
                        finally:
                            _, seen = process.sample()
                except Exception as error:
                    failures.append(f"{type(error).__name__}: {error}")
                finally:
                    if hasattr(lab, "server"):
                        lab.stop()
                        assert lab.server.poll() is not None
                        try:
                            check_log(lab)
                        except AssertionError as error:
                            failures.append(f"Server log: {error}")
                assert not any((sample := stat(pid)) and sample["key"] == (pid, birth)
                               for pid, birth in seen), "Sampled helper survived server exit"
                if failures:
                    conditions.setdefault(condition, {})["failures"] = failures
                    print(f"{condition}: {failures}", file=sys.stderr, flush=True)
            assert not root.exists(), "Private Lab directory survived cleanup"
    return {
        "rex_version": version,
        "view_blobs": VIEW_BLOBS,
        "cleanup": True,
        "polling": {
            "cadence_seconds_after_unsuccessful_request": CADENCE,
            "update_deadline_seconds": WAIT,
            "command_timeout_seconds": 3,
            "idle_seconds_minimum": 3,
            "final_idle_seconds_minimum": 10,
            "method": (
                "Measure monotonic time immediately before each atomic write to receipt of the "
                "first matching response. First-pane info and plain capture poll independently in "
                "parallel. Remaining panes poll info then capture concurrently by pane. "
                "Samples include CLI startup, polling overhead and scheduling. All panes "
                "must match before the following write."
            ),
            "vt_bytes": "Raw VT capture stdout after convergence, including trailing newline.",
            "wire_bytes": None,
        },
        "resource_sampling": {
            "interval_seconds_after_sample": CADENCE,
            "method": (
                "Build the private server descendant tree from /proc stat parent IDs and record "
                "user plus system CPU and resident pages for those processes. Phase readings are "
                "instantaneous and gathered in sequence. Helpers comprise process descendants "
                "including temporary pane anchors or Rex infrastructure. CLI probes run outside "
                "the server tree. A distinct sampled PID and start time counts once toward the "
                "launch lower bound. Helpers that exit or reparent between samples can be missed. "
                "Observed helper CPU omits time after last observation and CPU of missed helpers. "
                "RSS totals can count shared pages more than once. Close phases sample after a "
                "one-second settling period. RSS growth flags describe the sampled trend."
            ),
        },
        "conditions": conditions,
    }


if __name__ == "__main__":
    results = run()
    print(json.dumps(results, indent=2))
    if any("failures" in outcome for outcome in results["conditions"].values()):
        sys.exit(1)

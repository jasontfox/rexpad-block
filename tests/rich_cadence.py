"""Compare observation cadence on private one-pane Current and Rich Rex servers."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from graphics_fixtures import feed
from rich_perf import (
    CADENCE, UPDATES, WAIT, close_panes, descendants, install, instrument,
    open_panes, poll, stat, summarize,
)
from smoke import Lab
from treatments import capture_vt
from viewer import check_log, ready


def record(sample, errors, index, name):
    try:
        return sample()
    except (AssertionError, subprocess.SubprocessError) as error:
        errors.append({"write": index, "probe": name, "error": str(error)})
        return None


def report(samples):
    if all(sample is not None for sample in samples):
        return summarize(samples)
    return {"samples_ms": samples, "median_ms": None, "p95_ms": None,
            "max_ms": None, "at_least_1000": sum(
                sample is None or sample >= 1000 for sample in samples)}


def measure(lab, pane, *, vt=False, rpc=False):
    lab.write(feed("short", 0))
    poll(lambda: lab.capture(pane), lambda frame: "short-0 Read notes" in frame,
         monotonic(), "warm plain frame")
    idle_start = lab.info(pane)
    sleep(3)
    initial = lab.info(pane)
    idle_rss = stat(lab.server.pid)["rss_bytes"]
    plain_samples, rpc_samples, write_intervals, errors = [], [], [], []
    last_start = None

    with ThreadPoolExecutor(max_workers=2) as executor:
        for index in range(1, UPDATES + 1):
            update = feed("short", index)
            label, previous = (f"short-{i} Read notes" for i in (index, index - 1))

            def current(frame):
                return label in frame and previous not in frame

            def capture():
                return poll(lambda: lab.capture(pane), current, started, "plain frame")

            def capture_current_vt():
                assert current(capture_vt(lab, pane)), "Missing current VT frame"

            def changes():
                def matches(info):
                    expected = initial["changes"] + index
                    assert info["status"] == "ready" and expected - 1 <= info["changes"] <= expected, info
                    return info["changes"] == expected

                return poll(lambda: lab.info(pane), matches, started, "info.changes")

            started = monotonic()
            lab.write(update)
            if rpc:
                first_rpc = executor.submit(changes)
                first_plain = executor.submit(capture)
                rpc_samples.append(record(first_rpc.result, errors, index, "rpc"))
                plain_samples.append(record(first_plain.result, errors, index, "plain"))
            else:
                plain_samples.append(record(capture, errors, index, "plain"))
            if vt:
                record(capture_current_vt, errors, index, "vt")
            if last_start is not None:
                write_intervals.append((started - last_start) * 1000)
            last_start = started

    final = lab.info(pane)
    capture = report(plain_samples)
    rpc_report = report(rpc_samples) if rpc else None
    idle_redraws = initial["redraws"] - idle_start["redraws"]
    active_redraws = final["redraws"] - initial["redraws"]
    active_changes = final["changes"] - initial["changes"]
    flags = []
    if errors:
        flags.append("Probe errors or misses")
    if idle_redraws or initial["changes"] != idle_start["changes"]:
        flags.append("Extra idle redraws or changes")
    if active_redraws != UPDATES or active_changes != UPDATES:
        flags.append("Active redraws or changes did not match the write count")
    for name, summary in (("capture", capture), ("rpc", rpc_report)):
        if summary and summary["p95_ms"] is not None and summary["p95_ms"] >= 1000:
            flags.append(f"{name} p95 reached 1000 ms")
    return {
        "capture": capture, "rpc": rpc_report, "write_intervals_ms": write_intervals,
        "write_interval_median_ms": median(write_intervals), "idle_redraws": idle_redraws,
        "active_redraws": active_redraws, "active_changes": active_changes,
        "idle_server_rss_bytes": idle_rss, "errors": errors, "flags": flags,
    }


def trial(mode):
    conditions, flags = {}, []
    shutdown_errors, log_errors = [], []
    closed_rss = survivors = None
    with TemporaryDirectory(prefix="rexpad-rich-cadence-") as temp:
        root = Path(temp)
        lab = Lab(root)
        install(lab, mode)
        instrument(lab)
        try:
            lab.start()
            ready(lab)
            baseline = descendants(lab.server.pid)
            lab.write(feed("short", 0))
            pane, = open_panes(lab, 1)
            for name, options in (("plain-only", {}), ("plain-then-vt", {"vt": True}),
                                  ("parallel-rpc-and-plain", {"rpc": True})):
                print(f"Measuring {mode} {name}", file=sys.stderr, flush=True)
                try:
                    conditions[name] = measure(lab, pane, **options)
                except (AssertionError, subprocess.SubprocessError) as error:
                    conditions[name] = {"flags": ["Condition failed"], "error": str(error)}
            try:
                close_panes(lab, [pane])
                sleep(1)
                closed_rss = stat(lab.server.pid)["rss_bytes"]
                closed_helpers = descendants(lab.server.pid)
                survivors = len(closed_helpers.keys() - baseline.keys())
            except (AssertionError, subprocess.SubprocessError) as error:
                shutdown_errors.append(str(error))
        finally:
            if hasattr(lab, "server"):
                try:
                    before_stop = descendants(lab.server.pid)
                finally:
                    lab.stop()
                if lab.server.poll() != 0:
                    shutdown_errors.append(f"Private server stopped with status {lab.server.poll()}")
                try:
                    check_log(lab)
                except AssertionError as error:
                    flags.append("Private server log check failed")
                    log_errors = error.args[0]
                for pid, birth in before_stop:
                    sample = stat(pid)
                    if sample and sample["key"] == (pid, birth):
                        shutdown_errors.append(f"Private helper {pid} survived stop")
    assert not root.exists(), "Private Lab directory survived cleanup"
    if shutdown_errors:
        flags.append("Private shutdown check failed")
    if survivors:
        flags.append("Additional helper processes after close")
    rss = [result["idle_server_rss_bytes"] for result in conditions.values()
           if "idle_server_rss_bytes" in result]
    if len(rss) == 3 and rss[0] < rss[1] < rss[2]:
        flags.append("Server RSS increased across all three warmed idle snapshots")
    return {"conditions": conditions, "closed_server_rss_bytes": closed_rss,
            "additional_helpers_after_close": survivors, "cleanup": not shutdown_errors,
            "shutdown_errors": shutdown_errors, "private_log_errors": log_errors, "flags": flags}


def run():
    version = subprocess.run(("rex", "version"), check=True, capture_output=True,
                             text=True, timeout=3).stdout.splitlines()
    return {
        "rex_version": version,
        "poll_cadence_seconds_after_unsuccessful_request": CADENCE,
        "deadline_seconds": WAIT,
        "assumptions": [
            "Each version uses one private server with one pane and its anchor removed.",
            "Conditions are in execution order. Each warms short-0 for three seconds and "
            "attempts 30 sequential atomic writes.",
            "Latency starts immediately before each write and includes Rex CLI and polling costs.",
            "Plain and VT frames must contain the new label and omit the preceding label. "
            "Parallel mode also checks a one-step info.changes increment per write.",
            "Serial capture runs on the caller thread. Parallel mode submits RPC and then "
            "plain capture to a two-thread executor.",
            "The between-write VT command is outside the recorded plain latency.",
            "RPC counters at condition boundaries measure aggregate explicit redraws and changes "
            "without perturbing the observation patterns inside the timed loops.",
            "A missing sample is null and counts as a deadline miss. An incomplete probe series "
            "has no latency summary. Flagged conditions remain in the report.",
            "Sparse process snapshots can miss short-lived helpers. One close cannot establish "
            "a repeated-close trend. Fixed order leaves scheduler and poll-phase effects unresolved. "
            "These timings describe headless observations.",
        ],
        "versions": {mode: trial(mode) for mode in ("current", "rich")},
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

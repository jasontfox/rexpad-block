"""Compare probe cadence on a disposable one-pane baseline Rex server."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from client_perf import CADENCE, UPDATES, WAIT, close_panes, instrument, open_panes, poll, summarize
from graphics_fixtures import feed
from smoke import Lab
from treatments import capture_vt, install
from viewer import check_log, ready


def measure(lab, pane, *, vt=False, rpc=False):
    lab.write(feed("short", 0))
    sleep(3)
    poll(lambda: lab.capture(pane), lambda frame: "short-0 Read notes" in frame,
         monotonic(), "warm plain frame")
    initial = lab.info(pane)["changes"] if rpc else None
    plain_samples, rpc_samples, write_intervals = [], [], []
    last_start = None

    with ThreadPoolExecutor(max_workers=2) as executor:
        for index in range(1, UPDATES + 1):
            update = feed("short", index)
            label, previous = (f"short-{i} Read notes" for i in (index, index - 1))

            def current(frame):
                return label in frame and previous not in frame

            def capture():
                return poll(lambda: lab.capture(pane), current, started, "plain frame")

            def changes():
                def matches(info):
                    expected = initial + index
                    assert info["status"] == "ready" and expected - 1 <= info["changes"] <= expected
                    return info["changes"] == expected

                return poll(lambda: lab.info(pane), matches, started, "info.changes")

            started = monotonic()
            lab.write(update)
            if rpc:
                first_rpc = executor.submit(changes)
                first_plain = executor.submit(capture)
                rpc_samples.append(first_rpc.result())
                plain_samples.append(first_plain.result())
            else:
                plain_samples.append(capture())
            if vt:
                assert current(capture_vt(lab, pane)), "Stale VT capture"
            if last_start is not None:
                write_intervals.append((started - last_start) * 1000)
            last_start = started

    return {
        "capture": summarize(plain_samples),
        "rpc": summarize(rpc_samples) if rpc else None,
        "write_intervals_ms": write_intervals,
    }


def run():
    version = subprocess.run(("rex", "version"), check=True, capture_output=True,
                             text=True, timeout=3).stdout.splitlines()[0]
    with TemporaryDirectory(prefix="rexpad-client-cadence-") as temp:
        root = Path(temp)
        lab = Lab(root)
        install(lab, "baseline")
        instrument(lab)
        try:
            lab.start()
            ready(lab)
            lab.write(feed("short", 0))
            pane, = open_panes(lab, 1)
            conditions = {
                "plain-only": measure(lab, pane),
                "plain-then-vt": measure(lab, pane, vt=True),
                "parallel-rpc-and-plain": measure(lab, pane, rpc=True),
            }
            close_panes(lab, [pane])
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                assert lab.server.poll() == 0, "Private server did not stop cleanly"
                check_log(lab)
    assert not root.exists(), "Private Lab directory survived cleanup"
    return {
        "rex_version": version,
        "cleanup": True,
        "poll_cadence_seconds_after_unsuccessful_request": CADENCE,
        "deadline_seconds": WAIT,
        "conditions_in_order": list(conditions),
        "assumptions": [
            "Three serial runs use the same private server and baseline pane with its anchor removed.",
            "Each run warms short-0 for three seconds and measures 30 sequential atomic writes.",
            "Latency starts immediately before the write and includes Rex CLI and polling costs.",
            "A plain frame must contain its new label and omit the preceding label. Parallel mode "
            "also requires a one-step info.changes increment for each write.",
            "Plain-only and plain-then-vt run capture polling on the caller thread. Parallel mode "
            "submits RPC followed by capture to a two-thread executor.",
            "The between-write VT command is outside the recorded plain latency.",
            "The local resource sampler is omitted. Fixed order and one trial per condition leave "
            "scheduler and poll-phase effects unresolved. These are headless client observations.",
        ],
        "conditions": conditions,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

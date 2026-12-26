"""Repeat restrained eight-pane close observations on one private Rex server."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from client_perf import CADENCE, ProcessSamples, close_panes, instrument, open_panes, ready, stat
from graphics_fixtures import feed
from smoke import KIND, Lab, until
from treatments import install
from viewer import blocks, check_log, ready as plugin_ready


CYCLES = 10
PANES = 8
SETTLE_SECONDS = 1
FINAL_IDLE_SECONDS = 10


def verify_closed(lab, panes):
    for session, _, _ in panes:
        assert not blocks(lab, session), "Expected empty private test session"


def repeat(lab, process):
    started = monotonic()
    baseline, original_helpers = process.phase()
    cycles = []
    used = set()
    lab.write(feed("short", 0))
    for cycle in range(1, CYCLES + 1):
        panes = open_panes(lab, PANES)
        ready(lab, panes, 0)
        for session, anchor, pane in panes:
            assert not used.intersection((anchor, pane)), "Reused private block identity"
            used.update((anchor, pane))
            assert [(row["block_id"], row["flavor"]) for row in blocks(lab, session)] == [
                (pane, KIND)
            ], "Expected one matching viewer after anchor removal"
        opened, _ = process.phase()

        close_panes(lab, panes)
        sleep(SETTLE_SECONDS)
        closed, helpers = process.phase()
        verify_closed(lab, panes)
        cycles.append({
            "cycle": cycle,
            "opened": opened,
            "closed": closed,
            "elapsed_seconds": monotonic() - started,
            "additional_helpers_after_close": len(helpers - original_helpers),
            "verified_closed_viewers": len(panes),
        })
        sessions = [pane[0] for pane in panes]
        lab.rx("session", "kill", *sessions)
        until("removed private sessions", lambda: lab.rx("session", "list", "--quiet", "--short=false"),
              lambda listing: not listing)

    sleep(FINAL_IDLE_SECONDS)
    idle, helpers = process.phase()
    assert not lab.rx("session", "list", "--quiet", "--short=false")
    return {
        "before_open": baseline,
        "cycles": cycles,
        "final_idle": {
            "processes": idle,
            "elapsed_seconds": monotonic() - started,
            "additional_helpers": len(helpers - original_helpers),
            "verified_closed_viewers": sum(cycle["verified_closed_viewers"] for cycle in cycles),
            "remaining_sessions": 0,
        },
    }


def run():
    with TemporaryDirectory(prefix="rexpad-client-close-") as temp:
        root = Path(temp)
        lab = Lab(root)
        install(lab, "restrained")
        instrument(lab)
        try:
            lab.start()
            plugin_ready(lab)
            with ProcessSamples(lab.server.pid) as process:
                observations = repeat(lab, process)
                _, seen = process.sample()
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                assert lab.server.poll() is not None
                check_log(lab)
        assert not any((sample := stat(pid)) and sample["key"] == (pid, birth)
                       for pid, birth in seen), "Sampled helper survived server exit"
    assert not root.exists(), "Private Lab directory survived cleanup"
    return {
        "condition": "restrained-8",
        "settle_seconds": SETTLE_SECONDS,
        "final_idle_seconds": FINAL_IDLE_SECONDS,
        "resource_interval_seconds_after_sample": CADENCE,
        "method": (
            "Reuse the performance runner's /proc sampler, pane placement and anchor removal. "
            "Each cycle opens eight viewers in new sessions, verifies their identities and closes "
            "them. The close sample includes the eight empty sessions, which are then removed "
            "before reopening. The final idle sample follows removal of the last sessions. "
            "The short-0 fixture stays fixed throughout; this control does not repeat active writes."
        ),
        "initial_failure": (
            "Retaining all empty sessions reached the Rex server limit of 64 during cycle nine. "
            "The private server and temporary directory were removed, and the control was rerun "
            "with verified empty-session removal after each close sample."
        ),
        "cleanup": True,
        **observations,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

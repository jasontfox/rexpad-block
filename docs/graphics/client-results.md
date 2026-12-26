# Desktop and iPhone evidence · in progress

[Design](clients.md) · [Execution plan](clients-plan.md) · [Client steps and trial template](client-checks.md) · [Prior gallery](gallery.md)

Base f5336e4. Rex server 1.1.0-preview.4, API 69. Connected builds are inventory only. A later coordinating-session snapshot showed just macOS 1.0.2. Do not infer app participation from connection listings.

## Trial register

The following grouped cases are **unknown** pending direct observation. Each applies to both desktop and iPhone. Actual participating build, transport, geometry, settings, first usable frame, timing and capture references remain unknown until supplied. Expand each observed combination using the [trial template](client-checks.md). Keep each missing combination open.

| Windows | Scenario | Expected evidence |
|---|---|---|
| Current, Restrained, Rich, Plain | First paint, light and dark, normal and larger type | Readable labels, markers and progress, no clipping or missing glyphs |
| Full windows and Split | Desktop resize, iPhone portrait and landscape | Correct reflow, stable selection and active row |
| Restrained and Plain | Active change, warning, recovery, scroll, follow, search and cycling | Visible status changes and legible selected matches |
| Restrained and Plain | Touch, keyboard, selection, copy and assistive technology | Usable navigation and meaningful text including status |
| Same pane on both clients | Switch, simultaneous use, reconnect | Consistent content, usable first frame and no stale state |
| Reference | Navigation and keymaps after registration and removal | No reported regression, confirm separately from synthetic server keys |
| Private restart and plugin reload | Client-visible recovery | Unknown without an attached app. Never restart the shared server for this trial. |

## Review and preflight log

- Design review required an explicit ASCII fallback, per-window selection and a consistent window count. Plain removes dim and custom colors. Review also added bounded reload observation, abort on disruption and rechecking navigation after rollback. Targeted design reviews passed.
- Plan review required a common schema for six timing runs and per-device outcomes, explicit file boundaries and instrumenting both redraw sites in temporary copies. Lab refresh markers count Lua calls, not process launches. The restart pattern lives in tests/viewer.py.
- Both installed and repository feed.bind reject a random state root. Use a unique mode 0600 fixture inside the verified canonical directory. An explicit Rex Lua query confirmed the home-directory fallback on this server. The folder is owner-controlled and resolves directly. The recovery manifest stays outside it.
- The shared config check passed with an existing Leaf warning about the absent 0.20.2 executable. The shell reports Leaf 0.22.1. Leave the separate installation untouched. Reject additional warnings.

## Reproducing the measurements

Use the Linux [controls environment](README.md) with the same Rex server and helper. Run from the repository root with assertions enabled. Write fresh measurements outside the repository first so a failed run preserves prior evidence.

```sh
export PYTHONDONTWRITEBYTECODE=1
run_dir=$(mktemp -d)
python3 tests/client_perf.py > "$run_dir/client-perf.json"
python3 -m json.tool "$run_dir/client-perf.json" >/dev/null
python3 tests/test_clients.py
python3 tests/viewer.py
```

The independent summary tests read the checked-in JSON. To verify a replacement, copy a successful run to docs/graphics/client-perf.json in a scratch worktree and repeat the tests there. Compare the six conditions separately. Match the Rex versions, fixture source and polling configuration before comparing across runs.

Each condition starts a fresh private server. The first pane has two independent observers. One polls the info change counter and the other checks the updated label in a plain frame. All other panes must show the update before the next write. The clock starts before the atomic write. CLI startup, observer traffic and scheduling all contribute. A matching frame can be observed before the RPC poll returns. A VT sample is the size of one capture after convergence. Network bytes and remote write-to-display latency remain unknown.

The runner counts explicit redraw requests in temporary copies of the polling and input functions. CPU seconds come from Linux process counters. Server descendants can include temporary sleep anchors as well as helpers. Sampling can miss short-lived processes and final CPU time. Summed RSS can double-count shared pages. Three one-second post-close samples can flag growth for investigation but cannot establish a leak.

## Failures and recovery

The first 180-write pass using 381f80b passed the timing checks but recorded zero helpers despite a visible Lua subprocess. This kernel lacks the per-thread children file. Discard those resource counts. The preliminary p95 server captures in milliseconds were 548 and 423 for baseline, 537 and 506 for restrained, 533 and 187 for rich (one and eight panes respectively). The corrected runner builds the descendant tree from parent IDs and records elapsed phase times. A child-process control verified discovery. Use only the corrected run for resource comparisons.

The private Lab passed lifecycle and collision checks. An injected post-registration failure verified rollback while preserving a concurrent config comment, file mode 0640 and original reference navigation. A real setup then exposed a difference between Lab and Live. The keypress helper requires a target method. The registration rolled back and the config reloaded, but the recovery reference check encountered the same missing method. Commit 57f666e reuses the existing explicit session and block target and adds a regression using the actual Live command adapter against a private socket.

The original session and block identities were verified after the first rollback. The test session, module and fixture were removed and reference search passed. The revised adapter passed a full private setup, all three data transitions, collection and cleanup. A further injected reference-input failure unwound all owned changes. The retry on the shared server passed registration, reference search and cycle, startup marker checks in all six panes, and the 30-second identity and diagnostic checks. [Initial server frames](client-frames.json) contain only synthetic text, escaped VT and HTML. The two Split captures exactly match their full-window counterparts at startup. They do not establish actual narrow-window reflow on a phone.

## Thirty updates per condition

[Raw measurements and sampling method](client-perf.json) · [Runner](../../tests/client_perf.py) · [Independent checks](../../tests/test_clients.py)

Each timing cell gives median / nearest-rank p95 / maximum, in milliseconds rounded to the nearest integer. Each row covers 30 writes, with all panes checked before advancing. The CPU column gives server / sampled descendant CPU seconds over the active interval, including observer traffic.

| Layout | Panes | RPC | Plain capture | VT bytes | Active seconds | Active CPU seconds |
|---|---:|---:|---:|---:|---:|---:|
| Current | 1 | 466 / 506 / 524 | 486 / 520 / 550 | 202–203 | 15.06 | 5.03 / 0.34 |
| Current | 8 | 403 / 501 / 523 | 428 / 520 / 563 | 202–203 | 15.42 | 13.59 / 0.87 |
| Restrained | 1 | 465 / 513 / 526 | 486 / 547 / 557 | 331–332 | 15.12 | 5.27 / 0.32 |
| Restrained | 8 | 104 / 175 / 179 | 128 / 208 / 226 | 331–332 | 15.18 | 13.17 / 0.87 |
| Rich | 1 | 465 / 504 / 520 | 494 / 520 / 543 | 377–378 | 15.03 | 5.22 / 0.34 |
| Rich | 8 | 234 / 389 / 443 | 248 / 422 / 484 | 377–378 | 15.53 | 13.18 / 0.87 |

All 360 observations were below one second in this run. All panes had zero explicit redraws during three idle seconds and 30 during updates. Each condition showed one descendant at idle and active endpoints, and no additional survivors after closing. Observed launch lower bounds for the full runs in table order were 5, 26, 6, 27, 7 and 28, including temporary anchors. Idle server CPU deltas were 0–0.01 seconds and descendant deltas 0–0.02. See resources.phases for the per-process-group RSS snapshots. Restrained with eight panes flagged successive post-close server RSS of 58.9, 65.3 and 65.4 MiB.

The full batch took roughly 142 seconds. All Labs exited and were removed. All five client suite tests and the existing viewer suite passed. The timing test independently recomputed all 12 summaries. The variation between preliminary and repeated eight-pane timings makes a speed ranking unreliable. The shortest first-pane timings still occurred in runs taking about 15 seconds to converge across 30 writes.

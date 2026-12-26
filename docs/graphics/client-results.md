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

## Shared review runbook for the next agent

Use only with user approval for temporary registration and shared reloads. This checkout targets a specific server and coordinating terminal. Check Live in tests/client_review.py and verify both targets before another run. Never infer targets from the current terminal. Use the same repository revision for setup and cleanup. Rehearse privately first. The user approved this run. Limit a run to 30 minutes and remove it earlier on request or disruption.

```sh
review_root=$(mktemp -d /tmp/rexpad-graphics-review.XXXXXXXX)
review_action() {
    python3 tests/client_review.py --live --root "$review_root" "$1"
}
review_action setup
review_action collect
```

Save the exact root locally for recovery. Keep it private. Wait 30 seconds after registration and check for disruptions. Send the [steps](client-checks.md) to the reviewers. Once they are ready, run each transition separately, allow time for observation and collect after each. Repeat in Plain. Keep search closed and follow enabled for the active-task check.

```sh
review_action update
review_action collect
review_action warn
review_action collect
review_action restore
review_action collect
```

The active task should move from Check rendering to FINAL ACTIVE. Malformed input should show Unavailable and recovery should restore the initial state. If a command fails, stop transitions and inspect the private manifest before continuing. The script deliberately refuses unknown in-flight ownership or foreign panes. Never kill a session by label. If an agent resumes mid-run, set review_root to the existing directory containing manifest.json instead of creating another. Use the same function above.

```sh
review_action cleanup
test ! -e "$review_root/manifest.json"
```

Verify the command succeeded, the session, module, fixture and registration are absent, and reference navigation and original identities still pass. Observe another 30 seconds for client issues. If recovery cannot safely finish, retain the private root and report what remains. Review only the synthetic captures for publication. Remove the remaining owned captures and lock after archiving and verify the root is gone. Never commit the manifest.

## Observer effect and repeat closes

**The one-second target is unresolved.** An independent capture-only control missed it. The combined RPC and capture run above gives a more optimistic result. Use both probes before making client performance claims.

A five-write baseline using treatments.timing with a sleep anchor gave 994, 1005, 1028, 995 and 979 ms. Closing the anchor, resetting short-0 and repeating on the same pane gave 1012, 990, 992, 998 and 999 ms. Both were near the original gallery measurements. To isolate the observation pattern, [the cadence probe](../../tests/client_cadence.py) then ran three 30-write phases on one warmed, anchor-free baseline pane. [Raw timings and write intervals](client-cadence.json) include all 90 frames and 30 RPCs.

| Observer pattern | Capture median / p95 / max in ms | Captures ≥ 1 s |
|---|---:|---:|
| Plain frame only | 1001 / 1030 / 1036 | 15 |
| Plain frame with VT between writes | 990 / 1003 / 1015 | 3 |
| Concurrent info and plain frame, no VT | 502 / 545 / 546 | 0 |

Concurrent info calls coincided with lower capture latency. Adding VT alone left p95 above one second. Fixed order, CLI costs and scheduling remain potential confounders. The test cannot isolate a Rex implementation cause or predict display latency.

[The close control](../../tests/client_close.py) exercised ten cycles of eight restrained panes with fixed short-0 input. Keeping empty sessions hit the 64-session limit at cycle nine (409). The private server was removed. The revised control removes each verified empty batch after its close sample. [All 80 viewers closed](client-close.json), with no additional helpers or sessions remaining. Server RSS fluctuated between 63.1 and 70.6 MB after closes, reaching 67.1 MB on close ten and 66.0 MB after another ten idle seconds, above the initial 52.7 MB. Helper RSS settled at 36.6 MB versus 36.2 MB initially. The steady server growth did not recur here. This shorter fixed-input control cannot rule out retained memory under sustained writes.

```sh
python3 tests/client_cadence.py > "$run_dir/client-cadence.json"
python3 tests/client_close.py > "$run_dir/client-close.json"
```

## Shared connection evidence

On December 25, 2026 at 7:25 PM EST, a session-scoped client listing confirmed macOS 1.0.2 and iOS 1.0.4-preview.2506 connected simultaneously. Both records included the disposable session in session_ids. Only the desktop appeared in the earlier review-session snapshot. To repeat locally, filter `rex client ls -s "$review_session" --json` for membership of the full manifest session ID and retain only platform, version and connection state. Keep the raw listing private.

At 7:26 PM EST all six server grids reported 80 × 24. Text, VT and HTML matched [startup](client-frames.json) byte for byte, with SHA-256 f47a2f4b8a36afe41814d40b8b827e9e7b1aa112c8f236dfd75151828b6815ce for the combined JSON. Session membership establishes simultaneous connection only. The selected pane, device viewport, rendered pixels and user interactions remain unverified without direct app evidence.

## End of run and next action

At 7:43 PM EST on December 25 the temporary trial ended. The cleanup reload restored the exact original configuration digest and left the pre-existing Leaf warning unchanged. Reference search and cycling passed. Original block identities and reference registration remained intact through the 30-second observation. The review session, flavors, module, synthetic writer file, manifests, locks and both private roots were verified absent. The published synthetic frame sample remains in this repository.

No app screenshots, recordings or operator observations were received during the window. The live update, warning and restore sequence was held for the requested recording cue. Those actions passed privately only. Do not infer an app pass or failure. Ask for any available captures from this run. If another window is needed, arrange a time with both clients before registering again. Expand the trial register with observations and repeat missing scenarios. Keep increment 6 open and defer the final recommendation until both app paths are evidenced.

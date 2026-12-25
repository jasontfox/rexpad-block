# Comparable graphics controls

## Goal

Give block authors a repeatable server baseline before comparing graphics APIs. Today the native viewer reads a named JSON feed and paints searchable cells. The upstream viewer reads the same feed in a terminal and sends Kitty images. A valid comparison holds input constant and identifies the surface and process that produced each observation. This increment changes neither viewer.

## Experiment

Run from the checkout on Linux with Python 3, Rex preview.4 API 69 and upstream rexpad. Use the private server lifecycle from tests/smoke.py, separate writer and configuration directories, synthetic data only and unmodified viewer modules. Never attach to an existing server. Stop the private process tree and remove temporary files on success or failure. Reject leftover processes or socket. Keep exported evidence outside the temporary root.

For each feed open adjacent native and terminal panes on the same private session. Use a short phone-style checklist with completed, active and pending tasks across groups. Use a second scrolling list with empty and pinned-zero groups, long labels, combining marks, CJK, emoji and RTL. Change a visible counter in each feed independently. Require a native text match and evidence of terminal image output for both, with the other feed unchanged. Record actual block flavors and process ancestry to distinguish the shared Lua helper from the terminal viewer. Preserve paired captures and geometry even when the server cannot export image pixels.

Provide two distinct deterministic RGBA patterns with corner labels, known colors, transparency and a one-pixel border. Show one per terminal pane with independently changing counters and verify which payload went to which pane. Reserve pixel fidelity and client behavior for subsequent trials.

## Evidence and limits

Publish synthetic inputs, invocation, expected results, sanitized observed results and cleanup checks in the repository. Identify CLI, server, helper and writer binaries by build or digest, platform and API where known. Record client build, transport, grid, scale and theme separately, marking unavailable facts unknown. Compare a newer available build in a separate run. Server evidence cannot establish visual fidelity. A missing terminal image observation is a gap even when a process is alive. Retain failures with reproduction steps and the next check. Avoid collecting live session contents, account data or binary copies.

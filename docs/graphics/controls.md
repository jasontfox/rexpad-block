# Comparable graphics controls

## Goal

Give block authors a repeatable server baseline before comparing graphics APIs. Today the native viewer reads a named JSON feed and paints searchable cells. The upstream viewer reads the same feed in a terminal and is expected to send Kitty images. A valid comparison holds input constant and identifies the surface and process that produced each observation. This increment changes neither viewer.

## Experiment

Run from the checkout on Linux with Python 3, Rex preview.4 API 69 and upstream rexpad. Use the private server lifecycle from tests/smoke.py, separate writer and configuration directories, synthetic data only and unmodified viewer modules. Never attach to an existing server. Stop the private process tree and remove temporary files on success or failure. Reject leftover processes or socket. Keep exported evidence outside the temporary root.

Run two concurrent private sessions, short and long, each with one upstream terminal and one adjacent native pane bound to its named feed. Match the documented iPhone example in short with two group boundaries, percentage bars, a completed row, a bold active row and a pending label wrapping at 32 columns. The source screenshot is absent from the checkout, so use synthetic wording and record that limitation. Use a second scrolling list with empty and pinned-zero groups, long labels, combining marks, CJK, emoji and RTL. Change a visible counter in each feed independently. Require a native text match and evidence of terminal image output for both, with the other feed unchanged. Record actual block flavors and process ancestry to distinguish the shared Lua helper from the terminal viewer. Preserve paired captures and geometry even when the server cannot export image pixels.

Provide two distinct deterministic RGBA patterns with corner labels, known colors, transparency and a one-pixel border. Create a third session with two terminal panes, A on the left and B on the right. Show the corresponding pattern in each with independently changing counters and verify which payload went to which pane. Reserve pixel fidelity and client behavior for subsequent trials.

## Evidence and limits

Publish synthetic inputs, invocation, expected results, sanitized observed results and cleanup checks in the repository. Identify CLI, server, helper and writer binaries by build or digest, platform and API where known. Record client build, transport, grid, scale and theme separately, marking unavailable facts unknown. Compare a newer available build in a separate run. Server evidence cannot establish visual fidelity. A missing terminal image observation is a gap even when a process is alive. Retain failures with reproduction steps and the next check. Avoid collecting live session contents, account data or binary copies.

## Reproduction contract

Consult tests/viewer.py, the local rex-blocks-api smoke and widgets examples and /workspace/source/rex-minions before building the controls. See [prior art](README.md). Run `python3 tests/graphics.py OUT` with a new output directory. Expect a JSON report, paired captures and synthetic inputs. Fail with a diagnostic on missing required evidence.

1. Use the existing writer schema with next_id, groups containing title, optional progress and items with integer id, status and text. Atomically replace each JSON file to advance the first task counter from 0 to 1.
2. Start `rexpad --list NAME view --theme dark` as terminal anchor and open local.rexpad.tasks through Lab.open_pane. Capture the existing Lua viewer and upstream Kitty viewer side by side using targeted Rex text capture plus a per-terminal stdout tap. Require a complete Kitty upload and placement for the same ID and a native counter match. Save the initial and updated observations.
3. Launch the A/B pair via new and split. Check the emitted bytes against each known pattern and the corresponding counter using separate transcripts. Record server responses separately when present.

## Alternatives considered

Sequential snapshots lose evidence of cross-pane interference. Sharing one large window changes available space between controls. Two identical layouts plus an independent pattern pair keep both feeds live and isolate the graphics protocol from checklist rendering. A standalone PNG export misses the terminal path entirely.

The report is the fixture manifest. Save the exact records and stable IDs beside each named capture, observed dimensions and layout, expected marker and matching upload digest.

# Image routes in a Rex block

## Problem statement

The [API 69 interface map](README.md) shows image support inside the file viewer and a Kitty parser in the terminal. Neither establishes pixel submission from Lua. A useful verdict needs separate evidence for each producer, the server and a real client.

## Goals and non-goals

Test the five routes in increment 4 of GRAPHICS-THEME.md on the same Linux build and synthetic inputs. Publish the commands, route-specific failures, lifecycle results, costs and next client checks. Use the existing native baseline. No production changes, patched binaries, hidden terminals or new dependencies.

## Proposed architecture

Use the isolated Lab, reference pattern and short rexpad render. Exercise query, direct RGB, RGBA and PNG, placement and crop, replacement and deletion in a terminal. Inspect actual responses and verify re-placement fails after deletion. Send one tiny harmless Kitty command through frame:print between markers and inspect the result. Compare the native image leads against the verified Lua dispatch and inventory. Test the built-in viewer separately with a private PNG and atomic replacement. Compare a searchable cell indicator with a full cell raster and a single glyph. Retain input hashes, captures, response metadata and observed dimensions. Report unknowns for unavailable client observations.

For successful server routes use two independent panes, overlapping IDs where supported, 100 alternating updates, repeated resizing, reconnect, reload, peer close and cleanup. Capture first and last state and sample memory before and after. A server-only success does not qualify for a visual pass. Explicitly list unsupported operations and untested display behavior. Require reproducible results or specific negative evidence for every route and verified removal of private state.

## Risks and mitigations

Limit each run to one private server, fixed trials and bounded waits. Use explicit targets, synthetic files and a dedicated terminal controller. Keep raw escapes out of task data and exported artifacts. Restore terminal state and stop all processes in finally paths. Include forced failure cleanup and reject any peer contamination. Restrict native calls to verified supported APIs and document the missing operation if no binding is available.

## Alternatives considered

A terminal-only experiment cannot answer whether Lua can place an image. A standalone PNG verifies rendering cost but bypasses both placement and refresh. A patched helper would answer a different compatibility question and impose an installation change. Combine protocol, server and later client evidence with the unmodified binaries.

For the file viewer observe the actual block identity, focus, refresh and stale state. Check the inventory for an embeddable surface, document any separate pane requirement and measure generation cost on updates and dimension changes. Give the terminal reference and cell raster the same 16 × 6 footprint. Compare the glyph and hybrid indicator at phone width with identical surrounding text. Treat any unavailable client fidelity check as an explicit gap. Test chunking, layering, scroll and placement IDs wherever the transport is reachable.

Verify distinct live block IDs and flavors against the creation responses in one private session. Export role aliases only. Keep a reference viewer open while opening, closing and reopening its neighbor. Require the same reference ID and successful control call across neighbor closure and com.superlogical.viewer.reload (a file reread). Test server.config_reload separately. Only server.config_reload permits rebinding. A changed ID on file reread fails the check. If server.config_reload recreates a pane, record the identity transition, check its session, flavor, path evidence and live call before assigning its alias again. Treat ambiguous rebinding as unresolved. No server restart is implied. The 16 × 6 rectangle is in terminal cells at the same viewport and cell dimensions. Require matching client build and scale before judging displayed fidelity and record unknown when detached.

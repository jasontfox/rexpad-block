# Viewer integration

## Problem, goals and scope

The live block shows only the first page. People need to find a task in long lists, follow work as it changes and recover the right viewer without creating duplicates. Keep the [live block contract](design.md) for binding, input limits, safe reads, display and lifecycle. This increment replaces its first-page limit. Editing tasks, migrating storage, installing automatically and changing the original rexpad commands are out of scope.

## Architecture and pane ownership

A local Python 3 command restricted to the local server’s Unix socket and same trusted server account uses the installed Rex CLI and the standard library. Show and hide require the exact Rex session, full anchor block ID and canonical writer key. Pass the writer state root explicitly to the block. Only manage placed native viewers in that session and anchor window which were created for that anchor, list and root. Record the anchor as an optional immutable creation option returned by info. Setting anchor explicitly opts a pane into management. It is a convention among trusted operators, never an authentication secret. Manually created panes omit it to remain independent. All cooperating commands must run on the same host and filesystem as the server and use its exact state root. Reject nonlocal endpoints, mismatched server host IDs and invalid root bindings.

Use exclusive Linux fcntl.flock on the private rexpad directory descriptor around discovery, verification, mutation and confirmation for every cooperating command. Closing the descriptor or process exit releases it. Use non-inherited descriptors and bounded RPC waits. Before creation atomically create an empty owner-only pending marker with exclusive creation and scope it by the server status host_id (shared across aliases), session, anchor and list. Clear only after confirming the unique viewer. On timeout or interruption keep it. Subsequent commands rescan under the lock. If a single confirmed match exists, clear the marker. If none exists and the marker remains, fail closed with a recovery path. Require the operator to confirm the original request has finished and no viewer exists before removing that marker. Never automatically replay a mutation. Discover candidates from live Rex block listings and verify their current info. Reuse one exact match. Stop on ambiguity, incomplete inspection or an invalid target. Show creates only when absent, on the right at 30% without focus change. Hide closes only a reverified exact match and succeeds when absent. Neither touches list data. Print the viewer ID on successful show. Treat moved panes as outside the old scope. Use explicit server targeting throughout and fail on connection errors.

## Navigation and search

Keep each pane's position and query in memory. Rebuild views from validated data and actual frame dimensions. Follow the first active item on open, on f and when its identity changes. Manual scrolling suspends follow. Scroll one visual line with j/k, arrows and wheel, one visible page with Space/b and Page Down/Up, or jump to ends with g/G and Home/End. Clamp after resize or data changes. Let q close the focused viewer outside text entry.

Slash and Ctrl-F open live search. Split into whitespace-separated terms. Every term must occur in character order with gaps allowed within the same title or task. A term with uppercase letters matches case exactly, otherwise compare lowercase Unicode code points. Keep group headings for matching tasks, original progress and order. Mark matching text and distinguish the current result. Show the query, current and total counts, and explicit no-match feedback. Retain error priority on tiny screens. Support paste and editing. Enter keeps filtering, slash reopens with replacement selected, n/N wrap through results, and arrows or Ctrl-N/P cycle while editing. Escape clears search and keeps the selected row visible. A blank query shows all. Live updates preserve the same task ID or heading when possible and clamp to the nearest surviving result otherwise.

On plugin reload or server restoration, discard transient search and scroll state and rebind to the latest writer snapshot. Reuse surviving identity only when all target checks pass. If the original anchor is gone, reject its ID. A new anchor requires an explicit show. Do not infer ownership from a title or close orphaned viewers.

## Alternatives considered

Python supplies safe argument vectors, JSON and file locking without extra packages. Shell alone would require external parsers and locking tools. A sidecar viewer ID can go stale and confuse independently placed panes. Live lookup avoids a second persistence format. Replacing the upstream show command would interfere with Kitty users. A separate command limits the change to this viewer. Terminal search cannot filter live native rows or preserve task identity. Lua keeps search inside the existing plugin without a subprocess per keystroke.

## Risks and mitigations

- A concurrent move or close can invalidate lookup. Reinspect immediately before close and use full immutable IDs. Rex lacks an atomic compare-and-close command. Operators must avoid simultaneous manual layout moves during management commands.
- Cap search at 256 UTF-8 bytes and 16 terms (reject excess input visibly) and compare terms in forward passes to limit work on the eight-pane, 64 KiB text budget. Use the first in-order alignment for highlighting. This may differ from the shortest possible match. Cache results across idle frames. Never persist task text or queries, interpolate them into shell commands or log them.
- Validate controls against API 69, including wheel and key event shapes. Keep keyboard navigation available across clients. Graphical validation on a real app remains a release gate.

## Acceptance

Exercise delayed creation after a timeout, concurrent opens, unchanged focus, same list on different anchors, unrelated manual panes, bad targets, repeated hide, q, movement and independent viewers. Verify scrolling, follow, filtering, Unicode, wrapped matches, refresh during search, zero results and tiny frames. Check plugin reload and full server restart independently, including a write during downtime. Rerun the original suite with assertions updated only for the deliberate viewer behavior changes.

API 69 probes confirmed top-level key and paste callbacks, signed wheel deltas, Unicode lowercase and self-close on a disposable server. Graceful restart with restoration enabled kept both block IDs and the session. After headless activation the pane displayed a change made while the server was stopped. This evidence covers graceful shutdown only.

A second private trial used server status --json to confirm stable host_id across restart. Window list --json gave the exact session and focused block. Block list scoped to that session and window supplied full block IDs, host, placement and flavor. Block new with --focus=false --ratio 30 --split right preserved focus and placed the viewer in the rightmost 30%. Block call info returned the list and root. Close by session, window and full viewer ID restored the original layout. The new anchor field follows the same creation-option pattern and requires an integration check.

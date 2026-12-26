# Validate the native checklist on desktop and iPhone

**Design decision after the initial trial.** The user selected [Rich with full-width title progress](gallery.md#progress-behind-the-title). Use that combined treatment for the next visual validation. The original trial below used Rich with leading circles. Its results remain useful as a comparison. Restrained and Plain remain fallback candidates.

## Problem statement

[The comparison](gallery.md) establishes server behavior. It cannot settle actual contrast, glyph support, touch, accessibility or remote latency. Both clients need usable status, progress, warnings and navigation on the same test data. Several headless updates exceeded one second.

## Goals and non-goals

Validate the restrained ASCII treatment as the portable candidate. Compare the current viewer and the richer explicit option. Use identical shared rendering for simultaneous clients. No automatic per-client selection is verified. Keep images and motion off. Preserve the production viewer, user data, configuration and unrelated sessions. This is a temporary research installation with explicit user permission. No release or adoption is authorized.

## Proposed architecture

Use an independently named Lua flavor in a disposable Rex session with four full-width windows, Current, Restrained, Rich and Plain, and a narrow split. Use only synthetic data in a unique owner-only temporary file under the canonical writer directory and the existing read-only feed and navigation. Switch windows to test fallback without changing client settings. Request test-window-only captures and observations from the user. No changes to the shared server beyond temporary registration, reload and isolated test session management.

Test light and dark, default and larger text where offered, splits and full width, iOS portrait and landscape, switching clients and simultaneous viewing. Record builds, transport if known, viewport, theme, first paint, active changes, warning and recovery, scroll, follow, search emphasis, resize, reconnect, plugin reload, selection, copy, assistive technology, touch and software keyboard. Test graceful restart and restoration only on an isolated server. Collect real text, VT and HTML from the test block for diagnosis. Mark absent measurements unknown and keep missing app trials open.

On private servers compare baseline, restrained and rich with one and eight panes, at least 30 atomic changes in each condition. Measure idle and active server and helper CPU and RSS, helper launches, explicit redraw requests, observable bytes and write-to-RPC and write-to-capture latency. Report median, p95 and maximum separately. Measure repeated close behavior. Record remote app timing separately where observable. Flag p95 of one second or more on an active local pane, idle redraw requests or accumulating resources. A headless measurement cannot establish app performance.

## Risks and mitigations

Use a unique registration and private files. Check syntax and registration on a private server first. Preserve the prior config and concurrent edits. Stop on name collisions, invalid config or uncertain ownership. Verify the original pane identities and reference viewer before and after registration and cleanup. No shared restart. Limit private work to eight concurrent native panes per condition and time-bound each wait. Do not export credentials, live user lists, raw client identifiers, host labels or unrelated screens. If a client check is pending, retain only the explicitly identified review setup while needed, with exact cleanup instructions and a recovery record. Remove it when testing ends or on request.

## Alternatives considered

A disconnected private server cannot show the same pane to the connected phone and desktop. Editing the installed viewer risks changing real lists. A separate, reversible registration enables direct comparison. Headless stress avoids overloading the shared server and allows safe restart. Client screenshots and observations remain necessary for a recommendation.

## Fallback and shared-server limits

No verified per-client negotiation appeared in the interface map. Separate client defaults could cause the same pane to change under the other reader. Keep one explicit treatment per window and compare the same window concurrently. Choose Restrained for ASCII status and no RGB. Open Rich only by selecting that window. Test the unsupported-glyph case with a separate Plain fallback that replaces decorative symbols with ASCII, disables dim and custom colors and leaves numeric progress and status legible. Images and motion stay disabled on every path. Verify all functions in this fallback per client. Record window choice, fallback activation, observed usability and gaps separately. Prefer the shared path only after both clients pass. Rich requires explicit selection even if one client alone passes.

The user explicitly approved one temporary plugin with shared configuration reload. First exercise install and removal privately. On the shared server add only a unique plugin line and uniquely named module files after confirming the prior config passes and contents have not changed. Configuration reload may notify all clients to refresh keymaps. Do it once for registration and once for removal, with a recovery reload only on failure. Snapshot block identities without capturing other users’ content. On an unexpected change or startup error stop setup, remove the exact test line only and reload. Never replace concurrent edits, close unrelated blocks or restart the shared server. Verify reference availability and original identities after each change. Stress, failure injection, plugin restart and server restart stay private.

After each reload verify reference navigation on synthetic data and check for client reports of stale keymaps or broken navigation. Stop and roll back the registration on regression. If already removed, leave the prior configuration intact and report any remaining issue. Client confirmation remains distinct from server key handling.

Limit registration to the active test session (at most 30 minutes per run). Observe for 30 seconds after each shared reload including rollback, with ten seconds per reload command and five seconds per server check. Any reported disruption to other clients stops testing and triggers removal. Recheck reference navigation, original block identities and any reported keymap issue after rollback. If unresolved or unsafe to remove, stop shared operations and alert the user with recovery status. Leave unobserved client behavior open.

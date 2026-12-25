# Validate the native checklist on desktop and iPhone

## Problem statement

[The comparison](gallery.md) establishes server behavior. It cannot settle actual contrast, glyph support, touch, accessibility or remote latency. Both clients need usable status, progress, warnings and navigation on the same test data. Several headless updates exceeded one second.

## Goals and non-goals

Validate the restrained ASCII treatment as the portable candidate. Compare the current viewer and the richer explicit option. Use identical shared rendering for simultaneous clients. No automatic per-client selection is verified. Keep images and motion off. Preserve the production viewer, user data, configuration and unrelated sessions. This is a temporary research installation with explicit user permission. No release or adoption is authorized.

## Proposed architecture

Use an independently named Lua flavor in a disposable Rex session with three full-width windows, Current, Restrained and Rich, and a narrow split. Use only synthetic data in a private temporary writer directory and the existing read-only feed and navigation. Switch windows to test fallback without changing client settings. Request test-window-only captures and observations from the user. No changes to the shared server beyond temporary registration, reload and isolated test session management.

Test light and dark, default and larger text where offered, splits and full width, iOS portrait and landscape, switching clients and simultaneous viewing. Record builds, transport if known, viewport, theme, first paint, active changes, warning and recovery, scroll, follow, search emphasis, resize, reconnect, plugin reload, selection, copy, assistive technology, touch and software keyboard. Test graceful restart and restoration only on an isolated server. Collect real text, VT and HTML from the test block for diagnosis. Mark absent measurements unknown and keep missing app trials open.

On private servers compare baseline, restrained and rich with one and eight panes, at least 30 atomic changes in each condition. Measure idle and active server and helper CPU and RSS, helper launches, explicit redraw requests, observable bytes and write-to-RPC and write-to-capture latency. Report median, p95 and maximum separately. Measure repeated close behavior. Record remote app timing separately where observable. Flag p95 of one second or more on an active local pane, idle redraw requests or accumulating resources. A headless measurement cannot establish app performance.

## Risks and mitigations

Use a unique registration and private files. Check syntax and registration on a private server first. Preserve the prior config and concurrent edits. Stop on name collisions, invalid config or uncertain ownership. Verify the original pane identities and reference viewer before and after registration and cleanup. No shared restart. Limit private work to eight concurrent native panes per condition and time-bound each wait. Do not export credentials, live user lists, raw client identifiers, host labels or unrelated screens. If a client check is pending, retain only the explicitly identified review setup while needed, with exact cleanup instructions and a recovery record. Remove it when testing ends or on request.

## Alternatives considered

A disconnected private server cannot show the same pane to the connected phone and desktop. Editing the installed viewer risks changing real lists. A separate, reversible registration enables direct comparison. Headless stress avoids overloading the shared server and allows safe restart. Client screenshots and observations remain necessary for a recommendation.

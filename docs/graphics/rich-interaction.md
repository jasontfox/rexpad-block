# Reading and searching the Rich checklist

The combined viewer must preserve the existing keyboard, wheel, search and recovery contract in docs/viewer.md. Changing heading order and prefix widths can move matches onto padding, change which line is visible or hide a warning. Verify the production viewer on a disposable server. Keep the installed viewer unchanged.

## Behavior

Follow the first active task by ID on open, f or an identity change. Manual scrolling suspends follow. Resizing must reveal a followed task or selected result and clamp the viewport. Keep the source index for filtered groups and the original progress fraction. Blank lines separate displayed groups only and cannot be results or follow targets. Keep task and heading identities distinct. Escape reveals the selected source in the restored list.

Use source byte ranges for matching and display cells for layout. Underline a whole glyph for any constituent hit. A wide glyph takes its starting cell's fill. Retain normal colors under non-current hits. Current results use reverse and default colors, preserving bold and underlines. Clearing restores the native styles. A hit entirely outside the visible title remains a result without marking padding. Continuations map to the original bytes. Reserve the bottom line for search when possible. Warnings take priority when only one row fits.

## Alternatives and risks

Deriving matches from rendered rows would include decorative text and lose truncated hits. Rebuilding search on every draw would waste idle work. Retain the existing cached navigation and invalidate layout on size or source changes. Exercise narrow clipping and multi-codepoint glyphs against Rex, since byte counts alone cannot predict their width. Keep bad data and restart trials private and use synthetic text.

## Acceptance

Check widths 1–8, 20, 32, 34, 48, 80 and 120 in both directions. Include long and clipped headings, wrapped labels, mixed scripts, emoji, controls, multiple active tasks, search across both sides of a fill and recovery from unavailable data. Keep empty, invalid binding, independent list, ownership, close, reopen, reload and graceful restart checks passing. Only intentional visual expectations change. Record commands and failed trials before client validation.

Require the full viewer contract suite, including line, page, wheel and end navigation, term ordering and case, editing, Enter, slash, n/N and arrow cycling, no-match feedback, live result identity and fallback, and byte and term limits. Reload and restart must discard transient query and scroll, rebind to the latest snapshot including downtime writes, and reject stale anchors or mismatched ownership.

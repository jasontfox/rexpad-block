# Readable checklists in native Rex panes

## Problem statement

In the original phone example the active row competed with bold headings and ASCII progress bars consumed space. Native pixel placement remains unverified in [the route trials](image-results.md). We can test which changes help without changing the installed viewer.

## Goals and non-goals

Compare the actual baseline, restrained cells and richer cells at equal sizes. Make status and boundaries legible without motion or custom colors. Keep searchable task text, progress math, pinning, live reads, selection, follow, search, clipping, warnings and escaping. The outcome is an evidence gallery and a recommendation candidate. No production migration, release, extra runtime process or visual approval is implied.

## Proposed architecture

Keep the current Lua feed and navigation. Use a test-only view in disposable copies. Preserve the original baseline. Vary each factor separately before combining. Check dimmed completed rows, active markers, subtle active background, group spacing, circular progress, right-aligned percentages and shorter hanging indents. Retain percentage-only progress without a bar in both proposed layouts.

The restrained option uses ASCII markers x, > and -, a two-cell hanging indent, dim completed text, a bold active label and a blank row between groups. The richer option replaces markers with ✓, ▶ and ○, adds a progress circle, and tests a background on the active row. Keep the percentage when a title is clipped. Use reverse and underline for selected matches with priority over decoration. Preserve the static ASCII option when glyph or theme support is uncertain.

Use the same synthetic feeds and compare counts of complete tasks, wrapped labels and continuation rows at 20, 32, 48, 80 and 120 columns with 12 rows. For the real server compare text, VT, key behavior and write-to-capture samples at the observed 80 × 24 grid. For simulated widths use the same helper layout code and identify the measurement boundary. Show actual captures and corresponding labeled previews in Leaf in a new Rex tab. List any styling lost in the preview.

## Risks and mitigations

Test mixed scripts, empty groups, pinned zero, one-row warnings, unsafe labels, active changes, manual scrolling, live search, selected matches and follow. Keep the test server private, bounded and disposable. Verify exit and root removal on success and failure. Never edit installed modules. Limit work to ten variants and the five widths above. Report failures, timings and remaining desktop and iOS checks. Require reproducible output and verified behavior before recommending a candidate.

## Alternatives considered

Richer terminal PNGs need a PTY and a viewer process. The file viewer adds a pane and showed stale header data. A large cell ring costs too many phone rows. A one-cell mark with a numeric percentage preserves task space and a text fallback. A simulated picture alone could hide differences in Rex rendering, so pair the Leaf review with server evidence.

## Comparison criteria

For the three full layouts measure five sequential atomic short-list edits each. Record elapsed milliseconds from write start until the changed marker appears in server capture, median and maximum, and final VT byte size. Cap each wait at five seconds. Compare with baseline and flag any sample above one second for further study. These include polling and RPC. They cannot estimate app latency or establish a percentile target. Compare j scrolling, f follow, active changes, search-as-you-type, underline and reverse selection, cycling, exit and recovery from invalid input. Require unchanged semantics before considering density and timing.

The image trials did not qualify a native pixel or hybrid route. Exclude pixel and hybrid variants from the Rex 1.1.0-preview.4 API 69 comparison. A future build with verified shell-free placement would use the identical input, viewport, timing and behavior checks. Restrained cells avoid dependence on unfamiliar glyphs or a fixed background. Richer cells provide more shape contrast but could lose legibility across themes and fonts. Both spend a row on group separation. Report that cost against the shorter task indent.

Colors are an optional experiment. Both combined treatments must retain their meaning if the client ignores every style.

Rich retains the restrained spacing, right alignment, dim completed rows and indent. Its active text uses #ffcc33 over #204060. Use the [fixture rules](treatments-plan.md#fixture-oracles) for the precise narrow-heading budget, circle omission and percentage clipping.

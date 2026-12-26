# Combined viewer implementation plan

Use rich.md as the visual contract on feature/rich-checklist. The three reference fixtures are checked in. Use the existing Rex API 69, Python standard library and disposable smoke.Lab servers. Never reload the shared plugin during this work.

## First increment

After review, run two independent workers in parallel.

1. The builder owns rexpad_view.lua. Keep fraction, rounded, capacity, visible and the public layout/draw signatures. Adapt the rich_titles prototype from c5327bb tests/treatment_view.lua. Build each heading once using rex.text.truncate and width, storing the title byte length separately from padding, the percentage and rounded cell boundary. Use two-cell task prefixes and original source byte ranges. Insert identity-free gap lines. Use reusable style pairs for normal and underlined runs. On visible lines split at glyph boundaries, coalescing equal styles. Include zero-width marks with their base and paint straddling wide glyphs from the leading cell. Restrict hits to visible label bytes. Current-result reverse styling overrides color while retaining underline. Keep I/O out of drawing.
2. The tester owns tests/rich.py and synthetic output. Use graphics_fixtures.feed('short', 0) plus six pinned Planning headings together. Use a private Lab, replacing the temporary instrumented module with production source to omit obsolete smoke assertions. Constrain the draw width to 32 and 34 in the temporary harness and capture plain and VT output from the same pane. Compare literal expected task rows and heading runs against rich.md and the fixtures, including marker colors, padding, dim and bold. Use the inherited foreground outside the fill. Assert independent rounding with a non-integer percent, pinned zero, empty, active credit and a live 100 to 0 update. Stop the private server in finally.

Join on python3 tests/rich.py passing against production Lua. Save synthetic evidence and open a comparison of the captured rows and approved preview in a new Leaf tab. Fix mismatches and repeat before moving on.

## Subsequent gates

Keep this change in draft. Next review and run interaction and recovery tests including intentional baseline updates to tests/smoke.py and tests/viewer.py. Then run isolated performance controls and authorized dual-client checks. Keep delivery blocked until those gates pass. Revert the viewer change to restore the old appearance without migrating data.

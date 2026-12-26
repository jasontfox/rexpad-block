# Combined viewer implementation plan

Use rich.md as the visual contract on feature/rich-checklist. The three reference fixtures are checked in. Use the existing Rex API 69, Python standard library and disposable smoke.Lab servers. Never reload the shared plugin during this work.

## First increment

After review, run two independent workers in parallel.

1. The builder owns rexpad_view.lua. Keep fraction, rounded, capacity, visible and the public layout/draw signatures. Adapt the rich_titles prototype from c5327bb tests/treatment_view.lua. Build each heading once using rex.text.truncate and width, storing the title byte length separately from padding, the percentage and rounded cell boundary. Use two-cell task prefixes and original source byte ranges. Insert identity-free gap lines. Use reusable style pairs for normal and underlined runs. On visible lines split at glyph boundaries, coalescing equal styles. Include zero-width marks with their base and paint straddling wide glyphs from the leading cell. Restrict hits to visible label bytes. Current-result reverse styling overrides color while retaining underline. Keep I/O out of drawing.
2. The tester owns tests/rich.py and synthetic output. Use graphics_fixtures.feed('short', 0) plus six pinned Planning headings together. Use a private Lab, replacing the temporary instrumented module with production source to omit obsolete smoke assertions. Constrain the draw width to 32 and 34 in the temporary harness and capture plain and VT output from the same pane. Compare literal expected task rows and heading runs against rich.md and the fixtures, including marker colors, padding, dim and bold. Use the inherited foreground outside the fill. Assert independent rounding with a non-integer percent, pinned zero, empty, active credit and a live 100 to 0 update. Stop the private server in finally.

Join on python3 tests/rich.py passing against production Lua. Save synthetic evidence and open a comparison of the captured rows and approved preview in a new Leaf tab. Fix mismatches and repeat before moving on.

## Subsequent gates

Keep this change in draft. Next review and run interaction and recovery tests including intentional baseline updates to tests/smoke.py and tests/viewer.py. Then run isolated performance controls and authorized dual-client checks. Keep delivery blocked until those gates pass. Revert the viewer change to restore the old appearance without migrating data.

## Test boundaries

Leave all three reference files untouched. The tester writes tests/rich.py and docs/graphics/rich-capture.json with plain and escaped VT rows for both widths. In the private copy of rexpad.lua wrap nav.draw with a Lua table exposing the target width and actual height. Forward print calls to the native frame after checking coordinates. Use one fresh pane per width and wait for the last heading before capturing. A comparison worker uses this JSON to create docs/graphics/rich-comparison.png with the existing Go gallery tooling in a temporary module. Keep test instrumentation out of production.

In the same private harness check a matched e followed by a combining acute (both underlined together), a matched 東京 with the fill ending inside 東 (whole first glyph filled, second unfilled), and a hit solely in a clipped title suffix (no underline on padding or percentage). Use synthetic byte hit tables on layout inputs and assert resulting VT. Full input-driven checks follow in increment two.

Modify only rexpad_view.lua in production. Create the three test and evidence files above. For each glyph cluster starting at one-based row byte b, map each constituent byte to first_byte + b − 1 − prefix_bytes, advancing b per byte. Ignore prefix, suffix and bytes outside first_byte through last_byte. Underline the whole cluster if any mapped byte hits. Choose the base style from status or the first display cell's fill, then replace with default reverse (retaining bold) when selected and apply underline last. Move to the next column by cluster display width.

Assert the visible right-hand labels 0%, 25%, 50%, 75%, 94%, 100% in order. At 32 columns expect 0, 8, 16, 24, 30, 32 filled cells. At 34 expect 0, 9, 17, 26, 32, 34. The 9 alone is filled at 94%, the final sign at 100%. After resetting the last group to 0% no background remains. At pinned 0.264 expect 26% and 8 or 9 cells respectively. Also use 0.265 at width 32 to distinguish 8 cells from the 9 implied by displayed 27%.

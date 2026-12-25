# Cell capabilities on Rex preview.4

See the [design](cells.md) and [test plan](cells-plan.md). The reference clientless server, writer and binary hashes are in [the controls](report.json).

## Review history

| Goldfish review | Finding and disposition |
| --- | --- |
| Design 1, 98646e6 | Broad categories hid missing trials. Enumerated the symbols, alignment, wrapping, finite motion, selection and theme checks. |
| Design 2 | Added resource bounds, request-to-capture metrics, sample count and an idle interval. |
| Design 3, 944c309 | General page timing could mix unrelated work. Assigned one matched page per raster and required effective resolution, aspect, loss and portability evidence. |
| Design 4 | Added a common reconstruction error, explicit sampling regions and the typography allocation. |
| Design 5 | Removed optional palette behavior. Separated typography from raster pages and fixed the foreground and background mapping. |
| Design 6, 6f25eab | No major issues. Named the braille page, per-half quantization and exact palette entries. |
| Plan 1, de9f61a | Specified exact rows and actions, combined bold and RGB, opacity control, conditional private theme change and separate call acceptance from VT effects. Click is synthetic. Only wheel follows the viewer event schema. |
| Plan 2, 9ec4a9b | Required sample-position checks for S13 combined bold and RGB, S17 opacity versus S05 and S01 default. Removed the ambiguous phase label. |
| Plan 3 | Both targeted reviews cleared the style assertions. |

## Reproduce the observations

Run from the repository root with the prerequisites in [the controls](README.md). Python 3.15.3 was used here. The [recorded JSON](cells.json) includes the plain text and escaped VT for all eight pages. Compare stable fields across runs. Elapsed times depend on server load.

```sh
python3 tests/cells.py
python3 tests/test_cells.py -v
out=$(mktemp -d)
python3 tests/graphics.py "$out/control"
```

At 25298b7 all seven tests passed twice, including repeatability and forced failure cleanup. All eight baseline checkpoints passed. Run the same commands after a server upgrade before assuming the verdicts still apply.

## What the server preserved

All 17 style calls completed. Indexed foreground and background, RGB foreground and background, bold, dim, italic, underline, strikethrough, reverse, bold with underline and bold with RGB all changed the sample SGR state (S02–S13). S13 combined foreground #ffcc33 and background #204060 at a computed contrast ratio of 7.10 to 1. S14–S16 font_size, font_family and line_height matched the default. S17 opacity=0.5 matched the same background without opacity. None of these four trials establishes client control.

A direct A/B check found that strike=true had no SGR effect. Use strikethrough=true for SGR 9. The native pane rejected both light and dark terminal theme requests with conflicts. No private session setter or selection injection was found. Block focus succeeded and j changed the Select row to reverse video. Synthetic click and wheel actions matched row 4 and moved to row 5. Client selection, theme, scale, focus appearance, real pointer and touch behavior remain open.

The four step observations occurred at 220, 422, 623 and 829 ms after m. The last capture showed 100%. Explicit request count stayed constant over the next second. This measures RPC observations. It cannot detect client flicker. Keep the static [~] mark and numeric progress available.

## Capture gallery

The actual 80 × 24 capture preserved the following symbol rows. Rex counted one cell per check, circle, box segment, braille glyph or block fraction. It counted two for the rocket, four for Tokyo, one for the combining sequence and four for the Hebrew letters. Check client fonts and directionality before relying on these widths.

```text
tick ✓ [x]
circles ○●◔◑◕ oO123
box ┌─┐ +-+
dots ⠿ :
bars ▏▌█ .+#
emoji 🚀 ^
wide 東京 JP
accent é e
rtl שלום RTL
[x] [~] [ ]
```

The simulated 32-column frame recorded the following rows. The later Z overwrote X. At 20 × 1 the real viewer draw function kept Unavailable, and at 1 × 1 it kept U. All five simulated widths are in report.geometry. The space fill appears in the VT of the real page only.

```text
  Inset

--------------------------------

L              C               R
outer [inner]
Z
Compare the narrow display with
    Compare the narrow display
    with the full width
    checklist
```

The page 7 server text for a 50% ring shows the glyph layout. Local fonts determine how these dots look.

```text
⠀⠀⠀⠀⠀⠀⠀⠀⣤⣄⡀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠉⠙⢿⣷⡀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⢹⣷⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⣸⡿⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⣀⣠⣾⡿⠁⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠛⠋⠁⠀⠀⠀⠀⠀
```

## Matched raster comparison

Each page shows the same pattern and ring in two 16 × 6 rectangles. At 8 × 16 pixels per cell each rectangle is 128 × 96, matching the 4:3 source. Loss is mean absolute RGB channel error on a 0–255 scale under ideal cell coverage. Lower is better. Median and maximum include key delivery, rendering and capture polling over five requests each. VT bytes are the final trimmed capture, not network traffic.

| Page | Samples | Pattern loss | Ring loss | Median / max ms | VT bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 Style | — | — | — | 35.2 / 38.1 | 417 |
| 2 Geometry | — | — | — | 27.9 / 30.3 | 416 |
| 3 Symbols | — | — | — | 30.1 / 31.8 | 167 |
| 4 Static input | — | — | — | 26.3 / 29.3 | 33 |
| 5 RGB halves | 16 × 12 | 30.60 | 10.63 | 28.3 / 29.2 | 3073 |
| 6 Binary quadrants | 32 × 12 | 137.13 | 6.64 | 26.7 / 28.3 | 919 |
| 7 Binary braille | 32 × 24 | 137.24 | 0 | 27.9 / 30.1 | 1083 |
| 8 Four-color halves | 16 × 12 | 28.67 | 7.97 | 26.4 / 27.7 | 2009 |

Braille retains the binary mask exactly under the model. It discards the distinction between red and white on the pattern. Half blocks retain more color. Check seams, baseline, bleed, glyph availability and apparent aspect on clients. A numeric percentage and [x] [~] [ ] preserve meaning without those dependencies.

## Development failures

Initial trials during 987b20b development hit unsupported Lua shift and Unicode escape syntax. Exponentiation and explicit UTF-8 bytes fixed those cases. The first test run compared a trailing space that the width-32 fixture trims and spanned a change to the accent encoding. The corrected run checks the exact decomposed sequence. CLI trials rejected -b for inspect and focus and -s for api list. Use positional block IDs and the private server's api list as in tests/cells.py. The final reruns above include these fixes.

# Rich checklist verification

## Combined native viewer

The [design](rich.md) and [implementation plan](rich-plan.md) combine the approved references from c5327bb on top of main f5336e4. Goldfish reviews clarified the narrow layout, separator cost, file boundaries, glyph styling, private frame adapter and exact rounding examples. Rechecks passed at 872e013 and 5e6e0f7.

Run `python3 tests/rich.py` from the repository root at c52ef53. This writes [plain and VT captures](rich-capture.json) from a private Rex 1.1.0-preview.4 server (7d21151e, API 69) using the renderer from c4b91bd. The adapter bounds draw width on the native grid. The synthetic short fixture and six Planning headings share a pane. The server stopped and the temporary root was removed after testing.

| Width | 0% | 25% | 50% | 75% | 94% | 100% |
| --- | --- | --- | --- | --- | --- | --- |
| 32 | 0 | 8 | 16 | 24 | 30 | 32 |
| 34 | 0 | 9 | 17 | 26 | 32 | 34 |

Observed fills matched the expected counts. Plain text matched stripped VT. The 94% fill covered the 9 and the 100% fill included the percent sign. Resetting to zero removed all background overrides. The test also verified task colors, pinned zero, empty groups and independent rounding. The initial code-point approach could overcount joined emoji. Rex measured 👩‍💻 as two cells, so the final renderer uses Rex truncation to keep glyphs intact. Combining, joined, wide, clipped and selected cases passed.

The [comparison](rich-comparison.png) reconstructs 32-column VT using a dark palette for inherited colors. The left panel adds the 94% probe to the five approved states. This comparison was opened in Leaf. Neither panel establishes desktop or iPhone behavior.

## Interaction and recovery

See the [contract](rich-interaction.md) and [test plan](rich-interaction-plan.md). Review added explicit recovery assertions, a same-pane resize method and concrete fixtures. Rechecks passed at d17b76c and 6472f14.

| Private command | Revision | Outcome |
| --- | --- | --- |
| `python3 tests/rich.py` | c52ef53 | Passed again alongside smoke |
| `python3 tests/smoke.py` | 58315a4 | First capture showed the expected update after the one-second deadline. Unchanged retry passed at 957 ms, including recovery and lifecycle. |
| `python3 tests/viewer.py` | 4059788 | Passed before and after strengthening reload, scroll, downtime data and ownership assertions. |
| `python3 tests/rich_interaction.py` | 02dc149 | Two final passes for resize, styled search, Escape, multiple active tasks, follow, wheel and warning priority. |

Rex reserves resize for screen blocks. The temporary harness switched to set_geometry and declared integer arguments after an untyped attempt dropped the dimensions. Corrected fixture expectations for width 20 padding, wrapping at 34 and empty lines above the footer. The same pane traversed widths 1–8, 20, 32, 34, 48, 80 and 120 in both directions. Its physical server grid was 80 × 24. At 120 the adapter checked full Lua rows and coordinates and clipped native output. Styled interaction captures used 32 columns. This simulates dimensions without exercising app-driven resizing. The private suites stopped their servers and used temporary data roots. See [validation gates](rich-validation.md).

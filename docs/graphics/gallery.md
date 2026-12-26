# Checklist treatments

**Selected design** — [Rich with full-width title progress](#progress-behind-the-title). The first comparison below shows the earlier alternatives.

![Three simulated 32-column checklists](comparison.png)

The preview uses [the recorded 32-column strings](treatments.json) and illustrates heading weight, completion dimming and the active row. Fonts, marker shapes, default colors and contrast are illustrative. It is not a client screenshot. Each 80-column block below is actual server text. Markdown omits VT styles. See each mode’s short.vt for the exact attributes.

**What changed at phone width?** The shorter indent saved one line on the long pending label. The blank separator used that line to distinguish groups. The long fixture has an empty group and spends two rows on separators, reducing the number of complete tasks from four to three at 32 columns. Keep Restrained as a compatibility candidate for the client checks. Keep the original as a control.

## Current

Simulated 32 × 12 viewport

```text
50% [###--] Review
[x] short-0 Read notes
[~] Check rendering
[ ] Compare the narrow display
    with the full width
    checklist
0% [-----] Delivery
[ ] Save evidence
```

Captured 80 × 24 server pane

```text
50% [###--] Review
[x] short-0 Read notes
[~] Check rendering
[ ] Compare the narrow display with the full width checklist
0% [-----] Delivery
[ ] Save evidence
```

## Restrained

Simulated 32 × 12 viewport

```text
Review                       50%
x short-0 Read notes
> Check rendering
- Compare the narrow display
  with the full width checklist

Delivery                      0%
- Save evidence
```

Captured 80 × 24 server pane

```text
Review                                                                       50%
x short-0 Read notes
> Check rendering
- Compare the narrow display with the full width checklist

Delivery                                                                      0%
- Save evidence
```

## Rich

Simulated 32 × 12 viewport

```text
◑ Review                     50%
✓ short-0 Read notes
▶ Check rendering
○ Compare the narrow display
  with the full width checklist

○ Delivery                    0%
○ Save evidence
```

Captured 80 × 24 server pane

```text
◑ Review                                                                     50%
✓ short-0 Read notes
▶ Check rendering
○ Compare the narrow display with the full width checklist

○ Delivery                                                                    0%
○ Save evidence
```

## Rich with percentage-only headings

![Original Rich beside Rich with percentage-only headings](rich-titles.png)

The requested variation starts each group title in the first column and keeps its percentage on the right. Removing the progress symbol and following space gives the title two more cells where the symbol would have appeared. The open circles beside pending tasks stay in place, along with the checkmarks, dimmed completed rows and highlighted active task.

The comparison uses the same 32-column fixture on both sides. The [separate capture](rich-titles.json) preserves the original Rich results for comparison. Run `python3 tests/rich_titles.py` from the repository root to repeat the [private probe](../../tests/rich_titles.py). The original shared review used Rich with progress symbols. Neither the production viewer nor that earlier evidence changes.

Across 20, 32, 48, 80 and 120 columns, the revised headings matched Restrained and all other rows matched Rich. Actual server text and VT passed the same comparison at 80 × 24. All eight interaction and recovery checks passed. Four of five capture-only updates took more than one second (median 1004 ms). See [the observer comparison](client-results.md#observer-effect-and-repeat-closes) before interpreting latency. The [preview generator](comparison.go) also reproduced the original sheet byte for byte.

The existing treatment and client lifecycle suites hit three-second private Rex CLI timeouts when run concurrently. Serial retries with unchanged limits passed both treatment tests and all five client tests.

## Progress behind the title

**Decision recorded · user approved.** Rich with full-width title progress is the desired treatment. The [approved preview at b67f4d6](https://github.com/jasontfox/rexpad-block/blob/b67f4d60b83a6aa7c25e226c4280f2ae13429ec4/docs/graphics/title-fill.png) is the visual reference. This decision covers appearance only. The combined design still needs desktop and iPhone checks before any production decision.

- Start the bold group title at the left edge without a progress icon. Keep the percentage bold and right-aligned on the same row.
- Fill the completed fraction of the entire row with muted teal `#234341`, including the space between title and percentage. Leave the rest on the default background.
- Preserve Rich task styling with dimmed ✓ completed rows, a bold ▶ active row in `#FFCC33` on `#204060`, and ○ pending tasks. Keep the hanging indent and blank line between groups.

![Rich title fill with five progress states](title-fill.png)

The fill now spans the entire heading, from the first letter through the right-aligned percentage. At 0% the row uses the normal pane background. At 100% the muted teal reaches behind the final percent sign. Unfilled cells always inherit the pane background. The task markers, spacing and active highlight are unchanged.

| Progress | 0% | 25% | 50% | 75% | 100% |
|---|---:|---:|---:|---:|---:|
| Filled cells at 32 columns | 0 | 8 | 16 | 24 | 32 |

Round the filled width to the nearest whole cell. Keep the numerical percentage legible even when the boundary falls within it. The title color `#F1F4F7` has a calculated sRGB contrast ratio of 9.75 to 1 on `#234341`. The [earlier 12-cell experiment](https://github.com/jasontfox/rexpad-block/blob/45303bca2135685a3819678045fa9432e152ddae/docs/graphics/gallery.md#progress-behind-the-title) used a brighter fill and colored the remaining track.

Two private Rex runs produced byte-identical captures at 32 and 34 cells. Both passed all five illustrated states and a 94% case where only the first digit of the percentage has a filled background. At 34 cells the 25% fill correctly rounded up from 8.5 to 9 cells. The other two gallery images rebuilt byte for byte.

Run `python3 tests/title_fill.py` to repeat the [private heading probe](../../tests/title_fill.py). Compare the [plain and VT captures](title-fill.json) with the table. A null background means the default pane color. The probe uses an ASCII title. A general implementation must respect display widths and avoid splitting multibyte characters. Actual client appearance, light themes and search emphasis still need checking.

Rebuild with [comparison.go](comparison.go) using `--title-fill rich-titles.json title-fill.png` from the graphics directory, with the module setup in the file header.

## Measurements

The table counts only tasks whose entire label fits in the first twelve rows of the long list, including space reserved for overflow. The complete data includes both feeds, wrapped-label counts and continuation rows.

| Treatment | 20 cols | 32 cols | 48 cols | 80 cols | 120 cols |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current | 3 | 4 | 5 | 8 | 8 |
| Restrained | 3 | 3 | 4 | 6 | 6 |
| Rich | 3 | 3 | 4 | 6 | 6 |

The seven single-factor runs isolate the cost. Only the group gap changed these complete-task counts. The compact indent reduced total continuation rows at 20 columns from 214 to 171, and at 32 columns from 86 to 85. Dimming, active marker, shade, circle and heading alignment preserved counts. A future test could separate groups with a heading rule instead of spending a blank row.

| Treatment | Median ms | Maximum ms | Above 1 s | VT bytes |
| --- | ---: | ---: | ---: | ---: |
| Current | 999.5 | 1026.7 | 2 of 5 | 196 |
| Restrained | 1006.0 | 1033.0 | 3 of 5 | 324 |
| Rich | 1011.9 | 1031.1 | 3 of 5 | 370 |

The five trials per treatment include writer replacement, polling and server capture at 80 × 24. All three exceeded one second at least once. The samples are too few to establish a ranking or app latency. The next trial needs at least 30 changes on one and eight panes, with app timing reported separately.

## Repeat the comparison

Run from the checkout on Rex preview.4 API 69 with [control prerequisites](README.md). The runner starts ten private servers sequentially. Preserve stdout before comparing the stable fields. Durations vary.

```sh
python3 tests/treatments.py
python3 tests/test_treatments.py
python3 tests/viewer.py
python3 tests/test_graphics.py
```

See [the view](../../tests/treatment_view.lua), [runner](../../tests/treatments.py) and [assertions](../../tests/test_treatments.py). All three complete layouts passed scrolling, follow, active change, live search, result cycling, escape, warning and recovery. The real viewer keeps the last good rows below Unavailable. The first runner wrongly expected those rows to disappear. The corrected test checks warning priority. Separate probes exercised multibyte matches, widths 1–8 and one-cell warnings. The production viewer and installation remain unchanged.

## Review history

- [Design](treatments.md) rounds 1–3 requested comparable timing, interactions, clear scope for pixels and a build identifier. The [image trials](image-results.md) did not establish a usable native image route on this build. Future eligible routes use the same measurements.
- [Plan](treatments-plan.md) round 1 requested precise complete-task counts, mutations, risk cases, color independence and heading budgets. Added checks for partial rows, pinned zero, empty groups, mixed scripts, warnings and control characters.
- Round 2 questioned the search count and requested exact mutation code and a link to the clipping rule. Programmatic enumeration confirmed 44 results for a, including the a in Read. Kept the count and made the write explicit.
- Rounds 3–4 verified the count and made the circle cost exactly zero below eight columns. Targeted checks passed.

Both final tests passed including forced cleanup. The existing viewer and fixture suites passed. One intermediate rerun hit the existing three-second CLI timeout on g during a host stall. A retry with unchanged timeout passed in 40.536 seconds. The [optional preview generator](comparison.go) used cached Go font libraries outside the project and reproduced the PNG byte for byte. Its comments give the rebuild command. The review sheet was opened in Leaf.

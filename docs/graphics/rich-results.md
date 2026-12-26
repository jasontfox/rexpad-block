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

## Private performance controls

The [validation design](rich-validation.md) passed review at 21973a2. The [plan](rich-validation-plan.md) assigned the shared helper before its dependent run, verified at 259bb4f. The [client checklist](rich-clients.md) records the later live review.

At 4195364 run `python3 tests/rich_perf.py > /tmp/rich-perf.json` in a Git checkout with f5336e4 available. The [recorded observations](rich-perf.json) use the original and combined production renderers with the same feed, navigation and plugin code. Each condition has 30 atomic short-list updates on a private Linux server. Values below are milliseconds, rounded to the nearest integer. The first pane was polled for status and plain capture concurrently.

| Viewer | Panes | Capture median / p95 / max | Status median / p95 / max | Active CPU seconds, server / descendants | Server RSS MiB at three closes / after 10 s idle | Observed descendant launches |
| --- | ---: | --- | --- | --- | --- | ---: |
| Current | 1 | 478 / 532 / 555 | 464 / 506 / 515 | 5.31 / 0.36 | 55.1, 57.2, 53.6 / 50.9 | 5 |
| Current | 8 | 433 / 503 / 519 | 409 / 466 / 491 | 15.53 / 1.01 | 57.0, 52.8, 61.7 / 49.4 | 28 |
| Rich | 1 | 481 / 550 / 551 | 458 / 511 / 516 | 5.32 / 0.37 | 55.8, 57.2, 36.6 / 34.5 | 5 |
| Rich | 8 | 192 / 323 / 439 | 159 / 240 / 327 | 13.58 / 1.00 | 51.3, 39.4, 53.1 / 35.5 | 26 |

Each pane requested zero idle redraws and 30 active redraws. No extra helpers survived closing and no series grew at every close. Sampled launches include temporary anchors and can miss short processes. Summed RSS can count shared pages twice. These short observations cannot establish long-term stability. VT output grew from 202–203 bytes to 416–417 bytes. These are CLI capture sizes, not app transport measurements.

The first overlapping trial completed Current with one pane, then a three-second status call timed out after idle with eight. Rex stopped a Lua timer after over a second in the unchanged feed read at rexpad_feed.lua line 157. No valid sample series survived the aborted run. The runner now records per-condition failures. The complete retry overlapped part of the first cadence trial. Host load and poll phase can affect timings, so the lower eight-pane readings do not establish a speedup. Private servers and temporary directories were removed.

## Isolated observation timing

**The one-second gate remains open.** At e5e0a97 run `python3 tests/rich_cadence.py > /tmp/rich-cadence.json`. The [isolated series](rich-cadence.json) used 30 writes per row, one warmed pane and a fresh private server for each viewer. Values are milliseconds. The VT follow-up occurs outside the timed plain capture.

| Viewer | Capture pattern | Median | p95 | Maximum | At least 1000 ms |
| --- | --- | ---: | ---: | ---: | ---: |
| Current | Plain alone | 1000.2 | 1032.5 | 1048.8 | 15 |
| Rich | Plain alone | 999.4 | 1023.0 | 1028.1 | 14 |
| Current | Plain then VT | 987.9 | 1017.4 | 1024.3 | 9 |
| Rich | Plain then VT | 985.9 | 1011.4 | 1020.7 | 6 |
| Current | Plain alongside status | 498.2 | 541.4 | 552.6 | 0 |
| Rich | Plain alongside status | 498.7 | 546.9 | 547.1 | 0 |

Each condition recorded 30 changes, 30 redraws, zero idle redraws and no five-second misses. Median write spacing followed the observation pattern, around 1000 ms with sequential capture and 498 ms with concurrent polling. Both viewers missed the threshold under sequential observation. This isolates a dependence on polling behavior but does not identify the cause or measure app latency. Keep the gate open until the discrepancy is resolved. Current's warmed idle RSS rose in three successive samples and fell from 47.5 to 33.5 MB after close. Rich ended at 41.1 MB after close. No additional helper remained.

The first overlapping Current run stopped on a logged timer overrun in the feed read during shutdown checks. Its buffered measurements were lost. A second run was interrupted during warm testing to separate measurement workloads. Both temporary roots were removed. The final run waited for the other benchmark to finish, retained failures in the harness and completed with clean logs and cleanup. No polling interval or acceptance threshold changed.

## Client rehearsal

The [runbook](rich-clients.md) at f4e8c61 covers the remaining app review. A temporary private adaptation of c5327bb tests/client_review.py loaded production Current and Rich variants on API 69. The first overlapping run timed out after three seconds during capture. A second reached an incorrect expectation for Current's percentage position. The corrected isolated rehearsal used the original leading percentage for Current and checked the trailing percentage for Rich. Text, VT and HTML passed on both full and split panes. Sequential server convergence was 420 ms for the short fixture, 300 ms for the ladder, 280 ms for initial transition data, 225 ms for the active change, 328 ms for the warning and 341 ms for restoration. Original config bytes, registration, files, pane identity and reference search and cycling were verified after cleanup. Temporary server and state were removed.

This rehearsal used only private registration. The later authorized shared run is recorded below.

## Cross-suite check

Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`. The first overlapping attempt hit a three-second capture timeout. A separate retry exposed the historical gallery baseline delegating to the newly changed production renderer. At ab4362f the gallery uses its own original ASCII settings for that control. All 21 tests then passed in 69.881 seconds with unchanged expectations. The performance comparisons above used the actual original Git blob independently of this gallery harness.

## Live review on December 26, 2026

The user authorized temporary registration and confirmed the design was readable on desktop and iPhone. The review started at 2:36 PM EST on Rex server 1.1.0-preview.4, 7d21151e, API 69. Connected builds included macOS Rex 1.0.2 over Unix and iPhone Rex 1.0.4-preview.2506 over Tailscale. Both clients used the disposable review session. The source revision was bc532f2, with Current from f5336e4 and Rich from c4b91bd. The installed viewer remained available.

The live adapter combined the privately rehearsed module with the Live transport from c5327bb. It registered two temporary flavors sharing one synthetic fixture in Current, Rich and Split windows. Original viewer search and cycling passed after reload. The only original identity change was a Todo terminal the user confirmed closing accidentally. It was reopened in the same window with the existing checklist and tracked under its new ID. All other original identities, registration and configuration diagnostics passed the follow-up check.

Server observations used plain, VT and HTML captures from the four synthetic panes. The short fixture and six progress states loaded. After the clients attached, the Rich title rows measured 170 columns and Split Rich measured 48 and later 43. For 0%, 25%, 50%, 75%, 94% and 100%, VT background runs measured 0/43/85/128/160/170, 0/12/24/36/45/48 and 0/11/22/32/40/43 cells respectively. Every run matched independent rounding and all remaining cells inherited the background. These dimensions describe captured grids and do not identify device screen sizes.

The user reported success with the requested scrolling, follow, search, cycling, clearing, iPhone touch, software keyboard and rotation checks. At 2:42:23 PM EST the synthetic list moved the active task to FINAL ACTIVE. At 2:42:45 PM EST it showed Unavailable while retaining the last good rows. At 2:43:06 PM EST it restored Check rendering and cleared the warning. The user confirmed seeing all three transitions on both devices. All four server captures matched those states and plain text agreed with stripped VT. These are transition start times, with no synchronized device frame timestamps available for an app latency estimate.

The user did not check light and dark appearance, larger text or copying. Selection, accessibility readout and reconnect behavior have no explicit confirmation. The server recorded an iPhone connection change, which does not establish what appeared on the device. Keep these checks and the separate capture-only latency gate open.

Cleanup at 2:44 PM EST removed the disposable session, registration, temporary module and synthetic list. Reference search and cycling passed after removal. An independent verification initially compared a three-field file record with a two-field expectation. Comparing the intended fields confirmed the original bytes and mode 0644. The previous Leaf executable warning was unchanged. The original viewer remained available and all tracked panes, including the reopened Todo pane, retained their identities.

After 30 seconds the configuration, registration and pane checks passed again. The private recovery directory and temporary captures were removed.

## Reconnect review on December 26, 2026

**Passed on iPhone and desktop.** Using cd6ae30 on the same Rex API 69 server, the reviewer closed one client at a time while the other remained connected. For each trial the server reported the original client disconnected before and after the synthetic write. The Rich pane kept its original block ID and a new connection took ownership. The reviewer confirmed the first visible active task and tested scrolling and follow.

| Client | Offline write observed (EST) | First active task reported on return | Follow |
| --- | --- | --- | --- |
| iPhone Rex 1.0.4-preview.2506 | 3:01:54 PM | FINAL ACTIVE appeared immediately | Passed |
| macOS Rex 1.0.2 | 3:03:22 PM | Check rendering appeared immediately | Passed |

The observation of immediate display is qualitative. Both writes were verified in all four synthetic viewers while the target client was offline. One capture during desktop interaction stopped because a separate shell appeared in the review window. No action was taken on that shell. After it was gone, identity checks and capture passed again. The review session, plugin and synthetic data were removed at 3:04 PM EST. Config bytes, permissions, diagnostics, reference viewer search and cycling, and original pane identities were verified.

The user waived further testing of appearance variants, larger text, selection and copy, accessibility and measured app timing. These remain untested. The previously measured capture-only p95 exceeded one second for both versions and remains recorded separately.

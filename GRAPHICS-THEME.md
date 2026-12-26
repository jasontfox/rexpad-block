# Theme 2 · Graphics and visual capabilities of Rex Lua blocks

**Investigation in progress.** See the [evidence and handoff](docs/graphics/README.md). The broader investigation continues independently in [draft PR #8](https://github.com/jasontfox/rexpad-block/pull/8).

The v0.1.0 release uses native styled cells for the Rich checklist. The [verification results](docs/graphics/rich-results.md) cover the specific macOS and iPhone builds and record the capture-only timing miss and untested scenarios. See the [release decision](docs/graphics/rich-release.md) for the approved scope and the [installation guide](README.md) for supported builds, usage, upgrade and rollback.

## What we need to learn

How close can a native Rex block get to the visual quality of the original rexpad viewer while keeping live updates, search, scrolling and a simple installation? Produce a reusable capability guide for Rex block authors and a recommendation for rexpad. Keep the existing JSON writer, read-only binding and native pane as the baseline. A shell-free Lua block must work without a PTY, hidden terminal or per-pane viewer process. Identify any helper, extra pane or client change a candidate needs.

**Remote desktop and iOS Rex clients are equal targets.** Each must have a verified, usable rendering path. Richer visuals may differ by client. No particular host or network transport is required.

The supplied iPhone screenshot shows accurate content, wrapping and bold text. The active row competes with the headings, percentages repeat the heavy ASCII bars, and the groups run together. A successful treatment should make the current task and group boundaries immediately recognizable, keep completed work readable but quieter, and leave room for task text on a phone.

The [API 69 trials](docs/research.md) confirmed Kitty operations in a terminal, colored cells in Lua, and visible escape-command text through frame:print. The older API 64 work in /workspace/research/rex-blocks-api found no working image binding under the names tested. The [server changelog](https://www.superlogical.com/rex/changelog?platform=server) mentions images. **Whether a Lua block can submit actual pixels is still open.** Record findings for specific builds and clients.

## Order and completion checks

| Increment | Requires | Evidence needed to finish |
| --- | --- | --- |
| 1. Establish comparable fixtures (complete) | Execution request | Repeatable isolated run, current checklist and terminal controls, version inventory |
| 2. Trace the rendering interfaces (complete with documented gaps) | 1 | Map from Lua calls to rendered output with a runtime test or a documented gap for each candidate |
| 3. Explore the cell grid (server trials complete) | 1, parallel with 2 | Captured style and geometry samples, limits and fallbacks |
| 4. Test image routes and Kitty (server trials complete) | 2, reuse 1 | Independent verdicts for Kitty, native images, cell rasters and the file viewer |
| 5. Compare checklist treatments (server comparison complete) | 3 and 4 | Same tasks and viewport in each viable treatment, with input and performance results |
| 6. Validate on real clients | 5 | Remote desktop and iOS app evidence for the preferred rendering or a tested fallback on each |
| 7. Decide and document | 6 | Reproducible capability guide, recommendation, trade-offs and any required decision |

When executing, follow the repository's design, review and testing workflow. Use one shared disposable experiment harness and extend it across increments. Retain negative results so future releases need only a targeted rerun. Use the evidence index for execution status.

### 1. Establish comparable fixtures

Start with [the disposable Rex harness](tests/smoke.py), [viewer tests](tests/viewer.py), the local rex-blocks-api smoke and widgets examples, and the Minions implementation in /workspace/source/rex-minions. Use temporary state, socket, config and synthetic lists. Record CLI, server, plugin helper and client builds separately, including API revision, platform, display scale where observable, theme, grid dimensions and connection type. Reproduce preview.4 API 69 as the reference. Compare the newest available build separately if different.

Use one short checklist matching the iPhone example and a long one with mixed states, pinned zero, empty groups, long labels, combining marks, CJK, emoji and RTL text. Add a small known-color pattern with labeled corners, transparency and a one-pixel border to expose scaling, clipping and orientation. Give two panes different images and update counters. Capture the existing Lua viewer and the upstream Kitty viewer side by side. Verify the actual flavor and process tree of each. Save commands and synthetic inputs so a second person can reproduce the controls.

### 2. Trace the rendering interfaces

Reverse engineering the Rex CLI and server binaries for this investigation is authorized. Work on copies or isolated processes. Record binary hashes, build metadata and architecture. Start with CLI schemas, release notes, Lua runtime enumeration and metatables in the plugin helper. Probe creation, draw, input and resize separately. The configuration interpreter may expose a different API.

Use symbols, strings, Go build and function metadata, cross-references, disassembly and decompilation as needed. Trace the Lua registration tables and frame method dispatch, style and widget constructors, draw commands, helper-to-server representation, server-side frame composition and client-facing image operations. Compare the call paths used by the built-in file viewer, terminal Kitty parser and custom Lua block. Look for image handles, byte buffers, decoded pixels, placement IDs, clipping, pixel geometry, theme and scale information. If static analysis is inconclusive, trace calls with the known fixtures in a disposable process.

For each lead record the entry point, argument and return shapes, valid callback context, first observable output, and where the paths diverge. Distinguish a callable Lua binding, a server-only primitive, a client-specific facility and an unresolved lead. A symbol or a successful method return alone cannot establish visible support. Report the smallest missing interface if image submission stops at a boundary. Publish findings and minimal original probes without redistributing Rex binaries.

### 3. Explore the cell grid

Build a capability sampler. Label each swatch or example so a screenshot can be matched to its exact inputs.

| Area | Trials | Inspect |
| --- | --- | --- |
| Color and type | Default, indexed and RGB foreground/background, bold, dim, italic, underline, strike, reverse and combinations | Supported attributes, ignored settings, contrast, theme switches and selection |
| Geometry | Insets, blank rows, dividers, background fills, alignment, truncation, wrapping, nested regions and overlap | Cell widths, edge clipping, redraw order and space lost at 20, 32, 48, 80 and 120 columns |
| Symbols | Checkmarks, hollow and filled circles, partial circles, box drawing, braille, block fractions, emoji and ASCII fallbacks | Missing glyphs, font seams, baseline, double width, stable alignment and legibility |
| Cell graphics | Upper/lower half blocks, quadrants, braille dots and palette-based progress rings using identical source pixels | Effective resolution, aspect ratio, color bleed, rendering cost and portability |
| Motion and input | Static active mark, restrained pulse, progress transitions, focus, wheel, touch, pointer and keyboard | Visible cadence, flicker, idle work, accessible static fallback and hit alignment |

Also test what the grid can report or control about font size, family, line height, cell pixel dimensions and background transparency. Record client-controlled properties explicitly. Exercise the smallest frames, including a single row carrying a feed warning. Keep status understandable without color or motion.

### 4. Test image routes and Kitty

Keep these experiments independent. Use the same reference pattern, followed by a real rexpad render. Follow the [Kitty graphics protocol](https://sw.kovidgoyal.net/kitty/graphics-protocol/) for the terminal control.

1. **Terminal positive control.** Query support, upload a small direct RGB/RGBA image and a PNG, place and crop it, replace it under the same image ID, then delete it. Confirm the client displays the expected pixels and removes them. Record acknowledgments separately from visual evidence.
2. **Lua Kitty path.** Reproduce the frame:print result once with a harmless tiny fixture. If tracing reveals a raw graphics channel, image command API or equivalent protocol bridge reachable from Lua, repeat the control through it. Check chunked transfer, placement IDs, image/text layering, scrolling and per-pane cleanup. If no channel is exposed, document exactly where the bytes become text or fail to propagate.
3. **Native image path.** Try any discovered texture, bitmap, canvas, image widget or frame attachment directly. Start with known pixels, then test PNG bytes or paths if supported. Establish sizing, alpha, scaling, replacement, invalidation and lifetime. Separate native pixel rendering from actual Kitty command transport.
4. **Built-in viewer control.** Open a PNG in Rex's file viewer and replace the file atomically. Check refresh, focus, stale images and whether the same surface can be embedded in a Lua block. If it requires its own pane, record that constraint. Measure the cost of generating images on updates and resize.
5. **Portable fallback.** Compare cell rasters with the real image at the same visual size. Try rasterizing only the progress indicator while retaining searchable text. Compare against a simple glyph at phone scale.

For any successful route, run two panes with overlapping image IDs, alternate 100 updates, resize repeatedly, reconnect, reload, close one pane and inspect the survivor. Require no cross-pane corruption, leaked placements, visible escapes or stale frames. Capture the first and last frame and measure memory after cleanup. Keep routes requiring a hidden terminal, custom server build or modified client in a separate feasibility category.

### 5. Compare checklist treatments

Create a small set of alternatives only after the probes establish what works. Compare the current output against a restrained cell treatment, a richer cell treatment and a pixel or hybrid treatment if proven. Vary one factor at a time before combining choices. Test quieter completed rows, distinct active markers, subtle row backgrounds, separated groups, circular progress symbols, right-aligned percentages and hanging indents. Measure how many complete tasks remain visible and how often labels wrap.

Show proposed visual treatments in Leaf in a new Rex tab for review. Pair each with its actual Rex rendering and identify any differences. Visual approval records a design decision only. Preserve progress calculations, search emphasis, selection, follow behavior, warnings and safe escaping from the [existing viewer](docs/viewer.md).

### 6. Validate on real clients

Connect a desktop Rex client and an iOS Rex client to a remote Rex server. Use the same disposable session and synthetic data. Test narrow splits and full width, light and dark themes, and default and larger text where available. Include portrait and landscape on iOS. Record each client build and capture only the test window. Use server text, VT and HTML captures to diagnose differences.

Exercise fallback behavior by disabling images, substituting unsupported glyphs and turning off color and motion. Verify that each client can still show task text, status, progress and warnings, with live updates, scrolling, follow and search intact. Test switching between clients and connecting both to the same pane. If Rex cannot reliably select a renderer per client, use a shared compatible default and test an explicit opt-in for richer visuals. A missing client test stays open.

Test first paint, theme changes, active-task changes, manual scrolling and follow, live search and highlighting, resizing, reconnect, plugin reload and graceful server restart. Inspect interaction with touch scrolling and the software keyboard. Check whether the client exposes meaningful task text to selection, copy and assistive technology. Verify the reference viewer survives opening and closing the experiment.

Compare one and eight panes against the baseline. Measure idle and active CPU, memory, bytes transferred where observable, draw requests, helper launches and write-to-visible latency over at least 30 updates. Report median, p95 and maximum, distinguishing RPC, server capture and actual client timings. Target p95 under one second on an active local pane, no extra idle redraw requests in static mode, and no accumulating resources after repeated closes. Report remote latency separately. Record unavailable measurements as unknown.

### 7. Decide and document

Deliver a versioned capability matrix, minimal runnable probes, a comparison gallery, resource results and a decision record. For each feature identify whether it is verified on a client, observed only in server output, present only internally, unavailable through the tested interface or still unverified. Include the commands to repeat the tests when Rex changes and verify removal of disposable sessions, temporary registrations and fixtures.

Recommend the simplest native treatment that improves readability on both remote clients. Document how each client selects its rendering path and how to activate its verified fallback. If true images work, compare their fidelity against text accessibility, latency and installation cost. If they do not, document the best cell treatment and the smallest Rex API addition that would enable pixels. Ask for a decision before adopting a material compromise, new major dependency, extra process, terminal-backed design, patched binary or loss of supported behavior. Resolve minor implementation details from evidence.

**Theme boundary.** Completing the investigation produces evidence and a recommendation. A production redesign, migration, release and delivery belong to a separately authorized follow-up. Planning this theme does not start any of those steps.

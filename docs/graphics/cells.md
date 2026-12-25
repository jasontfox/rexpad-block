# What can a Rex cell grid show?

## Problem statement

A busy checklist must still communicate state in a narrow pane, with color or motion disabled. Block authors need to know which style, layout and interaction properties survive server drawing and which require a graphical client check.

## Goals and non-goals

Deliver a labeled sampler, a repeatable width sweep and a compact gallery of actual server results on preview.4 API 69. Cover every area in increment 3 of GRAPHICS-THEME.md. Keep production modules untouched. Defer combined checklist treatments and app verdicts. A VT attribute proves server output only.

## Proposed architecture

Use the private Lab lifecycle and the shared RGBA fixtures on Linux. Render labeled pages for typography, geometry, symbols, raster methods and interaction. Capture text and VT at the actual server grid. Compare default, indexed and RGB colors and styles alone and combined. Exercise blank rows, group margins, fills, overlap, clipping, nested layout, right alignment and continuation indents. Compare Unicode and ASCII states. Use identical source pixels for half blocks, quadrants, braille and a palette progress ring. Record source geometry and per-page cost.

Sweep 20, 32, 48, 80 and 120 columns and one-cell and one-row frames. If the server cannot resize the native pane, use the same drawing code with an instrumented Lua frame and label these results simulated. Confirm a one-row feed warning survives using the actual viewer. Test keys, focus, pointer, wheel, static and finite motion. Record touch, selection, font, scale, transparency and theme properties as unresolved where direct observation is unavailable. Provide a static, color-free fallback and identify the next client checks.

## Risks and mitigations

Use a private socket, disposable files, synthetic data, bounded polling and guaranteed shutdown. Isolate unsupported style trials with protected calls and record rejected or ignored values. Avoid persistent timers. Verify idle redraw requests stop and that the original control still passes. Keep only sanitized captures, measurements, reproduction commands and negative findings. Require repeatable static results and no surviving private server before marking this increment complete.

## Alternatives considered

App screenshots alone cannot separate font behavior from server encoding. A Python grid model can disagree with Rex text widths. Prefer the real Lua helper with native Rex text APIs and a paired actual server capture. Simulated frames describe drawing intent only. A client test remains necessary for glyph seams, contrast, smoothness and touch.

## Evidence matrix

- Exercise default, indexed and RGB foreground and background, bold, dim, italic, underline, strike, reverse and combinations. Compare captured attributes and explicitly attempt selection and theme switching through available lab commands. Evaluate contrast on known swatches and leave actual client contrast and selection open until observed.
- Show left, center and right alignment, truncation, wrapping and hanging indents. Include checkmarks, hollow, filled and partial circles, box drawing, braille, block fractions, emoji and ASCII. Record reported width, clipped text and overlap order per sample. Check seams, baseline, missing glyphs and double width separately on clients.
- Run a finite restrained pulse and progress transition beside a static mark. Measure request cadence and idle work, compare pointer hit targets and keyboard actions with the drawn rows and attempt wheel and focus input. Retain unsupported actions as gaps. Flicker, selection, touch and apparent smoothness need app evidence.
- Inventory font size, family, line height, cell dimensions and background transparency. Separate control from query support. Each sample must have an ID, intended input, observed server output or reason unavailable, and a static fallback or client check.

Bound work to eight pages of at most 120 × 24 cells, one fixed sweep, at most eight timed animation steps and ten seconds per observation. Reuse one sampler instance. For each static page collect five sequential page-request to changed server capture durations with a unique sequence marker, report median and maximum milliseconds plus final VT byte count. These include RPC overhead. GPU cost and display latency remain unknown. Count additional explicit redraw requests during one settled second.

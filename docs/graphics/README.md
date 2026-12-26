# Graphics investigation handoff

Start with [the theme](../../GRAPHICS-THEME.md). Follow its dependency order. Each increment should link its design, plan, review findings, runnable checks, observed evidence and remaining gaps here. Record the exact revision or input hashes, environment, commands and expected versus observed results. Keep server captures, protocol replies and app observations separate. Retest a negative finding when the interface or build changes.

**Desired treatment · user approved** — [Rich with full-width title progress](gallery.md#progress-behind-the-title). The [approved preview](title-fill.png) supersedes the earlier visual alternatives. The original Rich window and the standalone heading probe each show only part of the selected design.

## 1 · [Comparable controls](controls.md)

The reference installer on PATH reports preview.4, commit 7d21151e83b8e4add3ca8c690a676058c9d47a90, API 69. The [server changelog](https://www.superlogical.com/rex/changelog?platform=server) listed preview.4 first on 2026-12-25. No newer comparison target identified. The installed writer reports c05f969063fa via Go module metadata.

The coordinating server listed Windows rex-win32 0.1.1-preview.62 and Mac Rex 1.0.2 over Unix and iPhone Rex 1.0.4-preview.2506 over Tailscale. These are inventory observations only. The isolated runs have no app attached. Display scale and client theme are unknown.

### Prior art

- tests/smoke.py supplies private directories, bounded polling and explicit socket selection. Its module instrumentation must be removed for a baseline. tests/viewer.py covers existing interaction behavior.
- /workspace/research/rex-blocks-api/smoke.sh uses a private socket, and widgets.lua pairs two pixel rows using foreground and background colors. /workspace/source/rex-minions/panel.lua composes styled spans. These are research references, independent of the test dependencies.
- Upstream view.go uses stdin for terminal input and stdout for graphics. strips.go chunks compressed RGBA uploads. A tap on stdout can preserve transmission evidence when text capture is empty.

### Review log

Goldfish design round 1 on f481d48 found an ambiguous pane count and an underspecified phone example. Assigned two checklist pairs and a separate A/B pattern pair. Matched the example features described in the theme. The original screenshot is unavailable here, so exact wording and visual correspondence remain unverified.

Round 2 requested a named procedure, explicit viewer identities and proof of Kitty traffic, the remaining baseline references and a comparison of layouts. Added the reproduction contract and alternatives. Treat upstream output as an expectation until measured.

Design rounds 3 and 4 had no blocking findings. Round 4 requested a precise fixture manifest. The report now explicitly pairs exact inputs and geometry with assertions and output hashes.

[Implementation plan](controls-plan.md) round 1 on 3600ef7 found unspecified feed and pixel values, packet framing, atomic writes, pane construction and output paths. Added exact inputs, Lab.write ownership, terminal pipelines and file actions.

Plan round 2 on 07e32ab flagged unclear test versus documentation scope, command and metadata omissions, and possible confusion between the A/B packets and upstream chunking. Spelled out the scope, viewer arguments and inventory. Only upstream uploads use the chunk parser. A/B each use a single command with 4096 base64 payload characters.

Plan round 3 requested explicit update order, report schema and progress. Added each checkpoint and record shape. Checked rexpad_view.lua lines 22–65. Omitted progress computes 50% for the mixed group and 0% for Delivery. Only Pinned needs an explicit override.

Plan round 4 asked for build comparison, pre-build research and failure retention. The first two are already recorded above. Linked them directly from the plan and made the failure record fields explicit.

Plan round 5 requested explicit trigger timing and stable commit gates. Specified immediate initial packets, one write after the trigger and three test-gated commits. Continue review under the standing instruction to repeat until clean.

Plan round 6 passed readiness. The codebase reviewer flagged the existing smoke test non-root requirement. Confirmed this environment runs unprivileged and documented the prerequisite.

Plan round 7 requested clearer redaction and process identity rules. Restricted text fields to sanitized Rex captures. Specified Linux parent traversal and PID plus start ticks across multiple snapshots, including the failure path.

Plan rounds 8 and 9 reviewed 3163b54. Added explicit success logging and executable hash sources. Kept image data for feed observations because the upstream viewer emits it. The proposed navigation and 32-column assertions test later increments. Here the long list supplies those inputs and the captured grid determines which rows can be observed. No claim of offscreen or phone rendering.

Targeted Goldfish checks on f58f7fe cleared both the role and image mapping and the scope of width and navigation checks. The fixture builder and tester use a transparent pixel at (15,12) in both frames. Only (16,12) turns green in the second frame.

### Repeat the baseline

Use an unprivileged Linux account, Python 3.11+ with assertions, /proc, tee, rex and rexpad. From the checkout run the following. Each output path must be new. Keep only the reports you need.

```sh
python3 tests/test_graphics.py
python3 tests/smoke.py
python3 tests/viewer.py
out=$(mktemp -d)
python3 tests/graphics.py "$out/first"
python3 tests/graphics.py "$out/second"
git diff --check
```

See [the representative run](report.json), [fixtures](../../tests/graphics_fixtures.py), [independent checks](../../tests/test_graphics.py) and [private runner](../../tests/graphics.py). Each observation links a name and counter to its exact JSON or pattern hash, plain text and one image payload. For A and B regenerate raw RGBA with pattern(name, counter). For checklists the digest is the first complete placed upload sampled in the interval. Animations can change image IDs and hashes without a new task. Compare checklist text, traffic presence and image dimensions across repeats. Compare all pattern hashes exactly.

### Observations on preview.4

The native panes produced readable text, including 50% for Review and 0% for Empty and Pinned. The upstream viewer's terminal text captures were empty. Its stdout contained compressed RGBA uploads and placement commands for matching IDs. The short and long samples measured 1280 × 816 and 1280 × 2822 pixels respectively. These are payload sizes. The terminal grid reported 80 × 24 with 8 × 16 pixel cells. The native size method also reported 80 × 24. The two terminal patterns shared image ID 7, emitted distinct exact packets, and changed independently. Quiet mode suppressed protocol replies. Only client observation can establish visible placement and isolation.

Process snapshots showed one shared Lua helper, two upstream rexpad viewers and two pattern scripts. Each terminal had a shell and tee for measurement. No additional viewer was observed for the native panes. CLI, server and helper had the same executable digest. The writer binary is reported under writer even when used in view mode.

### Verification and failures

Five fixture tests passed on 909a339. The existing smoke suite passed with a 967 ms active server capture and the viewer suite passed ownership, recovery, navigation, search and reload checks. This single timing is insufficient for a latency distribution.

During development on 909a339 with the pending harness, the first run and diagnostic repeat stopped at A-1. The expected standalone marker had leading spaces in the Rex text capture. The exact outbound packet matched. The next check was to compare stripped lines while keeping the packet check byte-exact. The corrected runner at a1334b3 passed all eight checkpoints. Both failed runs reported removed temporary roots and sockets with no tracked survivors.

To exercise cleanup on failure, run this in a fresh output directory. Expect exit 1 at short-0 with RuntimeError. Inspect forced/report.json for the error and cleanup results.

```sh
out=$(mktemp -d)
python3 - "$out/forced" <<'PY'
import runpy, sys
from unittest.mock import patch
sys.path.insert(0, "tests")
from smoke import Lab
sys.argv[0] = "tests/graphics.py"
with patch.object(Lab, "capture", side_effect=RuntimeError):
    runpy.run_path(sys.argv[0], run_name="__main__")
PY
```

At df4d8d0 both full runs passed all eight observations. The only differences were upstream update IDs (short 22 vs 21, long 36 vs 35). All hashes matched. Both surfaces reported 80 × 24 with 8 × 16 pixel cells. The forced run exited 1 at short-0 as expected. All three reports showed removed roots and sockets, empty survivor lists and no private paths. The staged whitespace check passed.

## 2 · [Rendering interfaces](interfaces.md)

[Probe plan](interfaces-plan.md). Design review on 9004a7a requested explicit failure handling, scope and a comparison of static, runtime and debugger approaches. Added bounded, private probes and cleanup. The second design review flagged that Lua attribute access can run __index even under pcall. The probe now distinguishes raw enumeration from allowlisted lookups on known Rex objects. No dynamic method discovered by enumeration should be invoked.

Initial reconnaissance on a temporary copy found a stripped x86-64 ELF. go tool nm reported no symbols. readelf -S showed .gopclntab and .text. go version -m reported go1.27.4 and module v0.0.0-20261223223754-7d21151e83b8. The copy was removed.

Design round 3 required a precise object boundary. Restricted dynamic geometry reads to the frame dimensions used by the production viewer. Round 4 cleared the design with a clarification to use standard getmetatable and raw traversal only.

Plan round 1 on cba50ee requested explicit raw reads, the source of the styled call and unambiguous resize targets. Added the exact syntax, type handling and two distinct calls.

Plan round 2 required a stable map schema, concrete callback signatures, one config context, deterministic static verification and explicit integration checks. Added the acceptance schema and coordinator duties.

Plan round 3 requested an explicit module copy, resize failure cases and independence of the static verification. Specified the copy, failure conditions and manual objdump check.

Plan round 4 confirmed the module copy and requested precise error classes and an independent verification record. Defined the single lowest-address call, fresh copy, digest and commands for static.md. Made a native 409 conflict the only accepted failed request.

Plan round 5 requested an explicit comparator and cleanup on failed manual checks. Named the edge-producing digest and matching callee entry and required an EXIT trap immediately after temporary directory creation.

Targeted round 6 cleared the digest, callee and cleanup requirements.

### Runtime observations

Run `python3 tests/interfaces.py` to regenerate [the runtime inventory](runtime.json) and `python3 tests/test_interfaces.py` to repeat it and inject a capture failure. Both tests passed at 8d604bf. All three private servers exited and their temporary roots and sockets disappeared. A fresh `python3 tests/graphics.py OUT` passed all eight checkpoints with the same CLI digest as [the baseline](report.json).

| Entry and context | Input and observable result | Boundary and next test |
| --- | --- | --- |
| rex do | The raw rex table had no tui key. The synthetic inventory for a missing object contains only absent entries. | This tests rex do only. Repeat separately inside init.lua before making a config-wide claim. |
| Plugin create, draw, key | Each exposed rex.tui.style, field and text_view as functions. The event had key and text. Sending j changed PROBE-0 to PROBE-1 after self:redraw(). | No raw image, bitmap, texture, canvas, byte buffer, placement or raw transport entry matched the candidate list. A function-valued self index remains unresolved. |
| draw frame | frame:print at (1,1) with style({bold=true, fg="#ffcc33"})(marker) yielded SGR 1 and 38;2;255;204;51. Dynamic width and height returned 80 and 24. | The frame index was hidden or missing even though print worked. An absent raw entry cannot rule out dynamic image methods. Check dispatch on future builds. |
| block call size | Both returned 80 × 24 and 8 × 16 pixel cells. | Out-of-band size RPC does not establish Lua access to pixel dimensions, theme, scale or clipping. |
| com.superlogical.terminal.resize | Same 26 × 11 request with 10 × 20 pixel cells applied to the anchor. Native returned a 409 conflict and stayed unchanged. | This method targets terminals. A client-driven native resize and subsequent draw remain unverified. |

### Static evidence and boundary

See [the call map and reproduction commands](static.md) and [Go scanner](../../tests/interfaces.go). Two corrected runs of `go run tests/interfaces.go` matched byte for byte. All 19 selected edges were checked against the trace. The independent tester verified its first direct call with objdump on a separate digest-matched copy. gofmt, go vet and whitespace checks passed. Discard the initial mapping based on the ELF section address, which was 64 bytes below the Go code base. The corrected scanner validates the base against shared symbols.

| Route | Last established operation | Unresolved step and targeted rerun |
| --- | --- | --- |
| Lua helper | Styled text reaches a screen row. Screen.Draw calls Terminal.Write. | No direct call from the inspected Lua TUI functions to a named image primitive. Check new frame bindings and compare helper and host streams for one marker. |
| Terminal | The control emitted compressed uploads and placements. Internal mux code calls kittyapc.Inspect. | Exercise replies, replacement and deletion independently of displayed pixels in increment 4. |
| File viewer | Internal decoder creates a Go image and the frame calls ImageClipped. Screen rendering includes image encoding. | Test PNG replacement and pane ownership. No Lua embedding demonstrated. |

The smallest missing capability observed here is a Lua-accessible handoff from an image payload to a clipped frame placement with defined lifetime. The internal viewer demonstrates a similar Go operation. A public binding and compatible helper transport would need verification. This evidence does not exclude an indirect or differently named facility.

## 3 · Cell grid

See the [gallery, timings and style verdicts](cells-results.md) and [machine-readable samples](cells.json). The captured server grid was 80 × 24. Other widths used instrumented drawing frames. Client appearance remains open.

## 4 · Image routes

[Route verdicts and retest procedure](image-results.md) link the terminal and viewer reports. Kitty acknowledgments were positive on terminals. Lua frame printing produced command text. The built-in file viewer required its own pane and an explicit reload to update the size header within the test window.

## 5 · Checklist comparison

The [gallery and interaction results](gallery.md) pair simulated phone-width layouts with real server captures. [All ten modes](treatments.json) include both synthetic feeds. The richer layout needs client contrast and glyph checks. No desktop or iOS approval is implied.

## 6 · Client checks awaiting app evidence

The selected design adds [full-width background progress](gallery.md#progress-behind-the-title) to [Rich with percentage-only headings](gallery.md#rich-with-percentage-only-headings). The `rich_titles` variant provides the text layout. The background is a separate heading probe. The prior temporary session's Rich window used the original `rich` variant.

Start with the [trial register, findings and run status](client-results.md). Use the [client steps](client-checks.md) for desktop and iPhone evidence. Keep unobserved client behavior open.

The temporary registration was removed and restoration verified. [The cadence control](client-results.md#observer-effect-and-repeat-closes) shows capture-only p95 above one second despite the faster combined probes. [Shared connection evidence](client-results.md#shared-connection-evidence) covers both clients. No app screenshots or recordings are on file.

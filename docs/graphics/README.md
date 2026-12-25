# Graphics investigation handoff

Start with [the theme](../../GRAPHICS-THEME.md). Follow its dependency order. Each increment should link its design, plan, review findings, runnable checks, observed evidence and remaining gaps here. Record the exact revision or input hashes, environment, commands and expected versus observed results. Keep server captures, protocol replies and app observations separate. Retest a negative finding when the interface or build changes.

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

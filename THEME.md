# Research and initial implementation

**Native rexpad for Rex.** The [research](docs/research.md), [design](docs/design.md) and [live block](docs/plan.md) are complete. The v0.1.0 Rich checklist passed the observed desktop and iPhone checks. See the [verification results](docs/graphics/rich-results.md) and [release decision](docs/graphics/rich-release.md). The goal is a live rexpad checklist in a Rex Lua block with no shell, PTY or terminal viewer in the pane. Keep the existing agent commands and retain Kitty graphics wherever the native interface permits.

**Selected feed.** Let the existing rexpad CLI own the list. Bind one native viewer to that same list and read it directly. This lets agents write before the pane opens, keep working while it is closed, and resume without a new service or migration.

## Evidence and limits

- Upstream [storage and progress](https://github.com/almonk/rexpad/blob/c05f969063fa369add44462d4f515a8e0bbd44bd/model.go) and [commands](https://github.com/almonk/rexpad/blob/c05f969063fa369add44462d4f515a8e0bbd44bd/main.go) save a complete JSON list by renaming a fixed temporary file. Clear writes an empty list. A single writer can replace the file cleanly for readers. Concurrent read-modify-write commands can lose changes or collide on the temporary file.
- The [viewer](https://github.com/almonk/rexpad/blob/c05f969063fa369add44462d4f515a8e0bbd44bd/view.go) sends Kitty upload, placement and deletion commands to a terminal. The [user guide](https://github.com/almonk/rexpad/blob/c05f969063fa369add44462d4f515a8e0bbd44bd/README.md) defines scrolling, follow and find behavior.
- Local Rex probes (rex-blocks-api/README.md) verified Lua block methods, cell drawing, timers, reload state and RGB half blocks on preview.2, API 64. The tested image bindings were absent. The test server and CLI report preview.4, API 69. Verify the actual server and client separately. Terminal Kitty support alone proves nothing about a Lua frame.
- Minions [reader](https://github.com/jasontfox/rex-minions/blob/153e59561a6f0937756e35d7b527084662780d8d/activity.lua) and [block](https://github.com/jasontfox/rex-minions/blob/153e59561a6f0937756e35d7b527084662780d8d/minions.lua) demonstrate protected file reads, JSON decoding, keeping the last good data and redrawing from cache. Its [watcher](https://github.com/jasontfox/rex-minions/blob/153e59561a6f0937756e35d7b527084662780d8d/watch.py) derives activity from other databases. Rexpad already writes the desired data. An unchanged checklist can be valid indefinitely.

## Order and gates

| Increment | Depends on | Completion evidence |
| --- | --- | --- |
| 1. Prove graphics | Execution requested | Styled cells approved and observed on macOS and iPhone |
| 2. Prove the feed | Same as 1, run alongside it | Verified through isolated trials |
| 3. Decide the design | Both trials | Approved styled cells and existing JSON feed |
| 4. Build the live block | Accepted design in 3 | Verified through the isolated smoke suite |
| 5. Integrate the viewer | Passing 4 | Verified ownership, input, search, reload and graceful restoration in isolated suites |
| 6. Validate and deliver | Passing 5 | Client review complete for v0.1.0 with the documented scope and limitations |

### 1. Prove graphics

Use the isolated smoke harness (rex-blocks-api/smoke.sh) as a pattern for both trials. Use temporary home, config, socket and synthetic lists. Record versions, commands, client observations, timings and cleanup. Leave live configuration and personal lists alone.

1. Compare a known small color pattern and a representative rexpad list in the terminal viewer against the same fixtures in a real Lua block. Confirm its flavor and absence of a terminal process. Inspect available frame, image and supported protocol interfaces on the target build.
2. Test actual Kitty upload, placement, replacement and deletion if exposed. Test a native image surface separately with a PNG from rexpad render. Establish how the block obtains size, scale and theme, and how a fresh image reaches it after changes. A static PNG alone fails the live viewer test. Measure render latency and process launches before proposing any external renderer.
3. Check the graphical client directly at narrow and wide sizes, light and dark themes, after repeated updates, scroll, resize, reconnect, reload and close. Run two panes with different fixtures. Require legible rows, correct clipping, no stray escapes, stale pixels or interference between panes. Save client screenshots alongside logs. Text capture alone cannot establish success.
4. If images fail, demonstrate styled text with status glyphs and small progress marks using rex-blocks-api/widgets.lua as a reference. Record lost fidelity and accessibility differences. Label each result Kitty, other native image, cell drawing or unverified. Missing client access leaves the test open.

### 2. Prove the feed

| Candidate | What it buys | What would justify it |
| --- | --- | --- |
| Read rexpad JSON on a timer | Existing CLI, persistent current list, no extra writer | Default if the server can read the same file cheaply and reliably |
| Push a full list by Rex block method | No idle reads, possible across separate filesystems | Test if file access or polling fails. Account for targeting, missed updates, replay on reopen and changes to every writer |
| SQLite keyed by agent session | Transactional edits and indexed expiry | Consider only for demonstrated concurrent writes or lifecycle queries that simpler storage cannot meet. Prove Lua access or price a bridge, writer changes, locking and migrations |

**Binding.** Check the exact upstream order of --list, REXPAD_LIST, writer REX_BLOCK and default. Resolve the writer's state root (`$XDG_STATE_HOME/rexpad` or `~/.local/state/rexpad`) and normalized list name once. Upstream replaces runs outside ASCII letters, digits, dot, underscore and hyphen with a hyphen and trims edge hyphens. Pass a safe explicit key to the viewer. Reject empty or ambiguous mappings. Never infer the writer from the viewer's own ID or silently select a shared default. Verify server account, path and read permissions, including different XDG settings and remote hosts. Confine reads to the intended state root.

**Session experiment.** Compare pane defaults with an explicit stable agent session ID supplied to every command via --list. Verify the ID is actually available and stable on resume. Use two agents in one Rex session, a reused terminal with a new agent, one resumed agent in another pane, and two viewers of one list. Require no crossover. Check normalization collisions and absent identifiers. Keep one coordinating writer per list for this trial. If simultaneous edits are required, test serialization before introducing a database.

**Cost and recovery.** Start with a 500 ms timer, compare bytes before decoding and redraw only on change. Replay set, add, start, next, done, edit, remove, progress and clear. Include null arrays, malformed and oversized files, rapid replacements, deletion, permission loss and recovery. Distinguish waiting for first write, valid empty and unavailable. Keep prior rows visibly marked unavailable on read failure and discard them on rebind. Measure idle reads, CPU, memory, redraws and write-to-visible time with one and several panes. Proposed pass criteria are zero idle repaints due to polling, bounded memory, no helper per poll and latest valid state visible within one second under normal local load.

**Retention.** Measure file growth across completed sessions. Direct reading adds no history or copies. Leave upstream lists under writer control. If automatic cleanup is needed, trial only synthetic, explicitly managed lists with recorded session end and last activity. Dry-run expiry, recheck liveness before deletion and skip active, resumed, shared, unknown and user-named lists. A checked final row, old timestamp or closed pane alone cannot establish session end. Agree on lifetime and recovery before enabling deletion.

### 3. Decide the design before feature code

Record a short decision table with trial evidence, rejected options, remaining limits and acceptance checks. Select working Kitty plus direct JSON without a human checkpoint if both pass and there is no material compromise. Resolve minor details such as polling interval from measurements.

**Ask before implementation whenever a choice has more than minor tradeoffs.** Present evidence, recommendation and consequences together. Examples include accepting visibly different graphics, requiring a renderer process, dropping supported behavior or clients, changing pane versus session ownership, replacing the writer, or expiring user data. Confirm any major new dependency separately before adding it. If no viable path passes, keep the feature blocked and specify the next experiment. Approval settles only the stated decision.

### 4. Build the live block

Register a Lua flavor with a validated list binding. Implement only the selected feed and renderer. Keep source data in one place, disposable render data in cache and only necessary view settings in reload state. Keep I/O out of draw. Preserve group order, IDs, titles, wrapped text, pending, active and done states, multiple active rows, and pinned progress including zero. Automatic progress counts active as half and empty groups as zero.

**Done when** fixture comparisons and isolated CLI-to-client tests pass for the approved route, including error recovery, tiny panes, Unicode, theme changes, resize and two independent lists. Confirm closing the viewer leaves agent writes intact.

### 5. Integrate the viewer

Provide an explicit session and anchor aware open, reuse and close workflow. Keep upstream commands usable. Avoid duplicate panes and focus theft. Scope reuse to the selected target and list. Match upstream scrolling, follow, find and quit behavior against the guide. Document the chosen invocation for agents, including how to reuse a session key.

**Done when** repeated opens, wrong-target protection, keyboard and wheel navigation, filtering during live updates, close and reopen, plugin reload and full server restart have separate passing checks or previously approved limitations. Verify no unrelated pane or list changes.

### 6. Validate and deliver

The v0.1.0 [release plan](docs/graphics/rich-release-plan.md) covers regression checks, a clean install and rollback rehearsal, release verification and deployment. The [installation guide](README.md) lists the supported builds, upgrade and rollback steps, troubleshooting and untested client scenarios. The release accepts the capture-only p95 miss under sequential observation. App timing remains unmeasured. See the [verification results](docs/graphics/rich-results.md) and [release decision](docs/graphics/rich-release.md).

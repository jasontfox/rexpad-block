# Live native checklist

## Problem and outcome

Agents already maintain rexpad lists. A person following work in Rex needs to see current tasks without a terminal process running a second viewer. Increment 4 provides a read-only native Lua block on Linux Rex preview.4 API 69. Increment 5 adds navigation and lifecycle commands after this block passes. The existing CLI and its Kitty viewer remain independently usable.

## Goals and non-goals

Deliver a live, grouped, theme-compatible view with visible recovery states. Editing, history, account sharing, automatic cleanup, navigation and viewer management are outside the live block increment.

## Architecture

Resolve the key to rexpad/<key>.json under the state home. Each pane owns one chain of module-level rex.after callbacks guarded by a unique cache token. Close invalidates the token, and recreation replaces it. Check ownership before I/O, before publishing results and before rescheduling. On plugin restart the old helper exits. Exercise repeated reload, close and reopen, checking for stale callbacks or duplicate reads. The timer checks the file, reads bounded bytes, validates changed snapshots and replaces the per-pane cache. Draw wraps the cached rows to the frame width without disk access.

## Alternatives considered

The [trials](research.md) support reading the current JSON file every half second. No service runs between writer and reader. A direct method push would require modifying every writer and replaying missed updates. SQLite would introduce migrations and a new writer while leaving existing CLI races unresolved. One agent owns each list and waits for each writer command to exit before starting another. Delegates report to that agent without writing. This operating rule requires no CLI change. Concurrent independent writers are unsupported, as confirmed by the lost-update trial. Verify sequential additions persist while two readers are open. The block never writes, prunes or copies tasks to durable state.

Rex printed Kitty commands as text in Lua. PNG generation alone cannot display an image there. The approved native view uses styled cells and compact progress marks, trading pixel typography for a shell-free pane. Graphical client checks remain mandatory before release.

## Binding and safety

Each pane binds once to one explicit canonical list key. The writer uses the same --list value. Require a state_home creation option equal to the writer’s canonical absolute XDG_STATE_HOME (or HOME/.local/state). Independently derive that same path from the server environment and reject a mismatch before reading. Test with different server and writer roots and identical keys. Only a matching root may show data. Support one trusted server account and a private, local, regular-file state directory under its absolute XDG state home or home fallback. Before enabling the plugin, the server account owner must create the rexpad directory with mode 0700, verify its owner and mode with stat, and stop installation if either check fails. This is an installation prerequisite because the Lua metadata API lacks owner and mode fields. Only trusted operators may write there or create panes. No arbitrary paths, remote shares, symlinks or automatic agent discovery. Operators must use distinct keys per agent, reusing the key to resume. Reject names that would change under writer normalization, empty keys, dot paths and path separators. Treat the directory as a trust boundary. Anyone viewing the pane can read its tasks. Keep task text out of logs and render control characters as inert spaces.

## Accepted writer format

Use the unversioned rexpad c05f969063fa object with a positive integer next_id. Reject explicit version or schema_version fields and ignore unrelated extra fields. Groups (groups) and each group's items are ordered dense arrays. Treat missing, null and empty collections alike, because Rex decoding loses the distinction between absent and null, and between empty arrays and empty objects. Each group has a string title and optional numeric progress in [0,1]. Each item has a unique positive integer id across the list, string text and status pending, active or done. A null progress is automatic. Any incompatible row invalidates the whole snapshot.

For up to eight open panes, cap each list at 64 groups, 512 total tasks, 4096 bytes per title or task and 64 KiB of combined display text. These conservative starting limits bound layout work independently of the file size. Report limit violations as unavailable.

## States and display

Show waiting before the first file, an explicit empty state on clear, and an unavailable warning on unreadable, oversized or malformed data. Keep last good rows under the warning. Successful reread clears it even for identical bytes. Reopening or reloading reads from disk. A new binding starts with no prior rows. Poll outside draw and avoid repeated decoding and repaint requests for identical input.

Keep ordered titles and wrapped rows with distinct non-color markers for pending, active and done. Retain numeric IDs in the cached model for later use. This increment displays the first page only. For each group independently show a compact gauge and percentage using done plus half each active over item count, zero for no items, and an explicit progress fraction including zero in preference to counting. Fit narrow panes safely and indicate overflow on this first page.

## Risks and mitigations

- Path redirection or blocked reads. Require a canonical absolute state root. Confirm the full real path equals the constructed path and stat reports a regular file before opening. Reject mismatches and failed checks. Missing files follow the waiting rule. These checks cannot stop a malicious swap between operations. Require a private directory tree controlled by a trusted operator and writer.
- Hidden stale data. Show errors above retained rows. At one line show the warning alone and keep rows cached.
- Resource exhaustion. Cap input size and collection lengths, reuse cached layouts by width, and use only the shared Lua helper.

## Limits and acceptance

Bound reads to 1 MiB plus one detection byte and reject excessive structures before layout. Target small agent lists. Poll cost grows with bytes and pane count. Use a private local directory to avoid blocking reads on special files or network I/O. Test two independent panes, rapid replacements, recovery, clipping, Unicode, theme-safe colors and retained writer state after close. Require updates in server captures within one second on an active local pane, no idle decode or redraw requests and no process per poll. Verify actual client appearance, resize and reconnect separately before release.

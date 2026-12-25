# Research and initial implementation · feasibility record

Rex Server and CLI 1.1.0-preview.4 (API 69), Linux, and rexpad c05f969063fa. The trials used disposable storage and synthetic tasks. A server capture establishes what the server emits. It cannot establish what a graphical client displays.

## Can the Lua block display the Kitty viewer?

The [Rex server changelog](https://www.superlogical.com/rex/changelog?platform=server) mentions images in its Lua block announcement. No usable path emerged on this build.

- Start a private server with a temporary config, Unix socket, state directory and restoration disabled. Register two instances of a test flavor. Examine rex, rex.tui, the block and its drawing frame for image, placement, raw output and pixel sizing interfaces. The exposed TUI constructors were field, style and text_view. The tested image and Kitty names were absent.
- Print a one-pixel Kitty transmission between two markers in the isolated frame. The capture contained replacement characters and literal command text. Never send escape sequences through task labels.
- Print colored half blocks, a progress mark and status rows, change a counter ten times, reload the plugin and inspect both instances. The cell output can represent the checklist. It cannot reproduce rexpad's exact typography or ring animation.
- As a control, render the same synthetic list with rexpad render at widths 180 and 520 in both themes. Twenty fresh process runs produced PNGs in roughly 12–26 ms each in one run and 14–39 ms in the final repeat. Producing a PNG does not give the Lua frame a way to display it.

Graphical verification remains open. The isolated server had no attached app. Check both themes, narrow and wide panes, scrolling, reconnect, reload and closing one of two panes on an actual client. Retain screenshots before declaring graphical compatibility.

## Who owns the checklist?

Use the existing writer with one coordinator for each list. Keep the block read-only. Direct reads leave the upstream viewer available and avoid database migration, a second writer, event replay and background services.

- Vary the flag, environment and pane independently. The writer chooses --list, then REXPAD_LIST, then REX_BLOCK, then default. Its normalizer maps both “a/b” and “a b” to “a-b”. An all-unsafe name can create a hidden .json file. Use canonical, nonempty identifiers and bind explicitly. Prefer an absolute state root. A different XDG root missed the file.
- Two synthetic session keys stayed separate on the same pane. Reusing one explicit key on another pane recovered the list. A reused pane default exposed the previous tasks. The execution environment supplies thread and session identifiers, but synthetic tests do not prove real resume semantics. Avoid silent rebinding.
- Exercise set, add, start, next, done, edit, rm, progress and clear. A pinned zero survives. Auto removes the override. Clear writes null groups and next_id 1. An absent file and a cleared list look alike through the CLI but differ on disk.
- Run three batches of 80 simultaneous adds with 24 workers. In the first trial only 38–42 rows survived per batch, even though 49–53 commands reported success. The fixed temporary filename also caused rename errors. A cooperative lock around the entire command preserved 80/80 in every batch. It only protects cooperating writers. A viewer cannot fix races in external commands.
- Sixty completed synthetic lists retained 12,240 bytes of JSON excluding filesystem overhead. Clear retained a 37-byte file. Directory and file modes were 0755 and 0644 under the tested umask. Use a private state directory for sensitive work. Reading existing lists adds no persistent task copies. Leave deletion to the owner. No reliable session-end signal was established, so no automatic pruning is proposed.

The terminal control confirmed Kitty query, upload, placement, replacement and deletion using an 8×8 RGB fixture. Placement after deletion failed as expected. Both Lua instances instead emitted colored cells at 80×24 after keyboard activation. A scrolled and survived reload. B stayed byte-identical across updates to A and its closure. The user approved styled cells with compact progress marks, retaining the original Kitty viewer and requiring app verification before release.

## Can the block read the writer directly?

With the writer and server using different state roots, the Lua probe read the intended absolute file with both rex.fs.read and io.open. The former ignored an extra length argument. The latter bounded the read to 1 MiB plus one byte. Both permission denial and absence returned generic errno 1 through io.open, with distinct diagnostics.

A 500 ms timer handled the command sequence above, null collections, malformed input, invalid schema, a 10 MiB file, deletion, restoration with identical bytes and permission changes. Errors retained previous rows with a warning. The latest of 40 rapid replacements arrived in one decode. These transitions took up to 516 ms to observe by RPC.

| Idle panes | Polls per pane in 12 s | New decodes or requested redraws | Server / plugin CPU, % of one core |
| --- | --- | --- | --- |
| 1 | 24 | 0 | 0.167 / 0.167 |
| 8 | 24 | 0 | 0.167 / 0.333 |

Sampled high water marks were 58,988 KiB for the server and 34,456 KiB for the plugin. Short samples do not establish a long-term bound.

Two eight-pane runs with 24 updates each measured at most 611 ms by RPC across the four same-list panes, while the second list stayed isolated. A new viewer picked up a change made while closed. The activated screen test recorded six changes within 997 ms using a module timer. Over eight settled seconds the per-instance timer produced nine draw callbacks versus one each for the no-timer control and the module timer. Both polling variants requested zero idle redraws. Prefer a module timer with an explicit lifetime guard. Retest active displays because the server capture margin is small.

An API 69 rex do metadata probe on a temporary regular file, symlink, FIFO and missing path showed that rex.fs.stat follows links, reports file for regular files and other for FIFOs, and returns a not found diagnostic for absence. rex.fs.realpath resolved the link to its target. Check both functions in the plugin integration test and fail closed on unsupported metadata.

## Production block check

The integrated suite exercised the actual writer, malformed and oversized snapshots, distinct bindings, repeated reload and reopen, and a synthetic close during refresh. An independent uninstrumented run captured an initial write in 496 ms, the last of 20 edits 389 ms after writer exit, and clear in 531 ms. Earlier capture-only sampling included a 1.007 s result and a timeout at one second. Headless polling can therefore miss a one-second deadline. Treat the target as a measurement on an active pane and verify it again on the graphical client.

The uninstrumented capture showed the following rows. VT also confirmed bold headings and active text.

```text
50% [###--] Work
[x] Shipped
[~] Reviewing
[ ] Queue café 猫
0% [-----] Later
[ ] Plan
```

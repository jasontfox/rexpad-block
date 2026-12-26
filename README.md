# Rexpad block for Rex

A read-only Rex pane for live [Rexpad](https://github.com/almonk/rexpad) lists. The viewer updates as the writer saves. The upstream writer and its Kitty viewer can be used alongside this pane.

In v0.1.0, each group shows its progress as a fill behind the title with the percentage at the right. A gold ▶ on navy highlights active tasks, a dim ✓ marks completed tasks, and ○ marks pending tasks. Blank lines separate groups.

## Install on Linux

Use the [v0.1.0 GitHub release](https://github.com/jasontfox/rexpad-block/releases/tag/v0.1.0), Rex 1.1.0-preview.4 (Linux server build `7d21151e`, API 69), Python 3.10 or later and the upstream `rexpad` writer. Download **Source code (tar.gz)** from the release and extract it. Run the installation commands from the extracted directory. Run Rex, the writer and the management command under the same trusted account on the same host and local filesystem. Anyone who can see the pane can read the tasks.

The writer and Rex server must use the same canonical absolute `XDG_STATE_HOME`, or `$HOME/.local/state` when it is empty. Before enabling the plugin, prepare and verify the private directory from that account.

```sh
state_home=${XDG_STATE_HOME:-"$HOME/.local/state"}
state_dir="$state_home/rexpad"
if [ ! -e "$state_dir" ] && [ ! -L "$state_dir" ]; then
    mkdir -p -- "$state_home"
    mkdir -m 700 -- "$state_dir"
fi
test "$(realpath -e -- "$state_dir")" = "$state_dir" &&
    test "$(stat -c '%u %a' -- "$state_dir")" = "$(id -u) 700" &&
    test -d "$state_dir"
```

Proceed only if the checks succeed. Use a state root without symlinks, repeated separators, a trailing slash or dot components.

Set `config` to the active Rex Lua configuration file and `server` to the intended local Unix endpoint. On a clean installation, install the four Lua modules beside that configuration.

```sh
install -m 644 rexpad.lua rexpad_feed.lua rexpad_view.lua rexpad_nav.lua "$(dirname -- "$config")/"
```

Add the plugin registration to the configuration.

```lua
rex.plugin {name = "rexpad", module = "rexpad"}
```

Install the executable in a directory on your `PATH` (the example assumes `$HOME/.local/bin`), then check the configuration and reload the intended local server.

```sh
mkdir -p "$HOME/.local/bin"
install -m 755 rexpad-block "$HOME/.local/bin/rexpad-block"
rex -S "$server" --autostart=false config check "$config" &&
    rex -S "$server" --autostart=false config reload
```

## Open and close a viewer

Use the same list key with the writer and the viewer. Give each agent a distinct key and run its writer commands sequentially. Set `session` and `anchor` to the full `session:UUID` and `block:UUID` from the intended Rex session.

```sh
rexpad --list agent-alpha add "Review the migration"
rexpad-block show -S "$server" -s "$session" -b "$anchor" --list agent-alpha
rexpad-block hide -S "$server" -s "$session" -b "$anchor" --list agent-alpha
```

Show prints the viewer ID. It opens the viewer to the anchor's right without taking focus and reuses a surviving match. Hide is silent on success. Viewer ownership is scoped to the local host, session, anchor window, anchor, list and state root. Create standalone panes without an `anchor` option. Reserve that option for this command and keep the layout stable while it runs.

## Use the pane

| Input | Action |
| --- | --- |
| `j` / `k`, arrows or wheel | Scroll by visual lines |
| Space / `b`, Page Down / Page Up | Scroll by pages |
| `g` / `G`, Home / End | Jump to the beginning or end |
| `f` | Resume following the first active task |
| `/` or Ctrl-F | Open search |
| Backspace, Ctrl-U | Edit or clear the query |
| Up / Down or Ctrl-P / Ctrl-N during editing | Cycle through results |
| Enter | Finish editing and keep results, or exit a blank search |
| `n` / `N` after Enter | Select the next or previous result |
| Escape | Exit search and reveal the selection |
| `r` / `q` outside editing | Redraw or close the pane |

Manual scrolling pauses follow until you press `f` or the first active task changes. Search accepts pasted text and space-separated terms, with up to 16 terms in 256 UTF-8 bytes. All terms must appear within one task or one heading. Letters within a term match in order with gaps allowed. A term containing uppercase letters is case-sensitive. Scroll and search state reset on plugin reload or server restoration.

## Upgrade and rollback

For an existing installation from `f5336e4`, verify the installed modules match that revision and keep private backups of `rexpad_view.lua`, its permissions and any existing `rexpad-block` executable. Keep the existing plugin registration and use the same state root. From the v0.1.0 archive, stage `rexpad_view.lua` beside the installed module, give it the existing mode, then atomically rename it over that module. Install `rexpad-block` if it is missing. Apply the state directory checks above. If correcting a directory mode, record the old mode and verify the directory owner and path first.

Keep the Rex configuration unchanged. Check it and reload the same server using the commands above, then restart the Rexpad plugin. Use its existing registration name in the request. This example assumes the name is `rexpad`. On Rex API 69, a config reload alone can leave the previous viewer loaded after replacing only `rexpad_view.lua`.

```sh
rex -S "$server" --autostart=false api call server.plugin_restart '{"name":"rexpad"}'
```

The restart keeps existing panes in place and can clear their scroll and search state. In a disposable session, use a test list to verify show, active styling, progress, search, live updates and hide.

To return to `f5336e4`, hide test panes, restore the backed-up viewer and its mode, and restore the old command if it was replaced. Remove the command only if the upgrade installed it and it still matches the installed copy. Restore any directory mode changed during the upgrade. Check and reload the same server, then restart the plugin with the command above and look for the original ASCII markers on an existing viewer. Preserve the writer's lists throughout. See the [release scope and rollback safeguards](docs/graphics/rich-release.md).

## Troubleshooting

- **Module unavailable or show fails.** Check the intended Unix endpoint, Rex API version, plugin registration, module locations and configuration diagnostics.
- **List empty, waiting or unavailable.** Check the explicit list key, writer and server account, canonical state root and owner-only mode `0700`. When the pane shows Unavailable with old rows, restore access to a valid list and check that the warning clears.
- **Unexpected colors or glyphs.** Compare your client build with the tested builds below. Check that the server is loading the v0.1.0 viewer.

### Recover a pending creation

An interrupted or uncertain show can leave a `.pending-…` file in the private state directory. Use the exact path printed by the command. If the intended viewer appears and is the only match, a subsequent show will reuse it and clear the marker.

When no match exists, pause all viewer management commands for that state directory. If creation is uncertain, wait for the original CLI and server processes to exit, then verify that a new instance on the same host has finished restoration. Inspect the requested session and anchor window and confirm there is no viewer with the exact anchor, list and state root. For candidates use `rex block call -s "$session" -b "$viewer" info` with the same explicit server flags. Once these checks pass, remove only the reported marker under the directory lock.

```sh
flock -x "$state_dir" rm -- "$marker"
```

Then retry show. To uninstall completely, hide managed panes and close any standalone Rexpad panes, remove the plugin registration, check and reload the Rex configuration, then remove the installed viewer modules and `rexpad-block` executable. Keep the writer state directory and list files.

Run the isolated test suites with `python3 tests/smoke.py` and `python3 tests/viewer.py`.

## Verified clients and limitations

Readability, scrolling, follow, search, updates, recovery and reconnect were observed on macOS Rex 1.0.2 over Unix and iPhone Rex 1.0.4-preview.2506 over Tailscale, with the Linux server build above. Appearance variants, larger text, selection and copy, accessibility and measured app latency remain untested. Both the original and Rich viewers exceeded one second at p95 in sequential server capture. The release accepts that capture-only limitation. See the [verification results](docs/graphics/rich-results.md) and [release decision](docs/graphics/rich-release.md).

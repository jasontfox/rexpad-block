# Rexpad block for Rex

A read-only Rex pane for live [Rexpad](https://github.com/almonk/rexpad) lists. The viewer updates as the writer saves. The upstream writer and its Kitty viewer can be used alongside this pane.

## Install on Linux

Use Rex 1.1.0-preview.4 (API 69), Python 3.10 or later and the upstream `rexpad` writer. Run Rex, the writer and the management command under the same trusted account on the same host and local filesystem. Anyone who can see the pane can read the tasks.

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

Copy `rexpad.lua`, `rexpad_feed.lua`, `rexpad_view.lua` and `rexpad_nav.lua` beside the server's Rex Lua configuration. Add the plugin registration to that configuration.

```lua
rex.plugin {name = "rexpad", module = "rexpad"}
```

Install the executable somewhere on your path, then check the configuration and reload the intended local server. Set `config` and `server` to the actual configuration file and Unix endpoint.

```sh
mkdir -p "$HOME/.local/bin"
install -m 755 rexpad-block "$HOME/.local/bin/rexpad-block"
rex -S "$server" --autostart=false config check "$config"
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

## Recover a pending creation

An interrupted or uncertain show can leave a `.pending-…` file in the private state directory. Use the exact path printed by the command. If the intended viewer appears and is the only match, a subsequent show will reuse it and clear the marker.

When no match exists, pause all viewer management commands for that state directory. If creation is uncertain, wait for the original CLI and server processes to exit, then verify that a new instance on the same host has finished restoration. Inspect the requested session and anchor window and confirm there is no viewer with the exact anchor, list and state root. For candidates use `rex block call -s "$session" -b "$viewer" info` with the same explicit server flags. Once these checks pass, remove only the reported marker under the directory lock.

```sh
flock -x "$state_dir" rm -- "$marker"
```

Then retry show. For rollback, hide managed panes and close any standalone Rexpad panes, remove the plugin registration, check and reload the Rex configuration, then remove the installed viewer modules and `rexpad-block` executable. Keep the writer state directory and list files.

Run the isolated test suites with `python3 tests/smoke.py` and `python3 tests/viewer.py`.

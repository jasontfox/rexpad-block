# Which rendering interfaces can a Lua block reach?

## Problem statement

Block authors cannot tell whether server image support means a custom pane can submit pixels. An incorrect assumption could require a terminal process or display escape text to users.

## Goals and non-goals

On Linux x86-64 Rex preview.4 API 69, distinguish a callable Lua entry point, an internal implementation, an observed server result and an unverified client operation. The same binary serves as CLI, server and helper in [the controls](README.md). A positive result requires a specific call, its input and output shape, and an observable effect. A missing name only rules out that spelling and context.

## Proposed architecture

Use the isolated test harness and synthetic data. Compare config, create, draw, key and resize contexts. Enumerate reachable tables, metatables and candidate names safely. Show a styled marker, check targeted capture and record size before and after a resize attempt. Preserve unknowns if the server cannot drive a callback. Record arguments, results, errors and negative probes without retaining executable code from Rex.

On a temporary binary copy identify architecture, digest, module data and Go function names. Follow registration, frame dispatch, styles, widgets, serialization, compositing and image operations as far as supported by static evidence. Compare custom Lua, terminal and built-in viewer paths. For every unresolved transition give the last verified boundary, plausible missing interface and a targeted retest. Do not modify binaries or collect unrelated session data.

## Risks and mitigations

Use a private Unix socket, disposable HOME and state, no live session targets, and bounded CLI calls and polling. Read candidate attributes under protected calls. Never invoke arbitrary discovered functions. Only exercise known drawing methods and documented inputs. On timeout or helper failure record the failed stage, stop the private server with the harness termination fallback and remove the temporary tree before retrying. Scope the scan to one binary build. Keep selected name and call evidence only.

## Alternatives considered

Strings alone cannot prove reachability. Runtime enumeration alone misses internal primitives. Combine both with selective call-site inspection and the existing terminal control. Leave Kitty lifecycle, style sampling and client fidelity to their own increments. Finish when the versioned map covers each requested lead with a repeatable test or an explicit gap, a second run agrees on stable facts, and disposable state is removed.

Static analysis can map internal calls but cannot distinguish the config interpreter from the active callback environment reliably. A runtime-only survey misses unregistered methods. Attaching a debugger could resolve dynamic dispatch but changes callback timing and depends on local tracing permissions. Prefer static call edges plus paired runtime observations. For ambiguous dispatch run the synthetic marker through the private helper and report any remaining gap with a retest instead of guessing.

Use next and rawget on tables and raw table indexes first. Only allowlisted field reads on the private Rex-provided objects may invoke dynamic dispatch. Mark those separately. Protected calls catch errors only. Never probe application-created metatables or execute an enumerated value.

The only trusted objects are the original rex and rex.tui globals in an otherwise empty plugin and the self, event and frame arguments passed directly by Rex. Treat hidden metatables as opaque. The allowlist for dynamic reads is frame.width and frame.height used by the existing viewer. For exploratory names restrict inspection to raw entries and visible raw index tables. If static inspection cannot establish a safe getter, report dynamic reachability as unknown. No user modules are loaded by the probe.

Use standard getmetatable only. Traverse a returned table with next and rawget. Exclude debug.getmetatable and iteration that triggers metamethods.

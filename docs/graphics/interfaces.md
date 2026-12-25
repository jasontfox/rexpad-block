# Which rendering interfaces can a Lua block reach?

## Design

On Linux x86-64 Rex preview.4 API 69, distinguish a callable Lua entry point, an internal implementation, an observed server result and an unverified client operation. The same binary serves as CLI, server and helper in [the controls](README.md). A positive result requires a specific call, its input and output shape, and an observable effect. A missing name only rules out that spelling and context.

Use the isolated test harness and synthetic data. Compare config, create, draw, key and resize contexts. Enumerate reachable tables, metatables and candidate names safely. Show a styled marker, check targeted capture and record size before and after a resize attempt. Preserve unknowns if the server cannot drive a callback. Record arguments, results, errors and negative probes without retaining executable code from Rex.

On a temporary binary copy identify architecture, digest, module data and Go function names. Follow registration, frame dispatch, styles, widgets, serialization, compositing and image operations as far as supported by static evidence. Compare custom Lua, terminal and built-in viewer paths. For every unresolved transition give the last verified boundary, plausible missing interface and a targeted retest. Do not modify binaries or collect unrelated session data.

## Alternatives

Strings alone cannot prove reachability. Runtime enumeration alone misses internal primitives. Combine both with selective call-site inspection and the existing terminal control. Leave Kitty lifecycle, style sampling and client fidelity to their own increments. Finish when the versioned map covers each requested lead with a repeatable test or an explicit gap, a second run agrees on stable facts, and disposable state is removed.

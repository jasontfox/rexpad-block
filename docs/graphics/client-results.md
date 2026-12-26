# Desktop and iPhone evidence · in progress

[Design](clients.md) · [Execution plan](clients-plan.md) · [Client steps and trial template](client-checks.md) · [Prior gallery](gallery.md)

Base f5336e4. Rex server 1.1.0-preview.4, API 69. Connected builds are inventory only. A later coordinating-session snapshot showed just macOS 1.0.2. Do not infer app participation from connection listings.

## Trial register

The following grouped cases are **unknown** pending direct observation. Each applies to both desktop and iPhone. Actual participating build, transport, geometry, settings, first usable frame, timing and capture references remain unknown until supplied. Expand each observed combination using the [trial template](client-checks.md). Keep each missing combination open.

| Windows | Scenario | Expected evidence |
|---|---|---|
| Current, Restrained, Rich, Plain | First paint, light and dark, normal and larger type | Readable labels, markers and progress, no clipping or missing glyphs |
| Full windows and Split | Desktop resize, iPhone portrait and landscape | Correct reflow, stable selection and active row |
| Restrained and Plain | Active change, warning, recovery, scroll, follow, search and cycling | Visible status changes and legible selected matches |
| Restrained and Plain | Touch, keyboard, selection, copy and assistive technology | Usable navigation and meaningful text including status |
| Same pane on both clients | Switch, simultaneous use, reconnect | Consistent content, usable first frame and no stale state |
| Reference | Navigation and keymaps after registration and removal | No reported regression, confirm separately from synthetic server keys |
| Private restart and plugin reload | Client-visible recovery | Unknown without an attached app. Never restart the shared server for this trial. |

## Review and preflight log

- Design review required an explicit ASCII fallback, per-window selection and a consistent window count. Plain removes dim and custom colors. Review also added bounded reload observation, abort on disruption and rechecking navigation after rollback. Targeted design reviews passed.
- Plan review required a common schema for six timing runs and per-device outcomes, explicit file boundaries and instrumenting both redraw sites in temporary copies. Lab refresh markers count Lua calls, not process launches. The restart pattern lives in tests/viewer.py.
- Both installed and repository feed.bind reject a random state root. Use a unique mode 0600 fixture inside the verified canonical directory. An explicit Rex Lua query confirmed the home-directory fallback on this server. The folder is owner-controlled and resolves directly. The recovery manifest stays outside it.
- The shared config check passed with an existing Leaf warning about the absent 0.20.2 executable. The shell reports Leaf 0.22.1. Leave the separate installation untouched. Reject additional warnings.

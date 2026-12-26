# Combined Rich desktop and iPhone review

**Partially verified on December 26, 2026.** The user confirmed readability, interaction and live transitions on desktop and iPhone. Temporary registration was removed. See [live results and remaining checks](rich-results.md#live-review-on-december-26-2026). For a future run, schedule both devices and obtain authorization for that run.

## Targets and setup

1. Record the approved Rex socket, full coordinating session and block IDs, server build and API, and the exact config and module paths. Verify the full IDs against the selected socket and verify the default config path against the approved config. Set `$socket`, `$coordinating_session` and `$coordinating_block` to those verified targets. Resolve all targets afresh. The prior macOS 1.0.2 and iOS 1.0.4-preview.2506 builds are historical inventory. Record the actual client platform, build and transport when each reviewer joins.
2. Verify the canonical writer root using the scoped Rex Lua query and the same state-home lookup as `rexpad_feed.lua`. Confirm its `rexpad` directory resolves directly and is owner-controlled. Record initial config bytes, mode and diagnostics privately. Record existing viewer flavor availability and original session, window and block identities without capturing unrelated content. Check for collisions in the plugin line, module, session label and fixture path. Abort if the target, ownership or config is uncertain.
3. Use a private mode 0700 recovery directory and a unique mode 0600 synthetic fixture inside the verified writer directory. Keep the exact registration line, file hashes, paths, full disposable session and block IDs, and the in-flight operation in a private manifest. Use the same reviewed revision for setup and cleanup. Adapt and privately rehearse the approved live adapter before shared use. The historical `c5327bb:tests/client_review.py` Live adapter contains old targets and prototype rendering.
4. Register one uniquely named temporary plugin with separate Current and Rich flavors. Verify Current against `f5336e4:rexpad_view.lua` and Rich against `c4b91bd:rexpad_view.lua`. Use the same feed and navigation on both. Add only the exact owned line and uniquely named module files after verifying the config is still at the recorded revision. Check the config before reload. Allow ten seconds per reload and five seconds per server check. After registration, check the original identities and production flavor, exercise reference search and cycling on synthetic data, then observe for 30 seconds for disruption.
5. Open **Rexpad Rich Review** on both clients. Use **Current**, **Rich**, and **Split** with one pane of each flavor. Verify all four pane IDs and startup content. Use `rex -S "$socket" --autostart=false client ls -s "$review_session" --json` to confirm both devices list the full disposable session ID. Keep raw identifiers and host labels private. Ask each reviewer to confirm the displayed window and pane directly. Complete the run and cleanup within 30 minutes of registration, or sooner if requested or disruption occurs.

## Synthetic data and transitions

First compare both flavors on `feed("short", 0)` from `tests/graphics_fixtures.py`, using the same short fixture as the performance control. Append the six Planning headings specified below for a second comparison. Then use a single transition fixture shared by both flavors. Begin with a **Review** group at 25%, with `Read notes` done, `Check rendering` active and `Compare the narrow display with the full width checklist` pending. Add six **Planning** headings with pinned progress at 0%, 25%, 50%, 75%, 94% and 100%, and a **Pinned** group at 50% with rows `Review notes 04` through `Review notes 33`. Alternate done and pending status on even and odd IDs respectively. The repeated `notes` matches and lower active row exercise search, scroll and follow.

Once both reviewers are following with search closed, atomically replace the data with Review at 33%, the old active row completed and row 33 active with label `FINAL ACTIVE`. Await confirmation and capture the synthetic panes. With the run's explicit authorization for the warning check, atomically replace only the isolated synthetic viewer fixture with `{` for **Unavailable**, await confirmation, then atomically restore the initial snapshot and verify **Unavailable** clears and the original active row returns. Re-run transitions as needed with identical data and observer setup. Save server text, VT and HTML with the write ID and timestamp for diagnosis. With `$review_block` set to the verified ID of a synthetic pane, capture each format using the approved socket.

```sh
for format in text vt html; do
    rex -S "$socket" --autostart=false --timeout=5s block capture \
        -s "$review_session" -b "$review_block" --format="$format" --trim
done
```

For app latency, have both reviewers ready before each write. Record the atomic replacement completion time and the first usable changed frame on each device. Record the common time reference or clock offset and uncertainty, capture frame rate and frame timestamp. Report milliseconds when the write and display observations can be aligned. Otherwise retain the qualitative observation and mark timing unknown. Keep server observation times distinct from app observations.

## Device checklist

- Open Current and Rich on each device with the same snapshot. Check light and dark appearance, normal and larger type where offered, and full and narrow views. Record actual viewport or columns, then resize desktop and rotate iPhone portrait to landscape and back. Restore client settings afterward.
- In Rich, check legibility of the bold heading, completed checkmark and dim row, open pending marker, and highlighted active triangle and row. Check that unfilled heading cells use the default background and that fill starts at the left and spans the correct rounded number of cells. At 32 columns expect 0, 8, 16, 24, 30 and 32 filled cells. At 34 expect 0, 9, 17, 26, 32 and 34. At either width 94% covers the first digit and 100% includes the percent sign. Check clipped headings, wrapped continuations and the active row while resizing. Current uses ASCII status markers and a leading percentage with a five-cell ASCII bar where space permits.
- Scroll away, press `f` to follow, open search with `/` or Ctrl+F, type `notes`, press Enter, then use `n`, `N` and Escape. Check readable emphasis on Rich backgrounds, correct cycling and clearing, and stable viewport where geometry allows. Repeat with hardware keyboard, iPhone software keyboard and touch scrolling where available. Select a synthetic row and copy it into a blank local note. Check what available assistive technology announces for headings, task status and percentages. Record untested inputs and settings.
- Use the same pane simultaneously and observe the shared search and scroll position. Reconnect each device, check the first usable frame and capture any stale state or recovery. Inspect the active change, warning priority and restoration in both views. Ask both reviewers to verify reference navigation and keymaps after registration and removal.
- If contrast or glyphs fail, record the same state in Current and reproduce with the prior Restrained or Plain control using the same synthetic input. Exercise controls privately first. Any additional shared registration requires authorization and review of its cleanup. Seek a design decision before changing the approved appearance.

## Evidence record

Use one row per device, viewer, scenario and setting combination. Record wall-clock times in US Eastern time with EST or EDT. Use cropped synthetic screenshots or recordings and omit unrelated panes, account details, notifications and host labels. Mark missing evidence unknown with a reason.

| Device, OS and Rex build | Transport | Viewer, viewport and orientation | Appearance and text size | Scenario, write ID and expected result | Actual result and first usable frame | Timing reference, frame rate and latency | Capture reference | Pass, fail or unknown with reason |
|---|---|---|---|---|---|---|---|---|
| macOS Rex 1.0.2 | Unix | Rich and Split | Settings unrecorded | Readability, interaction, update and recovery | User confirmed | Unknown | Live results | Passed observed checks only |
| iPhone Rex 1.0.4-preview.2506 | Tailscale | Rich and Split, rotation | Settings unrecorded | Readability, touch, keyboard, update and recovery | User confirmed | Unknown | Live results | Passed observed checks only |

## Cleanup and verification

Abort on disruption. Stop writes, verify manifest ownership and restore the valid synthetic snapshot if the test is in warning state. Close the owned review panes by full IDs. Remove only the exact owned config line, preserving concurrent edits and file mode, check config and reload. Verify only the review flavors disappeared and the production flavor and initial diagnostics still match. Recheck synthetic reference navigation, original identities and any reported client keymap issue. Remove the verified owned session by full ID and delete the verified module files and fixture. Confirm absence and observe client behavior for 30 seconds after reload. Keep stress tests, system fault injection and server restarts private.

If ownership is uncertain or recovery cannot safely complete, retain the private recovery manifest and report the remaining state. After verified cleanup archive only reviewed synthetic evidence and remove the owned recovery files and directory. Keep delivery pending while any device gate, cleanup check or private performance gate remains open.

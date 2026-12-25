# Comparing image routes on API 69

See the [design](images.md), [plan](images-plan.md), [call map](static.md), [cell comparison](cells-results.md) and [Kitty protocol](https://sw.kovidgoyal.net/kitty/graphics-protocol/).

## Review record

- Design rounds 1 and 2 requested evidence for embedding, matched size and ownership. Added equal cell rectangles, explicit viewport and client conditions and peer survival checks.
- Rounds 3 and 4 requested a clear distinction between file reread and configuration reload. A file reread must preserve the block. Only configuration reload permits verified rebinding.

## Preliminary checks

A private block types query reported com.superlogical.viewer.file with an absolute path option. The API list exposed viewer.reload, toggle_hex, show_view and focus via the block CLI. The native pane also advertised terminal.write. Its method description explicitly describes typed input, so it provides no evidence of an output transport. Recheck using block inspect and api list against an isolated server.

Plan round 1 on babe0c2 requested a conditional native runtime trial and the exact config reload command. Added named discovery, per-property evidence, explicit unsupported handling and identity checks. Design round 5 cleared the distinction between reload types.

Plan round 2 requested an explicit verification threshold and reload criteria. Require live callable, documented payload signature and matching dispatch. Permit viewer rebinding on configuration reload only after all four identity checks.

Round 3 cleared reload handling and requested coverage of every documented native payload. Added an explicit order and pre-call record. No signature was verified in the API 69 trace.

Targeted round 4 cleared native payload ordering and the pre-invocation record.

## Reproduce the route tests

Run from the checkout as an unprivileged user with the [control prerequisites](README.md). Use the exact CLI digest recorded in [report.json](report.json) to compare this preview.4 run. Both runners own their temporary directories, processes and sockets. Never send the test escape string through task labels.

```sh
python3 tests/kitty_routes.py
python3 tests/image_routes.py
python3 tests/test_image_routes.py -v
python3 tests/test_graphics.py
python3 tests/test_interfaces.py
```

## Terminal control

[Kitty evidence](kitty.json) records the response codes and individual hashes. On this server the RGB query and RGB, RGBA, PNG and rendered checklist uploads all returned OK. The 360 × 502 render used 13 direct chunks. Each placement, including the crop, returned OK. Replacing under the same ID succeeded. A placement after deletion returned ENOENT for image 7 and placement 3. The terminal received a negative z placement, a text marker and 30 scroll lines. This checks protocol behavior only. Visual layering, scrolling, clipping, alpha and actual deletion need client checks.

Both terminals used the same IDs. All 100 alternating uploads and placements succeeded. The peer marker remained stable in 100 checks. Both panes shrank and expanded twice and retained their IDs across configuration reload. B accepted another upload and placement after A closed. Terminal settings were restored. Server RSS was 51,468 KiB before opening, 54,744 after updates and 57,108 one second after closing. The rise warrants a longer repeated-close test. A short RSS sample cannot establish a leak or prove resources were reclaimed. Fresh CLI connections exercised server persistence only.

## Lua output and fallback

The tiny RGB command passed to frame:print survived as literal command text between BEFORE and AFTER with replacement characters at the escape boundaries. The frame behaved as a text renderer. No verified payload-to-frame image binding was found in the tested raw tables or [direct calls](static.md). Treat dynamic dispatch as unresolved. Do not send Kitty strings through this method.

The terminal request used a 16 × 6 cell rectangle matching [the cell pages](cells-results.md). At the initial 8 × 16 cell size both target 128 × 96 pixels. A 32-column budget permits a styled percentage with a partial circle, a single hollow circle, or an ASCII percentage and marker alongside the same literal task. The hollow circle alone loses the numeric progress. Prefer a percentage with text for the next comparison. No native pixel or hybrid checklist qualifies from these tests. A real terminal viewer requires a separate terminal and process.

## Built-in viewer

[Viewer and Lua evidence](images.json) shows a separate com.superlogical.viewer.file pane for each PNG. The private viewer required a targeted r key to activate. Hex capture matched both entire fixture files. The first ready picture capture digest stayed unchanged for all 100 same-size writes, and the peer file stayed unchanged at all 100 checks. Same-size text captures cannot establish pixel freshness.

The size-change control is more informative. After replacing a 32 × 24 pattern with a 1040 × 430 checklist, the header still showed 32 × 24 immediately and one second later. Explicit viewer.reload changed the header to 1040 × 430. Restoring and rereading the original returned it to 32 × 24. Use explicit reload for this build and verify actual pixels on a client. No Lua embedding interface was established. A reference viewer kept its identity across reread, configuration reload and neighbor close, reopen and close. Terminal resize calls returned conflicts. The viewer's server RSS samples were 58,292, 55,988 and 66,376 KiB at baseline, after updates and after closing.

Five fresh render processes per width produced median times of 12.20 ms at 180 points (360 × 502 pixels) and 17.99 ms at 520 points (1040 × 430). These include launching the renderer. They exclude viewing, transport and client presentation.

## Retest boundaries

Repeat the probes after a new binding, server or client build. A second terminal run matched the recorded replies and hashes with different RSS and render duration. The second terminal RSS series was 52,108, 53,508 and 59,760 KiB. No conclusions about steady-state memory follow from these samples. Keep client placement, alpha, stale pixels, cross-pane contamination and reconnect open until observed on an attached app.

At 73c8468 the five route tests passed including both forced capture failures, cleanup and PNG integrity. The five graphics fixture and two interface tests also passed. Both reports parsed without private paths or raw escapes.

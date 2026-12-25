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

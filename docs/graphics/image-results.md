# Comparing image routes on API 69

See the [design](images.md), [plan](images-plan.md), [call map](static.md), [cell comparison](cells-results.md) and [Kitty protocol](https://sw.kovidgoyal.net/kitty/graphics-protocol/).

## Review record

- Design rounds 1 and 2 requested evidence for embedding, matched size and ownership. Added equal cell rectangles, explicit viewport and client conditions and peer survival checks.
- Rounds 3 and 4 requested a clear distinction between file reread and configuration reload. A file reread must preserve the block. Only configuration reload permits verified rebinding.

## Preliminary checks

A private block types query reported com.superlogical.viewer.file with an absolute path option. The API list exposed viewer.reload, toggle_hex, show_view and focus via the block CLI. The native pane also advertised terminal.write. Its method description explicitly describes typed input, so it provides no evidence of an output transport. Recheck using block inspect and api list against an isolated server.

# Static graphics interfaces in Rex preview.4

The Linux x86-64 executable is a little-endian, dynamically linked, stripped ELF64. Its Go build metadata identifies toolchain go1.27.4, command module path `go.superlogical.com/rex/cmd/rex`, and module `go.superlogical.com/rex v0.0.0-20261223223754-7d21151e83b8`. The copied file’s SHA-256 is `8c3fb008752d76eaac2a841d5f1154bab4f2d7f4b33bfd299ff605c5c21759a9`, equal to the CLI, server and helper digest in the [controls report](report.json).

## Reproduce

Run from the repository root with Go 1.27.4 and GNU objdump 2.44. The trace writes tab-separated names and exact direct call edges in their respective address orders. Each name has an entry and exclusive end. Each edge has a caller name, caller entry, call site, callee name and callee entry. The scan emitted 2,165 selected names and 14,297 edges. It filters for the [planned names](interfaces-plan.md) and five specific transport and terminal functions. Both endpoints come from Go function metadata. Branches, inlined operations, indirect calls and direct calls without an exact named entry are outside the trace.

```sh
gofmt -l tests/interfaces.go
go run tests/interfaces.go
(
  d=$(mktemp -d)
  trap 'unlink "$d/rex" 2>/dev/null || true; rmdir "$d"' EXIT
  cp "$(command -v rex)" "$d/rex"
  file "$d/rex"
  go version -m "$d/rex" | sed -n '1,3p'
  go tool nm "$d/rex"
  readelf -SW "$d/rex" | rg '\.text|\.gopclntab'
  sha256sum "$d/rex"
)
```

`go tool nm` reported `no symbol section` and `no symbols`. The ELF contains `.text` at `0x22693c0` and `.gopclntab` at `0x122c5c8`. The PC-line table requires the Go code base `0x2269400`. The initial scan used the ELF section base and shifted function names and ranges by 64 bytes. Exported ELF symbols `main`, `_cgo_topofstack` and `_cgoexp_c551f377836b_goDeviceAttributesTrampoline` independently agreed on the correction. The scanner checks agreement among shared Go and ELF dynamic function symbols on each run. If metadata parsing fails, record the diagnostic. On a temporary copy, `strings -t x "$d/rex"` gives file offsets usable as name leads only.

## Representative exact calls

Package names below omit the shared `go.superlogical.com/rex/` prefix. The table identifies code paths within this executable. Runtime observations are needed to establish arguments, results and reachable capabilities for a Lua block.

| Route | Caller and entry | Call site | Callee and entry |
| --- | --- | --- | --- |
| Block declaration | `internal/luablock.(*declarer).declare` `0x2ff4260` | `0x2ff4347` | `internal/luablock.parseBlockType` `0x2ff4be0` |
| Lua TUI registration | `internal/tui/luatui.library.Install` `0x2fd9be0` | `0x2fd9c20` | `internal/tui/luatui.stateOf` `0x2fda340` |
| Frame metatable | `internal/tui/luatui.stateOf` `0x2fda340` | `0x2fda540` | `internal/tui/luatui.(*state).newFrameMeta` `0x2fcf220` |
| Draw dispatch | `internal/luablock.(*terminalBlock).drawLua.func1` `0x3013660` | `0x30136b2` | `internal/luablock.(*terminalBlock).callDraw` `0x300b120` |
| Text on the frame | `internal/tui/luatui.(*region).print` `0x2fd1080` | `0x2fd10f7` | `internal/tui/screen.Row.Print` `0x2be7320` |
| Style construction | `internal/tui/luatui.(*state).styleFunc.func1` `0x2fdfc80` | `0x2fe0149` | `internal/tui/luatui.(*state).newStyle` `0x2fdad20` |
| Field setup | `internal/tui/luatui.stateOf` `0x2fda340` | `0x2fda5c0` | `internal/tui/luatui.(*state).newFieldMeta` `0x2fce440` |
| Text view construction | `internal/tui/luatui.(*state).textViewFunc.func1` `0x2fdf420` | `0x2fdf76a` | `internal/tui/textview.New` `0x2e12080` |
| Helper style encoding | `internal/tui/screen.(*Screen).appendRow` `0x2be9040` | `0x2be9695` | `internal/tui/ansi.AppendStyle` `0x2bce160` |
| Helper terminal bytes | `internal/tui/screen.(*Screen).Draw` `0x2be7ee0` | `0x2be7f60` | `sdk/block/tui.(*Terminal).Write` `0x28b04a0` |
| Helper stream output | `sdk/blockplugin.(*terminalStream).pumpOutput` `0x2fc9660` | `0x2fc96ab` | `sdk/block/tui.(*Driver).AppendRead` `0x28ae8e0` |
| Host terminal output | `blocks/terminal/tuihost.(*Block).pumpOutput` `0x2d8f640` | `0x2d8f6ad` | `blocks/terminal/internal/term.(*Program).Write` `0x2ca5720` |
| Terminal server state | `blocks/terminal/internal/mux.(*Terminal).writeOutputLocked` `0x2cbccc0` | `0x2cbcdf9` | `blocks/terminal/internal/term.(*Terminal).VTWriteUntil` `0x2ca0d60` |
| Server formatting | `blocks/terminal/internal/screen.(*Core).Format.func1` `0x2cd8e20` | `0x2cd9040` | `go.mitchellh.com/libghostty.(*Formatter).Format` `0x2ba82a0` |
| Terminal Kitty parsing | `blocks/terminal/internal/mux.(*Terminal).finishHoldLocked` `0x2cbd580` | `0x2cbd640` | `blocks/terminal/internal/kittyapc.Inspect` `0x2cab040` |
| Viewer image decode | `blocks/viewer/internal/picture.(*imageLoader).load` `0x2e0c7e0` | `0x2e0d0ed` | `blocks/viewer/internal/picture.(*imageLoader).decode` `0x2e0d6a0` |
| Viewer image construction | `blocks/viewer/internal/picture.(*imageLoader).decode.func1` `0x2e11700` | `0x2e1176e` | `internal/tui/screen.NewImage` `0x2be5520` |
| Viewer image placement | `blocks/viewer/internal/picture.(*imageContent).Draw` `0x2e0db00` | `0x2e0ddd6` | `internal/tui/screen.(*Frame).ImageClipped` `0x2be63e0` |
| Screen image composition | `internal/tui/screen.(*Screen).render` `0x2be8400` | `0x2be8825` | `internal/tui/screen.(*Screen).appendImages` `0x2be5d80` |
| Screen image encoding | `internal/tui/screen.(*Screen).appendImages` `0x2be5d80` | `0x2be6120` | `internal/tui/ansi.AppendImage` `0x2bcf740` |

## Remaining boundaries

- `callDraw` contains an indirect call at `0x300b266`. The target and the specific callback branch remain open in this trace. The private styled marker probe checks the active Lua draw and key contexts.
- No exact direct edge from the selected `luatui` functions reaches a named image or Kitty function. The last verified Lua rendering edge shown here is the text path. An indirect or differently named binding remains possible. Use the raw interface inventories to assess the tested spellings and repeat after any documented image API appears.
- The helper and host output pumps have separate edges to terminal primitives. The transfer from the helper stream to the matching host stream and the final app compositor remain unverified by these edges. A paired helper and server stream capture of a synthetic marker can establish the handoff. Client placement needs an attached build and a known pixel fixture.
- The file viewer directly constructs and places a Go image. Test the built-in viewer with a synthetic PNG and inspect server and client results independently. The upstream terminal viewer in the controls exercises a separate producer.

## Check the first call independently of the scanner

The lowest-address emitted edge is `sdk/apitypes.StreamFrame.ResponseError` at entry `0x258ff60`, call site `0x258ff8f`, to `runtime.mallocgcSmallScanNoHeaderSC6` at entry `0x2290340`. The independent tester ran the command below on a fresh copy. It exited 0, printed the recorded SHA-256 above and disassembled a direct `call` to `0x2290340`. GNU objdump labels the numeric destination relative to the nearest exported symbol, `_start@@Base+0x26f80`. The Go table supplies the function name. The exit trap removed the copy and its directory.

```sh
(
  set -e
  d=$(mktemp -d)
  trap 'unlink "$d/rex" 2>/dev/null || true; rmdir "$d"' EXIT
  cp "$(command -v rex)" "$d/rex"
  sha256sum "$d/rex"
  objdump -d --start-address=0x258ff8f --stop-address=0x258ff94 "$d/rex"
)
```

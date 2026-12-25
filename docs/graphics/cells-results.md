# Cell capabilities on Rex preview.4

See the [design](cells.md) and [test plan](cells-plan.md). The reference clientless server, writer and binary hashes are in [the controls](report.json).

## Review history

| Goldfish review | Finding and disposition |
| --- | --- |
| Design 1, 98646e6 | Broad categories hid missing trials. Enumerated the symbols, alignment, wrapping, finite motion, selection and theme checks. |
| Design 2 | Added resource bounds, request-to-capture metrics, sample count and an idle interval. |
| Design 3, 944c309 | General page timing could mix unrelated work. Assigned one matched page per raster and required effective resolution, aspect, loss and portability evidence. |
| Design 4 | Added a common reconstruction error, explicit sampling regions and the typography allocation. |
| Design 5 | Removed optional palette behavior. Separated typography from raster pages and fixed the foreground and background mapping. |
| Design 6, 6f25eab | No major issues. Named the braille page, per-half quantization and exact palette entries. |
| Plan 1, de9f61a | Specified exact rows and actions, combined bold and RGB, opacity control, conditional private theme change and separate call acceptance from VT effects. Click is synthetic. Only wheel follows the viewer event schema. |
| Plan 2, 9ec4a9b | Required sample-position checks for S13 combined bold and RGB, S17 opacity versus S05 and S01 default. Removed the ambiguous phase label. |
| Plan 3 | Both targeted reviews cleared the style assertions. |

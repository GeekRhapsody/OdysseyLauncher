# The jewel cases' launch clips: scrolling and memory

Measured on 1 December 2026 on the development machine, windowed at 1280×800, with nothing else running.

- Builds are ExportRelease, Mobile/D3D12, with the shader baker on. **Before** is `e89b3e7` (the Saturn jewel case's first
  launch clip, built with `BoxBuilder` boxes: 1,452 triangles; the other jewel cases closed boxes, `psx_jewel_case` 222
  triangles with no `label` slot), `artifacts/export-saturn-after2/`, whose themes hold exactly that commit's models.
  **After** is every jewel case built by `JewelCaseBuilder` (960 to 1,006 triangles each, a `label` slot each),
  `artifacts/export-jewel/`.
- The design is in [ARCHITECTURE.md](../ARCHITECTURE.md) (A7, "The jewel cases", and the decisions log, 2026-12-01). The
  Saturn case's first measurements are in [saturn-jewel-case.md](saturn-jewel-case.md).
- The clip, zoomed, on two made-up games (`tools/made-up-games`), the PlayStation's and the PAL Dreamcast's:
  [jewel-cases/clip.jpg](jewel-cases/clip.jpg).
- The scroll benches' JSON is in [jewel-cases/](jewel-cases/) (`scroll-saturn-before`, `scroll-saturn-after`,
  `scroll-psx-before`, `scroll-psx-after`).

## Scrolling

`tools/bench-export.ps1`, one warm-up and 5 benched runs each, on `artifacts\saturnjp-bench`: 2,000 Saturn (JP) games,
each with the owner's art (the 12 games' covers, backs, spines and disc scans, hardlinked in turn), all baked. The Saturn
runs show its games in `saturn_jewel_case`; the PlayStation runs in `psx_jewel_case`, through the library's own
`systems.toml` (`[systems.saturnjp] game_model = "psx_jewel_case"`), so both templates scroll the same games and art.

```powershell
.\tools\bench-export.ps1 -SkipExport -Executable artifacts/export-<build>/windows/OdysseyLauncher.exe -Label jewel-<template>-<before|after> -AppArgs "--user-dir=$PWD\artifacts\saturnjp-bench", '--bench-scenario=scroll', '--bench-system=saturnjp'
```

| Median of 5 | Saturn case, before | after | PlayStation case, before | after |
|---|---|---|---|---|
| Scroll frames: mean / p99 / max (ms) | 16.67 / 17.11 / 17.5 | 16.67 / 17.07 / 17.4 | 16.67 / 17.07 / 17.5 | 16.67 / 17.11 / 17.4 |
| Hitches | 0 (all runs) | 0 (all runs) | 0 (all runs) | 0 (all runs) |
| Textured | 100% | 100% | 100% | 100% |
| GPU time a frame | 0.36 ms | 0.32 ms | 0.20 ms | 0.33 ms |
| Render CPU a frame | 0.25 ms | 0.23 ms | 0.22 ms | 0.23 ms |
| Uploads in the scroll | 7,859 | 7,860 | 5,880 | 7,857 |
| Frames that hit the 4 MB upload budget | 52 | 53 | 33 | 50 |
| Decodes (mean) | 8,000 (19.6 ms) | 8,000 (19.5 ms) | 6,000 (20.2 ms) | 8,000 (19.3 ms) |
| Main-thread allocation in the scroll | 96 B | 96 B | 96 B | 96 B |
| GCs during the scroll (gen 0/1/2) | 1 or 2 gen 0, a gen 2 in two runs | none in four runs, 1/1/1 in one | none | 1 or 2 gen 0, a gen 2 in four runs |
| Working set | 393 MB | 404 MB | 384 MB | 397 MB |
| Video memory (Godot's) | 346.8 MB | 350.6 MB | 345.5 MB | 350.0 MB |
| Texture memory (Godot's) | 299.0 MB | 300.6 MB | 298.5 MB | 300.2 MB |
| Our start-up | 368 ms (355–370) | 371 ms (344–411) | 370 ms (348–371) | 376 ms (351–385) |

- **No hitches, frame times unchanged** in either template. Every visible case was textured throughout.
- **The Saturn case is cheaper to draw: GPU 0.36 → 0.32 ms a frame**, at 1,006 triangles instead of 1,452 (plain
  chamfered boxes with square corners instead of `BoxBuilder`'s rounded ones, a simpler hub, 40-sided discs).
- **The PlayStation case: GPU 0.20 → 0.33 ms a frame**, 990 triangles instead of 222 (the tray, hub and disc drawn
  inside every closed case), and its disc's art is a third more uploads and decodes (a 256² layer a game on top of the
  512² cover and the two 256² faces), which the upload budget spreads over more frames, as it did for the Saturn case.
  Systems without disc scans stream nothing more. The collections, as with the Saturn case, come from the decode
  workers reading a third more images: the main thread still allocated 96 B.
- **Memory: about +11 to 13 MB of working set and +4 MB of video memory in both**, the Saturn runs included, whose case
  is cheaper: every system's game templates load at boot, so the four more models with clips (each with its node tree
  kept, A7) and their textures (a 64² palette and the 256² blank disc each, and the PAL Dreamcast's 256 × 1024 band
  texture) are in memory whatever is shown. Texture memory +1.6 MB.
- **Start-up: no difference beyond the runs' spread** (medians 368 → 371 and 370 → 376 ms).

# The Famicom Disk System case and see-through materials: scrolling and memory

Measured on 12 December 2026 on the development machine, windowed at 1280×800 (60 Hz), Mobile/D3D12, one set after
another with no builds or captures running beside them (whatever else the machine had open stayed open).

- Builds are ExportRelease with the shader baker on. **Before** is `c2eafd5`'s (`artifacts/export-fds-before/`): the item
  shader as one file, no clear pass, the Famicom Disk System's games in `generic_box_top_spine`. **After** is this
  change's (`artifacts/export-fds-after/`): `item.gdshaderinc` shared by the opaque `item.gdshader` and the blended
  `item_clear.gdshader`, the clear pass a template's material's next pass only when the template has a see-through
  material, and memory-card's `fds_case` (128 triangles, five materials, two textures: a 1024 × 256 RGBA atlas and a
  252 × 178 index card).
- The library is `artifacts\synthetic-fds` (`tools/synthetic-library --games=2000 --others=20 --slots=back,spine`):
  2,000 PlayStation 2 games, each with a cover, a back and a spine (as the owner's Famicom Disk System games have from
  ScreenScraper), and 20 other systems. No Famicom Disk System games: the benches draw PlayStation 2's 2,000 games with
  the template under test, set by `[systems.ps2] game_model` in the library's `systems.toml`.
- `tools/bench-export.ps1`, one warm-up and 5 benched runs each, the scroll scenario (the system's first row to its last
  in 60 s):

```powershell
.\tools\bench-export.ps1 -SkipExport -Executable artifacts/export-fds-<build>/windows/OdysseyLauncher.exe -Label fds-<set> -AppArgs "--user-dir=$PWD\artifacts\synthetic-fds", '--bench-scenario=scroll', '--bench-system=ps2'
```

- The JSON is in [fds-case/](fds-case/): `scroll-before` and `scroll-after` (PlayStation 2's own `ps2_clamshell`),
  `template-old` and `template-new` (the after build, PlayStation 2's games in `generic_box_top_spine` and in `fds_case`),
  and `template-new-rerun` (the last set again).
- The design is in [ARCHITECTURE.md](../ARCHITECTURE.md) (A7, "See-through materials" and "The Famicom Disk System
  case", and the decisions log, 2026-12-12).

## Does anything else change?

The same 2,000 games in PlayStation 2's own case (no see-through material), before and after the change.

| Median of 5 | Before | After |
|---|---|---|
| Scroll frames: mean / p99 / max (ms) | 16.67 / 17.00 / 17.4 | 16.67 / 16.99 / 17.2 |
| Hitches, frames over 2× | 0, 0 (all runs) | 0, 0 (all runs) |
| Textured | 100% | 100% |
| GPU time a frame | 0.235 ms | 0.235 ms |
| Render CPU a frame | 0.238 ms | 0.227 ms |
| Main-thread allocation in the scroll | 96 B | 96 B |
| GCs during the scroll (gen 0/1/2) | none | none |
| Our start-up | 391.6 ms (381–437) | 391.5 ms (362–404) |
| The warm-up, after `interactive` | 167.3 ms (163–169) | 159.5 ms (154–164) |
| Working set | 369.7 MiB | 373.4 MiB |
| Video memory (Godot's) | 335.5 MiB | 338.9 MiB |
| Texture memory (Godot's) | 286.8 MiB | 288.5 MiB |

- **Frames, GPU and CPU time, allocation and start-up are unchanged.** The opaque shader's one more integer test per
  vertex doesn't show, and no other template is drawn twice.
- **The warm-up didn't lengthen**: it draws every template once, `fds_case`'s clear pass included, so that pipeline is
  compiled there, after `interactive`.
- **Texture memory +1.7 MiB**: `fds_case`'s two textures (the atlas 1.33 MiB with its mips, the index card 0.23 MiB).
  The theme loads every template it gives a system, whether or not the system has games, so every library pays it.
- **Video memory +3.4 MiB**: the textures, and 1.7 MiB more that isn't textures. The two sets below (the same build, with
  and without `fds_case` drawing) have the same video memory, so it isn't the case's drawing: see "The rest of the video
  memory", below.

## What the case costs

The after build, PlayStation 2's 2,000 games drawn in Famicom Disk System's old template (`generic_box_top_spine`, an
opaque box shaped by each game's art) and in `fds_case`.

| Median of 5 | `generic_box_top_spine` | `fds_case` |
|---|---|---|
| Scroll frames: mean / p99 / max (ms) | 16.67 / 17.00 / 17.2 | 16.67 / 16.98 / 17.4 |
| Hitches, frames over 2× | 0, 0 (all runs) | 1 in run 2 (33.1 ms), 0 over 2× |
| Textured | 100% | 100% |
| GPU time a frame | 0.211 ms | 0.303 ms |
| Render CPU a frame | 0.218 ms | 0.229 ms |
| Main-thread allocation in the scroll | 96 B | 96 B |
| GCs during the scroll (gen 0/1/2) | 2/1/1 in every run | 2/1/1 in three runs, 2/2/1 in one, none in one |
| Our start-up | 386.3 ms (383–398) | 377.5 ms (366–456) |
| Working set | 371.2 MiB | 370.8 MiB |
| Video memory (Godot's) | 338.1 MiB | 338.1 MiB |
| Texture memory (Godot's) | 288.1 MiB | 288.1 MiB |

- **GPU: 0.21 → 0.30 ms a frame** with about 25 cases on screen: the clear pass blending each case's box and case over
  what's behind them, and the case's insides (the disk card, its sleeve and the paper's edges) drawn behind the art.
  The frame still has 16 ms to spare; on the Steam Deck's GPU it would be several times this, and still under a
  millisecond.
- **Render CPU +0.01 ms**: the second draw call.
- **Memory is the same**: both templates are loaded in both sets (the theme's), and the case's drawing adds nothing.
- **The one hitch** was a single frame of 33.1 ms, 11 s into run 2, a run whose engine start-up was 80 ms slower than the
  others' and whose image decodes were slower too (13.1 ms against 12.3–12.8).
  Run again, the set had no hitch in any of its 5 runs (`template-new-rerun`: scroll frames 16.67 / 16.99 / 17.2 ms,
  GPU 0.303 ms, every visible case textured, the main thread's 96 B), so it was the machine, not the case.
- The collections during the scroll come with the `game_model` setting, not the case: both sets have them, and the
  runs of PlayStation 2's own case had none. The main thread allocated 96 B in every run.

## The rest of the video memory

The app's memory log (`--memory-log`), each build for 20 s on the same library's systems grid, then quitting
(`OdysseyLauncher.exe --resolution 1280x800 --quit-after 1200 -- --user-dir=... --memory-log=...`; the CSVs are in
[fds-case/](fds-case/)). **After, plastic opaque** is the after build with `fds_case.glb`'s `alphaMode` taken out of the
export's copy for the run, so its plastic is drawn opaque and no clear pass is made: the same mesh and textures.

| After 20 s (MB) | Before | After, plastic opaque | After |
|---|---|---|---|
| Video memory (Godot's) | 335.0 | 336.9 | 339.2 |
| Texture memory | 286.7 | 288.4 | 288.4 |
| Buffer memory | 10.0 | 10.0 | 10.9 |

- **The case costs 1.9 MB**, nearly all its two textures (1.7 MB).
- **The clear pass costs 2.3 MB**, 0.9 MB of it buffers: Godot's own, for its transparent pass and the second
  pipeline, made when the pass first draws, which is the warm-up's draw of `fds_case` in every library. Nothing in it
  grows with the games shown: the scroll sets above, with no case drawing and with 2,000, have the same video memory.
- **In all, +4.2 MB (1.3%)**, on video memory of 335 MB.

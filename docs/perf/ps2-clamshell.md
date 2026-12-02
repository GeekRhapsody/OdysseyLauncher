# The PlayStation 2 cases' launch clip: scrolling and memory

Measured on 1 December 2026 on the development machine, windowed at 1280×800, with nothing else running.

- Builds are ExportRelease, Mobile/D3D12, with the shader baker on: one executable, the jewel cases' export
  (`artifacts/export-jewel/`, whose code is `f30099d`'s: that commit changed only models, tests, tools and docs after
  it; its version reads `1.3.0+e89b3e7`), run with three `themes` folders. **Before** is `f30099d`'s themes
  (`ps2_clamshell` one closed solid: 564 triangles, four materials, no texture), `artifacts/export-ps2-before/`.
  **After** is this change's (`ps2_clamshell` a lid, a tray and a disc: 1,635 triangles, five materials, a `label` slot,
  two textures, its lid the first part), `artifacts/export-ps2-lidfirst/`. **After, base first** is the same model with
  its parts in the jewel cases' order (the base, then the disc, then the lid), `artifacts/export-ps2-after/`, which led
  to the order the case ships with. The folders differ in `ps2_clamshell.glb`, `ps2_clamshell_blue.glb` and
  `memory-card/theme.toml` alone.
- **This session's machine drove no display:** `nvidia-smi` gave the RTX 3060 `display_active: Disabled`, idling at its
  lowest clocks between frames. Every frame of every run took 17.68 ms (the jewel cases' runs had 16.67 on the same
  machine), and the GPU's times are about nine times the jewel cases' runs. The builds ran one after the other in the
  same conditions, so they compare with each other, not with the earlier docs' numbers.
- The design is in [ARCHITECTURE.md](../ARCHITECTURE.md) (A7, "The PlayStation 2 clamshells open", and the decisions
  log, 2026-12-01); how the case is built, in [tools/console-models/README.md](../../tools/console-models/README.md).
- The clip, zoomed, on two made-up games (`tools/made-up-games`): Nightcrane in the black case with its disc scan, then
  Vesperline in the blue case without one: [ps2-clamshell/clip.jpg](ps2-clamshell/clip.jpg).
- The scroll benches' JSON is in [ps2-clamshell/](ps2-clamshell/) (`scroll-before`, `scroll-after`,
  `scroll-after-base-first`; `made-up-before`, `made-up-after`).

## Scrolling the owner's art

`tools/bench-export.ps1`, one warm-up and 5 benched runs each, on `artifacts\ps2-bench-owner`: 2,000 PlayStation 2
games, each with one of 12 European games' cover, back, spine and disc scan from the owner's library (covers about
640 × 905, discs 588² to 1,280²), hardlinked in turn.

```powershell
.\tools\bench-export.ps1 -SkipExport -Executable artifacts/export-ps2-<build>/windows/OdysseyLauncher.exe -Label ps2-owner-<build> -AppArgs "--user-dir=$PWD\artifacts\ps2-bench-owner", '--bench-scenario=scroll', '--bench-system=ps2'
```

| Median of 5 | Before | After | After, base first |
|---|---|---|---|
| Scroll frames: mean / p99 / max (ms) | 17.68 / 18.08 / 19.2 | 17.68 / 18.07 / 19.4 | 17.68 / 18.08 / 19.1 |
| Hitches | 0 (all runs) | 0 (all runs) | 0 (all runs) |
| Textured | 100% | 100% | 100% |
| GPU time a frame | 1.77 ms | 1.99 ms | 2.94 ms |
| Render CPU a frame | 0.19 ms | 0.21 ms | 0.22 ms |
| Uploads in the scroll | 5,895 | 7,860 | 7,860 |
| Frames that hit the 4 MB upload budget | 141 | 92 | 98 |
| Decodes (mean) | 6,000 (14.3 ms) | 8,000 (16.8 ms) | 8,000 (16.8 ms) |
| Main-thread allocation in the scroll | 96 B | 96 B | 96 B |
| GCs during the scroll (gen 0/1/2) | none | 1/1/1 in one run | 1/1/1 in one run |
| Working set | 372 MB | 386 MB | 385 MB |
| Video memory (Godot's) | 336.3 MB | 337.3 MB | 337.5 MB |
| Texture memory (Godot's) | 286.6 MB | 287.0 MB | 287.0 MB |
| Our start-up | 394 ms (384–422) | 395 ms (388–400) | 398 ms (376–415) |

- **No hitches, frame times unchanged, every visible case textured throughout.**
- **The disc's art is a third more uploads and decodes** (a 256² layer a game on top of the 512² cover and the two 256²
  faces), which the upload cap spreads over more frames, as with the jewel cases. The grid's `label` layers already
  existed, so texture memory is +0.4 MB (the case's palette and blank disc) and video memory +1 MB.
- **GPU: 1.77 → 1.99 ms a frame (+12%), the lid drawn first.** With the base first it was 2.94 (+66%, as the
  PlayStation jewel case's 0.20 → 0.33 ms, +65%, which draws its base first too): the grid draws a model's parts in its
  file's order, so the tray's floor, its fittings and the disc's face, all facing the viewer behind the closed lid, were
  shaded and then drawn over. Drawn first, the lid hides them from the depth test. The jewel cases would gain the same.
- **Working set +14 MB**, and one run of five had a collection during the scroll: the case's node tree is kept for the
  launch clip (A7), and the decode workers read a third more images. The main thread still allocated 96 B.
- **Start-up: no difference beyond the runs' spread.**

## Scrolling art twice ScreenScraper's size

The same benches on `artifacts\ps2-bench`: 2,000 games, each with one of the 18 made-up PS2 games' art
(`tools/made-up-games`), which is drawn at twice ScreenScraper's sizes: 972 × 1360 covers, 1,200² disc PNGs. Before
against after with the base first (the order changes the GPU, not the texturing).

| Median of 5 | Before | After, base first |
|---|---|---|
| Scroll frames: mean / p99 / max (ms) | 17.68 / 18.39 / 20.3 | 17.68 / 18.06 / 19.2 |
| Hitches | 0 (all runs) | 0 (all runs) |
| Textured: mean (lowest) | 99.9% (80.0%) | 25.9% (11.7%) |
| Uploads in the scroll | 5,909 | 5,501 |
| Decodes (mean) | 6,000 (28.1 ms) | 5,588 (32.7 ms) |

- **With art this big, the decode workers can't keep up with a fourth image a game.** The bench scrolls 2,000 games in
  60 s, about 33 a second; this CPU has three decode workers (a quarter of its 12 threads), and before the change they
  already spent about 94% of their time on the covers, backs and spines (6,000 × 28.1 ms). With the disc scans they fell
  behind: on average a quarter of the visible slots were textured (covers first), and 2,412 images were never decoded,
  their rows scrolled past. Frame times were unaffected.
- The owner's own scans (above) are half the size and kept up. The disc's art is streamed for every case in the grid,
  as the jewel cases' is, though it shows only when a case opens.

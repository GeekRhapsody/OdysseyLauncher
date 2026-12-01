# The Saturn jewel case's launch clip: video memory and scrolling

Measured on 1 December 2026 on the development machine, windowed at 1280×800, with nothing else running.

- Builds are ExportRelease, Mobile/D3D12, with the shader baker on. **Before** is `0fff9a1` (Version 1.3.0: the case as one
  box, no `label` slot), exported to `artifacts/export-saturn-before/`. **First** is the first animated case (two boxes and
  a disc, 826 triangles), `artifacts/export-saturn-after/`. **Rebuilt** is the case as shipped, built as a real one (the
  base's tray with its ribbed strip, deck, well and hub; the lid's booklet, tabs and hinge arms; the disc: 1,452
  triangles), `artifacts/export-saturn-after2/`.
- The design is in [ARCHITECTURE.md](../ARCHITECTURE.md) (A7, "The Saturn jewel case", and the decisions log, 2026-12-01).
- The clip, on the owner's Zero Divide art, then a game with no disc scan: [saturn-jewel-case/clip.jpg](saturn-jewel-case/clip.jpg).
- The scroll benches' JSON is in [saturn-jewel-case/](saturn-jewel-case/) (`scroll-before`, `scroll-after` for the first case, `scroll-rebuilt`).

## Video memory

`tools/gpu-memory-run.ps1` on each export, 60 s: the Saturn card's games (the owner's 12 Japanese games with their covers,
backs, spines and disc scans) for about 12 s, a zoom (R3) and back, then a launch of the fake emulator (20 s) and the
return. Per-phase medians from `tools/gpu-memory-summary.py`, in MB; before and the first case each ran three times in the
default setup (every system enabled), and once more each with the 18 arcade-cabinet systems disabled; the rebuilt case ran
twice in the default setup.

| Phase | Godot textures, before → after | Windows dedicated, before → after | Windows committed, before → after |
|---|---|---|---|
| Browsing (3 runs each) | 284.8–284.9 → 285.1–285.2 | 378.4 → 378.5 | 469.8–469.9 → 485.9 |
| Running | 107.9–108.1 → 108.2–108.3 | 207.0 → 207.0 | 330.4 → 330.5 |
| Returned | 284.9–285.1 → 285.2–285.3 | 378.5 → 378.5 | 501.9 → 502.0 |
| Browsing, arcade systems disabled | 285.0 → 285.2 | 378.4 → 378.5 | 469.9 → 485.9 |
| Browsing, the rebuilt case (2 runs) | 284.8–284.9 → 285.1–285.2 | 378.4 → 378.5 | 469.8–469.9 → 469.9 and 485.9 |

- **Texture memory: +0.2 to +0.3 MB**, the case's own two textures (a 64² palette and a 256² blank disc, with mips). No
  layers were added: the grid already has a `label` channel (the slot layout is the same before and after, `cover`,
  `back`, `spine`, `label`, `screenshot`), in both setups. Disabling the arcade systems didn't remove it, so the earlier
  estimate of about 8 MB more where no arcade system is enabled was wrong.
- **Dedicated video memory: +0.1 MB.**
- **Committed: +16 MB while browsing in 5 of the 6 runs with a disc, none in one; the same after a launch.** The before
  build reaches the same 501.9 MB once it has returned from a game, so it's memory the app takes anyway after the first
  launch, often taken sooner. A run with a disc that didn't take it shows it depends on timing: most likely Godot's upload
  buffer growing, as the disc art is uploaded with the rest while browsing (not confirmed).
- **The rebuilt case's extra geometry costs no memory to speak of:** its textures are the same two.

## Scrolling

`tools/bench-export.ps1`, one warm-up and 5 benched runs each, on `artifacts\saturnjp-bench`: 2,000 Saturn (JP) games,
each with the owner's art (the 12 games' covers, backs, spines and disc scans, hardlinked in turn), all baked.

```powershell
.\tools\bench-export.ps1 -SkipExport -Executable artifacts/export-saturn-<build>/windows/OdysseyLauncher.exe -Label saturn-scroll-<build> -AppArgs "--user-dir=$PWD\artifacts\saturnjp-bench", '--bench-scenario=scroll', '--bench-system=saturnjp'
```

| Median of 5 | Before | First | Rebuilt |
|---|---|---|---|
| Scroll frames: mean / p99 / max (ms) | 16.67 / 17.09 / 17.5 | 16.67 / 17.12 / 17.5 | 16.67 / 17.10 / 17.5 |
| Hitches | 0 (all runs) | 0 (all runs) | 0 (all runs) |
| Textured | 100% | 100% | 100% |
| GPU time a frame | 0.20 ms | 0.29 ms | 0.36 ms |
| Uploads in the scroll | 5,880 | 7,860 | 7,860 |
| Frames that hit the 4 MB upload budget | 32 (29–37) | 56 (54–63) | 58 (48–61) |
| Decode time | 20.1 ms | 19.3 ms | 19.3 ms |
| Main-thread allocation | 96 B | 96 B | 96 B |
| GCs during the scroll (gen 0/1/2) | 0/0/0 in every run | 0/0/0 in three runs; 1/1/0 and 2/1/1 in two | 1 or 2 gen 0 in every run, with a gen 2 in two |
| Working set | 366 MB | 375 MB | 375 MB |
| Our start-up | 358 ms | 365 ms | 361 ms |

- **No hitches, frame times unchanged.** The disc's art is a third more uploads (a 256² layer a game on top of a 512² cover
  and two 256² faces), which the upload budget spreads over more frames; every visible case was still textured.
- **GPU +0.09 ms a frame for the first case, +0.16 ms rebuilt:** each case is 826, then 1,452, triangles instead of 222,
  the disc, the tray's deck, ribs and hub, and the lid's tabs drawn inside every closed case.
- **The collections:** with the disc's art, most runs had one or two gen 0 collections, and some a gen 2; the main thread
  still allocated 96 B, so they come from the decode workers, which read a third more images. No run had a hitch.

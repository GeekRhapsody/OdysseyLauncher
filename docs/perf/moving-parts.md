# Moving parts in one mesh, and what a game gets of the video memory

Measured on 24 December 2026 on a PC with an RTX 3060 (12 GB) and Windows 11, with the Console theme, the heaviest. Not measured on the Steam Deck.

- **Before** is commit `ff71b3a`; **after** is this change ([ARCHITECTURE.md](../ARCHITECTURE.md) A7, "Moving parts") with the empty cover arrays (A3 Upload). Both are exports.
- **The library** has 86 of the built-in systems, each with a few empty ROMs, and 40 PS2 games with art. The other sizes take the same systems in a shuffled order. The game is the fake emulator, which uses no GPU.
- Memory is Windows' `GPU Process Memory` counters for the process (`tools/gpu-memory-run.ps1`).

## Video memory

| Dedicated MB, browsing / a game running | Direct3D 12 before | after | Vulkan before | after |
|---|---|---|---|---|
| 15 systems | 459 / 287 | 395 / 223 | 702 / 702 | 702 / 702 |
| 30 | 587 / 415 | 459 / 287 | 702 / 702 | 702 / 702 |
| 45 | 587 / 415 | 459 / 287 | 702 / 702 | 702 / 702 |
| 60 | 651 / 479 | 523 / 351 | 958 / 958 | 702 / 702 |
| **86** | **779 / 607** | **587 / 415** | 958 / 702 | 958 / **958** |
| 110 | 907 / 735 | 651 / 479 | 958 / 958 | 958 / 958 |
| 140 | 1,035 / 863 | 715 / 543 | 958 / 958 | 958 / 958 |
| 170 | 1,163 / 991 | 779 / 607 | 1,214 / 1,214 | 958 / 958 |
| Mean | 771 / 599 | **571 / 399** | 894 / 862 | **830 / 830** |

- **Where it was:** every part a clip moves was a mesh of its own, for the one card that plays its clip. Godot gives each mesh three buffers, and Direct3D 12 places each on 64 KB. The 180 cards have 1,522 such parts, mostly of a few KB each.
- **Vulkan packs buffers together,** so the meshes themselves were small (31 MB with 86 systems). What Windows counts there moves by whole 256 MB blocks, which Godot gives back only when they're empty. With 86 systems one block used to empty when a game started, and now none does; at the other seven sizes none did before either.
- On Direct3D 12 the process's private memory is about 200 MB lower too, with 86 systems.

## Time

| Medians of 7 runs, taking turns | Before | After |
|---|---|---|
| Our start-up, 86 systems | 741 ms (722–748) | **655 ms** (638–678) |
| Frame time in the systems grid, mean / 99th percentile | 16.56 / 17.38 ms | 16.55 / 17.23 ms |
| The same with vsync off (medians of 6) | 0.50 / 1.14 ms | 0.51 / 1.13 ms |
| GPU time of the systems grid, vsync off | 0.285 ms | 0.283 ms |
| Scrolling 10,000 games, 99th percentile / longest (2 runs) | 16.95 / 23.9 ms | 16.95 / 18.8 ms |

**The frames after a game** (the 4 s after each return, the game being the fake one):

| | Before | After |
|---|---|---|
| The first frame, on the main thread | 94–102 ms | 2 ms |
| The longest after it, 1280×800 | 22–24 ms | 22.0–22.6 ms (8 returns) |
| The longest after it, 2560×1440 | 24.7–25.6 ms | 23.9–24.2 ms (10 returns) |

What's left is the graphics card bringing in the new cover array's memory at its first write, about 18 ms. That's with the card at idle speed, since the fake game doesn't use it.

## What a game gets

A stand-in game fills the card and times how fast it can read each part, with the launcher behind it.

| | Fast memory the game got |
|---|---|
| The launcher closed | 10,432 MB |
| Before | 9,856 MB |
| After | **10,048 MB** |

- **Windows never takes video memory from the idle launcher for a game:** not covered, minimised, frozen, at idle GPU priority or in efficiency mode. Only what the launcher frees itself is the game's to use.
- **A full-screen game runs as fast** with the launcher behind it as without. One in a window ran 24% slower with a Direct3D 12 launcher behind it, before and after alike: the graphics driver left the card at 780 MHz instead of 1,916. With the launcher on Vulkan it didn't.

## Looks

Every frame of both was compared, in Godot's movie mode: all 174 built-in systems' cards through their whole clip, moving in and out; the seven game boxes that open as a game starts, and the sample theme's television; the systems' and games' other layouts; six systems' details; and a zoomed game. All that was on Direct3D 12, and a few of each on Vulkan and OpenGL.

- **The clips start two frames sooner,** because Godot steps a player added in mid-frame a frame late, and by nothing the first time. With that taken out, the worst settled frame of any card is at 52 dB and most are identical.
- **On OpenGL,** a box without art has its colour. All but the focused one were black: OpenGL keeps a MultiMesh's instance data in half floats, too small for the packed colour, which is now in the slot-state texture.

## Stress

No crash, no lost device and no GPU fault in Windows' log, in:

| Runs of the export, four at a time | Direct3D 12 | Vulkan |
|---|---|---|
| Two launches among 12 quick theme switches | 40 | 20 |
| Three launches, each in the middle of a theme switch | 20 | 12 |
| Quitting while a theme loads | 16 | 8 |

And none in 180 start-ups with two processor cores for twelve workers, where the build before failed 2 of 120.

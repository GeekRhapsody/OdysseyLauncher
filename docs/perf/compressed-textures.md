# The console theme's textures, compressed by the export

Measured on 23 December 2026 on a PC with an RTX 3060 (12 GB) and Windows 11, Direct3D 12 unless said. Not measured on the Steam Deck.

- **The library** has the 86 systems of the owner's that are built in, each with a few empty ROMs, and 40 PS2 games with art. The game is the fake emulator, which uses no GPU.
- **Before and after** are one export, with the project's console theme and with the export's own ([ARCHITECTURE.md](../ARCHITECTURE.md) A7, "Compressed textures").
- Memory is Windows' `GPU Process Memory` counters for the process (`tools/gpu-memory-run.ps1`). The data is in [compressed-textures/](compressed-textures/).

| | Before | After |
|---|---|---|
| Dedicated video memory, browsing | 1,291 MB | **779 MB** |
| Dedicated video memory, a game running | 1,119 MB | **607 MB** |
| The same on Vulkan, browsing and running | 1,213 MB | **701 MB** |
| Our start-up, median of 6 (range) | 1,115 ms (1,090–1,168) | **795 ms** (771–804) |
| GPU time of the systems grid | 0.339 ms | 0.339 ms |
| Working set after start-up, median of 6 | 608 MB (555–629) | 647 MB (634–656) |
| The theme on disk | 103 MB | 110 MB |

- **Start-up is faster** because Godot's glTF parser decodes every PNG and JPEG even when told to discard textures, and the converter then decoded them again. Now the parser gets one-pixel images, and the converter unpacks a DDS file.
- **The working set is about 40 MB higher**, most likely the buffers the textures are unpacked in, which the array pool keeps for a while.
- **Looks:** the 290 compressed textures are at 51 dB (median) from their originals, and the worst, the PC-88's, at 39 dB; the three worst look the same magnified three times. Captures at 1920×1000 (the grid, and four systems' details) are at 50–65 dB, but for clips a few frames apart.
- **Stress:** 24 runs of two launches and 12 theme switches, some during a load: no crash.
- **The export** takes about 90 s more the first time (the editor runs the encoder unoptimised, on 12 threads), then only what changed.

## Why not free the cards at launch

It was tried first (2026-12-23), and it isn't in the code.

- **Freeing the textures one by one gave Windows nothing**: still 1,119 MB, while Godot's texture memory fell from 970 to 109 MB. Godot 4.7.2 takes video memory in blocks (64 MiB on Direct3D 12, 256 MiB on Vulkan) and gives one back only once it's empty, and something small stayed in every block. Its "video memory" is the bytes used inside the blocks, so judge what a launch frees by Windows' counters.
- **In arrays of more than half a block, which have memory of their own, they did go back**: 482 MB with a game running (701 on Vulkan). But switching themes around a launch crashed the app, or lost the graphics device, in 12 of 65 stress runs, against none of 29 without it.
- **The causes, found on 24 December 2026.** The device was lost because Godot loses track of the uploads of an array made from pictures ([godot-crashes.md](godot-crashes.md)); the launcher's own cover arrays had the same fault, and no longer do. The crash was that change's own: quitting while a model waited for its textures dropped the model's node tree, which Godot then tripped over as it shut down.
- **What it would give a game now** ([moving-parts.md](moving-parts.md)): 64 MB on Direct3D 12 with 86 systems (351 MB held instead of 415), and one 256 MB block on Vulkan. Reading the cards' textures again after every game is the price.

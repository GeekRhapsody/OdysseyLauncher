# Two Godot 4.7.2 bugs that crashed the launcher

Found on 24 December 2026 on a PC with an RTX 3060 (12 GB), 12 processor threads and Windows 11. Each was reproduced in a small Godot project with none of the launcher's code. Neither shows in a normal run: both need threads to meet at a bad moment. Godot 4.8 (10 December 2026) has the same code in both places; it wasn't tested.

## 1. A texture array made from pictures can lose the graphics device

`Texture2DArray.CreateFromImages` uploads each layer through one of up to 12 upload workers, but the texture remembers only the last one (`RenderingDevice::_texture_initialize`). A worker's uploads run only when something drawn needs that worker, or its buffer is full, so the others' can wait for as long as the app runs. If the array has been freed by then, they write to memory that's gone: Direct3D 12 removes the device, and nothing draws again until the app restarts.

The launcher made its cover arrays that way, freed them for a game, and made them again after it.

| Direct3D 12 | Lost the device |
|---|---|
| The small project, the array made from pictures | 6 of 6 |
| The same, freed 5 s after it was made | lost |
| The same, one layer, or one upload worker | never |
| The same, the array **made empty** | **0 of 6** |
| Launches after a theme switch, in a build that also freed the cards' textures | 2 of 9 runs |
| The same build with empty arrays | **0 of 24 runs** (72 launches) |
| The launcher as it was: theme switches, then quitting | no device lost, but a GPU fault in 3 of 16 runs |
| The same with empty arrays | **0 of 20** |

Vulkan never lost the device here.

**The fix:** `Textures/LayerArray` makes an array with nothing in it, and layers are only written by the main thread afterwards (`RenderingServer.Texture2DUpdate`). A layer is undefined until then, and no cell shows one before its art has been written.

## 2. Godot's C# collections aren't pinned

Others have met this one: [godotengine/godot#124016](https://github.com/godotengine/godot/issues/124016).

`Godot.Collections.Array` and `Dictionary` are .NET objects that hold their native pointer in a field. `Count`, the indexer (so `foreach` too) and `Dispose` give native code the address of that field without pinning the object (`NativeValue.DangerousSelfRef` in Godot's `Array.cs`). If Windows sets the thread aside just then, and a garbage collection moves the object before it runs again, Godot reads whatever has taken its place and the process ends with an access violation.

It takes more busy threads than processor cores and frequent collections: the launcher's start-up and theme switches, when workers convert the theme's models. The converter called `Count` tens of thousands of times in a start-up.

- **In the launcher:** 4 of about 390 start-ups crashed on the night it was found, on a busy PC. Windows' event log has them in `godotsharp_array_size` (twice), `godotsharp_dictionary_destroy` and an array's indexer, all under `ModelConverter` or `MeshData.Build`. (The crash fixed on 23 December was a neighbour: a temporary collection freed during the call.)
- **In the small project** (24 threads making an array, reading its size and disposing of it, with no forced collections):

| 12 to 14 s a run | Crashed |
|---|---|
| As Godot does it | 8 of 9, most within 3 s |
| The object pinned meanwhile | **0 of 9** (7 billion reads) |

**The fix:** `Boot/HeldCollections` pins each collection from when it's read until it's disposed. Everything `ModelConverter` reads from a file goes through it, and so do the arrays it gives a mesh. Walking a node's children by index instead of `GetChildren()` makes no array at all, where that ran for every model.

**On another thread, hold a Godot array or dictionary with `HeldCollections` before using it.** That covers `foreach` over one a Godot method returns.

**What's left:** the main thread uses these collections too, but few of them, and it's one thread. And a `Variant` that carries an array is let go by .NET's finaliser thread in the same way, through an object nothing outside Godot can pin; Windows gives that thread a high priority, so it's rarely set aside. Only a fix in Godot removes both.

## Reading a crash

- .NET ends the process itself for a fault in native code, so the address Windows reports is .NET's own (`coreclr.dll+0x35916f` in 10.0.15), not the fault's. **The event log's ".NET Runtime" entry has the real stack.**
- A dump of it has the original exception record further up the crashing thread's stack.
- A lost device shows in the log as `0x887a0005` or `Close failed`, and in Windows' System log as an `nvlddmkm` error.

# Odyssey Launcher: roadmap

Each milestone ends when all of its acceptance criteria are met, including a bench run on the baseline hardware in both modes. The baseline is a Steam Deck on Windows 11, run handheld at 1280×800 and docked at 3840×2160 and 59.94 Hz. Record the results in [Progress](#progress). The design lives in [ARCHITECTURE.md](ARCHITECTURE.md).

Performance targets, as revised by M1 ([SPIKE_RESULTS.md](SPIKE_RESULTS.md); the full list is in ARCHITECTURE.md A3). The reworded hitch target and the new targets are proposals awaiting the owner's sign-off.
- First interactive frame under 1 s **for our code**, on a warm start with a 10,000-game library. It's timed from the first autoload's `_EnterTree` to `interactive` (`app_startup_ms` in the bench). Engine and .NET start-up before our code is reported, but it isn't part of the target.
- No dropped frames while scrolling: p99 frame interval ≤ 1.1× the refresh interval.
- **No hitches caused by the launcher** while textures stream in. Over 3 × 60 s scrolls:
  - hitches are no more than the same session's no-texture control
  - 0 frames exceed 2× the refresh interval
  - there are 0 hitches in fullscreen
- The visible grid is textured ≤ 100 ms after the first frame, and ≥ 99% textured while scrolling at the maximum repeat speed.
- The working set is ≤ 512 MB while browsing. The main thread allocates ≤ 4 KB per 60 s scroll.

A hitch is any frame interval longer than 1.5× the refresh interval.

## M1: Performance spike

Prove, or revise with evidence, the targets on the Deck before building features.

**Scope**
- Prerequisites (done 2026-09-27):
  - Install the Godot 4.7.2 .NET export templates.
  - Add an ExportRelease export preset (`godot/export_presets.cfg`), plus a script to export and bench (`tools/bench-export.ps1`).
- Add Tomlyn and Microsoft.Data.Sqlite. Both are part of the decided stack.
- Build a synthetic-library generator: 10,000 games in one system, plus 20 small systems, with generated JPEG covers.
- Build a prototype virtualised grid, with pooled items and texture streaming, using a placeholder box template.
- Add `--bench` scenarios: `boot`, and `scroll` (a scripted scroll at maximum repeat speed).
- Run the experiments in ARCHITECTURE.md A3:
  - renderer × driver
  - per-node materials versus `Texture2DArray`
  - derivative format and upload path
  - upload budget and worker count
  - ReadyToRun and the shader baker
  - config parse cost
  - 4K render scale
  - SQLite's native load in an editor run and in an export
  - `.glb` conversion on a worker thread
  - a net10.0 comparison build

**Acceptance**
- `docs/perf/m1-spike.md` gives, for every configuration tried: the bench JSON, the exact commands, and the machine details.
- On an exported build of the chosen configuration, in both modes:
  - Over 5 warm starts, the median `app_startup_ms` (our code: first autoload to `interactive`) is under 1000 ms. Engine and .NET start-up is recorded alongside.
  - A 60 s scripted scroll across the 10,000-game system has 0 hitches after the first 60 frames.
  - The p99 frame interval is at most 1.1× the refresh interval.
  - The main-thread allocation ceiling during the scroll is set, and met.
- For any missed target, the doc records the best result, the bottleneck and a proposed revised target. The owner signs this off before M2 starts.
- The decisions log in ARCHITECTURE.md records the choices (renderer, driver, item rendering, texture pipeline, budgets).

**Closed on 2026-09-27 with a reduced scope.** The owner scoped M1 to the grid, texture and renderer spike. The results are in [SPIKE_RESULTS.md](SPIKE_RESULTS.md), and the spike code is on branch `spike/grid-perf`. These items weren't done, and moved:
- to M2: Tomlyn and Microsoft.Data.Sqlite; the config-parse cost; SQLite's native load; the 20-system synthetic library and the `boot` scenario; the net10.0 build
- to M5: ReadyToRun and the shader baker; handheld (undocked) mode; 3840×2160 docked; FSR1 against bilinear; PresentMon for the periodic present delay
- to M6: `.glb` conversion on a worker thread

The hitch target was met by the chosen configuration, but it's reworded (see above). The owner still needs to sign off the revised targets.

## M2: Core data layer

**Scope**
- Config loading, merging and validation for `settings.toml`, `systems.toml` and `emulators.toml`, with embedded defaults, aliases and variables.
- `library.db` and `userdata.db`, with migrations, backups and the attach-for-joins query path.
- The scanner (extensions, recursion, excludes, `.m3u`, `path_key`), user override indexing, `RebuildAsync`, and the `ILibrary` queries.

**Acceptance**
- Config tests cover each class of error (syntax, unknown key, missing key, unknown emulator, bad placeholder) and variable cycles. Diagnostics give file:line:column.
- Migration tests cover:
  - fresh creation
  - upgrade from every previous version
  - refusal of a newer `userdata.db`
  - rebuild of a newer or broken `library.db`
  - the backup being written and pruned to 3
- Scanner tests cover add, remove, rename, case-only rename (user data kept), `.m3u` hiding and case-fold collisions.
- A golden test deletes `library.db`, rebuilds it offline, and compares it with the incrementally built DB (ids and timestamps excluded).
- On the Deck, in ExportRelease:
  - A full scan of 10,000 files takes under 3 s.
  - A rescan with no changes takes under 0.5 s.
  - `GetGamesAsync` for 10,000 games takes under 50 ms.
- The M1 boot target still holds with real config and DB loading.
- Carried over from M1, with results in `docs/perf/`:
  - add Tomlyn and Microsoft.Data.Sqlite
  - measure the config-parse options (A3)
  - measure SQLite's native load in an editor run and in an export
  - add the 20-system synthetic library and a `boot` bench scenario
  - bench a net10.0 comparison build (adopting it needs the owner's approval)

**Closed on 2026-09-28 with a reduced scope.** The owner scoped M2 to Launcher.Core (config, database and ROM scanning), with no Godot code. Every Core criterion above is met; the numbers are in [perf/m2-core.md](perf/m2-core.md) and the [log](#log). These items need the app, or belong with later features, so they moved:
- to M4: indexing the user's art override files; re-checking the ScreenScraper system ids against `systemesListe.php`
- to M5: the M1 boot target with real config and DB loading; SQLite's native load in an editor run and in a Godot export; the 20-system synthetic library and the `boot` bench scenario; the Godot side of the net10.0 comparison
- to M6: indexing the user's model override files

## M3: Launching

**Scope**
- Emulator profiles and templates, with built-in profiles for RetroArch cores and common standalone emulators.
- Rejection of `.bat` and `.cmd` targets.
- A Windows `IProcessRunner`: the child is created inside a job object (`PROC_THREAD_ATTRIBUTE_JOB_LIST`), and the runner waits until the job is empty, so stub launchers are tracked.
- A Windows `IWindowFocus`.
- While a game runs: rendering off, textures evicted, input ignored.
- Play sessions and stats.
- A `--launch=<system>/<rel path>` debug argument.

**Acceptance**
- Template tests cover spaces, Unicode, `&` and `%` in names, `{{`/`}}` escaping, and unknown placeholders or missing variables.
- A real game launches from the app, including through a stub launcher. The launcher stops rendering while the game runs, and gets focus back on exit.
- The play session is recorded with the correct duration. Sessions left open by a crash are closed on the next start.
- A missing executable, a missing ROM, or an immediate non-zero exit each produces a clear message.

**Closed on 2026-09-28.** Every criterion a script can check is met (see the [log](#log)). The one that needs a person at the machine, a real game launching from the app directly and through a stub launcher, with rendering stopped while it runs and the foreground back on exit, is the owner's manual test: [manual-tests.md](manual-tests.md#m3-launching-a-real-emulator-and-focus). The same code path passes headless against the fake emulator, in the editor run and in the export. These items moved or were dropped:
- to M5: evicting textures while a game runs (the texture streamer arrives in M5); making the navigation input router honour `LaunchController.IsInputBlocked`; building the controller in the post-`interactive` warm-up instead of on first use
- still to do, whenever each emulator is installed: a launch with each built-in profile. The RetroArch core file names and `pcsx2-qt.exe` were checked against a RetroBat install.
- dropped: an escaped mode for `.bat` and `.cmd` targets. Stub launchers are handled by the job object, and cmd.exe's re-parsing can't be made safe for every file name.

## M4: Scraping and media pipeline

**Scope**
- ScreenScraper and SteamGridDB clients, with quota and rate handling.
- Match resolution (manual, then stored, then filename).
- Deterministic media, and `scraped/` responses with credentials stripped.
- Derivative baking off the main thread.
- User art overrides.

**Acceptance**
- Tests show a manual match surviving both a re-scrape and a library rebuild.
- A rebuild with the network disabled restores metadata and media links.
- Unit tests use recorded HTTP fixtures only.
- A live scrape of a 50-game set is documented, with its commands and results.
- Secrets appear in no log, saved JSON or bench output (a test scans for them).
- Derivatives regenerate when their source file changes.
- Carried over from M2:
  - ~~the scanner indexes the user's art overrides (`ConfigDir/media/`) into `media` with source `user`~~ (done in M5)
  - the default systems' `screenscraper_id` values are checked against `systemesListe.php`
- Carried over from M5:
  - bake derivatives for the user's art (and scraped art), with the encoder M4 picks; until then a cover with no derivative shows as a plain box
  - ReadyToRun, if the owner approves the crossgen2 runtime pack from NuGet

**Closed on 2026-09-28.** The owner's M4 brief: all three providers (ScreenScraper, SteamGridDB, IGDB) behind the provider interface with capability maps; provider selection by the configured default and fallback order, skipping providers without credentials and saying so; credentials from a user file outside the repo; scrape a game, a system and everything missing, and clear a game, as services with progress events; a resumable, cancellable job queue with per-provider limits and backoff; stored matches with manual ones winning, overrides never overwritten, status, provider and time per game; the cover and box texture plus the architecture doc's metadata, converted off the main thread by the approach SPIKE_RESULTS.md chose (a 512² BC7 thumbnail, and the full-size original kept); fixture-only tests; and a console tool for live testing. All of it is done ([perf/m4-scraping.md](perf/m4-scraping.md) and the [log](#log)). Against the acceptance criteria:
- **A manual match survives a re-scrape and a rebuild:** tested (`A_manual_match_wins_and_survives_a_rescrape_and_a_rebuild`).
- **A rebuild with the network off restores metadata and media links:** tested, with every request failing; a recreated `library.db` gets them back on its first scan too.
- **Recorded fixtures only:** the scraping tests answer from `tests/Launcher.Core.Tests/Scraping/Fixtures/` through a fake handler, which fails the test on any request it has no route for.
- **Secrets appear in no log, saved JSON or bench output:** a test scrapes with all three providers (ScreenScraper echoing its credentials, as it does) and scans every file written under DataDir, both databases included, and the log, for every credential, raw and URL-encoded. Bench output never sees credentials.
- **Derivatives regenerate when their source changes:** tested (the key includes the source's size and time; the stale derivative is removed).
- **Carried over, done:** derivatives for the user's art and scraped art, with our own BC7 encoder (the app bakes missing ones after its background scans).
- **Not done, needing the owner:**
  - a live scrape of a 50-game set: it needs the owner's credentials. `odyssey-scrape` runs it; the steps are in [manual-tests.md](manual-tests.md#m4-a-live-scrape)
  - ~~checking the default `screenscraper_id` values against `systemesListe.php`~~: done 2026-10-03 with `odyssey-scrape ss-systems` (Progress, "ScreenScraper system ids")
  - ReadyToRun: still waits for the owner's approval of the crossgen2 runtime pack

## M5: 3D navigation

**Scope**
- Systems grid → games grid → launch, with back navigation.
- Favourites and Recently played virtual systems.
- Keyboard and gamepad mapping, hold-to-scroll acceleration, and page and letter jumps.
- The virtualised grid, with streaming and the opaque cover fade.
- Pre-rendered font glyphs.

**Acceptance**
- The M1 targets hold in both modes, with a real library of at least 2,000 games and with the 10,000-game synthetic set.
- Captures of both grids, the focus state and the transition have been reviewed.
- Every screen can be driven with a gamepad only.
- Carried over from M1:
  - measure ReadyToRun and the export shader baker
  - bench handheld (undocked, 1280×800 fullscreen) and 3840×2160 docked
  - compare FSR1 with bilinear at 0.5 scale
  - test the proposed 8-uploads-per-frame cap
  - identify the periodic ~5 s present delay, with PresentMon if the owner approves installing it
- Carried over from M2:
  - the M1 boot target holds with real config and DB loading, in an export
  - measure SQLite's native load in an editor run and in an export (M3 showed it loads in both)
  - add the 20-system synthetic library and a `boot` bench scenario
  - the Godot side of the net10.0 comparison (Core alone gained nothing: [perf/m2-core.md](perf/m2-core.md))
- Carried over from M3:
  - evict textures while a game runs, and restore them after
  - the input router drops input while `LaunchController.IsInputBlocked`
  - build the launch controller during the post-`interactive` warm-up (building it at boot cost 10–24 ms: [perf/m3-launching.md](perf/m3-launching.md))

**Closed on 2026-09-28.** The owner's M5 brief: boot straight into the systems grid from the DB within the targets, with timings in `--bench`; systems → games → launch, with back, animated transitions and focus memory; the five box templates generated by a Godot tool script and exported to `.glb`; spines and backs generated from front art, and plain boxes with titles when there's none; controller and keyboard navigation with repeat acceleration; and a PS2-style overlay with the architecture doc's metadata. All of it is done ([perf/m5-navigation.md](perf/m5-navigation.md), [captures](perf/m5/captures.jpg), and the [log](#log)). Against the acceptance criteria:
- **The M1 targets**, with the real library (9,422 games on the NAS) and the 10,000-game synthetic set: start-up of our code, textured ≤ 100 ms and ≥ 99%, hitches no more than the control's, 0 frames over 2× while scrolling, the working set, the pool and the main-thread allocation are all met. **Not met, with evidence that it isn't the launcher:** p99 ≤ 1.1× (about 21 ms windowed and 22 ms fullscreen, the same for the no-texture control and with the grids hidden) and 0 hitches in fullscreen (the fullscreen control has them too). A 430–480 ms frame 3 frames after interactive, in some fullscreen runs, is unexplained. All three need PresentMon.
- **Captures** of both grids, the focus state, the spine and back, and the transition were reviewed.
- **Gamepad only:** every screen has a gamepad path (D-pad or stick, A, B, Y, shoulders, triggers, View), and `--nav-script` drives the same path in checks. Pressing real buttons is the owner's manual test ([manual-tests.md](manual-tests.md#m5-navigation-with-a-controller)).
- **Carried over, done:** the shader baker (on: it halves a cold start); the 20-system library and the `boot` scenario; the boot target with real config and DB in an export; SQLite's native load in both builds (73–87 ms export, 86–125 ms editor, for opening both DBs); the upload cap (no difference, kept); evicting textures during a game; the input router honouring `IsInputBlocked`; the launch controller built in the warm-up.
- **Moved or not done:**
  - to M4: baking derivatives for real art (above); ReadyToRun, which needs a NuGet pack and the owner's approval
  - to M6: the LRU texture cache and the focused item's full-resolution upgrade; theme loading and per-system looks (M5 uses the default look)
  - still to do, needing the owner or the hardware: handheld (undocked) mode; 3840×2160 docked (the desktop ran at 2560×1440); PresentMon; a real game launched from the grid (the owner's manual test; the launch path itself passes the headless smoke test)
  - FSR1: not available on the Mobile renderer, so bilinear stays
  - the Godot side of the net10.0 comparison: needs every project's TFM changed on a branch; Core alone gained nothing (2026-11-09: net10.0 adopted, so the comparison is now the before-and-after bench on the Deck, the owner's)

## M6: Theming and custom models

**Scope**
- Theme loading and validation.
- The gradient, lights and per-system looks, with cross-fades.
- ~~The five built-in templates~~ (done in M5: `dvd_case`, `jewel_case`, `cartridge_box`, `clamshell`, `umd_case`).
- Carried over from M5: the LRU texture cache and the focused item's full-resolution art; per-system looks and cross-fades.
- Runtime `.glb` conversion and caching, material remapping, media slots, and idle/focused/launch clips with procedural fallbacks.
- `ModelInspector` budgets.

**Acceptance**
- Tests use fixture `.glb` files that are in budget, over budget and more than 2× over (rejected, with fallback), plus slot and clip name matching.
- Captures of the default theme and one alternative theme. The corner colours match their hex values.
- The M1 targets hold with in-budget custom models on screen.
- Carried over from M1: runtime `.glb` conversion on a worker thread is measured.
- Carried over from M2: the scanner indexes the user's model overrides (`ConfigDir/models/games/`), so nothing is probed per item at runtime.

**Part 1 done on 2026-09-29: the theme system and media binding.** The owner's brief for part 1: theme manifest loading and validation, with errors naming the file and key, from user theme folders plus the built-in theme; per theme, a model and an icon.sys-style background and lights for each system, optional game templates per system and a theme-wide default; media binding, where every material named after a media slot gets the game's media through the template's per-slot fallback chain, ending with the material's authored texture, and a game's media changing rebinds it without reloading its model; the default theme rebuilt on this system, with the M5 boxes as its templates and no special-case code for them; each game's model resolved in the architecture doc's precedence; the batched rendering kept for games sharing a template, only the slots a template uses loaded, and slot media standardised to fixed sizes; switching theme at run time; Core tests for manifests, precedence and fallback resolution; a capture of a test theme with a 3-slot template; and `--bench` against the targets with a 3,000-game library. All of it is done ([perf/m6-themes.md](perf/m6-themes.md), [captures](perf/m6/captures.jpg), and the [log](#log)). Against the M6 criteria so far:
- **Captures of the default theme and an alternative one:** done (Memory Card and Slot Showcase). **Corner colours:** exact on Forward+; within 2/255 on the Mobile renderer, whose 3D buffer the background is composited through (A6).
- **Carried over from M1, runtime `.glb` conversion on a worker, measured:** every model is now parsed and converted on a worker; the built-in boxes take about 27 ms each, in parallel, and a per-game model 7.2 ms.
- **Carried over from M2, the scanner indexes `ConfigDir/models/games/`:** done (media kind `model`).
- **Slot name matching:** tested (case and Blender suffixes). Clip name matching: part 2.
- **The M1 targets with custom models on screen:** met with the test theme's user models (a user theme's `.glb` files) on screen; a scroll with per-game models on screen isn't benched yet.

**Closed on 2026-09-30 with part 2: user-supplied models and theme authoring.**

The owner's brief for part 2:
- importing a user's `.glb` for a game into its model slot, as a Core service for M7's game options panel, with a console command to test it now
- converting a Wavefront OBJ zip to `.glb`
- run-time `GLTFDocument` loading for user and theme models: fitted to the cell, media bound by slot names, optional idle, focused and launch clips, and no `cover` required
- budgets enforced at import (textures scaled down, a warning over the triangle budget, never a crash on a bad file, with a fall back to the next model in line and the error in a log the user can read)
- processed models cached, and processed again when their file changes
- games with their own model drawn individually beside the batched items, with `--bench` showing that a system with a few hundred of them meets the targets
- clearing a game's metadata removes its model
- a sample theme with a custom system model and a game template that isn't a box
- `docs/THEMING.md` for theme authors using Blender

All of it is done ([perf/m6-models.md](perf/m6-models.md), [captures](perf/m6/part2/captures.jpg), [THEMING.md](THEMING.md), and the [log](#log)).

Against the M6 criteria:
- **Fixture `.glb` files in budget, over budget and more than 2× over (rejected, with fallback):** tested. `ModelInspectorTests` writes the fixtures with `GltfBuilder`, since their size is the point. The rejection falls through to the next model in line through `ModelCache`, and it's logged.
- **Slot and clip name matching:** tested (clips: case, Blender's `.NNN` suffix and an `Armature|` prefix).
- **Captures of the default theme and an alternative one:** part 1, plus the sample theme now.
- **The M1 targets with in-budget custom models on screen**, with 300 per-game models in a 3,000-game library, on the export:
  - Met: 0–1 hitches against the control's 0–2, 0 frames over 2×, 100% textured, the visible grid in 14–18 ms, 64 B on the main thread, and 20% less GPU time than part 1's one-MultiMesh-per-model design.
  - Not met, as in every milestone since M5 and the same for the control: p99, and fullscreen hitches.
  - **At the limit:** the working set is 512–515 MB against 512 MB, down from 548–558 MB with part 1's design. Each resident per-game model costs about 0.3 MB, mostly D3D12 buffer placement, so a list with many more models would pass the target. The options are in the perf doc, for the owner.
- **Carried over from M1 and M2:** done in part 1.

Moved or not done:
- to later (not scheduled), needing the owner's choice:
  - streaming per-game models by the visible rows (or packing their meshes), for lists with many hundreds of them
  - the rest of material remapping (metallic, normal, emissive, unlit, alpha, texture transform), which A7 now lists as planned; mipmapped user textures are done
  - carried over from M5: the LRU texture cache and the focused item's full-resolution art (the inspected game's art at 1024² was done on 2026-10-15: ARCHITECTURE.md A3 Media slots)
- ReadyToRun, which would take the new converter's first-call JIT (+33 ms of our start-up) off the boot: still waits for the owner's approval of the crossgen2 pack
- the owner's manual test: a Blender model imported for a real game, and the sample theme's clips on the real display ([manual-tests.md](manual-tests.md#m6-part-2-your-own-models-the-sample-theme-and-clips)). Skinned and morph-target clips are untested.

## M7: Settings UI

**Scope**
- Controller-navigable screens for ROM folders per system, the emulator per system and per game, title overrides, the theme, and scraper credentials (masked).
- Rescan and scrape actions with progress.

**Acceptance**
- TOML writes preserve comments and formatting (round-trip tests) and contain only changed values.
- Secrets are written only to `secrets.toml`.
- Input is validated before saving.
- Changes apply without a restart where feasible.

**Part 1 done on 2026-09-30: the shared UI components and the main settings screen.**

The owner's brief for part 1:
- shared components, as reusable scenes:
  - an on-screen keyboard (Godot has none on Windows desktop)
  - folder and file pickers wherever the app asks for a path: drives, mapped network drives and quick-access places behind the platform interface (with a Linux stub); the D-pad, confirm to enter, back to go up, the shoulders to page, jump-to-letter; typing a path (`\\server\share` too); filters per use, and a thumbnail for images; a virtualised list, listed off the main thread; inaccessible folders, disconnected drives and slow shares handled without freezing; the last location per use
  - confirmation dialogs, and a progress display bound to the M4 events, cancellable and not blocking navigation
- the main settings screen: the ROM root and per-system ROM folders, emulator profiles and their programs, the theme; the default provider, fallback order and credentials for ScreenScraper, SteamGridDB and IGDB (masked, stored in the user's config, with a connection test each); rescan, and "scrape all missing" saying how many games it will take on first
- config written back to the TOML files, keeping the user's comments if Tomlyn's syntax tree allows it (or the trade-off explained first)
- everything controller-navigable, with the mouse and keyboard working too; every screen and component checked with `--capture`, the pickers on a folder of thousands of files

All of it is done ([perf/m7-settings.md](perf/m7-settings.md), [captures](perf/m7/captures.jpg), and the [log](#log)). Tomlyn 2.10.1's syntax tree round-trips byte for byte and can be edited in place, so comments are kept with no trade-off to decide. Against the M7 criteria so far:
- **TOML writes preserve comments and formatting, and contain only changed values:** round-trip tests (`TomlEditorTests`, `ConfigWriterTests`), and checked in the app: a commented `settings.toml` kept every comment when the theme was saved, and a system's new folder went into `systems.toml` as one new table.
- **Secrets are written only to `secrets.toml`:** tested, and checked in the app: a key typed on the on-screen keyboard is in `secrets.toml` and in no other file or log.
- **Input is validated before saving:** `ConfigInput` checks folders, programs, credentials and the provider order; then the edited files are loaded as the app would load them, and an edit that brings a new error writes nothing.
- **Changes apply without a restart:** the theme switches at once; changed ROM folders rescan what they affect; emulators apply at the next launch; new credentials and scraping settings give the next scrape a new service.

A real pad, the mouse and a physical keyboard on the Deck, a live connection test and a live "scrape all missing" are the owner's manual test ([manual-tests.md](manual-tests.md#m7-part-1-the-settings-screen)).

**Closed on 2026-10-01 with part 2: the item options panels.**

The owner's brief for part 2, reusing part 1's components (on-screen keyboard, pickers, confirmation dialogs, progress):
- a system's options, on the West (X) button: its ROM folders (folder picker), its emulator, its model and template overrides (file picker for `.glb`), and "scrape this system", saying how many games it will affect
- a game's options, on X: its emulator, its model (file picker for `.glb`), metadata editing, each media slot with its current image and source (scraped, the user's or none) and the user's own image per slot from the image picker, "scrape this game", and "clear metadata" with a confirmation saying it removes scraped data, every image including the user's, and edits
- after any scrape, edit or image change, the affected items in the 3D grid update without a restart
- each panel checked with `--capture`, including a game with the user's images on its box

All of it is done ([perf/m7-items.md](perf/m7-items.md), [captures](perf/m7/part2/captures.jpg), and the [log](#log)). The slots are the design's eight image kinds: the brief's "support texture" (ScreenScraper's disc or cartridge art) is the `label` slot, and there's no video slot, because the design has no video kind (A7; the decisions log). Against the M7 criteria:
- **TOML writes preserve comments and formatting, and contain only changed values:** part 1; part 2's one TOML write, a system's `game_model`, goes through the same `ConfigWriter`. Everything else part 2 saves is the user's data in userdata.db (overrides, the emulator) or files in ConfigDir (images, models).
- **Secrets are written only to `secrets.toml`:** part 2 writes none.
- **Input is validated before saving:** typed metadata by `MetadataInput` (one line and a length; dates and ratings parsed), on the keyboard before Done; images by their headers and models by `ModelInspector` before anything is copied.
- **Changes apply without a restart:** images and a game's model rebind its cell in place (MediaChanged); titles from scrapes, clears and edits are renamed in place; a system's models and template reload the theme in the background; an emulator applies at the next launch. Each was checked in a capture taken in the same run as the change.

Moved or not done:
- manual matching (choosing a provider's game by hand), listed with part 2 when part 1 closed but not in the part 2 brief: done since, on 2026-10-01 (Progress, "manual matching")
- a video slot: not in the design; the owner's choice
- scraping `label` art (ScreenScraper's "support-texture"): no provider is mapped to it yet, so the slot takes the user's own images only
- the app still doesn't resume a scrape batch left unfinished when it closed (part 1)
- the owner's manual test: a real pad on the panels, and a live "scrape this game" and "scrape this system" ([manual-tests.md](manual-tests.md#m7-part-2-item-options))

## L1: Linux AppImage (local)

The owner's request (2026-11-02): the first step towards Linux, accepted on a CachyOS KDE desktop, then Ubuntu and Mint. The design is in [ARCHITECTURE.md](ARCHITECTURE.md) (A1 `Platform`, A3 Rendering, A4, and the decisions log, 2026-11-02).

**Scope**
- A "Linux" export preset, exported on Windows, and an AppImage made from it on Linux (a WSL distro on the same PC), built locally: the release workflow is unchanged.
- Core's tests on Linux, and the launch smoke test against the AppImage.
- What broke or looked broken on Linux: the Graphics page's driver, the default theme's logos, the cache's folder, portable mode in an AppImage, moves between volumes, what the emulator inherits, and Windows wording.

**Acceptance**
- `tools/linux/test.sh` passes on Linux, with the Windows-only tests reported as skipped, not passed.
- `tools/linux/make-appimage.ps1` makes the AppImage, and its checks pass from its read-only mount: a headless smoke run, and a `--launch` of the fake emulator.
- On a CachyOS KDE desktop the AppImage starts, shows Slab's logos, browses, and launches a game through an emulator set in Settings (the owner's manual test: [manual-tests.md](manual-tests.md#linux-the-appimage-on-cachyos-kde)).

**After L1**, in order:
1. **L2, emulators on Linux** (what makes it usable): done 2026-11-03, below.
2. **L3, parity on KDE:** the power menu through logind; the battery and Wi-Fi bars from sysfs and `/proc/net/wireless`; `/run/media` and `/mnt` in the pickers; stub launchers followed by their process group; `rom_dirs` that differ only in case; the foreground back after a game (it already comes back): done 2026-11-04, below.
3. **L3b, Steam and Vita3K:** Steam games followed through `registry.vdf`; Vita3K's own folders, so an installed Vita game boots by its title id: done 2026-11-04, below.
4. **L4, media:** videos by FFmpeg and manuals by PDFium, both carried in the AppImage (the owner's choices): done 2026-11-04, below.
5. **L5, release:** a Linux job in release.yml (the export on the Windows runner, the AppImage made and checked on ubuntu-24.04, one job creating the release); AppStream metadata; updates that replace the `.AppImage` file (appimagetool can embed zsync's update information); Ubuntu 24.04 and Mint 22 checks; the wiki and CHANGELOG: done 2026-11-05, below, but for the first run on GitHub and the VM checks.

## L2: Emulators on Linux

The owner's request (2026-11-03): the next step after L1, with the owner's decisions: one complete built-in emulators file for each OS, each emulator searched for in the places it's installed, every built-in system covered, with the names Windows gives them. The design is in [ARCHITECTURE.md](ARCHITECTURE.md) (A5 Emulator profiles, Finding programs, Built-in emulators on Linux, and the decisions log, 2026-11-03).

**Scope**
- `emulators.windows.toml` (the old `emulators.toml`) and a complete `emulators.linux.toml`, with Linux's own values for the systems and settings merged over the shared files on Linux.
- `executable` and `core` as a place or a list of places (the PATH, a `*` in a file name, list variables), found at launch, on the Emulators page and in the install check.
- A game's own `.desktop` and `.sh` files run on Linux (Desktop, Ports, Steam), and a working folder that isn't there yet is made.

**Acceptance**
- The Linux defaults load without a diagnostic, keep every system, and offer only Linux profiles; a profile both OSes have has the same id and name; the tests pass on Windows and on Linux.
- On a Linux desktop, a game launches through RetroArch (a distribution's package or its Flatpak) and through a standalone emulator with no `emulators.toml` of the user's, and the Emulators page shows where each was found (the owner's manual test: [manual-tests.md](manual-tests.md#linux-emulators-found-on-their-own)).

## L3: Parity on KDE

The owner's request (2026-11-04): what Windows does that Linux didn't, tested on CachyOS (KDE) and Linux Mint VMs, in the owner's order, with their decisions: logind for the power menu, not the desktop's session manager; an action logind would ask a password for isn't offered; the default ROM folders' names match exactly, as ES-DE's; no fix for the foreground after a game, which already comes back. The design is in [ARCHITECTURE.md](ARCHITECTURE.md) (A1 `Platform`, A4 ROM folders, and the decisions log, 2026-11-04).

**Scope**
- Restart, shut down and sleep through logind (`LinuxPowerControl`).
- The battery and the Wi-Fi bars from the kernel's files (`LinuxDeviceStatus`).
- USB drives and shares mounted under `/run/media/<user>`, `/media/<user>` and `/mnt` in the pickers (`LinuxFileLocations`).
- Stub launchers followed through their process group (`PortableProcessRunner`, with `setsid`).
- `rom_dirs` that differ only in case kept apart.
- The launcher back in front after a game: recorded as working, with a manual check.
- **Moved to L3b:** Steam games followed through Steam's `registry.vdf`, and Vita3K's XDG folders.

**Acceptance**
- The new tests pass on Windows and on Linux; the stub-launcher tests, Windows-only until now, run on Linux too.
- In both VMs the power menu restarts, shuts down and sleeps; the status indicators, the pickers, a stub launcher and folders that differ in case behave as [manual-tests.md](manual-tests.md#linux-parity-on-kde) says (the owner's manual test).

## L3b: Steam and Vita3K on Linux

The owner's request (2026-11-04): what L3 left out, with the owner's decisions: Steam followed through `registry.vdf` alone, the keys Windows reads from the registry, and Steam's processes only if the VMs show it isn't enough; a Steam shortcut runs its own command, so one made by Steam's package needs that package; no Flatpak Vita3K, as Flathub has none. The design is in [ARCHITECTURE.md](ARCHITECTURE.md) (A1 `Platform`, A5 Windows and Steam games, A5 Vita3K's games, and the decisions log, 2026-11-04).

**Scope**
- Steam's `.desktop` shortcuts (`Exec=steam steam://rungameid/<id>`) handed to Steam and followed through `registry.vdf` (`LinuxSteamClient`), Steam's own package's (`~/.steam`) or Flathub's.
- Vita3K's storage found as Vita3K finds it on Linux (`Vita3KGames`): `portable` beside its AppImage or program, else `pref-path` in its XDG config folder's `config.yml`, else its XDG data folder.

**Acceptance**
- The new tests pass on Windows and on Linux.
- In the VMs, a free Steam game launched from its desktop shortcut keeps the launcher on its running screen until the game is quit, with Steam closed and with it open; a Vita game installed on its first launch boots by its title id on its second (the owner's manual test: [manual-tests.md](manual-tests.md#linux-steam-and-vita3k)).

## L4: Videos and manuals on Linux

The owner's request (2026-11-04): what L1 left out, with the owner's decisions: videos by FFmpeg, a decode-only LGPL build made in WSL from its source tarball pinned by version and SHA-256, with only the codecs the media folders need, as shared libraries in the AppImage; manuals by PDFium, bblanchon/pdfium-binaries' build pinned by release and SHA-256; both behind Core's existing interfaces, bound by hand with `LibraryImport` (no package), and loaded from the AppImage, never the system; their licences in the AppImage and the README's credits. The owner accepted the proposals for the rest: the C build tools from Ubuntu's packages, committed test videos made with Ubuntu's ffmpeg, and no Matroska or WebM demuxer (the media folders take MP4s only). The design is in [ARCHITECTURE.md](ARCHITECTURE.md) (A1 `Platform`, and the decisions log, 2026-11-04).

**Scope**
- `FfmpegVideoDecoder`: FFmpeg 9.0.2, built by `tools/linux/setup.sh` (H.264 with its 4:4:4 profiles, HEVC, VP9, AAC, MP3 and Opus; MP4), in the AppImage's `usr/lib`, every ELF file in the AppImage checked against the glibc floor, 2.34.
- `PdfiumRenderer`: PDFium from pdfium-binaries, in `usr/lib`.
- The video and PDF tests that skipped on Linux run there, the videos from committed files (`tools/linux/make-test-videos.sh`); FFmpeg's struct offsets checked against its headers.

**Acceptance**
- `tools/linux/test.sh` passes with the video and PDF tests run, not skipped; the tests pass on Windows.
- `tools/linux/make-appimage.ps1` makes the AppImage, its ELF files within glibc 2.34, and its checks pass.
- In both VMs a game's video plays with its sound (a 4:4:4 arcade video too), the Console theme's card videos play, and a manual opens, turns its pages, zooms and scrolls, with FFmpeg and PDFium loaded from the AppImage (the owner's manual test: [manual-tests.md](manual-tests.md#linux-videos-and-manuals)).

## L5: The Linux release

The owner's request (2026-11-05), with the owner's decisions: the Windows runner makes both exports, an ubuntu-24.04 job makes and checks the AppImage with `tools/linux/`'s scripts (FFmpeg's build cached by its recipe), and one job makes the release; the glibc floor proved by a headless run in a glibc 2.34 container; updates both ways, the app's "Check for updates" and zsync's update information; AppStream metadata with the id `io.github.geekrhapsody.OdysseyLauncher`; FFmpeg's source given by its URL only. The design is in [ARCHITECTURE.md](ARCHITECTURE.md) (A1 `Updates` and `Platform`, and the decisions log, 2026-11-05).

**Scope**
- `.github/workflows/release.yml`: the `version`, `windows`, `linux` and `release` jobs; a tag without notes stops in the first.
- `tools/linux/setup.sh` as a user with sudo; `zsyncmake`, `appstreamcli` and `fusermount3` from Ubuntu's packages.
- `make-appimage.sh`: the AppStream metadata and the desktop entry under the id, validated; the update information and the `.zsync`.
- `LinuxUpdateInstaller` and an AppImage package in Core's `Updates`.

**Acceptance**
- The tests pass on Windows and on Linux; the AppImage's checks pass, and its metadata validates.
- A Linux AppImage updates itself to a newer one through `--update-feed`, keeps its name and user data, and restarts with its arguments, with nothing of the old version left mounted.
- The workflow, run by hand and on a tag, keeps or releases both builds (its first run is on GitHub); in the Ubuntu 24.04 and Mint 22 VMs, a released AppImage runs and updates itself both ways (the owner's manual test: [manual-tests.md](manual-tests.md#linux-the-release)).

## R1: RomM

The owner's request (2026-12-08), with the owner's decisions: while a RomM server is online, each system shows its local games and the server's games it doesn't have; A on one that's only on the server asks to download it into the system's first ROM folder, shows the download full screen, and launches it; offline, only local games show. The remote games' art is RomM's, synced into the media folder; their look is the overlay's text ("On RomM · 1.2 GB"), not a shader's. Sign-in by pairing code or client API token. RomM is also a scraping provider, local games too. RomM 5 or later (A5 RomM; [romm-api.md](romm-api.md)).

**Scope, in phases**
1. `LibraryStore`'s reads split into a file of their own; RomM's API checked against the owner's server ([romm-api.md](romm-api.md)).
2. Core's client and config: `[romm]`, the token in secrets.toml, `RommClient`, `RommConnection`, `odyssey-scrape romm status|platforms`.
3. The mirror and the library: a catalogue in DataDir, platforms mapped to systems, remote games as `library.db` rows (a migration), scans that never delete them and turn one local when its file appears, a rebuild from the mirror, the grid queries showing them only while online.
4. The app: the online state rebuilding the grids, Settings > Library > RomM (address, pairing, token, certificate, platforms, sync, disconnect), the overlay's and details' text.
5. The download and launch: resumable, checked against RomM's hashes, never replacing a file, refused up front when the folder can't take it; the full-screen panel.
6. RomM as a provider: its metadata and art for remote and local games, its ScreenScraper, IGDB, LaunchBox and SteamGridDB ids stored as matches, its hashes for ScreenScraper.

**Acceptance**
- The tests pass on Windows and on Linux, on RomM answers recorded from a real server; no test touches the network.
- The grid queries' time with 10,000 local and 10,000 remote games, and the scroll bench, before and after (core-bench and `bench-export.ps1`).
- On the owner's server: pairing, a self-signed certificate trusted once, a sync without duplicates, an offline start with only local games, downloads (a cartridge, a multi-disc game, a large ISO; cancelled and resumed) launched in a real emulator, and a favourite and art kept across the download (the owner's manual test: [manual-tests.md](manual-tests.md#romm-connecting-and-browsing), and [downloads](manual-tests.md#romm-downloading-and-playing)).

## P1: The profile picker

Done (2026-12-13); the owner's manual test passed the same day. The first of the milestones in the owner's order of that day: **P1** (the picker), **P2** (Admin and User profiles), **F1** (firmware), **R2** (RomM save sync, with a profile's RomM user), then **R3** (PC games' saves, added 2026-12-13), **P3** (Child profiles). The picker comes first because P2's Admin PIN is asked there; roles come before firmware and save sync so those are built with their permission checks, not given them afterwards; R2 needs P1's launch as another profile; P3 needs age ratings the library doesn't store yet, and nothing waits on it.

The owner's request and decisions (2026-12-13):
- The power menu's row for each other profile becomes one row, **Profile picker**, which opens a picker in the Nintendo Switch's style: "Select a user." over a row of square avatar tiles, each profile's name under its tile, the focused tile outlined, and a + tile last, which adds a profile.
- Each profile has an **avatar**: one of a built-in set, or an image file from disk.
- A system's option **"Always show the profile picker before starting a game"** (off by default). The profile chosen there plays that one game: its saves and play history are that profile's. When the game ends, the launcher is still on the profile it was on before.

**Scope, in phases**
1. Core: a profile's avatar (a built-in avatar's id, or an image from disk copied into DataDir and made small off the main thread, so the original can move: to settle), the system's option, and a launch as a profile other than the current one: the save redirection (`LaunchService.RedirectSaves`, the storages, PCSX2's cards), PC games' save swap and play history all take the launch's profile; the current profile, favourites and lists stay as they were, whatever way the launch ends.
2. The built-in avatars: art the repository can ship (MIT): drawn from primitives by a tool of its own, as `tools/wallpaper/`'s icons are, or CC0. No characters from games.
3. The app: the picker (pad, keyboard and mouse; Back closes it), the power menu's row, an avatar chooser (the built-in set, then "Choose an image…" through the image picker), the avatar in the status indicators and on the Profiles page, the system page's option, and the picker before a launch (Back cancels the launch).
4. Docs: ARCHITECTURE.md A5 Profiles, the decisions log, `CHANGELOG.md`.

**Acceptance**
- The tests pass on Windows and on Linux. A launch as another profile puts its saves in that profile's folders (RetroArch, a storage kind, PCSX2's cards, a PC game) and its play in that profile's history, and the current profile is unchanged afterwards, also when the launch fails or is cancelled.
- Captures of the picker with 1, 3 and 8 profiles at each UI size, and of the avatar chooser.
- A launch's time to the emulator with the option off, before and after; nothing new per frame while browsing.
- The owner's manual test: the picker with a real pad, and a game played as another profile in a real emulator, then back on the first.

## P2: Admin and User profiles

Done (2026-12-13); the owner's manual test passed the same day ([manual-tests.md](manual-tests.md#profiles-admins-users-and-the-pin)); after P1. A profile has a role: an **Admin** can change everything; a **User** can play and browse, but changes nothing that's everyone's. (A **Child** is P3.)

The owner's decisions (2026-12-13):
- **Without profiles** the launcher is as it is now: whoever uses it is an Admin. Command-line and debug paths (`odyssey-scrape`, `--launch`, `--open` and the rest) ignore roles.
- **The first profile** made is an Admin and must set a PIN.
- **Adding profiles:** Admins and Users can both add profiles. An Admin can add Admins and Users; a User can add only Users. An Admin's PIN is set as its profile is made.
- **Removing profiles:** only an Admin can remove one. **The last Admin can't remove itself while other profiles remain**: it removes them first, and removing itself then, the last profile, puts the launcher back to no profiles, where everyone is an Admin.
- **What a User keeps:** playing and browsing; its own favourites and play history; **downloading RomM games, and their metadata and art from the server** (as a download brings them); **renaming itself and changing its own avatar** (not another profile's); the power menu's **restart, shut down and quit**; adding Users.
- **What a User loses:** every setting that's stored for everyone (Settings' pages: library, systems, emulators, scraping, appearance, interface, graphics, RomM's settings, installing an update, the theme downloader); every option that changes how an emulator runs (a game's or a system's emulator, its memory card, its controllers, PC games' save folders and "Use it" on a found one); **any scraping** (a game, a system, missing art, manual matching, the art chooser); metadata and art edits; deleting a ROM; rescans; other profiles' names, avatars and removal. One rule in Core answers them all.
- **What a User can't do is hidden entirely**, not shown disabled: a row, an option, a hint or a key that does nothing for a User isn't there. So there's never a refused action, and never a PIN asked for one.
- **The PIN is asked** when an Admin's profile is made (set) and when switching to an Admin's profile (in the picker), never for anything else. It's stored as a salted hash, never the PIN itself.
- **At start-up**, when the last profile used was an Admin, the launcher opens on the profile picker, so the PIN is asked before an Admin's launcher is reached.
- **Upgrading** a config that has profiles but no roles: the first profile listed becomes the Admin and is prompted to set its PIN; the others are Users.

**Settled (phase 1, the owner's answers, 2026-12-13)**
- **The PIN's form:** 4 to 8 digits, chosen when it's set and typed twice, on a 3×4 number pad (1 to 9, then Delete, 0 and OK) with a pad, the keyboard's digits or the mouse; OK is always pressed. Five wrong tries in a row lock it for 30 seconds, then 30 again after each wrong one; in memory only.
- **A forgotten PIN, and where the hash lives:** secrets.toml (`[profiles.<id>] pin`, PBKDF2-SHA256 with a salt), never logged or shown. Another Admin sets a new one, or its line is deleted by hand, and it sets a new one when next chosen.
- **One game as an Admin from the picker before a launch:** the PIN is asked, unless it's the current profile; Back on it goes back to the tiles.
- **Back on the start-up picker:** nothing (no + tile, no X; Menu does nothing); View is the power menu without its picker row.
- **A hand-edited config with no Admin:** the same as an upgrade (the first listed is the Admin, and sets its PIN when chosen), with a warning when the first was made a User by hand; an unknown `role` is an error, and a User.
- **Also settled:** an Admin makes a User an Admin (setting its PIN) or an Admin a User (its PIN removed), never the last Admin; an Admin changes its own PIN without the old one, and sets a new one for another Admin; a User's Settings are Profiles and About; an Admin adding a profile chooses Admin or User.

**Scope, in phases**
1. The points above, settled with the owner.
2. Core: a profile's role and PIN hash, the upgrade, and the rules (who adds which role, who removes, the last Admin, who edits which profile, and each action a User has or hasn't) in one place, with tests; the config's checks.
3. The app: every Admin-only row, option, hint and key hidden for a User through the rule, the same way everywhere; the PIN set and entered with a pad; the picker asking it when switching to an Admin; the start-up picker; the upgrade's prompt.
4. Docs: ARCHITECTURE.md A5 Profiles, the decisions log, `CHANGELOG.md`, `docs/manual-tests.md`.

**Acceptance**
- The tests pass on Windows and on Linux: every role adding and removing every role; the last Admin refused while others remain, then allowed alone; a User editing itself and refused another; a right and a wrong PIN; an upgraded config; each action's rule.
- As a User, a nav-script walk through Settings, a game's and a system's options and the details screen finds none of the Admin-only actions; captures of those screens as a User and as an Admin, and of PIN entry, at each UI size.
- `app_startup_ms` and the scroll bench, before and after.
- The owner's manual test: setting and entering the PIN with a real pad, the start-up picker, and every screen walked as a User.

## F1: Firmware

Done (2026-12-13); the owner's manual test passed the same day ([manual-tests.md](manual-tests.md#firmware)); after P2 (done). As Batocera and RetroBat do, the launcher knows the firmware and BIOS files each emulator expects, with their hashes. An emulator missing one is reported, and the launcher offers to download it from the RomM server when the server has it.

**Settled (phase 1, the owner's answers, 2026-12-13)**
- **The list's source:** copied only from MIT sources: libretro's core info files and libretro's docs (their notice kept), for the RetroArch cores. The rest the owner sources by hand later. Batocera's, RetroBat's (LGPL, RetroBat's also non-commercial), RomM's (AGPL), EmuDeck's and RetroDECK's (GPL) and libretro's `System.dat` (CC BY-SA) only to cross-check, never copied. A standalone emulator's rule written from its docs (PCSX2 takes any 4 to 8 MB BIOS in its `bios` folder) where no hash is copied.
- **Which emulators:** every RetroArch core a built-in system uses, and the standalones (PCSX2, DuckStation, Dolphin, Flycast, Redream, xemu, Mednafen, melonDS, Cemu). Only plain files: firmware an emulator installs itself, and the Switch's, the 3DS's, the Vita's and the PS3's, are another time.
- **Who may download:** anyone, at a launch (it only adds a missing file); the firmware page is an Admin's.
- **A file with another hash:** "another version" on the page; a launch isn't stopped by it; only an Admin replaces it, from the page, the old one kept as `.odyssey-backup`; never at a launch.
- **A missing required file** is named before the game starts: download it from RomM (when the server has it), play anyway, or cancel. A missing optional one is only on the page.
- **Where a file goes:** the emulator's own firmware folder, by its own rules (RetroArch's `system_directory`, PCSX2's `bios`).
- **RomM's files** are matched by MD5 (RomM hashes a file as stored), then by name on the system's platform, flagged as another version; a file not in the list is never offered.

**Scope, in phases**
1. RomM's firmware routes checked against the owner's server and recorded as fixtures; the points above settled.
2. The list: for each built-in emulator profile its files (name, MD5, size, required or optional, where it looks on Windows and on Linux), in Core's defaults, plain TOML.
3. Core: the check (hashing only files changed since the last check, by size and time; never on the main thread, never at start-up before `interactive`), each system's result, the download from RomM through the `romm` gate, checked against the list's hash and never replacing a file; `odyssey-scrape firmware`.
4. The app: a system's page and the Emulators page saying what's missing or wrong; a launch whose emulator lacks a required file saying so before it starts, with the download offered when RomM has it; a page listing every system with games and its firmware.
5. Docs: ARCHITECTURE.md (a firmware section, the decisions log), `CHANGELOG.md`.

**Acceptance**
- The tests pass on Windows and on Linux, on RomM answers recorded from a real server: the list loads and every emulator it names exists in both OSes' files; a file right, missing, with another hash, and in a profile's storage; a download checked and never replacing a file.
- `app_startup_ms` and a launch's time to the emulator, before and after.
- The owner's manual test: on the owner's server, a missing PlayStation 2 BIOS found, downloaded and its game launched.

## R2: RomM save sync

Planned (2026-12-13), not started; after F1 (done). The owner's decision (2026-12-13): **a profile can be linked to a RomM user**, so its saves are that user's on the server and each player's are kept apart there. A profile's saves sync both ways with the RomM server, so a game carries on from another computer, or from RomM's web player. The research and a sketch are in [romm-save-sync.md](romm-save-sync.md): RomM 5.5's own sync (devices, negotiation, slots, snapshots), and what Romora and NeoStation learnt doing it. Android is out of scope ([android-notes.md](android-notes.md)), but nothing here should assume a game's end is a process exit.

**Settled (the owner's answers, 2026-12-13)**
- **A profile's RomM user:** each profile pairs with its own RomM account (a pairing code made in RomM as that user, as in R1) **or signs in with its RomM username and password**, which is used once to make the profile's client token, never stored (phase 1 checks RomM 5.5 allows it; if it doesn't, its sign-in's refresh token is kept instead, never the password). The token is in secrets.toml under the profile. An Admin links or unlinks any profile; a User only itself. One RomM user is never linked to two profiles. The device's own connection (R1) stays for the library, downloads and firmware. A profile with no RomM user doesn't sync.
- **Profiles are required:** with none, nothing syncs (the emulators' own folders aren't the launcher's).
- **Which games:** those tied to a RomM ROM: downloaded from it, or a local game matched to one. RomM keeps saves by ROM.
- **Which saves in R2:** single-file saves (RetroArch's `.srm` and `.rtc`, Mednafen's, DuckStation's and PCSX2's per-game cards) and PSP's per-game save folders, one zip a game. The Switch's, the 3DS's, the Vita's, the PS3's and the Wii's later.
- **Save states:** not in R2, but planned: even where RomM's web player can't use one, another computer with the same emulator can (a milestone of their own, checking a state's core from its bytes before it replaces one).
- **Shared memory cards** (PCSX2's folder cards, Dolphin's GCI folders): not in R2; the owner works it out separately.
- **PC games:** not in R2; the next milestone, R3.
- **When:** before a launch, a pull of what the server has that's strictly newer, waiting 2 seconds at most (an offline or slow server never holds a launch up); after the game, a push; after start-up's warm-up and whenever the server comes back online, a pass over the games with saves. Never on the main thread, never in a bench.
- **Conflicts:** MD5s against what each side was at the last sync, never file times. Only one side changed: it wins, silently. Both changed (played offline here and elsewhere): asked before the launch, this computer's save or the server's, the other kept. After a game, the session that just ended wins, the server's copy kept here first. A background pass never settles a conflict.
- **Kept copies:** before anything is replaced, from either side, in `<save root>/<profile>/.odyssey-backups/`, the last 5 a save, restorable from the game's Saves page.
- **Deleting:** never, on either side, by a sync, even when RomM's negotiation says to.
- **Play sessions:** sent to RomM through a local queue, so none is lost offline; time played elsewhere shown on a game's details.
- **The setting:** sync on or off for everyone is an Admin's (Settings > Library > RomM server), on once a profile is linked; a system's page can turn it off for that system.
- **Offline play:** nothing is lost and no separate queue is needed for saves. A save changed here has a different MD5 from the one recorded at the last sync, so whichever pass comes next while the server is online (the next game's push, the pass after start-up, or the pass when the server comes back) sends it. If the server's copy changed too meanwhile, that's a conflict, asked before that game's next launch. Play sessions have their own queue.
- **The owner's server** may be written to in phase 1 (a test device, test saves of made-up bytes on a ROM nobody plays, a conflict between two devices, sessions); it has no real saves yet. The launcher's token (the Windows export's `userdata`) has every scope phase 1 needs.

**Scope, in phases**
0. A profile's RomM user: pairing, or username and password (to a client token, never stored), its token in secrets.toml under the profile; who may link (above); one RomM user a profile.
1. RomM 5.5's sync routes checked against the owner's server and recorded as fixtures: sign-in to a token with a username and password, device registration, negotiation, uploads with the `autosave` slot, downloads, a session's completion, a conflict made by two devices, play sessions.
2. Core: the device, the records of what each save was at the last sync (a `userdata.db` migration), each save kind's rules (which files are a game's, which go zipped), negotiation and transfers through the `romm` gate, a kept copy before anything is replaced, the play-session queue; `odyssey-scrape romm saves`.
3. When it runs: the pull before a launch, for the profile the game is played as (P1's picker before a game), 2 seconds at most; the push after the game; the passes after start-up's warm-up and when the server comes back online; the question before a launch on a conflict.
4. The app: linking a profile (pairing, or username and password) on its edit screen; a game's save status on its details; its kept copies and restore on its Saves page; Settings > Library > RomM server's sync switch; a system's "don't sync"; a card for a sync with problems.
5. Play sessions sent to RomM, and time played elsewhere shown.
6. Docs: ARCHITECTURE.md (A5 RomM and Profiles, the decisions log), romm-api.md, `CHANGELOG.md`, `docs/manual-tests.md`.

**Acceptance**
- The tests pass on Windows and on Linux, on RomM answers recorded from a real server; no test touches the network. Every way a save can go (only here, only there, the same, one side changed, both changed, deleted on one side) has a test, and nothing is replaced without a kept copy.
- A launch's time to the emulator, online, offline and with a slow server, before and after; `app_startup_ms` and the scroll bench, before and after.
- On the owner's server, with two computers or two user folders: a RetroArch save, a DuckStation or PCSX2 per-game card, a PSP folder save and a conflict, played on one and carried on on the other; a game played offline, synced once the server is back (the owner's manual test).

## R3: PC games' saves with RomM

Planned (2026-12-13), not started; straight after R2 (the owner's decision). R2's sync for PC games: the profile's copies of each game's saves (A5 Profiles, "PC games"), zipped a game, on the game's RomM entry. A Windows game RomM doesn't have yet has its entry made (`POST /api/roms/physical` on RomM's `win` platform, as "Save to RomM" does) before its saves go up. To settle in its phase 1: Steam games (their entry, and Steam Cloud's copy), and a game whose save location isn't known.

## P3: Child profiles

Planned (2026-12-13), not started; after R2. A **Child** profile sees only games that are rated, and rated as suitable for it. The owner's decision (2026-12-13): **unrated games are hidden for a Child.**

**To settle in phase 1**
- The rating systems (ESRB, PEGI, CERO, USK, ACB and others) and a Child's limit: an age, which each rating maps to? A game with several ratings: the strictest, or its region's?
- What a Child can do beyond seeing fewer games: a User's limits, and adding profiles or not.
- RomM's games: their rating from RomM's metadata, if it has one.

**Scope, in phases**
1. Ratings stored: the library's `rating` is a score (0 to 1), not an age rating, so a new field, filled by every scraper that has one (ScreenScraper's classifications, IGDB's age ratings, LaunchBox's ESRB, RomM's if it has any), with a migration. Games already scraped need their ratings fetched. This phase can come any time before P3, so the library gathers ratings as it's scraped.
2. Core: the Child role and its limit; every list filtered for a Child (each system's games, All games, Recently played, favourites, search, the game counts and the systems hidden when empty); a launch of a game it can't see refused, by `--launch` as well.
3. The app: the role and limit on the Profiles page (an Admin's); the picker before a game listing a Child only for a game it may see.
4. Docs: ARCHITECTURE.md A5 Profiles, the decisions log, `CHANGELOG.md`.

**Acceptance**
- The tests pass on Windows and on Linux: every list filtered, unrated games hidden, each rating system's mapping.
- The grid queries' time with 10,000 games (core-bench) and the scroll bench (`bench-export.ps1`), before and after, as an Admin and as a Child.
- The owner's manual test: a Child profile on the owner's library.

## Progress

Update this at the end of every milestone: the status, the date, and the evidence (commit, bench JSON and captures).

| Milestone | Status | Finished | Evidence |
|---|---|---|---|
| Scaffold | Done | 2026-09-27 | Initial commit; `tools/verify.ps1` green; capture corners exact; bench baseline below |
| M1 Performance spike | Done (reduced scope; the revised targets need the owner's sign-off) | 2026-09-27 | [SPIKE_RESULTS.md](SPIKE_RESULTS.md); per-configuration JSON in [perf/m1/](perf/m1/); spike code on branch `spike/grid-perf` (`e165f58`, `7fe35ea`); scaffold matrix in [perf/m1-spike.md](perf/m1-spike.md) |
| M2 Core data layer | Done (reduced scope: Core only; app-side items moved to M4–M6) | 2026-09-28 | [perf/m2-core.md](perf/m2-core.md); 134 tests, including the scan benchmarks; see the log below |
| M3 Launching | Done (a real emulator and focus are the owner's manual test: [manual-tests.md](manual-tests.md#m3-launching-a-real-emulator-and-focus)) | 2026-09-28 | [perf/m3-launching.md](perf/m3-launching.md), bench JSON in [perf/m3/](perf/m3/); 217 tests; `verify.ps1` now ends with a headless `--launch` through the fake emulator; see the log below |
| M4 Scraping and media pipeline | Done (the live 50-game scrape needs the owner's credentials; the `systemesListe.php` check was done 2026-10-03: [manual-tests.md](manual-tests.md#m4-a-live-scrape)) | 2026-09-28 | [perf/m4-scraping.md](perf/m4-scraping.md), bench JSON in [perf/m4/](perf/m4/), [real cover capture](perf/m4/real-cover-bc7.png); 321 tests, 62 of them new for scraping and derivatives; see the log below |
| M5 3D navigation | Done (p99 and fullscreen hitches not met, the same without the launcher's work; handheld, 4K and PresentMon still to do) | 2026-09-28 | [perf/m5-navigation.md](perf/m5-navigation.md), bench JSON in [perf/m5/](perf/m5/), [captures](perf/m5/captures.jpg); 259 tests, including the model spec check; see the log below |
| M6 Theming and custom models | Done (the working set is at the target with 300 per-game models; p99 and fullscreen hitches not met, as in M5; a Blender model on the real display is the owner's manual test) | 2026-09-30 | Part 1: [perf/m6-themes.md](perf/m6-themes.md), [perf/m6/](perf/m6/), [captures](perf/m6/captures.jpg). Part 2: [perf/m6-models.md](perf/m6-models.md), [perf/m6/part2/](perf/m6/part2/), [captures](perf/m6/part2/captures.jpg), [THEMING.md](THEMING.md); 427 tests; see the log below |
| M7 Settings UI | Done (a real pad on the panels and live scrapes are the owner's manual test; manual matching moved out) | 2026-10-01 | Part 1: [perf/m7-settings.md](perf/m7-settings.md), bench JSON in [perf/m7/](perf/m7/), [captures](perf/m7/captures.jpg); 477 tests. Part 2: [perf/m7-items.md](perf/m7-items.md), bench JSON in [perf/m7/part2/](perf/m7/part2/), [captures](perf/m7/part2/captures.jpg); 523 tests; see the log below |
| L1 Linux AppImage (local) | Done (a run on a CachyOS KDE desktop is the owner's manual test: [manual-tests.md](manual-tests.md#linux-the-appimage-on-cachyos-kde)) | 2026-11-02 | [captures](perf/linux-l1/captures.jpg) (the AppImage in WSLg on software Vulkan); on Windows 1,334 tests (1,333 pass, 1 skipped), on Linux 1,331 without the benchmarks (1,270 pass, 61 skipped); see the log below |
| L2 Emulators on Linux | Done (the owner's test passed on 2026-11-03: the AppImage in CachyOS and Linux Mint VMs launched a Mega Drive game through the built-in profiles and scraped it) | 2026-11-03 | on Windows 1,380 tests (1,379 pass, 1 skipped), on Linux 1,377 without the benchmarks (1,316 pass, 61 skipped); see the log below |
| L3 Parity on KDE | Done, but for Steam and Vita3K (moved to L3b); the VM checks are the owner's manual test ([manual-tests.md](manual-tests.md#linux-parity-on-kde)) | 2026-11-04 | on Windows 1,412 tests (1,402 pass, 10 skipped), on Linux 1,409 without the benchmarks (1,350 pass, 59 skipped); the AppImage's checks pass; see the log below |
| L3b Steam and Vita3K on Linux | Done (the VM checks are the owner's manual test: [manual-tests.md](manual-tests.md#linux-steam-and-vita3k)) | 2026-11-04 | on Windows 1,444 tests (1,433 pass, 11 skipped), on Linux 1,441 without the benchmarks (1,382 pass, 59 skipped); the AppImage's checks pass; see the log below |
| L4 Videos and manuals on Linux | Done (the VM checks are the owner's manual test: [manual-tests.md](manual-tests.md#linux-videos-and-manuals)) | 2026-11-04 | [captures](perf/linux-l4/captures.jpg) (the AppImage in WSLg on software Vulkan: a 4:4:4 video playing, a manual); on Windows 1,452 tests (1,433 pass, 19 skipped), on Linux 1,449 without the benchmarks (1,403 pass, 46 skipped); the AppImage's checks pass; see the log below |
| L5 The Linux release | Done, but for the workflow's first run on GitHub and the VM checks (the owner's: [manual-tests.md](manual-tests.md#linux-the-release)) | 2026-11-05 | on Windows 1,457 tests (1,434 pass, 23 skipped), on Linux 1,457 without the benchmarks (1,411 pass, 46 skipped); the AppImage's checks pass, its AppStream metadata validates, and 0.22.1 updated itself to 0.22.2 in WSLg; see the log below |
| P1 The profile picker | Done (the owner's manual test, the picker with a real pad and a game played as another profile in a real emulator, passed on 2026-12-13: [manual-tests.md](manual-tests.md#profiles-the-picker-and-playing-as-someone-else)) | 2026-12-13 | [captures](perf/p1/captures.jpg); launch bench and scroll bench below; on Windows 1,834 tests (1,812 pass, 22 skipped), on Linux 1,831 without the benchmarks (1,769 pass, 62 skipped) |
| P2 Admin and User profiles | Done (the owner's manual test, setting and entering the PIN with a real pad, the start-up picker and every screen as a User, passed on 2026-12-13: [manual-tests.md](manual-tests.md#profiles-admins-users-and-the-pin)) | 2026-12-13 | [captures](perf/p2/captures.jpg); scroll bench and start-up below; on Windows 1,875 tests (1,853 pass, 22 skipped), on Linux 1,872 without the benchmarks (1,810 pass, 62 skipped) |
| F1 Firmware | Done (the owner's manual test, a missing BIOS downloaded from the owner's server and its game launched, passed on 2026-12-13: [manual-tests.md](manual-tests.md#firmware)) | 2026-12-13 | [captures](perf/f1/captures.jpg); launch and scroll bench below; on Windows 1,910 tests (1,888 pass, 22 skipped), on Linux 1,907 without the benchmarks (1,845 pass, 62 skipped) |
| R1 RomM | Done (pairing, a certificate, downloads launched in a real emulator, and RomM's art are the owner's manual tests: [manual-tests.md](manual-tests.md#romm-connecting-and-browsing)); all 6 phases (the API checked against the owner's RomM 5.5.2; Core's client, config and online state; the catalogue, the platform mapping and remote games in the library; the app: checks, syncs, the grids following the server, Settings > Library > RomM server; downloading and launching a remote game; RomM as a scraping provider, and its art for the server's games after each sync, fetched as it's shown from 2026-12-11) | 2026-12-09 | [perf/romm.md](perf/romm.md): a library without RomM unchanged (the grid query 16.9–17.0 ms for 10,000 games, 16.8–17.3 before; scrolling the same, 96 B allocated); 10,000 remote games hidden add 6 ms (22.6–22.9), shown 20,000 take 38–40 ms, All games 50–53. Phase 6: 1,712 tests pass (6 new for RomM's scraping), and on Linux 1,733 without the benchmarks (1,678 pass, 55 skipped); live from the owner's server (2026-12-09): `odyssey-scrape romm art` gave 97 of 97 Atari 5200 games RomM's covers and screenshots in 2 min 20 s and asked no other provider, a second run found nothing to do, and RomM's ids became 354 matches at the other four providers; in the app, the covers on the remote games and the "Getting art from your RomM server" card after a sync added 25 games; the owner's checks: [manual-tests.md](manual-tests.md#romm-art-and-scraping). Phase 5: 71 RomM tests (10 new for the download: resume, a changed file, a bad hash, an archive, never over a file, a path out of the folder, a folder ROM, a cancel, a refused token, and the game local with its favourite); live from the owner's server (2026-12-09) with `odyssey-scrape romm download`: a 3 KB Atari 5200 zip, and a 530 MB three-file 3DO game stopped after 4 s and resumed; in the app, the question, the download screen, Stop, a stop by quitting resumed, and the launch that follows (into a folder with no emulator); the owner's checks: [manual-tests.md](manual-tests.md#romm-downloading-and-playing). Phases 1–4: 59 RomM tests (sync, mapping, remote rows through scans and a rebuild, the service's checks, syncs and disconnect) on answers recorded from the owner's server; `odyssey-scrape romm sync` live: 2,618 ROMs in 13.4 s, then 0.3 s, 2,420 remote games in 18 systems; grid queries unchanged in core-bench (16.2–16.6 ms for 10,000 games, before and after); the app against the owner's server (2026-12-09): online after the warm-up, 3,734 games on 22 platforms, remote-only systems' cards, the overlay's "On RomM · 65.5 MB", the settings and platforms pages captured; the owner's checks: [manual-tests.md](manual-tests.md#romm-connecting-and-browsing) |

### Log

- **2026-09-27: Scaffold.**
  - **What was added:**
    - Docs.
    - The `.slnx` solution: Launcher.Core, its xUnit v3 tests, and the Godot 4.7.2 project.
    - The `--capture` and `--bench` debug facilities.
    - `tools/verify.ps1` and the `godot.cmd` shim.
  - **Verification:**
    - `dotnet build`: 0 warnings.
    - 35 tests pass on the .NET 10 runtime.
    - The headless Godot build, import and smoke run all exit 0.
    - All four capture corners match their hex values exactly.
  - **First numbers.** These came from the editor binary with Debug assemblies, docked (1280×800 window, D3D12 Forward+, 59.94 Hz). They **aren't comparable with the targets**; M1 measures exports.
    - Process start to `interactive`: about 1.44 s warm (about 1.28 s of that before the first script runs).
    - An idle 300-frame bench: mean 16.63 ms, p99 18.07 ms, and 0 or 1 hitches per run.
    - 216 bytes allocated on the main thread, with no GCs.
- **2026-09-27: M1 prerequisites.**
  - **What was added:**
    - The export templates are installed.
    - `godot/export_presets.cfg` (Windows Desktop, ExportRelease).
    - `tools/bench-export.ps1`, which exports, runs one warm-up plus N measured runs, and prints medians.
    - `app_startup_ms` in the bench report, after the owner confirmed that the 1 s target covers our code only.
  - **Results:**
    - Exports are self-contained and bundle .NET 8.0.31.
    - On the scaffold scene at 1280×800, our code's start-up is a median **122–151 ms** in every renderer and driver combination.
    - Engine and .NET start-up before our code takes 962–1373 ms. Compatibility/OpenGL is fastest and Forward+/Vulkan slowest.
    - Frame pacing is about 16.5 ms mean and 18 ms p99 everywhere. The odd 26–30 ms frame shows up early in short runs.
    - Details are in [perf/m1-spike.md](perf/m1-spike.md).
- **2026-09-27: M1 grid spike, and M1 closed.**
  - **What was built** (on branch `spike/grid-perf`, not merged):
    - A 10,000-game synthetic library, with a distinct numbered 512² cover per game in 7 formats.
    - A virtualised 8-column grid over a 64-cell pool, with a front/spine/back box mesh, focus lift and spin, hold-to-repeat navigation and a scripted whole-library scroll.
    - Node and MultiMesh/`Texture2DArray` renderers.
    - Off-thread decoding with a byte-budgeted upload.
    - A per-format load test, and bench scripts.
  - **How it was measured:** 21 configurations × 3 runs (plus a warm-up each) on the ExportRelease build, and 6 load-test runs.
  - **Results:**
    - Every configuration holds vsync: mean 16.68 ms, p99 17.65–18.34 ms.
    - Covers are 100% textured while scrolling the whole library in 60 s.
    - Our code's start-up is 186–449 ms.
    - The main thread allocates 0.6 KB per 60 s scroll.
    - The chosen configuration (Mobile, MultiMesh, BC7) had 0 hitches in all 3 runs.
  - **Decided:** Mobile/D3D12; MultiMesh plus `Texture2DArray`; BC7 DDS derivatives; update-only uploads with 2 workers.
  - **New risk:** there's no BCn encoder in the export templates (M4).
  - **Not done** (moved to M2, M5 and M6; see M1 above):
    - handheld mode and true 4K. The desktop ran at 2560×1440 during the spike, although WMI reports 3840×2160, so the docked fullscreen runs are at 1440p. Check the display mode before any 4K run.
    - the other A3 experiments
- **2026-09-28: M2 core data layer, closed with a reduced scope** (Launcher.Core only, no Godot code).
  - **What was added:**
    - Tomlyn 2.10.1 and Microsoft.Data.Sqlite 10.0.12 in Launcher.Core.
    - `Config`: `ConfigLoader` layers `settings.toml`, `systems.toml` and `emulators.toml` over embedded defaults, with variables (cycles detected), templates with `{{`/`}}` escaping, and diagnostics that give file, line, column and key. The default systems are Game Boy, Game Boy Color, Game Boy Advance, NES, SNES, N64, GameCube, Master System, Mega Drive, Saturn, Dreamcast, PlayStation, PlayStation 2 and PSP, with 16 built-in emulator profiles.
    - ScreenScraper ids: all 14 were confirmed on ScreenScraper's own system pages and match ES-DE's table. ScreenScraper's API documentation has no system list, and `systemesListe.php` needs developer credentials, so that check moved to M4.
    - ROM folders: `{rom_root}/<id>` by default (then each alias), or one or more `rom_dirs` per system.
    - `Data`: both schemas as migration 0001, the migration runner, `userdata.db` backups (3 kept), refusal of a newer `userdata.db`, and recreation of a newer or broken `library.db`.
    - `Scanning`: `RomScanner` (extensions, recursion, excludes, several folders, `.m3u`/`.cue`/`.gdi` grouping with a playlist cache, NFC `rel_path` and `path_key`, collision warnings) and `TitleParser` (display title, sort key, and region, languages, revision, disc and tags as separate fields).
    - `Library`: `LibraryService`, with the boot, games, Favourites and Recently played queries, favourites, title and hidden overrides, alias re-keying, incremental rescans in one transaction, and `RebuildAsync` with an atomic swap.
    - `Platform`: `IPlatformPaths`, with Windows and portable-mode paths.
    - `tools/core-bench`, which times Core on self-contained .NET 8.0.31, ExportRelease.
  - **Verification:**
    - `dotnet build`: 0 warnings. 134 tests pass, covering config errors of every class, variable cycles, title cleaning, multi-file grouping, add/remove/rename/case-only rename, incremental rescans, migrations from an empty DB and every previous version, backups and the golden rebuild.
  - **Results** (Steam Deck; ExportRelease on .NET 8.0.31; 10,000 files, 12 systems, 6,213 games; warm file cache):
    - Full scan: 275–281 ms (target < 3 s).
    - Rescan with no changes: 65–71 ms (target < 0.5 s). With 1% changed: 55–57 ms.
    - `GetGamesAsync` for one 10,000-game system: 17.6–19.2 ms (target < 50 ms).
    - Config load: 2.1–2.6 ms warm, about 50 ms first in a process (JIT). Boot query: 0.03 ms.
    - net10.0 gives Core no gain (full scan 304 ms against 274 ms).
  - **Budgets in `ScanBenchmarkTests`** (Debug on .NET 10, as `dotnet test` runs them; medians over 3–4 invocations):

    | Benchmark | Budget | Measured (Debug) |
    |---|---|---|
    | Full scan, 10,000 files, 12 systems | 1,000 ms | 235–314 ms |
    | Rescan, nothing changed | 200 ms | 63–72 ms |
    | Rescan, 1% changed | 250 ms | 63–75 ms |
    | `GetGamesAsync`, 10,000 games | 45 ms | 20–28 ms |
    | Config load, warm | 10 ms | 0.6–2.8 ms |

  - **Moved** (see M2 above): the boot target with real config and DB, SQLite's native load inside Godot, the 20-system `boot` scenario and the Godot-side net10.0 comparison to M5; override indexing to M4 (art) and M6 (models).
- **2026-09-28: network-share scans** (after M2 closed).
  - **Measured:** a real 9,422-game library on a NAS over SMB. The M2 scanner took 14.4 s for a full scan and 13.6 s for an unchanged rescan (59 s on the first touch of the day), almost all of it listing folders.
  - **Changed:**
    - `RomScanner` lists with a 256 KB buffer.
    - `LibraryService` scans 8 systems at once.
    - New `[scanning] exclude` setting, applied to every system; default `["images", "manuals", "videos", "gamelist.xml"]`.
  - **Results:** on the NAS, an unchanged rescan takes 1.4 s and a full scan 1.9 s. Local scans are unchanged or slightly faster (full scan 222–234 ms). 142 tests pass. There are no network targets yet; details are in [perf/m2-core.md](perf/m2-core.md#network-share-added-2026-09-28).
- **2026-09-28: M3 launching, closed.** The real-emulator and focus check is the owner's manual test ([manual-tests.md](manual-tests.md#m3-launching-a-real-emulator-and-focus)).
  - **What was added:**
    - `Config`: placeholders `{emulator}`, `{rom_stem}` (was `{rom_name}`) and `{core}`; a `core` key on emulator profiles, used by the 13 built-in RetroArch profiles; a load-time check that each used emulator's executable and core exist, as warnings naming the affected systems.
    - `Launching`: `LaunchPlanner` (the emulator from this launch's choice, the game's override or the system; single-pass expansion) and `LaunchService` (file checks, the process, events `Starting`/`Running`/`Exited`/`Failed`, quick-exit detection, one game at a time, cancellation ends the game).
    - `Platform`: `IProcessRunner` and `IWindowFocus`, with Windows implementations (a job object from the first instruction via `PROC_THREAD_ATTRIBUTE_JOB_LIST`; `WindowsCommandLine` quoting by the C runtime's rules; foreground hand-over and an escalating reclaim) and a Linux stub (`PortableProcessRunner`, `NullWindowFocus`).
    - `Library`: per-game emulator overrides, lookup by `GameKey`, and `IPlayHistory` (sessions, play count, play time, last played; sessions a crash left open are closed on open).
    - App: `LaunchController` (render loop off, low-processor mode at 10 Hz, tree paused, audio muted, input swallowed; minimise once the emulator has the foreground; restore and reclaim focus on exit), and the debug arguments `--launch`, `--user-dir` and `--quit-after-launch`.
    - `tests/FakeEmulator` (logs its arguments, working folder and command line; sleeps; exits with a chosen code; starts a copy of itself or another program and exits, as a stub launcher does) and `tools/launch-smoke.ps1`, which `verify.ps1` now runs.
  - **Verification:**
    - `dotnet build`: 0 warnings. 217 tests pass; the launch tests passed on three consecutive runs.
    - The launch tests run the fake emulator through the real runner, installed under `Emulators ü 日本\Fake Emu\Fake Emu ü.exe`, with a ROM named `Sonic & Knuckles {x} (100%) ü 日本 😀.md` in `Sub Folder é`. They check every placeholder, the empty argument, embedded quotes, trailing backslashes, tabs, `{{`/`}}`, `& ^ | < > ! % $`, and the working folder, through both runners. Quoting is also checked against `CommandLineToArgvW`.
    - They also cover the lifecycle events, exit codes and durations; quick non-zero exits; missing executable, ROM and core; a file that isn't a program; stub launchers (a job still running after the stub exits); per-game and per-launch emulator choice; an unknown override; cancellation; play count, time and last played over two sessions; and crash-orphaned sessions.
    - `tools/launch-smoke.ps1` passes headless in the editor run (.NET 10.0.12) and in the export (.NET 8.0.31). So Microsoft.Data.Sqlite's native library loads in both; M2 had left that for M5.
  - **Performance** ([perf/m3-launching.md](perf/m3-launching.md)): the committed build's start-up is 135.5 ms against 129.1 ms for M2 in the same session (overlapping ranges), with the same frames and 216 B of main-thread allocation. Two problems were found and fixed on the way:
    - building the controller at boot cost 10–24 ms, so it's built on first use
    - an always-on `_Input` allocated about 1.9 KB per frame from the Deck's joypad events, so input processing is on only while input is being swallowed
  - **Moved to M5:** evicting textures during a game, the input router honouring `IsInputBlocked`, and building the controller in the warm-up.
- **2026-09-28: M5 3D navigation, closed.**
  - **What was added:**
    - Core: `GameRow` carries the cover's aspect, size and time, and `GameDetails` the `metadata` row. `UserMedia` indexes the user's art in `ConfigDir/media/<system>/<kind>/` (migration 0002: `media.size_bytes`, `mtime_ms`); `ImageHeaders` reads PNG, JPEG and WebP sizes from headers; `TextureDerivatives` names derivatives. The template ids are `dvd_case`, `jewel_case`, `cartridge_box`, `clamshell` and `umd_case` (Saturn now uses the jewel case, PSP the UMD case). Bench report format 2 (scenario, options, library, scroll, textures, memory); debug arguments `--bench-scenario`, `--bench-system`, `--bench-scroll-seconds`, `--no-textures`, `--render-scale`, `--upscaler`, `--upload-cap`, `--start-system`, `--start-index` and `--nav-script`.
    - Models: `BoxTemplateGenerator`, a `[Tool]` Godot script that builds the five templates and a generic system model from real case sizes and exports them with `GLTFDocument` (deterministic; about 220 triangles each). `BuiltInModelTests` checks them against A7.
    - App: off-thread boot (`AppServices`, `MainThreadQueue`); `ItemGrid` (MultiMesh per template, shared cover array, title atlas, focus animation, cover fades); `TextureStreamer`; the item shader (art crop and fade, generated spine and back, titles, opaque fade into the background); `Navigator` (screens, transitions, focus memory, favourites, rescans, launching); `NavInput`; `InfoOverlay`; `ScrollBench`. `project.godot` uses the Mobile renderer; the export bakes shaders; Godot's staging buffer is capped at 16 MB.
    - Tools: `tools/synthetic-library` (20 systems, 14,215 games, covers and derivatives hardlinked from the M1 spike library); `tools/bench-summary.py`; `bench-export.ps1` takes `-AppArgs` and `-TimeoutSeconds`, exports with a rendering device, and its `-Fullscreen` option works again (it had been passing one mangled argument).
  - **Verification:** `dotnet build`: 0 warnings. 259 tests pass (217 at M3). `verify.ps1` passes, and the launch smoke test passes on the export. Captures of both grids, every template, the focus state, spine and back, the transition and the real library were reviewed. `--nav-script` checked focus memory (re-entering a system restores its last game), letter jumps, page, first and last, back, and adding a favourite that then shows in Favourites.
  - **Results** (export, Deck docked; [perf/m5-navigation.md](perf/m5-navigation.md)):
    - Start-up of our code: 340 ms (synthetic, 14,215 games), 338 ms (real, 9,422 games); 359 ms for the committed build; 689–818 ms fullscreen at 2560×1440. Cold, with the shader baker: 1.2–1.4 s (2.3–2.4 s without).
    - 60 s scroll of 10,000 games, committed build: mean 16.68 ms, 100% textured (visible grid in 13–20 ms), 0 hitches and 0 frames over 2× in both runs, main thread 64 B, working set 357 MB windowed (447 MB fullscreen). p99 about 21 ms, the same as the no-texture control.
  - **Found and fixed:** a full Latin-1 glyph warm-up (150–220 ms frame, +130 MB; now ASCII, a third a frame); title atlases at 3× their pixel size in GPU memory (now smaller); the first upload and pipeline compile after interactive (now before it); 2.2 KB allocated per cover on the workers (now one string); `ConcurrentStack` allocating on the main thread; a binding window with one row of lookahead (77% textured); the fullscreen working set (staging buffer).
  - **Moved:** see M5 above.
- **2026-09-28: M4 scraping and the media pipeline, closed.** The live scrape needs the owner's credentials ([manual-tests.md](manual-tests.md#m4-a-live-scrape)).
  - **Research first** (the current docs of ScreenScraper's Web API v2, SteamGridDB's API v2 and IGDB's API v4 with Twitch's client-credentials flow). What contradicted the architecture doc, and what was decided with the owner:
    - The BC7 encoder wasn't chosen yet (SPIKE_RESULTS.md R1). The owner approved BCnEncoder.Net; measured at about 10 s a cover, it was replaced by our own (below).
    - ScreenScraper's rules want a hash with every lookup, not a file name alone. The owner chose name and size always, plus hashes for files up to 64 MB.
    - ScreenScraper echoes its credentials in `header.commandRequested` as well as in media URLs, and has per-minute and "not found" quotas besides threads and the daily quota.
    - Only ScreenScraper has back, spine and box texture. SteamGridDB has community capsule art and no metadata. IGDB has no logos, three different ratings, and tokens that can't be refreshed (25 per application).
    - The portable layout would have mixed scraped media with the user's art (`media/` in one folder), so scraped files moved under `scraped/`.
  - **What was added:**
    - `Scraping`: `IScraper` with capability maps; `ScreenScraperScraper` (lookup by name, size, `romtype` and hashes; title search with a name check; the account's limits from `ssuser`; quota codes 430 and 431 rest it until French midnight), `IgdbScraper` (Apicalypse search limited to the system's `igdb_platforms`; `TwitchAppToken` cached on disk and renewed a day before expiry or on a 401), `SteamGridDbScraper` (autocomplete search; case-shaped grids first; heroes and logos); `ProviderGate` and `ScraperHttp` (concurrency, per-second and per-minute limits, pauses, exponential backoff with Retry-After, gates shut on quota or refused credentials); `ScrapeMerge` (the provider, then fallbacks, for what's missing); `ScrapeService` (operations, a persistent queue in userdata.db, events, pause and resume, cancel, clear); `ScrapedResponses` and `ScrapedRestore` (saved, redacted responses re-parsed offline when a scan adds a game); `ProviderAccounts` (secrets.toml and `ODYSSEY_*`); `TitleMatcher`.
    - `Media`: `MediaStore` (atomic, deterministic scraped media); `Bc7Encoder` (modes 6 and 1) and `Bc7DdsWriter`; `DerivativeBaker` and `DerivativeService` (below-normal thread; bake missing; prune stale). `Platform/Windows/WicImageDecoder`. `Scanning/RomHasher`. `Diagnostics/Redactor` and `ILog`.
    - Schema: library migration 0003 (`metadata.title`, `scrape_state`), userdata migration 0002 (metadata override columns, `scrape_batches`, `scrape_jobs`). `GameDetails` shows the user's overrides over scraped values and carries the scrape status; `SetMetadataOverrideAsync`.
    - Config: `[scraping] provider`, `fallback`, `media` and `hash_limit_mb` (replacing `cover_sources`); `igdb_platforms` for every built-in system.
    - App: missing derivatives are baked after the background scans (not in benches).
    - `tools/scrape-cli` (`odyssey-scrape`): `providers`, `game`, `system`, `missing`, `clear`, `show`, `resume`, `bake`, `scan`, `ss-systems`.
  - **Verification:** `dotnet build`: 0 warnings. 321 tests pass (259 at M5) on three consecutive runs, including 24 service tests over a fake HTTP handler and recorded fixtures (matching by name, size and hash; title search; fallback order and capability maps; missing credentials; IGDB token caching, refusal and expiry; 429 with Retry-After; 5xx backoff; used-up quotas; the account's thread limit; resume after a stop; cancel; the "missing" selection; overrides surviving re-scrapes; stored and manual matches; offline rebuild; clearing; no credential anywhere), and a check that 3,000 BC7 blocks decode (by BCnEncoder.Net) with exactly the error our encoder predicted. A capture shows a real cover baked by the console tool on a box in the grid ([perf/m4/real-cover-bc7.png](perf/m4/real-cover-bc7.png)).
  - **Results** ([perf/m4-scraping.md](perf/m4-scraping.md)): BC7 encoding takes about 0.44 s a real cover with mips (BCnEncoder.Net about 10 s) at 40.0 dB on real Mega Drive box art (BCnEncoder.Net 36.9–40.1 dB on the same covers). An A/B against the M5 build in one session: scroll hitches 1/2/1 against 3/0/0, none over 2× in either, p99 20.2–21.2 against 20.2–21.4 ms, 64 B of main-thread allocation in both, start-up of our code 354 against 375 ms.
  - **Not done:** the live 50-game scrape (the owner's credentials; the `systemesListe.php` check was done 2026-10-03); ReadyToRun (the owner's approval); scrolling while the baker runs isn't benched.
- **2026-09-29: M6 part 1, the theme system and media binding.**
  - **What was added:**
    - Core `Theming`: `ThemeLoader` (manifests from text and a source name, validated like config, with file:line:column:key diagnostics; bad look blocks fall back to the built-in theme's, bad templates are left out, bad chains fall back to the default chain), `ThemeCatalog` (user themes in `ConfigDir/themes/<id>/`, the active one, the built-in `memory-card` as the last resort), `ModelResolver` (each system's model candidates for its games and its card in A7's precedence, with its look and colour), `SlotChain` and `MediaSlots` (the slots, their standard texture sizes, and allocation-free fallback resolution). `Models/GlbInfo` (a `.glb`'s material names from its JSON chunk). `Config/TomlValidator` (typed reads with diagnostics, shared with `ConfigLoader`'s suggestions).
    - Core elsewhere: `game_model` is now the user's choice of a template id (the built-in systems.toml no longer sets it; `ConfigLoader.GameModels` is gone); the scanner indexes per-game models (`ConfigDir/models/games/`, media kind `model`); `ILibrary.GetGameMediaAsync`; `LibraryService.MediaChanged` (rescans, scrapes, clears, rebuilds, bakes); derivatives for every image kind; debug arguments `--theme` and `--no-overlay`, and nav-script steps `theme` and `rescan`; bench report options `theme` and `media_slots`.
    - The built-in theme, `godot/themes/memory-card/`: the M5 boxes and generic card (now exported as the `.glb` files themselves), a colour, template and look (background and three lights) for each of the 14 built-in systems. The test theme, `tests/themes/slot-showcase/`: a tall case with cover, screenshot and spine slots (its screenshot material carries an authored test card), a tile card, two lights and a PS2 look; both generated by `BoxTemplateGenerator`.
    - App: `ModelLoader`, `ModelConverter` and `ItemTemplate` (every `.glb` parsed and converted on a worker, fitted to the spec, rejected without a cover), replacing `TemplateLibrary`; `ThemePlan` and `ThemeRuntime`; `LookStage` (cross-fades between looks); `SlotLayout`; `TextureStreamer` with slot channels (512² for covers, 256² from each derivative's mip 1 for every other slot, arrays built on a worker); `ItemGrid` with materials shared between templates with the same authored textures, a slot-state texture, fallback chains, `RefreshItem` and templates added at run time (per-game models); the item shader's media slots, authored textures and `generated` faces; the navigator's theme switching (T or Menu), per-system looks, media rebinding and per-game models.
    - Tools: `synthetic-library` takes `--others` and `--slots`.
  - **Verification:** `dotnet build`: 0 warnings. 368 tests pass (321 at M4), including 47 new ones for manifests, catalogues, precedence, fallback chains, slot media queries, model indexing and `MediaChanged`. `verify.ps1` passes. Captures of both themes, a run-time switch, art added and removed while running (rebound in place), a per-game model, and both themes' corners were reviewed ([perf/m6/captures.jpg](perf/m6/captures.jpg)).
  - **Results** ([perf/m6-themes.md](perf/m6-themes.md); 3,000 games, export, Deck docked): start-up of our code 347 ms (M4: 332 ms on the same library); scroll with three slots streaming: 0 hitches and 0 frames over 2× in every final run (the no-texture control had up to 3 and 2), 100% textured, visible grid in 14–20 ms, 64 B of main-thread allocation; fullscreen 2560×1440: 1 hitch in 2 runs, 0 over 2×; working set 420–428 MB (peak 450), fullscreen 425 MB; pool 32.8 MB (three slots).
  - **Found and fixed:** bursts of whole-row uploads made single uploads take 14–31 ms (so M4's frames over 2×): the cap is now 4 cover-sized uploads a frame, and the maximum is 1.1–1.7 ms; the theme on the boot's critical path (+105 ms at first): resolved alongside the library, with the look and games grid built in `_Ready` and the models parsed in parallel on workers (Godot's threaded loader took about 25 ms a model, one after another); a headless run crashing when `--quit-after` shut the engine while the boot task read `res://` (headless runs resolve no theme).
  - **Not done:** part 2 (above); the working set is 70 MB above M4's for reasons not yet found (neither the slot arrays nor the materials); corner colours are within 2/255 on Mobile, exact on Forward+.
- **2026-09-30: M6 part 2, user models and theme authoring. M6 closed.**
  - **What was added:**
    - Core `Models`:
      - `GlbFile`: a GLB's JSON (mutable) and binary chunk, read and written.
      - `ModelInspector`: checks every index, range, node and image without Godot; counts triangles, materials, textures, joints and morph targets against `ModelBudget` for its `ModelKind`; finds the slots and the clips (`ModelClips`).
      - `ModelProcessor`: scales textures over the budget's side down (WIC, then `Media/PngEncoder`) and repacks the file.
      - `ModelCache`: `CacheDir/models/`, with its reports, a rejection remembered too.
      - `ModelLog`: `DataDir/logs/models.log`.
      - `ObjConverter`, through `GltfBuilder`: OBJ, MTL and textures from a zip or a folder, to GLB.
      - `ModelImportService`: import, remove, and the current model's report.
    - Core elsewhere: `LibraryService.RefreshUserMediaAsync`; clearing a game removes its model and its cached copy; a game template needs no `cover`.
    - App:
      - `ModelLoader` loads user models through the cache (a rejection is logged, and the next model in line is used), and adopts finished loads within 2 ms a frame.
      - `ModelConverter` decodes base colour images itself with mipmaps, multiplies in vertex colours, and keeps a model's node tree when it has clips (clips renamed to their canonical names, with a generated `_rest` clip). It disposes every Godot wrapper it reads.
      - `ItemGrid` draws per-game models on per-cell `MeshInstance3D`s, and clips on pooled copies of a model's node tree (every cell for an idle clip; the focused cell for focused and launch clips, swapping back to the MultiMesh once it's at rest). The procedural sway and spin only run without a clip, and the launch waits for the launch clip (at most 2 s).
      - The item shader's `node_custom` instance uniform carries the per-cell data for nodes.
      - The scroll bench waits for a list's per-game models.
    - Content:
      - the sample theme `samples/themes/retro-tv/`: a CRT television game template (screenshot screen, logo or printed title on its stand, focused and launch clips) and a console system model (idle and focused clips), generated by `RetroTvBuilder`
      - `docs/THEMING.md`
    - Tools:
      - `odyssey-scrape import-model`, `remove-model`, `inspect-model` and `models-log`
      - `synthetic-library --models=<n>`
  - **Verification:** `dotnet build`: 0 warnings. 427 tests pass (368 at part 1). The 59 new ones cover the model fixtures (in budget, over, more than 2× over), 15 kinds of broken file, clip names, every committed model in budget, texture scaling, OBJ conversion, the cache (processed once, again when the file changes, rejections remembered), the log, import, removal, and clearing. `verify.ps1` passes. The console commands were run end to end in a scratch user folder: a `.glb` and an OBJ zip imported, a bad file rejected and logged, a model removed, a game cleared. Captures of the sample theme (both grids, a clip, the launch clip) and of per-game models beside batched items were reviewed ([perf/m6/part2/captures.jpg](perf/m6/part2/captures.jpg)).
  - **Results** ([perf/m6-models.md](perf/m6-models.md); export, Deck docked, 300 per-game models in 3,000 games):
    - scroll: 0–1 hitches (the control's 0–2), 0 frames over 2×, 100% textured, the visible grid in 14–18 ms, 64 B on the main thread, GPU 1.28–1.36 ms (part 1: 1.67–1.69)
    - working set 512–515 MB (part 1: 548–558)
    - start-up of our code 376 ms (part 1: 339 ms, the difference first-call JIT)
    - the sample theme: 0–1 hitches and 64 B
  - **Found and fixed:**
    - Godot wrappers holding each model's parsed state and meshes until finalised (20–40 MB)
    - the sample theme's node trees first copied mid-scroll (4.8 KB on the main thread)
    - Godot converting a `Color` given to an instance uniform from sRGB to linear, which scrambled cells and colours
    - `GltfState.GetSceneNode` returning freed nodes at run time
    - the runtime importer's textures having no mipmaps
    - the runtime glTF generator handing back meshes already on the GPU, so models with clips were first drawn without their slots
  - **Not done:** see M6 above (streaming per-game models, the rest of material remapping, the LRU cache and full-resolution art, ReadyToRun, the owner's manual test).
- **2026-09-30: M7 part 1, the shared UI components and the main settings screen.**
  - **What was added:**
    - Core `Config`: `TomlEditor` (edits over Tomlyn's syntax tree: values replaced keeping their comments, keys added at the end of their table or in a new one, keys removed, dotted keys, comment-only files, line endings); `ConfigWriter` (only changed values, a default removed unless its line has a comment, validated by loading the edited files, written atomically, a byte order mark kept; credentials to `secrets.toml` only); `ConfigInput`.
    - Core `Files`: `DirectoryListing`, `FileFilter`, `PathInput`, `LetterJump`, `NaturalComparer`, `PickerHistory`.
    - Core `Platform`: `IFileLocations`, with `WindowsFileLocations` (drives, mapped shares, volume labels, known folders) and the `PortableFileLocations` stub.
    - Core `Scraping`: `IScraper.TestConnectionAsync` for the three providers, `ScrapeService.TestConnectionAsync` and `CountMissingAsync`; `ProviderAccounts.SourceOf` (the file or an `ODYSSEY_*` variable) and `EnvironmentVariable`.
    - Debug arguments `--open` and `--open-path`, and nav-script steps `menu`, `x`, `click`, `scroll` and `type` (the last three send real mouse and keyboard events).
    - App `Ui`: `UiLayer`, `UiPanel`, `ListPanel`, `SettingRow`, `ChoicePanel`, `ConfirmDialog`, `OnScreenKeyboard` and `TextField`, `FilePicker` and `VirtualList`, `BackgroundJobs` and `JobsHud`, `UiStyle`, `UiContext`.
    - App `Settings`: `SettingsController`, `LibraryJobs`, and the pages (`SettingsHome`, `RomFoldersPage`, `SystemPage`, `EmulatorsPage`, `ScrapingPage`, `FallbackPage`, `ProviderPage`).
    - App elsewhere: `NavInput` with a keyboard and a gamepad action per command, plus Menu and X (Godot's `ui_*` navigation emptied); the navigator opens the settings, ignores input while they're open, and rescans through `LibraryJobs`; `AppServices.ApplyConfig` and `LaunchController.ApplyConfig`.
  - **Verification:** `dotnet build`: 0 warnings. 477 tests pass (427 at M6 part 2). The 50 new ones cover the editor's round trips (comments, blank lines, line endings, dotted keys, inline tables, arrays of tables, quoting, comment-only files), only changed values, refusals (an unknown emulator, a syntax error), secrets written to `secrets.toml` alone and never quoted, a byte order mark, listing, filtering and sorting, 3,000 files, hidden entries, the reasons a folder can't be listed, typed paths, going up, letter jumps, the history, the drive listing, the connection tests over recorded fixtures (plus one for `ssinfraInfos.php`, written from ScreenScraper's API documentation as it hasn't been recorded), and the missing count. `verify.ps1` passes. Every screen and component was captured and reviewed ([perf/m7/captures.jpg](perf/m7/captures.jpg)), including the pickers on a folder of 5,000 images and 300 folders, the NAS share, and shares that are slow or unreachable; saves made in the app were checked in the files.
  - **Results** ([perf/m7-settings.md](perf/m7-settings.md); export, Deck docked, 3,000 games, the same session as M6 part 2's commit): scroll 0 hitches and 0 frames over 2× in every run, 100% textured, 64 B on the main thread, working set 425–426 MB, all the same as before; start-up of our code 446 ms median (before: 517 ms).
  - **Found and fixed:** a page showing through the page over it; the grid's overlay and the progress cards beside the settings panel; a new `secrets.toml` with its table above its header comment (Tomlyn keeps a comment-only file's text as the document's trailing trivia); a doubled blank line before a new table; an empty picker after B while its first folder was still opening; a progress card running off the screen.
  - **Not done:** part 2 (above); the owner's manual test; the app doesn't resume a scrape batch left unfinished when it closed (`odyssey-scrape resume` does).
- **2026-10-01: M7 part 2, the item options panels. M7 closed.**
  - **What was added:**
    - Core `Library`: `GetGameMediaInfoAsync` (a game's media with their sources), `GetMetadataEditAsync` (scraped values and the user's overrides apart), `MetadataInput` (titles and fields, UK dates, ratings).
    - Core `Media`: `UserArtService` (the user's own image per slot: copied to the game's ROM name, baked, indexed; removed with the scraped image restored).
    - Core `Models`: `ModelImportService` imports, removes and reports a system's own card and game template.
    - Core `Scraping`: `ScrapeService.CountSystemAsync`; `ScrapedRestore.RestoreMedia`.
    - App `Options`: `ItemOptions`, `GameOptionsPanel`, `GameMetadataPanel`, `GameMediaPanel`; `Ui/Thumbnails` (shared with the image picker).
    - App elsewhere: `SystemPage` gains models and "scrape this system" (and opens with X on a system); `LibraryJobs` scrapes a system or a game, clears a game and raises `GamesUpdated`; the navigator opens the options on X (O or the menu key on a keyboard), renames games in place after scrapes and edits, and reloads the theme after a system's model changes; `RefreshItem` sets the cell's title; `ThemeRuntime` says which model a system uses.
  - **Verification:** `dotnet build`: 0 warnings. 523 tests pass (477 at part 1). The 46 new ones cover the user's images (set, replaced in another format, refused files, removal restoring the scraped image or leaving none, a shared file left alone, a rebuild keeping them), typed metadata (dates in every accepted form and rejected ones, ratings, lengths, single lines), the editing view (scraped and user values apart, sources), a system's card and template (imported where the theme resolver looks, held to their budgets, removed), and the system scrape count. `verify.ps1` passes. Every panel and dialog was captured and reviewed, with changes checked in the grid in the same run ([perf/m7-items.md](perf/m7-items.md#captures)).
  - **Results** ([perf/m7-items.md](perf/m7-items.md); export, Deck docked, 3,000 games, the same session as part 1's commit): scroll 0–1 hitches and 0 frames over 2× (before: 0–2 and 0), 100% textured, 64 B on the main thread, GPU 1.35–1.37 ms, working set 425–426 MB: all as before; start-up of our code 411 ms median (before: 375 ms, overlapping ranges).
  - **Found and fixed:** switching away from a theme whose models have clips leaked their node trees (since M6 part 2); "scrape this game" without credentials named one provider only.
  - **Not done:** see M7 above (manual matching, a video slot, scraping labels, resuming batches at start-up, the owner's manual test).
- **2026-10-01: the ES-DE catalogue** (outside the milestones: the owner asked for ES-DE's systems and emulators).
  - **What was added:**
    - 150 systems and about 450 emulator profiles in `Defaults/systems.toml` and `Defaults/emulators.toml`, converted from ES-DE 3.5.0's `es_systems.xml` and `es_find_rules.xml` (ARCHITECTURE.md A5, "The ES-DE catalogue"); regional twins are aliases; the original 14 systems keep their defaults and gain ES-DE's other emulators as alternatives; the built-in theme gives each a colour and a box.
    - `run_file` profiles and `LaunchPlan.RunFile`: shortcuts, scripts and programs as games, with no cmd.exe command line (`WindowsProcessRunner`: programs directly, batch files as `cmd.exe /d /s /c ""path""`, shortcuts through `ShellExecuteEx` into the game's job).
    - `[display] hide_empty_systems` (default on): systems with no games have no card; install warnings cover only the default emulators of systems with games (`ConfigSources.CheckInstallsFor`, run after `interactive`); the Emulators page lists only those systems' profiles.
    - `TomlFast`, which reads the built-in defaults and theme (Tomlyn took about 50 ms for the catalogue).
  - **Verification:** `dotnet build`: 0 warnings. 567 tests pass (550 before the new ones: `TomlFastTests` compares its tree with Tomlyn's for every shipped file; `RunFileTests` runs a batch file named `Sonic & copy NUL pwned.txt & Knuckles (Zone) ^ 100 ! 'n'.bat`, a program and a `.lnk`; the catalogue's rules, the hide setting and the install-check filter). `verify.ps1` passes. Captures of the grid (only systems with games) and the settings were reviewed. Boot: [perf/catalogue.md](perf/catalogue.md) (our start-up 471 → 387 ms median, within the noise; config warm 2.1 → 9–11 ms).
  - **Found and fixed:** a plain `CreateProcess` of `Sonic & Knuckles.bat` runs `Knuckles.bat` as a second command (the tests showed it), so batch files go through an explicit `cmd.exe /d /s /c`; `tools/synthetic-library` generated games for every built-in system, and now only for its 20.
  - **Not done:** `igdb_platforms` for the catalogue systems are from memory, unverified (`screenscraper_id` was checked on 2026-10-03); ES-DE's `%INJECT%` files aren't supported, so psvita (Vita3K), PS3 and PS4 game serials, 3dSen and Linux Loader are left out; a real emulator for each catalogue system, and a real `.lnk` and `.bat` launch with the focus handover, are the owner's manual test ([manual-tests.md](manual-tests.md)).
- **2026-10-01: Windows and Steam games** (outside the milestones: the owner asked for them).
  - **What was added:**
    - The `windows` and `steam` systems (ES-DE's ids and folders): shortcuts, batch files and internet shortcuts, run by `run-file`, with a colour and DVD cases in the built-in theme (ARCHITECTURE.md A5, "Windows and Steam games").
    - Core `Launching`: `SteamShortcut` reads a Steam game's app id from its `.url`; `SteamGame` follows the game through the Steam client's state (running, ended, never started, updating); `LaunchService` hands Steam shortcuts to Steam (`LaunchPlan.Detached`), fails before starting when Steam isn't installed, and reports a game Steam never started as `LaunchFailure.NotStarted`, not a play (`ProcessOutcome.NotStarted`).
    - Core `Platform`: `ISteamClient` and `WindowsSteamClient` (the registry Steam writes); both runners open a `Detached` plan without following it.
  - **Verification:** `dotnet build`: 0 warnings. 610 tests pass (567 before). The 43 new ones cover reading app ids (the shortcut Steam writes, each URL form, non-Steam game ids, other stores, other sections, oversized files), `SteamGame` on a clock its polls move (followed to its end, a one-poll gap, the app's flag alone, a stale flag, a game already running, no client, the timeout and its three messages, updates not counted, terminate, dispose, an unreadable client), the launch service end to end with the library (handed to Steam and counted as a play, a Steam shortcut in `windows`, never started and not a play, Steam not installed, other shortcuts unchanged, no client), the built-in systems and their scan, and the Windows runner opening a detached shortcut without following it. `verify.ps1` passes. A headless `--launch=windows/Hello & World.bat` ran the script through the app; captures of the systems grid (Steam and Windows cards) and Steam's games grid were reviewed. The registry keys were checked on the owner's PC (read only), where an app's `Running` flag was set with nothing running.
  - **Not done:** a real Steam launch with the focus handover is the owner's manual test ([manual-tests.md](manual-tests.md#windows-and-steam-games)); scraping doesn't use the app id (the Steam store provider, added later the same day, finds games by title instead); non-Steam games added to Steam, and other stores' shortcuts (Epic), aren't followed; no Steam client on Linux yet.
- **2026-10-01: scraped media kinds** (outside the milestones: the owner asked for them).
  - **What was added:**
    - ScreenScraper's support texture (`support-texture`) fills the `label` slot, and `video` is a new media kind (`video-normalized` first, then `video`), saved as an MP4 by `MediaStore` (`VideoFormats`) with no size, derivative or slot; the back, spine, screenshot, wheel (logo) and fan art (hero) were already mapped. Box textures aren't scraped any more: an old `box_texture` in `[scraping] media` is a warning and left out.
    - `[scraping] media` defaults to cover, back, spine, screenshot and logo, so fan art, support textures and videos are off.
    - App `Settings`: `ScrapeMediaPage` (Scraping, then Media to scrape) turns each kind on or off, saying which providers have it.
    - `ScraperHttp` times each attempt itself, after the gate: 30 s, 5 minutes for a video.
  - **Verification:** `dotnet build`: 0 warnings. 613 tests pass (610 before; the 3 new ones cover every scrapable kind from ScreenScraper's preferred types with no box texture, the video surviving a rebuild and going with a clear; `box_texture` left out with a warning; `MediaStore` refusing a non-MP4 video and a non-image cover). The ScreenScraper fixture gained the new types. Captures of the Media page and the Scraping page, before and after turning video on, were reviewed.
  - **Found and fixed:** a settings page rebuilt after a save (the Fallbacks page too) scrolled to its top, away from the focused row.
  - **Not done:** ScreenScraper's names for the new types are from its documentation, not a recorded response: the owner's manual test checks them live ([manual-tests.md](manual-tests.md#scraped-media-kinds)); nothing plays a video yet, and there's no video in the game's Images panel.
- **2026-10-01: the Steam store provider** (outside the milestones: the owner asked for Steam's official art, found without a game's app id).
  - **What was added:**
    - Core `Scraping`: `SteamStoreScraper` (`"steam"`), on Steam's keyless Web API. A lookup is one `IStoreQueryService/SearchSuggestions` request (games only, with each hit's assets, basic info, release, reviews and screenshots), matched by `TitleMatcher`; a stored match is fetched by app id with `IStoreBrowseService/GetItems`. It supplies the cover (the 2x library capsule), hero, logo (`logo.png`, checked with a HEAD request first, as the API doesn't list it) and first screenshot, and the title, description, release date, developer, publisher and rating. Two gates: 2 requests in flight and 1 a second for the API, 4 in flight for images. It's in the rebuild (`ScrapedResponses`, `ScrapedRestore`) and the connection test.
    - Config: `"steam"` is a provider id, opt-in (the default order is unchanged); the system key `steam_store`, true on `windows` and `steam` only.
    - App `Settings`: the Steam store on the Scraping page (the "Credentials" section is now "Providers") and the Media page; its own page says no credentials are needed and keeps Test connection.
    - The research behind it is in ARCHITECTURE.md's decisions log: SteamGridDB's API has no official art, and the Steam-client routes need app ids or a key.
  - **Verification:** `dotnet build`: 0 warnings. 624 tests pass (615 before). The 9 new ones run on recorded, keyless responses: parsing hashed and bare file names, the 2x art first, the date, rating and decoded description, and the logo only once found; the closest name chosen over a Steam search's look-alikes; the language; `steam_store` per system and a non-boolean one refused; a Portal 2 shortcut naming another app id still scraped as Portal 2 by title, then rebuilt with the network off; a Mega Drive game never sent to Steam; a game with no Steam logo taking SteamGridDB's; a stored match re-fetched by id, then searched for again once Steam no longer knows it; the connection test. `tools/verify.ps1` passed. `odyssey-scrape providers` lists the Steam store as ready with no credentials. Captures of the Scraping page (the Steam store chosen as the default provider) and the Steam store's page were reviewed.
  - **Not done:** a live scrape is the owner's manual test ([manual-tests.md](manual-tests.md#steam-store-scraping)); a game Steam no longer sells isn't found by the search (a full app list needs a Steam Web API key, and Steam's own client protocol needs SteamKit2); titles that differ from Steam's beyond a subtitle ("Rainbow Six Siege" against "Tom Clancy's Rainbow Six Siege") wait for manual matching (`SearchAsync` is ready); no genre or players from Steam.
- **2026-10-01: manual matching** (moved out of M7; the owner asked for it on "scrape this game").
  - **What was added:**
    - Core `Scraping`: `ScrapeService.SearchMatchesAsync` (every provider searched at once for the game's title, the user's or the file name's, or a typed name; each one's results closest name first, with its current match, or why it couldn't be searched) and `ScrapeGameWithMatchAsync` (the chosen result saved as a manual match, then the game scraped in a batch of kind `manual`); a game's manual matches are asked first, the latest choice first, in every scrape, and merged first by the rebuild's restore (`ScrapeStore.ManualOrders`); `ScrapeStore.SaveReplacing` (what a re-matched provider had brought in and doesn't bring again goes: its old match, log, scraped media and their files, and metadata only it supplied); a game's manual match is asked even when `[scraping]` doesn't name its provider.
    - App `Options`: `GameMatchPanel`, opened by "scrape this game": a section per provider with its results, its current match marked; A on a result scrapes with it; X searches for another name. `LibraryJobs.SearchMatchesAsync`, and `ScrapeGame` with the chosen result.
    - `--open=match`: the panel over made-up results, for captures.
  - **Verification:** `dotnet build`: 0 warnings. 633 tests pass (624 before). The 9 new ones (`ManualMatchTests`, on the recorded fixtures) cover the search (every provider at once, ranked by name, HTML decoded, the Steam store saying why it can't search a Mega Drive game, nothing fetched or written), the default and typed search names and the current match, a provider without credentials and one whose search fails while the others answer, the chosen result fetched by id and surviving a rebuild, the chosen game's data first with the others filling in (and the same after a rebuild, and the latest choice leading), a corrected match leaving none of the wrong game's art, a failing provider keeping what it had, a provider outside the order used when chosen, and bad choices refused. Captures of the panel (`--open=match`, and A on a result sending it to the scrape) were reviewed. Not performance-sensitive: nothing runs per frame, and the panel only exists while it's open.
  - **Not done:** a live search and scrape with your credentials is the owner's manual test ([manual-tests.md](manual-tests.md#manual-matching)); batch scrapes ("scrape this system", "scrape all missing") still match automatically; the search showed names and years only, not cover thumbnails (added on 2026-10-07, below).
- **2026-10-02: status indicators** (outside the milestones: the owner asked for them).
  - **What was added:**
    - Core `Platform`: `IDeviceStatus` (the battery and the network; the bar and battery-icon levels), `WindowsDeviceStatus` (`GetSystemPowerStatus`, `GetIfTable2` with `GetBestInterface`, and the WLAN service's signal quality), `PortableDeviceStatus` (Linux: the network only), and `DeviceStatusMonitor` (polled every 10 s and on a network change, raised only on a change, paused while a game runs).
    - Config: `[ui] show_clock`, `show_battery` and `show_network`, all on by default.
    - App: `Screens/StatusBar`, top right, above the settings screens: the network (Wi-Fi with its bars, a cable, or disconnected), the battery's charge (only on a device with one) and the time (Windows' short-time format), with Lucide icons (`godot/icons/status/`). Whatever is shown sits together against the right edge. The settings screen's new UI section turns each one on or off, live. The overlay's title stops short of them; "Favourite" and the job cards moved under them.
    - `--fake-status`, for captures.
  - **Verification:**
    - `dotnet build`: 0 warnings. 686 tests pass. The new tests cover the `[ui]` defaults, values, a wrong type and an unknown key; writing a `[ui]` key and removing it again; the bar and battery-icon levels; the monitor reporting only changes, nothing while paused, polling at once on start and on resume, and an unreadable state as unknown; `MIB_IF_ROW2`'s size and offsets, checked against .NET's own interface list on this PC; the Windows reads; and `--fake-status`.
    - Captures were reviewed: all three on, the games grid with "Favourite" under the indicators, every combination packed against the right edge (no clock; network only; no battery), weak Wi-Fi bars, the settings screen with the bar above it, a live toggle of the clock through `--nav-script`, 2564×1421 (sharp icons), and the real state on the Deck.
    - **Benches** (export, `artifacts/synthetic`, before and after in one session):
      - **Boot:** `app_startup_ms` 353 ms before, 363 ms after (medians of 5, within the session's noise).
      - **Boot frames:** hitches in 2 of 5 runs before and 1 of 5 after, all at frames 5–6, the glyph warm-up that was already there.
      - **Scroll** (3 runs each): 0 hitches; scroll p99 21.25–21.40 ms before, 21.39–21.50 ms after; main-thread allocation 64 B before, 96 B after (the clock's text, once a minute).
      - **A first version** built the bar in a warm-up step of its own, and that frame took 25–28 ms in every run: the time zone's and the time format's first use, and the monitor's first `System.Net.NetworkInformation` load. Those now run on the thread pool, and the nodes are made after the glyphs.
  - **Not done:**
    - On Linux, only the network is read (no battery, no Wi-Fi signal).
    - Themes can't style or move the indicators.
    - Watching them follow the real device (charger, Wi-Fi, sleep) is the owner's manual test ([manual-tests.md](manual-tests.md#status-indicators)).
- **2026-10-02: a game's details screen, and videos** (outside the milestones: the owner asked for them).
  - **What was added:**
    - Core `Media`: `IVideoDecoder` (`IVideoReader`: RGBA frames with their times, the size, pixel shape and length, and a seek; `IAudioReader`: interleaved float sound). Core `Platform`: `MediaFoundationVideoDecoder` and `MediaFoundation` (raw COM, as WIC is: a source reader per stream, the picture through the video processor to RGB, cropped to its aperture; the sound to float), `PlatformServices.CreateVideoDecoder` (none on Linux yet).
    - App `Screens`: `GameDetailsPanel` (Y on a game: the whole description, then every field; a card for the video, the front cover, the screenshot, then the other images) and `MediaViewer` (A on a card: full screen on black; left and right through the others; A pauses, plays and plays again). The overlay no longer shows a game's metadata, only its title, system and "Favourite"; a system's details stay.
    - App `Ui`: `VideoPlayback` (a decoding thread, frames in `Image`s of their own, the sound through an `AudioStreamGenerator`, timed by the sound played), `Thumbnails.LoadVideo` (a frame that isn't dark), `PanelPlacement.FullScreen`, `UiLayer.TopChanged` (the status indicators hide under a full-screen panel).
    - App `Navigation`: Y (or I) is `Secondary`, the game's details in the grid; the favourite is L3 (or F), in the grid and the details. The settings lists' second action is still Y (so I on the keyboard).
    - `--open=details`, and the nav script's `y` step (`favourite` is L3 now).
  - **Verification:**
    - `dotnet build`: 0 warnings. 703 tests: 699 pass. The 8 new ones: 7 `VideoDecoderTests` on MP4s that Media Foundation's own encoders write for the test (every frame in order, red over blue, the right way up and opaque; seeking to the start; a wrongly sized buffer refused without losing the frame; the sound as interleaved floats of the right length and level; no sound said; a broken and a missing file; the H.264 profile read from `avcC`), and `--open=details` with the `y` step. The 4 that fail are theme tests that still expect `dvd_case` as the built-in default template, which commit `e5b3a84` changed; they failed before this change too.
    - The owner's scraped videos (a copy of the export's user folder without its secrets): 57 of 72 play; 30 s of 360×480 decodes in about 1.5 s on one thread. The other 15 are H.264 4:4:4, which Windows can't decode, and they say so.
    - Captures were reviewed: the games grid's new hints, the details screen (fields, description, cards with a video's thumbnail and play mark), the description scrolled, the favourite added from the details and shown in the grid, an image full screen with its caption, a video playing (caption, then faded), a portrait arcade video at its own shape, and the 4:4:4 message.
    - **Benches** (export, `artifacts/synthetic`, scroll scenario, 3 runs each, before and after in one session): scroll p99 21.22–21.33 ms before, 21.19–21.51 ms after; hitches 0–1 before, 0–2 after (one run of each had a frame of about 50 ms); main-thread allocation 96 B in every run; start-up of our code 393 ms before and 387 ms after (medians). The synthetic library showed no covers in either build (0% textured), as it was before this change.
  - **Not done:**
    - H.264 4:4:4 videos don't play: a decoder of our own choosing (FFmpeg as a GDExtension) would play them, and is the owner's call.
    - On Linux, videos are listed but not played (no decoder yet).
    - The sound's sync with the picture, and a real pad's L3, are the owner's manual test ([manual-tests.md](manual-tests.md#a-games-details-and-videos)).
- **2026-10-02: an arcade cabinet template** (outside the milestones: the owner asked for it, from a 2D mock-up).
  - **What was added:**
    - App `Tools`: `ArcadeCabinetBuilder`, the top half of an upright cabinet (marquee, monitor tilted back in a framed bezel, a control panel with two joysticks and twelve buttons), exported by `BoxTemplateGenerator` to `godot/themes/memory-card/models/templates/arcade_cabinet.glb`: 1,402 triangles, three materials (`screenshot`, `label` and `case`, its colours from a palette texture).
    - The built-in theme: the `arcade_cabinet` template (`label = ["logo", "generated"]`), for Arcade, MAME, FinalBurn Neo, CPS (1, 2 and 3), Neo Geo, NAOMI (1, 2 and GD-ROM), Atomiswave, Model 2 and 3, ST-V, Triforce, Daphne, and the console and PC arcade systems.
    - The item shader and `ItemGrid`: a slot showing a logo draws it whole over its fallback (upright, or along a spine as before), where it used to crop it.
  - **Verification:**
    - `dotnet build`: 0 warnings. 705 tests: 701 pass. `BuiltInModelTests` checks the cabinet against the model spec (a built-in template now needs some slot, not a `cover`); `ThemeLoaderTests` lists it and checks its chain and the arcade systems. The 4 that fail are the theme tests that expect `dvd_case` as the default template, as before this change; the first of them also stops on six of the original systems having no `game_template` in the built-in theme (`gb`, `gbc`, `gba`, `snes`, `n64`, `saturn`), so its new checks don't run yet; what they check was confirmed against the manifest directly.
    - `odyssey-scrape inspect-model --kind=template`: accepted, within every budget, slots `label` and `screenshot`.
    - Captures were reviewed (a copy of the owner's arcade library with scraped art): the grid, focused on 3x3 Puzzle (as in the mock-up); games with no art (a printed title on the marquee, the switched-off screen); the Retro TV sample, whose plate now shows each logo whole; Windows's logo spines, unchanged.
    - **Benches:** [perf/arcade-cabinet.md](perf/arcade-cabinet.md). The box scroll is unchanged within noise; the cabinet costs 0.75 ms more GPU time than the box, and nothing on the CPU.
  - **Not done:**
    - A vertical game's screenshot (Pac-Man, most shooters) is centre-cropped to the 4:3 screen, showing its middle (fixed below: `fit`).
    - The two extra slot channels cost 16 MB of texture memory in every games grid, even with no arcade games: `SlotLayout` could be built from the templates the shown list uses, not the whole theme.
- **2026-10-02: the arcade cabinet's fixes, and fitting art whole** (the owner's requests after trying it).
  - **What was added:**
    - Core `Theming`: `[templates.<id>.fit]`, per slot `"crop"` (the default) or `"whole"` (`GameTemplate.WholeSlots`, `ShowsWhole`), validated like a chain (a bad value or slot is an error and the slot stays cropped; a slot the model lacks, a warning).
    - App: `ItemTemplate.ShowsWhole`; `ItemGrid` sets a "drawn whole" bit for such a slot (and a separate one for a logo); the item shader's logo branch is now `art_whole`, which draws a template's whole art with no margin and a logo as before.
    - The built-in theme: the cabinet's `screenshot = "whole"`, so tall games are pillarboxed on its switched-off screen.
    - The model: a 568 × 426 mm screen (was 480 × 360) in the same cabinet, with a thinner frame; the screen and marquee matte (roughness 0.9: glossy glass whited out the focused cabinet's screen, and middling roughness turned the bars grey); the side panels' lower part inside the control panel, well under its top and behind its front (their grey edges had shared the panel's front plane and stood just above its top, and flickered as the model moved).
  - **Verification:**
    - `dotnet build`: 0 warnings. 708 tests: 704 pass. The 3 new ones are `ThemeLoaderTests`: a fit read per slot, bad values and slots as errors at their keys with the slot left cropped, and a fit for a missing material as a warning; the built-in theme test also checks the cabinet's screen is fitted whole (though it still stops earlier on the known `dvd_case` failure; the same 4 fail as before).
    - `inspect-model --kind=template`: accepted, 1,402 triangles, as before. The other generated models are unchanged.
    - Captures were reviewed: tall games (1941, 1942, 1943, 19XX, 1945k III) pillarboxed on dark bars, wide ones filling the screen, the bigger screen, and the control panel's sides with no grey strips. The flicker itself can't show in a still: its cause, faces in or near the panel's planes, is gone.
    - **Benches:** [perf/arcade-cabinet.md](perf/arcade-cabinet.md#second-round-the-screen-fitted-whole-a-bigger-screen-no-flicker): the box unchanged, the cabinet 0.73 ms more GPU time than the box.
  - **Not done:** screenshots are fitted at their image's proportions, so one at an arcade board's native resolution (224 × 256 for 1942, shown on a 3:4 monitor) looks about 15% too wide; snapping a screen's art to 4:3 or 3:4 would fix that.
- **2026-10-02: layouts** (the owner's request): the systems as a grid, a carousel or one at a time, and the games as a grid, a carousel or a list with the focused game's model beside it; each grid's columns and rows automatic or set, and a system's own games grid size.
  - **What was added:**
    - Core `Config`: `[display] systems_layout`, `systems_columns`, `systems_rows`, `games_layout`, `games_columns` and `games_rows` (`DisplaySettings`, `SystemsLayout`, `GamesLayout`, `GridSize`), and a system's `games_columns` and `games_rows` (`SystemConfig`, `DisplaySettings.GamesGridFor`); a bad layout or size in settings.toml is an error and its default is used, a system's bad size a warning. `--layout` (`DebugOptions`, `LayoutOverride`), and the bench report's `options.layout`.
    - App: `GridLayout` and four shapes in `ItemGrid` (grid with set columns and rows, carousel, single, list), `Move(dx, dy)` and `PageStep`; `TitleList`, the list's titles in the overlay, following the games grid's scroll; the navigator lays each grid out from config (again when it's saved) and pages a list by its titles.
    - Settings: a Layout page (Look), and a system's own View, Columns and Rows on its page (each Default until set; Y goes back to it).
    - Later the same day (the owner's request): a system's own `games_layout` in systems.toml (unset follows `[display]`; a bad one warns), and its View row.
  - **Verification:**
    - `dotnet build`: 0 warnings. `tools/verify.ps1`: all checks pass, 715 tests; the new ones read the layouts, sizes and a system's own (and their errors and warnings), write and remove them through `ConfigWriter`, and parse `--layout`.
    - Captures were reviewed for every layout (systems: 3 × 2 grid, carousel, one at a time; PS2's games: 7 × 4, 5 and 1 column grids, carousel, list; the Layout page and a system's columns and rows after changing them with left and right): [perf/layouts/captures.jpg](perf/layouts/captures.jpg). Navigation was checked with `--nav-script` in each (left and right in a carousel and one at a time, up, down and a page in the list).
    - **Benches:** [perf/layouts.md](perf/layouts.md): the default grid's percentiles, GPU time, allocation (96 B), texturing (100%) and memory are unchanged; the carousel and the list hold the same pacing with a third less GPU time.
  - **Not done:**
    - Frames over 2× in the grid: 10 in 15 runs of the after build against 1 in 10 of the before build, single frames at random places with nothing new per frame and the same allocation and GC; leaving the list out didn't remove them, and the last after series was as clean as before. Unexplained; one more paired session (or PresentMon) should settle it.
    - The carousel and one at a time stop at the ends rather than wrapping round.
    - `artifacts/synthetic` streams nothing until its systems are rescanned (its media rows predate the media folder), so these benches used `synthetic-genbox`.
- **2026-10-03: sorting systems and games** (the owner's request): systems alphabetically, by manufacturer, by release year, or by manufacturer then year; games alphabetically, by last played, time played, date added or release date; each ascending or descending, alphabetical and ascending by default, and a system's own games sort and order. Favourites and Recently played stay first.
  - **What was added:**
    - Core `Config`: `[display] systems_sort`, `systems_sort_order`, `games_sort` and `games_sort_order` (`SystemSort`, `GameSort`, `SortOrder`, `SystemsOrdering`, `GamesOrdering`, `Sorts`), and a system's own `games_sort` and `games_sort_order` (`DisplaySettings.GamesSortFor`); a bad value in settings.toml is an error and its default is used, a system's a warning. The built-in settings.toml documents them.
    - Core `Library`: `SystemOrder` (the systems' comparer: what's missing last, ties by name) and `GetGamesAsync(system, ordering)` (A4 Grid queries).
    - Core `Data` and `Scanning`: migration 0005, `games.added_ms`, each ROM's creation time from the folder listing ("added"), updated when it changes; every system is rescanned once to fill it.
    - Defaults: a `year` for every console, handheld, computer and arcade board in the catalogue, and a manufacturer for 12 more systems, from memory (unverified).
    - App: the navigator sorts the systems after Favourites and Recently played, reads each list in its order, reads the shown list again when its order changes (keeping the focus on its game) and after a game ends when it's sorted by plays. Settings: Sort by and Order rows for the systems and the games on the Layout page, and for a system's games on its page (Default until set; Y goes back to it).
  - **Verification:**
    - `tools/verify.ps1`: all checks pass (759 tests, then the benchmarks). The new tests read the sorts and orders (defaults, errors, warnings, a system's own), check every catalogue console has a year, sort systems every way (`SystemOrderTests`), and sort games every way from real scans: hidden games left out, never played and undated games last, the user's release date over the scraped one, a file copied again moving to the newest.
    - Captures were reviewed against a copy of `artifacts/synthetic`: systems by release year, newest first (Favourites and Recently played first; ties by name); PS2's games Z to A in the list layout; the Layout page's rows; the games sort changed from the open list (settings.toml written, the list read again in the new order, the focus kept on its game); and a system's own sort and order set with left and right (systems.toml written, shown as its own).
    - **Benches:** core-bench before and after ([perf/m2-core.md](perf/m2-core.md#sorted-games-queries-added-2026-10-03)): title order unchanged (21 ms for 10,000 games), the other orders 20–27 ms, scans within noise. No `--bench` frame run: nothing per-frame changed, and the systems are sorted once per bind (at most 168 entries).
  - **Not done:**
    - LT and RT still jump where the first letter changes, which only helps in title order; in another order they could jump by year or month.
    - Favourites keep title order and Recently played newest first, whatever `games_sort` says.
    - The catalogue's years and the added manufacturers are unverified, like its ScreenScraper ids.
- **2026-10-03: turning an item with the right stick** (the owner's request): the right stick turns the focused system or game about its middle, and it goes back square when the focus moves.
  - **What was added:**
    - App `Navigation`: the right stick's four directions as gamepad actions (`nav_turn_*_pad`), read each frame by `NavInput.ReadTurn`; the navigator passes them to the shown grid while nothing else holds the input.
    - App `Grid`: `ItemGrid.Turn`, the player's turn in the focused item's transform (round its vertical without limit; towards or away from the camera, up to 83°; 3 rad/s at full tilt, the tilt squared), about its model's middle; the sway holds still once it's turned; the item left eases back square in its blend-out, and a bind sets everything square.
    - Core `Diagnostics` and app `Boot`: the nav script's `turn` step (the stick held right and a little up until the next step, on a joypad device id of its own).
  - **Verification:**
    - `dotnet build`: 0 warnings. `DebugOptionsTests` pass with the new step.
    - Captures were reviewed on `synthetic-genbox` (PS2's games, and the systems): a game turned in place; the focus moved on (the one left square, the new one square); back to the turned game (square); a system's card turned.
    - **Bench:** an editor scroll bench (`synthetic-genbox`, 20 s): the scroll's main-thread allocation is 96 B, as before. No export bench: nothing else per frame changed, and the turn is a few more terms in a transform already written each frame.
    - A real pad is the owner's manual test ([manual-tests.md](manual-tests.md#turning-an-item-with-the-right-stick)).
  - **Not done:** the controls hints don't mention the right stick (the games' line is already full); no keyboard or mouse equivalent.
- **2026-10-06: inspecting a game with R3** (the owner's request): R3 (or Z) brings the focused game to the middle of the screen, its front about 90% of the window's height; R3 again, B or moving the focus puts it back.
  - **What was added:**
    - App `Navigation`: `NavCommand.Inspect` (`nav_inspect`: Z, and R3 on a pad). App `Screens`: the navigator toggles it in the games grid, and B puts an inspected game back before it leaves the system; "R3 / Z  Zoom" in the games' hints.
    - App `Grid`: `ItemGrid.ToggleInspect`, `EndInspect` and `Inspecting`; `Inspected`, the pose that replaces the focused cell's rest place (on the camera's axis, sized for the perspective at its front, in front of the other items by its reach round its vertical), blended in and out over 0.2 s, with no lift, growth or sway there; the item left takes its inspection with it and eases back. `DrawnSize` (a reshaped box's own size), which the turn's pivot now uses too.
    - `item.gdshader`: 2 added to the per-cell data's `a` while a cell is inspected, which leaves it out of `edge_fade`.
    - Core `Diagnostics` and app `Boot`: the nav script's `zoom` step.
  - **Verification:**
    - `tools/verify.ps1`: all checks pass (835 tests). `DebugOptionsTests` pass with the new step.
    - Captures on `artifacts/synthetic` (PS2 and Mega Drive in the console theme), `synthetic-3000` (the retro-tv theme) and `synthetic-3000-models`: a case inspected (centred, 89% of the window's height, not faded at the edges), from the leftmost column, in the carousel and list layouts, turned while inspected; put back with R3, with B (still in the games), and by moving right (the next game focused at its normal size). The retro-tv television comes out about 80% tall: its front is sized, and its aerials are behind it.
    - **Bench:** the scroll scenario on `artifacts/synthetic`, an export of HEAD against one with the change, 10 runs each over two sessions: scroll p99 18.2 ms against 18.0 ms, 98.2% textured both, 96 B of main-thread allocation both. Frames over 2× the refresh interval came in both, at random points in the scroll (10 for HEAD, 7 with the change), so they're the machine's.
    - A real pad's R3 is the owner's manual test ([manual-tests.md](manual-tests.md#inspecting-a-game-with-r3)).
  - **Not done:** the systems grid has no inspection; in the list layout the titles' highlight overlaps the inspected game's left edge; turning an inspected game can take its corners past the screen's edges; after a game ends, the game is still inspected.
- **2026-10-03: deleting a game** (the owner's request): "Delete this game", last in a game's options, deletes its file and, for a playlist, every file it lists, after a question that lists them.
  - **What was added:**
    - Core `Library`: `GameDeleter` (finds a game's files through its playlists, read from disk as the scanner reads them, keeping files another game's playlist lists; deletes the game's own file first, then the rest and the folders left empty), `LibraryService.PlanDeleteAsync` and `DeleteGameAsync` (waits for a running scan; takes the game out of `library.db` in one transaction, no rescan), `LibraryStore.RemoveDeletedGame`; `PathKeys.ResolveRelPath` (a playlist reference as written, case kept, to find the file).
    - App `Options`: the "Delete this game" row and its question (the files, the first six and a count, their size and folder, what's kept, a shortcut's game staying installed, the user data kept), with "Keep it" focused. App `Settings`: `LibraryJobs.PlanDeleteAsync`, `DeleteGameAsync` and the `GameDeleted` event. App `Screens`: `Navigator.OnGameDeleted` (the systems grid built again, the shown list read again with the focus on the next game, or back to the systems when its card dropped out).
  - **Verification:**
    - `dotnet build`: 0 warnings. Seven new `LibraryServiceTests`: a lone file (its user data back when the file is), an `.m3u` of `.cue` discs with their tracks and a missing disc (the folder removed), a shared disc kept, a read-only file, a locked game file (nothing deleted; Windows only), a game gone from the library; after each delete a rescan changes nothing.
    - Captures on a throwaway library (`artifacts/delete-test`, made up files): the row, the question for an `.m3u` of three `.cue`/`.bin` discs, the grid after (focus on the next game, the disc folder gone), and deleting the system's last game (its card gone, back on the systems).
    - No bench: nothing per frame changed.
    - A real NAS folder is the owner's manual test ([manual-tests.md](manual-tests.md#deleting-a-game)).
  - **Not done:** no Recycle Bin; the game's media-folder files and user data stay (clear its metadata first to remove its art); a system with `rom_dirs` in several folders resolves a playlist's files in its own folder only, as an emulator would.
- **2026-10-03: ScreenScraper system ids** (the owner's request): every built-in system ScreenScraper has now has its `screenscraper_id`, checked against `systemesListe.php`.
  - **What changed:**
    - `Defaults/systems.toml`: 69 catalogue systems had no id and now have ScreenScraper's (some share one, where ScreenScraper has one system for them: ARCHITECTURE.md A5, "The ES-DE catalogue"); `pc88` (147, Sega Classics) is 221 and `pc98` (149, Seta) is 208.
    - `odyssey-scrape ss-systems` also lists ScreenScraper's systems that no system uses, so a missing or wrong id can be found.
  - **Verification:** `ss-systems` with the owner's credentials: 250 ScreenScraper systems; every row with an id names the right console. `dotnet test`.
  - **Not done:** twelve systems ScreenScraper has no system for stay without an id (`ags`, `chailove`, `consolearcade`, `flash`, `mess`, `mugen`, `pcarcade`, `ports`, `symbian`, `triforce`, `trs-80`, `zxnext`); no live scrape of the newly covered systems.
- **2026-10-03: system years and descriptions from ES-DE** (the owner's request): every system's year and a description, from ES-DE's theme metadata (`themes/linear-es-de/system/metadata`).
  - **What changed:**
    - `Defaults/systems.toml`: `year` from ES-DE's `systemReleaseYear`, the earliest of the system's and its aliases' (38 changed, 20 of them engines and stores that had none); a `description` on all 167 systems, from ES-DE's English `systemDescription`, in one paragraph with UK dates and spelling (ARCHITECTURE.md A5, "The ES-DE catalogue").
    - Core `Config`: a system's `description` (`SystemConfig.Description`); a user's replaces the built-in one.
    - App: the systems' details show it bottom right (`DetailsFormatter.System`), four lines and then an ellipsis.
    - `desktop` (Desktop Apps), which came with the ScreenScraper ids, is kept as a built-in system beside Windows and Steam: a colour and the `generic_box_logo` in the base theme, and the tests that said it was left out now expect it (ARCHITECTURE.md A5, "Windows and Steam games").
  - **Verification:**
    - `dotnet test`: all pass. The new tests check every system has a one-line description, a user's replaces it, and only the six catch-alls have no year. The 3 tests the `desktop` system broke pass again (the base theme's colour for every system, the Steam store systems, the catalogue's left-out systems), and `desktop` runs its own files as Windows and Steam do.
    - Captures on `synthetic-genbox`: Game Boy Advance's description under the overlay's four lines; a user's description with Japanese text (as in X68000's and FM Towns') draws through the system font fallback.
  - **Not done:** systems with no year: `arcade`, `consolearcade`, `desktop`, `lcdgames`, `pcarcade`, `ports` (ES-DE says "Various"). Some of ES-DE's years date something other than the hardware (`daphne` 2007, the emulator; `ti99` 1981, where its description says 1979). Several descriptions are a family's (`msx1` and `msx2` share MSX's, `windows3x` and `windows9x` Windows', `wonderswancolor` WonderSwan's, `naomigd` NAOMI's; `xbox` describes the brand). No screen shows more of a description than the overlay's four lines.
- **2026-10-03: a system's details screen** (the owner's request): Y on a system opens its details, as Y on a game does, with all its metadata and a large version of its card's model; the overlay no longer shows a system's details.
  - **What was added:**
    - App `Screens`: `SystemDetailsPanel` (Y on a system, Favourites or Recently played: the card's model on the left; the whole description and every field on the right, scrolled with up and down; Y or B goes back) and `DetailsFormatter.SystemFields` (maker, year, games, last scan, emulator and alternatives, ROM folders, subfolders, what's left out, file types, aliases, the games' view, grid size and sort, the card's and games' models, ScreenScraper and IGDB ids, the Steam store, the id) and `VirtualFields`.
    - App `Screens`: `ModelView`, the model large: a `SubViewport` with its own world, the system's look (`LookStage`) and a one-cell `ItemGrid` (one at a time, focused, zoomed to fill about two thirds of the view), so it's drawn as in the grid; the right stick turns it, and left and right a step at a time. One is made on first use and kept, parked when the screen closes.
    - App `Grid`: `ItemGrid.FadeAtEdges` (the item shader's `edge_fade` off) and `ItemScale`.
    - The overlay keeps a system's name and the line under it, and drops its rows and description; the systems' hints add "Y / I  Details". The navigator no longer formats a system's details when the focus rests.
  - **Verification:**
    - `tools/verify.ps1`: all checks pass (775 tests; nothing in Core changed).
    - Captures were reviewed on `synthetic-genbox` with the console theme: the systems grid (no rows bottom left, the new hint); Mega Drive (its console filling the view, its focused clip putting the cartridge in), Game Boy, a memory card with its name on the label (Game Boy Advance, Dreamcast), Favourites (its games counted); the fields scrolled to the end (paths wrapping inside the column, multi-line values under their label); the model turned with the right stick; and a second screen on another system after the first (the kept view showing the new model, square).
    - **Opening it** (an editor bench with the nav script, Debug build, not comparable with the targets): the first open's frame 89–98 ms (a game's details: 50 ms); later opens 33 ms, as they were 43–45 ms before the view was kept (main thread about 21 ms, most of it the panel's labels entering the tree, which a game's details also pay). No `--bench` scroll run: nothing per frame in the grids changed, and the screen renders only while open.
    - A real pad, and the 4K dock, are the owner's manual test ([manual-tests.md](manual-tests.md#a-systems-details)).
  - **Not done:**
    - The first open's frame: making the view (and its render target's first frames) could move into the warm-up after `interactive`.
    - The default ROM folders are listed as candidates (the first that exists is used), not checked on disk, since a disconnected share can take tens of seconds to answer; the library's `rom_dirs` has the folder the last scan used, but no API reads it yet.
    - No per-system play statistics (time played, games played) or favourites count: they'd need a new library query.
    - `--layout`'s override isn't reflected in the games view the screen reports (it shows settings.toml's).
- **2026-10-03: the console theme's Windows card** (the owner's request, from a reference photo): a gaming PC and its monitor as Windows' system card.
  - **What was added:**
    - `tools/console-models/windows_pc.py` (Blender): the tower (230 × 440 × 480 mm on four feet, its glass side open, with the motherboard, a dual-fan cooler, the graphics card, RAM, the power supply shroud and the front fans' backs inside; the front a hexagonal mesh over three fans with lit rings; the top a vent with the power button and ports) and a 24-inch monitor on a neck and an oval base, placed as in the photo and seen head-on and level as it is (no three-quarter tilt), then fitted to the spec. `windows_pc_print.py` (Pillow) draws the tower's faces into one atlas (`windows_pc_layout.py` has its regions) and the monitor's desktop (an abstract bloom of its own, three icons and a centred taskbar; the apps and the racing game, Odyssey Racer, are made up).
    - `godot/themes/console/models/systems/windows.glb` (1.5 MB), and `[systems.windows]` in the console theme's `theme.toml`.
  - **Verification:**
    - `odyssey-scrape inspect-model --kind=system`: accepted, 2,202 triangles (budget 30,000), 3 materials (8), 2 textures (4 of 2048²), no slots, no clips. The theme and model tests pass (`ThemeLoaderTests`, `ThemeCatalogTests`, `ModelInspectorTests`: 100).
    - Captures were reviewed on a copy of `artifacts/details-test` with the console theme: the systems grid in the single layout, and the system's details screen. The model was converted on a worker in 402 ms (Debug build).
    - No bench: a system card with no clips is drawn like any other, and 2,202 triangles is under the Mega Drive's 4,354.
  - **Not done:** no clips, by the owner's choice: the RGB lights are lit but still, since clips can't animate a colour (tools/console-models/HISTORY.md, 2026-10-03). The glass isn't modelled, because the launcher draws no transparency.
- **2026-10-03: the console theme's Switch card** (the owner's request, from three reference photos): the Nintendo Switch as its system card, the focused clip sliding a Joy-Con out and back in.
  - **What was added:**
    - `tools/console-models/switch.py` (Blender): the tablet (239 × 102 × 14 mm with its Joy-Con, its edges rounded, with the power and volume buttons, the vent and the game card flap on top, and a rail down each side) and the two Joy-Con (neon blue and red, with their sticks, the direction buttons, X, Y, A and B, minus, plus, capture and HOME, L and R round their tops, ZL and ZR behind, and their rails), turned to a three-quarter view and fitted to the spec. The right Joy-Con is its own node: the `focused` clip (5 s, looping) slides it 60 mm up its rail, holds it, then slides it back down with a click. `switch_print.py` (Pillow) draws the printing, the front (the screen's start-up logo over a blurred, colourful background, the button legends and wells) and the back (the logo, the vent, the kickstand's outline), into one 2048² texture; `switch_layout.py` has the measurements both read. `game_gear.py` gained a `__main__` guard, so `switch.py` can import its outline helpers.
    - `godot/themes/console/models/systems/switch.glb` (0.5 MB), and `[systems.switch]` in the console theme's `theme.toml`.
  - **Verification:**
    - `odyssey-scrape inspect-model --kind=system`: accepted, 8,964 triangles (budget 30,000), 6 materials (8), 1 texture (4 of 2048²), no media slots, the `focused` clip. `dotnet test`: 777 pass, `ModelInspectorTests` and the theme tests included.
    - Captures were reviewed on a scratch library with a Switch and a Mega Drive folder and the console theme: the systems grid (the card beside the Mega Drive), the single layout at rest and with the Joy-Con raised, and the system's details screen, turned to its back. The model was converted on a worker in 594 ms (Debug build). Two fixes came from them: the glass is printed flush on the tablet's front, as a raised panel's edge caught the light, and it's as matte as the rest, as a glossy one put a highlight over the logo.
    - No bench: a system card with only a `focused` clip stays batched until it's focused, like the Mega Drive's (4,354 triangles, with a clip).
  - **Not done:** the Joy-Con slides partway up its rail, as in the reference photo, rather than right off, which would carry it out of its grid cell (`RISE` in `switch.py` sets it). Neither the dock nor the kickstand opening is modelled.
- **2026-10-04: importing an ES-DE gamelist** (the owner's request): "Import gamelist.xml" on a system's options imports its titles, metadata and media.
  - **What was added:**
    - `Launcher.Core.Importing`: `GamelistReader`, `GamelistPaths` and `GamelistImportService` (ARCHITECTURE.md A1, A4 Imported gamelists). Titles and metadata go in as the user's own edits, filling only what each game lacks; `thumbnail`, `image`, `marquee` and `video` are copied into the media folder as the cover, screenshot, logo and video; favourites and ScreenScraper ids (as matches, method `gamelist`) come too; hidden flags don't.
    - `SystemPage`'s "Import gamelist.xml" (found in the ROM folders or ES-DE's gamelists folder, else the file picker), its question, and `LibraryJobs.ImportGamelist`'s job. `FileFilter.Gamelists`, `PickerUses.Gamelist`, `MatchMethods.Gamelist`.
    - `odyssey-scrape import-gamelist [--from=<file>] <system>`.
  - **Verification:**
    - `GamelistReaderTests` and `GamelistImportServiceTests` (23 tests: the real file's shape, ES-DE's two roots, dates, paths (`./`, `~/`, absolute, subfolders, a gamelist outside the ROM folder), filling only gaps, copies not moves, derivatives, favourites, matches, missing and unreadable files, a second import adding nothing). `verify.ps1` passed: 816 tests.
    - `odyssey-scrape import-gamelist` on 40 of the real NES entries from the NAS (a trimmed copy, `--from`): 40 matched, 38 given metadata and matches, 152 files copied and 114 derivatives baked, in 29 s (ExportRelease); a second run copied nothing.
    - Captures of that library: the games grid with the copied covers, 720 Degrees' details screen (its metadata as "Yours", video, cover, screenshot and logo), the system page's new row, and the question for the whole NES gamelist (1,156 games). The in-app job ran end to end on a local five-game copy (`Done: 5 games given metadata, 20 files copied.`).
    - No bench: nothing in per-frame code changed.
  - **Not done:** hidden flags (the launcher can't show a hidden game again yet); `manual`, `fanart`, `boxback` and other tags; the whole NES folder (4.7 GB of videos) is the owner's manual test (docs/manual-tests.md, "Importing an ES-DE gamelist").
- **2026-10-04: preferred regions and partial system scrapes** (the owner's request): a settings page for the region order, and three narrower scrapes on a system's options.
  - **What was added:**
    - `ScreenScraperScraper.KnownRegions` (22 of ScreenScraper's region codes, with names), `RegionName`, and `FallbackRegions` made public. `RegionsPage` (Scraping, then Preferred regions): the chosen regions in order, then the rest; A on or off, left and right (or the mouse's arrows) earlier or later, the focus following the region moved; at least one stays on. It writes `[scraping] regions`, so the next scrape uses it (a scraping edit already retires the scrape service).
    - `SystemScrapeFilter` (`All`, `NoCover`, `NoScreenshot`, `NotRecent`) and `ScrapeService.RecentScrape` (30 days); `ScrapeSystemAsync(systemId, filter, …)`, `ScrapeStore.SystemGames` with the filter and `ScrapeStore.CountSystem` (every count in one query); `SystemScrapeCount` gains `NoCover`, `NoScreenshot` and `NotRecent`. They pick games only: a game's scrape already downloads just the media kinds it has no file for.
    - `SystemPage`: "Scrape games without a front cover", "… without a screenshot" and "… not scraped in the last 30 days" under "Scrape this system", each with its count, and a question that says how many are looked up and skipped (and warns when the kind isn't in the media to scrape). `LibraryJobs.ScrapeSystem` takes the filter and names the job after it.
    - `odyssey-scrape system --only=no-cover|no-screenshot|not-recent <system>`.
  - **Verification:**
    - `ScrapeServiceTests`: the counts, and each filter's games scraped (a user's own screenshot counts; a scrape that found nothing is recent too; 30 days less a minute is still recent). `verify.ps1` passed: 817 tests.
    - Captures on the synthetic library (and a scratch copy for anything saved): the Scraping page's new row, the Regions page before and after moving World (the file written, the focus kept), Game Boy Advance's scraping rows (295 games, 33 without a front cover), and the questions for no cover and no screenshot (the second warning that screenshots are off in that copy's media).
    - No bench: nothing in per-frame code changed.
  - **Not done:** a live scrape with the filters and a region change are the owner's manual test (docs/manual-tests.md, "Preferred regions and partial system scrapes"). "Scrape all missing" in Settings is unchanged. The region list is ScreenScraper's common codes, not its whole list; another code still works in `settings.toml`, and the page shows it by its code.
- **2026-10-04: the media folder's location** (the owner's request): Settings > Media folder chooses where every game's media lives, and moves it there.
  - **What was added:**
    - `[paths] media` in settings.toml (`Settings.MediaDir`; unset is `DataDir/media`; relative paths against ConfigDir; a bad one is an error and the default is used), with a commented example in the built-in `settings.toml`.
    - `Launcher.Core.Media.MediaFolder` (the default, the configured folder, a stored path's file: `media/` stands for the folder wherever it is) and `LibraryService.MediaDir` and `MediaPath`, following the current config. Every reader and writer of media uses them instead of `DataDir`: `MediaScanner`, `MediaStore` (its folder is the media folder now), `TextureDerivatives.PathFor`, `DerivativeService`, `UserArtService` (no `IPlatformPaths` any more), `ModelImportService`, `ModelResolver`, `ScrapeService`, `GamelistImportService`, the details and media panels, the texture streamer, and `odyssey-scrape` (which prints the folder). No migration: stored paths and derivatives' keys are unchanged.
    - `MediaFolderMove` and `MediaMove`: checks (not the same folder, not inside it or holding it), a plan (every file but hidden and system ones, and whether it's one volume), the move (renames on one volume; across volumes copies, keeping each file's time, with the originals deleted by `Finish` once the new folder is in use), `Undo`, and retries for a file another program has open.
    - `MediaFolderPage` (Settings, under ROM folders): the folder, "Use the default folder", what's in it, the folder picker (`PickerUses.MediaFolder`), and the question: move the media there, or use the folder as it is. `MediaMovePanel`: the move as a dialog with its progress and Stop, saving the folder once the files are there (`SettingsController.Write` and `Apply`, split out of `Save`), and holding a window close until it has stopped. `LibraryJobs.UsingMedia` keeps it from starting while a scan, a scrape or an import runs. `SettingsController.MediaFolderChanged` has the main scene point the texture streamers at the new folder, load the theme again and rescan.
  - **Verification:**
    - `MediaFolderTests` (11: paths, folder comparison, the checks, the plan, moving and finishing in both modes, undoing in both modes, a file already there, cancelling, a file that can't move), the config tests (the key, relative paths, bad values) and a library test (a scan indexes the configured folder, rows keep `media/`). `verify.ps1` passed: 831 tests.
    - In the app, on a scratch user folder (`artifacts/media-move`, media in a folder of its own): captures of the settings row, the page, the question and the progress dialog; a move to the default folder (the key removed from settings.toml, 3 files moved, the rescan finding nothing new, and the 3 derivatives reused, none baked again); 20,003 files moved, then a move stopped half a second in (every file back, settings.toml unchanged), and the window closed part way (stopped, every file back, then quit). A capture that quit part way showed the split a crash leaves (the setting unchanged, some files in the new folder); running the move again finished it.
    - No bench: nothing in per-frame code changed (the streamer's fallback lookup takes another folder, on its workers).
  - **Not done:** a move to another drive in the app (copy mode is covered by the tests, with `SameVolume` off) is the owner's manual test (docs/manual-tests.md, "Moving the media folder"). A crash part way through a move on one drive leaves the media split between the folders until the move is run again.
- **2026-10-07: covers in manual matching** (the owner's request): each result in "scrape this game" shows its cover, so games with the same or a similar name can be told apart.
  - **What was added:**
    - Core `Scraping`: `ScrapeCandidate.Cover` (ScreenScraper's search hits and its file hit carry their `box-2D` in the first wanted region, asked at 256 px; IGDB's search asks for `cover.image_id`, `t_cover_big`; the Steam store's items their `library_capsule`), `IScraper.SearchCoverAsync` (SteamGridDB: one grids request, the grid a scrape would take, its `thumb`), `MatchCandidate.Cover` (a `MatchCover`, which keeps the URL in Core: ScreenScraper's carry the credentials) and `ScrapeService.GetMatchCoverAsync` (through the provider's gate and limits; a refused or missing cover is none; the last 200 kept in memory).
    - App: `SettingRow.ShowPicture` and `SetPicture` (a picture frame before a row's text); `GameMatchPanel` shows each result's cover (60×80, decoded on workers to fit 120×160), loaded per provider from the top of its list two at a time, kept while the panel is open, cancelled when it closes; `LibraryJobs.GetMatchCoverAsync`. `--open=match` shows made-up covers, and "No cover" on the prototype.
  - **Verification:**
    - `ManualMatchTests` (3 new: nothing downloaded by the search; each provider's cover fetched only when asked, small, in the wanted region (ScreenScraper `box-2D(eu)` from the file lookup, then `box-2D(wor)` over `us`), IGDB's `t_cover_big` and none for a hit without, SteamGridDB's case-shaped thumbnail after one grids request, nothing downloaded twice; NOMEDIA and an empty grid list are no cover; the Steam store's capsule). `dotnet test`: 844 tests, 843 pass; the one failure (`ThemeCatalogTests.The_apps_themes_are_built_in_and_their_models_arent_inspected`, which expects the console theme to have no `saturn.glb`) came with commit 8b57ccb's models, not this change.
    - Captures of `--open=match` on the synthetic library: the covers beside ScreenScraper's results, "No cover" on one, and IGDB's current match not among the results with an empty frame, scrolled to with the pad.
    - No bench: nothing in per-frame code changed.
  - **Not done:** live covers from each provider are the owner's manual test (docs/manual-tests.md, "Manual matching", step 1); the decode from a real download only runs there. A current match the search didn't list has no cover (it would need a fetch). Each ScreenScraper cover is one more request to its servers (up to 30 a search; whether its daily quota counts them isn't documented).
- **2026-10-08: Settings > Graphics** (the owner's request): the screen mode, the resolution, the video driver, anisotropic filtering, and an FPS and VRAM readout.
  - **What was added:**
    - Core `Config`: `[display] screen_mode` (`ScreenMode`: borderless, the default; exclusive fullscreen; windowed), replacing `fullscreen`, which is still read when a user's file has no `screen_mode`; `render_resolution` (`RenderResolution`: auto, native or a height, with `ScaleFor`, the A3 cap); `window_size` (`WindowSize`); `rendering_driver` (`RenderingDriver`: d3d12 or vulkan); `anisotropic_filtering` (0, 2, 4, 8, 16); `[ui] show_performance`. Each with its comment in the built-in settings.toml.
    - Core `Platform`: `RenderingOverride` writes and removes the driver line in Godot's `override.cfg` beside the executable, keeping other lines.
    - App: `GraphicsPage` (Settings, under Look), with a list on A and left and right for each row, a restart offered after a driver change (`OS.SetRestartOnExit` with the same arguments); `Main` applies the screen mode, window size, 3D scale and anisotropy at boot and on each save (only what changed; the command line's window and the debug facilities still win), and brings `override.cfg` in line at boot; `ModelView.Anisotropy`; `StatusBar`'s second row with the frame rate and Godot's video memory, once a second, from texts cached per value.
  - **Verification:**
    - `ConfigLoaderTests` (defaults, each key read, each bad value an error with the default used, the old `fullscreen` key, `screen_mode` winning, the scale per resolution, window sizes) and `RenderingOverrideTests` (8: the file made, merged, emptied and removed, other sections left alone, a folder that can't be written). `verify.ps1` passed: 883 tests.
    - Captures: the Graphics page with the readout under the indicators; the PS2 grid at 16× and with filtering off (12,000 pixels differ, on the boxes' angled edges).
    - Windowed runs of the editor build: booting windowed at 1600×900; every row changed through the page (borderless, exclusive fullscreen, windowed and back, native 3D, 8×, the readout), each applied at once and saved, and the old `fullscreen` key removed.
    - On the export: Vulkan chosen (the override written), the next start on mobile/vulkan, Direct3D 12 chosen with Restart now (the override removed, the launcher restarted with its arguments), and a hand-edited settings.toml asking for Vulkan writing the override at boot.
    - Bench (scroll, synthetic library, 5 runs each, `-Executable` for the baseline export of the commit before): our start-up 906 ms before, 897 ms after, 884 ms with the readout on; GPU 1.34, 1.35 and 1.34 ms; scroll p99 19.84, 19.95 and 19.68 ms; main-thread allocation 96 B, 96–160 B and 168–312 B a 60 s scroll, under the 4 KB ceiling.
  - **Not done:** exclusive fullscreen around a real emulator launch, and Vulkan on the owner's PCs, are the owner's manual test (docs/manual-tests.md, "Graphics settings"). The readout's VRAM is Godot's own accounting, not the driver's total for the process. The display's own mode can't be changed (Godot has no API for it), and OpenGL isn't offered.
- **2026-10-08: the console theme's GPU time and memory** (the owner's request): its systems grid took 11 ms of GPU a frame and 330 MB more working set than slab.
  - **What was changed:**
    - `ModelConverter`: model textures are scaled down to at most 1024 on their longer side when loaded (`ShrinkX2` while twice that, then Lanczos).
    - `ItemGrid`: each template's MultiMesh draws only the instances in use: cells are packed into its first instances (`PlaceInstance`, `RemoveInstance`), and `VisibleInstanceCount` says how many; the warm-up draws each template in a one-instance MultiMesh of its own.
    - `ModelLoader`: a background full collection when a batch of loads ends, once 8 MB of model files were read since the last.
    - Docs: the A1 Grid and Models entries, A7's budgets, THEMING.md 7 (textures drawn at most 1024), and a decisions-log entry.
  - **Verification:**
    - Captures at 1920×1080 before and after: the systems grid and the Dreamcast's and Mega Drive's details look the same (the textures halved); the PS2 games grid after scrolling, and the Mega Drive's focused clip handing back to the MultiMesh, draw every cell.
    - Benches of the export (synthetic library, D3D12, 3 runs each): console GPU 11.04 → 1.60 ms, working set 942 → 704 MB, video memory 527 → 377 MB, managed heap 65 → 8 MB; slab unchanged. Vulkan: GPU 7.98 → 1.34 ms, working set 1,096 → 796 MB. The PS2 scroll (5 runs each): unchanged frames (p99 21.0 ms), 96 B main-thread allocation.
  - **Not done:** BC7 for model textures (the cache the theme logos use) would cut them about 4 times more. The console theme still costs about 120 MB more working set than slab: its remaining textures (about 50 MB, the Game Boy's four 1024-pixel images among them) and about 30 MB more of the driver's own allocations.
- **2026-10-10: navigation sounds** (the owner's request): a tock when the focus moves to another system or game, and a whoosh when a system is entered, on by default, with a setting to turn them off.
  - **What was added:**
    - Core `Config`: `[ui] navigation_sounds` (`UiSettings.NavigationSounds`, true by default), with its comment in the built-in settings.toml.
    - The sounds: `godot/sounds/nav_tock.wav` (45 ms, a soft key press on a mechanical keyboard: damped low and mid resonances and a muted tap, nothing above 4 kHz) and `nav_whoosh.wav` (700 ms, a soft rising G major chime over a faint swept breath of noise), both peaking at −14 dBFS, 48 kHz mono PCM, imported uncompressed. They're synthesised by `tools/ui-sounds/make_sounds.py` (numpy and scipy, seeded; `--preview` draws each one's waveform and spectrogram).
    - App: `Ui/UiSounds`, made in the warm-up after the status indicators (the streams loaded on the thread pool), with a 4-voice tock whose pitch varies by up to 3% a play. The navigator plays the tock when `Run` moves the focus, and the whoosh in `EnterSystem`. Settings > UI > Navigation sounds (Yes or No) saves the key; the setting is read at each play, so it applies at once.
    - Docs: A1 (Boot, Ui), A5's `[ui]`, A6's note on theme sounds, a decisions-log entry, and CLAUDE.md's layout.
  - **Verification:**
    - `verify.ps1` passed: 891 tests. The new ones check the key's default and a false value, and writing it and removing it again.
    - The sounds: running the script twice gives identical files; ffprobe gives 48 kHz mono s16; the peaks are as above (astats); the previews were reviewed. A first version (a sharper wooden knock at 880 Hz, and a louder whoosh of swept noise alone) was too sharp to the owner's ear. In this one the tock's energy is mostly at 150–700 Hz (spectral centroid 417 Hz), and above 3 kHz it's 28 dB down. The whoosh is mostly its chime (centroid 582 Hz), with its noise above 3 kHz 26 dB down.
    - Windowed runs of the editor build with `--nav-script`, each play logged by a temporary print (since removed):
      - every move in the systems grid and a games grid (right, down, last, first, left, up) tocked;
      - a move blocked at an edge, and every move in a one-game Favourites, made no sound;
      - entering a system and Favourites whooshed;
      - B was silent.
    - With the row turned off, nothing played and settings.toml got `navigation_sounds = false`. Turned on again, the key was removed and the tocks came back without a restart. A capture of the settings screen shows the row.
    - Benches of the export against an export of the commit before, from a worktree (synthetic library, 5 runs each):
      - **Scroll:** p99 17.97 ms after against 17.86 ms before; scroll p99 17.94 against 17.83 ms; GPU 1.24 ms both; hitches 1–3 a run after against 1–3 before; our start-up 417 against 443 ms; scroll main-thread allocation 96 B both.
      - **40 moves through the PS2 games** (`--start-system=ps2`, a nav script of 40 `down`s, 1,500 frames, all 40 steps logged in each run): p99 17.86 against 18.35 ms; GPU 1.49 against 1.49 ms; hitches 0–3 against 0–1.
      - Each whole run's main-thread allocation is about 62 KB more in both scenarios. That's made once, when the node is created in the warm-up: the same amount with 40 tocks and with none, so playing allocates nothing.
  - **Not done:** listening to the sounds is the owner's call. Themes can't bring their own sounds yet (A6's reserved `[ui]`). Leaving a system, launching and the settings screens make no sound.
- **2026-10-10: "Auto-configure controllers" for the Switch** (the owner's request): Eden ignores a pad until it's picked in its settings, so before each launch the connected pads are set up in its `qt-config.ini`, as RetroBat does; on by default for the Switch, with a Yes or No in the system's options.
  - **What was added:**
    - Core `Config`: `auto_configure_controllers` on systems (true on `switch`) and `controllers = "eden"` on emulator profiles (the built-in `eden`); an unknown kind is a warning.
    - Core `Launching/Controllers`: `SdlGuid` (an SDL GUID's ids and driver, and Eden's name for it), `SdlMapping` (SDL 3.4.8's XInput mapping and the mappings it generates for HIDAPI pads), `EdenControllers` (players, ports, the Steam Deck rule, the `[Controls]` keys, the file's place, backup and atomic write) and `IniText` (an in-place INI edit). `LaunchService` runs it before `Starting`, which carries the outcome.
    - App: `Launching/Gamepads` (the pads Godot sees; the one holding A when the game was chosen goes first), passed through `Navigator` and `LaunchController`, which logs `Launch controllers for ...`; the Switch's options page (X) has the row.
    - Docs: A1 (Launching, Settings), A5 (the two keys, Eden's controllers), a decisions-log entry, and a manual test.
  - **Verification:**
    - `verify.ps1` passed: 910 tests. The new ones check the GUID and mapping rules, players, ports and what's left out, an edit that keeps the rest of the file (its CRLF, BOM and other sections, a repeated key removed) and its backup, and a launch through the fake emulator with the setup on, off, and with an emulator without one. The bindings for an Xbox Series pad match the ones Eden wrote for it in the owner's config, and the tests fail with A and B swapped.
    - A windowed `--launch` of the fake emulator set up as Eden, with a copy of the owner's Eden config beside it, on the Deck: Godot saw the Deck's controls (HIDAPI) and an Xbox 360 pad; the Deck's became player 1, the 360 pad was left out as its mirror, and 34 keys changed in place, the rest of the file the same.
    - Captures of the Switch's options with the row, Yes and then No after A; systems.toml got `auto_configure_controllers = false`.
    - Nothing per frame changed (the pads are read once a launch), so there was no bench.
  - **Not done:** a launch of the real Eden with pads is the owner's manual test ([manual-tests.md](manual-tests.md#auto-configured-controllers-in-eden)). DirectInput pads (SDL's controller database) and Joy-Cons aren't set up. Ryujinx and the other Switch emulators aren't either.
- **2026-10-11: "Switch mapping for A/B and X/Y"** (the owner's request, after RetroBat's `switch_gamepadbuttons`): with auto-configured controllers, an Xbox-style pad's A, B, X and Y are the Switch's A, B, X and Y instead of its positions.
  - **What was added:** `swap_ab_xy` on systems (off by default); `SdlMapping.NintendoLabels` (Nintendo's own HIDAPI pads but its GameCube ones, and 8BitDo's Nintendo-style ones), which are left as they are; `EdenPlayer.SwapFaceButtons`, logged as "A/B and X/Y switched"; the row under Auto-configure controllers in the system's options. Docs: A1, A5 (the key, Eden's controllers' Labels), a decisions-log entry, and a step in the manual test.
  - **Verification:** `verify.ps1` passed: 911 tests. The new ones check which pads count as Nintendo-labelled, an Xbox pad's face buttons with and without the setting, and a Pro Controller's unchanged with it. A windowed `--launch` of the fake Eden on the Deck with it on: the Deck's A (its bottom button, SDL's button 0) became the Switch's A. Captures of the row, and systems.toml got `swap_ab_xy = true` after A.
  - **Not done:** a licensed Switch pad from another maker (HORI, PowerA) is treated as Xbox-style, so it's swapped too when it's on. Trying it in a real game is step 4 of the manual test.
- **2026-10-11: card videos** (the owner's request): a system card can play a video from its theme on a screen while it's focused, and the Console theme's Amstrad CPC monitor shows the game loading from tape that way, instead of five screens laid over its glass that grew from its middle as each replaced the last.
  - **What was added:**
    - Core `Theming`: `[systems.<id>] video` (`ThemeSystem.Video`: an MP4 inside the folder, in the entry with the card's `model`; a bad one is an error, one without a `model` a warning), `ModelCandidate.Video` (that entry's card only, and part of its key), and `MediaSlots.IsVideoMaterial` (a material named `video`, matched as slot names are).
    - App: `ModelConverter` records the `video` material's authored texture (`ItemTemplate.VideoTexture`, with a warning when it has none); `Grid/CardVideo` (a decoding thread a few frames ahead through `IVideoDecoder`, frames stamped with the clip's loop, the main thread uploading the one due, allocating nothing); `ItemGrid.UpdateVideo`, once a frame: the focused card's video while the grid shows, its clock the focused clip's position, shown by pointing the card material's `authored_N` at the video's texture and back. `Main` gives the systems grid the decoder. As the app quits, the grid waits up to a second for the decoding thread.
    - The CPC: `tools/console-models/amstrad_cpc_video.py` draws the screen frame for frame on the clip's timing (now in `amstrad_cpc_layout.py`, shared with `amstrad_cpc.py`) and encodes it with ffmpeg: `godot/themes/console/videos/amstradcpc.mp4`, 640 x 488, 270 frames at 30 a second, H.264 High 4:2:0, a key frame a second, no sound, 510 KB. RUN" is typed once the door shuts, then the PLAY prompt, the loading line, the picture loading a byte at a time like a venetian blind, the title running, and the reset to the boot screen, which is the first frame. The model's glass is one `video` material (its texture the boot screen) and its five overlay nodes are gone: 5,490 triangles, 7 materials, 2 textures.
    - Docs: A6 (Card videos) and its manifest, a decisions-log entry, THEMING.md (the folder, the manifest, section 4's Card videos, the spec's materials), CLAUDE.md's layout, and the wiki's Creating-themes.
  - **Verification:**
    - `verify.ps1` passed: 924 tests. The new ones check the key, its errors and its warning, the material's name, and that a video goes with its entry's model only and makes a template of its own.
    - Captures of the CPC focused (single layout, editor build) at six points of the clip: the boot screen, RUN" being typed, the PLAY prompt and loading line with the cassette in, the picture loading, the title during the eject, and the boot screen after it; the video's frames were checked in a contact sheet first.
    - Benches of the editor build with the CPC focused, 900 frames, 3 runs each without the video (the console theme copied into the user folder without its `video` line) and with it: frame p99 18.10–18.33 against 18.24–18.54 ms (vsync-bound, mean 16.67 both), render CPU 0.45–0.50 against 0.52–0.53 ms, GPU 1.06–1.11 against 1.09–1.13 ms, main-thread allocation the same (about 396 KB a run both), textures 1.2 MB more, working set 820–823 against 873–875 MB.
    - Quitting during the decoding crashed twice in ten early-quit captures before the wait at quit, and not in sixteen after.
  - **Not done:** the decoder's 53 MB weren't looked into (whether it's freed when the card loses focus, or a hardware decoder would cost less). A game's own video on a game template's `video` material would fit the same mechanism, but isn't done. On Linux (no decoder yet) the CPC shows its boot screen. A quit before the models have loaded can still crash in a model conversion on the thread pool (seen once in the early-quit captures); that isn't the video's.
- **2026-10-11: no crash when quitting while models load** (found while testing card videos): a quit in the first moments, while the theme's models were still being converted on the thread pool, crashed the process in Godot's interop.
  - **What was added:** `godot/src/Boot/GodotWork` counts background work that calls into Godot. Jobs enter before their first call and exit after their last; once the app is quitting, entering is refused, so queued work never starts; `Main._ExitTree` waits up to 5 s for the running jobs and logs the wait (`Quit: waited N ms for background work.`). Through it: `ModelLoader`'s conversions, the boot's media arrays, `Thumbnails`, the match panel's covers, and the decoding threads of `VideoPlayback` and `CardVideo` (which stop on `GodotWork.Quitting`; the card video's own wait at quit is gone). Docs: A1 (Boot), A6's card videos, a decisions-log entry, and a rule in CLAUDE.md.
  - **Verification:**
    - `verify.ps1` passed: 924 tests (nothing in Core changed).
    - Captures that quit early (editor build, the console theme, a CPC, C64 and DOS library), frames 3 to 22: 17 of 24 crashed before, every one in a model's conversion; none of 24 after, the quit waiting 14 to 203 ms. Quits while the CPC's video played and later (frames 30 to 556): none of 16, waiting 13 to 19 ms while the video decoded and nothing once all work was done.
  - **Not done:** an export wasn't tried (the same code; the editor build loads its models the same way). Work that calls Godot elsewhere in future must go through `GodotWork` too (CLAUDE.md's rule).
- **2026-10-15: choosing SteamGridDB's art** (the owner's request): choosing a SteamGridDB result in "scrape this game" offers its images of each wanted kind it has several of (cover, logo, hero), up to 12 each, instead of taking the first, and the one chosen replaces the game's file.
  - **What was added:**
    - Core `Scraping`: `ScrapedArt` and `IScraper.ArtOptionsAsync` (a default member that offers none); `SteamGridDbScraper.ArtOptions` (a saved response's images in the order a scrape takes them, covers by size, at most a limit a kind), with `Parse` now taking the first of each and `FetchAsync` sharing its lists' requests (`FetchListsAsync`); `ScrapeService.ArtChoiceLimit` (12: two full rows of covers), `ArtChoice`, `ArtChoices`, `GetArtChoicesAsync`, `GetArtThumbAsync` (kept as match covers are; their download shared as `DownloadSmallAsync`) and `ScrapeGameWithMatchAsync` with chosen images, each downloaded in full and saved before the scrape. Core `Media`: `UserArtService.SetAsync` with an image's bytes, sharing the replacing and indexing with the file one. `DebugOptions.OpenTargets` gains `art`.
    - App: `Options/GameArtPanel` (a step per kind: a grid of tiles, six covers a row (seven, narrower, beside "Keep this one", so twelve fill two rows either way), four logos or three heroes, "Keep this one" first when the game has a file, thumbnails downloaded two at a time and decoded on workers, B a step back); `GameMatchPanel.Choose` asks for the choices and opens it; `LibraryJobs.GetArtChoicesAsync`, `GetArtThumbAsync` and `ScrapeGame`'s chosen images; `Thumbnails.FromBytes` (moved from `GameMatchPanel`). `--open=art` shows the chooser over made-up images.
    - Docs: A2 (the interfaces, and "Choosing the art" under Manual matching), a decisions-log entry, manual-tests.md (Manual matching 4a), CLAUDE.md's `--open`.
  - **Verification:**
    - `dotnet test`: 938 passed. New: the art options' order, limit and thumbnail fallback, and `Parse` taking the first; the choices only for wanted kinds with two images or more, none (and no request) from the other providers, a thumbnail downloaded once; a chosen cover replacing the game's `.jpg` with its full image, the grids not asked for again, the hero still scraped; a failed download leaving the file; a choice of another game refused; `UserArtService` with bytes, and junk refused.
    - Captures of `--open=art` on the synthetic library: the cover step with "Keep this one" focused, the logo and hero steps, a step back showing "your choice", B back to the results, and the last pick logged.
    - No bench: nothing in per-frame code changed.
  - **Not done:** a live choice from SteamGridDB is the owner's manual test (docs/manual-tests.md, Manual matching 4a). Only SteamGridDB offers a choice; IGDB's artworks and screenshots and ScreenScraper's regions could follow the same path.
- **2026-10-11: game videos, and a 1990s television** (the owner's request): a game template can play the focused game's own video, with its sound, on one of its slot faces, a second (by default) after the game is focused, and Memory Card has a CRT television that does, offered per game and system and assigned to none.
  - **What was added:**
    - Core `Theming`: `[templates.<id>] video` (a slot's name) and `video_delay_ms` (0 to 60000, default 1000), on `GameTemplate` (`VideoSlot`, `VideoDelayMs`), extended like `fit`; a bad value is an error and the template is kept without it, a slot the model lacks or a delay without a video a warning.
    - App: `ItemTemplate.GameVideoSlot` and `GameVideoDelay`; `SlotLayout` adds the `video` kind to the media query when a template plays videos, and `GamesSource` keeps one `MediaRef` per game (`IGridSource.TryGetVideo`); the item shader's `video_frame`, `video_state` (cell, slot, aspect, fade) and `video_whole`, mixed over that one cell's slot face; `ItemGrid.UpdateGameVideo`, once a frame: past the delay it plays the video through `Ui/VideoPlayback` on the grid's own `AudioStreamPlayer`, fades it in over 0.25 s, loops it by opening it again while the last frame holds, and stops it (`StopGameVideo`) when the focus moves, a game launches, the grid hides, the templates change or `VideosSuspended` (Main: the UI layer is open). `TextureStreamer.MediaDir`.
    - The television: `Tools/CrtTvBuilder` (exported by `BoxTemplateGenerator` to `godot/themes/memory-card/models/templates/crt_tv_90s.glb`): a charcoal cabinet with rounded corners and a chamfered front, the screen a cushion-shaped 4:3 `screenshot` slot set back in a recess, a badge, two grilles, a control flap with the power button and standby light, a tapering housing with vents, a swivel base: 782 triangles, two materials. In `memory-card/theme.toml` with `video = "screenshot"`, `video_delay_ms = 1000` and `fit` `screenshot = "whole"`.
    - Docs: A6 (Game videos) and its manifest, A7 (the television, and the base theme's templates), A1's Tools, a decisions-log entry, THEMING.md (the manifest, mistakes, section 4's Game videos, the base templates, troubleshooting), [perf/game-videos.md](perf/game-videos.md), and the wiki's Creating-themes.
  - **Verification:**
    - `verify.ps1` passed: 930 tests. The new ones check the keys, their errors and warnings, and an extension keeping its base's video. `inspect-model` accepts the TV.
    - Captures: the video playing on the focused TV and the others showing their screenshots; inspected; the screenshot back as soon as the focus moves, and the video again a second after coming back; the screenshot back after the settings were opened over a playing video and closed; a 2 s video looping; a tall screenshot boxed on the tube.
    - Benches ([perf/game-videos.md](perf/game-videos.md)), ExportRelease, before and after in one session, a PS2 game focused for 40 s: frame p99 18.33, 18.22 (TV, no video) and 18.21 ms (TV, video), hitches the same; with the video, render CPU 0.52 against 0.35 ms, working set 643 against 590 MB, textures 2.5 MB and video memory 3.1 MB more, 16 KB more main-thread allocation once. A 2 s video looping 19 times didn't grow texture memory. On PSX, which doesn't use the TV, held and scrolled: the same before and after (GPU 1.24 against 1.28 ms, scroll p99 18.21 against 18.26 ms, 96 bytes of scroll allocation in both).
  - **Not done:** the sound wasn't listened to (it's the details screen's player): worth a listen by hand. There's no setting to mute games' videos, as ES-DE has. Videos play on Windows only (Media Foundation); elsewhere the screen shows the screenshot. The sample Retro TV theme's TV doesn't use it.
- **2026-10-16: an in-app theme downloader** (the owner's request, after ES-DE's): Settings, Look, Download themes lists the themes on a list the owner keeps, with their screenshots, and gets, updates and removes them without leaving the launcher.
  - **What was added:**
    - Core `Theming/Downloads`: `ThemeIndexReader` (`themes.json`: entries pinning a commit, screenshots, what each brings, the oldest launcher it needs), `ThemeInventory` (what the user has of each, offline), `ThemeDownloads` (the list cloned and refreshed; install through a staging folder, update to the pinned commit, replace with a backup, remove), `IGitClient` and `LibGit2Client` (LibGit2Sharp 0.32.0, the owner's choice), `AppVersion`. `--themes-list` and `--open=themes` in `DebugOptions`.
    - App: `Settings/ThemeDownloader` (jobs with a progress card; the theme in use reloaded after it changes), `ThemeDownloaderPage` and `ThemeDetailsPanel`; a "Download themes" row under Look.
    - `odyssey-scrape inspect-theme` (the list owner's check, with the list's `covers` block) and `themes list|install|update|remove`.
    - `tests/themes-list/`, a made-up list for captures.
    - Docs: A6 (Downloading themes), A1, a decisions-log entry, THEMING.md section 12 (publishing a theme), CLAUDE.md, manual-tests.md, and the wiki's Downloading-themes (new) and Creating-themes.
  - **Verification:**
    - `verify.ps1` passed: 1,009 tests (`dotnet test`), 46 of them new: the list's entries and bad ones, versions, and installs, updates, replacements, interrupted clones, removals and the list's refresh against git repositories made in a temp folder (no network).
    - Captures (editor build) of the page over the made-up list, and over a local list with real repositories in every state (an update, changes of the user's own, a folder the downloader didn't make, a newer launcher needed); the details; an update, "use it" (the theme applied in 13 ms), a failed download's message (nothing changed), all from `--nav-script`.
    - On the export: libgit2 ships (`git2-5853918.dll`, 2 MB, and `LibGit2Sharp.dll`, 0.5 MB, in its data folder), a remove and a fresh install from the page work, and neither DLL is loaded until the page opens. Start-up (5 runs each, synthetic library): 271.7 ms before and 280.7 ms after (runs 263–383 ms in both), process start to interactive 1118 and 1110 ms, frames the same.
  - **Changed the same day** (the owner's choice): themes follow their repository's default branch, as in ES-DE, and `themes.json` has no `commit`. A on an installed theme fetches its updates, says when there's nothing new, and asks before overwriting changes of the user's own (`ThemeChangesException`); a broken push is refused and the clone reset. `covers` stays, optional. Tests: install takes the branch's tip, an update with and without anything new, edits and commits of the user's own, a clone left detached put back on its branch, a broken push rolled back (46 in `Theming/Downloads`, all passing). In the app on a local list: an update from a detached clone, and the question for a theme with an edit. The first theme, [Odyssey Vita](https://github.com/GeekRhapsody/odyssey-vita), is listed, and was installed from the published list on the export.
  - **Not done:** the published list (`GeekRhapsody/odyssey-themes`) didn't exist when this was written, so nothing had been fetched over the network from the app; that, and a real theme over the network, is the owner's manual test ([manual-tests.md](manual-tests.md#the-theme-downloader)). No update check at boot (the owner's choice: only when the page opens). Removing the theme in use is refused rather than switching away first. Downloading can't be cancelled from the page itself (its job can, from the settings' Library section).
- **2026-10-18: check for updates** (the owner's request): Settings, Odyssey Launcher, Check for updates asks GitHub for the newest release and, if it's newer, asks whether to update; yes downloads it, replaces the launcher's files and restarts it with the new version.
  - **What was added:**
    - Core's `Updates`: `ReleaseFeed` (GitHub's releases list, the newest newer release with a package for this platform, the notes as plain lines), `GitHubReleaseSource` and `LocalReleaseSource` (`--update-feed`), and `UpdateService` (the check; the download into `<exe dir>/.odyssey-update/`, its SHA-256 checked against GitHub's digest or the release's `.sha256`, unpacked safely and checked).
    - `src/Launcher.Updater`, `OdysseyUpdater.exe`: the helper, published with Native AOT (1.8 MB) by the export addon's new `UpdaterExportPlugin` and put beside the launcher, which waits for the launcher to quit, renames the new files into place (the old ones aside, and back if anything fails), starts the launcher again with the same command line, and deletes the staging folder. The release workflow refuses an export without it. (A Windows PowerShell script did this at first; the owner chose a helper program instead, the same day, since a PC whose policy blocks scripts couldn't update.)
    - `Platform/IUpdateInstaller` and `WindowsUpdateInstaller`, which copies the installed helper into the staging folder and starts it there.
    - `Settings/AppUpdater` and `UpdatePanel`, and a "Check for updates" row in a new last section, Odyssey Launcher.
    - `--update-feed=<folder>` and `--open=update`.
    - Docs: A1 (`Updates`, `Launcher.Updater`, `Platform`, `Settings`), a decisions-log entry, CLAUDE.md and manual-tests.md.
  - **Verification:**
    - `verify.ps1` passed: 1,042 tests, 30 of them new: the list (newest, pre-releases, drafts, other platforms, URLs, notes), the check (GitHub's request, up to date, the rate limit, offline, a bad answer), the download (checked and unpacked, the `.sha256` file, no checksum, a wrong one, an entry outside the zip's folder, a package that would replace the user's files, one without the PCK or the helper, a local feed), and the helper run for real in a folder with spaces, brackets and an accent: files replaced, the user's kept, the launcher waited for and started again with its arguments, only the helper left in the staging folder; a failed rename putting everything back; bad arguments changing nothing; no helper, no update; and old files an update couldn't put back kept, blocking the next update with a reason.
    - On two exports (0.16.0, and a 0.16.1 built for the test, zipped as the release workflow does, in a local feed), each with its Native AOT `OdysseyUpdater.exe` (1.8 MB): 0.16.0, portable, updated itself from the settings: `Launcher.Core.dll` 0.16.0 before and 0.16.1 after, `portable.txt` and `userdata` kept, the staging folder gone, and 0.16.1 started with the same command line (it checked the same feed and found itself the newest). Captures of the row, the question, the download's panel and "You have the newest version" (from the script's run, in `artifacts/update-test/`; the dialogs are the same with the helper).
    - Nothing runs at boot: the updater is made when the settings first open, and nothing per frame was added outside the panel's own `Tick` while it's open, so no bench was run.
  - **Not done:** nothing has been fetched from GitHub by the app, since no release has the feature yet; that, and an update from one real release to the next, is the owner's manual test ([manual-tests.md](manual-tests.md#updating-the-launcher)). No check at start-up and no reminder of a new version (asked only from the settings). No elevation: a launcher in a folder it can't write to (Program Files) says so and isn't updated. Linux can't update itself. The AOT publish hasn't run on GitHub's runner yet: the next release (or a run by hand) is its first.
- **2026-10-18: the 0.17.0 release's 15-minute export.** The release took 20 minutes, against 3 to 5 before. Its Export step took 15 min 50 s (0.16.0's: 45 s): the update helper's Native AOT publish took 12 s, then Godot's console wrapper waited exactly 15 minutes after the export had finished. The owner's local exports sometimes hung the same way. The cause: MSVC's linker leaves `vctip.exe` (its telemetry uploader) running, and it inherited Godot's output pipe, which the wrapper waits on, so it would have happened on every release.
  - **Fixed:** `Platform/ToolProcess` runs the publish in a job object of its own and ends whatever it left running as it exits; `UpdaterExportPlugin` uses it. Docs: A1 `Platform`, a decisions-log entry.
  - **Verification:** `ToolProcessTests`: a tool that leaves a process behind returns as soon as it exits and the leftover is ended; one that takes too long is ended. A local export through the console wrapper, with the helper relinked from scratch, returned in 27 s with no `vctip.exe` left (one is seen after a plain `dotnet publish`). The next release's Export step should be back to about a minute.
- **2026-10-18: the inspected game in front of the list's titles, and smaller** (the owner's request): in the list layout, a game inspected with R3 (or Z) was drawn behind the titles and their highlight, and a turned box went well off screen.
  - **Fixed:** while a game is inspected or easing back (`ItemGrid.InspectShown`), the titles are drawn behind the 3D (`InfoOverlay.ListBehind`: the `TitleList` moves to a background canvas layer, `LookStage.BackgroundLayer`; the gradient moved down a layer). The inspected pose's front is 75% of the view's height (or its width 75% of the view's), from 90%. Docs: A1 `Grid`, A3, THEMING.md section on looking close up, the wiki's Creating-themes, a decisions-log entry.
- **2026-10-27: "Show systems without games"** (the owner's request): Settings, Look, Show systems without games (Yes or No, No by default) gives every enabled system a card, even one with no games, without a restart.
  - **What was added:**
    - `SettingsHome`: the row, under Layout, saved as `[display] hide_empty_systems` the other way round (the key has existed since 2026-10-01, in settings.toml only).
    - `Navigator.OnConfigChanged` builds the systems grid again on either screen and keeps the focus on the system it was on (`RebindSystems`, taken from `OnGameDeleted`, which uses it too). Before, it kept the index (the focus would land on another system as the empty ones appeared) and, on the games screen, left the grid bound to the old list.
    - `Main`: the systems grid's pool is sized for every enabled system (at most 64 cells), not only for those shown, so showing the empty ones doesn't cost the grid columns.
    - Docs: A1 `Settings`, A5 (`settings.toml`, the ES-DE catalogue), a decisions-log entry, perf/catalogue.md, manual-tests.md, the README.
  - **Verification:**
    - `verify.ps1` passed: 1,227 tests (none new: Core didn't change, and `ConfigLoaderTests` already covers the key).
    - Captures (1280×800, Slab, a library of 3 systems with 12 games): right on the row shows Yes and "Every system has a card now, with games or not.", and settings.toml gains `hide_empty_systems = false`. Turned on at run time, the grid shows every system in 5 columns with the focus still on Mega Drive (item 80), the same as a start with it on; with the old pool, the same steps gave 4 columns. Turned on from Mega Drive's games, Back shows every system, on Mega Drive. Turned off on an empty system (Mega Duck), the key is removed and the focus goes to the nearest system left.
    - Bench (`bench-export.ps1`, the 20-system synthetic library, 1280×800 windowed, mobile/d3d12, 5 warm runs each, the export at `ea023f3` and then with the change, back to back): Slab's start-up median 284.2 ms before and 279.1 ms after, frame p99 median 17.06 and 17.02 ms, no hitches, video memory 296.2 and 315.2 MiB; Console's start-up 1,582.2 and 1,603.7 ms (runs 1,570–1,618 and 1,592–1,636), p99 17.20 and 17.32 ms, no hitches, video memory 1,993.8 and 2,009.5 MiB. Working set within 2 MiB. Details in perf/catalogue.md.
  - **Not done:** a real pad on the row is the owner's manual test (manual-tests.md, The ES-DE catalogue, step 1). `OnRescanned` still keeps the systems grid's focus by index and doesn't rebind the grid while the games screen is shown (a rescan that adds systems moves the focus): not changed here.
- **2026-10-27: game manuals, read and managed** (the owner's request): manuals were scraped and indexed (2026-10-06), but nothing showed them, and neither a manual nor a video could be removed.
  - **What was added:**
    - Core: `Media/IPdfRenderer` (a document's pages rendered as RGBA, a reader on the thread that opened it) and `Platform/Windows/WindowsPdfRenderer`: Windows.Data.Pdf through raw vtable slots, no package (the owner's choice over a PDFium package). The document is loaded through WinRT; pages are drawn by its native renderer onto a WARP Direct3D 11 device each reader owns. `PlatformServices.CreatePdfRenderer` (null off Windows).
    - Core: `UserArtService` sets and removes a game's video (an MP4) and manual (a PDF) as it does its images, checked by their first bytes, with no derivative (`UserArtStatus.NotAnImage` is now `Unreadable`); `FileFilter.Videos` and `Manuals`, and `PickerUses.Video` and `Manual`. `--open=manual`.
    - App: `Ui/ManualPages` (a thread rendering the shown page and its neighbours, the rest freed) and `Screens/ManualViewer` (full screen; turn, zoom to the width, scroll). The details screen has a Manual card (its first page, `Thumbnails.LoadManual`) after the video, its media section called Media. The game's media panel (its row in the options now Media) has Video and Manual cards after the slots, five a row, each size on a line of its own; A for the user's own MP4 or PDF, Y to remove it. `UiContext` carries the video decoder and the PDF renderer.
    - Docs: A1 (`Media`, `Platform`, `Screens`, `Ui`, `Options`), A4, a decisions-log entry, CLAUDE.md, manual-tests.md ("Game manuals"), the README.
  - **Verification:**
    - `verify.ps1` passed: 1,237 tests, 10 new. `PdfRendererTests` (7, Windows only) on PDFs `TestPdfs` writes by hand: page count and sizes in DIPs, colours at known points (top row first, opaque, white paper), any size in any order, a page past the end, a buffer too small, a missing file, a non-PDF and a truncated one (errors, not exceptions), two readers on two threads at once. `UserArtServiceTests` (3): the user's PDF and MP4 copied to the game's name and indexed with no derivative; a non-PDF, a fake PDF, a fake MP4 and a PDF for a cover refused, and a model still not this service's; a manual removed under both names and a video removed.
    - Captures (1280×800, Slab, a copy of the made-up games' library with an 8-page made-up manual and a video for Banners of Valour, in `artifacts/manual-capture/`): the details screen's Manual card ("8 pages, 10 KB"); the viewer fitted, zoomed and scrolled, and scrolled on into the next page; the media panel's ten cards, its remove question ("Keep it" focused) and the panel after removing (the file gone, and no Manual card on the details screen); the picker offering PDFs.
    - Found and fixed on the way: Windows.Data.Pdf's own `RenderToStreamAsync` crashed the process as it exited after a page had been rendered (exception 0x87A, exit code 2170; only on Direct3D 12, not on Vulkan, and not in the test process), so pages are drawn onto the reader's own WARP device; every run since quits with 0. And the viewer read its texture back from its `TextureRect`, which, for a texture `ManualPages` had freed, made a new wrapper holding it: 22 MB of texture memory stayed after closing. It keeps the texture it shows itself now.
    - Rendering, at 1080p, made-up manual: a page in 7–40 ms fitted and 53–66 ms zoomed (WARP), plus 1–24 ms for its texture, on the viewer's own thread. Memory (`--memory-log`, 1920×1080): texture memory 289.7 MB before opening, 297.2 with two fitted pages, 321 at most while zoomed pages were turned, 291 after closing (two runs). Godot's other video memory stays about 30 MB higher after the first zoomed page (Direct3D 12's allocator keeping a block of about one and a half times the largest texture), level over seven zoomed pages; a 1280×800 zoomed page leaves about 16 MB.
    - Bench (the editor build, the 20-system synthetic library, 1280×800, HEAD in a worktree against the change, alternated): the scroll scenario's p99 16.86–16.92 ms before and 16.88–16.92 after, no hitches, 64 B allocated on the main thread (96 B in one run after); `app_startup_ms` 349.5, 359.7, 361.3 and 378.3 before (and a cold first run, 1,376.4, left out), 350.7, 354.5, 355.7, 378.4 and 378.8 after. Nothing new runs at boot but making the renderer object, and nothing per frame outside the viewer.
  - **Not done:** real scraped manuals (big scans, hundreds of pages) with a pad are the owner's manual test (manual-tests.md, "Game manuals"). No two-page spreads, no manual from the grid itself, and no way to stop a scrape bringing back a removed manual or video other than turning its kind off. Linux has no renderer yet. Managing manuals and videos for a whole system or the library wasn't asked for (the owner chose per game).
- **2026-10-27: the console theme's Game Boy, Game Boy Color, Game Boy Advance, Game Gear, PSP and Commodore 64, rebuilt, their screens videos** (the owner's request: those cards weren't up to the later ones' standard, and the Amstrad CPC's screen, an MP4 drawn frame for frame to its clip, was what the owner wanted on them rather than images swapped in and out).
  - **What was added:**
    - Six cards built in Blender from photographs (Wikimedia Commons, iFixit, the BnF's) and real sizes, each a node tree with a `focused` clip keyed every frame, its screen a `video` material playing `videos/<id>.mp4`, drawn frame for frame by the card's own video script and encoded by `tools/console-models/card_video.py` (new): the Game Boy and Game Boy Color (`game_boy.py`, now only those two), the Game Boy Advance (`gba.py`, new), the Game Gear (`game_gear.py`), the PSP (`psp.py`) and the Commodore 64 with a 1541 drive and a 1702 monitor (`commodore_64.py`, built from measurements now, its third-party source dropped). Each screen plays the hardware's start-up and a made-up game (Kaleidrop, Ghoulish Gus, Crimson Kunai, Skylance, Deep Fathom) at the machine's resolution and in its colours, in step with the buttons the clip presses. The owner chose to have the Advance rebuilt too, and the C64's set.
    - The launcher: a system's details play its card's video (`ModelView.VideoDecoder`), and the systems grid holds its focused card's video off under the settings, a details screen or options panel and the power menu (`VideosSuspended`, as for games' videos), so one decoder runs at a time.
    - `wonderswan_print.py` takes `rounded_polygon` from `game_boy_print.py`, as the Game Gear's print script no longer has it. The helpers other cards import (`psp_print.py`'s `ship` and `space`, which about 60 print scripts use; `game_boy_print.py`'s `Face`, `rgb`, `FONTS` and `SCALE`; `game_gear.py`'s outline helpers) are unchanged: their code was compared with HEAD's, docstrings aside.
    - Docs: A1 `Screens`, A6 (Card videos), six decisions-log entries, THEMING.md (the Console theme, Card videos), CLAUDE.md's layout, the README, the theme's comments, and the wiki's Creating-themes.
  - **Verification:**
    - `verify.ps1` passed: 1,237 tests (none new: `ModelInspectorTests` checks every committed model, the six new ones among them, and `ThemeLoaderTests` the console theme loading with no diagnostics). `inspect-model --kind=system`, no warnings: gb 3,934 triangles, 4 materials, 3 textures; gbc 3,826, 4, 3; gba 11,034, 2, 2; gamegear 6,672, 3, 2; psp 11,210, 7, 3; c64 6,552, 5, 3 (52,837 triangles in all before, 43,228 now). The videos are 235 to 611 KB, 2.8 MB in all, each as long as its clip, its first frame its card's still.
    - Captures (movie mode, 1280×800, a user folder per card): each clip with its video in step, in the grid and on the system's details screen; the Amstrad CPC's details playing its video, and its card in the grid picking its video up at the clip's position once they closed; Blender previews of every card beside its photographs.
    - Benches (`bench-export.ps1`, one export with its `themes/console` as committed and as changed, a library of the seven systems with videos, scanned; 1280×800 windowed, mobile/d3d12, 5 warm runs each): at rest (Favourites focused, 600 frames), p99 17.00–17.06 ms before and 17.01–17.04 after, no hitches, GPU 0.20 ms both, texture memory 335.2 and 347.7 MB; with the C64 focused by a nav script (900 frames), p99 17.02–17.05 and 17.00–17.06 ms, render CPU 0.24–0.26 and 0.29–0.30 ms, GPU 0.20 ms both, working set medians 434 and 490 MB (the decoder, as the CPC's 53 MB), main-thread allocation 395.0 and 395.6 KB a run. Start-up 367–400 ms before and 375–417 after (medians of 15 runs, 384 and 399): each new card converts on a worker in 57–87 ms, the old ones in 35–103.
  - **Not done:** on a system's details screen, while the Game Boy's or the Color's cartridge hovers over its bay, its top is cut by the view's edge for about a second, as the Mega Duck's is; more headroom above a card there would be a launcher change of its own. The other cards whose screens change (the Mega Duck's, the Gamate's, the home computers' and others) still swap images in and out.
- **2026-10-28: the PlayStation Vita** (the owner's request): `psvita`, left out of the ES-DE catalogue because ES-DE's Vita3K command injects the title id from a file, is a built-in system, run by Vita3K.
  - **What was added:**
    - Core: the launch placeholder `{title_id}` (`Launching/TitleId`: the last `[PCSF00024]`-style tag in the game's name, else a small file's text, as ES-DE's `.psvita` file holds it, else a game folder's or a package's `sce_sys/param.sfo`), and the profile keys `installs` and `install_args` (`Launching/Vita3KGames`: where Vita3K keeps its installed games, found as Vita3K's start-up finds them, its `portable` folder, `config.yml`'s `pref-path` or `%APPDATA%`). `LaunchService` reads both before planning a profile that needs them, so `LaunchPlanner` stays pure (`Resolve`, then `Plan` with the title id and whether to install). A game installed in Vita3K is booted with `-r <title id>`; a `.vpk` or `.zip` package or a game's folder that isn't is handed to Vita3K to install and boot; a `.psvita` file naming a game that isn't installed fails before anything starts, saying so.
    - Config: `[systems.psvita]` (`.psvita`, `.vpk`, `.zip`; Sony, 2011, ES-DE's description; ScreenScraper 62, IGDB 46) and `[emulators.vita3k]` (`--frontend=sdl -F -r {title_id}`, and `--frontend=sdl -F {rom}` to install).
    - Themes: Memory Card's colour for it (`#735C9E`, the next of its Sony hues) and its default box, shaped by each game's art; Slab's image (ES-DE's linear `systemart/psvita.webp` through `tools/slab-logos.py`'s steps) and Classic View's logo (Carbon's `psvita-w.svg` through `tools/classic-view-logos.py`'s steps, which give the committed PSP logo back byte for byte).
    - Docs: A1 `Launching`, A5 (System definition, Emulator profiles, a new "Vita3K's games", the ES-DE catalogue, the launch placeholders), a decisions-log entry, THEMING.md (the Console theme), CLAUDE.md's layout, the README, manual-tests.md ("The PlayStation Vita in Vita3K"), and the wiki's ROM-folder-names (its count was 167 for 168 systems; now 169).
  - **Verification:**
    - `verify.ps1` passed: 1,275 tests, 38 new. `TitleIdTests` (12): names (the owner's own, with an extra `[vita3k]` tag; the last tag wins; ten characters or a word in brackets isn't one), ES-DE's file with a byte order mark, a folder's `param.sfo`, a package's nearest its root over an update's, a large file that isn't a zip, and `param.sfo` files without the key, cut short or not one at all. `Vita3KGamesTests` (12): the storage's three places in Vita3K's order (portable mode over the config's path, a relative path, an empty one), `pref-path` plain, quoted both ways, CRLF and nested, installed or not, and what Vita3K can install. `Vita3KLaunchTests` (9), through the real process runner with the fake emulator as Vita3K and its storage in `portable/fs`: installed games booted by id from a package's name, ES-DE's file and ES-DE's folder; a package and a game's folder that aren't installed handed over, and booted by id once installed; ES-DE's file for a game that isn't installed, a file with no id and a missing file failing before anything starts. `ConfigLoaderTests` (2) and `LaunchPlannerTests` (3).
    - The owner's 76 Vita packages (read only, on the NAS): every one gives the same title id from its `param.sfo` as from its name, 2 s for all 76; the largest, 5.3 GB (Zip64), in 72 ms.
    - Captures (1280×800, a user folder with four Vita games, a PSP and a PS3 game, empty files): the systems grid in Slab, Classic View, Console and Memory Card; Slab with the Vita focused ("Sony · 2011 · 4 games") and its details (the description, Vita3K as its emulator); its games in Memory Card, titled without their tags, on purple boxes.
    - No bench: nothing new runs at boot or per frame. The launch reads a title id only for a profile that uses one, from the name when it's there (the owner's), and asks Vita3K's storage once.
  - **Not done:** a real Vita3K is the owner's manual test (manual-tests.md, "The PlayStation Vita in Vita3K"), as is how long a first launch's install takes. The console theme has no card for the Vita yet (it shows Memory Card's): every other built-in system has one. Linux's Vita3K folders aren't looked at, so there every game would be installed again.
- **2026-10-28: the PlayStation Vita's console card** (the owner's request: its animation mustn't repeat the media brought in and turned round, as the PSP's UMD is).
  - **What was added:**
    - `godot/themes/console/models/systems/psvita.glb` and `videos/psvita.mp4`, and `[systems.psvita]` in the console theme: the first PS Vita (a black PCH-1000) standing up, from its real size and the layout drawing on Wikimedia Commons, checked against Evan-Amos's photographs and a PCH-1004's straight views; the chrome shoulders and the frame's loops round the holes through its bottom corners cut out as pieces of their own; its glass the `video` material. Its `focused` clip puts nothing in: the PS button wakes it (lit blue), the left stick, SQUARE, TRIANGLE and CIRCLE play a made-up game while the console leans with it and jolts at the finisher, the PS button pauses it and POWER puts it to sleep; the video, frame for frame, has a finger peel the lock screen away, tap the game's bubble and Start on its LiveArea's gate, Voltcrown's title and a fight, then peel the LiveArea away to close the game.
    - `tools/console-models/psvita.py`, `psvita_layout.py`, `psvita_print.py` and `psvita_video.py`; four paintings in `paintings.py` (`vita_keyart`, `vita_arena`, and the two fighters' poses on green, `vita_juno` and `vita_sable`, which `psvita_print.poses()` cuts out).
    - Docs: two decisions-log entries, A6 (Card videos), THEMING.md (the Console theme, Card videos), CLAUDE.md's layout, the README. Slab's image for the Vita was already there (the entry before this one); Classic View's too.
  - **Verification:**
    - `dotnet test`: 1,276 passed (`ModelInspectorTests` checks the new model, `ThemeLoaderTests` the console theme loading with no diagnostics). `inspect-model --kind=system`: 14,932 triangles (30,000), 6 materials (8), 3 textures (4), clip `focused`, no warnings. The video is 330 frames at 30 fps, 740 × 428, 2.8 MB, its first and last frame the card's still.
    - Captures (1280×800 and 2560×1600, a user folder with four Vita games, a PSP and a PS3 game, empty files): the card in the systems grid and on the system's details screen; the whole clip in movie mode on the details screen, the video in step with the PS button, the stick, the lean and the jolt; Blender renders of the back, the top edge, a shoulder and a bottom corner's hole; Slab with the Vita focused.
    - Benches (`bench-export.ps1`, one export with its `themes/console` as committed and as changed; the same user folder, the Vita focused by `--start-system=psvita --nav-script=back`, 900 frames; 1280×800 windowed, mobile/d3d12, 5 warm runs each): p99 17.01–17.04 ms before (one hitch, 33.3 ms, in the first run) and 16.97–17.50 after, no hitches; GPU 0.14 and 0.15 ms; render CPU 0.22–0.23 and 0.29–0.31 ms; texture memory 295.4 and 310.6 MB; working set medians 400 and 469 MB (the video's decoder, as the C64's added 56 MB); main-thread allocation 393.2 and 394.6 KB a run. Start-up 342–387 ms before and 351–394 after (medians 352 and 366).
  - **Not done:** the video is 2.8 MB, the most of the theme's (the others are 0.2–0.6 MB): its fight moves the camera over a painted arena and its screens are painted too; the shared encoder's settings were kept. The holes, the stick's recesses and the shoulders are cut with Blender's exact booleans, so a change to the outline needs the cut pieces checked again from behind.
- **2026-11-02: the console theme's Flash card, its screen a video** (the owner's request: its animation was very choppy; it should use the Amstrad CPC's video design, so it's smooth).
  - **What was added:**
    - `godot/themes/console/videos/flash.mp4` and `[systems.flash] video` in the console theme, and `flash.glb` rebuilt: the same monitor and mouse, its glass the `video` material (its still the page just loaded from Go, the preloader at 0%), the five screens laid over the glass gone. 1,370 triangles (1,850 before), 5 materials (4), 2 textures (1): the printing's atlas is 512² (1024² before), as it holds no screens now, and the still is 640 × 512.
    - `tools/console-models/flash_video.py` (new) draws the screen frame for frame with `flash_print.py`'s screens (now drawn per frame: the browser, the preloader, the title, the game, the right-click menu, the pointer) and encodes it with `card_video.py`: 300 frames at 30 fps, 640 × 512, H.264 High 4:2:0, a key frame a second, no sound, 550 KB. `flash_layout.py` has the clip's timing (10 s, 8 before) and the pointer's path, which the clip's mouse follows (`mouse_offset()`): the page loaded from Go, the preloader filling in bursts, Odyssey's title, PLAY clicked, the game flown with the mouse (a bolt a click, four rocks hit), a right click and the Flash Player's menu freezing the game, the pointer down to About Adobe Flash Player and up to Go, Go clicked and the page loading again.
    - Docs: A6 (Card videos), a decisions-log entry, THEMING.md (the Console theme, Card videos), CLAUDE.md's layout, the README, the theme's comments and `CHANGELOG.md`. The wiki's Creating-themes names only the Amstrad CPC's video, so it's unchanged.
  - **Verification:**
    - `verify.ps1` passed: 1,305 tests (`ModelInspectorTests` checks the rebuilt model, `ThemeLoaderTests` the console theme loading with no diagnostics). `inspect-model --kind=system`: 1,370 triangles (30,000), 5 materials (8), 2 textures (4), clip `focused`, no warnings; the same size as before.
    - The video's first and last frames, before encoding, are the still, pixel for pixel; decoded, they differ from it by 1.4 levels on average (the encoding's), both alike. A contact sheet of the frames was checked before the model was built.
    - Captures (movie mode, 1280×800, a user folder with three Flash games and a CPC and a C64 game, empty files): the card focused in the single layout and on the system's details screen through two loops of the clip, the video in step with the mouse (it moves left and towards the viewer as the pointer goes down to PLAY, and further left and back while the ship is flown high on the screen), the loop seamless at the reload.
    - Benches (`bench-export.ps1`, one export with its `themes/console` Flash files as committed and as changed; the same user folder, Flash focused by `--start-system=flash --nav-script=back`, 900 frames; 1280×800 windowed, mobile/d3d12, 5 warm runs each): p99 17.00–17.03 ms before and 17.03–17.08 after, no hitches; GPU 0.15–0.16 ms both; render CPU 0.24–0.25 and 0.25–0.28 ms; texture memory 307.0 and 307.2 MB; working set medians 403 and 457 MB (the video's decoder, as the other cards' 53 MB or so); main-thread allocation 384.1 and 385.5 KB a run. Start-up medians 384.5 and 384.8 ms.
  - **Not done:** Desktop Apps' card, the nearest to this one (a laptop, its cursor and the game's window), still swaps its window's pictures (the title and two frames of play) in and out, as do the other cards whose screens change but the video ones. On Linux (no decoder) the card shows its still, as the other video cards do.
- **2026-11-02: the console theme's DOS, Windows 3.x, Windows 9x and Windows cards, rebuilt, their monitors videos** (the owner's request: the four were old models with no animation, not up to the later cards' standard; reference photographs and Codex's paintings allowed, as before).
  - **What was added:**
    - Four cards built in Blender, each a three-quarter view and a node tree with a `focused` clip keyed every frame, its monitor's glass the `video` material playing `videos/<id>.mp4`, drawn frame for frame by its video script and encoded by `card_video.py`; `[systems.<id>] video` for each in the console theme, and its model's comment:
      - DOS: a 386 desktop of about 1991, its 14-inch VGA monitor on it and a 101-key keyboard. A floppy goes into drive A, `a:` and `rotor` are typed into a two-panel file commander, and a made-up helicopter game, Rotorstorm, loads and is played in VGA's 256 colours on the arrows and the space bar; then ESC, the floppy out and `c:`.
      - Windows 3.x: a 486DX2 desktop of about 1993 with a caddy CD-ROM drive, its 14-inch SVGA monitor on it, the keyboard and a mouse on its pad. Program Manager opens its Games group and Spellbrick, a brick breaker in its window played with the mouse; then Game, Exit and the group minimised.
      - Windows 9x: a beige mini tower of about 1998, its 15-inch monitor beside it, a 104-key keyboard and the mouse. The tray takes Apex Circuit's CD, its AutoPlay window comes up and Play starts a race in the pseudo-3D of the time, steered on the arrows; then ESC, Exit and the CD out.
      - Windows (built by a second agent, in parallel): a gaming PC of the 2020s, its open side showing its lit insides, a 27-inch monitor, an RGB keyboard and a mouse on a lit mat. Its fans spin while the desktop's Wyrmspire (the card's made-up game, remastered) is double-clicked and played to its pause menu and Quit to Desktop.
      - The mice follow the screens' pointers, the keys go down as the games are played and the drives' lights flicker as they're read.
    - `tools/console-models/`: the three retro cards' kit, `retro_pc.py`, `retro_pc_layout.py` and `retro_pc_print.py` (rewritten), `retro_pc_screens.py` and `retro_pc_video.py` (new), with each card's layout and screens (`dos_layout.py`, `dos_screens.py`, `windows3x_layout.py`, `windows3x_screens.py`, `windows9x_layout.py`, `windows9x_screens.py`: new); `windows_pc.py`, `windows_pc_layout.py` and `windows_pc_print.py` (rewritten) and `windows_pc_video.py` (new); `raster_fonts.py` (new: Windows' own bitmap fonts read from their `.fon` files, Terminal in code page 437, System and MS Sans Serif) and `pointer_path.py` (new: one path for a screen's pointer and the mouse on the table). Twelve paintings in `paintings.py`, added after the others (`dos_rotor_sky`, `dos_rotor_ground`, `dos_rotor_sprites`, `w3x_spell_title`, `w3x_spell_sprites`, `w9x_apex_horizon`, `w9x_apex_cars`, `w9x_apex_props`, `win_title`, `win_vale`, `win_hero`, `win_beast`).
    - The helpers other scripts import are unchanged (compared with HEAD's): `retro_pc_print.py`'s `rgb`, `shade` and `mix`, and `windows_pc_print.py`'s `FONTS`, `SS`, `mix`, `Region` and `gradient`.
    - Docs: A6 (Card videos), two decisions-log entries, THEMING.md (the Console theme, Card videos), CLAUDE.md's layout, the README, the theme's comments and `CHANGELOG.md`. The wiki's Creating-themes names only the Amstrad CPC's video, so it's unchanged.
  - **Verification:**
    - `verify.ps1` passed: 1,305 tests (`ModelInspectorTests` checks the four new models, `ThemeLoaderTests` the console theme loading with no diagnostics). `inspect-model --kind=system`, no warnings, each with its clip `focused`: dos 9,838 triangles, 3 materials, 3 textures; windows3x 10,372, 3, 3; windows9x 10,512, 3, 3; windows 9,680, 3, 3 (16,204 triangles in all before, 40,402 now). The videos, at 30 fps: dos 372 frames, 720 × 540, 1.6 MB; windows3x 332, 720 × 540, 0.5 MB; windows9x 392, 720 × 540, 2.4 MB; windows 360, 800 × 450, 2.2 MB.
    - Each video's first frame is its card's still, pixel for pixel before encoding, and its clip comes back to it (DOS's last frame differs only by the cursor's blink, which comes round to on as the clip loops). A second build of every image, model and video came out byte for byte the same. Contact sheets of each video were checked before its model was built.
    - Captures (movie mode, 1280×800, a user folder with an empty game for each of the four and for the C64, the PC and the PC-98): each card's clip on the system's details screen, its video in step with the floppy or the tray, the keys and the mouse; the four in the systems grid; Blender previews of each set.
    - Benches (`bench-export.ps1`, one export with its `themes/console` as committed and as changed; the same user folder; 900 frames; 1280×800 windowed, mobile/d3d12, 5 warm runs each): with Windows 9x focused (`--start-system=windows9x --nav-script=back`), p99 17.02–17.05 ms before and 17.02–17.05 after, no hitches; GPU 0.19–0.20 and 0.21 ms; render CPU 0.23–0.24 and 0.29–0.32 ms; main-thread allocation 384.9–385.4 and 386.3 KB a run; texture memory 352.4 and 370.4 MB; working set medians 434 and 578 MB. With Windows focused: p99 17.01–17.06 and 17.01–17.02 ms, render CPU 0.23–0.25 and 0.29–0.31 ms, working set medians 435 and 579 MB. Start-up medians 428 and 403 ms with Windows 9x, 432 and 399 with Windows (the old models' 2048-pixel images were scaled down as they loaded). The new models without their videos (no `video` lines), Windows 9x focused: render CPU 0.23–0.25 ms, texture memory 367.2 MB, working set median 526 MB, so the decoder is the 52 MB or so each video card's is, and the models the rest.
  - **Not done:**
    - Memory: the four cards hold 15 MB more textures than the old ones (each has two 1024-pixel atlases and its glass's still, as the C64's and the Vita's have; the old ones had two images, scaled to at most 1024 as they loaded), and the working set rose with them by 26 MB in some runs and about 90 in most, with the same build, which looks like Godot's D3D12 allocator committing another 64 MB block; not looked into further. Merging each card's two atlases into one would save about 5.6 MB a card, at the cost of the keys' legends' and the fronts' resolution.
    - The videos are among the theme's largest (Windows 9x's 2.4 MB, Windows' 2.2 and DOS's 1.6; the Vita's is 2.8, most others 0.2–0.6): their games scroll painted backgrounds or move the camera over a painted valley. The shared encoder's settings were kept.
    - The Windows card is a three-quarter view now, where the 2026-10-03 card was head-on as in the owner's photo. Its lights still don't change colour (clips can't animate one): its fans turn instead.
    - On Linux (no decoder) each card shows its still, as the other video cards do. Desktop Apps' card still swaps its pictures in and out.
- **2026-11-02: the grid with labels** (the owner's request): a layout for the systems and for the games, the grid with each system's name or game's title under it.
  - **What was added:**
    - Core `Config`: `"grid_with_labels"` for `[display] systems_layout` and `games_layout` and a system's own `games_layout` (`SystemsLayout.GridWithLabels`, `GamesLayout.GridWithLabels`, after Grid), and `Layouts.IsGrid`, so the columns and rows apply to it as to the grid (the Layout page, a system's page and details, the settings' summary). The built-in settings.toml documents it; `--layout` takes it.
    - App: `GridLayout.Labels`; in `ItemGrid`, each row's room for two lines of labels (6.4% of the view's height, `LabelRoom`) in the grid's sizing, and each bound cell's label point (`UpdateLabels`, `Project`, `FocusedFoot`: under its item's foot, lowered while it's focused); `Screens/GridLabels`, a label per pool cell in the overlay under the scrims, for each grid, updated after the grids tick, in the list's colours; the games' labels go behind the 3D while a game is inspected (`InfoOverlay.TitlesBehind`, was `ListBehind`).
  - **Verification:**
    - `dotnet build`: 0 errors (the one warning is the video code's, as before). `dotnet test`: 1,313 tests, 1,312 pass and 1 is skipped; the new ones read the layout (in `[display]` and a system's own, with grid sizes) and parse `--layout=grid_with_labels/grid_with_labels:5x0`.
    - Captures ([perf/grid-labels/captures.jpg](perf/grid-labels/captures.jpg)): the systems in Slab, Classic View and Console (two set rows), Mega Drive's games (automatic) and SNES's (4 set columns) at 1280×800 and 1280×720; long names on two lines, the focused title lit and moved down clear of its grown item; a movie of entering a system (each grid's labels zooming and fading with it) and of a game inspected (in front of the labels) and put back; the Layout page's Systems view.
    - **Benches:** [perf/grid-labels.md](perf/grid-labels.md): the default grid unchanged (scroll p99 17.06–17.21 ms before, 17.13–17.19 after, 96 B allocated, no hitches); with labels the same pacing (17.07–17.11 ms), 0.06 ms more render CPU and 5 MB more working set.
  - **Not done:**
    - The first frame a grid with labels shows takes about 11 ms longer (28–29 ms), once a session: its labels are made and laid out and their glyphs drawn. Making them during the warm-up would move that out of sight, at a cost to everyone's start-up.
    - With set columns of wide boxes (SNES, 4 across), the focused box's growth reaches the heading's subtitle, as in the grid; the labels' room raises the row a little more.
    - A label is the item's title on up to two lines, then an ellipsis; nothing scrolls a longer one.
- **2026-11-02: L1, a Linux AppImage built locally** (the owner's request: "start making progress towards a Linux AppImage build", accepted on a CachyOS KDE desktop first, Ubuntu and Mint later; built on this PC, the release workflow unchanged).
  - **What was added:**
    - `tools/linux/`:
      - `setup.sh` installs the pinned tools into the WSL distro, with no sudo: .NET in `~/.dotnet`, PowerShell 7.6.9, appimagetool 1.9.1 and the type2 runtime 20251108 (the last three by version and GitHub's SHA-256, in `common.sh`).
      - `test.sh` builds and tests on Linux from a copy of the tree, so the checkout's Windows `bin/` and `obj/` stay as they are.
      - `make-appimage.sh` packs an export into `OdysseyLauncher-<version>-linux-x86_64.AppImage` (AppRun, `odyssey-launcher.desktop`, and the 256-pixel icon that `tools/app-icon/make_icon.py` now writes too) and its `.sha256`.
      - `smoke.sh` checks it headless. `make-appimage.ps1` is the one command on Windows: the export, then the rest in WSL's `OdysseyLinux` distro.
    - The "Linux" export preset (`godot/export_presets.cfg`).
    - Core:
      - `PlatformPaths`: the XDG folders (the cache in `~/.cache`), and `portable.txt` beside the `.AppImage` file.
      - `Files/Volumes`: one volume or two, by mount points off Windows, for the media folder's move and the theme downloader's.
      - `PortableProcessRunner` leaves the AppImage runtime's variables out of the emulator's environment.
      - `MediaFolder.FullPath` reads `\` on Linux too, as it says it does; `ObjConverter` finds a texture that an OBJ made on Windows names with `\`.
      - `[SupportedOSPlatform("windows")]` on `NativeMethods` and `WindowsUpdateInstaller`, with `ToolProcess`'s guards made plain to the analyser.
    - App:
      - `Textures/GodotImageDecoder`, Core's image decoder through Godot off Windows, given by `AppServices.CreateImageDecoder` (the themes' logos, scraping's placeholder check, model textures).
      - Settings > Graphics shows Vulkan, the only driver on Linux, with no choice and no `override.cfg` written.
      - Wording that was Windows' on every OS (drives and shares in the pickers, `retroarch.exe`, a shortcut's store, the clock's format, a battery that Linux doesn't read yet) says what's true on each.
    - Tests: `TestPaths.OnDrive` for the config tests that use a folder on another drive; the built-in Windows paths asserted on Windows only; Linux's hidden files are dot-names; Windows-only tests skip rather than return. New tests cover the XDG and AppImage paths, mount points and the runner's environment.
    - `tools/launch-smoke.ps1` runs under PowerShell 7 on Linux; `tools/verify.ps1` runs it with its own PowerShell.
  - **Verification:**
    - Windows: `dotnet build`, 0 errors; `dotnet test`, 1,334 tests: 1,333 pass and 1 is skipped. The launch smoke test passes.
    - Linux (WSL, Ubuntu 24.04): the first run failed 21 tests, all assuming Windows but two that were Linux bugs (an OBJ's `textures\art.png`, a stored `media\...` path). Now 1,331 tests without the benchmarks: 1,270 pass and 61 skip (Windows-only, or no video or PDF decoder), in 14 s.
    - The export: the PCK is 1.18 MB, so the shaders were baked (Vulkan's SPIR-V; Direct3D 12's PCK is 2.2 MB). `objdump` puts the floor at glibc 2.34, from SQLite's `libe_sqlite3.so` (Godot's binary needs 2.28). The AppImage is 117 MB.
    - The AppImage, mounted through FUSE in WSL: the smoke run prints `.NET 8.0.32 | mobile/vulkan`, and the launch smoke test passes (the fake emulator's arguments exact, its Unicode folder included). The folders are the XDG ones, or `userdata/` beside the `.AppImage` file with the marker there.
    - Windowed in WSLg on lavapipe (software Vulkan): Godot's decoder baked Slab's 173 logos in 9.3 s, none failing, and Settings > Graphics shows Vulkan ([captures](perf/linux-l1/captures.jpg)). On Windows the Graphics page is unchanged.
  - **Not done:**
    - The run on a CachyOS KDE desktop is the owner's manual test ([manual-tests.md](manual-tests.md#linux-the-appimage-on-cachyos-kde)), and so are the first Linux bench numbers: lavapipe's say nothing about a GPU.
    - The built-in emulator profiles are still Windows programs (L2): on Linux each system needs its emulator set in Settings, and the install check warns about `C:/` paths under ConfigDir.
    - The `tools/linux` scripts and AppRun need their executable bit in git (`git add --chmod=+x`) when they're committed.
    - The rest is listed under L1, "After L1".
- **2026-11-03: grouped systems** (the owner's request, after a look at Batocera's and RetroBat's): a regional variant's games show in its system's card (ARCHITECTURE.md A5, "Grouped systems").
  - **What was added:**
    - Core `Config`: a system's `group` (built in only on `dreamcastnajp`, `group = "dreamcast"`; `""` takes it out), checked once every system is read (an unknown system, the system itself or a grouped one is a warning and the system keeps its card; a disabled one is a note), `SystemConfig.Group` and `DefaultGroup`, `[display] group_systems` (on by default), and `AppConfig.GroupParentOf` and `GroupMembers`.
    - Core `Library`: `GetGamesAsync` and `GetGameMediaAsync` for a set of systems, All games' query with `g.system_id IN (...)`.
    - App: `Navigator.SystemCards` folds a group's systems into its system's card (its count, shown while any member is); entering it loads the merged list (`GamesSource.ForVirtual`, with its `Members`), and the media and titles refreshes read the same systems; a config change that groups or ungroups the shown list reads it again; `--start-system` with a grouped system enters its group. The group's details list its systems with their games. Settings > Look > Group regional variants; on the group's page (X on its card) a row for each of its variants, "<variant> in this card", which stays once it's taken out, so it can be put back there; and "Show under <system>" on the variant's own page (Settings > ROM folders).
  - **Verification:**
    - `tools/verify.ps1`: every check passes; `dotnet test`, 1,341 tests: 1,340 pass and 1 is skipped. The new ones check the built-in groups (only variants, each under a system that isn't grouped, with its extensions, emulator and ScreenScraper id), turning grouping off both ways, each warning and the note, and a group's merged list (order, sort, hidden games, media).
    - Captures (a user folder with 3 Dreamcast, 4 Dreamcast (NA/JP) and 1 Saturn games, in Slab): one Dreamcast card with 7 games; inside it the PAL cases and the jewel cases side by side, and in the list layout each game's system; the details' Systems field; the settings' toggle saved as `group_systems = false` and the two cards back; the variant's page putting it back in its group (the key removed); the Dreamcast's page (X on its card) taking the variant out (`group = ""`, two cards) and putting it back (the key removed); with the Dreamcast's folder empty and 4 games in Dreamcast (NA/JP)'s, the Dreamcast's card with 4 games and only those inside.
    - **Benches** (the export, 10,000-game synthetic library, scroll scenario, 3 runs each against an export of `8c28f8b`): scroll p99 17.07–17.16 ms before and 17.15–17.20 after, 96 B allocated on the main thread and no hitches in both; our start-up's median 282 ms before (278–294) and 293 ms after (291–296), within the runs' spread. The synthetic library has no groups.
  - **Not done:**
    - A group with no system of its own (Batocera's placeholder groups) and a folder view inside a group.
    - A group's list load isn't timed on a large library: the query is All games' over fewer systems.
- **2026-11-03: Mega-CD, Sega CD and Mega-CD (JP)** (the owner's request): `segacd` ("Sega CD / Mega-CD", with `megacd` and `megacdjp` as aliases) is split into `megacd`, Mega-CD, and its regional variants `segacd`, Sega CD, and `megacdjp`, Mega-CD (JP), each in its region's box, both variants grouped in the Mega-CD's card (ARCHITECTURE.md A5, "Regional variants"; tools/console-models/README.md, "The Mega-CD and Sega CD cases"). The European system is the one a variant varies, from now on as a rule.
  - **What was added:**
    - Core: the three systems in `Defaults/systems.toml`, the same extensions, emulators and scraping ids, `megacd` where the alias was.
    - Base theme: `megacd_case` (the PAL double jewel case, 142 × 125 × 16.5 mm) and `segacd_case` (the North American long box, 144 × 207 × 21.5 mm), from `tools/console-models/sega_cd_case.py`, their art sized by ScreenScraper's scans of the owner's library; `megacdjp` in `jewel_case`, which its scans fit.
    - Console: `megacd.glb` (was `segacd.glb`), `segacd.glb` (the Sega CD on the Genesis) and `megacdjp.glb` (the Japanese Mega Drive), from `mega_cd.py`'s kinds and `mega_drive_print.py`'s Genesis and Japanese tops. Slab: Canvas's controller images for `megacd` and `megacdjp`. Classic View: Carbon's Mega-CD logo and its Japanese one.
  - **Verification:**
    - `tools/verify.ps1`: every check passes; `dotnet test`, 1,351 tests: 1,350 pass and 1 is skipped. The new ones check the variants launch and scrape as the Mega-CD from their own folders and are grouped in it, and the cases' faces have their scans' proportions.
    - Captures (a user folder with 3 European, 2 North American and 1 Japanese game and the owner's scans): one Mega-CD card with 6 games, the PAL cases, the long boxes and the jewel case side by side, the spines read whole when turned; with grouping off, each system's card in Console, Slab and Classic View.
  - **Not done:**
    - A game in an ES-DE `megacd` or `megacdjp` folder, `segacd`'s before, keeps its media and user data under `segacd`. Moving a game between a system and its variant doesn't carry them either.
- **2026-11-03: Super Famicom** (the owner's request): `sfc`, an alias of `snes` until now, is its regional variant, its games in `snes_box_vertical` (the tall box made for it on 2026-10-04, until now a per-game choice), grouped in the SNES's card (ARCHITECTURE.md A5, "Regional variants").
  - **What was added:** `sfc` in `Defaults/systems.toml` (`superfamicom` its alias; `snesna` stays `snes`'s), the base theme's `sfc` (the SNES's colour and look, the tall box), Console's `sfc.glb` (`snes.py`'s `sfc` kind), and Slab's and Classic View's Super Famicom images (Canvas's and Carbon's).
  - **Verification:** `dotnet test`, 1,354 tests: 1,353 pass and 1 is skipped (the new ones check the variant launches and scrapes as the SNES from its folders and gets the tall box); captures with the owner's scans (3 North American and 3 Japanese games: one SNES card, the wide and tall boxes side by side, the tall box's spine whole when turned; with grouping off, the Super Famicom's card in Console, Slab and Classic View).
  - **Not done:** a game in an `sfc` or `superfamicom` folder, `snes`'s before, keeps its media and user data under `snes`.
- **2026-11-03: L2, emulators on Linux** (the owner's request, and decisions: one built-in emulators file per OS, each emulator searched for where it's installed, every built-in system, Windows' names).
  - **What was added:**
    - Core: `ConfigLoader` split into partial files (its own commit: it was 1,667 lines); `emulators.windows.toml` and the Linux files (`BuiltInDefaults`, `ConfigSources.PlatformSettings` and `PlatformSystems`, `ConfigWriter`'s defaults from the OS's file first); `executable` and `core` lists and list variables; `Launching/ProgramSearch` (the PATH, the newest `*` match), used by `LaunchService`, the install check and the Emulators page; `Launching/DesktopEntry` and `PortableProcessRunner`'s `.desktop` and `.sh` games; a missing working folder made.
    - `Defaults/emulators.linux.toml`, `systems.linux.toml` and `settings.linux.toml`, made from the Windows profiles by a one-off script (not kept: the files are maintained by hand): 428 Linux profiles, all but 5 (DeSmuME, Lightspark, LinApple, Nestopia UE, Plastic) with Windows' ids and names, and 87 systems with Linux values.
    - App: the Emulators page on Linux has no folder rows, shows each program where it was found, and points every profile sharing `{retroarch}` at a chosen program by changing the variable.
  - **Verification:**
    - Windows: `dotnet build`, 0 errors; `dotnet test`, 1,380 tests: 1,379 pass and 1 is skipped. Godot's C# build passes.
    - Linux (WSL): 1,377 tests without the benchmarks: 1,316 pass and 61 skip. The first run failed 12, the Steam tests, which test Windows' shortcuts and now load Windows' defaults on any OS.
  - **Not done:**
    - The owner's test (2026-11-03, CachyOS and Linux Mint VMs): a Mega Drive game launched through the built-in profiles and was scraped. The rest of [manual-tests.md](manual-tests.md#linux-emulators-found-on-their-own) (a standalone emulator, a desktop shortcut) is still to run. Eden's Linux places are a guess (`eden`, `Eden*.AppImage`).
    - A Steam `.desktop` shortcut starts its game, but the launcher follows Steam's own process, which ends at once (L3). Windows programs through Wine or Proton aren't offered.
- **2026-11-04: L3, parity on KDE** (the owner's request and order, and decisions: logind for the power menu, no password prompts, the default ROM folders' names matched exactly, no fix for the foreground after a game).
  - **What was added:**
    - Core `Platform/Linux`: `LinuxNativeMethods` (libc's `kill`, libsystemd's sd-bus), `LinuxPowerControl` (logind's `Reboot`, `PowerOff`, `Suspend`, offered where `CanReboot`, `CanPowerOff`, `CanSuspend` say "yes"), `LinuxDeviceStatus` (`/sys/class/power_supply`, `/sys/class/net`, `/proc/net/route`, `/proc/net/wireless`) and `LinuxFileLocations` (`/proc/self/mountinfo`), replacing `PortableDeviceStatus` and `PortableFileLocations`.
    - `PortableProcessRunner`: the game in a process group of its own (`setsid`), followed until the group is empty and killed whole; the program checked before `setsid` is given it.
    - `ConfigLoader`: `rom_dirs` compared as `MediaFolder` compares folders (ignoring case on Windows only).
    - App: the power control built and asked on a worker in the warm-up; the settings' battery row no longer says Linux doesn't read it.
  - **Verification:**
    - Windows: `dotnet build`, 0 errors; `dotnet test`, 1,412 tests: 1,402 pass and 10 skip (the Linux-only ones, and the placeholder images' real folder). A capture of the power menu after the warm-up change.
    - Linux (WSL): 1,409 tests without the benchmarks: 1,350 pass and 59 skip. The stub-launcher tests run there now; logind is asked for real (its `Can*` only); the battery and network readers run against made-up `/sys` and `/proc` on both OSes and against WSL's own. A launch test timed the same before and after (5.1 s), so following the group adds no wait.
    - `tools/linux/make-appimage.ps1`: `OdysseyLauncher-0.22.1-linux-x86_64.AppImage`, its smoke run and its launch smoke run (now through `setsid`) pass.
  - **Not done:**
    - The owner's test in the VMs ([manual-tests.md](manual-tests.md#linux-parity-on-kde)).
    - Steam games followed through `registry.vdf`, and Vita3K's XDG folders: moved to L3b.
    - A drive that isn't mounted isn't listed in the pickers; a program that makes a session of its own escapes the game's process group.
- **2026-11-04: L3b, Steam and Vita3K on Linux** (the owner's request, and decisions: Steam through `registry.vdf` alone, its processes only if the VMs need them; a Steam shortcut runs its own command; no Flatpak Vita3K).
  - **Steam** (its own commit):
    - Core `Platform/Linux`: `LinuxSteamClient`, the keys `WindowsSteamClient` reads, from `~/.steam/registry.vdf` or Flathub's `~/.var/app/com.valvesoftware.Steam/.steam/registry.vdf` (the one written last), with a KeyValues reader of its own; `SteamPID` checked in `/proc`. `PlatformServices.CreateSteamClient` gives it on Linux.
    - Core `Launching`: `SteamShortcut` reads a `.desktop` shortcut's app id, the first `steam://` argument of its `Exec` line; the "Steam isn't installed" message no longer says Windows.
    - **Verification:** Windows: `dotnet build`, 0 errors; `dotnet test`, 1,441 tests: 1,431 pass and 10 skip. Linux (WSL): 1,438 without the benchmarks: 1,379 pass and 59 skip. The 29 new tests read made-up registries (Steam's layout, case, comments, Flathub's, both, half-written and over-nested files) against a made-up `/proc`, Steam's `.desktop` shortcuts and others, and launch a `.desktop` Steam game with Linux's defaults through a scripted client.
    - **Not done:** whether Linux's Steam saves `Apps/<id>/Running` while a game runs, and Flathub's `SteamPID`, are the owner's test in the VMs ([manual-tests.md](manual-tests.md#linux-steam-and-vita3k)). Linux's `RunningAppID` stays 0 (Valve's issue 9672).
  - **Vita3K** (its own commit):
    - Core `Launching`: `Vita3KGames.LinuxStorageFolder`, Vita3K's Linux rules from its source (`app_init.cpp`, `config.cpp`, master `f34f11e`): `portable` beside the AppImage or the real program (links followed), else `pref-path` in `$XDG_CONFIG_HOME/Vita3K/config.yml`, else `$XDG_DATA_HOME/Vita3K/Vita3K`; `LaunchService.LocalApplicationData`, and each OS's rules picked at launch.
    - **Verification:** Windows: `dotnet test`, 1,444 tests: 1,433 pass and 11 skip (the new one is the linked program, as this Windows user can't make a symbolic link). Linux (WSL): 1,441 without the benchmarks: 1,382 pass and 59 skip. The new tests check the Linux order (the XDG config's `pref-path`, not one beside the program; a relative one; portable beside the AppImage and beside a linked program's target) and a launch booting a game from each OS's preference folder.
    - `tools/linux/make-appimage.ps1`: the AppImage, its smoke run and its launch smoke run pass.
    - **Not done:** a real Vita3K and Steam in the VMs ([manual-tests.md](manual-tests.md#linux-steam-and-vita3k)); a Flatpak Vita3K (Flathub has none).
- **2026-11-04: L4, videos and manuals on Linux** (the owner's request, and decisions: FFmpeg, an LGPL decode-only build from its pinned source tarball; PDFium from pdfium-binaries, pinned; both bound by hand, loaded from the AppImage only, their licences in it and the README; the proposals accepted: Ubuntu's C tools, committed test videos, no Matroska or WebM).
  - **Videos** (its own commit):
    - `tools/linux/setup.sh` builds FFmpeg 9.0.2 (its tarball's SHA-256 taken from a copy whose signature checked out against FFmpeg's release key) with Ubuntu's gcc and nasm: configured with `--disable-everything`, then the H.264, HEVC, VP9, AAC, MP3 and Opus decoders, their parsers, the MP4 demuxer, swscale and swresample, as shared libraries (9.9 MB, 2.6 MB compressed); configure 23 s and the build 53 s on 12 threads. Built against Ubuntu 24.04's glibc it needed 2.35 for `hypot` alone, so `glibc-floor.h` binds the old one; `make-appimage.sh` now checks every ELF file in the AppImage against 2.34. `ffmpeg-abi.c` prints the struct offsets and constants the bindings use; two of the first guesses were wrong, which `FfmpegAbiTests` exists to catch.
    - Core `Platform/Linux`: `FfmpegVideoDecoder`, `FfmpegNativeMethods`, and `BundledLibraries`, which loads a library group by full path from beside the executable, its `../lib` or beside Core, behind names no system has (`odyssey-<file>`); FFmpeg's `$ORIGIN` runpath was dropped, as configure expands `$$` itself, in favour of loading in dependency order.
    - **Verification:** Windows: 1,451 tests, 1,433 pass and 18 skip (the new Linux-only ones). Linux (WSL): 1,448 without the benchmarks, 1,395 pass and 53 skip; the video tests run there now from committed videos (`make-test-videos.sh`, 97 KB in all), every codec decoded with the right colours and sound, and FFmpeg mapped only from beside the tests.
  - **Manuals** (its own commit):
    - `setup.sh` fetches pdfium-binaries' `chromium/8138` (glibc 2.16; 8.3 MB). Core `Platform/Linux`: `PdfiumRenderer` and `PdfiumNativeMethods`, every call under one lock. PDFium's sizes are already turned by a page's `/Rotate` (a 300 × 400 page turned 90° is 400 × 300), as Windows' are.
    - **Verification:** Windows: 1,452 tests, 1,433 pass and 19 skip. Linux (WSL): 1,449 without the benchmarks, 1,403 pass and 46 skip; the PDF tests run there now, with PDFium mapped only from beside the tests. `tools/linux/make-appimage.ps1`: the AppImage (130.1 MB, 6.8 MB more than L3b's), its 23 ELF files within glibc 2.34, its smoke run and launch smoke run pass. Windowed in WSLg on lavapipe, the AppImage played a 640 × 480 H.264 4:4:4 video (its sound is the tests' to check, and the VMs'), and showed a manual's pages (opened in 36 ms, a page drawn in 23 ms) and both cards' thumbnails ([captures](perf/linux-l4/captures.jpg)).
    - **Not done:** the VMs: real videos and manuals, the sound, the CPU a video costs, and FFmpeg and PDFium mapped from the AppImage's mount ([manual-tests.md](manual-tests.md#linux-videos-and-manuals)). L5, the release job, wasn't started.
- **2026-11-05: L5, the Linux release** (the owner's request, and decisions: both exports on the Windows runner, the AppImage made and checked on ubuntu-24.04 with FFmpeg's build cached, one release job; the floor proved in a glibc 2.34 container; updates both ways; AppStream metadata; FFmpeg's source by its URL).
  - **What was added:**
    - `.github/workflows/release.yml`: a `version` job (the tag and `CHANGELOG.md`'s notes, before any build), the Linux export on the Windows runner, a `linux` job (`setup.sh`, `test.sh`, `make-appimage.sh`, `smoke.sh`, then a headless run in `almalinux:9` with `APPIMAGE_EXTRACT_AND_RUN=1`), and a `release` job attaching the zip and its `.sha256`, and the AppImage with its `.sha256` and `.zsync`. FFmpeg's build is cached by `ffmpeg_recipe` (`common.sh`), and its tarball fetched only for a build.
    - `tools/linux/`: `setup.sh` uses sudo when it isn't root and installs `zsync`, `appstream` and `fuse3` where missing; `make-appimage.sh` puts `io.github.geekrhapsody.OdysseyLauncher.appdata.xml` in `usr/share/metainfo` and the desktop entry, renamed to the id, at the root and in `usr/share/applications`, validates them with `appstreamcli validate-tree --no-net` (appimagetool validates them again), and embeds zsync's update information (`latest`, or `latest-all` for a pre-release), writing the `.zsync`.
    - Core: `UpdatePackage` (`Zip`, `AppImage`), the AppImage found by its exact name as the zip is, downloaded beside the `.AppImage` file and checked for its magic; `IUpdateInstaller.Package` and `Target`; `LinuxUpdateInstaller`; `PlatformPaths.AppImageFile`. App: `AppUpdater` asks the installer what it replaces.
  - **Verification:**
    - Windows: 1,457 tests, 1,434 pass and 23 skip. Linux (WSL): 1,457 without the benchmarks, 1,411 pass and 46 skip; the new ones replace a fake AppImage (its name and mode kept), restart it with its arguments and working folder once the stand-in launcher has quit, and leave everything as it was when the rename fails.
    - `make-appimage.sh`: the metadata validates (two pedantic hints: the id's capitals and no `<releases>`); the `.zsync` names the AppImage by a relative URL; `--appimage-updateinformation` prints the string.
    - End to end in WSLg: 0.22.1 offered 0.22.2 from a local feed, downloaded and checked it, replaced its own file and restarted as 0.22.2 with `--user-dir`, which found itself the newest. The first try left the old version mounted while the new one ran (the runtime's mount point, fd 1023, inherited down to the new runtime); the restart now closes inherited files, and only the new mount remained.
    - In an AlmaLinux 9 chroot (glibc 2.34) the AppImage's headless run prints its `Launcher.Core` line in 4 s, unpacked rather than mounted, with `libicu` installed.
  - **Not done:**
    - The workflow hasn't run on GitHub: its first run (by hand, then a tag) is the owner's. actionlint wasn't run.
    - The launch smoke run in the container: PowerShell 7.6.9 found none of its own modules on AlmaLinux 9 (in a chroot), cause not found.
    - The VMs: a released AppImage, its update through "Check for updates" from one release to the next (the first possible is from the first release with this code), and through AppImageUpdate or Gear Lever ([manual-tests.md](manual-tests.md#linux-the-release)).
    - The engine's own arguments (`--resolution`, `--quit-after`) don't survive a restart, on either OS: `OS.GetCmdlineArgs` doesn't give them.
- **2026-11-08: the console theme's Vectrex card, its tube a video** (the owner's request: its screen's animation was choppy, made before models could play videos; fix it, and propose which other cards to fix the same way; then, on a first version whose overlay was a part of the model: it seemed to float in front of the monitor, so follow the other video cards).
  - **What was added:**
    - `godot/themes/console/videos/vectrex.mp4` and `[systems.vectrex] video` in the console theme, and `vectrex.glb` rebuilt: the same console, controller and cartridge, its tube's glass the `video` material (its still the power-on screen), the four faces swapped behind the bezel and the dark tube in front of them gone. The game's overlay is the video's, sliding down into place over the glass and back up and out, so the clip moves only the cartridge, the joystick and the buttons. 8,096 triangles (10,336 before), 4 materials (4), 2 textures (1).
    - `tools/console-models/vectrex_video.py` (new) draws the tube frame for frame with `vectrex_print.py`'s `Face` and `beam()`, and encodes it with `card_video.py`: 240 frames at 30 fps, 256 × 320, 233 KB. `vectrex_layout.py` has the clip's timing (8 s, as before; the shots and the shield moved to where the ship turns), which `vectrex.py`'s clip and the video share. `vectrex_print.py` draws the atlas without the old screens, and the glass's still.
    - `card_video.py` encodes without B-frames: Media Foundation ignores the MP4 edit list that takes back their delay, so on Windows every card video came two frames after its clip (measured with Core's decoder: the first frame at 66.7 ms, and at 0 without B-frames).
    - Docs: A6 (Card videos), a decisions-log entry, THEMING.md (the Console theme; Card videos: `-bf 0` in the ffmpeg command), tools/console-models' README and HISTORY, the theme's comments and `CHANGELOG.md`.
  - **Verification:**
    - `dotnet test`: 1,483 tests, 1,460 pass and 23 skip. `inspect-model --kind=system`: 8,096 triangles (30,000), 4 materials (8), 2 textures (4), clip `focused`, the same size as before. `inspect-theme` on the console theme: no warnings (its one error is that a built-in theme can't be on the list).
    - Before encoding, the video's first and last frames are the still, pixel for pixel. A script checked the game's geometry (no bolt crosses another rock, no rocks overlap or leave the play area), and contact sheets of the frames were checked before the model was built.
    - Captures (movie mode, 1280×800, a user folder with one empty Vectrex game): the whole clip on the system's details screen, the overlay sliding in and out on the glass, the game in step with the joystick and the buttons, the loop seamless; the card in the systems grid at 1920×1080.
    - Benches (`bench-export.ps1 -SkipExport`, one export with its `themes/console` Vectrex files as committed and as changed; the same user folder, the Vectrex focused by `--start-system=vectrex --nav-script=back`, 900 frames; 1280×800 windowed, mobile/d3d12, 5 warm runs each): p99 17.01–17.08 ms before and 17.00–17.05 after, no hitches; GPU 0.14 and 0.13 ms; render CPU 0.24–0.26 and 0.26–0.28 ms; main-thread allocation the same (366 and 367.5 KB over a run); textures 293.7 and 294.8 MB; working set 400–404 and 424–427 MB (the decoder, while the video plays; one run 456).
  - **Not done:**
    - The theme's other 13 videos still have B-frames, so on Windows they come two frames (67 ms) after their clips until they're encoded again.
    - The wiki's Creating-themes has THEMING.md's ffmpeg command for card videos without `-bf 0`; it wasn't pushed.
    - The frame the video lags the model by at 60 frames a second wasn't looked into.
- **2026-11-08: the console theme's Amiga card, its screen a video** (the owner's request, after the Vectrex: a video animation for the Amiga as well, in the recent video cards' style).
  - **What was added:**
    - `godot/themes/console/videos/amiga.mp4` and `[systems.amiga] video` in the console theme, and `amiga.glb` rebuilt: the same Amiga 500 and 1084S, the monitor's glass the `video` material (its still Kickstart 1.3's hand), the two screens laid over it gone, the floppy's two sides in the printing's atlas (the media atlas gone). 12,204 triangles (12,972 before), 7 materials (7), 2 textures (2). The clip is 12 s (8): the floppy brought in and out as the C64's is (no hop or flip), SPACE, ↑ and ↓ pressed in step with the game, the eject before the reset.
    - `tools/console-models/amiga_video.py` (new) draws the screen frame for frame (Kickstart's hand, the boot block's black, the decrunch, the title, the game, the reset) with `amiga_print.py`'s pieces, and encodes it with `card_video.py`: 360 frames at 30 fps, 380 × 272, 443 KB. `amiga_layout.py` has the clip's timing, which `amiga.py`'s clip and the video share; `amiga_print.py`'s title is animated (`title(t)`), its floor drawn with numpy and moved along or towards the viewer, and it writes the glass's still. The helpers in `amiga.py` that other cards import (`curved`, `paint`, `rounded`, `solid`) are unchanged.
    - Docs: A6 (Card videos), THEMING.md (the Console theme, Card videos), tools/console-models' README and HISTORY, the theme's comments and `CHANGELOG.md`.
  - **Verification:**
    - `dotnet test`: 1,483 tests, 1,460 pass and 23 skip. `inspect-model --kind=system`: 12,204 triangles (30,000), 7 materials (8), 2 textures (4), clip `focused`, the same size as before. `inspect-theme` on the console theme: no warnings.
    - Before encoding, the video's first and last frames are the still, pixel for pixel. A script checked the game's geometry (no laser crosses another enemy, no enemies overlap or come near the ship, all in the play area), and contact sheets of the frames were checked before the model was built.
    - Captures (movie mode, 1280×800, the same user folder with an empty Amiga game): the whole clip and the next loop's start on the system's details screen, the floppy in and out, the screen in step (the decrunch while the drive light flickers, the title, the game, black at the reset, the hand), the loop seamless; frame differences show SPACE, ↑ and ↓ going down as the screen starts the game, climbs and dives.
    - Benches (`bench-export.ps1 -SkipExport`, one export with its `themes/console` Amiga files as committed and as changed; the same user folder, the Amiga focused by `--start-system=amiga --nav-script=back`, 900 frames; 1280×800 windowed, mobile/d3d12, 5 warm runs each): p99 16.98–17.09 ms before and 17.01–17.05 after, no hitches (a first set after had two runs at 17.8 and 18.1 ms with the GPU's time up too; a second had none); GPU 0.15–0.16 ms both; render CPU 0.25–0.27 and 0.29–0.30 ms; main-thread allocation the same (366 and 367.6 KB over a run); textures 304.9 and 301.2 MB (the media atlas gone); working set 414–420 and 442–448 MB (the decoder, while the video plays).
  - **Not done:**
    - The game is played on the keyboard: the set has no joystick.
- **2026-11-09: sort titles** (the owner's request: stylised titles don't sort well, so let the user give a game the name it sorts by; ES-DE gamelists' `sortname` imported too, and the keyboard starting from the game's title).
  - **What was added:**
    - `userdata.db` migration 0005: `game_overrides.sort_name`, the user's sort title. `sort_title` is now its key, else the title's, so the grid queries' order is unchanged (A4). `SetSortTitleOverrideAsync` writes it, a title edit leaves the key alone when a sort title is set, and Reset this game clears it.
    - The game's metadata panel has a Sort title row after Title ("From the title" until the user types one). The keyboard starts from the title in use, typing the title back unchanged stores nothing, and Y sorts it by its title again.
    - Grid rows carry the sort title, and the letter jump goes by it.
    - The ES-DE gamelist import reads `<sortname>` and fills it where the game has none.
    - Docs: A4 (Imported gamelists, userdata.db, Grid queries), a decisions-log entry and `CHANGELOG.md`.
  - **Verification:**
    - `verify.ps1` passes: 1,486 tests, 1,463 pass and 23 skip (four new or extended for sort titles: order in a system, All games and Favourites, a title edit keeping it, a rescrape and Reset, the gamelist reader and import). On Linux (`test.sh`): 1,483 without the benchmarks, 1,437 pass and 46 skip.
    - The grid query benchmark (Debug test run, 10,000 games): a median of 19.6 ms before and 20.5 ms after (budget 45). For 632 games: 1.3 ms before and 1.0 ms after.
    - Captures (1280×800, a copy of the made-up-games library, SNES in the list layout): the migration on an existing userdata.db; the panel's new row; the keyboard opening with "Apex Circuit"; a sort title typed through the keyboard moving Apex Circuit between Mooncrest Chronicle and Puck Rush with focus kept; letter jumps treating it as an O; Y putting it back first.
  - **Not done:**
    - Discs: a sort title's key (as a user title's) has no disc suffix, so discs given the same sort title sort by game id, not disc number.
    - The details screen doesn't say a game has a sort title.
- **2026-12-01: Saturn (JP)** (the owner's request): `saturnjp`, an alias of `saturn` until now, is its regional variant, its games in `jewel_case` (the CD jewel case Japanese Saturn games came in), grouped in the Saturn's card (ARCHITECTURE.md A5, "Regional variants"); `saturn` keeps the box shaped by each game's art.
  - **What was added:** `saturnjp` in `Defaults/systems.toml` and `systems.linux.toml` (no alias), the base theme's `saturnjp` (the Saturn's colour and look, the jewel case), Console's `saturnjp.glb` (the white Saturn of Japan, the HST-3220, and its white pad: `saturn.py`'s `saturnjp` kind, measured from photographs), Slab's image (Canvas's `saturnjp`) and Classic View's logo (Canvas's Japanese Saturn logo; Carbon has none).
  - **Verification:** `tools/verify.ps1` passes: 1,518 tests, 1,496 pass and 22 skip (the new ones check the variant launches and scrapes as the Saturn from its own folder, is grouped in it and gets the jewel case); on Linux (`test.sh`), 1,515 without the benchmarks: 1,469 pass and 46 skip; the black Saturn's card builds as before. Captures (3 European and North American and 3 Japanese games with placeholder art): one Saturn card, the tall boxes and the jewel cases side by side; with grouping off, Saturn (JP)'s card in Console (its clip: the lid, the CD, the green power light), Slab and Classic View.
  - **Not done:** a game in a `saturnjp` folder, `saturn`'s before, keeps its media and user data under `saturn`.
- **2026-12-01: The Saturn jewel case** (the owner's request): `saturnjp`'s games are in `saturn_jewel_case`, the jewel case sized by ScreenScraper's Japanese art (a 1:1 cover, a 792 × 680 back, a 37 × 680 spine: 145.32 × 125 × 8.31 mm), built by `BoxTemplateGenerator` as `psx_jewel_case` is (ARCHITECTURE.md A7), instead of `jewel_case`, which cropped the cover's top and bottom and a quarter of the spine.
  - **Verification:** `dotnet test` passes: 1,537 tests, 1,515 pass and 22 skip (one new: the three faces' aspects and UV spans; the Saturn (JP) template test now expects `saturn_jewel_case`); the other generated models are unchanged byte for byte. Captures (1280×800, Slab, the owner's 12 Japanese Saturn games' art): every cover whole beside the hinge strip, its Sega Saturn strip included; turned, the spine whole from the SEGA SATURN mark to the catalogue number.
- **2026-12-01: The Saturn jewel case opens at launch** (the owner's request): `saturn_jewel_case` is built as a real jewel case (`SaturnJewelCaseBuilder`, from photographs of open ones): the base holds the black tray (its ribbed strip, which stays when the lid opens, a deck round the disc well, the toothed hub), the lid is the booklet with its tabs on two hinge arms, and the disc's face shows the game's `label` art, streamed like any slot's, its data side black (ARCHITECTURE.md A7, "The Saturn jewel case"). Its `launch` clip opens the lid, lifts the disc off the hub by its edge and brings it out. The game-template material budget is 5. A model with a launch clip and no focused clip now closes back up after the game. The first version (two plain boxes, the strip opening with the lid, a flat tray) was rebuilt the same day at the owner's review.
  - **Verification:** `dotnet test` passes: 1,539 tests, 1,517 pass and 22 skip (two new: the clip and the disc hidden at rest, and the material budgets by kind); the model regenerated, nothing else changing (the arcade cabinet and TV byte-identical with the shared palette). Movie-mode captures of the clip in the grid and zoomed, with and without a disc scan, and the grid after returning from the fake emulator (the case shut; before the fix it stayed open). Exports before (`0fff9a1`) and after, measured ([perf/saturn-jewel-case.md](perf/saturn-jewel-case.md)): video memory +0.1 MB dedicated and +0.2 MB of textures; Windows' committed memory +16 MB while browsing in most runs, which the before build reaches anyway after one launch; scrolling 2,000 Saturn (JP) games, no hitches either way, p99 17.09 → 17.10 ms, GPU 0.20 → 0.36 ms a frame, uploads 5,880 → 7,860.
  - **Not done:** the other jewel cases and the cartridge boxes keep the fallback spin; clear plastic isn't drawn (only its edges); the disc comes out where the case is, so in a grid's corner it stays there.
- **2026-12-01: Every jewel case opens at launch** (the owner's request, after reviewing the Saturn case's: its ribbed strip and the tray beside it were level): `jewel_case`, `psx_jewel_case`, `dreamcast_jewel_case` and `megacd_case` open as `saturn_jewel_case` does, all five built by one `JewelCaseBuilder` from a spec each (ARCHITECTURE.md A7, "The jewel cases"), the PAL Dreamcast's and Mega-CD's leaving Blender (the Dreamcast's band image is still drawn by `dreamcast_jewel_case_print.py`, and committed). From photographs of open cases (Wikimedia Commons'), each tray's deck is sunk 2 mm below its strip in a pocket between the base's walls, the well 0.6 mm further, the strip's ribs run along it, the lid's booklet tabs are on its top and bottom walls, and the hub is a raised collar the disc rests on with twelve teeth round a dark middle. At the owner's word to stay within the triangle budget, the lid and the base are plain chamfered boxes with square corners: 960 to 1,006 triangles a case (Saturn's 1,452 before). The theme gives every jewel case's disc its scan, else the blank silver disc. `psx_jewel_case` is 15.49 mm deep (13.4), `jewel_case`'s spine face a CD inlay's spine (6.71 × 123.4, where the whole side cropped most scans' ends), the PAL cases' seams 3.03 mm back from the front. `segacd_case`, a long box, doesn't open. `all_games.py` joins a template's parts, so the All games card can still be rebuilt (not rebuilt here).
  - **Verification:** the model tests pass (313, the jewel cases' as two theories over the five: their faces' aspects and UV spans, and the clip, the disc hidden under the lid at rest and its slot chain); the other generated models are unchanged byte for byte. Renders of each case closed and open from above at angles (a throwaway viewer posing the clip), the strip standing over the sunk deck; movie-mode captures of each case's clip in the app, zoomed (Saturn (JP) and two made-up games' PlayStation and Dreamcast cases with disc scans, the owner's Mega-CD and Mega-CD (JP) games without); the five systems' grids before and after, the closed cases alike. A test build of the All games card came out as the committed one. Exports before (`e89b3e7`) and after, measured ([perf/jewel-cases.md](perf/jewel-cases.md)): scrolling 2,000 games in each template, no hitches either way; the Saturn case's GPU 0.36 → 0.32 ms a frame; the PlayStation case's 0.20 → 0.33 ms, its disc art a third more uploads (5,880 → 7,857); working set about +12 MB and video memory +4 MB in both, the four more models with clips loaded at boot.
  - **Not done:** clear plastic isn't drawn (only its edges); the disc comes out where the case is, so in a grid's corner it stays there; the cartridge boxes keep the fallback spin.
- **2026-12-01: The PlayStation 2 cases open at launch** (the owner's request: a launch clip like the jewel cases' for the PS2 clamshells): `ps2_clamshell` and `ps2_clamshell_blue`, still built in Blender by `playstation_clamshell.py` so the closed case the owner approved is unchanged, are hollowed to 1.2 mm of plastic and cut in two by booleans: the lid, which swings on the spine's front edge, with the manual inside (its front the cover's art) held by two clips; and the base, its inside from a photograph of an open case on Wikimedia Commons (a ring round the disc with four guards, the hub with its PUSH button, the memory card holder's brackets, which the PAL cases of their years had too). The disc's face is the `label` slot (its scan, else a blank silver disc). The `launch` clip (1.8 s) swings the lid open to 162°, past square so the manual faces the viewer, then the hub lets the disc go and it's lifted by its far edge and brought up and out towards the viewer. The nodes are named so the lid is drawn first (`lid_hinge`, `spindle`, `tray`). 1,635 triangles, five materials, two textures (ARCHITECTURE.md A7, "The PlayStation 2 clamshells open").
  - **Verification:** `dotnet test` passes: 1,546 tests, 1,524 pass and 22 skip (two new, a theory over the two cases: the clip, the disc hidden behind the lid and the seam at rest, its slot chain, the lid the first part; the PlayStation clamshells' material lists checked with the disc's). The models regenerate byte for byte; the PSP's build is unchanged but for the exporter's version, and isn't replaced. Renders of the clip in Blender from the front, from above at an angle and down onto the hinge (a throwaway viewer); movie-mode captures in the app of the launch in the grid and zoomed, the black case with a disc scan and the blue one without, the case closed again after the fake emulator; the closed grid before and after alike. A test build of the All games card worked (7,070 triangles with the case's inside; not rebuilt). Exports before and after measured ([perf/ps2-clamshell.md](perf/ps2-clamshell.md)): scrolling 2,000 PS2 games with the owner's scans, no hitches, 100% textured, GPU 1.77 → 1.99 ms a frame (2.94 with the base drawn first), uploads 5,895 → 7,860, working set +14 MB. This session's machine drove no display, so every run's frames were paced at 17.68 ms and its GPU times are about nine times the jewel cases' runs.
  - **Not done:** the PSP case doesn't open; the clear sleeve isn't drawn; the disc's art streams for every visible case though it shows only at launch, and art twice ScreenScraper's size (the made-up games') outran the decode workers in the scroll bench, a quarter of the visible slots textured; the jewel cases still draw their base first; the disc comes out where the case is, so in a grid's right-hand column it leaves the screen.
- **2026-12-03: A launching game draws over the grid's labels** (the owner's report: in a grid with labels, an opening jewel case's lid and disc went under the titles around it). While a game launches, and until its clip has blended back, the titles go behind the 3D as they do while a game is inspected (`ItemGrid.LaunchShown`, `InfoOverlay.TitlesBehind`; ARCHITECTURE.md decisions log). The labels' own hiding tests the item's resting box, which a launch clip's parts leave.
  - **Verification:** builds and `tools/verify.ps1`; captures at 1280×800 of a Dreamcast game launching in the middle of the second row, before and after, at the same frames: before, "Drift Lantern" showed over the opening lid; after, the lid is over it. PS2 launches in the grid with labels at 6 and 4 columns looked right.
  - **Not done:** no capture of the clip blending back after the game (the labels stay behind for its 0.25 s).
- **2026-12-09: A game's box follows its region; the regional variant systems go** (the owner's design, after RomM put every Japanese Saturn game in the European case: ARCHITECTURE.md A5, "Regions"). A theme's `[systems.<id>.region_templates]` names a template for a region's games; a game's region is its file name's tag, else RomM's `regions`; it takes a region's template when all its regions have the same one.
  - **What changed:** `RegionCodes` (names, codes and GoodTools' letters as ScreenScraper's codes, LaunchBox's map moved into it), `RegionTemplates.Pick`, the region levels in `ModelResolver` (A7, before each theme's system level), `ThemePlan.Regions` and their candidate lists, `GameRow.Regions` from the grid queries, `GamesSource.BindTemplates` picking by region, RomM's `regions` stored for an untagged remote game. memory-card's tables reproduce the variants' boxes (and a US Mega-CD game gets the Sega CD's long box). `dreamcastnajp`, `megacdjp`, `sfc` and `saturnjp` are gone, their ids aliases again; `segacd` is ungrouped; no system is grouped by default; Settings > Appearance > Group regional variants is Group systems.
  - **Verification:** `tools/verify.ps1` passes: 1,772 tests, 1,750 pass and 22 skip; on Linux (`test.sh`), 1,769 without the benchmarks: 1,714 pass and 55 skip (new: region codes, the pick rule, the theme table, the resolution order, RomM's regions in the grid rows, a user's own `saturnjp`). Captures of Saturn, Dreamcast, Mega-CD and SNES games of each region in Memory Card, Console and Classic View. [perf/regions.md](perf/regions.md): the grid queries take about 2.5 ms more per 10,000 games; scrolling is the same.
  - **Not done (the owner's choices):** the variants' favourites, play history and media aren't carried across; a game's folder doesn't give its region; an alias folder beside the system's own isn't scanned, so a `saturnjp` folder's games must be moved into `saturn`.
- **2026-12-13: P1, the profile picker** (the owner's request and design: ARCHITECTURE.md A5 Profiles, "The picker", "Avatars", "A game played as another profile"). The power menu's one Profile picker row opens a Switch-style row of avatars with a + tile; each profile has an avatar, built-in or an image; a system's `profile_picker` asks who's playing before its games, and that profile plays that one game.
  - **What changed:** phase 0, a launch's own time logged (`LaunchRunningEventArgs.Prepared`, "ms to prepare") and `launch-smoke.ps1 -Runs -Profiles`; phase 1, `LaunchService.LaunchAsync`'s player (the profiles read once a launch; saves, PC games' swap and found folders, and the play session all its own; `current` never written), `IPlayHistory.BeginSessionAsync`'s profile, `profile_picker`, `avatar`, `Core/Profiles` (`Avatars`, `AvatarImages`); phase 2, `tools/avatars/` and `godot/avatars/` (24, BC7 with mipmaps); phase 3, `ProfilePicker`, `AvatarChooser`, `AvatarTile`, `AvatarTextures`, `AvatarLoader`, `shaders/rounded_image.gdshader`, the power menu's row, the status indicators' avatar, the Profiles page's avatars and "Change their avatar", the system page's option, the picker before a launch (`Navigator.PlayerWanted`), `--open=profile-picker|avatars`.
  - **Verification:** `tools/verify.ps1` passes; `LaunchAsProfileTests` (a game as another profile through MAME's options, DuckStation's written config, PPSSPP's storage, PCSX2's cards and a PC game's swap; nothing of the current profile's changed after a failed, quick-exit or cancelled launch), `AvatarImagesTests`, `AvatarsTests` and the config's. Launch bench (`launch-smoke.ps1 -Runs 11` on the export, median ms to prepare, the first run's scan left out): profiles off 18 before, 18 after phase 1, 18 after phase 3; profiles on 19, 20, 19. Scroll bench (`bench-export.ps1`, synthetic library, before and after phase 3): p99 16.97 and 16.97 ms, main-thread allocation 96 B in every run of both, textures 288.8 MB in both. Captures of the picker with 1, 3 and 8 profiles at each UI size, the avatar chooser at each, the picker before a launch, the power menu and the Profiles page; a nav-script run played a game as Ana from the picker with the fake emulator (saves in `saves/ana/`, the session Ana's, `current` still Claudio), Back cancelled one, a click switched profile, and the chooser changed an avatar.
  - **Not done:** no capture of adding a profile from the + tile (the keyboard's Done isn't a nav-script step; the owner's manual test covers it); the risk of a profile removed between the picker and the launch isn't guarded (its folder would be made under the gone id), pending the owner's answer.
- **2026-12-13: P2, Admin and User profiles** (the owner's design and answers: ARCHITECTURE.md A5 Profiles, "Roles", "The PIN", "Adding, removing and roles", "The upgrade, and a config with no Admin", "The start-up picker"). A profile is an Admin or a User; what a User can't do is hidden entirely; an Admin's PIN is asked when switching to it, playing one game as it, and at start-up after an Admin.
  - **What changed:** phase 2, Core: `Profile.Role` and settings.toml's `role`, `ProfileRules` (each `AdminRight`, adding, removing, editing, roles, PINs, the start-up picker), `Pins` (PBKDF2-SHA256 into secrets.toml's `[profiles.<id>] pin`) and `PinLock`, the first listed made the Admin when none is. Phase 3, the app: the grids' X, Menu, F5, Shift+F5, T and hints; Settings home, About and Profiles for a User; the picker's three uses (`PickerUse`), X only where it edits; the edit screen's rows by the rule, with PIN and role rows; `PinPad`; the start-up picker (`UiPanel.Pinned`, so Menu stops at it); an Admin's panels closed when the current profile becomes a User; `--open=pin`; the nav script's log naming the focused row. Phase 4, these docs.
  - **Verification:** `tools/verify.ps1` passes; `ProfileRulesTests` (every role adding every role, the last Admin refused while others remain then allowed alone, a User editing itself and refused another, roles, PINs, each right), `PinsTests` (a right and a wrong PIN, salts, broken hashes, the lock) and the config's (roles, an upgrade, a config with no Admin, the hash written to secrets.toml and read back). A nav-script walk as a User (82 steps: X on both grids, Y, Menu in a system's games, every row of Settings, About and Profiles, the power menu, X on its own tile and another's) found none of 35 Admin-only panels and rows; the same walk as an Admin found them. Captures of a settings page, a game's and a system's options and the details screen as a User and as an Admin, PIN entry (and a wrong one), PIN setting, the start-up picker, a User's Profiles page and picker, at each UI size. Scroll bench (`bench-export.ps1`, synthetic library, 5 runs each): p99 16.97–17.00 ms before, 16.95–16.99 after, 96 B main-thread allocation and 288.8 MB of textures in every run. `app_startup_ms` median: 377.9 ms before, 373.2 after (a first after-run gave 406.3, with the engine's start-up before our code 90 ms slower too); with two profiles, a User current: 374.4 before, 376.4 after.
  - **Not done:** messages from Core that name a settings page to fix a problem (an emulator not found, a save root not there, RomM's refusals) say the same to a User; a full set or entry of a PIN that saves wasn't run here (the captures stop before OK, and `--open=pin` saves nothing), so the owner's manual test is the first to write a PIN hash.
- **2026-12-13: F1, firmware** (the owner's design and answers: ARCHITECTURE.md A5, "Firmware"; docs/romm-api.md, "Firmware"). The launcher knows the firmware each emulator expects, says before a launch when a required file is missing, and downloads it from the RomM server.
  - **What changed:** phase 1, RomM's firmware routes read from its source and checked on the owner's server (60 files on 9 platforms; a download resumes: 206, `Content-Range`, the same `ETag`) with `odyssey-scrape romm firmware`, a trimmed fixture; phase 2, the list: `firmware.retroarch.toml` (94 cores, 542 files, 300 with an MD5) written by `tools/firmware-list/` from libretro's MIT core info and docs only, and `firmware.toml` by hand (PCSX2's and DuckStation's rule); phase 3, Core: `FirmwareFolders`, `FirmwareCheck` and its hash cache, `RommFirmwareMatcher`, downloads through the ROM downloader never replacing a file, an Admin's replace keeping a backup, `odyssey-scrape firmware [download]`; phase 4, the app: the prompt before a launch, Settings > Library > Firmware (only systems that need firmware: the owner's request), a system's Firmware row and page; phase 5, these docs.
  - **Verification:** `tools/verify.ps1` passes; `FirmwareListTests` (the list loads, names only built-in cores and emulators on both OSes), `FirmwareCheckTests` (present, another version, missing, a folder's sizes, RetroArch's `system_directory` forms, PCSX2's ini, the hash cache, a system's check through a config load), `RommFirmwareTests` (matching by MD5, name, another version, a folder's by size; the system's platform; a download checked against RomM's hash, never replacing; a replace keeping a backup and undone when it fails) and the client's fixture test. `odyssey-scrape firmware` on a copy of the owner's config (read only) found the Saturn's two required files missing, which the server has. Captures of the prompt (a stand-in PCSX2 with no BIOS) and a system's page at each UI size, and the overview. The check before a launch took 8.4 ms, the list's first read included. Launch bench (`launch-smoke.ps1 -Runs 11` on the export, median ms to prepare): 19 before, 18 after (headless `--launch` has no prompt, so the check doesn't run there). `app_startup_ms` median: 373.2 before (P2's last run), 388.2 and 378.6 after (nothing new runs at boot: the list is read after the warm-up); scroll p99 16.96–16.99 ms, 96 B main-thread allocation, in every run.
  - **Not done:** the other standalone emulators' entries (the owner sources them); a download from the prompt or a page wasn't run here against the owner's server (the scratch configs have no token): the client's ranged download was checked live, the rest on a fake server; the Emulators page's own summary.

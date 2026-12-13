# Android: research notes

Notes for a possible Android port, which isn't planned: the owner has other features first (2026-12-13). The launcher's platforms are Windows, then Linux, never macOS (CLAUDE.md); adding Android would be the owner's decision, with a decisions log entry. Written on 2026-12-13 from the source of two launchers that run on Android and sync saves with RomM, nothing run:

- **Romora** (github.com/ensapra/romora, commit `e3fc03c`): Tauri (Rust core, Svelte UI), with its Android side in a few Kotlin plugins (`src-tauri/android/`) and one file of native calls (`src-tauri/src/launcher/android.rs`). MIT. Its own feature list marks most of its Android work "needs a device check", so treat its emulator details as leads.
- **NeoStation** (github.com/misobadev/neostation-frontend, commit `33adeea`): Flutter, with its Android side in Kotlin (`android/app/src/main/kotlin/com/neogamelab/neostation/`, mainly `EmulatorLauncher.kt`, `MainActivity.kt`, `NeoDocumentsProvider.kt`, `SecondaryDisplayActivity.kt`) and per-system launch data in `assets/systems/*.json`. GPL-3.0: ideas only, no code.

Save sync itself is in [romm-save-sync.md](romm-save-sync.md).

## Launching an emulator

An emulator is another app, started with an intent; there's no process to wait for.

- **Launch data.** Romora takes it from ES-DE's Android system list (the launcher's system ids are already ES-DE's: A5) plus its own list. NeoStation keeps it per system and emulator as `am start` arguments: `-n <package>/<activity> -a <action> -e <extra> {file.uri} --activity-clear-task`, with `{file.path}`, `{file.uri}` and `{file.localuri}`.
- **Flags:** `NEW_TASK` always (a launch from outside an activity), usually `CLEAR_TASK`, and read (and write) access to the ROM's `content://` link.
- **RetroArch** takes extras: `ROM` (a path), `LIBRETRO` (`/data/data/<package>/cores/<core>_libretro_android.so`), `CONFIGFILE`. Romora points `CONFIGFILE` at a config of its own in shared storage, which sets `savefile_directory`. That is the Android form of the launcher's `--appendconfig` (A5 Profiles), and it needs nothing put back after the game.
- **A MIME type** with the link, even when the launch data gives none: some emulators (Azahar) declare intent filters that need one, and Android otherwise answers "activity not found" though the app is installed (NeoStation).
- **Which link an emulator gets** (NeoStation, `EmulatorLauncher.kt`):
  - A single-file ROM gets the launcher's own FileProvider link. The emulator can't turn it into a path, so it keeps its states in its own folder rather than failing to write beside the ROM.
  - A `.cue`, `.gdi` or `.m3u` gets the original folder link, or a path, because the emulator finds the tracks beside it by relative path.
  - Some emulators need the original link anyway (Flycast for zips; DraStic refuses the FileProvider's). That's a flag in the launch data, not package names in code.
- **Installing emulators** (Romora): it downloads the APK, checks it, and opens Android's install screen (`REQUEST_INSTALL_PACKAGES`); Remove opens the uninstall screen. Knowing what's installed needs `QUERY_ALL_PACKAGES`, or a `<queries>` list of the packages.

## Reaching ROMs

- **A folder the user picks** through Android's picker gives a tree of `content://` links, no paths.
  - Romora scans it by metadata alone, then **copies a game into its own storage before it starts**. That's simple, but a full copy of every large ISO.
  - NeoStation **passes the folder's own links** with access granted, wrapping single files as above.
- **"All files access"** (`MANAGE_EXTERNAL_STORAGE`) gives paths in shared storage, which RetroArch and some emulators need. Both launchers ask for it, and both use `QUERY_ALL_PACKAGES`. Google Play restricts both permissions, and neither launcher is on Play. **Where it's distributed (Play, GitHub, F-Droid) decides which of these the port can use**, so it comes first.

## When the game has ended

Android doesn't tell another app. Coming back to the launcher doesn't mean the emulator closed: it is often only paused behind it, with the save open, and writes its own copy over anything written meanwhile. This breaks the launcher's model, where `LaunchService` waits for the process (or Steam's state) and then puts configs back (`ConfigGuard`), swaps PC games' saves back (`PcSaves.End`) and ends the play session.

- **Romora:** it marks the game "saves pending" on disk at launch. Once the player is back, it waits until the save files have been quiet for 45 seconds (newest time, count and size unchanged), then collects and syncs them. If that doesn't happen, it tries again at the next start and before the next Play. Handoff games (its own format) can send a "closed" notice.
- **NeoStation's open-game guard** (`lib/sync/open_game_guard.dart`): for each emulator package it remembers the last game launched with it since the device started. Launching another game with that emulator closes the first, and a reboot closes them all. While a game may still be open, a sync uploads what changed and downloads nothing.
- **For the launcher:** profiles' redirection works on Android only where a launch can say where saves go (RetroArch's `CONFIGFILE`). Anything that swaps files in and out around a game (`PcSaves`, a written config's restore) needs the open-game guard, and is risky on a guessed end. Profiles on Android would be RetroArch first.

## Other emulators' saves

They're in each emulator's own storage.

- **With "All files access":** a folder in shared storage, found by a marker file (PPSSPP's `SYSTEM/ppsspp.ini`, Azahar's `sdmc/Nintendo 3DS`), and picked by the player once (Romora). NeoStation asks for each standalone emulator's folder, a system and emulator at a time, on every device (Eden's `Android/data/dev.eden.eden_emulator/files/nand/user/save`).
- **Through the app's documents provider** (Dolphin's `<package>.user`): the player allows it once, and the launcher keeps a private copy of the save part in step (Romora, `launcher/app_folders.rs`).

## The launcher's own folder

On Android an app's folder under `Android/data` is hard to reach. NeoStation shows its user folder in the Files app with a documents provider of its own (`NeoDocumentsProvider.kt`), so users can drop in art, themes and logs, with its open database listed but read-only. The launcher's user themes (`themes/`), media folder and `secrets.toml` would need the same.

## Dual-screen handhelds

NeoStation draws a second UI on a handheld's bottom screen (AYN Thor and the like; Android 10 or later). It does this as an activity of its own on that display (`SecondaryDisplayActivity.kt`), because only an activity hears that a game opened on that screen covered it and that closing the game brought it back. The pad always drives the main UI: keys that reach the bottom window are sent to the main one, and focus is handed back. The bottom window stays focusable, or Android reports the app as not responding after 5 seconds.

## What it would take in this codebase

- **Platform code** stays in `src/Launcher.Core/Platform` behind its interfaces. Launching becomes an intent, window focus doesn't apply, and paths become links where a picker gave them. Romora's split (a few Kotlin plugins, everything else shared) maps onto a Godot Android plugin (Kotlin, an AAR) that C# reaches through `Engine.GetSingleton`.
- **The renderer** is already Mobile (`project.godot`).
- **To check first** (not checked here):
  - how ready Godot 4.7's .NET export for Android is;
  - Android arm64 builds of the native libraries: FFmpeg (videos, L4), PDFium (manuals), SQLite (Microsoft.Data.Sqlite's bundle);
  - the export's start-up and scroll benches on a real handheld;
  - the button prompts and pads on Android.
- **Updates:** `OdysseyUpdater.exe` doesn't apply. An APK update goes through Android's installer, or the store's.
- **A first spike, in order:** an export that starts and reads the synthetic library; a RetroArch launch by intent with `CONFIGFILE`; coming back from it and the open-game guard; then the benches on a device.

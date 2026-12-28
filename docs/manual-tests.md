# Manual tests

Checks that a script can't observe. Each says what to run, what should happen, and what to send back. Automated checks are in `tools/verify.ps1`. A section or step the owner has tested says **Passed** and when; it stays for the next time its code changes.

## M3: launching a real emulator, and focus

This checks what the fake emulator can't: a real emulator taking the foreground, the launcher showing its black "Running <title>" screen and idling while the game runs, and the launcher coming back to the front with keyboard focus afterwards. Windows' focus-stealing rules make the last part the one most likely to go wrong, and they behave differently with keyboard and gamepad input, so both are tested.

It uses the RetroArch that RetroBat installed (`C:\RetroBat\emulators\retroarch`, which has every built-in core) and a Mega Drive ROM of your own. Everything the launcher writes goes into `C:\OdysseyTest`; your AppData isn't touched.

### Set-up (once)

1. Build and export, from the repo root in PowerShell:

   ```powershell
   dotnet build
   godot --path godot --export-release "Windows Desktop" $PWD/artifacts/export/windows/OdysseyLauncher.exe
   ```

2. Create `C:\OdysseyTest\settings.toml`:

   ```toml
   [paths]
   rom_root = 'C:\OdysseyTest\ROMs'

   [variables]
   retroarch = 'C:\RetroBat\emulators\retroarch'
   ```

3. Copy a Mega Drive ROM you own into `C:\OdysseyTest\ROMs\megadrive\Test Folder é\`. The space and the accent exercise the quoting. Below, `<rom>` stands for its file name, for example `Sonic the Hedgehog (USA, Europe).md`.

4. Create `C:\OdysseyTest\emulators.toml`, with a stub-launcher profile for test C. The fake emulator starts RetroArch and exits at once, as a stub launcher does:

   ```toml
   [emulators.stub-retroarch]
   name = "Stub, then RetroArch"
   executable = 'C:\Users\claudio\Coding\OdysseyLauncher\tests\FakeEmulator\bin\Debug\net10.0\FakeEmulator.exe'
   core = "{retroarch}/cores/genesis_plus_gx_libretro.dll"
   args = ["--fake-start={retroarch}/retroarch.exe", "--", "-L", "{core}", "--fullscreen", "{rom}"]
   ```

5. The export has no console. Its log is `%APPDATA%\Godot\app_userdata\Odyssey Launcher\logs\godot.log`, rewritten on every run. To see the launch lines after a run:

   ```powershell
   Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Launch|warning|error'
   ```

   Use `++` rather than `--` before the launcher's own arguments: Windows PowerShell can swallow `--`.

### A. Windowed, with the keyboard

```powershell
& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyTest "--launch=megadrive/Test Folder é/<rom>"
```

While it starts:
- The launcher window (the systems grid) appears, then RetroArch opens full screen in front of it within a few seconds, and the game responds to the keyboard straight away, with no click needed.
- Don't Alt+Tab to check on the launcher: switching windows is user input, and it changes what Windows allows afterwards. The log shows whether the emulator took the foreground (`the emulator took the foreground after <n> ms`). The launcher isn't minimised: anything showing behind RetroArch, and the launcher for a moment as the game ends, is black with "Running <title>" in the middle, never the desktop.

While you play, in a second PowerShell window, measure the launcher's CPU use over 10 s:

```powershell
$p = Get-Process OdysseyLauncher; $a = $p.TotalProcessorTime; Start-Sleep 10; $p.Refresh(); '{0:N1} ms of CPU per second' -f (($p.TotalProcessorTime - $a).TotalMilliseconds / 10)
```

- Expected: close to 0, a few ms per second at most. In Task Manager, Details tab, the GPU column for OdysseyLauncher.exe should read 0.
- For comparison, run the same measurement against the launcher with no `--launch` (idle on the systems grid).

Then quit RetroArch with the keyboard: F1, then Quit RetroArch, or Esc (twice if it asks to confirm).
- Expected: within about a second, the launcher window is restored at its old size and position, in front, with an active title bar.
- The log should end with:
  - `Launch: back in the launcher; foreground: Direct.` (or `AttachedInput`, or `AltKey`)
  - `Launch: <title> ended after <n> s (exit code 0).`
  - `Launch: the launcher has keyboard focus again, <n> ms after the game ended.`
- **Failure:** `foreground: Failed`, a flashing taskbar button instead of the window coming forward, or no "keyboard focus again" line.

Close the launcher with Alt+F4.

### B. Full screen, gamepad only

The hardest case: with no keyboard or mouse input during the game, Windows is most likely to refuse the launcher's request to come back.

```powershell
& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest "--launch=megadrive/Test Folder é/<rom>"
```

Once RetroArch is up, don't touch the keyboard or mouse. Play with the gamepad, and quit RetroArch from the gamepad (RetroBat's RetroArch config normally maps hotkey + Start to quit; otherwise use the RetroArch menu).
- Expected: the same as in A, and the launcher comes back full screen.
- Note which `foreground:` result the log shows.

### C. A stub launcher

In `C:\OdysseyTest\systems.toml`, point the Mega Drive at the stub profile:

```toml
[systems.megadrive]
emulator = "stub-retroarch"
```

Run the command from A, and play for at least 30 s.
- A console window flashes up for a moment: that's the stub, because the fake emulator is a console program. The stub exits within a fraction of a second. The launcher must still treat the game as running: it keeps its running screen until RetroArch itself quits, and only then comes back.
- RetroArch must still come to the front with keyboard focus. It's a grandchild the launcher didn't start directly, which is why the launcher lets any process take the foreground at launch.
- The log's `ended after <n> s` should match your play time, not a fraction of a second.

Delete `systems.toml` afterwards.

### D. Failure messages

Each should leave the launcher in front, with no running screen, with a message at the top of its window for 10 s, and a `Launch failed:` line in the log. Adding `--quit-after-launch` after `++` makes the launcher exit with code 1 after the failure (`$LASTEXITCODE`).

1. **A missing core.** Add to `emulators.toml`:

   ```toml
   [emulators.retroarch-genesis-plus-gx]
   core = "{retroarch}/cores/nope_libretro.dll"
   ```

   The log starts with a config warning: `emulators.retroarch-genesis-plus-gx.core: the core '...nope_libretro.dll' doesn't exist, so Master System (mastersystem) and Mega Drive (megadrive) can't launch games...`. The message says `The core '...nope_libretro.dll' for RetroArch: Genesis Plus GX doesn't exist.`

   Remove the override afterwards.

2. **A missing ROM:** `"--launch=megadrive/nothing.md"`. The message says `There's no 'nothing.md' in megadrive's ROM folders.`

3. **An immediate non-zero exit.** Set the stub profile's `args = ["--fake-exit=1"]`, and point the Mega Drive at it as in C. The message says `Stub, then RetroArch closed after 0.<n> s with exit code 1, so the game probably didn't start.`

   Undo both changes afterwards.

### Send back

- The `Select-String` output from the log for A, B and C.
- The CPU figures from A, with and without a game running.
- Anything that differed from what's expected above, especially a `foreground:` result of `Failed`, or a window that didn't come to the front.

## M5: navigation with a controller

This checks what `--nav-script` can't: real buttons, the stick, held moves speeding up, and launching from the grid, where the launcher frees its textures while the game runs. It uses the set-up from M3 (`C:\OdysseyTest`, RetroBat's RetroArch and a Mega Drive ROM of your own). Add a second ROM or two to `ROMs\megadrive` so the grid has something to move through.

```powershell
& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest
```

Use only the gamepad from here on.

1. **Systems grid.** The launcher opens on the systems grid with a system focused (the first one with games). Its name is top left, with its maker, year and games under it. Its details are on its details screen (Y: see [a system's details](#a-systems-details)).
   - The D-pad and the left stick move the focus. Held, a move repeats after about a third of a second, then speeds up over the next second and a half.
   - LB and RB move four rows at a time.
   - View opens the power menu (see [the power menu](#the-power-menu)); B closes it. Rescanning is in the settings: Menu, Library, then Rescan the library (or F5 on the systems screen). A "Scanning your ROM folders" card shows top right with its progress (M7), then the counts update. Rescan the library and media (or Shift+F5) shows "Scanning your ROM and media folders" instead. With the ROMs and media on the NAS and nothing changed, the first is clearly quicker: `DataDir\logs\scan.log` names which folders each scan listed, and a slow system's line shows its media time as 0.0 s in the quick one. Copy a new ROM into one system's folder and rescan the library: that game shows its cover (if the media folder has one), and the log shows a media time for that system only.
2. **Games grid.** Press A on Mega Drive.
   - The systems grid flies towards you and fades while the games come up from behind: clamshell cases with your ROMs' titles, and plain boxes (no art until M4).
   - The title top left follows the focus, with the system under it. A game's details are on its screen (X: see [a game's screen](#a-games-screen-and-video)).
   - LT and RT jump between letters.
   - L3 (press the left stick) adds a favourite: "Favourite" shows at the end of the subtitle, under the title. L3 again removes it.
3. **Back and focus memory.** Move to another game and press B.
   - The games fade back and the systems return.
   - Press A on Mega Drive again: the game you left is focused.
   - Favourites (top left of the systems grid) shows the game you added.
4. **Launching.** Focus your test ROM and press A.
   - The box spins and flies towards you, then RetroArch starts, as in M3 A.
   - While it runs, the launcher's GPU memory (Task Manager, Details, "Dedicated GPU memory" and "Shared GPU memory") should drop by about 20 MB: the cover array is freed.
   - Quit RetroArch from the gamepad. The launcher comes back to the same game, and ignores the button you quit with.
   - Its details now say Played: Once, with the play time. Recently played lists it.

### Send back

- Anything that differed, especially: the stick not moving the focus, a held move that doesn't speed up or overshoots, a button that acts twice, the wrong game focused when you come back, or input reaching the launcher while RetroArch is in front.
- The log lines from the launch: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Launch|^Boot|error'`.

## M4: a live scrape

This is the M4 acceptance's live scrape of a 50-game set, and the check of the built-in `screenscraper_id` values against ScreenScraper's system list. Both need your own credentials, which the repo never has. It uses the M3 set-up (`C:\OdysseyTest`), so your AppData isn't touched.

1. Put 50 Mega Drive ROMs of your own in `C:\OdysseyTest\ROMs\megadrive` (a mix: well-known games, a few obscure ones, one renamed oddly).
2. Create `C:\OdysseyTest\secrets.toml` with whichever providers you have (leave a section out to see it skipped). A build from source has no built-in developer credentials, so `dev_id` and `dev_password` are needed here; a release carries its own (see "A release's built-in ScreenScraper credentials"):

   ```toml
   [screenscraper]
   dev_id = "..."
   dev_password = "..."
   username = "..."
   password = "..."

   [steamgriddb]
   api_key = "..."

   [igdb]
   client_id = "..."
   client_secret = "..."
   ```

   Keep this file out of the repo. `ODYSSEY_*` environment variables work too (`ODYSSEY_IGDB_CLIENT_SECRET` and so on).
3. Build, then check the providers. Each should say `Ready`, and ScreenScraper should print your account's threads and quota:

   ```powershell
   dotnet build
   $cli = ".\tools\scrape-cli\bin\Debug\net10.0\odyssey-scrape.exe"
   & $cli --user-dir=C:\OdysseyTest providers
   & $cli --user-dir=C:\OdysseyTest ss-systems
   ```

   `ss-systems` lists each built-in system's `screenscraper_id` beside ScreenScraper's names for it. Every row should name the right console.
4. Scrape one game and look at it:

   ```powershell
   & $cli --user-dir=C:\OdysseyTest game "megadrive/<a ROM's file name>"
   & $cli --user-dir=C:\OdysseyTest show "megadrive/<the same>"
   ```

5. Scrape the whole set, timed, keeping the output. `--save-responses` keeps each provider's answer in `C:\OdysseyTest\scraped\responses\` (off by default), for step 9 and for debugging a wrong match:

   ```powershell
   Measure-Command { & $cli --user-dir=C:\OdysseyTest --save-responses system megadrive | Tee-Object C:\OdysseyTest\scrape-log.txt } | Select-Object TotalSeconds
   ```

6. Resume: run `& $cli --user-dir=C:\OdysseyTest missing`, press Ctrl+C after a few games, then run `& $cli --user-dir=C:\OdysseyTest resume`. It should carry on with the games left, not start again. (With every game already found, `missing` picks only games without a cover.)
7. Clear one game: `& $cli --user-dir=C:\OdysseyTest clear "megadrive/<a ROM>"`, then `show` it: "Never scraped", no cover.
8. Look at the result in the launcher: `& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyTest` (export first, as in M3). Covers show on the boxes; the details show the scraped metadata.
9. Check that no credential was written anywhere. For each of your values, this finds nothing (`tokens\igdb.json` holds IGDB's access token by design, not your secret):

   ```powershell
   Get-ChildItem C:\OdysseyTest\scraped, C:\OdysseyTest\*.db -Recurse -File | Select-String -Pattern '<value>' -SimpleMatch
   ```

### Send back

- The timing, and the summary lines of `scrape-log.txt` (the `[n/50]` lines and the batch line). They contain no credentials.
- Which games were wrong: not found, matched to the wrong game, or with the wrong cover.
- Any `ss-systems` row that names the wrong console.
- Whether resume carried on, and anything in the output that looked like a credential.

## M6: themes with a controller

This checks what captures can't: switching themes on the real display, the look cross-fading as you enter and leave a system, and a model of your own. It uses the M3 set-up (`C:\OdysseyTest`) with the M5 Mega Drive ROMs.

1. Copy the test theme into the user folder: `Copy-Item -Recurse tests\themes\slot-showcase C:\OdysseyTest\themes\`.
2. Start the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`, and use only the gamepad.
3. **Looks.** Press A on Mega Drive: the background and lights cross-fade to Mega Drive's blue look over about a third of a second while the games come up. B cross-fades back.
4. **Switching.** On the systems grid, press Menu, choose Theme, then Slot Showcase (from M7 the settings choose the theme; Menu used to cycle through them). The cards become square tiles, the background turns plum and teal, and nothing restarts. Close the settings and enter Mega Drive: the games are tall cases with a screenshot panel; games with no screenshot show a test card there. Choose Memory Card the same way to go back.
5. **Your own model.** Quit, copy any `.glb` with a material named `cover` (for example `tests\themes\slot-showcase\models\templates\showcase_case.glb`) to `C:\OdysseyTest\media\megadrive\model\<a ROM's name without its extension>.glb`, start again and press Shift+F5 to rescan the library and media. Enter Mega Drive: that one game shows your model, the same height as its neighbours, with its cover on the `cover` material.

### Send back

- Anything that differed: a stutter as a theme switches or a look cross-fades, a look that snaps instead of fading, the wrong model or a missing cover on a game, or a model that isn't the size of its neighbours.
- The log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Theme|^Models|^Media|error|warning'`.

## M6 part 2: your own models, the sample theme and clips

This checks what the scripts can't: a model made in Blender (or downloaded) imported for a real game, the sample theme's clips on the real display, and the model log. It uses the M3 set-up (`C:\OdysseyTest`) with the M5 Mega Drive ROMs. Build the tools first (`dotnet build`), and set `$cli = '.\tools\scrape-cli\bin\Debug\net10.0\odyssey-scrape.exe'`.

1. **Check a model.** Pick a `.glb` of your own (or export one from Blender as [THEMING.md](THEMING.md#9-making-models-in-blender) says), and run `& $cli --user-dir=C:\OdysseyTest inspect-model <file>`. It prints the triangles, materials and textures against the per-game budget, the slots and clips found, and any warnings. Nothing is changed.
2. **Import it.** `& $cli --user-dir=C:\OdysseyTest import-model --from=<file> "megadrive/<a ROM's file name>"`. It says `Imported:` and where the model went (`C:\OdysseyTest\models\games\megadrive\<ROM file name>.glb`). A textures-too-large model is imported with its textures scaled down (a `note:` line says so).
3. **An OBJ zip.** Zip an `.obj` with its `.mtl` and textures, and import it for another game the same way: `Imported (converted from OBJ)`.
   - **An animated PS2 icon.** Import a PS2 icon database zip (`ICON.ICO.obj` with its `ICON.ICO.anim`) for a PS2 game. The report says `clips focused` and gives the morph targets. In the app, the icon moves only while it's focused, at the speed it has in the PS2 browser.
4. **A bad file.** Import any non-model file renamed to `.glb`: `Rejected: nothing was changed.`, and `& $cli --user-dir=C:\OdysseyTest models-log` shows why.
5. **In the app.** Copy the sample theme: `Copy-Item -Recurse samples\themes\retro-tv C:\OdysseyTest\themes\`. Start the export full screen (`& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`) and use only the gamepad.
   - Enter Mega Drive: your two games show your models, fitted into their cells, with their art on any slot materials.
   - Press Menu on the systems grid, choose Theme, then Retro TV, and close the settings. The cards are consoles whose cartridges rise and settle (the idle clip). The focused console lifts its cartridge higher and wobbles (focused).
   - Enter Mega Drive: every game is a television showing its screenshot (else its cover, else colour bars), with its logo (else its title) on the stand. The focused television's aerials sway. Press A: the television spins and its aerials fold before the emulator starts (at most 2 s).
6. **Clearing removes the model.** `& $cli --user-dir=C:\OdysseyTest clear "megadrive/<the first ROM's file name>"`, then press Shift+F5 in the app: that game shows its template again, and its file in `models\games\megadrive\` is gone.

### Send back

- Anything that differed: a model the wrong size or facing the wrong way, art missing from a slot, a clip that doesn't play or snaps back instead of blending, a stutter when a model loads or a clip starts.
- The model log (`& $cli --user-dir=C:\OdysseyTest models-log`), and the `inspect-model` output for any model that looked wrong.

## M7 part 1: the settings screen

This checks what the scripts can't: a real pad, the mouse and a physical keyboard on the Deck, a real network share, a live connection test, and "scrape all missing" with your credentials. It uses the M3 set-up (`C:\OdysseyTest`) with the M5 Mega Drive ROMs, and the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`. Before you start, add a comment of your own to `C:\OdysseyTest\settings.toml` and `systems.toml` (a line starting with `#`), to check they survive.

1. **Pad only.** On the systems grid press Menu. Go through every page with the D-pad (hold it: it repeats and speeds up), A to open, B to go back, Menu to close. On Scraping, left and right change the default provider in place; on Fallbacks and Regions, A turns one on or off, right reaches its ↑ and ↓ buttons, and A on one moves it, the list not scrolling unless the row would go out of view.
2. **A system's ROM folder.** Settings, Systems, Mega Drive, then its folder. In the picker: LB and RB page, LT and RT jump by letter, A opens a folder, B goes up (from a drive's root, to the places and drives), X uses the open folder. A "Scanning Mega Drive" card shows when you close the settings. Open `systems.toml`: Mega Drive has `rom_dirs`, and your comment is still there.
3. **A network share.** In a picker, press Y and type `\\<your NAS>\<share>` with the pad (Symbols has `\`), then Menu: it opens. Then type a share that doesn't exist (or unplug the network): "Still opening …" after a couple of seconds, the app keeps moving, and B stops waiting. The places and drives list shows your mapped drives with their shares, and a disconnected one as disconnected.
4. **Emulators.** Settings, Emulators, a RetroArch profile, then your `retroarch.exe`: it asks whether to change all the RetroArch profiles; choose All. `settings.toml` now has `retroarch` under `[variables]`, with your comment still there. Launch a Mega Drive game: it uses the new path.
5. **Keyboard and mouse.** With a physical keyboard: Escape (or F1) on the systems grid opens the settings; the arrows move, Enter chooses, Escape goes back; in the on-screen keyboard, type straight in, Ctrl+V pastes, Enter is Done. With the mouse: click rows and buttons, scroll lists with the wheel, and double-click a folder in the picker.
6. **Credentials.** Settings, Scraping, then each provider: enter your credentials (Paste helps with keys), then Test connection: "Connected", and for ScreenScraper your quota for today. They show as dots. `secrets.toml` holds them, and no other file does.
7. **Scrape what's missing.** Settings > Scraping > Scrape what's missing: the question gives the count per system and says which providers will be used. Start it and close the settings: the card top right shows its progress while you browse. Cancel it in the settings (the job's row at the top, A).
8. **Theme.** Settings, Appearance, Theme, Retro TV: it switches at once. Quit and start again: still Retro TV.

### Send back

- Anything that didn't answer the pad, the mouse or the keyboard, any frame that froze, any message that was unclear, and any config file whose comments or layout changed beyond the value you set.
- The log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Settings|^Scan|^Scrape|^Theme|error|warning'`.

## M7 part 2: item options

This checks what the scripts can't: a real pad on the options panels, and a live "scrape this game" and "scrape this system" with your credentials. It uses the M3 set-up (`C:\OdysseyTest`) with the M5 Mega Drive ROMs and your credentials from M7 part 1, and the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`. Keep two or three images of your own (PNG or JPEG) and a `.glb` somewhere handy.

1. **A game's options.** Enter Mega Drive, focus a game and press X. Move with the D-pad, A to choose, B to go back. With a physical keyboard, O opens them too.
2. **Scrape this game.** Choose it: every provider's results are listed (see [Manual matching](#manual-matching)); press A on the right one. The panel says "Scraping …", then which provider found it. Press B: the game's box shows its scraped cover at once, and the details (bottom left) its metadata.
3. **Your own images.** Images: a card per slot shows the scraped art and its file. Choose the front cover, pick one of your images in the picker (it shows a preview), then do the same for the back. Close the options: the box shows your cover straight away, and `C:\OdysseyTest\media\megadrive\cover\` holds only yours. Scrape this game again: your cover stays. Reopen Images, focus your cover and press Y, then Remove it: the slot is empty. Scrape this game again: the scraped cover comes back.
4. **Metadata.** Edit the title and metadata, then Title: type a new title on the on-screen keyboard and press Menu. The grid shows the new title when you close the options (and the game moves if it now sorts elsewhere). Try Released with nonsense: it's refused with the formats it takes. Focus a field you changed and press Y: it's the scraped value again.
5. **Emulator and model.** Emulator: choose another profile; launch the game: it uses that one. Model: choose your `.glb`; the box becomes your model. Y on Model removes it.
6. **Reset this game.** Read the question (it says your images go too), then Reset it. The game shows a plain box and its file-name title, and your image files for it are gone from `C:\OdysseyTest\media\megadrive\`.
7. **A system's options.** On the systems grid, focus Mega Drive and press X. Game template: choose `jewel_case`; the theme reloads and Mega Drive's games are jewel cases. Choose "The theme's choice" to put it back. Scrape this system: the question says how many games, and which providers; start it, close the options and watch the progress card while the boxes fill in.

### Send back

- Anything that didn't answer the pad, any frame that froze while a panel saved or loaded, any message that was unclear, and any change that needed a restart or a rescan to show.
- The log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Options|^Titles|^Media|^Scrape|^Theme|error|warning'`.

## The power menu

This checks what a script mustn't do: restart, shut down and sleep the PC from the launcher. Save your work in other apps first. It uses the M3 set-up (`C:\OdysseyTest`) and the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`. Use the gamepad.

1. **Opening and closing.** On the systems grid, press View: the Power menu shows Restart, Shut down, Sleep and Quit Odyssey Launcher, with Restart focused. B closes it, and so does View again. Enter a system and press View: it opens there too. With a keyboard, P opens it.
2. **Sleep.** Choose Sleep: the PC sleeps within a few seconds. Wake it: the launcher is where you left it, and the button that woke the PC didn't act in it. (On a Modern Standby PC the row is dimmed and says why; tell me if yours is.)
3. **Quit.** Choose Quit Odyssey Launcher: the launcher closes straight away.
4. **Restart.** Start the launcher again and choose Restart: the launcher closes and Windows restarts, as it does from the Start menu (an app with unsaved work holds it up and asks).
5. **Shut down.** After the restart, start the launcher and choose Shut down: the PC turns off.

### Send back

- Anything that differed: a row that did nothing, a "Couldn't …" message (with its text), or the launcher still open after a restart or shutdown started.
- After step 2, the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Power|error|warning'`. (The log is rewritten each run, so steps 4 and 5 leave nothing to send.)

## Button icons

This checks what a script can't: the controls along the bottom following the real device you press. Use the export, windowed: `& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyTest`. Have the pads you own to hand (an Xbox pad, a DualSense or DualShock 4, a Switch or Switch 2 Pro or an 8BitDo pad in Switch mode, a GameCube pad on an adapter or the Switch 2's GameCube controller, a Steam Controller, a Steam Deck: as many as you have).

1. **One pad at a time.** Start with only the Xbox pad connected: the controls along the bottom show Xbox's A, X, Y, View and Menu. Press an arrow key: they change to Enter, O, I, P and F1. Press the pad's D-pad: back to Xbox's. Do the same with each of the other pads connected alone: PlayStation shows the cross for Open and the square for Options; a Switch pad shows B for Open (the bottom button, which is the one that opens) and Y for Options; a GameCube pad shows A for Open, B for Options and START for Settings, with no Power (it has no View button), and in a system X for Back; the 2015 Steam Controller shows its arrow buttons for Power and Settings; the new Steam Controller shows the Deck's buttons.
2. **Two kinds at once.** Connect the Xbox pad and the PlayStation pad together. Press a button on one, then on the other: the icons follow the pad you pressed. Disconnect one and press the other: still right.
3. **The other screens.** With a PlayStation pad, open the settings (Options), a system's options (square), a game's details (triangle) and the power menu (Create): each one's controls show PlayStation's buttons. Type in a field with the on-screen keyboard (Settings, a credential): its controls show the pad's buttons even after you type on the keyboard.
4. **The setting.** Settings, Interface, Button icons: choose Nintendo. Every screen shows a Switch's buttons whatever you press, and settings.toml has `button_icons = "nintendo"`. Choose Automatic again: they follow your pad once more.
5. **Through Steam.** If you use Steam Input (Big Picture, or the launcher added to Steam as a non-Steam game), start the launcher through it with the DualSense: the icons are Xbox's, as Steam shows the pad as an Xbox 360 one. Settings, Interface, Button icons, PlayStation puts them right.
6. **The Steam Deck.** On the Deck, in game mode and in desktop mode: the icons are the Deck's (its A, B, X and Y, and the View and Options buttons as pills).

### Send back

- Anything that differed: which pad (its name in Windows' Settings, Bluetooth & devices), what the icons showed, and what you expected.
- The lines naming each pad and the icons it got: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Button icons'`.

## UI size

This checks what captures can't: whether each size reads well from where you sit, on the real screens. Use the export: `& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyTest` on Windows, and the AppImage on the Steam Deck. Do steps 1 to 3 on each screen you have (a desk's monitor, the Deck, a television).

1. **The setting.** Settings, Interface, UI size: choose Large. The settings, the text over the grid and the controls along the bottom grow at once; the game and system cards don't. settings.toml has `[ui]` `size = "large"`. Left and right on the row step between the sizes.
2. **Every screen at Large.** Browse a system, open a game's details (Y), its options (X), its manual and its media, a system's details, the power menu (View), the on-screen keyboard (Settings, a credential), a file picker (Settings, Library, ROM root), and the theme downloader. None runs off the screen or cuts its text or buttons short; the long ones scroll. Try the layouts with labels and with a list (Settings, Appearance): the labels under the cards have both their lines, and the list's titles don't run into the game on the right.
3. **Small.** The same at Small: nothing sits in the wrong place, and the list layout's titles reach the bottom of the list.
4. **Which reads best.** On each screen, which size you'd keep.

### Send back

- Which size you'd keep on each screen, and whether Large should be larger or Small smaller.
- Any screen that ran off the screen, cut something short or looked wrong: which screen, which size, and a photo or screenshot if you can.

## Mouse pointer

This checks what a capture can't show: the Windows pointer. Use the export: `& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyTest`, once windowed and once full screen, with a mouse and a pad to hand.

1. **At start-up.** Put the pointer over the window before it opens: once the systems show, the pointer is hidden.
2. **The mouse.** Move the mouse: the pointer shows. Open the settings (Menu) and click a row: it opens. Leave the mouse still: after about 3 s the pointer hides. Scroll a list with the wheel while it's hidden: the list scrolls.
3. **The pad and keyboard.** Move the mouse to show the pointer, then press the D-pad: it hides at once. The same with an arrow key.
4. **A game.** Launch a game with a real emulator, move the mouse over the emulator's window (its own pointer is the emulator's business), then quit the game: back in the launcher, the pointer is hidden until you move the mouse.

### Send back

- Anything that differed: which step, windowed or full screen, and whether the launcher had the focus (its title bar active) when the pointer showed.

## The ES-DE catalogue and launching shortcuts

This checks what the scripts can't: the grid and settings with the whole catalogue, and a real shortcut or script as a game. It uses the M3 set-up (`C:\OdysseyTest`) and the export.

1. **Only what you have.** Start the launcher with your ROM folders: the systems grid shows the systems that have games (Favourites, Recently played and All games first), not the other 150 or so. Settings, then Emulators, lists only the programs those systems use. In Settings, Appearance, set "Show systems without games" to Yes (right): close the settings and every system has a card at once, empty ones with "0 games", with the focus still on the system it was on, and Emulators lists every system's programs; `C:\OdysseyTest\config\settings.toml` has `[display]` `hide_empty_systems = false`. Set it back to No: the empty ones go again, and the key is gone from the file.
2. **ES-DE folders.** Put a ROM in a folder named `genesis` (and none in `megadrive`): the Mega Drive system finds it after a rescan (F5, or Settings, Library, Rescan the library).
3. **A shortcut as a game.** Make `ports\Notepad.lnk` (a shortcut to notepad.exe) under your ROM root and rescan. Ports shows it; launch it: Notepad opens in front of the launcher's running screen, and when you close Notepad the launcher comes back with focus. A script, `ports\Hello & World.bat` containing `@pause`, does the same (a console window; any key ends it), and nothing after the `&` runs as a separate command. A file with a `%` in its path says so and doesn't start.
4. **A catalogue emulator.** Install one the catalogue lists (for example Stella under `C:\Emulators\Stella\64-bit\`, the folder ES-DE looks in), put an Atari 2600 ROM in `atari2600`, and launch it: Stella opens that game. Set another emulator on Atari 2600's page (X on its card) and launch again.

### Send back

- Any system or emulator that behaved differently from ES-DE, and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Launch|doesn.t exist|error|warning'`.

## Windows and Steam games

This checks what the scripts can't: a real Steam game handed to Steam and followed until you quit it, with the focus coming back. It uses the M3 set-up (`C:\OdysseyTest`) and the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`. Steam must be installed and signed in, with at least one game installed.

1. **Shortcuts.** In Steam, right-click an installed game, then Manage, Add desktop shortcut. Move the `.url` from your desktop into `steam\` under your ROM root. Put a shortcut to a program (for example Notepad) in `windows\`. Rescan (F5): Steam and Windows have cards, each game titled by its file's name.
2. **A Steam game.** Launch the Steam game: Steam starts it (it may sync saves first), the launcher shows its running screen, and the game takes the foreground. Play for a minute, then quit the game from its own menu: within a few seconds the launcher comes back with focus, and the game's details show one play with about the time you played.
3. **Steam closed.** Exit Steam completely (Steam, then Exit), and launch the game again: Steam opens, signs in and starts the game, and the launcher keeps its running screen until you quit it, then comes back. Steam stays open.
4. **Never started.** Launch a game Steam has uninstalled (make a shortcut first, then uninstall it in Steam): Steam offers to install it. Close that dialog: about 2 minutes later the launcher comes back and says Steam didn't start the game and that it isn't installed. It isn't counted as a play.
5. **Windows.** Launch the Notepad shortcut from Windows: Notepad opens, and the launcher comes back with focus when you close it.

### Send back

- Anything that differed, especially the launcher coming back while the game still ran (or staying away after it ended), and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Launch|error|warning'`.
- If a game ended too early or too late: run `Get-ItemProperty HKCU:\Software\Valve\Steam | Select RunningAppID` and `Get-ItemProperty HKCU:\Software\Valve\Steam\Apps\<app id>` while the game runs and after it ends (the app id is the number in the `.url`).

## Finding installed Steam games

This checks what the fake Steam folders in the tests can't: the shortcuts made from a real Steam's libraries, and their games played. It uses the M3 set-up (`C:\OdysseyTest`, whose ROM root must exist) and the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`. Steam must be installed and signed in, with a few games installed, ideally in two libraries (Steam, Settings, Storage).

1. **Found at a rescan.** Start the launcher and rescan (F5; a first start scans by itself): within a few seconds a Steam card has every game Steam has installed, and no Proton or Steamworks Common Redistributables. `Get-ChildItem <ROM root>\steam` lists a `.url` named after each game, which opens the game in Steam from Explorer too. Settings, Library, Find installed Steam games says Yes.
2. **Your own shortcut.** If you had already put a Steam-made `.url` in `steam\` (Windows and Steam games, step 1), that game is there once, under your file's name.
3. **Play one.** Launch a found game: it's handed to Steam and followed as in Windows and Steam games, step 2.
4. **Installed and uninstalled.** Install a small free game in Steam, wait for it to finish, then rescan (F5): it's on the Steam card. Uninstall it in Steam, then use Settings, Library, Find Steam games now instead: it's gone, and so is its `.url`. Restart the launcher (with Rescan when the launcher starts off): Steam isn't scanned at start, so nothing changes until the next rescan.
5. **A library out of reach (optional).** With a game on an external drive's library, unplug the drive and rescan: the game is still on the Steam card (launching it, Steam says it can't be found). Plug the drive back in.
6. **Deleting one.** X on a found game, Delete: the question says Steam brings it back at the next scan. Cancel.
7. **Off.** Turn Find installed Steam games off and rescan: the games stay (their shortcuts are ordinary files now); delete one, rescan, and it stays gone. Find Steam games now says to turn it on first. Turn it back on: it's back after a few seconds.
8. **A read-only ROM root (optional).** With a ROM root on a share you can only read, rescan: no Steam card appears, nothing fails, and `C:\OdysseyTest\logs\scan.log` has a warning starting `Steam:`.

### Send back

- Any game missing or extra (a tool you'd rather not see, say), with its app id, and what `Get-Content "<library>\steamapps\appmanifest_<id>.acf"` says about its `StateFlags`.
- The scan log's Steam lines: `Select-String -Path C:\OdysseyTest\logs\scan.log -Pattern 'Steam'`.

## Scraped media kinds

This checks what the fixtures can't: that ScreenScraper really names its media as the scraper expects (`box-2D-back`, `box-2D-side`, `ss`, `wheel-hd`, `fanart`, `support-texture`, `video-normalized`, `manuel`), and the Media page on a real pad. It uses the M3 set-up (`C:\OdysseyTest`) with the M5 Mega Drive ROMs and your credentials from M7 part 1, and the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`.

1. **The Media page.** Settings, then Scraping, then Media to scrape. Front cover, box back, box spine, screenshot and wheel say Yes; fan art, support texture, video and manual say No. Turn on fan art, support texture, video and manual (A, or right). `C:\OdysseyTest\settings.toml` now has a `media` line under `[scraping]` listing all nine, and your own comments are still there.
2. **Scrape a game.** Close the settings, press X on a well-known game (Sonic the Hedgehog 2), then Scrape this game. Then Images: the back, spine, screenshot, logo, hero art and disc or cartridge label cards show ScreenScraper's art.
3. **The files.** `Get-ChildItem C:\OdysseyTest\media\megadrive -Recurse -File | Select Directory, Name, Length`: a file named `Sonic the Hedgehog 2 (World).<ext>`, without the ROM's `.md`, in `covers`, `backcovers`, `spines`, `screenshots`, `logos`, `heroes`, `labels`, `videos` (an `.mp4` of a few MB that plays in a video player) and `manuals` (a `.pdf` that opens in a PDF reader), and none new in `box_texture`.
4. **Off again.** Turn video off on the Media page and scrape another game: no `.mp4` for it.

### Send back

- Any kind that didn't arrive for a game ScreenScraper's website shows it for, and the warnings: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern 'screenscraper.*(download|isn.t)'`.

## Steam store scraping

This checks what the fixtures can't: Steam's live store answering searches, its art arriving, and its titles matching your shortcuts' names. It needs no credentials. It uses the M3 set-up (`C:\OdysseyTest`) with the Steam shortcuts from [Windows and Steam games](#windows-and-steam-games), and the scrape CLI built with `dotnet build`: `$cli = '.\tools\scrape-cli\bin\Debug\net10.0\odyssey-scrape.exe'`.

1. **Opt in.** Under `[scraping]` in `C:\OdysseyTest\settings.toml`, set `provider = "steam"` and `fallback = ["screenscraper", "launchbox", "igdb", "steamgriddb"]`, and add `"hero"` and `"video"` to `media`. `& $cli --user-dir=C:\OdysseyTest providers` lists "Steam store: Ready" first. (Or in the app: Settings, Scraping, Default provider, then right until it says Steam store; Steam store's own page says no credentials are needed, and Test connection says "The Steam store answered.")
2. **One game.** `& $cli --user-dir=C:\OdysseyTest game "steam/<a shortcut>.url"`, then `show` for it: the title, description, developer, publisher and release date are Steam's, the metadata source is `steam`, and the cover, hero, logo, screenshot and video are from `steam`. Genre and players come from ScreenScraper or IGDB.
3. **Every game.** `& $cli --user-dir=C:\OdysseyTest system steam`, and the same for `windows` if it has shortcuts to games. Note the time and any games not found.
4. **Not a Steam system.** Scrape a Mega Drive game: the log has no `steam:` lines and nothing changed for it.
5. **In the app.** In the export, the Steam system's cards show Steam's library capsules, and a game's Images show its hero and logo. X on a game plays its trailer's clip, a few seconds without sound, after its screenshot.
6. **Logos.** Scrape Forza Horizon 6 (or another game from 2026), Battlefield 6 and Team Fortress 2 (empty shortcuts named after them will do): each has its logo from `steam`. Battlefield 6's may be its current season's.

### Send back

- Games matched to the wrong Steam game, and games not found with their file names (a game Steam no longer sells isn't found: that's expected).
- The `steam:` warnings: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern 'steam:'`, or the CLI's output.

## LaunchBox scraping

This checks what the fixtures can't (2026-11-01): LaunchBox's real dump downloading and indexing, its matches on your own files, its art arriving, and its job card. It needs no credentials. It uses the M3 set-up (`C:\OdysseyTest`) and the scrape CLI built with `dotnet build`: `$cli = '.\tools\scrape-cli\bin\Debug\net10.0\odyssey-scrape.exe'`. Note the first download's time: it's about 110 MB.

1. **The first download, in the app.** Delete `C:\OdysseyTest\cache\launchbox\` if it's there. In the export, Settings, Scraping, LaunchBox Games DB: "Local copy" says "Not downloaded". Press A: a job card, "Updating LaunchBox's database", counts the megabytes downloaded, then indexed, and ends "Done: LaunchBox's database is ready." The row then shows about 190,000 games and today's dates. Press A again: the card ends "LaunchBox's database is up to date." Test connection says it's reachable and how many games the copy has.
2. **LaunchBox alone.** Under `[scraping]` in `C:\OdysseyTest\settings.toml`, set `provider = "launchbox"` and `fallback = []`, and add `"hero"` and `"label"` to `media`. `& $cli --user-dir=C:\OdysseyTest system megadrive` (or a system you have more games for): note the time, the games not found, and any matched to the wrong game. `show` a few: the metadata source is `launchbox`, and the cover, back, spine, logo, fan art and cartridge or disc art are from `launchbox`.
3. **Regions.** Set `regions = ["jp"]`, then `clear` and `game` a game released in Japan under another name: its title is the Japanese one, and its cover the Japanese box. Set `regions = ["eu", "wor", "us", "jp"]` and do it again: the European box (or the American one when LaunchBox has no European one).
4. **Odd file names.** An arcade set (`arcade/<short name>.zip`, such as `sf2.zip`) and, if you have one, a WHDLoad Amiga game (`amiga/<name>_v1.2.lha`): both are found by their file name (method `filename`).
5. **The default order.** Put `provider = "screenscraper"` and `fallback = ["launchbox", "igdb", "steamgriddb"]` back (or delete the lines). A game ScreenScraper lacks art for gets LaunchBox's; one it has everything for asks LaunchBox nothing.
6. **Manual matching.** On a game, X, then "Scrape this game": LaunchBox's section lists its hits, each with its box, and choosing one scrapes the game with it.
7. **ScreenScraper's green backs** (needs your ScreenScraper credentials). With the default order and `"back"` in `media`, `clear` and then `game` Super Mario Odyssey on the Switch (its ScreenScraper back is the flat green placeholder). The output has `screenscraper: switch/...: back: a flat green placeholder`, the back is `from launchbox`, and the cover is still `from screenscraper`. A game whose ScreenScraper back is real keeps it.
8. **The weekly check.** `& $cli --user-dir=C:\OdysseyTest launchbox-info` says when the copy was checked; `launchbox-update` within the week says `Unchanged` at once, and `launchbox-update --force` asks LaunchBox (also `Unchanged`, unless a new dump was published since).

### Send back

- The first download's and index's times, from the job card or `launchbox-update`'s output, and `launchbox-info`'s size of the index.
- Games matched to the wrong LaunchBox game, and games not found with their file names.
- The `launchbox:` warnings: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern 'launchbox:'`, or the CLI's output.

## Manual matching

This checks what the fixtures can't: each provider's live search results, and scraping with the games you chose. It uses the M3 set-up (`C:\OdysseyTest`) with the M5 Mega Drive ROMs, your credentials from M7 part 1, and the export full screen: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen ++ --user-dir=C:\OdysseyTest`. A game whose file name isn't the game's name helps (rename a copy of a ROM to `Zz Mystery.md`, then rescan with F5).

1. **The search.** Focus a Mega Drive game, press X, then Scrape this game. "Search for" shows its title, and after a moment each provider has a section of results, the closest name first, with the year, the id and how close the name is. A game scraped before has its match marked "In use". Providers without credentials, and the Steam store, are under "Couldn't be searched", saying why.
   **Covers.** Each result has its cover on the left: "…" at first, then each provider's filling in from the top of its list within a few seconds (SteamGridDB's last: one request each). A result with no cover says "No cover". Look for a game with namesakes (Sonic the Hedgehog: the Mega Drive game, the 2006 one, the Master System one) and check you can tell them apart. Press B and Scrape this game again: the covers show at once (nothing is downloaded again). A warning in the log beginning `Match:` names a cover that failed to download; it must never show a password or `devpassword`.
2. **Another name.** On `Zz Mystery`, nothing matches. Press X, type the game's real name, Done: every provider is searched again.
3. **Choose.** Press A on the right result: the options say "Scraping …", then which providers found it. Close the options: the box shows the art of the game you chose, and the details its metadata.
4. **Another provider's game.** Scrape this game again and press A on an IGDB result: its cover and description now show (ScreenScraper's fill in only what IGDB lacks, such as the spine). Do it once more with the ScreenScraper result: ScreenScraper's are back.
4a. **Choosing SteamGridDB's art** (2026-10-15). With `logo` and `hero` in Media (the settings' Scraping › Media page), Scrape this game on a well-known game and press A on its SteamGridDB result. "Looking for SteamGridDB's images…", then "Front cover for …, Step 1 of 3": up to 12 covers, numbered, each filling in within a few seconds, with "Keep this one" first (showing the game's cover now) and focused. Move to the 3rd and press A: the logos. Press B: back to the covers, the 3rd marked "your choice". Press A on it, then on a logo and a hero. The options say "Scraping …"; close them: the box shows the 3rd cover, and Images (the game's options) shows it as the cover, replacing the old one. Do it again choosing "Keep this one" for each: nothing changes. A game SteamGridDB has one image of each for scrapes at once, with no chooser. The log's `Art:` line names each choice; the `Match:` line says "and the chosen cover, logo, hero".
5. **Correcting a match.** On a game matched to the wrong game, choose the right one. The wrong game's images (a back or spine the right one lacks too) are gone, not left behind.
6. **It sticks.** Scrape Mega Drive from its options (X on the system): the games you matched keep the games you chose. Reset this game on one, then Scrape this game: nothing is marked "In use" (your choice went with the clear).
7. **Arcade sets by their MAME names.** With Arcade's `rom_dirs` on your sets (`S:\Arcade`), Scrape this game on `1on1gov`, `3stooges` and `3wonders`. ScreenScraper's first result is the real game (1 On 1 Government, The Three Stooges In Brides Is Brides, Three Wonders), saying "matches the file's name" (or "contents"), even though "Search for" shows the short name. The log's `Match:` line says `screenscraper <n> (file: <id> by filename)`.
8. **Not found, saved.** Start the export with `--save-responses` added, and scrape Arcade from its options. For each game not found, `C:\OdysseyTest\scraped\responses\screenscraper\arcade\<file>.json` holds ScreenScraper's answer to the file lookup and what the title search found.

### Send back

- Games whose right result wasn't listed, with the name searched for, and any provider whose results looked wrong (wrong system, wrong names).
- Arcade sets whose file match was missing or wrong, and the `not_found` response files from step 8 (zip `scraped\responses\screenscraper\arcade`).
- Anything that took long or didn't answer the pad, and any message that was unclear.
- The log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Match|^Scrape|error|warning'`.

## Status indicators

This checks what a capture can't: the indicators following the device's real state as it changes. Use the Deck (or a laptop) and the export: `& .\artifacts\export\windows\OdysseyLauncher.exe --fullscreen`.

1. **What shows.** In the top-right corner you see the network, the battery's charge, and the time in your Windows time format (24-hour or 12-hour, as Windows' clock shows it).
2. **The battery.** Plug the charger in and out. Within 10 s, the icon changes to the charging one (green) and back. Below 10% on battery, it turns red.
3. **The network.** Turn Wi-Fi off: within a few seconds the crossed-out Wi-Fi icon (dimmed) shows. Turn it back on: it returns, with its bars. On the dock with a cable, the cable icon shows. Walk away from the router: the bars drop.
4. **The clock.** Watch the minute change: the clock follows within a second. Sleep the Deck for a few minutes, then wake it: the time is right at once.
5. **The settings.** Open Settings (Menu). In the UI section, turn Clock, Battery and Network off and on, with A and with left and right. Each one disappears and comes back at once, top right, and the others close up against the right edge with no gap. Close Settings and restart the app: your choices are kept.
6. **A game.** Launch a game and quit it. The indicators are still right, including the time.

### Send back

- Any state that showed wrong or late: which one, what it showed, and what Windows' own tray icons showed.
- A Wi-Fi signal that never shows bars (all arcs bright, always): the WLAN service couldn't answer.

## A game's screen and video

This checks what a capture can't: a video's sound, and a real manual. Use the export on a library with scraped art and videos (`[scraping] media` with `video`, then scrape a system), and a game with a manual, on the Deck or a PC with speakers. (A game's details screen, Y, became its screen's Game and Details tabs on 2026-12-20.)

1. **The Game tab.** In a system's games, press X on a game. Its screen opens on the Game tab: its screenshot above its description, its cover and a few facts at the right, its system and file at the bottom left. After 3 seconds the video takes the screenshot's place, its sound in step with the picture (watch a hit or an explosion); it plays again from its start when it ends. Right moves onto the description; up and down scroll a long one. Moving to another tab, or B, stops the video and its sound at once.
2. **A video Windows can't play.** On a game whose video is H.264 4:4:4 (about a fifth of ScreenScraper's arcade videos), the screenshot stays.
3. **The Details tab.** Every fact the game has, a row each. On a game with a manual, "Read the manual" comes first and opens it full screen.
4. **Y.** In the games grid, Y opens the game's savestates ([The savestate picker](#the-savestate-picker)). L3 still adds or removes the favourite.

### Send back

- A video whose sound drifts away from its picture, or stutters: which game, and whether it was on the Deck or docked.
- A video that didn't play, on a game whose video isn't H.264 4:4:4.

## Turning an item with the right stick

This checks what a capture can't: a real stick's feel (its speed, its deadzone, and a stick that drifts). Use the export on the Deck, with only the pad.

1. **A game.** In a system's games, push the right stick right: the focused game turns round its vertical, the front going right, slowly with the stick a little way over and fast at its edge; it stops swaying. Left turns it back and keeps going round. Up tips its front up towards the top of the screen, down the other way; either stops before it turns over. It turns in place, about its middle, and nothing else moves.
2. **Let go.** Let the stick go: the game stays where you left it, and holds still. A resting stick (or one that drifts a little) turns nothing.
3. **Moving on.** Move the focus with the D-pad or the left stick: the game you left goes back square at once, and the new one starts square, swaying. Go back to the first: it's square.
4. **A system.** Back on the systems grid, the right stick turns the focused system's card (or console) the same way, and moving on sets it square.
5. **Elsewhere.** With the settings, a game's options or its details open, the right stick does nothing to the grid behind. Launch a game: the item spins up and flies forward as before, whether or not you'd turned it.

### Send back

- A speed that feels wrong (too fast to aim, or too slow to go round), which way up and down should turn it if it feels backwards, and an item that turns by itself with the stick at rest.

## Inspecting a game with R3

This checks what a capture can't: a real pad's R3 (pressing the right stick), and whether pressing it turns the game too. Use the export on the Deck, with only the pad.

1. **Inspect.** In a system's games, press R3: the focused game moves to the middle of the screen, facing you, and grows until it's nearly as tall as the screen. The rest of the grid stays where it was, behind it. The game isn't faded at the top or bottom of the screen.
2. **Turn it.** Push the right stick: the big game turns in place, as it does in the grid. Pressing R3 can nudge the stick, so watch whether the game turns a little as you press it.
3. **Back with R3.** Press R3 again: the game goes back to its place in the grid, swaying.
4. **Back with B.** Inspect again and press B: the game goes back, and you're still in the system's games. B again goes back to the systems.
5. **Back by moving.** Inspect again and move the focus with the D-pad: the game goes back as the next one is focused, at its normal size.
6. **Play.** Inspect a game and press A: it spins up from where it is and the game starts. After it ends, the game is still inspected; R3 or B puts it back.

### Send back

- A game that leaves the screen when inspected without being turned (which system and game), one that's clearly smaller than the screen, and whether the size feels right on the Deck and docked.
- Whether pressing R3 turns the game noticeably.

## Turning an item with W, A, S and D

This checks what a capture can't: how held keys feel, since a key is the stick at full tilt with nothing in between. Use the export on a PC, with the keyboard only.

1. **A game, inspected.** In a system's games, press Z, then hold D: the game turns round its vertical, the front going right, as the right stick turns it; A turns it the other way. W tips its front up, S down, each stopping before it turns over. Hold W and D together: it turns both ways at once. Let go: it stays where you left it. The arrow keys still move to the next game, which ends the inspection.
2. **The grids.** Without inspecting, W, A, S and D turn the focused game, and on the systems screen the focused system, and moving on sets it square.
3. **A system's details.** Press I on a system: W, A, S and D turn its model; the arrows still turn it a step and scroll.
4. **A manual.** Open a game's manual and zoom a page (Enter): W and S scroll it, as up and down do.
5. **The hints.** In a system's details, the "Turn the model" hint shows the arrows and W A S D; with a pad last used, the D-pad and the right stick.
6. **Typing.** In the settings, open any setting that takes text (the on-screen keyboard): typing W, A, S and D types them, and nothing behind turns.

### Send back

- Whether a held key turns too fast to stop where you want, and anything that turns or scrolls while typing.

## A system's details

This checks what a capture can't: a real pad on the screen, and how the model looks on the Deck and docked. Use the export on your own library, with the console theme.

1. **The screen.** On the systems grid, press Y on Mega Drive. Its details open: the console on the left, large, on Mega Drive's background, with the cartridge going in as it does when focused in the grid; on the right its whole description, then its details (maker, year, games, last scan, emulator and alternatives, ROM folder, file types, view, sort, models, ScreenScraper and IGDB ids). Y or B goes back to the grid, on Mega Drive.
2. **Scrolling.** Up and down scroll the description and details; LB and RB a page at a time.
3. **Turning.** Push the right stick: the console turns as it does in the grid, and stays turned when you let go. Left and right on the D-pad turn it a step at a time, held to keep turning.
4. **Others.** Try Game Gear and Game Boy (the console theme's other consoles), a system with a memory card (its name on the label), and Favourites, Recently played and All games (their games counted). A system whose ROM folder you set in the settings lists that folder.
5. **Docked.** Docked to the 4K display, open Mega Drive's details: the console is as sharp as the grid's items, not blurred.

### Send back

- A model cut off at the frame's edge (which system), or one that looks much smaller than the others.
- A field that's wrong for your setup (a folder, an emulator, a sort), with what it said.

## Deleting a game

This checks what a capture can't: deleting from a network share, and your own playlists. **Use copies, never the only copy of a game:** a deleted file doesn't go to the Recycle Bin. Copy a multi-disc game (an `.m3u` with its `.cue`/`.bin` or `.chd` discs) and a single-file game into a writable folder on the NAS that a system's `rom_dirs` lists, and rescan.

1. **The question.** X on the multi-disc game, then down to the last row, "Delete this game" (in red: "Deletes <name>.m3u and every file it lists"). A: the question lists the `.m3u`, then its discs and their tracks, the size and the folder, and starts on "Keep it". B, or "Keep it", leaves everything as it was.
2. **Delete.** Again, then left to "Delete it" and A. The options close, the game is gone from the grid and the focus is on the next game. In Explorer, the `.m3u`, its discs and their tracks are gone, and so is their own folder if nothing else was in it; nothing else in the ROM folder is touched.
3. **A single file.** Delete the single-file game the same way.
4. **A read-only share.** On a system whose folder is on the read-only share (`S:\`), try to delete a game: "Not deleted" says why, and the game stays in the grid.
5. **Coming back.** Copy the deleted single-file game back and rescan: it comes back with its art, favourite and play history.

### Send back

- A file the question listed that shouldn't go (or one missing from it), with the playlist's lines.
- Anything left behind in the ROM folder after step 2.

## A release's built-in ScreenScraper credentials

A release carries ScreenScraper's developer credentials (ARCHITECTURE.md A5, "Secrets"), written by the release workflow from the repository's secrets, so a user only enters their own account. Only a release built by the workflow has them: a script can't check them against ScreenScraper without a network call.

1. Run the release workflow by hand (Actions > Release > Run workflow), or push a tag, and unzip its `OdysseyLauncher-<version>-windows-x86_64.zip`. In the log, "Built-in credentials" should say it wrote the file, and "Build and test" should pass (`BuiltInAccountsTests` fails if the file wasn't compiled in).
2. Use an empty user folder, so your own `secrets.toml` isn't read: `.\OdysseyLauncher.exe -- --user-dir=C:\OdysseyRelease`.
3. Open Settings > Scraping. ScreenScraper should say `Ready, anonymous`. Its page should list only "Your account" (username and password): no developer credentials. Then add `dev_id = "x"` under `[screenscraper]` in `C:\OdysseyRelease\secrets.toml`, reopen the page, and check nothing changes (after Test connection, the log says it's ignored).
4. Test connection: it should connect, as an anonymous user.
5. Set your username and password, then test again: it should connect with your account's threads and quota, and ScreenScraper should now say `Ready`.
6. Scrape one game (X on it, then scrape) and check it gets its metadata and cover.
7. Look for the credentials where they mustn't be: `Get-ChildItem C:\OdysseyRelease -Recurse -File | Select-String -Pattern '<your dev password>' -SimpleMatch` finds nothing, and neither does the same over `"$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs"`.

### Send back

- Any step that differed, especially a ScreenScraper refusal at step 4 (the message it gave), or a credential found at step 7 (which file).

## Importing an ES-DE gamelist

An import copies a whole system's media off the NAS (the NES folder has 4.7 GB of videos), so it's yours to run. Use a user folder of its own, so your library isn't changed: `C:\OdysseyGamelist\systems.toml` with `[systems.nes]` and `rom_dirs = ['S:/Nintendo Entertainment System']`, then `godot --path godot -- --user-dir=C:\OdysseyGamelist` (or the export, with `-- --user-dir=...`).

1. **Find it.** Once NES is scanned, X on it, then down to Import > "Import gamelist.xml". The question names `S:\Nintendo Entertainment System\gamelist.xml` and says all 1,196 of its games are in the library, how many get metadata, about 1,150 of each kind of file (and its manuals, if the gamelist names any), and the ScreenScraper matches.
2. **Import.** Choose Import, then B back to the grid. The progress card counts files; titles change at once (Adventure Island 2 becomes Adventure Island II), and covers appear in the grid as the import goes. It should take about a quarter of an hour.
3. **Cancel and finish.** Cancel the card part way (its Cancel), then import again: the question now offers only what's left, and the import finishes it.
4. **A game.** Y on 720 Degrees: its description, release date (1 November 1989), developer, publisher, genre and players, "Metadata: Yours", and cards for its video (it plays), front cover, screenshot and logo. X > Metadata shows the values as yours.
5. **Nothing moved.** In Explorer, `S:\Nintendo Entertainment System\images` and `videos` still have their files (the share is read-only anyway); the copies are in `C:\OdysseyGamelist\media\nes\{covers,screenshots,logos,videos,manuals}\`, named without the ROM's extension (`720 Degrees (USA).png`), as ES-DE names them.
6. **Again.** Import once more: "Nothing new to import".

### Send back

- The question's numbers at step 1, and the card's outcome at step 2, with how long it took.
- A game whose title or art came out wrong, with its `<game>` entry.

## Preferred regions and partial system scrapes

A live scrape needs your credentials, so it's yours to run. Use a user folder of its own with a system you've scraped before (the M7 part 2 set-up, `C:\OdysseyTest`, with Mega Drive, is fine).

1. **Regions.** Settings, then Scraping, then Preferred regions: Europe 1st, World 2nd, USA 3rd, Japan 4th, the rest Off. Move USA up twice (left, or its ↑): it's 1st, the focus stays on it, and `settings.toml` has `regions = ["us", "eu", "wor", "jp"]`. Turn Japan off and United Kingdom on. Turning off the last one left says it needs at least one.
2. **A region at work.** X on a game with different US and European covers (Sonic the Hedgehog 3, say), Reset this game, then Scrape this game: the cover is the US box. Put Europe first again and repeat: the European box.
3. **No front cover.** On Mega Drive's options, delete one game's cover file in `media\megadrive\covers\` first and rescan the library and media (Shift+F5). "Scrape games without a front cover" says 1 game of the system's; start it. Only that game is scraped (the progress card counts 1), and it gets its cover back.
4. **No screenshot.** With Screenshot on under Media to scrape, "Scrape games without a screenshot" counts the games without one; start it, then open it again: the count is now the games no provider has a screenshot for.
5. **Not scraped recently.** Right after step 4, "Scrape games not scraped in the last 30 days" counts only the games steps 2 to 4 didn't scrape; with every game scraped today it says there's nothing to scrape.

### Send back

- Step 2's covers, and each step's count and the card's outcome.
- ScreenScraper's quota (the providers page) before and after step 3, to show only the one game was asked for.

## Moving the media folder

Moving between drives copies every file, so it's yours to run on real media. Use a user folder of its own with media in it (the gamelist test's `C:\OdysseyGamelist`, or `C:\OdysseyTest` once scraped), and a second drive or a USB stick with room for it.

1. **The page.** Settings, then Library, then Media folder: the folder is `<user folder>\media`, "Use the default folder" says In use, and the note counts its files and size.
2. **Another drive.** Change, open the other drive, make a folder there in Explorer (`E:\Launcher media`), choose it. The question says how many files and that each is copied, then deleted from the old folder. Choose Move it there: the dialog counts files and bytes, then says how many moved. `settings.toml` has `media = "E:/Launcher media"`, the old folder's system folders are gone, and the grid's covers, a game's details (its video plays) and its images (X, then Images) all show.
3. **Stop.** Change back to the default and Stop part way: "Not moved", everything still on the other drive, nothing in the old folder but empty folders, `settings.toml` unchanged.
4. **Back.** Use the default folder again and let it finish: the media is back in `<user folder>\media`, and `media` is gone from `settings.toml`.
5. **Use it as it is.** Copy the media folder to the other drive in Explorer, then choose that copy and Use the folder as it is: the library rescans, and everything still shows.
6. **Busy.** Start "Scrape what's missing", then open Media folder and choose Change: it says to wait for scraping to finish.

### Send back

- Step 2's file count and how long it took, with the drive types (SSD, USB stick, share).
- Anything that showed a placeholder afterwards, with its file.

## Graphics settings

This checks what the scripts can't: exclusive fullscreen around a real emulator, and Vulkan on your PCs. It uses the M3 set-up (`C:\OdysseyTest`) and the export, started without window arguments so settings.toml's screen mode applies: `& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyTest`. Use the gamepad.

1. **Screen modes.** Settings, then Graphics. Step Screen mode with left and right through Fullscreen, Borderless and Windowed: each applies at once (a window is centred at Window size). In Windowed, step Window size: the window follows, never bigger than the screen.
2. **Exclusive fullscreen and a game.** Choose Fullscreen, close the settings and launch a Mega Drive game: the emulator takes the screen (it may flash black once), and when you quit it the launcher comes back in exclusive fullscreen, with focus. Alt+Tab away and back once while browsing: the launcher returns as it was.
3. **3D resolution.** Back in Borderless, step 3D resolution through Automatic, Native and the heights: the boxes get softer or sharper, the menus and text don't.
4. **Vulkan.** Choose Renderer, Vulkan: the row says "From the next start", and a question offers to restart. Choose Restart now: the launcher closes and opens again, and the row now says "Running now". `override.cfg` beside the executable has the driver line. Browse and launch a game as in step 2.
5. **Back to Direct3D 12.** Choose Direct3D 12 and Later, then quit and start the launcher: it runs Direct3D 12, and `override.cfg` is gone.
6. **Anti-aliasing.** On your weakest PC, step Anti-aliasing through Off, 2× and 4×, closing the settings each time: the consoles' edges get smoother, in the grid and in a system's details (Y). Scroll a big system at 4×: it should stay smooth.

### Send back

- Anything that differed, especially the launcher not coming back in exclusive fullscreen after step 2, or not restarting in step 4.
- The log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Display|^Launch|error|warning'`.

## Windows' full screen experience

This checks what only a reboot can: the launcher coming back after a full-screen game when Windows starts straight into the full screen experience (2026-10-09 in ARCHITECTURE.md's decisions log). There, the shell hides (cloaks) the windows behind a full-screen game and, after a boot into it, doesn't show the launcher again when the game ends, so the launcher minimises and restores itself. It needs a machine whose full screen experience is set to start at sign-in, and the launcher with a RetroArch system.

1. **A RetroArch game.** Restart into the full screen experience, start the launcher, and launch a game through RetroArch (it starts full screen). Quit RetroArch: within about a second the launcher is back with focus, never a black screen that stays until you switch apps.
2. **Another.** Launch a game on a different system through RetroArch, and quit it: the same.
3. **A program.** Launch a program from Windows (a shortcut to Firefox, say) and close it: the launcher comes back.
4. **After desktop mode.** Switch to desktop mode and back to the full screen experience without restarting, and repeat step 1: the same.

### Send back

- Anything that differed, and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Launch|error|warning'`. `the launcher window is shown again, <n> ms after the game ended` means the shell had hidden it and the minimise and restore showed it; `Launch window (...)` lines describe the windows when it didn't come back cleanly.

## The controller in another app

This checks that a pad used in another app doesn't move the launcher behind it, and works in the launcher again as soon as it has the focus (2026-12-16 in ARCHITECTURE.md's decisions log). It needs a gamepad, and no game running.

1. **Game Bar.** In the systems grid, open Game Bar (the Xbox button or Win+G) and move around it with the pad: the launcher doesn't move. Close it with B: the pad moves the launcher at once, and that B didn't also go back.
2. **Settings.** Open Windows Settings over the launcher (in a system's games, with a settings panel of the launcher's open too) and use the pad in it: neither the grid nor the panel moves. Click the launcher: the pad works in it.
3. **After a game.** Launch a game and quit it: the pad works in the launcher without a click.
4. **The full screen experience.** Repeat steps 1 and 3 there, and start the launcher at sign-in: the pad works straight away.
5. **Linux** (if one is to hand). On KDE, Alt+Tab to another window and use the pad: the launcher doesn't move; Alt+Tab back: it does. On a Steam Deck in game mode, the same with the Steam button's menu open.

### Send back

- Any step where the launcher moved behind another app, or the pad did nothing in the launcher while it was in front.

## Auto-configured controllers in Eden

This checks what the fake emulator can't: Eden playing with the pads the launcher set up for it (A5, "Eden's controllers"). It uses the M3 set-up (`C:\OdysseyTest`), RetroBat's Eden (`C:\RetroBat\emulators\eden`, which is portable, so its config is `user\config\qt-config.ini` beside it), a Switch game of your own, and the export: `& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyTest`.

1. **Set-up.** Add `emulators = 'C:\RetroBat\emulators'` under `[variables]` in `C:\OdysseyTest\settings.toml`, and copy the game into `C:\OdysseyTest\ROMs\switch\`. Open the Switch's options (X on it): Auto-configure controllers says Yes.
2. **The Deck alone.** With only the Deck's own controls, choose the game with A. In the game, A, B, X and Y are where a Switch has them (A on the right), and the sticks, triggers, shoulders, D-pad, + and − work. Quit Eden.
3. **Two pads.** Connect an Xbox pad and choose the game with it: the Xbox pad is player 1 and the Deck player 2 (Eden's Emulation > Configure > Controls shows both). Quit, choose the game with the Deck: the other way round.
4. **A/B and X/Y.** Turn "Switch mapping for A/B and X/Y" to Yes and launch with the Xbox pad: in the game, the pad's A (at the bottom) confirms as the Switch's A does, and X and Y are where they're labelled. With a Pro Controller (or an 8BitDo pad in Switch mode), nothing changes: its labels already match. Turn it back to No.
5. **Off.** Turn Auto-configure controllers to No, change a button in Eden's own controls, quit it, and launch again: your change is still there.
6. **The backup.** `qt-config.ini.odyssey-backup` beside Eden's config is the file from before step 2.

### Send back

- Anything that differed, especially a button in the wrong place (with step 4's setting on or off), a pad left out that should be a player, or the Deck pressing twice (as two players).
- The log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Launch|error|warning'`. `Launch controllers for Eden: ...` says which pad became which player and why any was left out.

## The theme downloader

This checks what the tests can't: the published list on GitHub, a real theme's clone over the network, and the page with a pad (docs/ARCHITECTURE.md A6, "Downloading themes"). It needs `GeekRhapsody/odyssey-themes` to exist with at least one theme listed, and uses the export with its own user folder, so your themes aren't touched: `& .\artifacts\export\windows\OdysseyLauncher.exe ++ --user-dir=C:\OdysseyThemesTest`.

1. **The list.** Menu, then Look, then Download themes. The themes show within a few seconds, each with its first screenshot, and "Get" on its right. X on one shows its details; A on a screenshot shows it full screen, left and right go through them, B goes back.
2. **Get.** A on a theme: a progress card counts up, then "<name> is installed" asks to use it. Use it: the theme loads without a restart. `C:\OdysseyThemesTest\themes\<id>\` holds it, and `themes-staging` is gone.
3. **Offline.** Turn the network off and open Download themes again: the list from last time shows, with a line saying it couldn't be brought up to date. Turn it back on.
4. **Update.** A on the installed theme: "up to date". Change a line of its `theme.toml` by hand and press A again: still "up to date", and your change is kept (there's nothing new to overwrite it).
5. **Remove.** Choose another theme under Theme, then Y on the downloaded one and Remove it: its folder is gone. Y on the theme in use says to choose another first.
6. **From the command line.** `.\tools\scrape-cli\bin\Debug\net10.0\odyssey-scrape.exe --user-dir=C:\OdysseyThemesTest themes` lists the same themes and states.

### Send back

- Anything that differed, how long step 2 took and the theme's size, and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Themes|error|warning'`.

## Updating the launcher

This checks what the tests and the local feed can't: GitHub's API and download over the network, and an update from a real release (docs/ARCHITECTURE.md A1, "Updates"). Until two releases have "Check for updates", it uses an export of this branch labelled as an older version, so GitHub's latest release is offered. Everything happens in `C:\OdysseyUpdateTest`; your installed launcher and AppData aren't touched.

1. **An "old" launcher.** In `Directory.Build.props` set `<Version>` to `0.0.1` (and `config/version` in `godot/project.godot`), then `dotnet build`, `godot --headless --path godot --build-solutions --quit` and `godot --path godot --export-release "Windows Desktop" C:\OdysseyUpdateTest\OdysseyLauncher.exe` (make the folder first; the export's log says "published OdysseyUpdater.exe", and it's beside the executable). Put the version back (`git checkout -- Directory.Build.props godot/project.godot`), and create an empty `C:\OdysseyUpdateTest\portable.txt`.
2. **Check.** Run `C:\OdysseyUpdateTest\OdysseyLauncher.exe`, open the settings (Menu), and at the bottom choose Check for updates. Within a few seconds, "Update to <latest>?" says you have 0.0.1, lists the release's changes and its size.
3. **Not now.** B: nothing happens, and `C:\OdysseyUpdateTest\.odyssey-update` doesn't exist.
4. **Stop.** Check again, choose Update and restart, then press B while it downloads: "Update stopped", and `.odyssey-update` is gone.
5. **Offline.** Turn the network off and check: "Couldn't check for updates" says GitHub couldn't be reached. Turn it back on.
6. **A folder it can't write to.** Copy the 0.0.1 export to a folder under `C:\Program Files` (as an administrator), run it as yourself and choose Update and restart: it says the folder can't be written to, and nothing changes.
7. **Update** (last: the release it installs may not have "Check for updates" yet). Check again and choose Update and restart: the download counts up, the launcher closes, and a few seconds later it opens again at the systems screen. `(Get-Item C:\OdysseyUpdateTest\data_OdysseyLauncher_windows_x86_64\Launcher.Core.dll).VersionInfo.ProductVersion` is the release's version; `userdata` and `portable.txt` are still there, your library and settings with them, and `.odyssey-update` holds at most `OdysseyUpdater.exe` (the helper can't delete itself; the next check does).

### Send back

- Anything that differed, how long the download and the restart took, and `C:\OdysseyUpdateTest\userdata\logs\update.log`.

## Game manuals

This checks what the tests and the made-up manual can't: real scraped manuals (large scans, hundreds of pages, some odd PDFs) read with a pad, at your screen's size (docs/ARCHITECTURE.md A1 `Screens`, "ManualViewer"). It uses your own library and the app's AppData folders; step 4 deletes one manual, which a scrape brings back.

1. **Scrape some.** Settings, Scraping, Media: turn Manual on. Scrape a few games ScreenScraper has manuals for (X on a game, Scrape this game), including a big one (a PlayStation or Saturn game's).
2. **The card.** Y on one of them: a Manual card after the video shows its cover and "<n> pages, <size>".
3. **Read it.** A on the card. The first page shows within a second, fitted to the screen. Right and left turn the page; LB and RB go ten pages; LT and RT go to the first and the last. A (or R3) zooms to the page's width: the right stick scrolls it smoothly, up and down in steps, and down at the bottom goes to the top of the next page. A again shows the whole page. B goes back to the details.
4. **Remove it.** X on the game, Media: the Manual card shows the same cover and page count. Y on it, then Remove it: the card says None, and Y on the game no longer shows a Manual card.
5. **Quit.** Quit the app from the power menu (View): it closes normally (no error dialog, and nothing new in Windows' Event Viewer, Windows Logs, Application, from Godot or .NET).

### Send back

- Anything that differed, the biggest manual's page count and size, how long its first page took to show, and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Manual|error|warning'`.

## The PlayStation Vita in Vita3K

This checks what the tests and the fake emulator can't: real Vita games installed by Vita3K on their first launch, booted by their title id after that, full screen, with the launcher seeing each game end (docs/ARCHITECTURE.md A5, "Vita3K's games"). It uses the M3 set-up (`C:\OdysseyTest`) and the export. Install a current Vita3K (from 2026-10-09 or later, for `--frontend=sdl`) under `C:\Emulators\Vita3K\`, start it once on its own to install the firmware it asks for, and quit it. Point `[systems.psvita] rom_dirs` in `C:\OdysseyTest\config\systems.toml` at your Vita folder (`S:\Sony PlayStation Vita`), or copy two small games' `.vpk` files into `psvita\` under your ROM root, and rescan.

1. **First launch: installed, then played.** Launch a game Vita3K doesn't have yet (a small one, such as Age of Zombies): the launcher's running screen stays while Vita3K installs it (no window of its own meanwhile), then the game starts full screen. Quit it from Vita3K's window (close it, or Alt+F4): Vita3K quits with it, and the launcher comes back with focus. The log's `Launch` line shows the package's path as Vita3K's only game argument.
2. **Next launch: booted by its title id.** Launch the same game again: it starts within a few seconds, without installing, and the log's `Launch` line ends with `-r PCSE00362` (its title id). Quit it as before.
3. **ES-DE's file.** Make `psvita\Age of Zombies.psvita` holding only `PCSE00362` and rescan: launching it boots the installed game the same way. Make one holding the id of a game Vita3K doesn't have: the launch fails at once, saying the game isn't installed in Vita3K.
4. **Where Vita3K keeps its games.** If your Vita3K is portable (a `portable` folder beside `Vita3K.exe`) or its `config.yml` sets `pref-path`, step 2 still boots by title id rather than installing again.

### Send back

- Anything that differed (especially a game installed again on its second launch, or the launcher coming back while the game still ran), how long the first launch's install took and the game's size, your Vita3K's version (its window's title), and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Launch|error|warning'`.

## Linux: the AppImage on CachyOS (KDE)

This checks what WSL can't: the AppImage on a real Linux desktop, with its GPU, KDE's window manager, a pad and a real emulator (ROADMAP.md, L1). The launcher has no Linux emulator profiles yet (L2), so you point it at your emulators yourself, below.

**Set-up (once).**
- Copy `artifacts/linux/OdysseyLauncher-0.21.0-linux-x86_64.AppImage` and its `.sha256` from the Windows PC into `~/Applications` (make the folder if need be), then, in a terminal there: `sha256sum -c OdysseyLauncher-0.21.0-linux-x86_64.AppImage.sha256` (it should say OK), and `chmod +x OdysseyLauncher-0.21.0-linux-x86_64.AppImage`.
- A few ROMs under `~/ROMs/<system>` (the default ROM root), such as `~/ROMs/megadrive` and `~/ROMs/snes`, or your NAS's folders later in Settings > Library (the ROM root) and Settings > Systems (a system's own).
- RetroArch and a Mega Drive core: `sudo pacman -S retroarch libretro-genesis-plus-gx`. Then make `~/.config/OdysseyLauncher/emulators.toml` (start the launcher once first, so the folder exists) holding:

  ```toml
  [emulators.retroarch-genesis-plus-gx]
  executable = "/usr/bin/retroarch"
  core = "/usr/lib/libretro/genesis_plus_gx_libretro.so"
  ```

1. **Starting.** Double-click the AppImage in Dolphin (the file manager); if KDE asks, choose to run it. Quit it (View, Quit Odyssey Launcher), and start it again from a terminal: `~/Applications/OdysseyLauncher-0.21.0-linux-x86_64.AppImage`. Among the first lines, `Vulkan … Using Device #0:` names your GPU, and `Launcher.Core …` ends `mobile/vulkan`.
2. **The systems grid.** Slab's cards each show their system's image. The first start bakes them in the background, so they appear within about ten seconds (the log's `Theme: logos: 173 baked, 0 failed` line gives the time); after that they're there at once. In Settings > Theme try Console and Classic View, then go back to Slab.
3. **Browsing.** Enter a system, scroll its games, inspect one (R3) and put it back, and go back to the systems. Note any stutter while scrolling.
4. **Graphics.** Settings > Graphics: Renderer says Vulkan, "The only renderer on Linux", with nothing to choose. Try each screen mode (Borderless, Fullscreen, Windowed) and note anything odd: a window in the wrong place, a black screen, a blurry picture.
5. **Launching.** Launch a Mega Drive game: RetroArch starts full screen with it. Quit RetroArch: the launcher comes back. Note whether it's in front with the focus, or you had to click it or Alt+Tab to it (Linux's focus hand-back isn't written yet, so KWin decides). If you have a standalone emulator installed (Dolphin, PCSX2, ...), set its program in Settings > Emulators with the picker (its folders start from `/`, your home folder, Desktop and Downloads) and launch a game with it too.
6. **A pad.** Navigate the grids and the settings with your controller alone.
7. **Folders.** The launcher keeps its config in `~/.config/OdysseyLauncher`, its databases and media in `~/.local/share/OdysseyLauncher`, and its cache in `~/.cache/OdysseyLauncher`. Then the portable mode: quit, make an empty `portable.txt` beside the AppImage (`touch ~/Applications/portable.txt`), and start it: it begins with an empty library in `~/Applications/userdata/`. Delete `portable.txt` and `userdata` afterwards.
8. **Downloading a theme.** Settings > Appearance > Download themes: the list loads, and a theme installs and can be chosen (this is libgit2 and your system's OpenSSL working from the AppImage).
9. **The taskbar.** While it runs, KDE's taskbar shows Odyssey Launcher with its icon (a cube in a ring), not a generic one.

### Send back

- Anything that differed, above all a step that failed, a wrong-looking screen, or the launcher not coming back after a game.
- Your set-up: `echo $XDG_SESSION_TYPE` (wayland or x11), Plasma's version (`plasmashell --version`), the GPU and its driver (step 1's `Vulkan … Using Device` line), and the display's resolution and scale (System Settings > Display).
- The log lines: `grep -E '^(Launch|Boot|Theme: logos|Vulkan)|ERROR|WARNING' ~/.local/share/godot/app_userdata/"Odyssey Launcher"/logs/godot.log`.
- The first Linux bench numbers, with nothing else running: `~/Applications/OdysseyLauncher-0.21.0-linux-x86_64.AppImage --resolution 1280x800 -- --bench=$HOME/odyssey-bench-boot.json --bench-frames=600`, and with your library's biggest system, `… -- --bench=$HOME/odyssey-bench-scroll.json --bench-scenario=scroll`. Send both JSON files.

## Linux: emulators found on their own

This checks L2 (ROADMAP.md): the built-in Linux profiles find your emulators where they're installed, with no `emulators.toml` of yours. In a virtual machine, give it a Vulkan driver first (CachyOS: `sudo pacman -S vulkan-swrast`), or the launcher falls back to OpenGL.

**Set-up (once).**
- Make a new AppImage on the PC (`dotnet build`, then `.\tools\linux\make-appimage.ps1`) and copy `artifacts/linux/OdysseyLauncher-0.22.1-linux-x86_64.AppImage` and its `.sha256` across as in the AppImage test above.
- Move your own emulators file aside, so only the built-in profiles are used: `mv ~/.config/OdysseyLauncher/emulators.toml ~/.config/OdysseyLauncher/emulators.toml.l1`.
- RetroArch and a Mega Drive core from the distribution (CachyOS: `sudo pacman -S retroarch libretro-genesis-plus-gx`; Mint: `sudo apt install retroarch libretro-genesisplusgx`), or RetroArch's Flatpak (`flatpak install flathub org.libretro.RetroArch`) with Genesis Plus GX from RetroArch's Online Updater, Core Downloader.
- A standalone emulator with a game for it: DuckStation's AppImage in `~/Applications` (`chmod +x` it) with a PlayStation game in `~/ROMs/psx`, say, or PCSX2's Flatpak with a PS2 game.

1. **The Emulators page.** Settings > Emulators has no folder rows; its note says where the profiles look. Mega Drive's "RetroArch: Genesis Plus GX" says Found, with the program it found in place of `retroarch, or 7 more places` (`/usr/bin/retroarch`, or the Flatpak's export); the standalone's row too. A profile you haven't installed says Not found.
2. **RetroArch.** Launch a Mega Drive game: RetroArch starts full screen with Genesis Plus GX. Quit it: the launcher comes back.
3. **A standalone emulator.** Launch the PlayStation (or PS2) game: DuckStation (or PCSX2) runs it.
4. **Choosing RetroArch.** On RetroArch: Genesis Plus GX's row press A, pick RetroArch's program in the picker, and choose "All": `~/.config/OdysseyLauncher/settings.toml` gets `retroarch = "<that program>"` under `[variables]`, and every RetroArch row uses it. Delete that line afterwards.
5. **A desktop shortcut.** Copy an application's shortcut into the Desktop system's folder (`mkdir -p ~/ROMs/desktop; cp /usr/share/applications/org.kde.kcalc.desktop ~/ROMs/desktop/`, or GNOME's calculator on Mint), rescan (F5) and launch it from Desktop Apps: the calculator opens, and closing it brings the launcher back.
6. Put your emulators file back: `mv ~/.config/OdysseyLauncher/emulators.toml.l1 ~/.config/OdysseyLauncher/emulators.toml`.

### Send back

- Anything that differed, above all an emulator that wasn't found (and where it's installed: `which retroarch`, `flatpak list --app`, `ls ~/Applications`), or a launch that failed.
- The distribution, and how each emulator was installed.
- The log lines: `grep -E '^Launch|ERROR|WARNING' ~/.local/share/godot/app_userdata/"Odyssey Launcher"/logs/godot.log`.

## Linux: parity on KDE

This checks L3 (ROADMAP.md) on both virtual machines, CachyOS (KDE) and Linux Mint: what Windows does that Linux now does too.

**Set-up (once).** Make a new AppImage on the PC (`dotnet build`, then `.\tools\linux\make-appimage.ps1`) and copy `artifacts/linux/OdysseyLauncher-<version>-x86_64.AppImage` and its `.sha256` across as in the AppImage test above.

1. **The power menu.** Press View in the grids: Restart, Shut down and Sleep each show their usual description, not a reason they're unavailable. Choose Sleep: the VM sleeps (or, if its hypervisor can't wake it, note that), and once it's woken (KDE and Mint show their lock screen first) the launcher is where you left it. Then Restart: the launcher quits and the VM restarts. Then Shut down: the VM turns off. On one VM, also log a second user in (Switch User), switch back and open the menu: Restart and Shut down may now say they need an administrator's password, and aren't offered.
2. **The status indicators.** Top right, a VM shows no battery and the cable icon. Disconnect the VM's network (the hypervisor's network cable setting): within ten seconds the icon shows no connection; reconnect it and the cable comes back. If you can, also try a laptop (the AppImage from a USB stick) or a USB Wi-Fi adapter passed through to a VM: the battery's percentage and charging icon follow the charger being plugged and unplugged, and the Wi-Fi icon's bars follow the signal (compare KDE's or Mint's own network icon). A paired controller's battery doesn't show as the computer's.
3. **The pickers.** Pass a USB stick through to the VM. On CachyOS, KDE doesn't mount it until you open it (in Dolphin, or the device notifier in the panel); Mint mounts it as it's plugged in. Then Settings > ROM folders, add a folder: the picker lists the stick by its name after File system (its detail `/run/media/<you>/<name>` on CachyOS, `/media/<you>/<name>` on Mint), and opens it. Mount a share under `/mnt` (the NAS: `sudo mkdir -p /mnt/nas && sudo mount -t cifs //<nas>/<share> /mnt/nas -o username=<user>,uid=$(id -u)`; CachyOS needs `cifs-utils`): the picker lists `nas` with the share as its detail, and opens it. Unplug the stick or `sudo umount /mnt/nas`, go back to the places, and it's gone.
4. **A stub launcher.** Make a Ports game that starts RetroArch and exits at once: `mkdir -p ~/ROMs/ports`, then `~/ROMs/ports/Stub.sh` holding `retroarch -L <core path> "<a Mega Drive ROM's path>" &` (the core as in L2's test: `/usr/lib/libretro/genesis_plus_gx_libretro.so` on CachyOS, `/usr/lib/x86_64-linux-gnu/libretro/genesis_plus_gx_libretro.so` on Mint). Rescan (F5) and launch it from Ports: RetroArch runs the game, and the launcher's "Running Stub" screen stays until you quit RetroArch, then the launcher comes back. Make the script not executable (`chmod -x`): it still launches (scripts run with bash). Then a game whose program isn't executable: copy any file to `~/ROMs/desktop/Broken.AppImage`, rescan, and launch it: the launcher says it couldn't start it ("Permission denied"), rather than coming straight back.
5. **Folders that differ only in case.** Make `~/ROMs/snes` and `~/ROMs/SNES`, each with a different SNES game, and add to `~/.config/OdysseyLauncher/systems.toml`:

   ```toml
   [systems.snes]
   rom_dirs = ["{rom_root}/snes", "{rom_root}/SNES"]
   ```

   Rescan (Shift+F5): the SNES card shows both games, and each launches. Take the lines out afterwards.
6. **Back in front after a game.** Nothing on Linux asks for the foreground: until now the launcher has always come back by itself. After each launch above, check it's in front with the focus (the pad and the keyboard work at once, without a click or Alt+Tab). Note which emulator and session (`echo $XDG_SESSION_TYPE`) if it ever doesn't.

### Send back

- Anything that differed, with the distribution.
- logind's answers: `busctl call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanSuspend` (and `CanReboot`, `CanPowerOff`).
- The log lines: `grep -E '^(Power|Launch)|ERROR|WARNING' ~/.local/share/godot/app_userdata/"Odyssey Launcher"/logs/godot.log`.

## Linux: Steam and Vita3K

This checks L3b (ROADMAP.md) in a VM: Steam games followed through Steam's `registry.vdf`, which nothing but a real Steam writes, and Vita games booted from where a real Vita3K installed them. Give the VM a Vulkan driver first (CachyOS: `sudo pacman -S vulkan-swrast`), as most games need one.

**Set-up (once).**
- Make a new AppImage on the PC (`dotnet build`, then `.\tools\linux\make-appimage.ps1`) and copy `artifacts/linux/OdysseyLauncher-<version>-x86_64.AppImage` and its `.sha256` across as in the AppImage test above.
- Steam from the distribution (CachyOS: `sudo pacman -S steam`; Mint: `sudo apt install steam-installer`, or Valve's own package), signed in, with one small free game installed that runs in the VM. Note its app id: its store page's URL has it (`store.steampowered.com/app/<id>/`).
- Start the launcher once (with `~/ROMs` there; if it has scanned before, rescan with F5): the game is found (`find_steam_games`, Settings > Library), its shortcut in `~/ROMs/steam/`, marked `X-OdysseyLauncher-Managed=true`. To test a shortcut Steam made instead, turn that off, delete the found one, and in Steam use the game's Manage, Add desktop shortcut, then copy it from the desktop into the Steam system's folder: `cp ~/Desktop/<game>.desktop ~/ROMs/steam/` (on Mint, `~/Desktop` may be `~/Bureau` or another name in your language). Rescan (F5).

1. **Steam open.** With Steam running, launch the game from the Steam card: Steam starts it, and the launcher's running screen stays while it runs. Play a minute, then quit the game from its own menu: within a few seconds the launcher comes back with the focus, and the game's details show one play with about the time you played.
2. **Steam closed.** Quit Steam (its menu, Exit), wait for it to go, and launch the game again: Steam opens (it may update first), then starts the game, and the launcher waits for it as in step 1. Quit the game: the launcher comes back; Steam stays open.
3. **A game that isn't installed.** In Steam, uninstall the game, launch it from the launcher, and close Steam's install dialog without installing: after two minutes the launcher says Steam didn't start the game, and that Steam says it isn't installed. Reinstall it afterwards if you like.
4. **Flathub's Steam (optional, on one VM).** With only Flathub's Steam installed (`flatpak install flathub com.valvesoftware.Steam`), rescan (F5): the found game's shortcut runs `flatpak run com.valvesoftware.Steam steam://rungameid/<id>`, and step 1 should pass with it. A shortcut Steam made runs `steam`, which only Steam's own package installs, so launching one should fail at once saying the program wasn't found; edit its `Exec=` line to the found one's and launch it again: it should be followed as in step 1.

**Vita3K's set-up.** Vita3K's AppImage from its GitHub releases (a build from 2026-10-09 or later, for `--frontend=sdl`) in `~/Applications` (`chmod +x` it). Start it once on its own, install the firmware it asks for, and quit it. Copy a small game's `.vpk` into `~/ROMs/psvita/` with its title id in its name (`Age of Zombies [PCSE00362].vpk`), and rescan (F5). Settings > Emulators shows the PlayStation Vita's Vita3K found in `~/Applications`.

5. **A Vita game, installed once.** Launch the game: the running screen stays while Vita3K installs it, then it starts full screen. Quit it (close Vita3K's window): the launcher comes back. The log's `Launch` line has the package's path as Vita3K's only game argument, and `~/.local/share/Vita3K/Vita3K/ux0/app/PCSE00362` now exists.
6. **Booted by its title id.** Launch it again: it starts within a few seconds, without installing, and the `Launch` line ends with `-r PCSE00362`.
7. **Portable Vita3K (optional).** Quit, make `~/Applications/portable` (`mkdir ~/Applications/portable`), start Vita3K on its own once (it now keeps everything in `portable/`; install the firmware again) and quit. Launch the game: it's installed again, into `~/Applications/portable/fs/ux0/app/`, and its next launch boots it with `-r` as in step 6. Delete `~/Applications/portable` afterwards.

### Send back

- Anything that differed, above all a game the launcher came back from at once, or one it kept waiting for after it had ended, with the distribution and how Steam was installed.
- While the game runs (step 1), what Steam has saved about it: `grep -iE '"(SteamPID|RunningAppID)"' ~/.steam/registry.vdf; grep -A6 '"<id>"' ~/.steam/registry.vdf` (Flathub's: `~/.var/app/com.valvesoftware.Steam/.steam/registry.vdf`), and Steam's processes: `ps -eo pid,args | grep -iE 'steamlaunch|ubuntu12_32/steam ' | grep -v grep`. Then the same once the game has ended. Don't send the whole file: it names your Steam account (`AutoLoginUser`).
- The shortcut Steam made: `cat ~/ROMs/steam/<game>.desktop`.
- For Vita3K: its version (its window's title), how long the first launch's install took, and, if a game was installed again on its second launch, `ls ~/.local/share/Vita3K/Vita3K/ux0/app ~/.config/Vita3K` and the `pref-path` line of `~/.config/Vita3K/config.yml`.
- The log lines: `grep -E '^Launch|ERROR|WARNING' ~/.local/share/godot/app_userdata/"Odyssey Launcher"/logs/godot.log`.

## Linux: videos and manuals

This checks L4 (ROADMAP.md) in both VMs: videos decoded by the FFmpeg the AppImage carries, and manuals rendered by its PDFium, on a real desktop with sound, where WSL's tests can't look or listen.

**Set-up (once).** Copy the AppImage and its `.sha256` across as in the AppImage test above. Use a library with scraped videos (ScreenScraper's), including an arcade game whose video Windows can't play: its details screen on Windows says "its H.264 is the 4:4:4 profile", and with scraped manuals, at least one a long scanned one (50 pages or more). Close other programs, so CPU figures mean something.

1. **A game's video.** On a game with a video, press X for its screen and wait on the Game tab: after 3 seconds the video plays in the screenshot's place, the picture the right shape, the sound in step with it, to the end without stalls, then again from the start. Move to another tab half-way: it stops at once.
2. **A 4:4:4 arcade video.** Do the same with the arcade game Windows can't play: it plays, with colours that match its screenshot.
3. **On a television.** In the options (X) of a game with a video, choose Model, then the 1990s television (`crt_tv_90s`). Focus the game for a second: the video fades in on the television's screen with its sound, and moving away stops it. Set its model back afterwards.
4. **The Console theme's cards.** In Settings, Appearance, choose the Console theme, and move across the systems: the cards with a video (the Game Boy's, the PSP's or the Vita's, say) play it while focused, in step with the card's movement, without sound.
5. **Its cost.** While a video plays (step 1), run `top -p "$(pgrep -f OdysseyLauncher.x86_64 | head -n 1)"` in a terminal and note the launcher's CPU percentage; in the grid, note any stutter while a card video plays.
6. **From the AppImage only.** While a video plays: `grep -E 'libav|libsw' /proc/"$(pgrep -f OdysseyLauncher.x86_64 | head -n 1)"/maps | awk '{print $6}' | sort -u`. Every line is under `/tmp/.mount_Odysse...` (the AppImage's mount), ending in `usr/lib/<library>`, never `/usr/lib`.
7. **A manual.** On a game with a manual, press X for its screen, then the Details tab: "Read the manual" opens it, and the first page shows, sharp. Turn pages both ways (right and left), zoom in (A), scroll the zoomed page (up and down), and back out. Then the long scanned manual: note how long its first page takes to show, and whether turning pages quickly keeps up.
8. **PDFium from the AppImage.** With a manual open: `grep pdfium /proc/"$(pgrep -f OdysseyLauncher.x86_64 | head -n 1)"/maps | awk '{print $6}' | sort -u` shows one line, under the AppImage's mount.

### Send back

- Anything that differed, above all a video that didn't play or a manual that didn't open: what the game's screen showed, the game and its system.
- The CPU percentages from step 5, with each VM's number of processors (`nproc`).
- The output of steps 6 and 8, and the long manual's first-page time from step 7.

## Linux: the release

This checks L5 (ROADMAP.md): the release workflow's Linux job, and a released AppImage updating itself both ways, in both VMs. "Check for updates" needs a release with an AppImage to offer, so steps 3 to 7 wait for the first release made by this workflow; until then, run steps 1 and 2.

1. **The workflow, by hand.** Actions > Release > Run workflow on `main`. The jobs Version and notes, Windows x86_64, and the Linux export, and Linux x86_64 AppImage pass, Release is skipped, and the run keeps two artifacts: the Windows zip with its `.sha256`, and the AppImage with its `.sha256` and `.zsync`. In the Linux job's log: Linux tools builds FFmpeg (about a minute and a half) the first time and not on a second run (the cache), AppImage says "Validation was successful", and Smoke run on glibc 2.34 prints `ldd (GNU libc) 2.34` and the `Launcher.Core` line. Note each job's time.
2. **The artifact's AppImage.** In each VM, unzip the Linux artifact into `~/Applications`, check it (`sha256sum -c *.sha256`), and run it: it starts as the L1 AppImage does. `./OdysseyLauncher-*.AppImage --appimage-updateinformation` prints `gh-releases-zsync|GeekRhapsody|OdysseyLauncher|latest|OdysseyLauncher-*-x86_64.AppImage.zsync`.
3. **An "old" AppImage.** On Windows, set `<Version>` in `Directory.Build.props` to `0.0.1` (and `config/version` in `godot/project.godot`), run `.\tools\linux\make-appimage.ps1`, and put the version back (`git checkout -- Directory.Build.props godot/project.godot`). Copy `artifacts/linux/OdysseyLauncher-0.0.1-x86_64.AppImage` into the VM's `~/Applications`, and make it executable.
4. **Check, Not now and Stop.** Run it, open the settings (Menu) and choose Check for updates: "Update to <latest>?" says you have 0.0.1, with the release's changes and size. B: nothing happens, and `~/Applications/.odyssey-update` doesn't exist. Check again, Update and restart, and B while it downloads: "Update stopped", and `.odyssey-update` is gone.
5. **Update.** Check again and choose Update and restart: the download counts up, the launcher closes and opens again a few seconds later. Settings, About, shows the release's version; the file is still `OdysseyLauncher-0.0.1-x86_64.AppImage` (its name is kept) with the release's SHA-256 (`sha256sum`); `.odyssey-update` is gone; your library and settings are there; and `grep -c mount_Odysse /proc/mounts` says 1 (the new version's mount only).
6. **Where it can't update.** Unpack the 0.0.1 AppImage (`./OdysseyLauncher-0.0.1-x86_64.AppImage --appimage-extract`) and run `squashfs-root/AppRun`: Check for updates offers the release but says the launcher isn't running from an AppImage. Then copy the 0.0.1 AppImage to `/opt/odyssey/` with sudo and run it as yourself: Update and restart says the folder can't be written to, and nothing changes.
7. **zsync.** Make another 0.0.1 AppImage as in step 3, and update it with AppImageUpdate (`appimageupdatetool`, from its GitHub releases) or Gear Lever (Flathub): it finds the release through the update information, downloads only what differs, and the result's SHA-256 is the release's AppImage's. Note which tool, how much it downloaded, and what it named the new file.

### Send back

- Step 1's job times, and anything that failed, with its step's log.
- Anything that differed in steps 2 and 4 to 7, with the VM, and `~/.local/share/OdysseyLauncher/logs/update.log` (or `userdata/logs/update.log` beside a portable AppImage).

## Cleaning up the media folder

This checks the media clean-up (ARCHITECTURE.md A4, "Cleaning up the media folder") on a copy of your real library, so nothing of yours is touched. Copy your user folder (settings, `library.db`, `userdata.db` and the media folder, or a few systems' media) to `artifacts\cleanup-real`, and run `godot --path godot -- --user-dir=$PWD\artifacts\cleanup-real` (point `[paths] media` in its `settings.toml` at its own media folder).

1. **One system.** Settings > Systems, a system with games you've removed, Media > Clean up unused media. It rescans, then lists the files by kind. Move them to Archived media: they're in `media\Archived media\<date and time>\<system>\<kind folder>\`, and no other system's files moved. Its games' art in the grid is unchanged.
2. **Every system.** Settings > Library > Media folder > Clean up unused media. It lists the files by system; archive them. ES-DE's own folders (`fanart`, `miximages`, `3dboxes`...) and any folder that isn't a system's are where they were.
3. **Delete.** Put a few files back from the archive into a system's `covers` (named after games you don't have), clean up again and choose Delete them: it asks first, and "Keep them" changes nothing; then delete. `logs\media-cleanup.log` lists each file.
4. **A share that's down.** With a NAS system's share disconnected (or its `rom_dirs` folder renamed), clean up every system: that system is named under "Not checked", and its media is all still there. Its own page says its ROM folders can't be reached.

### Send back

- Anything archived or deleted that was a game's you still have, with the file's name and the game's ROM name.
- How long the look took on the NAS, and the counts it showed.

## Profiles

**Passed on 2026-12-22.**

This checks profiles (ARCHITECTURE.md A5, "Profiles") with your real emulators, on a copy of your user folder so your own settings and saves are only read: copy your settings, `library.db` and `userdata.db` to `artifacts\profiles-real`, and run `godot --path godot -- --user-dir=$PWD\artifacts\profiles-real`. The emulators are your own, so back up their save folders first (each emulator's config is backed up beside it, `.odyssey-backup`, the first time the launcher changes it).

1. **The first profile.** With no profiles in your copy, the launcher opens on the setup (P4: "Profiles: the setup" below): go through it as "Player 1".
2. **Its saves.** After the setup's Finish, a scan card, then a "Copying saves into Player 1's profile" card runs; when it's done, `saves\player-1\<system>\` has a copy of each system's saves (`<system>\states\` the savestates, but RetroArch's beside its saves), and your favourites and Recently played are as they were. The originals are still where they were.
3. **A second profile.** Add "Player 2", and switch to it from the power menu (View, Profile picker): the top right says Player 2, and Favourites and Recently played are empty.
4. **Each emulator, Windows then Linux** (RetroArch, Dolphin, MAME, Mednafen, PCSX2, DuckStation, PPSSPP, Eden or a fork, Cemu, RPCS3, Vita3K, Azahar, xemu, Xenia: those you have). As Player 2: launch a game, make an in-game save and a savestate, quit. The log's `Launch saves:` names `saves\player-2\<system>`, and the files are there. Switch to Player 1: the same game has Player 1's saves, not Player 2's. Then start the emulator on its own, outside the launcher: it has its own saves and settings, as before profiles.
5. **The Switch, PS3, Wii U, 3DS, Vita and Xbox.** Player 2's first game on each takes a while to start (the firmware and installed games are copied into its folder), then runs as it does for you, with your updates and DLC but none of your saves. A second launch starts at once.
6. **A save folder that's gone.** Set the save folder to a USB stick (Settings > Library > Profiles > Save folder), unplug it, and launch a game: it doesn't start, and says the save folder isn't there.
7. **PS2 memory cards** (PCSX2). As Player 2, launch two PS2 games: in PCSX2's Memory Cards settings, slots 1 and 2 hold `Folder1.ps2` and `Folder2.ps2`, folder cards. Format and save in each game: each game's save screen shows only its own saves. Then give one game its own card (X on it, Memory card, Its own card) and launch it: slot 1 holds `<its file's name>.ps2` (a game in `Bloody Roar 4 (Europe) (En,Fr,De,Es,It).chd` has `Bloody Roar 4 (Europe) (En,Fr,De,Es,It).ps2`), which PCSX2 made, unformatted, and the game asks to format it; slot 2 is empty; the other game still has the folder cards. A multi-disc game's discs share one card, named without "(Disc n)". Quit, and PCSX2's `[MemoryCards]` in `PCSX2.ini` is your own again. Last, move an old card's saves: launch a game, convert `Mcd001.ps2` in PCSX2's Memory Cards settings (it makes `Mcd001_converted.ps2` and keeps the original), quit, then in `saves\player-2\ps2\` delete the empty `Folder1.ps2` and rename `Mcd001_converted.ps2` to `Folder1.ps2`: the next launch shows the old saves.
8. **Removing.** Remove Player 2: `saves\player-2\` is still there. Player 1, the last profile, has no Remove (P4).

### Send back

- For each emulator: whether step 4 kept the two players' saves apart, and whether it was itself again outside the launcher. If not, its config file (the one named in the log, or beside the emulator).
- How long step 5's first launches took, and anything missing in them (firmware, an update, a setting).
- Step 7: whether each game saw only its own saves on the folder cards, whether the file card was made and formatted, and whether the converted card worked as `Folder1.ps2`.
- Anything that differed, with the log's `Launch` and `Profiles` lines.

## Profiles: PC games

**Passed on 2026-12-22.**

This checks PC games' saves for profiles (ARCHITECTURE.md A5 Profiles, "PC games") with your own games, with two profiles (Player 1, then Player 2). Back up each game's save folder first (PCGamingWiki's page for the game names it).

1. **The list.** Settings > Library > Profiles: "PC games' save locations" says it isn't downloaded. Press A: a job card downloads it (more than 10 MB) and indexes it; the row then counts its games.
2. **A Steam game without Steam Cloud, a GOG or other `.lnk` game saving in Documents or AppData, and one saving in its own folder** (about 5 minutes each). X on the game, Saves: it names Ludusavi's entry and the folders. As Player 1, play and save; switch to Player 2: the game starts fresh (no save); save; switch back: Player 1's save is there, and the log's `Launch saves:` names the profile's copy.
3. **A Steam game with Steam Cloud.** Its Saves page says it's shared because of Steam Cloud. Turn Steam Cloud off for it in Steam (Properties, General), say so on its Saves page, and repeat step 2.
4. **A game Ludusavi doesn't have** (a small indie game, or rename a shortcut to nonsense): its Saves page says it's shared. Add its save folder, and repeat step 2.
5. **Outside the launcher.** As Player 1, start a swapped game from Steam or its shortcut directly and save. Then launch it from the launcher as Player 2: Player 1's new save is in `saves\player-1\...`, and Player 2's game is their own.
6. **Closing the launcher during a game** (Task Manager, End task on the launcher while the game runs): start the launcher again and launch the game as the other player; both players' saves are where they should be.
7. **Found while you played** (about 10 minutes). With two or three games Ludusavi's list doesn't have (GemCraft: Legacy Collection, say): as Player 2, play one and save, then quit. The log says `Launch saves: found for ..., offered on its Saves page` (or that nothing was found). Its Saves page lists the folder under "Found while you played", saying Player 2 played. Use it; switch to Player 1 and launch: they start fresh, and Player 2's save is in `saves\player-2\...`. Send back any folder offered that isn't the game's save folder, and any game whose folder wasn't found.
8. **A game run through a Steam emulator** (Goldberg or gbe_fork: a `steam_settings` folder in the game's folder; Dave the Diver, about 5 minutes). Its Saves page lists `...\GSE Saves\<app id>\remote` (or `Goldberg SteamEmu Saves`) beside its other folders. As Player 1, play and save, then quit; as Player 2, launch: the game starts fresh (it didn't take Player 1's saves back from the emulator's folder), and `saves\player-1\...` has a `remote` folder. Back as Player 1, the save is theirs.

### Send back

- For each game: whether the players' saves were kept apart, its Saves page's text, and the `Launch` lines of the log.
- A game Ludusavi matched wrongly (its title and the entry it chose), or one whose save folder it didn't find.

## Profiles: the picker and playing as someone else

**Passed on 2026-12-22.**

This checks the profile picker, avatars and a game played as another profile (ARCHITECTURE.md A5 Profiles, "The picker", "Avatars" and "A game played as another profile"; ROADMAP.md P1), with a real pad and your real emulators, on the copy of your user folder from "Profiles" above, with Player 1 and Player 2 (about 25 minutes).

1. **The picker with a pad** (about 5 minutes). View, Profile picker: "Select a user." with each profile's avatar and name, the current one outlined. Move with the D-pad and the left stick, A chooses (the top right shows the new profile's avatar and name, with a light rim round the avatar), B closes it without a change. X on a profile opens its edit screen (play as them, avatar, rename, remove); rename one there, and the picker shows the new name. With the mouse: a tile is outlined as the pointer passes over it, and a click chooses it.
2. **Adding from the picker.** The + tile: type a name on the on-screen keyboard; the avatar chooser opens with an avatar nobody has focused; choose another. Back in the picker, the new profile's tile is there.
3. **An avatar of your own.** Settings > Library > Profiles, a player, Change their avatar, Choose an image…: pick a wide photo. Its middle square is the avatar in the picker, on the Profiles page and at the top right, and `avatars\<player's id>-<8 letters and digits>.png` is in the user folder. Choose another image: the first file is gone. Move or delete the photo you chose: the avatar stays.
4. **Playing as someone else** (about 15 minutes). On the system pages of a RetroArch system, the PS2 (PCSX2) and Windows (a PC game whose saves swap, from "Profiles: PC games"), turn on "Always show the profile picker before starting a game". As Player 1, A on a game: the picker asks "Who's playing <title>?", on Player 1, with no + tile. B: nothing starts. A again, choose Player 2, play, make an in-game save, quit. The top right still says Player 1, Player 1's Recently played is as it was, and Player 2's (switch to check) has the game; the log's `Launch:` line says `as Player 2`, and the saves are in `saves\player-2\<system>\`. Launch the same game as Player 1: Player 1's saves, not Player 2's.

### Send back

- How the picker felt with the pad (moving, the outline, scrolling with many profiles), and anything the mouse got wrong.
- Step 3: the image you used, if its square or colours looked wrong.
- Step 4: for each emulator, whether the game was Player 2's and the launcher was back on Player 1, with the log's `Launch` lines if not.

## Profiles: Admins, Users and the PIN

**Passed on 2026-12-22.**

This checks roles, the PIN and the start-up picker (ARCHITECTURE.md A5 Profiles, "Roles", "The PIN" and "The start-up picker"; ROADMAP.md P2, and P4's optional PINs) with a real pad, on a copy of your user folder that has an Admin with a PIN, from P2 (about 30 minutes).

1. **The upgrade from P2** (about 3 minutes). With the Admin the last profile used, and `start_picker = "admin"` (or none) in settings.toml, start the launcher on the copy: it opens on "Select a user." with no + tile; B and Menu do nothing, View opens the power menu without its Profile picker row. The Admin's tile asks its PIN, as before. Settings > Library > Profiles > Profile picker at start-up says "Only after a player with a PIN".
2. **Entering the PIN with a pad.** Quit and start again: the start-up picker; the Admin's tile asks its PIN. Type a wrong one: "That's not the PIN." Four more wrong ones: it's locked for 30 seconds. Then the right one: the launcher opens. On the pad: X and B delete a digit, B with none typed goes back to the tiles, Menu is OK. With the keyboard: digits, Backspace and Enter.
3. **Every screen as a User** (about 10 minutes). Switch to a User from the power menu's picker (no PIN). On the systems screen: no Options hint, and X does nothing; on a game, X ("Game") opens its screen with only Game, Details and RetroAchievements; F5, Shift+F5 and T do nothing; Menu in a system's games opens Settings, which has only Profiles and About (no Check for updates). Profiles: your own row changes your avatar and renames you; others' rows do nothing; Add a profile adds a User (no Admin or User question). The picker: X (and its hint) only on your own tile. X on a game with no art: "No cover" and "No screenshot". A RomM game still downloads and plays.
4. **Back to the Admin.** The picker: the Admin's tile asks its PIN; B on the PIN goes back to the tiles. On a system with "Always show the profile picker before starting a game", as the User, choose the Admin to play one game: its PIN is asked.
5. **Roles and removing.** As the Admin, add an Admin (no PIN asked: P4), make a User an Admin and back (a PIN they have stays), "Set a new PIN" for the other Admin, then "Remove their PIN". Try to remove yourself while you're the only Admin: there's no Remove. Remove the other Admin: its `pin` line is gone from secrets.toml.
6. **When the picker shows at start-up** (about 3 minutes). As the Admin, Settings > Library > Profiles > Profile picker at start-up: Never (left and right step through it too). Quit and start again: the Admin's launcher opens, no PIN. Set Always, switch to a User and restart: the picker, the User's tile asks nothing; choose the User. Its Profiles page has no Start-up section. Switch back to the Admin (its PIN), set Only after a player with a PIN, switch to the User and restart: it opens straight away.
7. **A PIN for anyone** (P4, about 5 minutes). As the User, its edit screen: Set a PIN (typed twice). Switch to the Admin and back: the User's tile asks its PIN, and so does the start-up picker after the User. Change your PIN, then Remove your PIN: switching to the User asks nothing. As the Admin, Remove your PIN: switching to you from the User asks nothing. Set it again.

### Send back

- How the number pad felt with your pad, and anything the keyboard or mouse got wrong on it.
- Step 3: any action you found as a User that changes something everyone shares.
- The log's `Profiles:` lines, if anything was off.

## Profiles: the setup

**Passed on 2026-12-22.**

This checks the setup (ARCHITECTURE.md A5 Profiles, "The setup"; ROADMAP.md P4) with a real pad and your RomM server (about 40 minutes). Each part starts from its own user folder, so your own isn't changed.

1. **A new install** (about 10 minutes). An empty folder: `godot --path godot -- --user-dir=$PWD\artifacts\setup-real`. "Welcome to Odyssey Launcher", step 1 of 4. Change the ROMs folder to yours: the row lists the systems it has folders for. Next; on step 2, point the emulators folder at yours: "Found" lists your emulators. Next; step 3 opens on the on-screen keyboard, "Who's playing?": type your name. "Select picture" shows the person; choose another, and the row shows it. Set a PIN (typed twice), then Next: the setup goes on to step 4, and the top right shows you with your picture. (On another run, leave the picture alone: you get the person.) Finish: a scan card, then "Copying saves into <name>'s profile"; your games show. Quit and start again: the start-up picker asks your PIN (no setup).
2. **Back, View and Menu** (about 3 minutes). On a new empty folder: B on step 1 does nothing; on later steps it goes back a step, with what you chose kept. Menu does nothing. View opens the power menu without its Profile picker row; quit from it on step 2, and start again: the setup opens on step 1, your ROMs folder kept.
3. **The upgrade** (about 15 minutes). A copy of your user folder from before P4 with no profiles (settings.toml with no `[profiles]`), as in "Profiles" above, with RetroArch saves in RetroArch's folder. The setup opens, step 1 showing your ROMs folder and its systems: Next through steps 1 and 2 without changing anything; make your profile; Finish. A scan card shows only if some system was never scanned; then the copy card. Launch a RetroArch game: its save loads, from `saves\<your id>\<system>\`. Favourites and Recently played are yours.
4. **RomM, one sign-in** (about 10 minutes). On a new empty folder, go to step 4: type your server's address. Connection says "Not signed in". Sign in, with a RomM user who is an Editor or an Admin: "Signed in as <user>." In RomM's Client API Tokens for that user: "Odyssey Launcher on <computer>" and "Odyssey Launcher: <name> on <computer>". Finish: the server's games show, and a game's details show its saves' status with RomM. Again on another new folder with a Viewer RomM user: signed in, the status says the account can only read; "Save to RomM" on a game is refused by RomM. A wrong password says so, and makes no token. Last, the upgrade's copy from part 3 with your server already set: step 4 says Online and offers "Link <name>'s saves" (the RomM account page).

### Send back

- Part 1: how the steps felt with the pad, and any text that read oddly.
- Part 3: whether every system's saves were copied (the card's count), and the log's `Profiles:` and `Setup:` lines.
- Part 4: whether a Viewer's tokens were made, and what RomM's token list showed; anything RomM refused, with the log's `RomM:` lines.

## Profiles: saves not managed

This checks a profile whose saves the launcher leaves alone (ARCHITECTURE.md A5 Profiles, "Saves not managed"; ROADMAP.md P5), with your real emulators and RomM server, on a copy of your user folder (about 35 minutes). Your emulators' own save folders are used for real: copy them aside first.

1. **The setup** (about 5 minutes). On an empty folder (`godot --path godot -- --user-dir=$PWD\artifacts\unmanaged-setup`), turn off "Manage my saves" on step 3 and finish. No "Copying saves" card shows, and the folder has no `saves`.
2. **Turning it off** (about 15 minutes). On the copy of your user folder: Settings > Library > Profiles, your profile, Don't manage saves. Play a RetroArch game, a PS2 game (PCSX2) and one on Eden, Cemu, RPCS3 or Vita3K: each shows the saves the emulator has when you start it on its own, and a save made in the game is there in the emulator afterwards. The log says `Launch saves: shared between profiles. <you>'s saves aren't managed.` X on an emulator's game has no Saves tab.
3. **RomM** (about 3 minutes). Play a game that's on your RomM server and save in it: nothing goes up. Settings > Library > RomM server, Sync all saves: with nobody's saves managed, it says so; with another profile's managed, only theirs sync.
4. **A PC game with a managed player** (about 7 minutes). A second profile, its saves managed. Play a PC game whose save folder is known as the second, save, and quit; then as yourself: it shows your saves, not theirs. Save, quit, and play as the second again: theirs are as they left them. Then yours again.
5. **Turning it on again** (about 5 minutes). Manage saves, "Copy in the emulators' saves": the card counts them, and a RetroArch game you hadn't played in the profile has its save. One you had keeps the profile's.

### Send back

- Step 2: any emulator that showed the wrong saves, with the log's `Launch` lines.
- Step 4: anything that ended up in the other player's saves.
- Whether the setup's text made clear what the launcher does with saves.

## Firmware

This checks the firmware list, the prompt before a launch and downloads from your RomM server (ARCHITECTURE.md A5, "Firmware"; ROADMAP.md F1), with your real emulators and server (about 20 minutes). Copy any BIOS you'd rather keep aside first: the launcher never replaces a file unasked, but step 4 replaces one when you say so.

1. **The overview** (about 3 minutes). Settings > Library > Firmware: only the systems whose emulator needs firmware are listed, each with what's missing; on the owner's copy of the config on 2026-12-13, the Saturn (Beetle Saturn) had 2 required files missing. Open the Saturn: each file, here or missing, the folder RetroArch reads (its `system_directory`).
2. **A launch with a required file missing** (about 5 minutes). Move `sega_101.bin` and `mpr-17933.bin` out of RetroArch's system folder, if they're there. A on a Saturn game: before anything starts, "RetroArch: Beetle Saturn needs its firmware", with Download it from your RomM server first (your server has both). Choose it: the game starts once they're in; the files are in the system folder, byte for byte the server's. Try Back and Cancel on another launch: nothing starts. With the server off (or its address wrong), only Play anyway and Cancel.
3. **PCSX2's BIOS** (about 5 minutes). With PCSX2's BIOS folder empty (move its files aside), A on a PS2 game: the prompt; download it, and the game starts. On Settings > Systems > PlayStation 2 > Firmware, with the folder empty again: A offers your server's PS2 BIOSes (scph39001.bin first, RomM verified it). The PS2 rule counts any file of 4 to 8 MB in the folder: say if PCSX2 lists a BIOS of another size, or the launcher misses one PCSX2 sees.
4. **Another version** (about 3 minutes). Put a different file in place of `gba_bios.bin` (any 16 KB file): the GBA's page says Another version, a launch isn't stopped by it, and A asks before replacing it with the server's; the old one is kept as `gba_bios.bin.odyssey-backup`.
5. **As a User** (P2): the prompt's download is there; Settings has no Firmware page.

### Send back

- Step 1: any system listed that needs nothing, or missing that needs something.
- Steps 2 and 3: the log's `Launch: firmware checked in … ms` lines, and whether the emulators started with the downloaded files.
- Step 3: what PCSX2 lists in its BIOS settings, beside what the launcher said.

## RomM: connecting and browsing

This checks the RomM server's games in the launcher (ARCHITECTURE.md A5 RomM, "The app") with your own RomM 5 server, from a copy of your user folder (`--user-dir`), about 30 minutes. Downloading is the next section.

1. **The address.** Settings > Library > RomM server: it says Off. Address: type your server's (`http://<server>:<port>`). The Connection row says "Not signed in" (or "Not trusted": step 3).
2. **Pairing.** In RomM, Client API Tokens: make a token if you have none, and choose Pair on it. In the launcher, "Pair with a code", type the code it shows (8 letters and digits, such as 3F8N-5FKA, within its minute; with or without the dash). Pairing gives that token a new secret, so anything else using its old one stops working. The Token row shows dots, the Connection row "Online", RomM's version and its games, and a "Syncing with your RomM server" card runs. `secrets.toml` has `[romm] token`; no other file has the token, nor has the log. Note what RomM's menus are called, if this step's words don't match them.
3. **A self-signed certificate** (only with https and your own certificate). Connection says "Not trusted"; A shows its SHA-256 and asks. Compare it with your server's, then Trust it: it goes online, and `settings.toml` has `certificate`. Changing the address to another https server you don't trust asks again. If a reverse proxy sends your server's http:// address to https:// (Caddy does), type the http:// one: Connection says "Moved" with the https address (not "Refused"), and A, Use it, saves that address and goes online.
4. **The games.** Close the settings once the sync's card says Done: systems only on the server have cards, and a system you have locally counts the server's games too. Open one: its server games are among yours, with no game twice (a cartridge you have, a multi-disc `.m3u` game, a `.cue`/`.bin` folder, a PS3 folder game). On a server game, once the focus rests, the overlay says "<system> · On RomM · <size>". X shows its screen: its Details tab says Size "on your RomM server, not downloaded", and there's no Delete tab. A asks to download it (next section).
5. **Platforms.** Settings > Library > RomM server > Platforms: every platform with its system, and those not shown in yellow (GP32 and Browser on yours). Give one a system: its games show there at once. Set it back to Automatic.
6. **One system without RomM's games.** In a system that has server games, open its settings (Menu), Games view, Show RomM games: No. Close them: only your own games show in it, and its server games are gone from All games too; another system still shows its server games. Set it back to Yes: they're back.
7. **Show RomM games.** Set it to No: only your own games show (systems only on the server go). Back to Yes: they're back, the focus where it was.
8. **A quiet start.** Quit and start the launcher again with nothing changed on the server: no sync card appears (the log still has `RomM: synced`). Add a game in RomM and scan it there, then start again: the card appears and says "Done: 1 new…" for a few seconds. Sync now in the settings shows its card, and "Done: no changes", as before.
9. **Offline at start.** Quit, unplug the network (or turn the server off), and start the launcher: only your own games show, and none appear and then go. RomM server says Offline. Plug it back in: within a few seconds the server's games appear without a restart (the network change checks again).
10. **Offline while browsing.** In a system with server games, focus one and unplug the network: the server's games go, and the focus stays at the same place in the list.
11. **Sync now.** Add a game on the server (or remove one) and scan it in RomM, then Sync now: the card says what changed, and the game appears (or goes).
12. **A sync behind a scan.** Press Shift+F5 (Rescan the library and media), then at once Settings > Library > RomM server > Sync now. Once its bar is full, the sync's card says "Waiting for the scan to finish…" until the scan's card says Done, then "Updating your library…", then Done. The log's `RomM: synced` line ends with how long it took on the server, waiting for another library job (about as long as the scan had left), and updating the library.
13. **Disconnect.** Disconnect, Yes: the server's games go, `settings.toml` has no `url` or `certificate`, `secrets.toml` no token, and `romm\catalogue.db` is gone from the user folder. Delete the token in RomM afterwards.

### Send back

- Any game shown twice, or not shown though RomM has it for a system the launcher has, with its RomM platform and file name.
- Anything that needed a restart, any focus jump, a sync card left full for long with no note, and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^RomM'`.

## RomM: downloading and playing

This checks downloading a game from your RomM server and playing it (ARCHITECTURE.md A5 RomM, "Downloading"), with a real emulator, from the same copy of your user folder, connected as above, about 40 minutes. Note each game's ROM folder first: it's where the download goes.

1. **A cartridge game.** In a system whose emulator you have, A on a small game only on the server: "Download <title>?" says its size, the folder, the free space there, and "It starts once it's here". Download and play: the download screen (the bar, what has arrived, the speed, the time left) shows briefly, then the game starts in the emulator. Quit it: the overlay no longer says "On RomM", Y's details show its size on this computer, and X's options have "Delete this game" again. The file is in the folder, with nothing beside it.
2. **A favourite and art kept.** Before downloading another server game, make it a favourite (L3); if it has art, note it. Download and play it: it's still a favourite, in Favourites too, with the same art, and Recently played has it once you've played.
3. **A multi-disc game** (a folder with an `.m3u`, or a `.cue`/`.bin`): its files all arrive in a folder of their own, and it launches as a scan would show it (the `.m3u` where the system takes one).
4. **A large game, stopped and resumed.** A on a large game (a PS2 or Dreamcast ISO, say), Download and play, then B halfway: "Stop the download?" says what's kept; Stop goes back to the grid, and the game is still on the server. A on it again: the question says how much came before, and the download carries on from there rather than from the start. Let it finish: it launches.
5. **Quit halfway.** Start a large download, then quit the launcher (View, Quit) or close its window. Start it again: A on the game carries on from where it stopped.
6. **Refused up front.** Give a system a ROM folder you can't write to (a read-only share), then A on one of its server games: it says the launcher can't save files there, and nothing is downloaded. With a file of the game's name already in the folder (a different file), it says it never replaces a file.
7. **Offline.** Unplug the network, then A on a server game you were shown before: it says the server can't be reached (or the game has gone with the server's games, which is also right).
8. **Delete it, and it's back.** X on a downloaded game, Delete this game: after the next sync (Sync now), it's a server game again.

### Send back

- Any game that didn't launch after its download, or launched the wrong file, with its system, RomM platform and file names.
- Any "didn't arrive whole" message (with the game), and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^RomM'`.
- Any `.odyssey-part` or `.odyssey-etag` file left beside a game that finished.

## RomM: art and scraping

This checks RomM as a scraping provider (ARCHITECTURE.md A5 RomM, "Scraping") with your own server, from the same copy of your user folder, connected as above, about 30 minutes. In RomM, have `scan.media` collect `box2d` (the front covers: the launcher never uses RomM's cover art, which may be a 3D box or a mix image) and what else you want (`box2d_back`, `box2d_side`, `logo`, `fanart`) and run an "Update Metadata" scan first.

1. **Art as it's shown** (ARCHITECTURE.md A5 RomM, "Art on demand"). Sync now (Settings > Library > RomM server): no art card follows it. Open a system with server games: the covers around the focus arrive within a second or two of the focus resting, of the kinds Scraping > Media names, and where you stop after scrolling fast. They're RomM's box fronts (with RomM's Cover priority set to a 3D box or a mix image for a platform, still the flat front; a game RomM has no box front for has no cover), and X on a server game shows RomM's description, date and genre, and its other art (screenshots, a video) within 3 s, or the next time its screen is opened. The art is in `DataDir/romm/art`, not the media folder. Nothing is asked of ScreenScraper, IGDB or the others: their requests for the day don't change (ScreenScraper's account page).
2. **A download.** Download a server game: its art and metadata go into the media folder (`media/<system>/`), and its files leave `DataDir/romm/art`. Disconnect (Settings > Library > RomM server) deletes `DataDir/romm/art`.
3. **One session's art.** Browse some server games, quit, and start again: `DataDir/romm/art` and `DataDir/romm/art-old` are gone (or `art-old` goes within seconds), start-up is as quick as before, and the covers download again as they're shown. End the launcher from Task Manager (or the Deck's Steam menu) and start again: the same.
3. **Backs, spines, logos and heroes,** where RomM has them: with Media to scrape including them, they're on the server's games too (a back cover on a case's back, a logo in the details).
4. **A remote game by hand.** X on a server game, scrape it: it uses the configured providers (ScreenScraper first), fetched by RomM's id rather than searched (`--save-responses` shows `gameid=` in ScreenScraper's request). The match panel lists RomM's games with their covers too; choosing another game's art works as for a local one.
5. **RomM for your own games.** Settings > Scraping > Fallbacks: turn RomM on. Scrape a local game that's also on the server (the same file name): RomM fills what the others lacked; its options say "Found by … and RomM".
6. **A system's scrape.** X on a system with server games, scrape it: the count includes them while the server is online; offline, it counts only yours.

### Send back

- Any server game without a cover though RomM has its box front, or with something other than its box front as its cover, with its platform and file name.
- Anything asked of another provider while RomM's art arrives (the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Scrape'`).

## RomM: saving to the server

This checks "Save to RomM" (ARCHITECTURE.md A5 RomM, "Saving to RomM") with your own server and a RomM token with the `roms.write` scope, from a copy of your user folder, about 20 minutes. It changes games on your server: use a game you don't mind editing, or delete the ones it adds afterwards.

1. **A read-only token.** With your current token, X on a game, Save to RomM: it says the token can only read. The server's games still show.
2. **A game the server has.** With a `roms.write` token, X on a server game (or a local one RomM has at the same file name). The Save to RomM row says "Onto '<name>' · its details, cover and manual". Edit its title and description, and choose your own cover for it, then Save to RomM: the status lists what was saved; RomM's page for it shows the title, description, genres, developer, publisher and release date, and that cover (and the manual, if it has one).
3. **Its cover in RomM.** RomM keeps that cover as its cover art, not its box front, so another launcher syncing with the server still gets RomM's box front.
4. **A Windows game.** X on a Windows (or Steam) game: the row says "Adds it to RomM's Windows platform, with no file" (or why not, if no platform on your server takes Windows: give it one in Platforms). Save to RomM: RomM's Windows platform has it, with its metadata, and the launcher doesn't show it twice after the sync. Save again: it changes that game, and no second one appears in RomM.
5. **Offline.** Turn the server off: the RomM section is gone from the options.

### Send back

- Any field or image RomM didn't take, with RomM's version.
- Any game added twice in RomM, and the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^RomM'`.

## RomM save sync

This checks R2 (ARCHITECTURE.md A5 RomM, "Save sync"; ROADMAP.md R2) on your RomM server, with two user folders standing for two computers (about 45 minutes). Use your real emulators, and games that are on RomM: a SNES (or any RetroArch) game, a PS1 game with DuckStation's cards of each game's own, or a PS2 game with a card of its own (X, Memory card, Its own), and a PSP game in PPSSPP. Your server has no real saves yet, so nothing can be lost; the launcher keeps a copy of every save it replaces anyway.

1. **Two computers** (about 10 minutes). Make two portable user folders, A and B, each a copy of your config folder (settings.toml, systems.toml, emulators.toml) with the same `[romm] url`, and the same profile in both (say Ana; an Admin). Start the export with `--user-dir=<A>`, let it sync with the server, and quit; the same with B. In RomM, make a RomM user for Ana (or use yours) if you like.
2. **Link Ana** (about 5 minutes). In A: Settings > Library > Profiles > Ana > RomM account > Sign in with a username and password: type the RomM username, then the password (hidden). "Linked to <user>" shows; `secrets.toml` in A has `[profiles.ana] romm_token`, and no password. In B: the same, but Pair with a code: in RomM, signed in as that user, make a client API token with `me.read`, `assets.read`, `assets.write`, `devices.read`, `devices.write`, `roms.user.read` and `roms.user.write`, choose Pair, and type the code. Try linking Ben to the same RomM user in B: it's refused ("already Ana's"). The settings' RomM page shows Sync saves: Yes.
3. **A RetroArch save** (about 5 minutes). In A, play the SNES game, save in it, and quit. The log has `Saves: … sent to RomM`; in RomM, the game's saves list `<game> [<time>].srm` in slot autosave, emulator retroarch. In B, open the game's details (Y): Saves says it's newer on RomM; A on it: the log has `brought from RomM` before the emulator starts, and the game carries on from A's save. Save again in B and quit; in A, launch it: B's progress is there.
4. **A per-game card** (about 5 minutes). The same with the PS1 game in DuckStation (or the PS2 game in PCSX2 with its own card). DuckStation names a card after the game's title in its database: the first session learns it (after it, the log's push sends `<title>_1.mcd`).
5. **A PSP save** (about 5 minutes). The same with the PSP game: in RomM, the save is `<id>.zip` (emulator ppsspp); in B, its `PSP/SAVEDATA/<id>…` folders appear before the game starts.
6. **A conflict** (about 5 minutes). Save the SNES game in A and quit, with B closed. In B, unplug the network (or stop the server), play and save, quit, then plug it back and quit B. Now change it in A again (play, save, quit), so both changed. Start B with the server back: once its pass has run, A on the game asks "Which save?". Choose Keep the server's save: A's is played, and B's own is under the game's options, Saves, as This computer's save. Put it back (A on it): the next launch's push sends it. Try Don't play now on another conflict: nothing starts.
7. **Played offline, synced once the server is back** (about 5 minutes). Stop the server (or unplug the network). In A, play the SNES game, save, quit: the launch isn't held up (the log has no wait over 2 s; the first launch may wait up to 2 s if the server went away since the last check), and the game's details say Changed here. Start the server again: within a minute (the network change, or the next start), a pass sends the save (`Saves: a pass sent 1`), and B gets it before its next launch.
8. **Play time** (about 2 minutes). In B, the game's details show Played elsewhere: A's sessions' time. In RomM, the game's play sessions list both computers.
9. **RomM's web player** (about 5 minutes). Use a game whose RetroArch core RomM's web player also runs (a GBA game in mGBA, a SNES game in Snes9x). In A, play it, save and quit. In RomM, play it in the browser: A's save is there. Save there, and wait for "Save synced" (or quit the player). In A, launch it: the log has `brought from RomM` before RetroArch starts, and the game carries on from the browser's save; this computer's is under the game's options, Saves. Then, without the browser: play it in A again, save and quit, and launch it in A once more: your latest progress is there (nothing is brought from RomM), and in RomM the slot's latest version is A's.
10. **Off** (about 3 minutes). Settings > Systems > SNES > Sync saves with RomM: No; the details say so, and a launch sends nothing. Settings > Library > RomM server > Sync saves: No; nothing syncs anywhere. Turn both back on. Unlink Ana in A (RomM account > Unlink): in RomM, its token is gone from Client API Tokens; the saves stay on both sides.

### Send back

- Step 2: whether signing in with a username and password worked (RomM 5.5.2's source says it should), and the log's `RomM:` lines if not.
- Steps 3 to 5: anything not carried over, with the log lines: `Select-String -Path "$env:APPDATA\Godot\app_userdata\Odyssey Launcher\logs\godot.log" -Pattern '^Saves|^Launch saves'` (in a portable folder, its `logs\godot.log`).
- Step 6: the conflict's answer, and whether the kept copy was the right one.
- Step 7: the log's `ms to prepare` with the server stopped, and how long until the pass sent the save.
- Step 9: whether the browser's save came back, with the log's `Saves:` lines; and the game's core here and in the browser (RomM's game page, Save data, shows the save's emulator).

## RomM save sync: PC games

This checks R3 (ARCHITECTURE.md A5 RomM, "Save sync", "PC games"; ROADMAP.md R3) on your RomM server, on Windows (about an hour). Use two computers, or two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), with Ben, a second profile, in A. Two user folders on one computer share each game's own save folder, so before switching from one to the other, move the game's save folder aside (rename it, for example `SteamSData-A`), as if the other were another computer; delete those copies at the end. The launcher keeps a copy of every save it replaces, and nothing on your server is a PC game's yet.

1. **Before anything syncs** (about 5 minutes). In A, X on Dave the Diver (Windows), Saves: its save locations, then With RomM: "Not synced · It isn't on your RomM server yet: it's added there the first time it has saves to send". The same for Dungeon Warfare 3.
2. **Carried on on the other computer** (about 10 minutes). In A, play Dave the Diver as Ana, save, quit. The log has `RomM: Dave the Diver is ROM <n> for its saves, which it added`, then `Saves: … sent`. In RomM, the Windows platform has Dave the Diver with no file, and its saves list `Dave the Diver [<time>].zip`, emulator pc, slot autosave; the game's Saves page says Up to date. In B (the save folder moved aside first, on one computer), its details (Y) say Saves: Newer on RomM; A on it: the log has `brought from RomM` before the game starts, and it carries on from A's save. Save again, quit; in A (B's folder moved aside), launch it: B's progress is there.
3. **One entry** (about 2 minutes). In RomM, the Windows platform has one Dave the Diver: B's log has `is ROM <n> for its saves` without `which it added`.
4. **A conflict** (about 5 minutes). As [RomM save sync](#romm-save-sync)'s step 6, with Dave the Diver: change it in both, then launch it: "Which save?". Keep the server's: its progress is played, and the game's Saves page lists This computer's save under Kept copies. Put it back (A on it, Put it back): the next launch has that save, and its push sends it. Try Don't play now on another conflict: nothing starts, and the game's save folder is as it was.
5. **Played outside the launcher** (about 5 minutes). In A, start Dungeon Warfare 3 from its own shortcut, not the launcher; save and quit. Launch it from the launcher: it carries on from that save, and the push after it sends it. In B, it comes down before the game.
6. **Another profile owning the game's folders** (about 5 minutes). In A, play Dave the Diver as Ben (Settings > Systems > Windows, Always show the profile picker, or switch profile), save, quit. Launch it as Ana: Ana's progress, not Ben's (and B's, if it changed there). As Ben again: Ben's progress. Ben has no RomM account, so his saves stay in A.
7. **A Steam game left to Steam** (about 2 minutes). Launch a Steam system game as Ana: no `Saves: … sent` line, and its Saves page says "Not synced · Steam keeps its games' saves".
8. **A location found, used, then synced** (about 5 minutes). A Windows game whose save location isn't known (its Saves page says its saves are shared): play it, save, quit. Its Saves page offers the folder under Found while you played: Use it. With RomM now says it's added the first time it has saves to send. Play it again, save, quit: its saves go up (`which it added`, then `sent`).
9. **A renamed shortcut** (about 5 minutes). In A, rename Dave the Diver's shortcut in the ROM folder, keeping the game's name in it (for example `Dave the Diver (Steam).lnk`), and rescan (Shift+F5). Launch it: its saves come and go as before, and RomM still has one Dave the Diver.
10. **A program on Desktop Apps** (about 2 minutes). X on a Desktop Apps shortcut, Saves: With RomM says your RomM server has no platform for Desktop Apps, so its saves stay on this computer (unless your server has one).
11. **A PSP folder save, as before** (about 5 minutes). [RomM save sync](#romm-save-sync)'s step 5: the PSP game's saves still go up and come down as `<id>.zip`.

### Send back

- Steps 2 and 3: anything not carried over, and whether a second entry appeared on RomM, with the log's lines: `Select-String -Path "<user folder>\logs\godot.log" -Pattern '^Saves|^Launch saves|^RomM'`.
- Step 4: the conflict's answer, and whether the kept copy put back was the right one.
- Step 5: whether the save made outside the launcher went up.
- Step 9: whether the renamed shortcut kept its entry (a second Dave the Diver on RomM, or `which it added` again in the log, means it didn't).
- The log's `ms to prepare` for a PC game, with the server up and stopped.

## RomM save sync: savestates

**Passed on 2026-12-22.**

This checks R4 (ARCHITECTURE.md A5 RomM, "Save sync", "RetroArch's savestates"; ROADMAP.md R4) on your RomM server (about 20 minutes). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), and a RetroArch game on RomM whose core RomM's web player also runs (a SNES game in Snes9x, a GBA game in mGBA).

1. **A state carried over** (about 5 minutes). In A, play the game, save a state in slot 0 (F2) and in slot 3 (F7 to change slot, then F2), and quit. The log has `….state of <game> sent to RomM` and `….state3`; in RomM, the game's Save data shows both under the core. In B, launch it: the log has `brought from RomM` before RetroArch starts, and both slots load (F4).
2. **The Saves page** (about 5 minutes). In A, X on the game, Saves: under Savestates, Slot 0 and Slot 3, each "The same here and on RomM", synced just now. Save slot 0 again in A without syncing (stop the server first), and the page says Slot 0 is changed here. Its kept copies, "<game>.state (savestate, Slot 0)", list This computer's state; Put back one, and the next launch's push sends it.
3. **RomM's web player** (about 5 minutes). In RomM, play the game in the browser and save a state there; in A, launch it: the browser's state comes down into slot 0 before the game, and loads.
4. **A conflict** (about 5 minutes). Change slot 0 in A and, with the server stopped, in B; start the server and launch it in B: "Which save?" names the state. Keep this computer's: B's goes up, and the server's is kept under the page's kept copies.

### Send back

- Anything not carried over, with the log's lines: `Select-String -Path "<user folder>\logs\godot.log" -Pattern '^Saves|^Launch saves'`.
- A capture of the Saves page from step 2.

## RomM save sync: PSP

This checks R5 (ARCHITECTURE.md A5 RomM, "Save sync", the `ppsspp` line and "Standalone PPSSPP's savestates"; ROADMAP.md R5) on your RomM server, on Windows (about 35 minutes), and R9's PPSSPP 2.0 on Windows and Linux (about 20 minutes more, steps 8 and 9). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), a PSP game that's on RomM, and both RetroArch's PPSSPP core (PSP's default, RetroArch: PPSSPP) and standalone PPSSPP. The launcher keeps a copy of every save it replaces.

1. **The core's in-game save goes up** (about 5 minutes). In A, play the PSP game with RetroArch: PPSSPP as Ana, save in the game (not a savestate), quit. The log has `Saves: … sent to RomM`; in RomM, the game's saves list `<id> [<time>].zip`, emulator ppsspp, slot autosave. Its folders are in A's `saves/ana/psp/SAVEDATA/<id>…`.
2. **Carried on in standalone PPSSPP** (about 5 minutes). In B, set the game's emulator to PPSSPP (X, Emulator). Launch it: the log has `brought from RomM` before PPSSPP starts, and the game loads A's save. Save again and quit.
3. **And back in the core** (about 5 minutes). In A, launch it with RetroArch: PPSSPP: B's progress is there.
4. **The core's states as before** (about 5 minutes). In A, make a savestate in RetroArch (F2) and quit. In RomM, the game's Save data shows it under the `ppsspp` core. In B, with the game on RetroArch: PPSSPP too, launch it and load the state (F4).
5. **A standalone PPSSPP state** (about 5 minutes; **passed on 2026-12-22**). In B (the game on PPSSPP), save a state in slot 2 (the pause menu's Save State, slot 2) and quit. The log has `ULUS…_1.00_1.ppst of <game> sent to RomM` (PPSSPP's slot 2 is file 1); in RomM, the game's Save data shows it under `ppsspp-standalone`, with its screenshot. In A, set the game to PPSSPP and launch it: the log has `brought from RomM` before PPSSPP starts, and Load State, slot 2, has B's state and screenshot. A's RetroArch state from step 4 is still under `ppsspp` in RomM, and nothing of it is in A's `PPSSPP_STATE`.
6. **A conflict** (about 5 minutes). Save slot 2 again in A, quit, with B closed; then in B, offline (stop the server), save slot 2 again, quit, and start the server. Launch it in B: "Which save?" names the slot's file. Keep the server's: A's state loads, and B's is kept: the game's options, Saves, Savestates, Slot 2 says it's the same here and on RomM, and its kept copies ("This computer's state") put B's back.
7. **A CSO game** (about 5 minutes, if you have one whose file name has no `[ULUS…]` tag). Play it in PPSSPP in A, save a state, quit: it goes up (the first session learns its file names). In B, it comes down before the game.
8. **PPSSPP's own settings stay its own** (about 2 minutes; R9, PPSSPP 2.0 or later). Before step 5, note `installed.txt` beside `PPSSPPWindows64.exe` (or that there's none). After any standalone game, it's the same, and the log's `Launch` line starts PPSSPP with `--memstick=<user folder>\saves\ana\psp`. Start PPSSPP on its own: it shows your own saves, not Ana's.
9. **On Linux, Flathub's PPSSPP** (about 15 minutes; R9). On a Linux computer or a Steam Deck, with PPSSPP from Flathub (`flatpak install flathub org.ppsspp.PPSSPP`, 2.0 or later) and the AppImage, a user folder C with Ana linked as in step 1 there. Set the game to PPSSPP and launch it as Ana: the log's `Launch` line is `flatpak run --filesystem=<C>/saves/ana/psp org.ppsspp.PPSSPP --memstick=<C>/saves/ana/psp …`, and B's slot 2 state (step 5) loads. Save slot 3, quit: the log has `ULUS…_1.00_2.ppst of <game> sent to RomM`, and the file is in `<C>/saves/ana/psp/PPSSPP_STATE/`. In B, launch the game: slot 3 is there. `flatpak override --show org.ppsspp.PPSSPP` shows nothing the launcher added.

### Send back

- Steps 1 to 3: anything not carried over, with the log's lines: `Select-String -Path "<user folder>\logs\godot.log" -Pattern '^Saves|^Launch saves'`; and the folders in `saves\ana\psp\SAVEDATA\` in each user folder.
- Step 4: whether the state loaded in B.
- Steps 5 to 7: whether each state loaded, with the log's `Saves:` lines and the files in `saves\ana\psp\PPSSPP_STATE\` in each user folder.
- Step 8: whether `installed.txt` changed, and the `Launch` line.
- Step 9: the `Launch` and `Saves:` lines from C's log (`grep -E '^(Saves|Launch)' <C>/logs/godot.log`), and whether each state loaded.

## RomM save sync: Switch

**Passed on 2026-12-22.**

This checks the Switch's and Switch 2's save sync and title ids (ARCHITECTURE.md A5 RomM, "Save sync", the `eden` line, and "Title ids") on your RomM server, on Windows (about 50 minutes). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), on two computers if you can (each Eden has a user of its own there; on one computer, both folders' profiles have the same Eden user, which tests less). You need a Switch game that's on RomM whose file name has a `[0100…]` tag, an NSP and an XCI that have none, and a Switch 2 game for Lichii. The launcher keeps a copy of every save it replaces.

1. **A save goes up, and RomM learns the Title ID** (about 10 minutes). In A, play the tagged game as Ana, save in the game, quit. The log has `Saves: <game> is title 0100… (from name)` and `… sent to RomM`; in RomM, the game's saves list `0100… [<time>].zip`, emulator eden, slot autosave, and its Metadata tab shows the Title ID (if RomM had none: the log has `RomM: ROM <id> now has title id 0100…`).
2. **And comes down on the other computer** (about 5 minutes). In B, launch it: the log has `brought from RomM` before Eden starts, and the game loads A's save. In B's `saves\ana\switch\nand\user\save\0000000000000000\`, the title's folder is under B's own Eden user. Save again and quit; in A, launch it: B's progress is there.
3. **An untagged NSP and XCI** (about 10 minutes). Play each in A and save: the log has `is title 0100… (from file)`, the id Eden shows in the game's Properties. Then rename Eden's `keys\prod.keys` for a moment, play an untagged game never played in A, save and quit: the log has `(from session)`. Put the keys back.
4. **A Switch 2 game on Lichii** (about 10 minutes). Steps 1 and 2 with it: its id starts `04`.
5. **A conflict** (about 5 minutes). Save in A, quit; then in B, offline (stop the server), save, quit, start the server. Launch it in B: "Which save?" names `<id>.zip`. Keep the server's: A's save loads, and B's is kept (the game's options, Saves).
6. **Regressions** (about 10 minutes). A PSP game's and a PC game's save each go up and come down once, as in their own tests.

### Send back

- Any step that failed, with the log's lines: `Select-String -Path "<user folder>\logs\godot.log" -Pattern '^Saves|^RomM|^Launch saves'`.
- Step 2: the folders in `saves\ana\switch\nand\user\save\0000000000000000\` in each user folder.
- Step 3: each game's id from the log, and Eden's for it.

## RomM save sync: PS2

This checks R6 (ARCHITECTURE.md A5 RomM, "Save sync", "Standalone PCSX2's savestates", and "A PS2 game's serial"; ROADMAP.md R6) on your RomM server (about 45 minutes). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), PCSX2 (PS2's default emulator), and PS2 games on RomM: a CHD, a CSO, and one you made savestates of before this version. The launcher keeps a copy of every save and state it replaces.

1. **A slot state goes up** (about 5 minutes). In A, play a CHD game as Ana, save a state in slot 2 (System, Save State, Slot 2), and quit with the window's close (PCSX2 saves its resume state if Settings, Emulation, Save State On Shutdown is on). The log has `Saves: <game> is title SLUS-… (from romm)` (or `from file`), and `SLUS-… (…).02.p2s of <game> sent to RomM` and `….resume.p2s … sent to RomM`; in RomM, the game's Save data shows them under `pcsx2-standalone`, slots 2 and auto, each with its screenshot.
2. **And comes down on the other computer** (about 5 minutes). In B, launch the game: the log has `brought from RomM` before PCSX2 starts. In PCSX2, Load State, Slot 2 has A's state and screenshot, and the game's memory card has A's saves too.
3. **The resume state** (about 5 minutes). In B, with Save State On Shutdown on, play on and quit. In A, launch it: the log has `….resume.p2s … brought from RomM`, and PCSX2 offers to resume where B stopped (or System, Load State, Resume).
4. **The Saves page** (about 3 minutes). In A, the game's screen (X), Saves: under Savestates, Resume then Slot 2, each "Up to date", and their kept copies.
5. **A conflict** (about 5 minutes). Save slot 2 in A, quit, with B closed; then in B, offline (stop the server), save slot 2 again, quit, and start the server. Launch it in B: "Which save?" names the slot's file. Keep the server's: A's state loads, and B's is kept (Saves, Savestates, Slot 2's kept copies).
6. **States from before** (about 5 minutes). In A, a game you made states of before this version, in Settings, Library, RomM server, Sync all saves: its states go up (the log has `sent to RomM` for each slot) though it wasn't played.
7. **A CSO game** (about 5 minutes). Steps 1 and 2 with it.
8. **Regressions** (about 10 minutes). A game on RetroArch's PCSX2 core (X, Emulator, RetroArch: LRPS2): a RetroArch state (F2) goes up under the `pcsx2` core in RomM, not `pcsx2-standalone`, and comes down in B. A game set to the shared folder cards (X, Memory card) says on its Saves page that its saves don't sync, and its states don't go up.

### Send back

- Any step that failed, with the log's lines: `Select-String -Path "<user folder>\logs\godot.log" -Pattern '^Saves|^RomM|^Launch saves'`, and the files in `saves\ana\ps2\states\` in each user folder.
- Step 2 and 3: whether each state loaded, and its game carried on.

## RomM save sync: GameCube and Wii

This checks R7 (ARCHITECTURE.md A5 RomM, "Save sync", `dolphin`, and "A GameCube or Wii game's save target"; ROADMAP.md R7) on your RomM server (about an hour). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), standalone Dolphin and RetroArch's Dolphin core, and games on RomM: two GameCube games, a Wii disc game, and one of the Wii games in a `.ciso` file. In A, leave GameCube on Dolphin (its default) and set Wii to Dolphin (Settings, Systems, Wii, Emulator); in B, set GameCube to RetroArch: Dolphin, and leave Wii on it (its default). So each game crosses from one Dolphin to the other. The launcher keeps a copy of every save it replaces.

1. **A GameCube save goes up** (about 5 minutes). In A, play the first GameCube game as Ana, save in the game, and quit. The log has `Saves: <game> is title <code> (from romm)` and `Saves: <code>.zip of <game> sent to RomM`; in RomM, the game's Save data shows `<code> [<time>].zip`, emulator `dolphin`. A's `saves\ana\gc\Card A\` has the game's `.gci` files.
2. **And comes down on the core** (about 5 minutes). In B, launch it: the log has `brought from RomM` before RetroArch starts, the files are in B's `saves\ana\gc\User\GC\USA\Card A\` (`EUR` or `JAP` for a game of those regions), and the game finds A's save on its memory card. Save again in B and quit; in A, launch it: B's progress is there.
3. **Another game's saves are left alone** (about 5 minutes). In A, play the second GameCube game, save, quit. Repeat step 2's last part with the first game (save in B, launch in A): the second game's `.gci` files in A's `Card A` are unchanged, and it still loads its own save.
4. **A Wii save** (about 10 minutes). In B, play the Wii disc game, save, quit: `<code>.zip of <game> sent to RomM`, its files under B's `saves\ana\wii\User\Wii\title\<category>\<code in hex>\data\`. In A, launch it: they come into A's `saves\ana\wii\nand\title\…\data\`, and Dolphin finds the save. If the game is Mario Kart Wii, Wii Fit Plus or Rabbids Go Home, the category is `00010004`.
5. **A `.ciso` game** (about 5 minutes). Before playing it, look at its Metadata tab in RomM: its title id is `4349534F`. In A, play it, save, quit: the log has `Saves: <game> is title 00010000/<code in hex> (from file)` and `RomM: ROM <id> now has title id <code in hex> and save target 00010000/<code in hex>`. RomM's Metadata tab now shows them (after a refresh). Then B gets its save, as in step 4.
6. **A conflict** (about 5 minutes). Save the first GameCube game in A and quit, with B closed; in B, offline (stop the server), play it, save, quit, and start the server. Launch it in B: "Which save?" names `<code>.zip`. Keep the server's: A's save is the one on the card, and B's is kept (the game's options, Saves, its kept copies).
7. **The Saves page and the reasons** (about 10 minutes). In A, the first GameCube game's screen (X), Saves: "Up to date on RomM as …", and its kept copies. In Dolphin (A's), set Config, GameCube, Slot A to Memory Card, and open the page again: "Not synced · Dolphin's memory card A is a single file every game shares…"; set it back to GCI Folder. A 3DS game on RomM, downloaded, on RetroArch's Citra core (Settings, Systems, Nintendo 3DS, Emulator, RetroArch: Citra): its details' Saves say "Savestates only · RetroArch: Citra keeps its saves in a folder of its own…". (RetroArch's Azahar core, the 3DS's default, syncs its saves from R8.)
8. **Regressions** (about 5 minutes). In B, on the core, save a RetroArch state (F2) in the Wii game and quit: it goes up under the `dolphin` core in RomM (Save data, states), and comes down in another folder on the core. A game played before this version, in Settings, Library, RomM server, Sync all saves: its save goes up though it wasn't played.

### Send back

- Any step that failed, with the log's lines: `Select-String -Path "<user folder>\logs\godot.log" -Pattern '^Saves|^RomM|^Launch saves'`, and a listing of `saves\ana\gc\` and `saves\ana\wii\` in each user folder (`Get-ChildItem -Recurse`).
- Steps 2, 4 and 5: whether each game found its save and carried on.
- Step 7: a photo or screenshot of each reason as it shows.

## RomM save sync: 3DS

This checks R8 (ARCHITECTURE.md A5 RomM, "Save sync", `azahar`, and "A 3DS game's title id"; ROADMAP.md R8) on your RomM server (about an hour). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), RetroArch with its Azahar core and standalone Azahar, and three 3DS games on RomM, downloaded in both: two you can save in quickly, and one that keeps its progress in extdata (Fantasy Life, or Animal Crossing: New Leaf). In A, leave Nintendo 3DS on RetroArch: Azahar (its default on Windows); in B, set it to Azahar (Settings, Systems, Nintendo 3DS, Emulator). So each game crosses from one Azahar to the other. The launcher keeps a copy of every save it replaces.

1. **A save goes up from the core** (about 5 minutes). In A, play the first game as Ana, save in the game, and quit. The log has `Saves: <game> is title 0004000000…. (from romm)` and `Saves: <title id>.zip of <game> sent to RomM`; in RomM, the game's Save data shows `<title id> [<time>].zip`, emulator `azahar`. A's `saves\ana\n3ds\Azahar\sdmc\Nintendo 3DS\<32 zeros>\<32 zeros>\title\00040000\<low half>\data\` has the game's `00000001` folder: this checks where the core keeps its SD card (its `Azahar` folder in RetroArch's save folder, the profile's). If the save is somewhere else instead, send its folder back.
2. **And comes down in standalone Azahar** (about 5 minutes). In B, launch it: the log has `brought from RomM` before Azahar starts, the files are in B's `saves\ana\n3ds\sdmc\Nintendo 3DS\…\title\00040000\<low half>\data\`, and the game finds A's save. Save again in B and quit; in A, launch it: B's progress is there.
3. **Extdata** (about 10 minutes). In A, play the extdata game, make progress the game keeps (in Fantasy Life, anything; in Animal Crossing, your town), save and quit. The log's `sent to RomM` names `<title id>.zip`; A's `…\extdata\00000000\` has a folder named after the title's low half without its last two digits (`000008B6` for `0008b600`). In B, launch it: the progress is there, and B's `saves\ana\n3ds\sdmc\Nintendo 3DS\…\extdata\00000000\` has the same folder, in upper case. If the progress isn't there, the game keeps it under another extdata id, which doesn't sync (ARCHITECTURE.md, "Not done"): say which game.
4. **Another game's saves are left alone** (about 5 minutes). In A, play the second game, save, quit. Repeat step 2's last part with the first game (save in B, launch in A): the second game's `title\…\data` folder in A is unchanged, and it still loads its own save.
5. **A conflict** (about 5 minutes). Save the first game in A and quit, with B closed; in B, offline (stop the server), play it, save, quit, and start the server. Launch it in B: "Which save?" names `<title id>.zip`. Keep the server's: A's save is the game's, and B's is kept (the game's options, Saves, its kept copies).
6. **The Saves page and the reasons** (about 10 minutes). In A, the first game's screen (X), Saves: "Up to date on RomM as …", and its kept copies. In RetroArch (A's), with the game running, Quick Menu > Core Options > Storage > Save Data Location: set it to Azahar Default, quit, and open the page again: "Not synced · RetroArch: Azahar keeps its saves in Azahar's own folder…"; set it back to LibRetro Default. In B, Settings, Systems, Nintendo 3DS: "Sync saves with RomM" shows (it didn't before R8). A 3DS game on RetroArch's Citra core still says "Savestates only".
7. **Regressions** (about 5 minutes). In A, on the core, save a RetroArch state (F2) in the first game and quit: it goes up under the `azahar` core in RomM (Save data, states). A 3DS game played on the core before this version, in Settings, Library, RomM server, Sync all saves: its save goes up though it wasn't played.

### Send back

- Any step that failed, with the log's lines: `Select-String -Path "<user folder>\logs\godot.log" -Pattern '^Saves|^RomM|^Launch saves'`, and a listing of `saves\ana\n3ds\` in each user folder (`Get-ChildItem -Recurse`).
- Step 1: the folder the core's save was in.
- Steps 2 and 3: whether each game found its save, and the extdata game its progress.
- Step 6: a photo or screenshot of each reason as it shows.

## RomM save sync: Wii U and Vita

This checks R11 (ARCHITECTURE.md A5 RomM, "Save sync", `cemu` and `vita3k`; ROADMAP.md R11) on your RomM server (about an hour). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both). You need Cemu installed (it isn't in your emulators folder yet) with its keys, Vita3K with its firmware, and four games on RomM: a `.wua`, a `.wux`, a Vita game, and one of the Vita games that save under another game's id (Tearaway, Tales of Hearts R).

1. **A missing id** (about 5 minutes). Find a Vita game with no title id in RomM (its Metadata tab). Turn Sync saves off (Settings, Library, RomM server), play it, quit: the log has `RomM: ROM <id> now has title id …`, and RomM shows it. Other games you didn't play still have none. Turn Sync saves back on.
2. **A `.wua` game** (about 10 minutes). In A, play it as Ana, save, quit: the log has `Saves: 00050000….zip of <game> sent to RomM`. In B, where Cemu hasn't been started as Ana before, launch it: `brought from RomM` comes before Cemu starts, and your progress is there. Save in B, quit, and launch it in A: B's progress is there.
3. **Another Cemu account** (about 5 minutes, if you use more than one). In Cemu's settings (Account), make a second account and choose it, then launch the game in A: it has a new game or its own save, and the first account's save is still there when you choose that one again.
4. **A `.wux` game** (about 10 minutes). Before you play it, its Saves tab says its title id isn't known yet. In A, play it, save, quit: the log says `is title 00050000/… (from session)` and that its zip was sent. In B, launch it: your progress is there.
5. **A Vita game** (about 10 minutes). As step 2, with Vita3K: the zip is `<id>.zip`. The first launch in B installs the game too.
6. **A Vita game that saves under another id** (about 10 minutes). The same with Tearaway: its zip is `PCSF00214.zip`, not `PCSF00476.zip`, and your progress is there in B.
7. **A conflict** (about 5 minutes). As [RomM save sync](#romm-save-sync)'s step 6, with one of these games: "Which save?", and the other is kept in the Saves tab.

### Send back

- Any step where the progress wasn't there, with the log's `Saves:` lines and a listing of `saves\ana\wiiu\mlc01\usr\save` or `saves\ana\psvita\ux0\user` in that user folder (`Get-ChildItem -Recurse`).
- Step 1: the id RomM shows, if it's wrong or missing.

## RomM save sync: lost, held back and Batocera's saves

This checks R10 (ARCHITECTURE.md A5 RomM, "Save sync"; ROADMAP.md R10) on your RomM server, on Windows (about 45 minutes, plus step 6 with a Batocera build). Use two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2 (Ana linked in both), and a RetroArch game that's on RomM and that two cores run (a SNES game: Snes9x and bsnes). The launcher keeps a copy of every save it replaces.

1. **A save gone missing** (about 5 minutes). In A, play the game as Ana, save in it, quit. Delete `<A>\saves\ana\snes\<game>.srm`. Launch the game: the log has `brought from RomM` before the emulator starts, and your progress is there. Then delete one of its savestates and launch it again: the state stays deleted.
2. **A changed core** (about 10 minutes). In A, save the game and make a savestate, quit, and check RomM has both. Change the game's core (X on it, its emulator), play, save further on, quit. Launch it again: the newer progress is there, and the log brings nothing from RomM. In B, launch it: the newer progress is there too.
3. **Cut short** (about 5 minutes). In A, launch the game, save in it, then end both the launcher and RetroArch in Task Manager. Start the launcher again: within a minute the log has `Saves: a pass sent 1`, and B gets it.
4. **A conflict names the device** (about 5 minutes). As [RomM save sync](#romm-save-sync)'s step 6: "Which save?" says "The server's save is from Odyssey Launcher on <computer>" below the choices. (Two user folders on one computer have the same name; two computers show it better.)
5. **A hardcore save** (about 10 minutes; only if another of your devices plays with RetroAchievements' hardcore mode and sends its saves to RomM). Play the game there in hardcore, then here, save, quit: a card says RomM has a hardcore save, so yours was stored beside it. Launch it here again: your own progress is there.
6. **With Batocera** (about 10 minutes; a build with its RomM save sync). With the same RomM user and the same core on both, play a game with a clock (Pokémon Crystal in Gambatte or mGBA) on Batocera, save, quit. Launch it here: its progress is there, and the game's clock is right. Save here, quit, and launch it on Batocera: your progress is there.

### Send back

- Any step where the wrong save was played, with the log's `Saves:` lines (as [RomM save sync](#romm-save-sync)'s Send back).
- Step 6: what RomM shows as the save's file name and emulator, and whether the clock carried over in each direction.

## RomM save sync: as Batocera's

This checks R12 (ARCHITECTURE.md A5 RomM, "As Batocera does" and "Saves sigil translates"; ROADMAP.md R12) on your RomM server (about two and a half hours). Use two computers, or two user folders set up as in [RomM save sync](#romm-save-sync)'s steps 1 and 2, both with this version.

1. **A first save** (about 10 minutes). In A, play a SNES or GBA game that has no savestates on RomM, save in it, quit. RomM's page for the game shows a snapshot with the save, its emulator `libretro` and its core. Launch it in B: your progress is there. Save further on in B, quit, and launch it in A: B's progress is there.
2. **With savestates** (about 10 minutes). The same with a game that has some: they carry over too, and none is missing on RomM.
3. **A normal PSP game** (about 5 minutes). Save in A, launch it in B: your progress is there.
4. **All saves** (about 10 minutes, by how many games you have). Press "Sync all saves" (Settings, Library, RomM server). The log has `made its channel's first snapshot on RomM` for games synced before. Press it again: it sends nothing, and the log has no more such lines.
5. **A Game Boy clock** (about 15 minutes). In A, play Pokémon Gold, Silver or Crystal: set the clock, save, quit. RomM shows the save as a zip. Launch it in B: your progress is there and the game's clock is right. In B, open the game's menu, close it and quit without saving: the log sends nothing. Save further on in B, quit, and launch it in A: B's progress is there, and the clock is still right.
6. **N64 and Saturn** (about 15 minutes). The same there and back with a game of each. For the N64, one that saves to a controller pak too, if you have one.
7. **Mega-CD** (about 15 minutes). The same with a game that saves to the console's own memory. Then with one that saves to the RAM cart, when another game already has a save on that cart in both: the log names what the game wrote there, the save reaches B, and the other game's save on the cart still loads in both.
8. **Switch and GameCube** (about 15 minutes). A game of each, there and back. For the Switch, one whose save every user shares (Animal Crossing: New Horizons) as well, if you have it.
9. **DS and Saturn, from one core to another** (about 15 minutes). In B, change the core of a DS game to DeSmuME and of a Saturn game to Kronos (X on it, its emulator). Save in A, launch in B: your progress is there. Save further on in B, and launch it in A. Then the Saturn game in Yaba Sanshiro in B, with another Saturn game already saved in it: that one still loads.
10. **PS3 and Xbox 360** (about 25 minutes). In B, start Xenia on its own first and make a profile. A PS3 game, then an Xbox 360 one, there and back: save in A, launch in B, save further on, launch in A. If you have both Xenia Canary and Xenia Edge, use one in each. The game's details say its saves are up to date.
11. **Dreamcast and PS2** (about 20 minutes). A Dreamcast game in RetroArch's Flycast, there and back: it starts with empty memory cards in A the first time, and RomM shows `vmu_A1.bin`. Then a PS2 game: in B, start it with the network off, quit without saving, and turn the network on: A's save is still RomM's, and B's next launch has it.
12. **With Batocera** (a build with its RomM save sync, version 45). Carry a SNES save, a PSP save and one from each of steps 5 to 11 each way, with the same core on both. Then a PlayStation game in Beetle PSX and a Saturn one in Beetle Saturn, each with a savestate. Last, a NES game in FCEUmm on Batocera and Mesen here: the launch asks which save to use, and names FCEUmm.

### Send back

- Any step where the wrong save was played or a question was asked that shouldn't have been, with the log's `Saves:` lines (as [RomM save sync](#romm-save-sync)'s Send back).

## Mega-CD backup RAM per game

This checks that a Mega-CD or Sega CD game in Genesis Plus GX keeps its own backup RAM, and syncs it (ARCHITECTURE.md A5 Profiles, "The Mega-CD's backup RAM"), with your real RetroArch, the two user folders of "RomM save sync" and a Mega-CD game on RomM whose saves you know (about 45 minutes). Before you start, copy RetroArch's `retroarch.cfg`, `retroarch-core-options.cfg` and `config\Genesis Plus GX\` somewhere, to compare.

1. **A save of its own** (about 10 minutes). In A, with a profile whose `megacd` save folder has `scd_E.brm`, `scd_U.brm` or `scd_J.brm`, launch a game it hasn't played with this launcher. In RetroArch, Quick Menu > Core Options shows CD System BRAM: Per-Game. The game has no saves yet. Save, quit: the folder has `<game>.brm`, and the `scd_*.brm` files are unchanged. A game played before has its saves.
2. **Your options still apply** (about 5 minutes). Before launching, set an option you'd notice for Genesis Plus GX (say Quick Menu > Core Options > Overscan) the way you normally save options (for the core, the game or its folder). Launch the game: it's as you set it. Quit, and compare `retroarch.cfg`, `retroarch-core-options.cfg` and `config\Genesis Plus GX\` with your copies: only what RetroArch itself rewrites has changed; `game_specific_options`, `global_core_options` and `core_options_path` are as they were.
3. **Sync** (about 10 minutes). In A, save in the game and quit: the log's push sends `<game>.brm`, and RomM lists it as `backup.ram` in slot autosave. In B, launch it: the log has `brought from RomM` before RetroArch starts and the save is there. Save again in B, quit, and launch it in A: B's progress is there.
4. **Not touched** (about 10 minutes). A Mega Drive game in Genesis Plus GX: Quick Menu > Core Options shows CD System BRAM as you had it, and `DataDir\profiles\retroarch.cfg` has no `core_options_path`. A Mega-CD game in PicoDrive (X, Emulator): its save is its `.srm`, as before.
5. **A launcher closed during the game** (about 5 minutes). Launch a Mega-CD game, then end the launcher from Task Manager while it runs, and quit RetroArch (with Save Configuration on Quit on). Start the launcher and launch a Mega Drive game, then quit it: `retroarch.cfg` no longer names `core_options_path` in the launcher's folder, and RetroArch on its own reads your options again.
6. **Linux** (about 5 minutes). Step 1 and 3's push on the AppImage.

### Send back

- Step 1: any `scd_*.brm` that changed.
- Step 2: any option that didn't apply, with how you'd saved it (core, game or folder), and any file that changed.
- Step 3: the log lines, as in "RomM save sync".
- Step 5: `retroarch.cfg`'s `game_specific_options`, `global_core_options` and `core_options_path` lines afterwards.

## Age ratings

This checks that scrapes store a game's age ratings and that its screen shows their marks (ARCHITECTURE.md A4, "Age ratings"), with your credentials and library (about 15 minutes). Have Settings, Scraping, Regions start with Europe (`eu`).

1. **ScreenScraper** (about 3 minutes). Scrape a game released in Europe in the last twenty years (X on the game, Scraping, Scrape this game). Its screen (X) shows its PEGI mark under its cover, at the bottom. Start the app once with `--save-responses` for this scrape: `DataDir\scraped\responses\screenscraper\<system>\<game>.json` has `classifications`, each with a `type` and a `text`.
2. **IGDB and LaunchBox** (about 5 minutes). With IGDB first in Scraping, then LaunchBox first, scrape a game ScreenScraper doesn't rate: each brings a mark (LaunchBox's is ESRB's only). With `--save-responses`, IGDB's response has `age_ratings` with `organization` and `rating_category`. The first LaunchBox scrape downloads its database again (about 110 MB).
3. **Regions** (about 3 minutes). Put USA (`us`) first: the screen shows the ESRB mark instead; a game with neither shows every mark it has.
4. **RomM** (about 4 minutes). Sync the server: a remote game RomM has rated (its IGDB or ScreenScraper data) shows its marks.
5. **The look** (on the way). The marks at Settings, Interface, UI size small, medium and large, and on a 4K screen if you have one: sharp, each 56 px high at the UI's base size, none cut off.

### Send back

- Any game whose marks are missing or wrong, with its saved response (`--save-responses`) and its age ratings as stored (`odyssey-scrape show <system>/<rel path>` prints them).
- A photo or capture of the marks if they look wrong.

## The start-up logo and the AppImage's new name

This checks the logo shown until the grid appears (ARCHITECTURE.md A3, "Boot path") on Windows and one Linux desktop (about 10 minutes), and that an installed AppImage still updates after its new name.

1. **The logo.** Start the launcher twice in each screen mode (Settings, Graphics): borderless, fullscreen and windowed. The logo is in the middle, and the grid replaces it with no black or white flash.
2. **Updating from the old name**, after the first release with the new one. Run the 1.6.0 AppImage and choose Settings, About, Check for updates: it offers the release, installs it and restarts, and checking again says it's the newest.

## The Console theme's cards, and coming back from a real game

This checks what the recordings and the fake emulator couldn't: your own library, a real game that uses the graphics card, and Linux (ARCHITECTURE.md A7, "Moving parts"; docs/perf/moving-parts.md; about 15 minutes). Use the Console theme.

1. **The cards** (about 4 minutes). Walk along every row, resting on each card until its clip has played: nothing is missing, out of place or left behind when you move on. Press Y on a few, WonderSwan among them, and turn them.
2. **A real game** (about 4 minutes). With Task Manager's Details tab showing Dedicated GPU memory, launch a PlayStation 2 and a PlayStation game: the case opens before the game starts, and the launcher's figure falls once it has. Quit each: the grid is back at once, its covers fade in, and the case closes.
3. **Around a theme switch** (about 3 minutes). Switch between Console, Slab and Classic View a few times. Launch a game straight after a switch, then quit the launcher straight after one: it closes at once.
4. **Linux** (about 4 minutes, best on the Steam Deck). Steps 1 and 2 on the AppImage.

### Send back

- The name of any card that looks wrong, and what's wrong with it.
- Step 2: the figure before each launch and while the game ran, and any pause or missing cover on the way back.
- The log, if the launcher closed by itself or took more than a second to quit.

## RetroArch shaders

This checks what the fake emulator can't: that RetroArch shows the shader chosen in the launcher, and is left as it was (ARCHITECTURE.md A5, "RetroArch shaders"; about 15 minutes).

1. **A system's.** Press X on the Mega Drive, then Emulator, Shader, CRT Geom. Launch one of its games: it has scanlines and a curved picture.
2. **A game's.** Press X on another Mega Drive game, then Options, Shader, No shader. It's plain, and the first game still has its scanlines.
3. **Browsing.** On a Game Boy game choose Browse all shaders, and one from another folder. It shows.
4. **Saves.** Save in a game with a shader, quit and launch it again: the save is there.
5. **RetroArch on its own.** Start it outside the launcher and load a game: its shaders are as you had them.
6. **A 3D core.** Choose CRT Geom for the Nintendo 64 (Mupen64Plus-Next) or the Dreamcast (Flycast), and launch a game: the shader shows, though RetroArch changes video driver for it.
7. **The names.** Look at each shader the list names once: its description is right.

### Send back

- Any shader that didn't show, or whose description is wrong.
- The log's `Launch` lines for a game that went wrong, and `video_driver` and `video_shader_enable` from retroarch.cfg.

## Badges on games

This checks what the captures can't: your own library and RomM server, and how the badges read on the Deck (ARCHITECTURE.md A1 Grid, "Badges"; about 10 minutes).

1. **A favourite.** In a system's games, press L3 on a game: a star comes on its top right corner at once. L3 again takes it off. Do the same in the list layout (the star is beside the title too) and the coverflow. In Favourites no game has a star.
2. **RomM.** With the server online, open a system that has games on it: those that aren't downloaded have a cloud. Download one and let it start: when you're back, its cloud is gone. Turn the server off: its games go from the grid as before.
3. **Other shapes.** Mark an arcade game as a favourite, and a game with its own model: is the corner a good place for the star?
4. **The Deck.** Scroll fast through your biggest system, in the grid and the coverflow: it's as smooth as before. Can you read the badges at arm's length, in the grid and in the showcase's strip?
5. **Profiles.** Switch profile: the stars are that profile's favourites.
6. **Off.** Turn Badges off in Settings, Interface: they go at once, from the titles too.

### Send back

- A badge that stayed after it should have gone, or didn't come, and what you did just before.
- A game whose badge is in a bad place (which system and model).

## The savestate picker

This checks what the fake emulator can't: that each real emulator loads the state it's given, and RomM's side of a delete (ARCHITECTURE.md A5 Profiles, "Savestate picker"; about 45 minutes). RetroArch must be 1.21 or later. Turn off RetroAchievements' hardcore mode, in which RetroArch loads no states.

1. **RetroArch, a slot** (about 10 minutes). Play a game, save states in slots 1 and 3 at different places (F7 and F6 change the slot, F2 saves), quit. Press Y on it: both are there, newest first, each with its screenshot, time and core. A on Slot 1: the game starts where you saved it. Quit, start RetroArch on its own: its current slot is the one it had before.
2. **RetroArch's auto state** (about 5 minutes). Turn on RetroArch's Auto Save State (Settings, Saving), play, quit. Y, then A on Auto: the game carries on from where you quit. With RetroArch's Auto Load State off, a plain A on the game still starts it from the beginning.
3. **PCSX2** (about 5 minutes). The same with a PS2 game: slot 1, and Resume if you use Save State On Shutdown.
4. **PPSSPP** (about 5 minutes). The same with a PSP game on standalone PPSSPP.
5. **Another core** (about 5 minutes). Save a state with a game's core, change the game's core (X, Options), then Y: the state still names the core that made it. A on it: the game starts in that core, from the state.
6. **Delete, with RomM** (about 10 minutes). For a game that syncs, Y, X on a state: the question says it goes from RomM too. Delete it: the strip closes up, and on RomM the game's Save data no longer shows it. Launch the game on your other computer: the state doesn't come. Delete the game's only state too: RomM shows none. Then put one back from the game's Saves tab, play and quit: it's on RomM again.
7. **Delete, with RomM off** (about 5 minutes). Stop the server and delete a state: the strip says it's deleted there at the next sync. Start the server and wait for the launcher to find it (or play the game and quit): it's gone from RomM.

### Send back

- A state that didn't load, with its emulator and version, and the log's `Launch:` line.
- A state still on RomM after step 6 or 7, with the log's `Saves:` lines.

## RetroAchievements

This checks what the tests can't: the real site with a real key (ARCHITECTURE.md A5 RetroAchievements; about 30 minutes). You need a RetroAchievements account with some unlocks, and a second account's username (any player's will do).

1. **The key.** Settings, Library, RetroAchievements: type the web API key (retroachievements.org, Settings), then Test connection. It says the key works. A wrong key says RetroAchievements refused it.
2. **Two profiles.** On a game you've unlocked something in, X, RetroAchievements, Add your username. The list matches the site's page for the game: what's unlocked, the dates, the points. Switch to another profile, add the second username: its progress shows, not yours. A made-up name isn't linked, and says why.
3. **Matching.** Try a cartridge game as a plain file, in a `.zip` and in a `.7z`, an arcade game and an N64 or DS game: the row under the summary says "Found by its file". A hack or an odd region says RetroAchievements doesn't know this version. So does a PS1 or PS2 CHD, best a US one: most European discs aren't supported, and say so. A GameCube or Wii game says it was matched by its title. A game only on RomM says RomM found it (after a sync, which reads every ROM again once).
4. **By hand.** Change the game, search, and choose another: its list shows, for the other profile too. Match it again puts it back.
5. **Offline.** Turn the network off and open a game seen before: its progress shows with its date and why it isn't newer. Turn it on and open it again: it updates.
6. **A User.** As a User, the tab shows their progress with no "Change the game". With the key cleared, it says an Admin sets it up.
7. **A big set.** Open a game with over 100 achievements with a pad: the list scrolls smoothly, and A shows a long description in full.

## RetroAchievements: signing in

This checks what the fake emulator can't: a real sign-in, and what a real RetroArch saves on exit (ARCHITECTURE.md A5 RetroAchievements, "Signing in"; about 45 minutes). You need two RetroAchievements accounts and a game with an easy achievement. Never paste a password or a token anywhere: only whether a line is there, empty or changed matters.

1. **Before.** Note `cheevos_enable` and `cheevos_username` in RetroArch's `retroarch.cfg`, and whether `cheevos_token` is empty. Make sure Settings, Configuration, Save Configuration on Quit is on, the harder case.
2. **Sign in.** Your profile, RetroAchievements account, Sign in. A wrong password says so. With the right one the profile says "signed in". `secrets.toml` has a `retroachievements_token` for the profile, and the password is in none of the launcher's files.
3. **Unlock.** Play the game in RetroArch: it greets you by your account's name. Unlock something, quit, and open the game's RetroAchievements tab: it's there.
4. **After.** `retroarch.cfg` says what it did in step 1 (the order of the lines may change), and the launcher's `profiles` folder has no `retroarch-account.cfg` and no `achievements.original.json`. RetroArch opened on its own has its own account.
5. **The second player.** Sign the second profile in, and play as them: RetroArch greets them, and an unlock shows on their tab and not on yours.
6. **Nobody's.** Play as a profile that isn't signed in: RetroArch says nothing of achievements. Sign every profile out: RetroArch uses its own account again.
7. **A savestate.** With hardcore mode on in RetroArch, Y on a game with a savestate: the picker says hardcore is off, and A loads it. Start the game normally: hardcore is on again.
8. **The launcher closed.** Start a game, end the launcher from Task Manager, then quit the game. Start the launcher and play any RetroArch game: afterwards `retroarch.cfg` is as in step 1.
9. **PCSX2 and Dolphin.** With each closed, note `[Achievements]` in PCSX2's `inis/PCSX2.ini` (and whether `inis/secrets.ini` has a `Token`) and in Dolphin's `Config/RetroAchievements.ini`. Play a PS2 game its tab says is supported, and a GameCube one: each greets the player by name, and an unlock shows on their tab. Afterwards the files say what they did. Then a PS2 savestate with PCSX2's hardcore mode on: it loads without asking, and hardcore is on again for the next game.
10. **PPSSPP** (2.0 or later). In the player's memory stick (their `psp` save folder, `SYSTEM`), note `[Achievements]` in `ppsspp.ini` and whether `ppsspp_retroachievements.dat` is there. Play a PSP game its tab says is supported: it greets the player by name, and an unlock shows on the tab. Afterwards both are as they were, and the controls and settings haven't changed. Play as a second player, who sees their own name, or nothing if they aren't signed in. Then start from a savestate: it loads, and hardcore mode is on again for the next game.

## Browser games

This checks what the tests can't: a real pad, the real pointer and the foreground (ARCHITECTURE.md A5, "Browser games"; about 45 minutes, and 15 for steps 11 to 14, phase 2's). You need Windows 11, an Xbox-style pad and two profiles.

1. **Three games.** In the ROM folder's `webgames` folder, make internet shortcuts to `https://sirtanta.github.io/ironbound-releases/play/`, `https://one-screw-short.itch.io/paint-happens` and `https://opengame.io/@jmarston/meltaway` (drag each address from a browser into the folder). Rescan: Browser Games shows with three games. Look at its card in the Console, Slab and Classic View themes.
2. **Play.** Launch each. "Starting…" shows, then only the game, full screen, with sound, and no pointer over it. Paint Happens starts with no "Run game" click. Meltaway's first load takes about a minute, with its own loading screen.
3. **Quit.** Hold View and Menu for a second: the launcher is back in front within a second or so, in the same place, and the game counts as played. Alt+F4 does the same.
4. **The cursor.** In Paint Happens, View and the right stick's press: the pointer is in the middle, and the game ignores the pad. Click a menu with A, scroll with the right stick, and look around in a match with the left stick. The same buttons turn it off, and the pad plays again.
5. **Reload.** Hold View and the left stick's press for a second: the page loads again.
6. **Two players.** Get somewhere in Ironbound as one profile, quit, and play it as the other: it starts from the beginning. Back as the first, the progress is there.
7. **Leave it.** Play with the pad alone for longer than Windows waits to turn the screen off: it stays on.
8. **What can't work.** A shortcut to `steam://rungameid/10` in the folder: the launcher says it has no web address. With the network off, a game shows the browser's own error page, and View and Menu quit it.
9. **The release.** After the first release with it, check for updates in the version before: once updated, step 2 works.
10. **On the Steam Deck**, handheld and docked at 4K: Paint Happens plays smoothly. If it doesn't at 4K, note how it does with the screen at 1080p.
11. **Add a game from the launcher.** Copy a game's address in your browser, then Settings > Library > Add a browser game, Paste, Done. "Reading…" shows, then the game's name to accept or change. It's in Browser Games a moment later, with its picture and details once its page is read. Add the same address again: the launcher says it's there already.
12. **An address it can't read.** Add `https://www.newgrounds.com/` and any game's path: it says the page couldn't be read, and still offers a name. The game is added, without a picture.
13. **The games you had.** Browser Games' page (Menu in its games) > Scraping > Scrape this system: it says each game is looked up on its own web page. Afterwards those whose page has a picture have a cover, and none has another game's.
14. **A game's options.** With your RomM server online, on a game played with the mouse, X > Options > Start with the cursor on: the switch moves at once. Play it: the pointer is there as soon as the game shows, and View and the right stick still turn it off. Turn on Show the whole page: the page shows as it would in a browser. Turn both off again.

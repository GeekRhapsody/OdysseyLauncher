# Odyssey Launcher

[![Join the Discord server](https://img.shields.io/badge/Discord-Join%20the%20server-5865F2?logo=discord&logoColor=white)](https://discord.gg/f4EB825vV4)

**A fully 3D game launcher for your emulators and PC games.**

Every system and every game is a 3D model: consoles, logo cards, and games in their real boxes, cases and cabinets, wrapped in their own art. Pick a system, pick a game, and it launches in your emulator. Quit the game and you're back where you left off. Everyone who plays has their own profile and saves, and with a RomM server those saves follow you to your other computers.

![Browsing the systems, entering the Mega Drive and moving through its games](docs/readme/navigation.webp)

Odyssey Launcher runs on Windows and Linux, and performance is its headline feature.

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Getting started](#getting-started)
- [Controls](#controls)
- [Configuration](#configuration)
- [Themes and models](#themes-and-models)
- [Credits](#credits)
- [Licence](#licence)

## Features

### A 3D library

- Games come in their real boxes: Mega Drive clamshells, SNES and N64 boxes, jewel cases, PS2, PSP, DVD and Switch cases, see-through Famicom Disk System boxes and arcade cabinets, each wrapped in its front, back, spine and label. Japanese, European and North American games get their own region's box where they differ.
- PlayStation 2 and CD cases swing open when you start a game, and the disc comes out.
- Systems and games fly in and out over a gradient or wallpaper. The focused item lifts and sways, and many of the Console theme's machines play a made-up game when focused.
- Bring a game up close and turn it to read the back or the spine.
- Choose from seven layouts: a grid, a grid with names, a carousel, one at a time, a list, a coverflow of spines, and a showcase of the focused game's art and details above a strip of boxes. Set one for everything, or per system.
- Favourites, Recently played and All games sit at the start of the systems grid. A star marks your favourites, and a cloud the games that are only on your RomM server.

![Inspecting a game and turning it with the right stick](docs/readme/inspect.webp)

### Profiles

- Each player has a name and an avatar, and their own saves, savestates, favourites and play history. Switch player from the power menu.
- The launcher points each emulator at the current player's saves when a game starts. PC games' save folders are found and swapped too.
- An Admin can change everything. A User plays and browses, and the settings they can't change are hidden.
- Any profile can have a PIN. Give every Admin one, because anyone can switch to a profile that has none.
- A system can ask who's playing before each game, for a console the whole family shares.
- If you'd rather keep saves where your emulators put them, turn save management off for your profile.

![The profile picker: Robin, Mika, Nan and the cat, each with an avatar, and a tile to add a user](docs/readme/profiles.jpg)

### RomM

Connect your [RomM](https://romm.app) server (version 5 or later; 5.5 or later to sync saves) during the setup or in the settings.

- The server's games show beside your own. Press A on one to download it and play. If the download stops, it picks up where it left off.
- Link your profile to your RomM account and your saves sync before and after each game. So do savestates from RetroArch, PCSX2 and PPSSPP. Play offline and they sync once the server is back.
- A save usually carries on in another RetroArch core. If the server's newer save comes from a core that may not match yours, the launcher asks before using it.
- Saves are stored on RomM so that Batocera's upcoming save sync can share them.
- If a save changed in two places, you choose which to keep. The other one is kept as well, and you can put back any of the last five copies from the game's screen.
- RomM can supply your games' details and art. You can also send a game's details, cover and manual to the server.
- RetroArch's cores, PCSX2 and DuckStation need BIOS and firmware files. The launcher tells you before a game starts if a required one is missing, and can download it from the server.

Saves sync for RetroArch, Mednafen, PCSX2, DuckStation, PPSSPP, Dolphin, Azahar, Cemu, Vita3K, RPCS3, Xenia Canary and Xenia Edge, Eden and its forks, and for PC games on Windows. The wiki's [Supported systems](https://github.com/GeekRhapsody/OdysseyLauncher/wiki/Supported-systems) page has the details for each system.

| A game on the server | Downloading it |
|---|---|
| ![PS2 games in a grid, the focused one, Kettle of Destiny, marked "On RomM" with its size](docs/readme/romm-games.jpg) | ![The question before a download: its size, where it goes and the space left there](docs/readme/romm-download.jpg) |
| **Saves and savestates** | **When a save changed in two places** |
| ![A game's Saves tab: its save and savestates, each the same here and on RomM, and older copies to put back](docs/readme/saves.jpg) | ![Choosing between this computer's save and the server's, with when each one changed](docs/readme/save-conflict.jpg) |

### Your collection

- 175 systems are built in, from the Channel F to the PlayStation 5, Windows, Steam and games on web pages included.
- Multi-disc games, and PS3, PS4 and PS5 game folders, show as one game.
- Titles are cleaned up from No-Intro and Redump names and sorted naturally.
- Sort systems by name, maker or year, and games by title, release date, last played, time played or date added.
- Import ES-DE, RetroBat and Batocera gamelists without overwriting your own edits.
- Network drives work well, and unplugging one never loses your favourites or history.

### Scraping

- Six providers, in the order you choose: ScreenScraper, LaunchBox's Games DB, IGDB, SteamGridDB, Steam and your RomM server.
- ScreenScraper and LaunchBox work out of the box; add your own accounts for more.
- Scrapes covers, backs, spines, labels, screenshots, logos, fan art, videos, manuals and age ratings.
- When a match is wrong, choose the right one yourself, alternative art included.
- Your own art and edits always win.

### Menus made for a controller

- The settings, each system and each game open full screen, with their pages as tabs down the left.
- A game's screen shows its video or screenshot, its description, everything known about it and its manual, page by page. Its options, saves, media and scraping are on the other tabs.
- A system's details show its model, ready to turn, beside its history.
- Everything works with a controller, including scraping, themes and updates, and there's an on-screen keyboard for typing. A real keyboard works everywhere too, and the mouse in the menus.
- The controls along the bottom show Xbox, PlayStation, Switch, GameCube, Steam Deck or Steam Controller buttons, or your keyboard's keys, following whatever you pressed last. You can also fix one kind in the settings.
- Set the UI size small for a desk, or large for a handheld or a television across the room.
- The current player, network, battery and clock show at the top right. A power menu switches player, restarts, shuts down, sleeps or quits.

![A game's screen, moving through its tabs: the screenshot and description, details, options and saves](docs/readme/game-screen.webp)

### Launching

- Emulator profiles for RetroArch cores, standalone emulators, and games that are their own program or shortcut.
- Give a single game a different emulator when it needs one.
- Choose RetroArch's shader for a system or a single game: scanlines, an old TV's curved screen or a handheld's LCD. The wiki's [RetroArch shaders](https://github.com/GeekRhapsody/OdysseyLauncher/wiki/RetroArch-shaders) page explains how.
- Your installed Steam games appear on their own, and count their play time too.
- The launcher steps aside while you play and takes the foreground back when you quit.

### Performance

The launcher aims to be ready within a second, even with 10,000 games, and to stay locked to your display's refresh rate while you scroll. Covers stream in as you scroll without stutter, and memory use stays low. The baseline is a Steam Deck, handheld at 1280×800 or docked to 4K.

If your graphics card has power to spare, turn on anti-aliasing (2× or 4×) in **Settings > Graphics** for smoother edges.

## Screenshots

The games in these screenshots are made up: their names, art and boxes were created for this README. You can't buy Orderly Queue 64, sadly.

### Themes

**Slab** (the default) shows each system as a dark slab with its logo. **Console** shows each system as its own console, modelled in 3D on the real one, and most play an animation when focused. **Classic View** looks like a 2D launcher: flat logo cards and covers over a wallpaper. Switch themes without a restart, and download more from the settings.

![Switching from the Console theme to Slab, then Classic View](docs/readme/themes.webp)

| Console | Slab |
|---|---|
| ![The systems screen in the Console theme, Recently played's alarm clock focused](docs/readme/systems-console.jpg) | ![The systems screen in the Slab theme](docs/readme/systems-slab.jpg) |
| **Classic View** | |
| ![The systems screen in the Classic View theme: logo cards over a wallpaper](docs/readme/systems-classic-view.jpg) | |

### Games

| Mega Drive | Super Nintendo |
|---|---|
| ![Mega Drive games in their clamshell cases, Moose Control Tower focused](docs/readme/games-megadrive.jpg) | ![SNES games in landscape boxes](docs/readme/games-snes.jpg) |
| **Arcade** | **Nintendo 64** |
| ![Arcade games as cabinets, each with its marquee and screen](docs/readme/games-arcade.jpg) | ![N64 games in their big boxes, Orderly Queue 64 focused](docs/readme/games-n64.jpg) |

### Layouts

| Showcase | Coverflow |
|---|---|
| ![PS2 games in the showcase layout: the focused game's logo, description, details and screenshot over its art, above a strip of boxes](docs/readme/layout-showcase.jpg) | ![PS2 games in the coverflow layout: the focused game facing out, the rest showing their spines](docs/readme/layout-coverflow.jpg) |
| **Carousel** | **List** |
| ![SNES games in the carousel layout](docs/readme/layout-carousel.jpg) | ![Mega Drive games in the list layout, the focused game's box beside the titles](docs/readme/layout-list.jpg) |

### Menus

| A game's screen | Settings |
|---|---|
| ![The Game tab of Professor Crumpet's Emergency Dentistry: its screenshot over its description, with the cover and a few facts beside them](docs/readme/game-overview.jpg) | ![The settings' Library tab: folders, profiles, the RomM server and firmware](docs/readme/settings.jpg) |
| **A system's options** | **Settings in the Slab theme** |
| ![The Mega Drive's options: how its games are shown and sorted](docs/readme/system-options.jpg) | ![The settings' Appearance tab in Slab's dark grey](docs/readme/settings-appearance.jpg) |
| **A system's details** | **A game's details** |
| ![The Mega Drive's details, its model beside them](docs/readme/system-details.jpg) | ![The Details tab of Tidecaller Saga: its release date, genre, developer and play history](docs/readme/game-details.jpg) |

## Getting started

1. **Download** the latest release from [Releases](https://github.com/GeekRhapsody/OdysseyLauncher/releases):
   - **Windows:** `OdysseyLauncher-<version>-windows-x86_64.zip`. Unzip it anywhere and run `OdysseyLauncher.exe`. Needs 64-bit Windows 10 or 11 and a GPU with Direct3D 12 or Vulkan.
   - **Linux:** `OdysseyLauncher-<version>-x86_64.AppImage`. Make it executable and run it. Needs a 64-bit distribution with glibc 2.34 or later (Ubuntu 22.04, Fedora 35 or newer), ideally with Vulkan.

   Nothing else to install.
2. **Follow the setup** the first time you start it. It asks for your ROMs folder, your emulators, your profile and your RomM server. Only the ROMs folder and the profile are required, and you can change everything later in the settings.
3. **Add your games.** Each system's games go in a folder of its own inside your ROMs folder (`megadrive`, `snes`...), as in other frontends. The wiki lists every [ROM folder name](https://github.com/GeekRhapsody/OdysseyLauncher/wiki/ROM-folder-names). You can also choose other folders for a system in **Settings > Systems**.
4. **Scrape** from **Settings > Scraping** with "Scrape what's missing".

If a game won't start, **Settings > About** lists any emulators that are missing.

![The setup's first step, asking for the ROMs folder](docs/readme/setup.jpg)

**Portable mode:** put an empty `portable.txt` beside the executable (or the AppImage) and everything is kept in a `userdata` folder next to it.

**Updating:** **Settings > About > Check for updates** installs the newest release and restarts, keeping your settings, library, saves and media.

**Help and news:** join the [Odyssey Launcher Discord](https://discord.gg/f4EB825vV4) to ask questions, share themes and hear about new releases.

## Controls

The hints along the bottom of each screen show the buttons for the controller you're using.

| Action | Controller | Keyboard |
|---|---|---|
| Move | D-pad, left stick | Arrow keys |
| Open, play | A | Enter, Space |
| Back | B | Escape, Backspace |
| The focused game's screen, or a system's options | X | O |
| A system's details, or a game's savestates | Y | I |
| Favourite | L3 | F |
| Inspect (bring the game up close) | R3 | Z |
| Turn the focused item | Right stick | W, A, S, D |
| Page up, page down | LB, RB | Page Up, Page Down |
| Previous, next letter | LT, RT | <kbd>[</kbd>, <kbd>]</kbd> |
| Settings (in a system's games, that system's settings) | Menu | F1 |
| Power menu and profile picker | View | P |
| Next theme, for the session | | T |
| Rescan the library | | F5 |

## Configuration

Everything in the settings is saved to plain TOML files you can also edit by hand: `settings.toml`, `systems.toml`, `emulators.toml` and `secrets.toml` (scraping accounts, RomM tokens and hashed PINs). They're in `%APPDATA%\OdysseyLauncher` on Windows, `~/.config/OdysseyLauncher` on Linux, or `userdata` in portable mode. Your themes go in a `themes` folder beside them. Profiles' saves have a folder of their own, which you can move in **Settings > Library > Profiles**.

## Themes and models

A theme is a folder of 3D models (glTF `.glb`) and images, with a `theme.toml` that sets the background, lighting, menu colours, motion, and each system's model and logo. A theme only states what it changes; everything else comes from the built-in base theme.

You can also give a single system or game its own model from its options, without writing a theme.

To make a theme, see the guide for theme authors, [docs/THEMING.md](docs/THEMING.md), and the sample theme in [samples/themes/retro-tv](samples/themes/retro-tv).

## Credits

### Slab theme logos

The Slab theme's system logos come from [canvas-es-de](https://github.com/Siddy212/canvas-es-de) by [Siddy212](https://github.com/Siddy212), which credits its original artwork and layouts to fagnerpc. They're used under [CC BY-NC-SA 2.0](https://creativecommons.org/licenses/by-nc-sa/2.0/). Changes: cropped, scaled, converted to WebP and some renamed; the PlayStation 5's image was made for Odyssey Launcher in the same layout. The adapted logos are shared under the same licence.

### Classic View theme logos

The Classic View theme's system logos come from [es-theme-carbon](https://github.com/fabricecaruso/es-theme-carbon), Batocera's default theme, by Rookervik (based on simple by Nils Bonenberger), under Creative Commons Attribution-NonCommercial-ShareAlike (its readme names version 2.0 in its heading and 4.0 in its licence text). Changes: rendered from SVG, cropped, scaled, converted to WebP and some renamed. The adapted logos are shared under the same licence.

### Also

- [Godot Engine](https://godotengine.org), which renders everything.
- [ES-DE](https://es-de.org), whose systems catalogue is the basis of the built-in systems.
- [Lucide](https://lucide.dev) for the status icons (ISC) and [Kenney](https://kenney.nl)'s Input Prompts for the button icons (CC0).
- [FFmpeg](https://ffmpeg.org) (LGPL 2.1 or later) and [PDFium](https://pdfium.googlesource.com/pdfium/) (BSD 3-clause and Apache 2.0, built by [pdfium-binaries](https://github.com/bblanchon/pdfium-binaries)) for videos and manuals in the Linux AppImage, unmodified; the AppImage carries their licences and source details.
- [sigil](https://github.com/rommapp/argosy-sigil) by the RomM project (MPL-2.0), unmodified, for converting saves between emulators. Its source is at that link, in the release with the same version; its licences are in `licenses/sigil` in the Windows package's data folder and in `usr/share/licenses/sigil` in the AppImage.
- [Microsoft Edge WebView2](https://developer.microsoft.com/microsoft-edge/webview2/), which plays browser games on Windows. Its SDK's licence (BSD-style) is in `licenses/webview2` in the Windows package.
- [LibGit2Sharp](https://github.com/libgit2/libgit2sharp) (MIT) and [libgit2](https://libgit2.org) (GPLv2 with a linking exception) for downloading themes.
- [Ludusavi](https://github.com/mtkennerly/ludusavi)'s manifest, compiled from [PCGamingWiki](https://www.pcgamingwiki.com), for where PC games keep their saves.
- [libretro](https://www.libretro.com)'s core information and docs (MIT) for the firmware list.
- [ScreenScraper](https://www.screenscraper.fr), [LaunchBox's Games DB](https://gamesdb.launchbox-app.com), [IGDB](https://www.igdb.com), [SteamGridDB](https://www.steamgriddb.com) and Steam for game metadata and art.

## Licence

Odyssey Launcher is released under the [MIT licence](LICENSE), covering its code, tools, documentation, and the models, images, videos and sounds made for it.

What comes from others keeps its own licence: the Slab and Classic View logos (CC BY-NC-SA, see [Credits](#credits)), the Lucide icons (ISC), and the libraries the release ships (Godot, the .NET runtime, LibGit2Sharp and libgit2, sigil, and in the Linux AppImage FFmpeg and PDFium). Console makers' names, logos and products are their owners' trademarks.

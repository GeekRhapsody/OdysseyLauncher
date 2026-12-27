# Changelog

What changed in each release of Odyssey Launcher, newest first. Releases before this changelog have their notes on the [releases page](https://github.com/GeekRhapsody/OdysseyLauncher/releases).

<!--
Add each change people will notice under "## Unreleased" as it's made, most important first: the launcher's
"Check for updates" shows a release's first five lines. release.ps1 names the section "## <version> (<date>)" when
it releases, and the Release workflow puts it on the release page (tools/release-notes.ps1).
-->

## Unreleased

### New

- Games now show badges: a star on your favourites, and a cloud on games that are only on your RomM server. The list layout shows them beside the titles. You can turn them off in Settings, Interface.
- You can choose the shader RetroArch uses for a system or for a single game, such as a curved TV with scanlines or a handheld's screen. X on a system or a game, then Shader, lists well-known ones first and lets you browse every shader your RetroArch has.
- You can turn on anti-aliasing (2× or 4×) in Settings, Graphics, for smoother edges on consoles and game boxes. It's off by default, as it makes the graphics card work harder.
- Save sync now covers PS3 games in RPCS3 and Xbox 360 games in Xenia Canary or Xenia Edge, and shares those saves with Batocera too. Xenia needs a profile (a gamertag) on each computer first. A few Xbox 360 games only load a save with the profile that made it.

### Changed

- Save sync now stores your saves on RomM the way Batocera's upcoming sync does, so the two can share them. That includes Game Boy games with a clock, Nintendo 64, DS, Saturn and Mega-CD, whose save files differ between emulators: the launcher converts them with RomM's own save library. A save on one of these systems also carries on in most of the other RetroArch cores, so you can change a game's core and keep playing. Save sync now needs RomM 5.5 or later.
- Switch and GameCube saves can now be shared with Batocera too. Switch saves that every user of the console shares, such as your island in Animal Crossing: New Horizons, now sync as well. The launcher can't read Switch saves that an older version put on RomM, so play each Switch game once on the computer with your latest save. If another computer then asks which save to keep, choose the server's.
- Dreamcast games in RetroArch now each have their own memory cards, so profiles no longer share them, and they sync with RomM. A game starts with empty cards the first time; your old saves are still in RetroArch's system folder, in `dc`.
- Save sync now finds in-game saves that other launchers, such as Avalon, put on RomM for RetroArch games. Before, the launcher could miss one and send your older save over it. If both saves have changed, it asks which one to keep before the game starts.
- If RomM has a newer save from a different RetroArch core, the launcher now asks whether to use it before the game starts. It used to ignore that save and send yours over it. Cores that keep the same save file, such as Snes9x and bsnes, share it without asking.
- PlayStation saves and savestates in Beetle PSX, and Saturn savestates in Beetle Saturn, can now be shared with Batocera, which uses other names for those cores.
- Save sync now checks which RetroArch core made a savestate, for the main NES, SNES and Mega Drive cores. After you change a game's core, the old core's savestates are no longer sent to RomM as the new core's, and the launcher doesn't use one that another device sent under the wrong core.
- A PS2 game's new, empty memory card no longer replaces your save on RomM.
- Mega-CD and Sega CD saves on the RAM cartridge now sync with RomM too, in RetroArch's Genesis Plus GX. A new game no longer starts with a copy of the saves your games shared before; those files are still in your save folder, and games you've already played keep their saves.
- The Console theme uses less than half the video memory it did, and the launcher starts faster with it. With 86 systems it takes about 590 MB instead of 1,290 MB while you browse, and about 420 MB instead of 1,120 MB while a game runs.
- The Console theme's Mega Drive, its controller, 32X, Mega-CD and Sega CD are remade to match the real ones. The Mega-CD and Sega CD cards now show the later models, beside a Mega Drive II or a Genesis 2. When you focus one, its lid opens and a disc drops in.
- The Console theme's Neo Geo and its arcade stick are remade to match the real ones, with the curved hump round the cartridge slot. The console is drawn larger, with the stick plugged in in front. When you focus it, it switches on and plays a few fighting-game moves on the stick.
- The Console theme's Neo Geo CD and its controller are remade to match the real ones, down to the curved front edge and the ribbed sides, and the console is drawn larger. When you focus it, its red light flickers as it loads, then the controller plays.
- The Console theme's Virtual Boy and its controller are remade to match the real ones, lettering included, and the red visor is drawn much larger, with the controller plugged in in front. When you focus it, the visor turns round and tilts back to show a game playing in red in its eyes.
- The Console theme's Atari 2600 and its joystick are remade to match the real ones, lettering included, and the console is drawn about twice as large, with the joystick plugged in. When you focus it, a cartridge shows its label, turns over and drops into the slot, and the joystick plays. The Atari 800 and Atari XE have the new joystick too.
- The Console theme's Atari 7800 and its joystick are remade to match the real ones, lettering included, with the rounded front and the silver band folded over the ends. The console is drawn larger, with the joystick plugged in in front. When you focus it, a cartridge still drops in, the red power light comes on and the joystick plays.
- The Console theme's Atari Jaguar and Jaguar CD are remade to match the real ones, and the consoles are drawn much larger, with the controller plugged in in front. When you focus the Jaguar, it switches on and the controller plays. The Jaguar CD's disc spins behind the window in its lid, which then springs open.
- The Console theme's PlayStation is remade to match the real one, lettering included, and drawn much larger, with its first controller plugged in in front. When you focus it, the lid opens, a disc drops in, the power light turns green and the controller plays.
- The Console theme's PlayStation 2 is remade to match the real one, with open fins along its front and right side, and its DualShock 2 now lies in front of it. When you focus it, a memory card slides in, the power light turns green and the controller plays.
- The Console theme's PlayStation 3 is remade to match the real one and drawn larger. It now stands up, so you can read its name across the lid and see the curve along its top, and its first controller lies beside it. When you focus it, a disc slides in, the red light turns green and the controller plays.
- The Console theme's PlayStation 4 and its DualShock 4 are remade to match the real ones, with the console's slanted front and back and the gap that runs round it, and they're drawn larger. When you focus it, a disc slides in, the light bar pulses blue and then turns white, and the controller plays.
- The Console theme's PlayStation 5 and its DualSense are remade to match the real ones, in a softer white that shows how the side panels twist. The disc slot is now in the white panel, and the controller leans against the console. When you focus it, a disc slides in, the lights beside the black front pulse blue and then turn white, and the controller plays.
- The Console theme's Xbox and its controller are remade to match the real ones, with the X on its lid and the ribs down its sides, and the console is drawn nearly half as wide again. When you focus it, the ring round its eject button lights green and the controller plays.
- The Console theme's Xbox 360 and its controller are remade to match the real ones, in a softer white that no longer glares. The console now stands up, so its pinched-in waist shows, and it's drawn larger, with the controller in front of it. When you focus it, the green Ring of Light spins, a disc goes in and the controller plays.
- The Console theme's Wii U and its GamePad are remade to match the real ones and drawn much larger. The console now stands up in its feet, with the GamePad in its stand in front. When you focus it, a disc slides in and a kart race plays on the GamePad's screen, in time with its stick and buttons.
- The Console theme's Nintendo DS is remade to match the real DS Lite, in a softer white that no longer glares. When you focus it, the green power light comes on, the stylus slides out of its slot, and a platform game plays across both screens in time with the stylus and buttons.
- The Console theme's Nintendo 3DS is remade to match the real one, from the two shades of blue in its body to the black face round the upper screen, and it's drawn larger. When you focus it, its blue power light comes on and a snowboarding game plays across both screens, in time with the Circle Pad and buttons.
- The Console theme's Nintendo Switch is remade to match the real one, with rounder Joy-Con in the right neon blue and red. When you focus it, a platform game plays on its screen, in time with the left stick and A. The right Joy-Con still slides up its rail, and the game now pauses until it clicks back in.
- The Console theme's Game Boy and Game Boy Color are remade to match the real ones, lettering included. The Game Boy has the groove under its top edge and the ribs round its back, and the Color's power switch is now on its right side. When you focus one, a cartridge still drops in and the same game plays.
- The Console theme's Game Boy Advance is remade to match the real one, lettering included. Its white L and R buttons now curve over the corners, and the cartridge that drops in when you focus it has the right shape.
- The Console theme's Neo Geo Pocket and Neo Geo Pocket Color are remade to match the real ones, lettering included. The stick now sits in its notched ring, and the face slopes away under the screen. When you focus one, a cartridge drops in, the red power light comes on and a bubble shooter plays on its screen, in time with the stick and A.
- The Console theme's Wii and its remote are remade to match the real ones, and the console, now leaning back in its long grey stand, is drawn larger. When you focus it, the remote switches the console on, the disc slot glows blue, and the remote swings through a few tennis shots.
- The Console theme's Super Nintendo and Super Famicom are remade to match the real ones, lettering included, each with its own region's controller plugged in in front. The console is drawn about a third larger. When you focus it, a cartridge pushes the slot's cover down, the power light comes on and the controller plays. The Satellaview, Super Game Boy and SuFami Turbo cards have the new console too.
- The Console theme's Famicom Disk System is remade to match the real one, lettering included, and drawn larger, in a deeper red and with its cables behind it. When you focus it, a disk card slides in and the yellow button pops out, then the button ejects the card and it goes back in on side B.
- The Console theme's NES and its controller are remade to match the real ones, lettering included, and the console is drawn about a third larger. When you focus it, the cartridge slides onto its tray and both press down.
- The Console theme's Master System and its Control Pad are remade to match the real ones, lettering included, and the pad is now plugged in. The console is still black, but you can make out its shape in the grid. When you focus it, a cartridge drops in, the POWER ON window lights up green and the pad plays.
- The Console theme's PC Engine and its controller are remade to match the real ones, lettering included. The white is softer, so you can see the hump round the card slot, and the console is drawn about half as large again, with its controller plugged in in front. When you focus it, a game card slides in, the green power switch locks it in place and the controller plays. The SuperGrafx has the remade controller too, in its own colours.
- The Console theme's PC Engine CD, a PC Engine Duo, and its controller are remade to match the real ones, lettering included. You can now see the ripples down its sides and the curve of its lid, and the console is drawn larger, with its controller plugged in in front. When you focus it, a disc goes in, the BUSY light flickers red as it loads and the controller plays.
- The Console theme's SuperGrafx is remade to match the real one, lettering included, with the ribbed deck that slopes up to the back and the big bolts set in it. When you focus it, a game card slides down into its slot, a green tab locks it in and the controller plays.
- The Console theme's ColecoVision and its controllers are remade to match the real ones, rainbow lettering included. The console is drawn larger, with one controller in its bay and the other in front on its coiled cord. When you focus it, the cartridge now pushes the slot's door open as it goes in.
- The Console theme's 3DO and its controller are remade to match the real ones, with the fluted corners and Panasonic's name sunk into the top. The console is drawn larger, with its controller plugged in in front. When you focus it, READY lights up red, and ACCESS flickers green while the disc loads.
- The Console theme's WonderSwan and WonderSwan Color are remade to match the real handhelds, in clear plastic with the circuit board showing through. When you focus one, it starts up, turns on its end and plays an upright game.
- The Console theme's Pokémon Mini is remade to match the real one: a clear front with the parts showing inside, its own lettering, and the C button on its shoulder. When you focus it, a cartridge slides into its back and a little space game plays on its screen, until a shake of the console clears the rocks.
- The Console theme's Atari Lynx is remade to match the real one, lettering included. When you focus it, a game card drops in behind it, the red power light comes on and a racing game plays on its screen. Partway through, the picture turns upside down and the console flips over to match, as the real Lynx could for left-handed players.
- The Console theme's DOS, Windows 3.x and Windows 9x computers are remade to match real PCs of the time, down to the lever on the floppy drive, and they're drawn larger. The mice now have their cables.
- The Console theme's Game Gear is remade to match the real one, with the swell under its screen, the hollows for your thumbs and its own lettering. It's still black, but you can now make out its shape and buttons in the grid.

### Fixed

- Fixed rare crashes while the launcher was starting or changing theme, more likely with a theme that has many 3D models, such as Console.
- The launcher no longer freezes for about a tenth of a second when you come back from a game.
- Fixed a graphics driver error that could happen when you closed the launcher after changing theme. The launcher then took a few seconds to close.
- The Console theme's Dreamcast, Nintendo 64, 64DD, Saturn and GameCube have smooth shading. Some of their corners and hollows had hard-edged dark patches.
- On graphics cards without Vulkan or Direct3D 12, consoles and games now have their true colours. Games without a cover were black, plain parts of consoles were too dark, and both went nearly black for a moment as you moved between screens.
- On Linux without a graphics card, the logo now stays on screen until the launcher is ready. The window could still go black if it was resized in the first few seconds.
- Very dark parts of consoles and boxes, such as the Mega Drive's, have their true colour. Some had a slight blue tint.
- Consoles and games no longer make a small jump once an hour while the launcher is open.
- Remove now works on a system's or a game's Emulator row: the system goes back to its default emulator, and the game to its system's.

## 2.0.0 (2026-12-23)

### New

- A short setup the first time you start the launcher: your ROMs folder, emulators, profile and RomM server. Only the ROMs folder and profile are required, and you can change everything later in Settings.
- Everyone who plays now has a profile, with its own saves. If you didn't use profiles, the setup opens at your next start to make one. Your settings are kept, and your emulators' existing saves are copied into the profile once your games are found.
- You can stop the launcher managing your saves. Turn off Manage my saves in the setup, or choose Don't manage saves on your profile (Settings, Library, Profiles). Your emulators then use their own save folders, and nothing syncs with RomM.
- The settings have a new look: full screen, with their pages as tabs down the left side.
- Each game has its own screen (X on the game), with its video, description, details, manual, options, saves, media and scraping on tabs. A system's options (X on its card) have tabs too. The RetroAchievements tab doesn't do anything yet.
- Switch, Switch 2, GameCube, Wii, 3DS, Wii U and Vita saves sync with RomM. This works with Eden, Lichii, Eglantine, Anka, Dolphin, Azahar, Cemu and Vita3K, and with RetroArch's Dolphin and Azahar cores.
- Some saves still don't sync: GameCube saves on single-file memory cards (Dolphin's default folder cards do), 3DS saves from RetroArch's Citra cores (only their savestates do) and Vita trophies. An encrypted Wii U disc image (`.wux`) starts syncing once you've played it and saved.
- PCSX2's and standalone PPSSPP's savestates sync with RomM, screenshots included. They can't be loaded by RetroArch's PCSX2 and PPSSPP cores, or the other way round, so the two are kept apart.
- On Linux, standalone PPSSPP gives each profile its own saves and savestates and syncs them with RomM. The Flathub version works too.
- A game's Saves page lists its savestates, whether they've synced, and older copies you can put back.
- Installed Steam games appear under Steam by themselves, and go when you uninstall them. Settings, Library, Find installed Steam games turns this off. Shortcuts you added yourself are left alone.
- Games show their age rating marks (PEGI, ESRB, CERO, USK and others). Scrape your existing games again to get them; RomM's games get theirs at the next sync.
- The menus make soft sounds as you move and when you press A or B. Settings, Interface, Navigation sounds turns them off.
- When you play a game that has no title ID on your RomM server, the launcher fills it in. IDs already there aren't changed, except the wrong "CISO" one RomM gives `.ciso` files. This covers Switch, Switch 2, PS2, PSP, GameCube, Wii, 3DS, Wii U and Vita games.
- RetroArch saves made on Batocera (its coming RomM sync) carry on here, if both use the same core.

### Changed

- PS2 games each get their own memory card by default, so their saves and savestates can sync. Saves on the old shared cards stay there: to keep using them, set Memory cards to Folder on the PS2's page (Settings, Systems), or Memory card in one game's options (X).
- Profiles need PPSSPP 2.0 or later. With an older version, every profile shares PPSSPP's saves.
- PINs are optional, and any profile can have one, Admin or not. PINs you've already set stay. By default, the profile picker shows at start-up only after a player with a PIN.
- Y on a game no longer opens its details, which are now on its screen (X). Pictures no longer open full screen from there.
- When a save changed here and on RomM, the question before the game shows when each one changed and which device the other came from.
- The Console theme's Dreamcast, Nintendo 64, Saturn and GameCube are remade to look like the real consoles, controllers included. The 64DD and the Japanese Saturn are remade to match.
- The LaunchBox database (about 110 MB) downloads again once, the next time it's needed, to add age ratings. The next RomM sync also reads every game again once.
- The clock, battery, network and profile name at the top right use your theme's font, and match the title beside them.
- Running jobs show on their cards while the settings are open, instead of in a list at the top.
- There's a new default profile picture. The rabbit is gone, so profiles that used it get another, which you can change.
- The launcher shows its logo while it starts. The window used to stay black, for several seconds on a computer without a graphics card.
- The Linux AppImage is now named `OdysseyLauncher-<version>-x86_64.AppImage`, without "linux". Check for updates still works from older versions.

### Fixed

- An older save from RomM could replace newer progress, most easily after changing a game's core.
- A RomM save made in RetroAchievements' hardcore mode is never replaced. Yours is stored beside it, and a card tells you your other devices won't get it.
- If a game's save file goes missing, it comes back from RomM before the game starts. Before, the game started afresh and its new save replaced the good one. This covers single-file saves, such as RetroArch's and memory cards. To start over on purpose, use the game's own menu, or turn off save sync for the system before deleting the file.
- If the launcher or computer stops during a game, its save goes to RomM the next time the launcher starts.
- One save that RomM refuses, or that another program has open, no longer stops the others from syncing. Empty save files are never sent.
- Savestates from RomM come with their pictures. Ones you already have get theirs the next time you start the game.
- PSP saves from RetroArch's PPSSPP core sync with RomM, and carry on in standalone PPSSPP and back.
- Using a controller in another app, such as Game Bar, no longer moves around the launcher behind it.
- Closing the launcher in its first second, while it's still loading, no longer crashes it.

## 1.6.0 (2026-12-15)

### New

- Saves sync with RomM: link a profile to its own account on your RomM server (Settings > Library > Profiles, the profile, RomM account: pair with a code, or sign in once with its username and password, which isn't kept), and its saves follow it to another computer. Before a game, a newer save on the server comes down (it never holds the game up more than two seconds); after it, yours goes up; and a save that couldn't go up because you played offline goes once the server is back, even after a restart. To check every game at once, for example to bring saves from another computer for games you haven't played here yet, use Sync all saves (Settings > Library > RomM server): it can take a few minutes with a large library, and its card counts the games as it goes. A game you start while it runs is left alone until you've finished playing. If a save changed in both places, you're asked which to keep before the game starts, and the other is kept. RetroArch's saves, Mednafen's, DuckStation's and PCSX2's memory cards of a game's own, and PSP saves sync so far; nothing is ever deleted, and the last five copies of each save are kept, to put back from the game's options (Saves). A save made in RomM's own web player comes back too, for a RetroArch game played with the same core (mGBA, Snes9x and so on). A game's details show where its saves stand, and how long you've played it on other devices. Turn it off for everyone (Settings > Library > RomM server) or for one system (its page).
- RetroArch's savestates sync with RomM too: every slot and the auto state follow your profile to another computer, beside the game's save, and a state made in RomM's web player with the same core comes down before the game (a state from another core is left on the server). If a state changed in both places, you're asked which to keep, and the other is kept. States over 128 MB stay on the computer.
- PC games' saves sync with RomM too, on Windows: a game in the Windows system whose save folder the launcher knows has its saves carried between computers like an emulator game's, as one file on your RomM server, which gets the game added the first time it has saves to send. A game's Saves page (X on the game, Saves) shows where they stand and the copies kept, to put back, and says why when a game doesn't sync: Steam games are left to Steam, and a game whose save folder isn't known, or whose system your RomM server has no platform for, keeps its saves on the computer.
- Firmware: the launcher knows the BIOS and firmware files RetroArch's cores, PCSX2 and DuckStation need. If a game's emulator is missing a required one, you're told before it starts, and can download it from your RomM server (when it has it), play anyway, or cancel. Settings > Library > Firmware shows the files of every system that needs any, and downloads what's missing; a file of another version is only replaced if you ask, and the old one is kept.
- Admin and User profiles: each profile is now an Admin, who can change everything, or a User, who plays and browses but can't change the settings, emulators or scraping, edit or delete games, or rescan. A User doesn't see what it can't do at all: no Options on X, and Settings shows only Profiles (its own name and avatar, and adding Users) and About. Admins have a PIN of 4 to 8 digits, asked when someone switches to them, plays a game as them, or starts the launcher after them. The first profile you make is an Admin. If you already have profiles, the first one listed becomes the Admin and sets its PIN the next time it's chosen, and the others are Users. Forgotten a PIN? Another Admin can set a new one, or delete that profile's `pin` line from `secrets.toml` in the settings folder (Settings > About shows where it is), and it sets a new PIN when it's next chosen.
- Choose when the launcher starts on the profile picker: an Admin can set Settings > Library > Profiles > Profile picker at start-up to Only after an Admin (the default: the Admin's PIN is asked before their launcher opens), Never (whoever played last carries on, an Admin too, without the PIN) or Always (everyone chooses who's playing each time the launcher starts).
- Profile picker: with profiles, the power menu's new Profile picker shows everyone's avatar and name in a row: choose who's playing, add someone with the + at the end, or press X to change someone's avatar or name, or remove them. It works with a pad, the keyboard and the mouse, and only scrolls when there are more profiles than the screen can show.
- Play a game as someone else: turn on "Always show the profile picker before starting a game" on a system's page (Settings > Systems), and A on one of its games asks who's playing. That one game's saves and play time are theirs, and the launcher stays on your profile afterwards. Back cancels the launch.
- Avatars: each profile has an avatar, shown in the picker, on the Profiles page and beside your name at the top right. Choose one of 24 drawn for the launcher, or any picture of your own (its middle square is used). Profiles you already have are each given one, which you can change in Settings > Library > Profiles.
- Sega Pico and Commodore PET: two new systems (ROM folders `segapico` and `pet`), played with RetroArch's PicoDrive and VICE xpet cores by default. Every theme has their art: in Console, a Pico with a picture book in its lid and its pen, which taps and turns a page when you focus it, and a PET 2001 that loads a game from its cassette deck.
- Famicom Disk System games now come in their own case: the shop's smoky see-through plastic box with the disk card's clear case inside it, the cover over the yellow disk card's NINTENDO foot. Turn a game round (R3, then the right stick) to see its index card through the back and its title strip on the top, from your scraped back and spine art.
- Themes: a model's materials set to alpha blending in Blender (glTF's Blend) are now drawn see-through, for clear plastic, glass or smoky cases. Art never shows through: a cover, back or other art slot is always drawn solid. See "Creating themes" on the wiki.

### Changed

- Mega-CD and Sega CD games played with RetroArch's Genesis Plus GX now keep their saves in a file of their own when you use profiles, so they sync with RomM like any other game's. The first time you play a game, it starts with a copy of the saves every game shared before, so nothing is lost; that shared file is left as it was. RetroArch's other options for the core still apply, but any you change during a Mega-CD or Sega CD game aren't kept. The backup RAM cart is still shared between games and doesn't sync.
- RomM: art for games you browse on your server is now kept only until the launcher next starts, so it no longer piles up on devices with little storage, such as a Steam Deck. It downloads again when shown. To have a system's art always show at once, keep that system's games on the device.
- A theme with its own font now uses it over the grids too, not only in the menus: the focused system's or game's name and the line under it, the labels under the items, the list layout's titles and the controls' hints.
- Console theme: the Windows card's PC now has its glass. Smoked glass panels cover its side and front, so you see its lit insides and fans through the glass instead of an open hole, and its mouse sits a little further from the keyboard.

### Fixed

- With profiles and PPSSPP, the PPSSPP settings and existing saves copied into a profile now go where PPSSPP reads them: they were put one folder too deep, so a profile started PPSSPP with its own settings and without those saves.
- RomM: games RomM matched through LaunchBox now show their back cover, spine, label, logo and background art from the server, not just the front cover. This applies both to games shown from the server and to games you scrape from RomM.

## 1.5.2 (2026-12-12)

### New

- RomM: press X on a game and choose "Save to RomM" to send its title, description, genre, developer, publisher, release date, cover and manual to your RomM server. A game the server doesn't have, such as a Windows or Steam shortcut, is added to its platform there, without a file. It shows only while the server is connected, and needs a RomM token with the `roms.write` scope.

- RomM: a system's settings have "Show RomM games": set it to No to keep the server's games out of that system while they still show everywhere else.

### Changed

- RomM: the launcher no longer downloads the art of every game on your RomM server after each sync. It fetches the art of the games you're looking at as you browse, and a game's details screen fetches the rest of its art when you open it. That art is kept in the launcher's own folder, and goes into your media folder only when you download the game. Art already in your media folder stays where it is.
- RomM: a game's front cover from your RomM server is now always its box front, even where RomM's cover art is set to something else, such as a 3D box or a mix image. A game RomM has no box front for gets no cover from RomM, so you can spot it and fix it there. The next sync reads every game's details from the server again, once.
- RomM: the syncs the launcher does by itself, at startup or when the network comes back, are quiet: no card unless one takes more than a second and a half, and none left on screen when nothing changed. "Sync now" in the settings still shows its card and how it ended.
- RomM: syncing after a big change on the server is much quicker with a media folder on a network drive. A sync now looks for art only for the games it added or changed, not across every system that has RomM games.
- RomM: once the "Syncing with your RomM server" card's bar is full, it says what's left: "Updating your library…", or "Waiting for the scan to finish…" while a scan has the library, instead of sitting at 100% with no word on why.
- RomM: a sync no longer fails on a server that has many games made of several files, such as DOS or multi-disc games, after the bar stops moving (it timed out asking for their file lists). It now asks for them a few at a time and gives the server up to five minutes for each answer, and the card says "Listing the files of games with several files…" and counts them as it goes.
- RomM can be the default scraping provider (Settings > Scraping > Default provider), so your server's details and art come first for the games it has, and its matches are listed first when you choose a game's match.
- More of RomM's platforms find their system by themselves, without choosing one in Settings > Library > RomM server > Platforms: Windows, Windows 9x, Atari XEGS, Dragon 32/64, Thomson MO5 and MO/TO, Apple IIGS, ZX Spectrum Next, handheld LCD games and MSX2+ (as MSX2). RomM's names for them also work as ROM folder names, such as `win`.

## 1.5.0 (2026-12-09)

### New

- GamePark GP32: a new system (ROM folder `gp32`), played with GP32emu by default, or with RetroArch's MAME core or MAME.
- RomM: connect your RomM server in Settings > Library > RomM server, with a pairing code or a token. While the server is reachable, its games show in their systems beside yours, marked "On RomM" with their size. Press A on one to download it to the system's ROM folder and play it; B stops the download, and downloading it again picks up where it stopped. RomM supplies those games' covers, screenshots and details, and can also scrape your own games (Settings > Scraping > Fallbacks).
- Profiles: PS2 games share two folder memory cards in each profile, and each game sees only its own saves, so the cards don't fill up. To give a game a card of its own, press X on it and choose Memory card; to do it for every PS2 game, use Memory cards in the PlayStation 2's settings. Your old card keeps its saves, and the PlayStation 2's settings explain how to move them.

### Changed

- Games come in their region's box, RomM games included, going by the region in the file name, such as "(Japan)". Japanese Saturn and Mega-CD games and North American and Japanese Dreamcast games get a CD jewel case, North American Mega-CD games the Sega CD long box, and Japanese SNES games the Super Famicom's tall box. A game with no region keeps its system's box; press X on it and choose Model to pick another.
- Saturn (JP), Super Famicom, Mega-CD (JP) and Dreamcast (NA/JP) are no longer separate systems: their games belong to the Saturn, SNES, Mega-CD and Dreamcast. Move the games in the `saturnjp`, `sfc`, `superfamicom`, `megacdjp` and `dreamcastnajp` folders into the system's own folder (the old folders are read only when it doesn't exist). Their favourites, play history and art don't carry over.
- Sega CD has its own card again, apart from the Mega-CD. Settings > Appearance > Group regional variants is now Group systems.
- Themes can give each region's games their own box (`region_templates`, in the theme guide).

### Fixed

- IGDB scraping finds ColecoVision and Intellivision games, which it was looking for among Mega Drive and 32X games.
- Dark colour gradients in backgrounds no longer show as a few wide stripes.
- Profiles: Eden, Lichii, Eglantine and Anka keep each profile's save data and SD card in the profile's folder, as well as its NAND, so a save data folder set apart in the emulator is no longer shared between profiles. A new profile's SD card starts as a copy of the emulator's.
- Profiles: a PC game that saves into its own folder (Dungeon Warfare 3, for one) now offers that save on its Saves page once you've played it.
- Profiles: finding where a PC game saved takes seconds instead of most of a minute, so quitting the launcher right after a game is much less likely to cut the search short.
- Profiles: for a PC game run through a Steam emulator, the Saves page lists the emulator's cloud folder only when the game uses it, and then says it was added for you.

## 1.4.0 (2026-12-05)

### New

- Profiles, for players who share the launcher: each player has their own saves, savestates, favourites and play history. Add them in Settings > Library > Profiles and switch from the power menu (View). The first profile you make takes the saves, favourites and play history you have now, and with no profiles nothing changes. Profiles work with RetroArch, Dolphin, MAME, Mednafen, PCSX2, DuckStation, PPSSPP, Eden, Lichii, Eglantine, Anka, Cemu, RPCS3, Vita3K, Azahar, xemu and Xenia. PC games swap their saves too: the launcher finds each game's save folder in Ludusavi's list, or after you've played it, or you set it in the game's options (X, Saves).

### Changed

- The Console theme's Super Nintendo is remade from a 3D scan of the real console, and its corners no longer show gaps. The Super Famicom, Satellaview, Super Game Boy and SuFami Turbo use it too.

### Fixed

- In a grid with titles, a case opening as you start its game now draws over the titles around it instead of under them.

## 1.3.1 (2026-12-02)

### New

- Games in a CD jewel case open it when you start them: PlayStation, Dreamcast, Mega-CD, Saturn (JP) and the other CD systems. The lid swings open and the game's disc comes out of its tray, showing your scraped disc art (or a plain silver disc without it).
- PlayStation 2 games open their case when you start them too, black or blue: it swings open to show the manual inside, with the game's cover on it, and the disc comes off its hub, showing your scraped disc art (or a plain silver disc without it).

### Changed

- The CD jewel case used for Dreamcast (NA/JP), Mega-CD (JP) and the other CD systems now shows the whole height of most spines, where it cut off their ends. The PlayStation's case is a little deeper, with its lid.

### Fixed

- A theme's game model that has a launch animation, but none for when it's selected, now closes back up when you return from the game, instead of staying as the animation left it.

## 1.3.0 (2026-12-01)

### New

- Clean up unused media: move or delete the covers, screenshots, videos, manuals and models of games that are no longer in your ROM folders. Run it for every system from Settings > Library > Media folder, or for one system from its page (Settings > Systems, or X on its card). Moved files go to an Archived media folder inside your media folder, in a subfolder named by the date and time. Systems whose ROM folders can't be reached, such as an unplugged drive or an offline share, are skipped, and other programs' folders are never touched.
- Switch 2 is a built-in system. Put its games in a `switch2` folder: they start with Lichii, or with Eglantine or Anka, and come in a red clamshell case.
- Saturn (JP) is a built-in system for Japanese Saturn games, which come in a CD jewel case shaped to fit their Japanese covers, back and spine, instead of the tall European and North American case. Put them in a `saturnjp` folder, and they show in the Saturn's card. Every theme has a card for it; Console's is the white Japanese Saturn with its white pad.

### Changed

- Improved the readability of the button hints along the bottom of the screen.
- The mouse pointer hides itself. Moving the mouse or clicking shows it, and it hides again after 3 seconds or as soon as you press a controller or keyboard button.
- When you search for a game to scrape, results that don't closely match your search are hidden: only those at least 75% alike show. Change this in Settings > Scraping > Minimum match. A game found by its file always shows.
- Improved the Clamshell cases.

### Fixed

- In the grid with labels, the title above the selected game no longer shows over its box as the box grows.
- Stopping a scrape just as it moved on to its next game no longer stops the other waiting scrapes with an error.
- The main Settings page is a little taller, so every page in it shows without a scroll bar.

## 1.2.1 (2026-11-11)

### Changed

- "Favourite" now shows in a favourite game's line under its title, after its system: for example "DOS · Favourite". It was on its own at the top right.

### Fixed

- Removing or replacing a game's art, video, manual or model is now quick when the media folder is on a network drive. It could take several seconds, because the launcher looked through every media file of the game's system.
- The power menu is tall enough for all its choices, without a scroll bar.

## 1.2.0 (2026-11-10)

### New

- Favourites and All games have their own options, like a system: press X on their card, or Menu inside them, to set their view, columns, rows and sort order.
- W, A, S and D turn the focused game or system, like the right stick, including a game brought up close with Z. In a system's details they turn its model; on a zoomed manual page, W and S scroll.

### Changed

- Cleaner menus: a solid highlight instead of an outline and glow, no panel borders, and headings no longer in capitals. Titles over games and systems have a plain shadow instead of a coloured glow.
- Favourites follow the game sort order in Settings > Appearance, like All games, unless you give them their own. Before, they were always A to Z.
- New case colours: white for DS, 3DS and Wii, teal for Wii U, and Xbox green for Xbox and Xbox 360.
- The Console theme's PlayStation now matches the real console: its buttons, lid, memory card slots, controller ports, back sockets and end vents. While focused, it presses POWER to switch on and off.
- The Console theme's All games pile has four more boxes: PlayStation 2, PSP, PlayStation and Dreamcast.
- Switch covers show in full, no longer cut off at the top and bottom.
- Mega Drive and Genesis cases are slightly deeper, so their spine art is no longer cut off at the sides.
- The clamshell case for 32X, SG-1000 and SuperGrafx games (and the new coloured cases) takes its shape from each game's cover and spine, like DOS big boxes, so every size shows all its art. Its cover folds straight round the spine, with no black lines on the edges.

## 1.1.0 (2026-11-09)

### New

- Sort titles: a game can have a separate name for A to Z order. Set it in the game's options, under Edit the title and metadata. Jumping by letter follows it, and importing a gamelist brings in its sort names.

### Changed

- Clearer menu names: the media you choose to scrape uses the game's media names (Back cover, Spine and so on) instead of ScreenScraper's. "Clear metadata" is now "Reset this game", "Scrape all missing metadata" is "Scrape what's missing", "Auto scan the library at launch" is "Rescan when the launcher starts", and "Video driver" is "Renderer". The power menu reads Restart, Shut down, Sleep and Quit Odyssey Launcher.
- Settings pages say in plain words what they hold, and no longer show config file names and keys.
- A scrape's question says why a provider is skipped: it has reached its limit or is closed (and until when), or it refused its credentials.
- The Console theme's Amiga and Vectrex cards have been improved.

### Fixed

- A system card's video no longer plays fast to catch up with its animation after you close the settings.

## 1.0.0 (2026-11-07)

### New

- **A Showcase layout** for games, in Settings, Appearance (or a system's own view): a strip of boxes along the bottom with the focused game in the middle, and above it that game's logo, description, details and screenshot, over its hero art if it has one.
- **A Coverflow layout** for systems and games, in Settings, Appearance (or a system's own view): one row, with the focused game facing you in the middle and the rest showing their spines either side, like a shelf. Moving turns the next game round to face you and the last one back to its spine. Boxes with their spine on top, such as SNES and N64 boxes, stand on end to show it.
- **UI size: small, medium or large**, in Settings, Interface: the menus, text and controls get smaller for a monitor on your desk, or larger for a handheld's small screen or a television across the room. It changes at once. The game and system cards keep their size.

### Changed

- **The settings are easier to find your way around.** The first page is a short list: Library, Systems, Emulators, Scraping, Appearance, Interface, Graphics and About, each showing what it's set to. Each system's own settings (its ROM folders, emulator, games view and models) are under Systems, the systems you have games for first. Anything running, such as a scan or a scrape, shows at the top while it runs. Problems in your config files are under About, on a wide page that scrolls instead of a dialog with small, cramped text. Scrape all missing metadata is on the Scraping page.
- **Start (Menu) in a system's games opens that system's settings**: its emulator, games view, sort and models. On the systems screen, and in Favourites, Recently played and All games, it still opens the main settings.
- **Larger controls along the bottom of the screen**: their buttons and words are a little bigger, to read more easily on a small screen such as the Steam Deck's.
- **The Console theme's PlayStation 3 looks like the original one**: its top curves from front to back as the real one's does, with the chrome strip along its front edge, the drive's chrome face with its slot, the flap, the vents in its end and PLAYSTATION 3 along its top. It no longer has a controller beside it.
- **The Console theme's PICO-8 card is PICO-8's logo, built from coloured cubes**: the sparkle of eight colours round a white cross, which turns round while it's focused. It replaces the cartridge.
- **The Console theme's Steam Deck looks like the real one**: its shape is taken from Valve's own drawings, with the grips curving out behind it, the bumpers and rounded triggers on its top corners and the four buttons on its back, and its sticks, trackpads, buttons, vents and ports where the real ones are. While it's focused it still wakes up, shows its library and plays a game, now pulling a trigger too.

### Removed

- **The FPS and VRAM display** under the clock is gone, with its setting in Graphics.

### Fixed

- **The ↑ and ↓ buttons on the Regions and Fallbacks pages work with a controller**: press right to reach them, then A to move a region or provider earlier or later. The list no longer jumps to the top when you move one or turn it on or off: it only scrolls if the row would go out of view.
- **No more game card passing through the Nintendo DS and 3DS** in the Console theme: when you focus either, it switches on and the stylus comes out to tap TOUCH TO START.

## 0.24.0 (2026-11-05)

### New

- **Button icons in the controls along the bottom**: each screen's controls show your controller's buttons (Xbox, PlayStation, Switch and Switch 2, GameCube, Steam Deck or Steam Controller) or your keyboard's keys, following whatever you pressed last, in your theme's colours. Settings, Button icons chooses one kind always, for when Steam shows your controller as an Xbox one.

## 0.23.0 (2026-11-05)

### New

- **Odyssey Launcher for Linux**: each release now has an AppImage beside the Windows zip, `OdysseyLauncher-<version>-linux-x86_64.AppImage`. Make it executable and run it: nothing else to install. It needs a 64-bit distribution with glibc 2.34 or later (Ubuntu 22.04, Linux Mint 21, Fedora 35, current Arch, or newer).
- **Check for updates works on Linux**: it downloads the new AppImage, checks it, puts it in place of yours (keeping its file name) and restarts the launcher with it. Tools that update AppImages, such as AppImageUpdate and Gear Lever, can update it too.
- **Manuals open on Linux**, as on Windows: a game's manual from its details screen, with its pages' thumbnails, turning, zooming and scrolling.
- **Videos play on Linux**, as on Windows: a game's video on its details screen and on a television's screen, and the videos on the Console theme's system cards. Arcade videos in H.264's 4:4:4 format, which Windows can't play, play on Linux, as do HEVC and VP9 videos.
- **Steam games are followed until you quit them on Linux**, as on Windows: a game's desktop shortcut made by Steam (Manage, Add desktop shortcut) in the Steam system's folder keeps the launcher on its running screen while Steam updates and runs the game, and brings it back when the game ends, instead of coming straight back.
- **Games started by a launcher script are followed until the game ends on Linux**, as on Windows: a `.sh` script or program that starts the emulator and exits no longer brings the launcher straight back.
- **USB drives and mounted shares in the file and folder pickers on Linux**: whatever your desktop has mounted (under `/run/media` or `/media`), and anything mounted under `/mnt`, such as a NAS's share.
- **The battery and the Wi-Fi signal in the status indicators on Linux**, top right, as on Windows. A controller's battery isn't mistaken for the computer's.
- **Restart, shut down and sleep from the power menu on Linux** (View), as on Windows. An option your system would ask a password for, such as when another user is logged in, isn't offered.
- **Emulators are found on their own on Linux**: a distribution's package, a Flatpak, or an AppImage in `~/Applications`, `~/.local/bin` or `~/bin`, with RetroArch's cores wherever RetroArch keeps them. Every system has its Linux emulators built in, under the same names as on Windows, so on Linux you no longer need to set each one up yourself. Settings, Emulators shows where each program was found.
- **Desktop shortcuts and scripts as games on Linux:** Desktop Apps, Ports and Steam take `.desktop` files (run as your desktop runs them), `.sh` scripts and AppImages.
- **An emulator's program can be a list of places to look** in your `emulators.toml`, the first that has it winning: a program name to find on your PATH, or a file name with a `*` for the newest match.

### Changed

- **A launch makes the emulator's working folder if it isn't there yet**, instead of refusing to start.

### Fixed

- **On Linux, a PlayStation Vita game Vita3K has installed starts straight away**, instead of being installed again on every launch: the launcher now looks where Vita3K keeps its games on Linux (its portable folder, the folder its settings name, or `~/.local/share/Vita3K`).
- **On Linux, ROM folders whose names differ only in case** (`snes` and `SNES`) are both scanned: they're separate folders there, and only the first was.
- **Black system cards and games on a computer without Vulkan**, such as a Linux virtual machine with no Vulkan driver: the launcher now draws them in their proper colours there too.

## 0.22.1 (2026-11-03)

### New

- **Super Famicom**, a system of its own for Japanese SNES games, shown in the tall box they came in, where SNES games keep the wide European and North American box. Put them in an `sfc` folder in your ROMs folder, as in ES-DE: they appear in the SNES's card. Every theme has a card for it: in Console, the Super Famicom.
- **Mega-CD, Sega CD and Mega-CD (JP)** are three systems, one for each region's box: European games in the PAL Mega-CD case, North American games in the Sega CD long box, and Japanese games in the CD jewel case. Each box is sized to ScreenScraper's scans for its region, so the whole front, back and spine show without cropping. Put your games in a `megacd`, `segacd` or `megacdjp` folder in your ROMs folder, as in ES-DE. They all appear in the Mega-CD's card. Every theme has a card for each: in Console, the Mega-CD on the Mega Drive as Europe, North America and Japan sold them.
- **Dreamcast (NA/JP)**, a second Dreamcast system for collections with North American or Japanese art, shown in the standard CD jewel case those games came in. Put those games in a `dreamcastnajp` folder in your ROMs folder: they appear in the Dreamcast's card, next to your other Dreamcast games, each in its own case. Its art is whatever your scraping regions pick, as for every system.
- **Grouped regional variants:** a regional variant such as Dreamcast (NA/JP) has no card of its own. Its games are in its console's card, sorted together with the others, each in its own box and labelled with its system. To give one variant its own card, press X on its console's card and set "Dreamcast (NA/JP) in this card" to No (set it to Yes to put it back); to give every variant its own card, turn off Settings, Look, Group regional variants. A console's card shows even when only its variant has games. Every theme has a card for Dreamcast (NA/JP) for when it's shown on its own: in Console, the Dreamcast with its orange swirl.
- **Grid with labels**, a new layout for systems and for games: the grid, with each system's name or each game's title under it, on up to two lines. Choose it in Settings, Look, Layout (Systems view or Games view), or for one system's games on its own page. Columns and rows work as they do for the grid.

### Changed

- Games in an `sfc` or `superfamicom` folder are now Super Famicom games, in the tall box. Their art, favourites and play history stay with SNES; to bring the art back, move its files from `media/snes` to `media/sfc`.
- Sega CD / Mega-CD is now three systems (see above). Games in a `segacd` folder are now Sega CD games, in the long box. Games in a `megacd` or `megacdjp` folder become Mega-CD or Mega-CD (JP) games: their art, favourites and play history stay with Sega CD. To bring the art back, move its files from `media/segacd` to `media/megacd` or `media/megacdjp`. If you set your own folders for Sega CD, its games stay Sega CD games until you move the European and Japanese ones to the new systems' folders.
- Dreamcast games show in the PAL Dreamcast case: deeper than a CD case, with the blue tray's "Dreamcast" band down its left side. It's sized to ScreenScraper's European scans, so their whole front, back and spine show without cropping. If your Dreamcast art is North American or Japanese, move those games to the new Dreamcast (NA/JP) system.
- The Console theme's DOS, Windows 3.x, Windows 9x and Windows cards are new, each a PC of its time whose monitor plays a game as a video when you focus it, in step with its keyboard, mouse and drives: DOS loads a helicopter game from a floppy, Windows 3.x opens a brick breaker from Program Manager, Windows 9x runs a racing game from its CD, and the Windows gaming PC's fans spin while it plays an adventure from the desktop. Before, those cards didn't move.
- The Console theme's Flash card plays smoothly. Its monitor shows the game as a video, in step with the mouse beside it: the loading bar filling, the title, PLAY clicked, the ship flown with the mouse and firing at each click, and the right-click menu. Before, it swapped a few still pictures in and out.
- The Console theme's PSP has the real PSP-1000's shape. Its ends are grips a little shorter than the middle, so it steps in at each corner: the clear L and R buttons sit in the top corners, the strap loop in the bottom left and the charging socket in the bottom right, and its back curves in towards the ends. Before, it was rounded like a bar of soap.

## 0.21.0 (2026-11-01)

### New

- **LaunchBox's Games DB** is a scraping provider, the first fallback after ScreenScraper. It needs no account: its database (about 110 MB) is downloaded the first time a scrape needs it, then checked for a newer one once a week. Its names and art follow your preferred regions, as ScreenScraper's do, and it has box backs, spines, logos, fan art and disc and cartridge art. Settings > Scraping > LaunchBox Games DB shows your copy and updates it.
- **PlayStation Vita**, run by Vita3K. A game Vita3K has installed boots by its title id, and a package or game folder it hasn't is installed first; ES-DE's `.psvita` files work too. Every theme has a card for it: in Console, a PS Vita playing a game on its screen.
- Emulator profiles can launch a game by its title id (`{title_id}`), and run games kept in an emulator's own storage (`installs` and `install_args`).

### Changed

- ScreenScraper's flat green placeholder images (box backs, mostly) are no longer saved: the next provider's art is used instead. Placeholders downloaded before stay; delete them and scrape the system again to replace them.
- The default scraping order is ScreenScraper, then LaunchBox, IGDB and SteamGridDB. If you chose your own fallbacks, add LaunchBox in Settings > Scraping > Fallbacks.
- Odyssey Launcher is released under the MIT licence, and the zip includes `LICENSE.txt`.

### Fixed

- Video memory grew by about 170 MB with each game launched after the first in a session. It's now given back every time.

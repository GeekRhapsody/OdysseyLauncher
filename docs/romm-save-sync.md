# Save sync with RomM: research notes

Working notes for syncing saves with a RomM server (milestone R2, [ROADMAP.md](ROADMAP.md#r2-romm-save-sync); built on 2026-12-13: the design as built is ARCHITECTURE.md A5 RomM, "Save sync", and RomM's answers as recorded are [romm-api.md](romm-api.md), "Save sync"). Written on 2026-12-13 from reading three sources, nothing run:

- **RomM 5.5.2**, the owner's server's version: its source at tag `5.5.2` (`backend/endpoints/saves.py`, `sync/`, `device/`, `memory_cards.py`, `play_sessions.py`) and the 5.5.0 release notes (6 December 2026). AGPL-3.0.
- **Romora** (github.com/ensapra/romora, commit `e3fc03c`, 11 December 2026): a Tauri launcher (Rust, Svelte, Kotlin) for Windows, Linux, macOS and Android, with two-way save sync with RomM. MIT: ideas and code can be reused, with its notice.
- **NeoStation** (github.com/misobadev/neostation-frontend, commit `33adeea`, 12 December 2026): a Flutter launcher for the same four, syncing saves, states and memory cards with its own paid cloud (NeoSync), RomM, Google Drive or a local folder. **GPL-3.0: ideas only, no code**, as this repository is MIT.

The design goes into ARCHITECTURE.md as it lands, as RomM's did ([romm-api.md](romm-api.md)). The Android side of both launchers is in [android-notes.md](android-notes.md).

## What RomM 5.5 offers

RomM 5.5.0 added save sync on the server. The older routes still work, with one catch (the last point).

- **Devices.** `POST /api/devices` registers one (`name`, `platform`, `client`, `client_version`, `hostname`, `sync_mode` `api`, `capabilities`; `allow_existing` returns the one with the same fingerprint) and returns its id. A device-bound client token implies its device. Scopes `devices.read`, `devices.write`.
- **Negotiation.** `POST /api/sync/negotiate` takes the device's saves (`rom_id`, `file_name`, `slot`, `emulator`, `content_hash`, `updated_at`, `file_size_bytes`), optionally `rom_ids` (the ROMs on the device, so downloads are offered only for those; never a deletion signal) and `emulators`. It answers a session id and one operation a save: `upload`, `download`, `conflict`, `delete` or `no_op`, with `save_id`, `server_content_hash`, `server_updated_at` and a `reason`. The client does them, then `POST /api/sync/sessions/{id}/complete` with counts, and its play sessions (`roms.user.write`, at most 100).
- **Slots.** Saves pair on `(rom_id, slot)`. A save with no slot is archival: never paired, always an upload. Slot-aware clients use `autosave` (NeoStation sends it so they see its saves, naming `lodordev/lodor` as one). An upload with a slot gets a time tag in its name (`Game [2026-12-13_10-00-00].srm`), so a client strips it coming back.
- **Channels and snapshots.** A slot's save is a channel with history: 10 snapshots kept (`SNAPSHOT_RETENTION`) besides the current and pinned ones. A device that pushes an outdated save makes a branch, kept 30 days, instead of overwriting. `/api/channels` and `/api/snapshots` list, pin and restore them.
- **Uploads.** `POST /api/saves` (multipart `saveFile`, optional `screenshotFile`) with `rom_id`, `emulator`, `emulator_version`, `core`, `core_version`, `slot`, `device_id`, `content_hash` (the device's copy, stored as what it last synced), `session_id`, `overwrite`, `autocleanup`. Scope `assets.write`.
- **Hashes.** `content_hash` is MD5, and for a zip the MD5 of its entries' hashes by sorted name, so the same files zipped again hash the same. States have one too from 5.5.0.
- **Conversion on download.** `GET /api/saves/{id}/content?core=…` (with `option`, `profile`, `companion`) converts a save for another core: DS, GBA, Mega Drive, 32X, Master System and Game Gear so far. `GET /api/saves/layouts` lists the layouts. `POST /api/saves/{id}/content` merges a save into a memory card or volume sent as `container`.
- **Memory cards** (`/api/memory-cards`): versioned card archives with an emulator, made for RomM's streaming containers. Worth checking for PCSX2's folder cards, which every game of a system shares.
- **Play sessions:** `POST /api/play-sessions`, also accepted by the sync session's `complete`. RomM has no total play time; the sessions are it.
- **RetroArch Cloud Sync** (`/api/sync/retroarch`, WebDAV): RetroArch can sync its saves and states with RomM by itself, with no launcher.
- **The catch:** a save or state a snapshot holds is never rewritten. The legacy route (`POST /api/saves?overwrite=true`, which Romora uses) answers 409 for one, RetroArch's WebDAV answers 423. **A client written against the old routes breaks once another client puts the save in a channel.** So the launcher should use negotiation and slots from the start.

## What Romora does

- **Where saves are:** each game's own folder, `<saves>/<platform>/<rom name>/`; files directly in it sync. Emulators are pointed there, or their files are bridged in and out around a game (`launcher/bridge.rs`).
- **Which way** (`sync.rs`, about 50 lines): it compares each side's SHA-1 with the one both had after the last sync (`.romora/sync.json`). If only one side changed, that side wins. If both did, a setting decides: newest (default), this device, RomM, or ask. RomM 5.5's negotiation now does this on the server.
- **Backups before every overwrite**, from either side: the last 5 a file, in `<saves>/.romora/backups/<rom id>/<file>/<time>-device|romm`, so they move with the folder. Writes go to a temporary file, then a rename. One sync at a time.
- **One save a game across formats:** `.sav`, `.srm`, `.saveram` and `.dsv` of one name are one save. The newest is used; the others go to the backups. It converts BizHawk's GBA layout (from the emulators' source), which RomM now does on the server.
- **Folder saves** (PSP `SAVEDATA`, 3DS titles, Wii NAND, ports' trees) travel as one zip a game, with each file's time stored inside: restoring puts a file back only when the zip's copy is newer. Limits: 4,000 files, 64 MB a file, 512 MB in all, 12 levels; links and unsafe names refused.
- **States aren't synced**, on purpose: one belongs to one emulator version.
- **Uses the legacy routes** (above), with no slot or device: the part not to copy.

## What NeoStation does

- **Saves stay where the emulator keeps them.** It reads RetroArch's config to find its save and state folders (Windows, Linux with Flatpak, Android), and the user points it at each standalone emulator's save folder, once a system and emulator, on every device. Nothing is redirected and there are no profiles.
- **What a save is** (`sync/engine/save_identity.dart`): its game (the system with aliases folded, and the ROM's name without extension; a Switch game's title id), its kind (save or state) and its suffix (`.srm`, `.state1`, `.state.auto`, `_1.mcd`). **Folders are never part of it**: `saves/Game.srm` and `saves/FCEUmm/Game.srm` are one save. A memory card every game of a system shares is a save of its own. Its own backup copies and RetroArch's thumbnails never are.
- **Links to RomM** by `rom_id`, recorded when a game is downloaded from RomM or matched by file name. A file two RomM ROMs claim isn't linked. An existing link is never overwritten, only logged when the server disagrees.
- **Its RomM sync** (`sync/providers/romm_provider.dart`, 4,300 lines, its comments naming the bugs they fix):
  - **A constant `emulator` value** (`neostation`) on every save it creates. RomM puts the value in the stored file's path, so a value that differs between devices makes two paths for one save, and devices fight over one row.
  - **The `autosave` slot** on every save it creates, for the pairing above; it strips the time tag coming back.
  - **Hashes, not times:** RetroArch rewrites `<game>.state.auto` on every exit when auto save state is on, bytes changed or not, so a file's time says nothing. It compares the hash it recorded at the last sync and the server's `content_hash`, and moves its record of the server's copy only when the server holds the same bytes.
  - **Before a launch it pulls** whatever the server has that's strictly newer, with a deadline. A download never writes over a local file that is newer and changed since the last sync.
  - **After a game it pushes**, and the session that just ended wins a conflict, but the server's copy is kept locally first ("kept copies", listed and restorable). **Background passes never settle a conflict**: they leave it for the post-game push, because only that one knows the local copy is the newer session.
  - **A save state's core** is read from its bytes (RetroArch's RZIP wrapper, the `RASTATE` container, the first bytes of its `MEM ` block: `FCS` for FCEUmm, `MST` for Mesen), so a state from another core never replaces a good one. RetroArch fails silently when it loads a state from another core.
- **Play time with RomM** (`services/romm_playtime_service.dart`): a finished session is queued locally and sent at the next sync, so none is lost offline. Pulling sums the ROM's sessions on the server minus the ones it pushed, which is time played on another device or in RomM's web player. Sessions under a few seconds are dropped (a failed launch). Sessions for a ROM the server no longer has are held, neither sent nor dropped.
- **Play time survives a crash** (`services/game/game_session_manager.dart`): a session's time is written as it goes and recovered after the OS kills the app.
- **Status a game:** no save, local only, cloud only, up to date, sync off for this game, quota full.

## NeoStation's Switch saves (read 2026-12-19 at commit `c6d2bc0`)

Read for the launcher's Switch save sync (ARCHITECTURE.md A5 RomM, "Save sync", `eden`, and "Title ids"). Ideas only, as before.

- **Where:** a folder the user picks per emulator, `nand/user/save` for Eden or Citron; a detector for Eden's and Citron's `[Data Storage]` exists but nothing calls it. No Ryujinx, nothing for the Switch 2.
- **The title id:** read at scan time from an NSP's ticket names, then its `.cnmt.xml`, then its NCAs' headers decrypted with Nintendo's header key written into its source (a legal risk, not taken here: the launcher reads the user's own `prod.keys`). An XCI's is 8 bytes at 0x118, which is the card's end-of-data address, not an id. Update and DLC ids are folded to the base game's. Kept locally; never sent to RomM.
- **The user folder:** `profiles.dat` is never read; a save is matched by its path containing the title id, so every user folder is taken, and the UUID folder above the title becomes part of the save's identity: two computers with different Eden users never pair.
- **What goes up:** each file of a title's save as a RomM save of its own, by its bare name (`emulator` `neostation`, `autosave`), no zip, no limits; one the device lacks comes back at the save folder's root, outside any title folder. Its own notes call it a known limit ("never pairs") and leave syncing the folder whole for later.
- **Lessons:** a save that's a folder travels as one zip of it, named so another computer can place it; the user's own folder is chosen on each computer; never the key in the source.

## NeoStation's Dolphin saves (read 2026-12-20 at commit `c6d2bc0`)

Read for R7 (ROADMAP.md, "R7: GameCube and Wii saves with RomM"). Ideas only, as before.

- **Nothing of Dolphin's own:** no GCI header, game code, region folder, NAND title folder, disc id, RomM `title_id` or `save_target`. A standalone emulator's saves come from a folder the user picks; a file is a game's when its name holds the ROM's name, which a `01-GALE-….gci` never does, so a GameCube or Wii save never reaches RomM (only its own cloud, file by file, as a folder's file of no game). RetroArch's Dolphin core's `User/` tree doesn't match either; its RetroArch states sync as any core's, checked by the `MEM` block's first bytes.
- **Raw cards** go up as ordinary files (it warns of "Dolphin's 16 MB memory card" as a large one); its shared cards are the PS2's and the Dreamcast's only.
- **Worth noting:** downloads wait while a launched game may still be open (the launcher's `Playing` does the same), and a user-picked folder with many or large files is questioned, in case it's the wrong one.

## Argosy's 3DS saves (read 2026-12-20 at commit `45d2ffb`)

Read for R8 (ROADMAP.md, "R8: 3DS saves with RomM"): Argosy is RomM's own Android client (`rommapp/argosy-launcher`). Ideas only, as before. NeoStation has no 3DS handling of its own that syncs with RomM.

- **The same unit as sigil's:** a title's `data/` and the extdata the low id derives (`N3dsExtdataUnitTest.kt`), one zip a game. Fantasy Life keeps all its progress in extdata, so a game whose `data/` alone travelled would lose it.
- **Where** (`SavePathRegistry.kt`): its built-in Azahar core's `<saves>/Azahar/sdmc/Nintendo 3DS`, RetroArch's old Citra core's `RetroArch/saves/Citra/sdmc/Nintendo 3DS`, and Lime3DS's. It takes ID0 and ID1 as it finds them (a real console's aren't zeros).
- **Lesson:** the root is the IDs that are there, not 32 zeros written in.

## Batocera's save sync (read 2026-12-21 at commit `847c1c575`)

batocera-emulationstation (MIT; ideas only, no code taken) syncs saves with RomM since #2363 (15 December 2026; not released yet), with fixes on 17 December. It needs RomM 5.5.

| | Batocera | Odyssey Launcher |
|---|---|---|
| Records | A JSON ledger a server, by ROM path: one fingerprint of a game's save and all its states together, the snapshot it holds, "launched" and "changed" marks | SQLite: each save and each state its own record, its MD5 on both sides at the last sync |
| Sends | One snapshot a game (`POST /api/snapshots`), saves and states together | Saves by `POST /api/saves`, states by `/api/snapshots` |
| Before a game | Up to 4 s: pulls, pushes what changed here, or asks | Up to 2 s: pulls or asks |
| After a game | Pushes; when another device got there first, the push is a branch, asked about at the next launch | Pushes; the session wins, the other save kept |
| A conflict's choices | The cloud's, this one, both (a channel of its own), or play without syncing; names the other device and date | This one or the server's, the other kept; or don't play |
| Finds saves | By RomM's `argosy-sigil` library (MPL-2.0) and rules of its own: also MAME's nvram and scores, Flycast, melonDS, mupen64plus, Cemu, Vita3K, RPCS3, Xenia, Ryujinx | Rules of our own |
| Its own copies | 5 a game | 5 a save |

**What we took** (R10):
1. A save missing here comes back before a launch (its 17 December fix), for saves of a single file.
2. The game is marked before it starts, so a crash or a power cut doesn't leave its save unsent.
3. A save RomM refuses doesn't stop the others.
4. An empty file is no save.
5. The conflict's question names the other device.

**Sharing an account with it:** its RetroArch saves have the emulator `libretro` and their core; several files go as one zip; standalone PPSSPP's and PCSX2's states go in the banks `ppsspp` and `pcsx2`, which here are RetroArch's cores'. All three are handled (docs/ARCHITECTURE.md A5, "Save sync"). From 2026-12-26 our saves go up as its do (the same section, "As Batocera does"). A Game Boy game with a clock on both sides and no record is still asked about even when the save is the same, as the two zips' clocks differ. RomM's sigil translates the saves whose files differ between cores ("Saves sigil translates").

**Checked again** (2026-12-27, commit `3aa5889`, and batocera.linux's core lists): a state is matched by its bank's name and slot, a save by nothing, not even its core. On the systems both have, two default cores have other names there, Beetle PSX and Beetle Saturn (now matched); Genesis Plus GX Wide keeps Batocera's own name, `genesisplusgx-wide`, so its states don't pass. Nothing has been tried on a real Batocera.

**Left for later:** asking before a hardcore save is replaced, keeping both saves of a conflict, telling a clock's change alone apart, syncing before a save-state picker opens, asking when a session replaced another device's auto state without loading it, and its other emulators (where sigil would be weighed against our rules).

## Avalon's save sync (seen 2026-12-27 on the owner's server)

Avalon is an Android launcher. Not its source: its own uploads, read with `GET` requests, and RomM 5.5.2's and batocera-emulationstation's source (`3aa5889`).

- **States** (27 December, 0.9.0-beta.33): in the `default` channel, the bank its core's libretro name, `emulator` `retroarch-<core>`. The launcher and Batocera pair states by bank and slot and never read their `emulator`, so they sync. After a change of core it sent the old core's file in the new core's bank, as the launcher did (docs/ARCHITECTURE.md A5, "A state's core").
- **States before that** (26 December): plain `POST /api/states`, in no channel, which neither reads.
- **Saves** (26 and 27 December): `POST /api/saves` with `emulator` `retroarch-mgba`, as RomM documents (the name is free-form). The list of saves doesn't say a save's core, so whether Avalon sends one isn't known. A negotiation offers only the `emulators` a client lists, and the launcher listed no `retroarch-<core>`; RomM's web player lists a ROM's saves whatever their name.
- **What the launcher did** (27 December, The Minish Cap): told of no save on RomM, it sent its older one after the game, with `overwrite=true`, and made it the channel's first snapshot, over Avalon's newer one, with nobody asked. Fixed the same day (docs/ARCHITECTURE.md A5, "Saves RomM doesn't offer"). The owner's test that day: saves went both ways between Avalon and the launcher, and so did states.

## Lessons, merged

1. **Talk to RomM 5.5's sync API**: register a device, negotiate, upload with the `autosave` slot, a constant `emulator` value and `device_id`/`content_hash`, then complete the session. Not the legacy routes.
2. **Compare MD5s, never times**, against a record of what each save was at the last sync, kept per device. Send RomM the hash it uses: MD5, and for a zip its entries' hashes.
3. **Keep a copy before anything is replaced**, from either side, where the saves are, a few a file, with a way to restore them.
4. **Pull before a launch, push after it**, and let only the push after a game settle a conflict in the local copy's favour. A start-up or background pass pulls what's strictly newer and pushes what only changed here, and leaves the rest.
5. **A save's identity is game, kind and suffix**, not its folder: it keeps working when a core's subfolder or a profile's folder changes.
6. **Folder saves travel as one zip a game**, with file times inside and limits, restoring only newer files.
7. **States: off by default.** If they're synced, check a state's core from its bytes before replacing one.
8. **Play sessions go to RomM** through a local queue, and come back as time played elsewhere.
9. **Let RomM convert** saves between cores where it can, rather than converters of our own.

## How it would fit the launcher

Saves are already where the launcher puts them: `<save root>/<profile>/<system>/` (A5 Profiles), with RetroArch's `.srm`, `.rtc` and states named after the game; MAME's and Mednafen's files; Dolphin's memory card folders and the Wii's NAND; PCSX2's folder cards (`Folder1.ps2`, `Folder2.ps2`, every game's) or a card per game; the storages' save parts (the Switch's `user/save/`, PPSSPP's `PSP/SAVEDATA/`…); and PC games' copies by Ludusavi's entry. That's simpler than either launcher's job: nothing has to be found.

A sketch, to decide in R2:

- **Core:** `Romm/RommSaves` (negotiate, upload, download, complete) on `RommClient`, through the `romm` gate and `Redactor`. A save kind's rules (which files of a profile's system folder are which game's, which are shared, which go zipped) go beside `ProfileSaves`' kinds.
- **The records** (the device id; each save's MD5 at the last sync and the server's `updated_at`) go in `userdata.db`, a new migration: they can't be rebuilt.
- **When:** before a launch (a pull with a short limit: an offline or slow server never holds a launch up; performance is the headline), after the game (a push), and after start-up's warm-up (a pass over the games with saves). Never on the main thread, and never in a bench.
- **Backups:** `<save root>/<profile>/.odyssey-backups/` or similar, so they move with the saves, a few a file.
- **Without profiles,** the emulators' own folders are the saves, and syncing them means writing into folders the launcher doesn't own while the emulator may be open. R2 could require profiles, or sync the first profile's copy only.

## Questions for the owner

Answered on 2026-12-13: [ROADMAP.md, R2, "Settled"](ROADMAP.md#r2-romm-save-sync). In short: a profile links its own RomM account (pairing, or username and password to a token, never stored); profiles are required; saves only (states later, as a milestone of their own); per-game saves and PSP's folders, not shared cards; PC games are R3, straight after, making a Windows game's RomM entry when needed; pull before a launch (2 s at most), push after it, passes after start-up and when the server is back; a conflict asked before a launch, with the other copy kept; never deleting; play sessions queued.

## Other improvements this comparison suggests

Not part of R2 unless the owner says so:

- **Play time that survives a crash:** a session left open is counted now as a play with no time (A4). Writing its time every minute or so, as NeoStation does, would keep most of it.
- **Play sessions to and from RomM:** cheap once R2 has the device and the sync session.
- **A save's status on its details screen:** on this device only, on RomM only, up to date.
- **A system's or game's "don't sync"**, as NeoStation has.
- **Linking by file name refuses a name two RomM ROMs share** (NeoStation's rule): check that the scraper's and "Save to RomM"'s fallback to a ROM with the same file name does the same.

# RomM's API, as the launcher uses it

Working notes for the RomM integration (decided 2026-12-08: remote games beside local ones, download then launch; the design goes into ARCHITECTURE.md as it lands). Checked on 2026-12-08 against the owner's server (RomM 5.5.2, 16 platforms, 1,846 ROMs) with a read-only client token, and against rommapp/romm's `master` (generated TypeScript models, backend, nginx template). The raw responses are in `artifacts/romm/` (gitignored: they contain RomM's ScreenScraper credentials, below).

## Server and sign-in

- **Reachable and its version:** `GET /api/heartbeat`, no auth. `SYSTEM.VERSION` is `"5.5.2"`. Its other sections are `METADATA_SOURCES`, `FILESYSTEM`, `EMULATION`, `FRONTEND`, `OIDC`, `NOTIFICATIONS`, `DEVICE_INSTALL`, `CONVERTO`, `SAVE_SYNC`, `ROM_PATCHER` and `TASKS`. The launcher requires 5.0 or later. `GET /openapi.json` is open too, about 690 KB.
- **Client API tokens:** `Authorization: Bearer rmm_<64 hex>`. Made in RomM under Administration > Client API Tokens with a name, an optional expiry and scopes (a subset of the user's). Shown once; up to 25 a user; a password change doesn't revoke them. The launcher needs `platforms.read` and `roms.read`; art needs none (below).
- **Pairing:** in RomM, the token's owner calls `POST /api/client-tokens/{id}/pair`, which returns `{ code, expires_in }` (8 characters from `ABCDEFGHJKMNPQRSTUVWXYZ23456789`, shown as `3F8N-5FKA`; 60 seconds in RomM's current source; single use; the exchange drops dashes and makes letters capitals). The launcher sends `POST /api/client-tokens/exchange` with `{ "code": "…" }`; the OpenAPI document gives it no security. It gets back `ClientTokenCreateSchema`: `id` (int), `name`, `scopes`, `expires_at`, `last_used_at`, `created_at`, `user_id`, `device_id`, and `raw_token`, the secret. The exchange gives the token a new secret: its previous one stops working. Keep `id`: `DELETE /api/client-tokens/{id}` revokes it, which a token may do to itself.
- **No sign-in:** `/api/roms`, `/api/platforms` and `/content/` answer 401.

## Platforms → systems

`GET /api/platforms` (scope `platforms.read`; `updated_after` optional) returns an array.

- **Fields:** `id`, `slug`, `fs_slug`, `name`, `display_name`, `custom_name`, `rom_count`, `fs_size_bytes`, `updated_at`, `missing_from_fs`, `igdb_id`, `ss_id`, `launchbox_id`, and others.
- **`fs_slug` is the platform's folder as named on disk**, such as `"Sony PlayStation 2"` or `"Sega Dreamcast"`. It's not a slug, so it's useless for matching. Match on **`slug`** instead (RomM's own: `ps2`, `dc`, `sms`, `lynx`, `sega32`, `win3x`), against our ids and aliases.
- **Mapping test on the owner's 16 platforms,** in the order slug or alias, then IGDB id, then ScreenScraper id, a step whose answer is ambiguous falling through to the next:
  - by slug or alias: 9 (`dc` is `dreamcast`'s alias, `sms` is `mastersystem`'s);
  - by IGDB id: 3 (`lynx` is `atarilynx`, `neo-geo-pocket` is `ngp`, `neo-geo-pocket-color` is `ngpc`);
  - by ScreenScraper id: `win3x` is `windows3x`;
  - `sega32`: IGDB 30 is ambiguous, then ScreenScraper 19 makes it `sega32x`;
  - `gp32` was unmapped: we had no GP32 system. It's the built-in `gp32` from 2026-12-09, and RomM's Browser platform (added on the server since, IGDB 82, folder "Adobe Flash") is our `flash` by IGDB id.
- **Every platform RomM knows** (its 5.5.2 slug list, 473, with its IGDB and ScreenScraper tables), cross-referenced on 2026-12-09: 166 match a built-in system. Nine more matched none until their slugs became aliases (`atari-xegs`, `dragon-32-slash-64`, `thomson-mo5`, `thomson-to`, `win`, `win9x`, `apple-iigs`, `zx-spectrum-next`, `handheld-electronic-lcd`, `msx2plus`): their ids fit two systems, disagree with ours, or are missing. Built-in systems RomM has no platform for: AGS, ChaiLove, Lutro, Solarus, LowRes NX, Vircon32, Ports, Quake, MESS, Super Game Boy, Future and Visual Pinball, the CPS boards and the arcade groups (RomM's Arcade), and those sharing a platform with another system (Desktop Apps, Mega-CD, MSX1, IBM PC, Thomson TO8, Tano Dragon). RomM's console and handheld platforms with no system here include Xbox One and Series X/S, Magnavox Odyssey, Ouya, Nuon, Casio Loopy, Sega Pico, Playdate, Evercade and Gizmondo.
- **The Sega Pico and the PET** (built-in from 2026-12-13): RomM's `sega-pico` and `cpet` are our `segapico` and `pet` by IGDB id (339, 90). RomM's `pico` is PICO-8 (ScreenScraper 234, our `pico8`), so the Sega Pico's id isn't Batocera's `pico`, which would take RomM's PICO-8 games by slug.
- **Bug in our defaults:** `intellivision` has `igdb_platforms = [30]`, which is the 32X's (RomM's 32X says 30). Intellivision is IGDB's 67. A fix of its own.
- **Regional variants** shared their system's ids, so an ambiguous IGDB or ScreenScraper id preferred the one candidate without a built-in `group`. They're gone since 2026-12-09 (ARCHITECTURE.md A5, "Regions"): a game's region gives it its box, not its system.

## ROMs

`GET /api/roms` (scope `roms.read`) returns a page: `items`, `total` (with `with_total=true`), `limit`, `offset`, `char_index`, and `rom_id_index`, the ids of every ROM matching the query, all 1,846 here.

- **List lean, then fetch files only where needed.** `files[]` is 80% `archive_members`: one 1 GB DOS zip lists 5,685 members, about 1 MB of JSON.
  - 1,000 ROMs `with_files=true`: 17.7 MB, 7.5 s.
  - `with_files=false`: 3.9 MB, 2.0 s.
  - `with_files=false&with_provider_metadata=true`, gzip: 2.3 MB, 2.5 s.
  - So the sync lists every page `with_files=false&with_provider_metadata=true` (gzip), then asks for `files` only for `has_multiple_files` ROMs (`rom_ids=…&with_files=true`): 26 of 1,000 here. It asks for 10 at a time (`RommClient.FilesPerRequest`), each request allowed 5 minutes: 500 at once, then 50, of the owner's 74 multi-file ROMs took their server (RomM 5.5.2, 19,651 games) longer than the default 30 s, five times running (2026-12-11).
- **Deletions:** `rom_id_index` lists every id the query matches, so one listing finds the deleted ones. There are no tombstones.
- **Paths:**
  - `full_path`: `roms/<platform folder>/<rel path>`, where `rel path` is the predicted `rel_path`. The owner's library is laid out as `roms/<platform>/`.
  - A single file: `fs_path = "roms/Microsoft MS-DOS"`, `fs_name = "3 Skulls of the Toltecs (1996).zip"`.
  - A multi-disc folder: `fs_name` is the folder, and `files` has the `.chd` discs and an `.m3u`, all `is_top_level`.
- **RomM indexes ES-DE's media folders as games.** It lists a 32X "game" called `videos` (MP4 files), a GP32 `images` and a Windows 3.x `manuals`. A remote ROM is shown only if its predicted file passes the system's extensions **and** its `exclude` globs (`[scanning] exclude`), as a scan of the downloaded file would.
- **Fields the launcher reads:**
  - Ids: `id`, `platform_id`, `platform_slug`, `ss_id`, `igdb_id`, `launchbox_id`, `sgdb_id`.
  - Files: `fs_name`, `fs_size_bytes`, `full_path`, `has_simple_single_file`, `has_nested_single_file`, `has_multiple_files`, `missing_from_fs`, `is_unidentified`.
  - Hashes: `crc_hash`, `md5_hash`, `sha1_hash` (for multi-file ROMs, per file).
  - `name`, `summary`.
  - `regions` (2026-12-09): RomM's regions for the ROM, as its scan found them: ScreenScraper's codes (`jp`, `us`, `eu`) on some ROMs and No-Intro's names (`Japan`, `USA`, `Europe`, `World`, and tags such as `Unlicensed`) on others, mostly from the file name's tags. The owner's server (1,000 ROMs): Saturn 21 `jp`, 47 `us`, 46 `eu`, 5 `USA`; Dreamcast 18 `jp`, 30 `us`, 53 `eu`. A remote game's region is its file name's tag, else these (`RegionCodes` reads both forms). The catalogue keeps a ROM's JSON as it was synced, so a ROM synced before 2026-12-09 has no `regions` until RomM changes it.
  - `updated_at`: ISO 8601 with an offset, such as `2026-08-23T23:59:45+00:00`.
  - `metadatum`:
    - `genres`;
    - `companies`, which holds developer and publisher mixed: `developers` and `publishers` were empty for all 1,000;
    - `player_count` (`"1"`, `"1-2"`, `"4+"`);
    - `first_release_date` (Unix ms; 20 of 1,000 null);
    - `average_rating`, **0 to 100**.
- **Never read `url_cover`, `url_manual` or the provider blobs' `*_url` values.** RomM writes ScreenScraper media URLs carrying RomM's own developer id and password in plain text. The launcher's JSON types simply have no such properties, so the values are never kept, logged or saved, and test fixtures must strip them.

## Art

**Served by nginx at `/assets/romm/resources/<path>` without auth** (200 with no token). That URL prefix comes back in different forms:
- `path_cover_large` and `path_cover_small` already include it and end in `?ts=2026-08-23 23:59:45`, a cache-buster with a space, so encode it.
- `merged_screenshots` entries include it.
- `path_manual`, `path_video` and the provider blobs' `*_path` values are relative (`roms/15/1436/manual/1436.pdf`) and need it prepended.

| Our kind | RomM field | Owner's server, of 1,000 | Example size |
|---|---|---|---|
| cover | `ss_metadata` or `launchbox_metadata` `.box2d_path` (the box's front); never `path_cover_large` (`cover/big.png`, 517×680), RomM's cover art, which its `cover_priority` may make a 3D box or a mix image | 955 (`box2d_path`; 982 had cover art) | 600 KB PNG |
| screenshot | `merged_screenshots[0]` | 997 | |
| back | `ss_metadata` or `launchbox_metadata` `.box2d_back_path` | 407 | 800 KB PNG |
| spine | `.box2d_side_path` | 0 (not in the server's `scan.media`) | |
| label | `.physical_path` | 418 | |
| logo | `.logo_path` | 0 | |
| hero | `.fanart_path` | 0 | |
| manual | `path_manual` (PDF; may be `.md` or `.txt`, skipped) | 649 | 5 MB |
| video | `path_video` | 495 | 2 MB |

Checked 2026-12-09 by the launcher's RomM provider: 97 Atari 5200 games' covers and screenshots fetched without a token, `path_cover_large`'s `?ts=` with its space sent encoded (`%20`).

What's missing on the owner's server is RomM's `scan.media` setting, not RomM's ability: adding `box2d_side`, `logo` and `fanart`, then an "Update Metadata" scan, fills them. A first art sync of this library is large, about 1.1 GB of covers alone, so it runs as a low-priority job card.

## Downloads

- `GET /api/roms/{id}/content/{file_name}?file_ids=<file id>` (scope `roms.read`; HEAD too). The file name is URL-encoded.
- **Checked on a 3,335-byte game:**
  - HEAD gives `Content-Length`, `Accept-Ranges: bytes`, `ETag` and `Last-Modified`.
  - `Range: bytes=0-99` answers 206 with `Content-Range: bytes 0-99/3335`; `Range: bytes=100-` answers 206 with the rest.
  - So a resume sends `Range` with `If-Range: <ETag>`, and a changed file starts again.
- **Checked 2026-12-09, downloading for real:**
  - Without `file_ids`, a single-file ROM comes back as the file itself (nginx serves it; no redirect reaches the client). With `file_ids=<one id>`, a file of a folder ROM comes back alone, as it is: a 530 MB 3DO game in three files (two CHDs and an `.m3u`) arrived that way, stopped after 4 s and resumed from its part.
  - **RomM's hashes of an archive are of what's inside it, not of the archive.** Kaboom!'s zip (3,335 bytes, SHA-1 `a2aec6ff…`) has RomM's `sha1_hash` `a80f876a…`, the SHA-1 of the `.a52` inside. RomM's source (`roms_handler.py`, `archives.py`) hashes a zip, tar, gzip, bzip2, xz or 7-Zip by its largest file (by libmagic's type, a RAR by its name), and the ROM-level hash of a single archive spans all its files. Anything else, a CHD included, is hashed as it is. So a download checks the hash only of a file that isn't an archive.
- The bulk zip (`GET /api/roms/download?rom_ids=…`, made on the fly) isn't used: it can't be resumed or checked file by file.

## Syncing (checked 2026-12-08)

- `GET /api/roms?limit=1&with_rom_id_index=true` lists every ROM's id in `rom_id_index`: 6 KB and 0.1 s for 2,618 ROMs. It's what finds the ones deleted. With a filter such as `updated_after`, it lists only the ids that match, so it's asked without one.
- `updated_after` (ISO 8601, URL-encoded) works: only ROMs changed after it come back. A sync asks a second before the catalogue's newest `updated_at`, so a change in that same second isn't missed.
- The owner's server: 2,618 ROMs on 20 platforms synced in 13.4 s the first time, 0.3 s the next.
- Among them, besides ES-DE's media folders, RomM listed a NAS's thumbnail folder (`.@__thumb`) and 7 ROMs it had lost (`missing_from_fs`). Neither becomes a game.

## Writing (checked 2026-12-09 against RomM 5.5.2's source)

Every write needs the token's `roms.write` scope; a token without it gets 403.

- **`PUT /api/roms/{id}`**, a multipart form. Only the fields sent change: `name`, `summary`, `raw_manual_metadata` (a JSON string; it replaces the ROM's `manual_metadata` whole, so send it merged with `GET /api/roms/{id}`'s), the provider ids, `fs_name` (renames the file: never sent), and `artwork`, an image file (PNG, JPEG, WebP, GIF or JPEG XL, sniffed by libmagic) that becomes the cover and locks it from the providers.
- **`manual_metadata`** has `genres`, `franchises`, `companies`, `publishers`, `developers`, `game_modes`, `age_ratings`, `first_release_date` (Unix **ms**), `youtube_video_id` and `alternative_names`, and wins over every provider in `metadatum`. No player count or rating: those come from the providers only.
- **`POST /api/roms/{id}/manuals`**, header `x-upload-filename`, a multipart part named the same: a `.pdf`, `.md` or `.txt`, stored as `<rom id><ext>`, replacing the last one, and locked.
- **`POST /api/roms/{id}/screenshots`** saves into the ROM's own folder and turns a single-file ROM into a folder of its own first (moving its file), so its path changes. Not used.
- **`POST /api/roms/physical`**, JSON `{ "platform_id", "name" }`: a game with no file (`is_physical`, `fs_size_bytes` 0, under the platform's folder's `physical` path), matched with RomM's providers by the name before it answers (slow; 3.7 s for a name they didn't know, R3's check, below). 409 when the platform has that name already. Any platform takes one; RomM's Windows platform is `win` (Windows' alias from 2026-12-09: its IGDB id 6 and ScreenScraper id 138 are Desktop Apps' and Steam's too, so nothing else matches it), Steam's `steam`.
- **Logos, spines, videos and the other media types** (`MetadataMediaType`: bezel, box2d, box2d_back, box2d_side, box3d, miximage, physical, screenshot, title_screen, marquee, logo, fanart, video, manual) are stored only by RomM itself, downloaded from its scrapers' URLs into `resources/roms/<platform id>/<rom id>/<type>/`. `PUT /api/roms/{id}`'s `raw_<provider>_metadata` can't add one: `confine_provider_media` drops a path outside those folders and any media URL the stored provider data doesn't already hold. A user's gallery screenshot (`POST /api/screenshots?rom_id=`, scope `assets.write`) is private to that user, not the game's. Checked against 5.5.2 and `master` (8 commits on, no endpoint changed), 2026-12-09.
- **Uploading a ROM** (`/api/roms/upload/start`, chunks, `/complete`) puts a file in the platform's folder; it's a game only after a scan. Not used: saving never uploads a game's file.

## Firmware (checked 2026-12-13, F1)

Read from rommapp/romm's `master` (`backend/endpoints/firmware.py`, `endpoints/responses/firmware.py`, `models/firmware.py`, `handler/filesystem/firmware_handler.py`) and checked against the owner's server (RomM 5.5.2, 60 firmware files on 9 platforms: Amiga, Dreamcast, Game Boy, Game Boy Color, GBA, PlayStation, PlayStation 2, Saturn, Mega-CD) with `odyssey-scrape romm firmware` (read-only; the raw answers in `artifacts/romm/firmware/`, gitignored; a trimmed copy is the tests' `Romm/Fixtures/firmware.json`).

- **`GET /api/firmware`** (scope `firmware.read`; `platform_id` and `missing` optional): one plain array, unpaged. Firmware of platforms hidden from the caller is left out. `GET /api/firmware/{id}` is one; `/api/firmware/identifiers` the ids.
- **An item:** `id`, `platform_id`, `file_name`, `file_name_no_tags`, `file_name_no_ext`, `file_extension`, `file_path` (relative to the library: `bios/Sega Saturn`, RomM's default layout `bios/{platform}`), `file_size_bytes`, `full_path`, `is_verified`, `crc_hash`, `md5_hash`, `sha1_hash`, `missing_from_fs`, `created_at`, `updated_at`; none null. The hashes are of the whole file as stored, a zip's of the zip (unlike a ROM's).
- **`is_verified`** is RomM's own check: the file's name and size and a hash against its `known_bios_files.json` (377 entries on 53 platforms, AGPL-3.0, no stated source), or its size and MD5 or SHA-1 against any entry. It misses real dumps: the owner's `SCPH30004R.bin` (a PS2 BIOS) and several Kickstarts are unverified. So the launcher matches RomM's files against its own list, and uses this only where its list has no hash.
- **A platform** (`GET /api/platforms`) carries `firmware` (its items) and `firmware_count`.
- **Downloads:** `GET /api/firmware/{id}/content/{file_name}` (HEAD too; the name in the path changes nothing), streamed by FastAPI (Starlette's `FileResponse`), not nginx. Checked on a 256-byte file: HEAD gives `Content-Length`, `Accept-Ranges: bytes`, a quoted `ETag` and `Last-Modified`; `Range: bytes=0-99` answers 206 with `Content-Range: bytes 0-99/256`; `Range: bytes=100-` with `If-Range: <ETag>` answers 206 with the other 156 bytes. A range past the end answers 416. So a download resumes as a ROM's does.
- **Not used:** `POST /api/firmware` (an upload, `firmware.write`) and `POST /api/firmware/delete`.

## Save sync (checked 2026-12-13, R2)

Checked against the owner's server (RomM 5.5.2) with the launcher's token through `odyssey-scrape romm probe` (one raw request, the token masked), on a ROM nobody plays (Game Boy, Amida (Japan), id 17871), with made-up bytes, two test devices and two test play sessions, all deleted afterwards (channels, saves, play sessions, devices; a device's sync sessions go with it). Read with RomM's source at tag `5.5.2` (`endpoints/sync/__init__.py`, `saves.py`, `device/`, `play_sessions.py`, `channels.py`, `client_tokens.py`, `auth.py`, `handler/filesystem/assets_handler.py`). The raw answers are in `artifacts/romm/saves/` (gitignored: `/api/users/me` carries the account's email); trimmed copies, ids and names replaced, are the tests' `Romm/Fixtures/saves/`.

- **A profile's account.**
  - `GET /api/users/me` (scope `me.read`): `id`, `username`, and the account's email, role and scopes (only `id` and `username` are read).
  - Pairing (R1) works for any user: a token made in RomM as that user, with the scopes below, paired with its code.
  - **A username and password make a client token** (from the source; the owner's own run confirms it, as signing in with a password wasn't tried here): `POST /api/token`, a form with `grant_type=password`, `username`, `password` and `scope` (space-separated; each must be the user's, else 403 "Insufficient scope"), answers `access_token` (a JWT, `OAUTH_ACCESS_TOKEN_EXPIRE_SECONDS`), `refresh_token` and their lifetimes; a wrong username or password is 401. Then `POST /api/client-tokens` with that access token as the bearer (it needs `me.write`, and a token not bound to a device) and `{ "name", "scopes", "expires_in": null }` answers 201 with the pairing exchange's shape (`id`, `raw_token`, `user_id`…). At most 25 tokens a user. So the password and the access token are used once and never kept, and no refresh token is either.
  - Scopes a profile's token needs: `me.read`, `assets.read`, `assets.write`, `devices.read`, `devices.write`, `roms.user.read`, `roms.user.write` (`RommClient.ProfileScopes`). `DELETE /api/client-tokens/{id}` revokes one; a token may revoke itself.
- **Devices.** `POST /api/devices` (`devices.write`) with `name`, `platform`, `client`, `client_version`, `hostname`, `sync_mode: "api"`, `allow_existing: true` answers 201 `{ device_id, name, created_at }` for a new one, and 200 with the same `device_id` when the user has one with that **hostname and platform** (no MAC sent). So two user folders on one machine need different hostnames: the launcher's is the machine's name and a hash of its data folder. RomM's web player uses a UUID. `DELETE /api/devices/{id}` deletes one, with its sync sessions and device-bound tokens.
- **Negotiation.** `POST /api/sync/negotiate` (`assets.read`, `devices.read`) with `device_id`, `saves` (`rom_id`, `file_name`, `slot`, `emulator`, `content_hash`, `updated_at`, `file_size_bytes`), `rom_ids` and `emulators` answers `session_id`, `operations` and totals. Every negotiation opens a sync session, completed or left for RomM's cleanup. Each operation has `action`, `rom_id`, `save_id`, `file_name` (the server's, with its tag), `slot`, `emulator`, `reason`, `server_updated_at` and `server_content_hash`. Seen: `upload` ("Save exists on client but not on server"), `download` ("Save exists on server but not on client"), `no_op` ("Content is identical").
  - **RomM's `action` is decided by times** when the device has no record of the slot's current save ("no sync history"). Device B changed a save from the same base as A after A had uploaded its own change: negotiating with a later `updated_at` it was told `upload` ("Client save is newer (no sync history)"), which would have replaced A's; with an earlier one, `download`. A device also has no record of a version another device uploaded, so this is the common case. **The launcher decides from its own MD5s** against what each side was at its last sync, and reads only the server's side of an operation (`save_id`, `server_content_hash`, `file_name`; and `server_updated_at`, only to show when it changed in a conflict's question).
- **Uploads.** `POST /api/saves?rom_id=&slot=&emulator=&device_id=&content_hash=&session_id=[&overwrite=true]` (`assets.write`), the file as multipart `saveFile`, answers the save: `id`, `channel_id`, `content_hash`, `file_name` with a time tag (`Amida (Japan) [2026-12-13_22-08-14-872].srm`), `file_path` (`users/<hex>/saves/<platform folder>/<rom id>/<emulator>`: the emulator names a folder, so it's the same on every device), `slot`, `emulator`, `origin_device_id` and `device_syncs`. A slot's first upload makes a channel; each later one adds a version to it (7, 8 and 11 kept). An upload from a device whose last sync of the slot isn't the current version is **409, "Slot has a newer save since your last sync"**, unless `overwrite=true`, which adds a version anyway (the earlier ones kept in the channel).
- **Hashes.** A file's `content_hash` is its MD5. A zip's is RomM's `hash_zip_contents`: the MD5 of `"<name>:<md5>"` lines, one per file entry (folders left out), sorted by name, joined by `\n`. Checked: a three-file PSP-style zip uploaded without a hash got the one the launcher works out (`SaveHash`). `file_name_no_tags` strips every tag, `(Japan)` too, so the launcher strips only the time tag.
- **Downloads.** `GET /api/saves/{id}/content?device_id=&session_id=` (`assets.read`) is the file as stored (`application/octet-stream`, a quoted `ETag`, `Content-Disposition` with the tagged name), recorded as synced to the device.
- **Completing.** `POST /api/sync/sessions/{id}/complete` (`devices.write`) with `operations_completed`, `operations_failed` and optionally `play_sessions` (at most 100; needs `roms.user.write`) answers the session (`status` `COMPLETED`) and `play_session_ingest`.
- **Play sessions.** `POST /api/play-sessions` (`roms.user.write`) with `device_id` and `sessions` (`rom_id`, `save_slot`, `start_time`, `end_time`, `duration_ms`) answers a result each, `created` with its id or `duplicate` for one sent before (same device, ROM and times), so a queue may send one again. `GET /api/play-sessions?rom_id=&device_id=` (`roms.user.read`, plus `devices.read` for another device's) is a plain array, 50 by default (`limit` up to 1,000), or every match with `start_after`; times come back without an offset, in UTC. `DELETE /api/play-sessions/{id}` deletes one.
- **Deleting** (the probe's clean-up only; a sync never deletes): `POST /api/saves/delete` `{ "saves": [ids] }` is 409 for a save in a channel; `DELETE /api/channels/{id}` first leaves its saves as plain ones (`channel_id` null), which then delete. `GET /api/channels` needs `rom_file_id` for a game that isn't physical.
- **RomM's web player's saves** (from RomM 5.5.2's source, 2026-12-14, after the owner's report that one never came back): EmulatorJS pushes a snapshot into the slot's channel (`autosave` files under `default`) with `emulator` and `core` both its core's name (`window.EJS_core`: `mgba`, `snes9x`, libretro's names). A negotiation's `emulators` keeps only the saves written by one of them (`s.emulator in emulators`, and for a channel's current `may_load`: by `core` when the client lists `cores` and the save names one, else by `emulator`, case-insensitive). So a client asking for `retroarch` alone never sees the web player's save, and is offered its own older one in the slot. The launcher asks for each RetroArch game's core too (`RommSaveSync.LibretroCore`).
  - **An upload becomes the slot's current only if the current may load for the uploader** (`hold_legacy_upload`: `may_load(current, [emulator], [core])`). An upload with `emulator=retroarch` and no `core`, after the web player's `mgba` save, is stored as a plain version and never the channel's current, and a negotiation, which reports the channel's current once there is one, then offers the web player's older save. So a RetroArch upload sends `core` (the same name), and becomes the current.
- **How many versions RomM keeps** (5.5.2's source; environment variables of the RomM server, the owner's to set): `SNAPSHOT_RETENTION` (default 10) snapshots in each slot's channel, the current included, pinned ones not counted, pruned after each snapshot written (an upload that becomes the current is one); `MAX_SAVES_PER_SLOT` (default 50; 0 for no cap) plain versions in a slot, those no snapshot holds, pruned at each upload; an upload's `autocleanup=true&autocleanup_limit=<n>` asks for fewer of those (at most `MAX_AUTOCLEANUP_LIMIT`, default 100); `SNAPSHOT_BRANCH_LIFETIME_DAYS` (default 30) for a branch a stale push left, dropped by a scheduled task. The launcher keeps 5 of each save itself.
- **Not used:** RomM's `delete` operation (a sync never deletes), `restore_unlisted`, conversion on download (`core`), pinning, and RetroArch's own WebDAV sync. Snapshots carry savestates (R4: "Savestates" below); a save goes up through `POST /api/saves`, which makes the channel's snapshot itself.

## PC games' saves (checked 2026-12-14, R3)

Checked against the owner's server (RomM 5.5.2) with the launcher's device token through `odyssey-scrape romm probe`, on a made-up file-less game, "Odyssey R3 Test Game", on the `win` platform, with made-up zips and two test devices, all deleted afterwards (the game, its channel, a play session, the devices). Read with RomM's source at tag `5.5.2` (`endpoints/saves.py`, `sync/__init__.py`, `channels.py`, `roms/__init__.py`, `handler/scan_handler.py`, `handler/database/roms_handler.py`, `handler/filesystem/assets_handler.py`). The raw answers are in `artifacts/romm/pc/` (gitignored); a trimmed copy of the add's answer, the id, platform and name replaced, is the tests' `Romm/Fixtures/roms_physical.json`.

- **Platforms:** `win` (id 24) holds the owner's Windows games, five, every one file-less (from "Save to RomM"); there's no `steam` platform.
- **Scopes:** the device's token has `roms.write`, which adding a game needs; a profile's token (`RommClient.ProfileScopes`) hasn't.
- **Adding a game** (`POST /api/roms/physical`, JSON `{ "platform_id", "name" }`; also `upc` and `metadata_sources`, not used) answered 200 in 3.7 s for a name RomM's providers didn't know: `is_physical`, `fs_path` `roms/Windows/.physical` (a path that never exists on disk), `fs_size_bytes` 0, `missing_from_fs` false. The same name again is 409, `"'<name>' has already been added to this platform"`.
- **Saves on a file-less game work as on any other:** an upload checks only that the user can see the ROM, and a negotiation pairs saves by `(rom_id, slot)`, never by a file. A three-file zip with nested folders (`SteamSData/sub/options.ini`) went up with `emulator=pc`, stored as `users/<hex>/saves/Windows/<rom id>/pc/<name> [<time tag>].zip`, its `content_hash` the one the launcher works out from its files; the second device was offered it as a `download` and got it byte for byte. The second device's own change from the same version, uploaded without `overwrite` after the first had sent another, was 409 "Slot has a newer save since your last sync", though RomM's negotiation had said `upload` ("Client save is newer (no sync history)"), as R2 found.
- **Channels:** `GET /api/channels?rom_id=` works for a file-less game (its channel's `rom_file_id` null); a game with files needs `rom_file_id`.
- **Play sessions** on a file-less game are created as on any other.
- **Size:** a 100 MB zip uploaded in 5.6 s, nothing in front of the server limiting it. RomM's own cap is `MAX_ASSET_UPLOAD_SIZE_BYTES` (default 512 MiB, 0 none; over it 413); its bundled nginx sets `client_max_body_size 0`.
- **Missing file-less games:** a library scan never flags one (`mark_missing_roms` leaves out `is_physical`), but a scan of chosen ROMs (`_scan_selected_roms`) has no such check and flags one it finds no file for. On the owner's server, Another Eden Begins was flagged missing the day after it was added, and The Adventures of Elliot on 2026-12-14 at 12:58 by the owner's full scan of the Windows platform, which left the other three as they were; adding a game, and a `PUT` like "Save to RomM"'s, flagged neither. The manual task "Cleanup missing ROMs" then left both flagged games alone (the owner's run, 2026-12-14): RomM's clean-up keeps file-less games, so a flag costs nothing.
- **Deleting a game** (`POST /api/roms/delete` `{ "roms": [id], "delete_from_fs": [] }`) deletes its saves (each then 404), and leaves its channel (`rom_id` null) and play sessions (`rom_id` null) behind.

## Savestates (checked 2026-12-14, R4)

Checked against the owner's server (RomM 5.5.2) with the launcher's device token through `odyssey-scrape romm probe` (from the export's portable user folder), on Amida (Japan) (Game Boy, id 17871, its file 100605) in a test channel, `odyssey-r4-test`, with made-up states, a made-up save and a test device, all deleted afterwards; and the owner's own state of Hatris (NES, id 5761), made in RomM's web player, read and downloaded only. Read with RomM's source at tag `5.5.2` (`endpoints/states.py`, `endpoints/snapshots.py`, `handler/snapshots/manifest.py`, `handler/asset_store.py`; the frontend's `utils/snapshots.ts`, `services/api/snapshot.ts`, `components/Player/EmulatorJSPlayer.vue`). The raw answers are in `artifacts/romm/states/` (gitignored).

- **States travel in a channel's snapshots, beside the save.** A sync channel (the one R2's `autosave` saves file into is `default`; `GET /api/channels?rom_file_id=`, a game with files needing its file's id) holds snapshots; each snapshot is a save (or none) and a **bank of states, core → slot → state**. RomM's web player pushes them; its state of Hatris was a snapshot with no save and one state, `fceumm` slot `0`, with `emulator` and `core` `fceumm`, `emulator_version` 4.2.3 and a screenshot.
- **Slots are RetroArch's:** `auto` is the auto state (`.state.auto`), `0` RetroArch's default slot (`.state`, which the web player's single manual slot uses), a number N `.stateN` (the frontend's `AUTO_STATE_SLOT`, `MANUAL_STATE_SLOT`).
- **A state's bytes are RetroArch's own format:** the web player's Hatris state starts `RASTATE\x01`, then a `MEM ` block with FCEUmm's `FCS` data, 22,000 bytes; its MD5 is RomM's `content_hash`.
- **Pushing** (`POST /api/snapshots?device_id=`, `assets.write`): a multipart form, a `manifest` part (JSON) and a part for each content the server lacks, `state:<core>:<slot>` (and `state:<core>:<slot>:screenshot`), `save` (and `save_screenshot`). The manifest: `rom_file_id`, `channel_id` (or `label`), `expected_current_id` (null for an empty channel), `states` (`{ "<core>": { "<slot>": "<md5>" } }`), `emulator`, `emulator_version`, `core`, `core_version`, and `save`, which **left out carries the parent's** (a push of states alone kept the save R2's upload had put there). **A core listed replaces the parent's bank for it: a slot left out is deleted**, so a push names every slot of its core. A content the server has (by hash) needs no part: an unchanged state kept its id. 201 answers the snapshot, its states with their ids, tagged file names, hashes, versions and screenshots.
- **File names get RomM's time tag before the last extension** (`Amida (Japan) [2026-12-14_16-29-55-699].state`, `Amida (Japan).state [2026-12-14_16-29-55-715].auto`), so states pair by core and slot, never by name. The tag is in UTC (the same second as the snapshot's `created_at` and the save's `updated_at`), and it's the only time a snapshot's state carries: the launcher shows it as when the server's state changed.
- **A stale push** (its `expected_current_id` no longer the current) is **409 with the channel's current** in the body, and is kept as a branch (snapshot 28 on 26, beside the current 27), which RomM drops after `SNAPSHOT_BRANCH_LIFETIME_DAYS`.
- **R2's saves and the states share the channel:** a plain save upload (`POST /api/saves?slot=…`, as R2 sends) into the channel made a snapshot on the current one that **kept its bank**, and a states push after it kept the save.
- **History:** `GET /api/snapshots?channel_id=&device_id=` is the channel's snapshots, newest first, branches included; RomM keeps `SNAPSHOT_RETENTION` of them (as saves).
- **Downloading** a state: `GET /api/states/{id}/content`, the file as stored.
- **The plain states routes** (`GET /api/states?rom_id=`, `POST /api/states`, `PUT /api/states/{id}`) list every version a channel's snapshots hold (`channel_id` set) and write states outside any channel (one a file name, replaced by an upload of the same name, no version kept); not used by the launcher.
- **Deleting a channel** drops the states only its older snapshots held, and leaves its current snapshot's (and pinned ones') as archival states, `channel_id` null, which `POST /api/states/delete` `{ "states": [ids] }` and `POST /api/saves/delete` then delete (the probe's clean-up only).

## PSP (checked 2026-12-16, R5)

Checked against the owner's server (RomM 5.5.2) with the launcher's device token through `odyssey-scrape romm probe` (from the export's portable user folder), on Amida (Japan) (Game Boy, id 17871, its file 100605) in a test channel, `odyssey-r5-test`, and a test slot, `odyssey-r5-zip`, with made-up states and zips and two test devices, all deleted afterwards (channels, states, saves, devices). Read with RomM's source at tag `5.5.2` (`endpoints/snapshots.py`, `handler/snapshots/manifest.py`, `handler/snapshots/write.py`, `handler/asset_store.py`, `utils/uploads.py`, `utils/emulatorjs_cores.py`; the frontend's `views/Player/EmulatorJS.vue`, `utils/assets.ts`, `composables/useSaveStateTabs/index.ts`, `utils/saveSync/snapshotSession.ts`, `components/GameDetails/SaveChannels/SnapshotViewer.vue`). The raw answers are in `artifacts/romm/r5/` (gitignored).

- **A PSP zip is the same save whatever names its core.** Three `ppsspp` zips uploaded in turn into a channel with a current snapshot (`overwrite=true`), with `core=ppsspp`, without a core, then with it again, each became the channel's current, its banks kept. A second device negotiating with `emulators: ["ppsspp"]` was offered the latest in each slot (a channel's current, and a plain slot's newest). So a RetroArch game on PPSSPP's core sends its zip as standalone PPSSPP does, without a core.
- **An upload into a channel with no snapshot makes none:** `odyssey-r5-zip`'s first uploads made the channel (`current_snapshot_id` null, `snapshot_count` 0) and stayed plain versions.
- **A bank of any core name:** a push with bank `ppsspp-standalone` (`emulator` `ppsspp`, `core` `ppsspp-standalone`) was 201, its states read back under it. RomM checks a core name only against `^[^:]+$`, at most 50 characters (`CoreName`), with no list of known cores; bank keys keep their case in the manifest. A state's file is stored in a folder named by the manifest's `emulator`; its `core_version` is kept only when the manifest's `core` is the bank's.
- **Banks of two cores live side by side:** a push of the `ppsspp` core's bank (`emulator` `retroarch`) onto it kept `ppsspp-standalone`'s, and the reverse.
- **A push the same as the current makes nothing:** it answered 200 (not 201) with the current snapshot.
- **A `.jpg` screenshot** (`state:<core>:<slot>:screenshot`, named `….jpg`) is kept as `.jpg`: RomM takes the extension from the uploaded name and checks no type.
- **Time tags go before the last extension:** `ULUS99999_1.00_0 [2026-12-16_16-37-36-616].ppst`.
- **The web player** runs PSP on EmulatorJS's `ppsspp` core (`"psp": ["ppsspp"]`; it needs a cross-origin isolated page). It boots a snapshot's state only from the bank whose key is its core's, compared case-insensitively (`emulatorKey`), and lists other cores' states disabled. RomM's game page lists every bank under its raw key, so standalone PPSSPP's shows as `ppsspp-standalone`. A web player push names only its own core's bank, so the others are carried.
- **Other clients:** Argosy (RomM's Android client) sends standalone PPSSPP's `.ppst` states through the plain `POST /api/states` with `emulator` `ppsspp`, the name of EmulatorJS's and libretro's core, outside any channel; it pushes banks only for its built-in libretro core. No naming rule for standalone emulators' banks was found in RomM's docs or issues.

## Title ids (read 2026-12-19 in RomM's source, tag `5.5.2` and `master`; not yet sent to the owner's server)

- **The field:** `title_id` on a ROM (`models/rom.py`, Alembic `0116_sigil_title_ids`, at most 100 characters), in `SimpleRomSchema` and `DetailedRomSchema`, with `save_target` (the name an emulator gives the game's saves: a Switch game's is its title id) and `save_target_layout`. Not in a file's schema, nor in any `*_metadata`. RomM's Metadata tab shows it, and for a Switch game without one, a hint that a "client holding your keys" can supply it.
- **Filled by RomM** only from files it can read, at a scan (`sigil`, `rom-converto`; PSP, PSX, PS2, Vita, PS3, Switch, Switch 2, 3DS, Wii, Wii U, GameCube, Dreamcast, Xbox, Xbox 360, N64, GB, GBC, GBA): never an encrypted Switch dump. File-name tags are used only to match games with Switch titledb, never stored. No scraper writes it. `filesystem.skip_title_id_extraction` turns it off.
- **Set by a client:** `PUT /api/roms/{id}/identity`, JSON `title_id`, `save_target`, `save_target_layout` (each optional: only those sent change), scope `roms.write`; on a Switch platform, the id is folded to the base game's and becomes the save target too (`utils/switch.py`); answers `DetailedRomSchema`, 404 for a ROM the caller can't see. `PUT /api/roms/{id}` has no field for it. The launcher sends `{"title_id": "<id>"}` alone, with the device's token (A5 RomM, "Title ids").
- **Save sync** doesn't read it; RomM's save conversion (`GET /api/saves/{id}/content?core=`) and snapshots' `save_target` do.

## Still to check

- The identity route on the owner's server: the first `PUT /api/roms/{id}/identity` a sync sends is logged (`RomM: ROM <id> now has title id <id>`), and RomM's Metadata tab shows it (manual-tests.md, "RomM save sync: Switch").


- Signing in with a username and password to make a profile's client token (R2), on the owner's server: the owner's run of `odyssey-scrape romm link --username=<name>` (manual-tests.md, "RomM save sync"). Not tried here: it needs the owner's password.
- Pairing end to end (needs the owner in RomM's UI). The owner paired on 2026-12-09; a server that redirects http:// to https:// made it look refused (A5 RomM, "Moved").

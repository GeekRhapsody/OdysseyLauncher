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
- **`POST /api/roms/physical`**, JSON `{ "platform_id", "name" }`: a game with no file (`is_physical`, `fs_size_bytes` 0, under the platform's folder's `physical` path), matched with RomM's providers by the name before it answers (slow). 409 when the platform has that name already. Any platform takes one; RomM's Windows platform is `win` (Windows' alias from 2026-12-09: its IGDB id 6 and ScreenScraper id 138 are Desktop Apps' and Steam's too, so nothing else matches it), Steam's `steam`.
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

## Still to check

- Pairing end to end (needs the owner in RomM's UI). The owner paired on 2026-12-09; a server that redirects http:// to https:// made it look refused (A5 RomM, "Moved").

-- 2026-12-13 (R2): a profile's RomM account and its saves' sync with it (ARCHITECTURE.md A5 RomM, "Save sync"). None
-- of it can be rebuilt: the device's records of what each save was at its last sync are what tell one side's change
-- from the other's. Shipped: never edit this file.

-- The RomM user each profile is linked to (its token is in secrets.toml, [profiles.<id>] romm_token). One RomM user
-- is never two profiles'.
CREATE TABLE romm_accounts (
  profile    TEXT PRIMARY KEY,
  server     TEXT NOT NULL,                   -- [romm] url, as parsed, when it was linked
  user_id    INTEGER NOT NULL,
  username   TEXT NOT NULL,
  token_id   INTEGER,                         -- RomM's id of the profile's token, which unlinking revokes
  device_id  TEXT,                            -- this device for that user, registered at the first sync
  linked_at  INTEGER NOT NULL,
  UNIQUE (server, user_id)
) STRICT;

-- What each save (a game's slot) was on both sides at its last sync, as the profile's: MD5s, never times.
CREATE TABLE save_sync (
  profile          TEXT NOT NULL,
  system_id        TEXT NOT NULL,
  path_key         TEXT NOT NULL,
  slot             TEXT NOT NULL,             -- RomM's slot: autosave, autosave.rtc, ...
  rom_id           INTEGER NOT NULL,
  local_name       TEXT NOT NULL,             -- relative to the profile's system folder, with '/'
  local_md5        TEXT,                      -- here at the last sync; NULL: there was none here
  server_md5       TEXT,                      -- on the server at the last sync; NULL: there was none there
  server_save_id   INTEGER,
  seen_server_md5  TEXT,                      -- on the server at the last negotiation, for a status while offline
  synced_at        INTEGER,
  PRIMARY KEY (profile, system_id, path_key, slot)
) STRICT, WITHOUT ROWID;

-- The files and folders a game wrote during a session (DuckStation's cards named by title, PSP save folders of a game
-- whose id can't be read), relative to the profile's system folder: its saves from then on.
CREATE TABLE save_learned (
  profile    TEXT NOT NULL,
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  path       TEXT NOT NULL,
  PRIMARY KEY (profile, system_id, path_key, path)
) STRICT, WITHOUT ROWID;

-- Play sessions waiting to go to RomM, so none is lost offline; RomM skips one sent twice (the same device, ROM and times).
CREATE TABLE romm_play_queue (
  id           INTEGER PRIMARY KEY,
  profile      TEXT NOT NULL,
  rom_id       INTEGER NOT NULL,
  start_time   INTEGER NOT NULL,              -- Unix ms, UTC
  end_time     INTEGER NOT NULL,
  duration_ms  INTEGER NOT NULL
) STRICT;

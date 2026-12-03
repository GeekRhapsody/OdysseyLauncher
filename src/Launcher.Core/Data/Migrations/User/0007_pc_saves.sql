-- 2026-12-03: PC games' saves for profiles (ARCHITECTURE.md A5 Profiles, "PC games"). Shipped: never edit this file.

-- The save folders or files the player gave a game, stored with a placeholder where one fits ('<winAppData>/Game').
CREATE TABLE pc_save_paths (
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  seq        INTEGER NOT NULL,
  path       TEXT NOT NULL,
  PRIMARY KEY (system_id, path_key, seq)
) STRICT, WITHOUT ROWID;

-- Whose saves are in the game's own folders now. No row: the first profile's.
CREATE TABLE pc_save_owner (
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  profile    TEXT NOT NULL,
  PRIMARY KEY (system_id, path_key)
) STRICT, WITHOUT ROWID;

-- The manifest entry the player chose (NULL: matched; '': none), and whether they turned Steam Cloud off for it.
ALTER TABLE game_overrides ADD COLUMN save_entry TEXT;
ALTER TABLE game_overrides ADD COLUMN steam_cloud_off INTEGER NOT NULL DEFAULT 0;

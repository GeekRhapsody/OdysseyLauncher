-- A game's hash as RetroAchievements knows it by (2026-12-27, ARCHITECTURE.md A5 "RetroAchievements"), so its ROM is read
-- once. NULL: the launcher couldn't hash the file. Read again when the file's size or time changes. Shipped: never edit
-- this file.
CREATE TABLE ra_hashes (
  game_id     INTEGER PRIMARY KEY REFERENCES games(game_id) ON DELETE CASCADE,
  hash        TEXT,                           -- 32 lower-case hex digits
  size_bytes  INTEGER NOT NULL,
  mtime_ms    INTEGER NOT NULL
) STRICT;

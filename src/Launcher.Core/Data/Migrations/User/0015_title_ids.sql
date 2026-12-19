-- 2026-12-19: a Switch or Switch 2 game's title id once it's known (ARCHITECTURE.md A5 RomM, "Title ids"), which names
-- its save folder in Eden's NAND and which RomM is told when it has none. Here, not in library.db: one learned from a
-- session or a server's save can't be read again from the disk. Shipped: never edit this file.
CREATE TABLE game_title_ids (
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  title_id   TEXT NOT NULL,                   -- 16 hex digits, upper case: the base game's
  source     TEXT NOT NULL,                   -- 'romm' | 'name' | 'file' | 'session' | 'server-save'
  PRIMARY KEY (system_id, path_key)
) STRICT, WITHOUT ROWID;

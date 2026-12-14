-- 2026-12-14: the games a profile played whose saves couldn't go to RomM after the game (the server unreachable, or
-- the push failed), sent again after each catalogue sync: at start-up and when the server comes back (ARCHITECTURE.md
-- A5 RomM, "Save sync"). A pass over every game runs only when asked. Shipped: never edit this file.
CREATE TABLE romm_save_unsent (
  profile    TEXT NOT NULL,
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  PRIMARY KEY (profile, system_id, path_key)
) STRICT, WITHOUT ROWID;

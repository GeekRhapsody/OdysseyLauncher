-- 2026-12-05: save folders found after a PC game Ludusavi's list doesn't place had run (ARCHITECTURE.md A5 Profiles,
-- "PC games"), offered on its Saves page, with the profile that was playing (whose saves are in them). Shipped: never
-- edit this file.
CREATE TABLE pc_save_found (
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  folder     TEXT NOT NULL,
  files      INTEGER NOT NULL,
  profile    TEXT NOT NULL,
  found_at   INTEGER NOT NULL,
  PRIMARY KEY (system_id, path_key, folder)
) STRICT, WITHOUT ROWID;

-- 2026-12-09: which RomM ROM a game was saved to (ARCHITECTURE.md A5 RomM, "Saving to RomM"), by server, so saving it
-- again changes that ROM rather than adding another. A game RomM had no file of gets a game with no file there, which
-- a sync can't link by path. Shipped: never edit this file.
CREATE TABLE romm_links (
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  server     TEXT NOT NULL,                   -- the server's address, as [romm] url is parsed
  rom_id     INTEGER NOT NULL,
  PRIMARY KEY (system_id, path_key, server)
) STRICT, WITHOUT ROWID;

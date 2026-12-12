-- RomM's art for its remote games, fetched as the grid and the details screen need it (2026-12-11, A5 RomM, "Art on
-- demand"): one row per kind, as media's, for a file in DataDir/romm/art/ (path 'romm-art/<system>/<folder>/<name>.<ext>').
-- Apart from media so scans, scrapes and clears never see it; a game's media row of a kind wins over its romm_art row.
CREATE TABLE romm_art (
  game_id    INTEGER NOT NULL REFERENCES games(game_id) ON DELETE CASCADE,
  kind       TEXT NOT NULL,
  path       TEXT NOT NULL,
  width      INTEGER,
  height     INTEGER,
  size_bytes INTEGER,
  mtime_ms   INTEGER,
  PRIMARY KEY (game_id, kind)
) STRICT;

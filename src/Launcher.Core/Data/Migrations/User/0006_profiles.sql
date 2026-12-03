-- 2026-12-03: player profiles (ARCHITECTURE.md A5 Profiles). Favourites and play history belong to a profile. '' is
-- what there is with no profiles (everything before them), and becomes the first profile's when one is made.
-- Shipped: never edit this file.

CREATE TABLE favourites_profiles (
  system_id  TEXT NOT NULL,
  path_key   TEXT NOT NULL,
  added_at   INTEGER NOT NULL,
  profile    TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (profile, system_id, path_key)
) STRICT, WITHOUT ROWID;
INSERT INTO favourites_profiles (system_id, path_key, added_at) SELECT system_id, path_key, added_at FROM favourites;
DROP TABLE favourites;
ALTER TABLE favourites_profiles RENAME TO favourites;

CREATE TABLE play_stats_profiles (
  system_id       TEXT NOT NULL,
  path_key        TEXT NOT NULL,
  play_count      INTEGER NOT NULL DEFAULT 0,
  total_seconds   INTEGER NOT NULL DEFAULT 0,
  last_played_at  INTEGER,
  profile         TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (profile, system_id, path_key)
) STRICT, WITHOUT ROWID;
INSERT INTO play_stats_profiles (system_id, path_key, play_count, total_seconds, last_played_at)
  SELECT system_id, path_key, play_count, total_seconds, last_played_at FROM play_stats;
DROP TABLE play_stats;
ALTER TABLE play_stats_profiles RENAME TO play_stats;
-- The Recently played grid: one profile's, newest first.
CREATE INDEX play_stats_recent ON play_stats(profile, last_played_at DESC) WHERE last_played_at IS NOT NULL;

ALTER TABLE play_sessions ADD COLUMN profile TEXT NOT NULL DEFAULT '';

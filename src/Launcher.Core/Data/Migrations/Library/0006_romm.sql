-- A RomM server's games (2026-12-08, A5 RomM). A game only on the server is a row like any other, flagged remote,
-- with the rel_path its file will have once downloaded, so its identity (system_id, path_key) is the same before and
-- after. Scans never delete a remote row; the RomM sync does. romm_id links a game, local or remote, to the server's
-- ROM. remote_count is denormalised for the boot query, as game_count is, which counts local games only.
ALTER TABLE games ADD COLUMN remote INTEGER NOT NULL DEFAULT 0;
ALTER TABLE games ADD COLUMN romm_id INTEGER;
ALTER TABLE systems ADD COLUMN remote_count INTEGER NOT NULL DEFAULT 0;

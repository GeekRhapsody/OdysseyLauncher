-- 2026-12-07: a save found after a PC game had run can be a file: one it wrote straight into its own folder, which is
-- never offered whole (ARCHITECTURE.md A5 Profiles, "PC games"). folder then holds the file's path. Shipped: never
-- edit this file.
ALTER TABLE pc_save_found ADD COLUMN file INTEGER NOT NULL DEFAULT 0;

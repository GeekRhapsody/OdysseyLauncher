-- 2026-12-07: a game's own choice of memory cards, with profiles (ARCHITECTURE.md A5 Profiles, "PS2 memory cards"):
-- NULL its system's memory_card, else 'folder' or 'file'. Shipped: never edit this file.
ALTER TABLE game_overrides ADD COLUMN memory_card TEXT;

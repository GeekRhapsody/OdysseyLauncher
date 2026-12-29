-- 2026-12-28: how a game on a web page is played (ARCHITECTURE.md A5, "Browser games"): its whole page shown, without
-- looking for the game on it, and the gamepad cursor on from the start. NULL is no.
-- Shipped: never edit this file.
ALTER TABLE game_overrides ADD COLUMN browser_whole_page INTEGER;
ALTER TABLE game_overrides ADD COLUMN browser_cursor INTEGER;

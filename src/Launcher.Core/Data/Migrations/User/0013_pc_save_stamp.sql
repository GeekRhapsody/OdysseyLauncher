-- 2026-12-14: R3 (ARCHITECTURE.md A5 Profiles, "PC games"). What the game's own folders held when the launcher last
-- left them (an MD5 of each file's path in the copy, size and time), so a launch can tell whether the game was played
-- outside the launcher since. NULL: not known yet. Shipped: never edit this file.
ALTER TABLE pc_save_owner ADD COLUMN stamp TEXT;

-- A game's age ratings (2026-12-20, ROADMAP P3 phase 1, A4 "Age ratings"): one per board, from every provider that has
-- them, as 'pegi:12;esrb:T' (Launcher.Core.Library.AgeRatings). NULL for none. Filled by scrapes and RomM's syncs.
ALTER TABLE metadata ADD COLUMN age_ratings TEXT;

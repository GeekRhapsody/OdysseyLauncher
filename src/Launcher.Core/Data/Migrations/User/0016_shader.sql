-- 2026-12-25: a game's own RetroArch shader (ARCHITECTURE.md A5, "RetroArch shaders"): NULL its system's shader,
-- 'retroarch' RetroArch's own settings, 'none' no shader, else a preset's path in RetroArch's shader folder.
-- Shipped: never edit this file.
ALTER TABLE game_overrides ADD COLUMN shader TEXT;

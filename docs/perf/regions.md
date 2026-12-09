# Region templates: the grid queries and the scroll bench (2026-12-09)

A game's region gives it its box (ARCHITECTURE.md A5, "Regions"). The grid queries now read `g.region` and normalise it into region codes (`RegionCodes.Normalise`, cached per distinct tag), and binding a list picks each game's template by its regions (`RegionTemplates.Pick`, once per bind, allocating nothing). "Before" is `4cac82e`, "after" the change, both ExportRelease on .NET 10 on the development machine, nothing else running.

## Grid queries (core-bench)

`tools/core-bench`, its 10,000-game SNES system (every file tagged `(USA)`) and 10,000 remote games. One run each, two invocations, alternated:

| Query | Before (ms) | After (ms) |
|---|---|---|
| `GetGamesAsync`, 10,000 games | 17.9–18.0 | 20.1–20.7 |
| `GetAllGamesAsync` (All games), 10,000 games | 25.8–27.4 | 28.7–29.3 |
| `GetGamesAsync`, 10,000 and 10,000 remote shown | 40.6–47.7 | 46.2–46.5 |
| `GetAllGamesAsync`, 10,000 and 10,000 remote shown | 48.5–56.8 | 54.5–59.0 |
| `ApplyRommAsync`, 10,000 remote games | 607–679 | 620–654 |
| Rescan, nothing changed | 62.7–64.6 | 58.2–62.1 |

Reading and normalising a game's region costs about 2.5 ms per 10,000 rows, on the thread pool, where the lists are read; the queries stay inside their 50 ms target for 10,000 games.

## Scroll bench

`tools/bench-export.ps1 -Frames 600` on the synthetic library (`--user-dir=artifacts\synthetic --bench-scenario=scroll`), one warm-up and 5 runs of each export, 1280×800 windowed, Mobile on D3D12, 60 Hz:

| Median of 5 | Before | After |
|---|---|---|
| Our code's start-up (`app_startup_ms`) | 364.4 ms | 362.7 ms |
| Frame mean / p99 | 16.66 / 17.22 ms | 16.66 / 17.25 ms |
| Scroll p99 | 17.22 ms | 17.23 ms |
| Hitches over 1.5× (runs with one) | 4 of 5 | 3 of 5 |
| Main-thread allocation while scrolling | 96 B | 96 B |
| Working set / textures | 404–413 / 287 MB | 404–411 / 287 MB |

Scrolling is the same.

Reports: `artifacts/bench/20261209-164035-regions-before`, `artifacts/bench/20261209-163417-regions-after`; core-bench's output in `artifacts/bench-regions/`.

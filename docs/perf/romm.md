# R1 RomM: the grid queries and the scroll bench (2026-12-09)

R1's acceptance (ROADMAP.md) asks for the grid queries' time with 10,000 local and 10,000 remote games, and the scroll bench, before and after RomM. "Before" is `2558a61`, the last commit before RomM's code; "after" is `20d54a6`, phase 6. Both on the development machine, ExportRelease on .NET 10, nothing else running.

## Grid queries (core-bench)

`tools/core-bench` (`dotnet publish tools/core-bench -c ExportRelease`) has its 10,000-game SNES system, with 200 favourites. From R1 it then applies a RomM catalogue of 10,000 more SNES games, named unlike the local ones so none is linked, as a sync does (`LibraryService.ApplyRommAsync`), and times the queries with them hidden (the server offline: `ShowRemote` off) and shown. The "before" build is the same tool at `2558a61`, with the All games line added. Medians of 9, two invocations each, alternated:

| Query | Before (ms) | After (ms) |
|---|---|---|
| `GetGamesAsync`, 10,000 games | 16.8–17.3 | 16.9–17.0 |
| `GetSystemsAsync` (the boot query) | 0.03–0.05 | 0.03 |
| `GetAllGamesAsync` (All games), 10,000 games | 26.5–27.0 | 25.5–26.1 |
| `GetGamesAsync`, 10,000 games, 10,000 remote hidden | | 22.6–22.9 |
| `GetSystemsAsync`, 10,000 remote hidden | | 0.03–0.04 |
| `GetGamesAsync`, 10,000 games and 10,000 remote shown (20,000 rows) | | 38.4–39.8 |
| `GetSystemsAsync`, 10,000 remote shown | | 0.04 |
| `GetAllGamesAsync`, 10,000 games and 10,000 remote shown (20,000 rows) | | 49.7–53.2 |
| `ApplyRommAsync`, 10,000 remote games into the system | | 574–580 |
| `ApplyRommAsync` again, nothing changed | | 68–70 |

- **A library with no RomM server is unchanged.**
- **Hidden remote games cost about 6 ms per 10,000** (17 to 22.7 ms): the filter, `g.remote = 0 OR $remote`, is applied to each row the system's index (`games_by_system`, on `system_id, sort_title`) gives, so SQLite still reads them. An index on `(system_id, remote, sort_title)`, with a query of its own for "hidden", would skip them; it needs a migration and costs every scan's writes, and the query is well inside the 50 ms target, so it isn't done.
- **Shown, the time follows the rows:** 20,000 games take about twice 10,000's. All games with 20,000 is at the 50 ms set for 10,000 games; its rows are read on the thread pool while the old grid stays, so the cost is how soon the list appears, not a frame.
- **A sync's apply** is a background job: 0.58 s for 10,000 new games, 69 ms when nothing changed.

## Scroll bench

`tools/bench-export.ps1` on the synthetic library (`--user-dir=artifacts\synthetic --bench-scenario=scroll`: 10,000 PS2 games, scrolled from the first row to the last in 60 s), one warm-up and 5 runs of each export, 1280×800 windowed, Mobile on D3D12, 60 Hz. The library has no `[romm]` table, as most users' won't: what's measured is RomM's cost to everyone else.

| Median of 5 | Before | After |
|---|---|---|
| Our code's start-up (`app_startup_ms`) | 353.3 ms | 367.7 ms |
| Engine and .NET before it | 801.6 ms | 823.4 ms |
| Frame mean, all / p99 | 16.65 / 16.98 ms | 16.65 / 16.98 ms |
| Scroll p99 | 16.97 ms | 16.98 ms |
| Hitches over 1.5× (runs with one) | 1 of 5 | 2 of 5 |
| Main-thread allocation while scrolling | 96 B | 96 B |
| Working set / textures | 408–417 / 287 MB | 404–414 / 287 MB |

Scrolling is the same. Start-up's 14 ms is in loading the theme's models on worker threads (`models_loaded` 281 to 289 ms) and what follows it, not in anything RomM added: config (137 ms), the library (195) and the systems query (215) are the same, and the engine's own start-up, before any of our code, moved more (+22 ms) between the two sessions. RomM's check and sync run after the warm-up, and only with a server.

Reports: `artifacts/bench/20261209-122858-romm-before`, `artifacts/bench/20261209-123539-romm-after`.

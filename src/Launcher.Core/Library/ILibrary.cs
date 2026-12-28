using Launcher.Core.Config;

namespace Launcher.Core.Library;

/// <summary>A game's identity: stable across rebuilds and case-only renames (ARCHITECTURE.md A4).</summary>
public readonly record struct GameKey(string SystemId, string PathKey);

/// <summary>A row of the systems grid, for boot.</summary>
public sealed record SystemSummary(string SystemId, string Name, int GameCount, DateTimeOffset? ScannedAt);

/// <summary>
/// One cell of a games grid: only what the grid draws, plus the id to ask for more
/// (<see cref="ILibrary.GetGameAsync"/>).
/// </summary>
/// <param name="CoverPath">Relative to DataDir; null when the game has no cover.</param>
/// <param name="CoverAspect">The cover's width over its height, which the grid crops it by; 0 when unknown.</param>
/// <param name="CoverSizeBytes">The cover file's size when it was indexed, for its derivative's key; 0 when unknown.</param>
/// <param name="CoverMtimeMs">The cover file's modification time (unix ms) when it was indexed; 0 when unknown.</param>
/// <param name="Template">The template the user chose for this game (<c>game_overrides.template</c>); null for its system's.</param>
/// <param name="SortTitle">
/// The name the user gave it to sort by (<c>game_overrides.sort_name</c>); null when it sorts by its title. The grid's
/// letter jump goes by it, as the order does.
/// </param>
/// <param name="Regions">
/// Its regions as region codes (<see cref="Scraping.RegionCodes.Normalise"/>: <c>us,eu</c>), from its file name's tag,
/// else RomM's; null for none. Its theme's <c>region_templates</c> go by them (A6).
/// </param>
/// <param name="Remote">Only on the RomM server (A5 RomM), as <see cref="GameDetails.Remote"/>: the grid's cloud badge.</param>
public readonly record struct GameRow(
    long GameId,
    string Title,
    string? CoverPath,
    bool IsFavourite,
    float CoverAspect = 0,
    long CoverSizeBytes = 0,
    long CoverMtimeMs = 0,
    string? Template = null,
    string? SortTitle = null,
    string? Regions = null,
    bool Remote = false);

/// <summary>One indexed media file: what the grid needs to name its derivative and crop it.</summary>
/// <param name="Path">Relative to DataDir (<c>media/&lt;system&gt;/&lt;folder&gt;/...</c>).</param>
/// <param name="Aspect">Width over height; 0 when unknown (models, and images whose header wasn't read).</param>
/// <param name="SizeBytes">The file's size when it was indexed; 0 when unknown.</param>
/// <param name="MtimeMs">The file's modification time (unix ms) when it was indexed; 0 when unknown.</param>
public readonly record struct MediaRef(string Path, float Aspect, long SizeBytes, long MtimeMs);

/// <summary>A game's media of one kind (<see cref="ILibrary.GetGameMediaAsync(string, IReadOnlyList{string}, CancellationToken)"/>).</summary>
public readonly record struct GameMediaRow(long GameId, string Kind, MediaRef Media);

/// <summary>Which games' media changed (<see cref="LibraryService.MediaChanged"/>).</summary>
/// <param name="games">The games whose <c>media</c> rows changed; null when any game's may have (a rebuild), or its derivatives were baked.</param>
public sealed class MediaChangedEventArgs(IReadOnlyList<GameKey>? games) : EventArgs
{
    public IReadOnlyList<GameKey>? Games { get; } = games;
}

/// <summary>A system's games, visible ones only, already in grid order.</summary>
public sealed record GameList(string SystemId, IReadOnlyList<GameRow> Games);

/// <summary>A cell of a virtual system (Favourites, Recently played, All games), which mixes systems.</summary>
public readonly record struct VirtualGameRow(string SystemId, GameRow Game);

/// <summary>Everything about one game, for the focused item and for launching.</summary>
/// <param name="RomPath">Absolute path, with native separators.</param>
/// <param name="TemplateOverride">The template the user chose for it (2026-10-07); null for its system's.</param>
public sealed record GameDetails(
    GameKey Key,
    long GameId,
    string RomDir,
    string RelPath,
    string RomPath,
    string Title,
    string? Region,
    string? Languages,
    string? Revision,
    int? Disc,
    string? Tags,
    long SizeBytes,
    bool IsFavourite,
    bool IsHidden,
    string? TitleOverride,
    string? EmulatorOverride = null,
    GameMetadata? Metadata = null,
    ScrapeInfo? Scrape = null,
    string? TemplateOverride = null)
{
    /// <summary>
    /// Only on the RomM server (A5 RomM): <see cref="RomPath"/> is where its file would be downloaded to, and
    /// <see cref="SizeBytes"/> is RomM's.
    /// </summary>
    public bool Remote { get; init; }

    /// <summary>The RomM server's id for this game, local or remote; null when it isn't the server's.</summary>
    public long? RommId { get; init; }

    /// <summary>
    /// The shader the user chose for it in RetroArch (2026-12-25): a <see cref="Launching.RetroArchShaders"/> value; null
    /// for its system's.
    /// </summary>
    public string? ShaderOverride { get; init; }

    /// <summary>How it's played when it's on a web page (2026-12-28; A5 "Browser games").</summary>
    public Launching.BrowserGameOptions Browser { get; init; } = Launching.BrowserGameOptions.Default;
}

/// <summary>A game's last scrape (<c>scrape_state</c>, M4). Null on <see cref="GameDetails"/> means never scraped.</summary>
/// <param name="Status">'ok', 'partial' (a provider failed), 'not_found' or 'error'.</param>
/// <param name="Providers">The providers that supplied data, in the order used.</param>
public sealed record ScrapeInfo(string Status, IReadOnlyList<string> Providers, DateTimeOffset ScrapedAt);

/// <summary>Metadata the user typed for one game (userdata.db). Null fields fall back to the scraped value; scraping never writes these.</summary>
public sealed record MetadataOverride(
    string? Description = null,
    string? ReleaseDate = null,
    string? Developer = null,
    string? Publisher = null,
    string? Genre = null,
    string? Players = null,
    double? Rating = null);

/// <summary>A game's metadata (A4): the scraped <c>metadata</c> row, with the user's overrides on top. Every field can be missing.</summary>
/// <param name="ReleaseDate">ISO 8601, possibly partial: '1991', '1991-06' or '1991-06-23'.</param>
/// <param name="Rating">0 to 1.</param>
/// <param name="Source">The providers it came from ('screenscraper,igdb'), or 'user' when only overrides are set.</param>
public sealed record GameMetadata(
    string? Description,
    string? ReleaseDate,
    string? Developer,
    string? Publisher,
    string? Genre,
    string? Players,
    double? Rating,
    string Source)
{
    /// <summary>Scraped only (the user has no override for them), in <see cref="Library.AgeRatings.Boards"/>' order.</summary>
    public IReadOnlyList<AgeRating> AgeRatings { get; init; } = [];

    // A record compares a list by reference: two reads of one game's metadata must still be equal.
    public bool Equals(GameMetadata? other) =>
        other is not null
        && (Description, ReleaseDate, Developer, Publisher, Genre, Players, Rating, Source)
            == (other.Description, other.ReleaseDate, other.Developer, other.Publisher, other.Genre, other.Players, other.Rating, other.Source)
        && AgeRatings.SequenceEqual(other.AgeRatings);

    public override int GetHashCode() => HashCode.Combine(Description, ReleaseDate, Developer, Publisher, Genre, Players, Rating, Source);
}

/// <summary>One of a game's media rows, for the game options panel (M7).</summary>
/// <param name="Width">From the image's header; null for a model, a video or an image whose header wasn't read.</param>
public sealed record GameMediaInfo(string Kind, MediaRef Media, int? Width, int? Height);

/// <summary>
/// A game's title and metadata with the scraped values and the user's own apart, for editing them (M7). The grid and
/// <see cref="GameDetails"/> show the user's value where there is one, else the scraped one.
/// </summary>
/// <param name="Title">The scraped title, else the one cleaned from the file name: what shows without an override.</param>
/// <param name="Scraped">The <c>metadata</c> row; null when the game has never been scraped (or nothing was found).</param>
/// <param name="SortTitleOverride">The name the user gave it to sort by; null when it sorts by its title.</param>
/// <param name="Overrides">The user's metadata (userdata.db); every field null when there's none.</param>
public sealed record GameMetadataEdit(GameKey Key, string Title, string? TitleOverride, string? SortTitleOverride, GameMetadata? Scraped, MetadataOverride Overrides);

/// <summary>A game's play statistics from userdata.db.</summary>
public sealed record PlayStats(int PlayCount, TimeSpan TotalPlayTime, DateTimeOffset? LastPlayedAt);

/// <summary>How a play session ended.</summary>
/// <param name="Duration">Measured on a monotonic clock; the session's <c>ended_at</c> is its start plus this.</param>
/// <param name="ExitCode">Null when the launcher didn't see the end (it crashed, or stopped watching).</param>
/// <param name="CountAsPlay">
/// False for a launch that failed straight away: the session is kept, with its exit code, but play count, play
/// time and last played don't change.
/// </param>
public sealed record PlaySessionEnd(long SessionId, GameKey Game, DateTimeOffset StartedAt, TimeSpan Duration, int? ExitCode, bool CountAsPlay);

/// <summary>Play sessions and statistics in userdata.db (ARCHITECTURE.md A4). Writes go through the writer thread.</summary>
public interface IPlayHistory
{
    /// <summary>Records a session as started (<c>ended_at</c> NULL until it ends). Returns its id.</summary>
    /// <param name="profile">Whose play it is, in the user data ('' with no profiles, A5 Profiles): not always the current profile's.</param>
    Task<long> BeginSessionAsync(GameKey game, string emulatorId, string profile, DateTimeOffset startedAt, CancellationToken cancellationToken);

    /// <summary>Closes the session and, unless it's a failed launch, adds it to the game's statistics, in one transaction.</summary>
    Task EndSessionAsync(PlaySessionEnd end, CancellationToken cancellationToken);

    /// <summary>Null if the game has never been played.</summary>
    Task<PlayStats?> GetPlayStatsAsync(GameKey game, CancellationToken cancellationToken);
}

/// <param name="Phase">
/// What is running: "scan" (a system finished), "scanning" (a system started), "swap", "copy", "bake"; for a RomM sync,
/// "romm" (games fetched from the server), "waiting" (for another library job to finish) and "library" (the library
/// being updated), the last two with no counts.
/// </param>
/// <param name="Done">How many items have finished.</param>
/// <param name="Total">How many items there are.</param>
/// <param name="Current">The item just started, for a report that only names it (the "scanning" phase: a system's name); null otherwise.</param>
public sealed record JobProgress(string Phase, int Done, int Total, string? Current = null);

/// <summary>Which media folders a rescan indexes (2026-10-18). Its ROM folders are always listed.</summary>
public enum RescanMedia
{
    /// <summary>Every scanned system's: "Rescan the library and media" (Shift+F5), for files put there or removed by hand.</summary>
    All,

    /// <summary>
    /// Only those of systems where the scan found games the library didn't have (a new, moved or renamed file, or a
    /// first scan): "Rescan the library" (F5) and the scans at launch. An unchanged system's media folder isn't listed.
    /// </summary>
    SystemsWithNewGames,
}

public sealed record SystemScanSummary(
    string SystemId,
    int Added,
    int Updated,
    int Removed,
    int Unchanged,
    int FilesSeen,
    int PlaylistsRead);

/// <summary>How long one system's scan took, for finding the slow ones (a NAS share, a huge folder).</summary>
/// <param name="Listing">Listing the ROM folders and reading playlists that weren't cached.</param>
/// <param name="Media">Indexing the media folder for the games found; zero when media isn't indexed.</param>
public sealed record SystemScanTiming(
    string SystemId,
    string Name,
    TimeSpan Listing,
    TimeSpan Media,
    int FilesSeen,
    int PlaylistsRead)
{
    public TimeSpan Total => Listing + Media;
}

/// <param name="Timings">Per system in config order; empty when the summary isn't from a scan of ROM folders.</param>
public sealed record ScanSummary(
    IReadOnlyList<SystemScanSummary> Systems,
    IReadOnlyList<Diagnostic> Diagnostics,
    TimeSpan Elapsed,
    IReadOnlyList<SystemScanTiming>? Timings = null)
{
    public int Added => Systems.Sum(s => s.Added);

    public int Updated => Systems.Sum(s => s.Updated);

    public int Removed => Systems.Sum(s => s.Removed);

    public int Unchanged => Systems.Sum(s => s.Unchanged);
}

/// <summary>
/// The façade the app uses (ARCHITECTURE.md A1, A2). Reads run on the thread pool; writes go through one
/// writer thread. Every method is safe to call from the Godot main thread, but results must reach nodes
/// through the budgeted main-thread queue, not plain <c>await</c> continuations (A3).
/// </summary>
public interface ILibrary
{
    /// <summary>Boot: one small indexed query. Enabled systems in config order, with their game counts.</summary>
    Task<IReadOnlyList<SystemSummary>> GetSystemsAsync(CancellationToken cancellationToken);

    /// <summary>Entering a system: one indexed query of compact, pre-sorted rows, in title order.</summary>
    Task<GameList> GetGamesAsync(string systemId, CancellationToken cancellationToken);

    /// <summary>
    /// Entering a system: its games in <paramref name="ordering"/>'s order (<see cref="DisplaySettings.GamesSortFor"/>).
    /// Title order is the indexed query; the others sort in SQLite (A4 Grid queries).
    /// </summary>
    Task<GameList> GetGamesAsync(string systemId, GamesOrdering ordering, CancellationToken cancellationToken);

    /// <summary>
    /// A system's media of the given kinds, for the slots a theme's templates use (M6): one row per game and kind that
    /// has a file. One indexed query, like <see cref="GetGamesAsync"/>.
    /// </summary>
    Task<IReadOnlyList<GameMediaRow>> GetGameMediaAsync(string systemId, IReadOnlyList<string> kinds, CancellationToken cancellationToken);

    /// <summary>The same for chosen games: a virtual system's, or games whose media just changed.</summary>
    Task<IReadOnlyList<GameMediaRow>> GetGameMediaAsync(IReadOnlyList<long> gameIds, IReadOnlyList<string> kinds, CancellationToken cancellationToken);

    /// <summary>The same for several systems' games: a group's card (A5 Grouped systems).</summary>
    Task<IReadOnlyList<GameMediaRow>> GetGameMediaAsync(IReadOnlyList<string> systemIds, IReadOnlyList<string> kinds, CancellationToken cancellationToken);

    /// <summary>Every game's media of the given kinds (All games): one query on <c>media</c>.</summary>
    Task<IReadOnlyList<GameMediaRow>> GetAllGameMediaAsync(IReadOnlyList<string> kinds, CancellationToken cancellationToken);

    /// <summary>
    /// Favourites: every visible favourite of every enabled system, in <paramref name="ordering"/>'s order (its own
    /// <c>[display.favourites]</c>, else settings.toml's <c>games_sort</c>), as All games' list is (A4 Grid queries).
    /// </summary>
    Task<IReadOnlyList<VirtualGameRow>> GetFavouritesAsync(GamesOrdering ordering, CancellationToken cancellationToken);

    Task<IReadOnlyList<VirtualGameRow>> GetRecentlyPlayedAsync(int limit, CancellationToken cancellationToken);

    /// <summary>
    /// All games: every visible game of every enabled system, in <paramref name="ordering"/>'s order (its own
    /// <c>[display.all_games]</c>, else settings.toml's <c>games_sort</c>), as a system's list is (A4 Grid queries).
    /// </summary>
    Task<IReadOnlyList<VirtualGameRow>> GetAllGamesAsync(GamesOrdering ordering, CancellationToken cancellationToken);

    /// <summary>
    /// A group's card (A5 Grouped systems): the visible games of these systems in <paramref name="ordering"/>'s order,
    /// merged into one list as All games is, each row with its own system.
    /// </summary>
    Task<IReadOnlyList<VirtualGameRow>> GetGamesAsync(IReadOnlyList<string> systemIds, GamesOrdering ordering, CancellationToken cancellationToken);

    Task<GameDetails?> GetGameAsync(long gameId, CancellationToken cancellationToken);

    /// <summary>By identity, for <c>--launch</c> and the virtual systems. Null if it isn't in the library.</summary>
    Task<GameDetails?> GetGameAsync(GameKey game, CancellationToken cancellationToken);

    Task SetFavouriteAsync(GameKey game, bool favourite, CancellationToken cancellationToken);

    /// <summary>The emulator profile this game launches with. Null goes back to the system's emulator.</summary>
    Task SetEmulatorOverrideAsync(GameKey game, string? emulatorId, CancellationToken cancellationToken);

    /// <summary>The shader RetroArch uses for this game (a <see cref="Launching.RetroArchShaders"/> value). Null goes back to the system's.</summary>
    Task SetShaderOverrideAsync(GameKey game, string? shader, CancellationToken cancellationToken);

    /// <summary>How a game on a web page is played (A5 "Browser games").</summary>
    Task SetBrowserOptionsAsync(GameKey game, Launching.BrowserGameOptions options, CancellationToken cancellationToken);

    /// <summary>The template the game shows (a template id in the active theme, else the base theme); null = its system's.</summary>
    Task SetGameTemplateAsync(GameKey game, string? templateId, CancellationToken cancellationToken);

    /// <summary>Every template id some game has chosen, each once (the theme loads them with its own).</summary>
    Task<IReadOnlyList<string>> GetChosenGameTemplatesAsync(CancellationToken cancellationToken);

    /// <summary>Null restores the scraped or file-name title.</summary>
    Task SetTitleOverrideAsync(GameKey game, string? title, CancellationToken cancellationToken);

    /// <summary>The name the game sorts by, A to Z, while it keeps its title. Null sorts it by its title again.</summary>
    Task SetSortTitleOverrideAsync(GameKey game, string? sortTitle, CancellationToken cancellationToken);

    Task SetHiddenAsync(GameKey game, bool hidden, CancellationToken cancellationToken);

    /// <summary>Replaces the game's metadata overrides; <c>new MetadataOverride()</c> clears them.</summary>
    Task SetMetadataOverrideAsync(GameKey game, MetadataOverride values, CancellationToken cancellationToken);

    /// <summary>Rescans one system, or every enabled one when <paramref name="systemId"/> is null (which also drops disabled systems).</summary>
    Task<ScanSummary> RescanAsync(string? systemId, IProgress<JobProgress>? progress, CancellationToken cancellationToken);

    /// <summary>As <see cref="RescanAsync(string?, IProgress{JobProgress}?, CancellationToken)"/>, indexing the media folders <paramref name="media"/> says.</summary>
    Task<ScanSummary> RescanAsync(string? systemId, RescanMedia media, IProgress<JobProgress>? progress, CancellationToken cancellationToken);

    /// <summary>Builds a new library.db from disk, with no network, and swaps it in atomically.</summary>
    Task<ScanSummary> RebuildAsync(IProgress<JobProgress>? progress, CancellationToken cancellationToken);
}

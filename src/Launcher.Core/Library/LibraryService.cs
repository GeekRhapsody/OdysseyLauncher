using System.Diagnostics;
using System.Globalization;
using System.Runtime.ExceptionServices;
using Launcher.Core.Config;
using Launcher.Core.Data;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching;
using Launcher.Core.Media;
using Launcher.Core.Platform;
using Launcher.Core.Scanning;
using Launcher.Core.Scraping;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

/// <summary>
/// <see cref="ILibrary"/> over <c>library.db</c> (with <c>userdata.db</c> ATTACHed as <c>user</c>).
/// Reads use pooled connections on the thread pool; writes run on one dedicated writer thread; scans and
/// rebuilds run one at a time.
/// </summary>
public sealed partial class LibraryService : ILibrary, IPlayHistory, IDisposable
{
    public const string LibraryFileName = "library.db";
    public const string UserDataFileName = "userdata.db";
    public const string ScanLogFileName = "scan.log";

    /// <summary>A system that takes this long to scan gets its own line in the scan log.</summary>
    private static readonly TimeSpan SlowSystem = TimeSpan.FromSeconds(1);

    private readonly string _libraryPath;
    private readonly FileLog _scanLog;
    private readonly string _userPath;
    private readonly TimeProvider _clock;
    private readonly RomScanner _scanner = new();
    private readonly SemaphoreSlim _jobLock = new(1, 1);
    private readonly DbWriter _writer;
    private readonly ReaderPool _readers;
    private AppConfig _config;

    private LibraryService(AppConfig config, string dataDir, TimeProvider clock, LibraryOpenOutcome outcome, string? reason)
    {
        _config = config;
        _clock = clock;
        DataDir = dataDir;
        _libraryPath = Path.Combine(dataDir, LibraryFileName);
        _userPath = Path.Combine(dataDir, UserDataFileName);
        _scanLog = new FileLog(ScanLogPath(dataDir), "scan.1.log", clock);
        OpenOutcome = outcome;
        RecreatedBecause = reason;
        _writer = new DbWriter(() => Sqlite.Open(_libraryPath, attachUserData: _userPath), "Library writer");
        _readers = new ReaderPool(() => Sqlite.Open(_libraryPath, queryOnly: true, attachUserData: _userPath));
    }

    /// <summary>
    /// <see cref="LibraryOpenOutcome.Created"/> or <see cref="LibraryOpenOutcome.Recreated"/> mean the library is
    /// empty: run <see cref="RescanAsync"/> for every system.
    /// </summary>
    public LibraryOpenOutcome OpenOutcome { get; }

    /// <summary>library.db, userdata.db, scraped/ and, unless settings.toml names another, the media folder live here.</summary>
    public string DataDir { get; }

    /// <summary>
    /// The media folder (A4): <c>[paths] media</c> in the current <see cref="Config"/> (2026-10-04), else
    /// <c>DataDir/media</c>. It follows the config, so a new one applies at once; rescan to index it.
    /// </summary>
    public string MediaDir => MediaFolder.Of(Config.Settings, DataDir);

    /// <summary>A stored media path's file (<c>media/ps2/covers/Game.png</c>) in the current media folder.</summary>
    public string MediaPath(string stored) => MediaFolder.FullPath(MediaDir, RommArtDir, stored);

    /// <summary>Where RomM's art for remote games is kept (<see cref="MediaFolder.RommArtDir"/>, A5 RomM, "Art on demand").</summary>
    public string RommArtDir => MediaFolder.RommArtDir(DataDir);

    /// <summary>
    /// The scan log, <c>DataDir/logs/scan.log</c>: when a scan starts, each system that took a second or more (its
    /// listing and media times, files seen and playlists read, written as it finishes, so a scan that hangs shows
    /// which systems are still out), and how it ended. About 1 MB, then <c>scan.1.log</c>.
    /// </summary>
    public string ScanLogPath() => ScanLogPath(DataDir);

    private static string ScanLogPath(string dataDir) => Path.Combine(dataDir, "logs", ScanLogFileName);

    /// <summary>Why library.db was recreated, if it was.</summary>
    public string? RecreatedBecause { get; }

    /// <summary>Play sessions a crashed launcher left open, which opening the library closed.</summary>
    public int ClosedOrphanSessions { get; private set; }

    /// <summary>How many systems are scanned at once (each on its own thread).</summary>
    public int ScanParallelism { get; set; } = DefaultScanParallelism;

    /// <summary>
    /// On a NAS, an unchanged rescan of 14 systems took 2.9 s one at a time, 1.5 s with 4 at once, and 1.4 s
    /// with 8 or 14 (docs/perf/m2-core.md). Local scans neither gain nor lose.
    /// </summary>
    public const int DefaultScanParallelism = 8;

    /// <summary>
    /// Whether scans index the media folder, <c>&lt;media folder&gt;/&lt;system&gt;/&lt;folder&gt;/</c> (art, videos and per-game
    /// models). Off indexes nothing and leaves existing rows alone. Set it before scanning.
    /// </summary>
    public bool IndexMedia { get; set; }

    /// <summary>
    /// The Steam client, whose installed games a scan of the Steam system first keeps shortcuts for while
    /// <c>[scanning] find_steam_games</c> is on (<see cref="SteamLibrarySync"/>); null never does. Set it before scanning.
    /// </summary>
    public ISteamClient? Steam { get; set; }

    /// <summary>
    /// A game's media rows changed: a rescan indexed new or changed media files, a scrape saved media, a game
    /// was cleared, or derivatives were baked (M6). Raised on a worker thread after the change is committed, so the
    /// grid can rebind the games it shows without reloading their models.
    /// </summary>
    public event EventHandler<MediaChangedEventArgs>? MediaChanged;

    internal void RaiseMediaChanged(IReadOnlyList<GameKey>? games) => MediaChanged?.Invoke(this, new MediaChangedEventArgs(games));

    /// <summary>Config for the next query or scan. Takes effect at once; rescan to apply new ROM folders.</summary>
    public AppConfig Config
    {
        get => Volatile.Read(ref _config);
        set => Volatile.Write(ref _config, value ?? throw new ArgumentNullException(nameof(value)));
    }

    /// <summary>
    /// Prepares both databases in <paramref name="dataDir"/> (creating, migrating, backing up) on the thread
    /// pool, and opens the library.
    /// </summary>
    /// <exception cref="DatabaseTooNewException">userdata.db is newer than this build. It's left untouched.</exception>
    public static async Task<LibraryService> OpenAsync(
        AppConfig config, string dataDir, TimeProvider? clock, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(config);
        ArgumentNullException.ThrowIfNull(dataDir);
        var time = clock ?? TimeProvider.System;
        var (outcome, reason) = await Task.Run(() =>
        {
            Directory.CreateDirectory(dataDir);
            UserDatabase.Prepare(Path.Combine(dataDir, UserDataFileName), time);
            var result = LibraryDatabase.Prepare(Path.Combine(dataDir, LibraryFileName), out var why);
            return (result, why);
        }, cancellationToken).ConfigureAwait(false);

        var service = new LibraryService(config, dataDir, time, outcome, reason);
        try
        {
            service.ClosedOrphanSessions = await service._writer.RunAsync(connection =>
            {
                LibraryStore.RekeyAliases(connection, config);
                return LibraryStore.CloseOrphanedSessions(connection);
            }, cancellationToken).ConfigureAwait(false);
        }
        catch
        {
            service.Dispose();
            throw;
        }

        return service;
    }

    public Task<IReadOnlyList<SystemSummary>> GetSystemsAsync(CancellationToken cancellationToken)
    {
        var config = Config;
        return _readers.RunAsync<IReadOnlyList<SystemSummary>>(c => LibraryStore.GetSystems(c, config, ShowRemote), cancellationToken);
    }

    public Task<GameList> GetGamesAsync(string systemId, CancellationToken cancellationToken) =>
        GetGamesAsync(systemId, default, cancellationToken);

    public Task<GameList> GetGamesAsync(string systemId, GamesOrdering ordering, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(systemId);
        var profile = Profile;
        return _readers.RunAsync(c => new GameList(systemId, LibraryStore.GetGames(c, systemId, ordering, profile, 256, ShowRemote)), cancellationToken);
    }

    public Task<IReadOnlyList<GameMediaRow>> GetGameMediaAsync(string systemId, IReadOnlyList<string> kinds, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(systemId);
        ArgumentNullException.ThrowIfNull(kinds);
        return kinds.Count == 0
            ? Task.FromResult<IReadOnlyList<GameMediaRow>>([])
            : _readers.RunAsync<IReadOnlyList<GameMediaRow>>(c => LibraryStore.GetGameMedia(c, systemId, kinds), cancellationToken);
    }

    public Task<IReadOnlyList<GameMediaRow>> GetGameMediaAsync(IReadOnlyList<long> gameIds, IReadOnlyList<string> kinds, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(gameIds);
        ArgumentNullException.ThrowIfNull(kinds);
        return kinds.Count == 0 || gameIds.Count == 0
            ? Task.FromResult<IReadOnlyList<GameMediaRow>>([])
            : _readers.RunAsync<IReadOnlyList<GameMediaRow>>(c => LibraryStore.GetGameMedia(c, gameIds, kinds), cancellationToken);
    }

    public Task<IReadOnlyList<GameMediaRow>> GetGameMediaAsync(IReadOnlyList<string> systemIds, IReadOnlyList<string> kinds, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(systemIds);
        ArgumentNullException.ThrowIfNull(kinds);
        return kinds.Count == 0 || systemIds.Count == 0
            ? Task.FromResult<IReadOnlyList<GameMediaRow>>([])
            : _readers.RunAsync<IReadOnlyList<GameMediaRow>>(c => LibraryStore.GetGameMedia(c, systemIds, kinds), cancellationToken);
    }

    public Task<IReadOnlyList<GameMediaRow>> GetAllGameMediaAsync(IReadOnlyList<string> kinds, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(kinds);
        return kinds.Count == 0
            ? Task.FromResult<IReadOnlyList<GameMediaRow>>([])
            : _readers.RunAsync<IReadOnlyList<GameMediaRow>>(c => LibraryStore.GetAllGameMedia(c, kinds), cancellationToken);
    }

    public Task<IReadOnlyList<VirtualGameRow>> GetFavouritesAsync(GamesOrdering ordering, CancellationToken cancellationToken)
    {
        var config = Config;
        return _readers.RunAsync<IReadOnlyList<VirtualGameRow>>(c => LibraryStore.GetFavourites(c, ordering, config, ShowRemote), cancellationToken);
    }

    public Task<IReadOnlyList<VirtualGameRow>> GetRecentlyPlayedAsync(int limit, CancellationToken cancellationToken)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(limit);
        var config = Config;
        return _readers.RunAsync<IReadOnlyList<VirtualGameRow>>(c => LibraryStore.GetRecentlyPlayed(c, limit, config, ShowRemote), cancellationToken);
    }

    public Task<IReadOnlyList<VirtualGameRow>> GetGamesAsync(IReadOnlyList<string> systemIds, GamesOrdering ordering, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(systemIds);
        var config = Config;
        return systemIds.Count == 0
            ? Task.FromResult<IReadOnlyList<VirtualGameRow>>([])
            : _readers.RunAsync<IReadOnlyList<VirtualGameRow>>(c => LibraryStore.GetGames(c, systemIds, ordering, config, ShowRemote), cancellationToken);
    }

    public Task<IReadOnlyList<VirtualGameRow>> GetAllGamesAsync(GamesOrdering ordering, CancellationToken cancellationToken)
    {
        var config = Config;
        return _readers.RunAsync<IReadOnlyList<VirtualGameRow>>(c => LibraryStore.GetAllGames(c, ordering, config, ShowRemote), cancellationToken);
    }

    public Task<GameDetails?> GetGameAsync(long gameId, CancellationToken cancellationToken)
    {
        var profile = Profile;
        return _readers.RunAsync(c => LibraryStore.GetGame(c, gameId, profile), cancellationToken);
    }

    public Task<GameDetails?> GetGameAsync(GameKey game, CancellationToken cancellationToken)
    {
        var profile = Profile;
        return _readers.RunAsync(c => LibraryStore.GetGame(c, game, profile), cancellationToken);
    }

    /// <summary>Every media row of a game (M7).</summary>
    public Task<IReadOnlyList<GameMediaInfo>> GetGameMediaInfoAsync(long gameId, CancellationToken cancellationToken) =>
        _readers.RunAsync<IReadOnlyList<GameMediaInfo>>(c => LibraryStore.GetGameMediaInfo(c, gameId), cancellationToken);

    /// <summary>A game's media as its details screen shows it: its media rows, then RomM's art of the kinds it has none of (A5 RomM, "Art on demand").</summary>
    public Task<IReadOnlyList<GameMediaInfo>> GetShownMediaInfoAsync(long gameId, CancellationToken cancellationToken) =>
        _readers.RunAsync<IReadOnlyList<GameMediaInfo>>(c => LibraryStore.GetGameMediaInfo(c, gameId, rommArt: true), cancellationToken);

    /// <summary>A game's title and metadata with the scraped values and the user's apart, for editing (M7). Null if it isn't in the library.</summary>
    public Task<GameMetadataEdit?> GetMetadataEditAsync(GameKey game, CancellationToken cancellationToken) =>
        _readers.RunAsync(c => LibraryStore.GetMetadataEdit(c, game), cancellationToken);

    public Task SetEmulatorOverrideAsync(GameKey game, string? emulatorId, CancellationToken cancellationToken)
    {
        var id = string.IsNullOrWhiteSpace(emulatorId) ? null : emulatorId.Trim();
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetEmulatorOverride(c, game, id);
            return true;
        }, cancellationToken);
    }

    public Task SetShaderOverrideAsync(GameKey game, string? shader, CancellationToken cancellationToken) =>
        _writer.RunAsync(c =>
        {
            LibraryStore.SetShaderOverride(c, game, shader);
            return true;
        }, cancellationToken);

    public Task SetBrowserOptionsAsync(GameKey game, Launching.BrowserGameOptions options, CancellationToken cancellationToken) =>
        _writer.RunAsync(c =>
        {
            LibraryStore.SetBrowserOptions(c, game, options);
            return true;
        }, cancellationToken);

    public Task SetGameTemplateAsync(GameKey game, string? templateId, CancellationToken cancellationToken)
    {
        var id = string.IsNullOrWhiteSpace(templateId) ? null : templateId.Trim();
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetGameTemplate(c, game, id);
            return true;
        }, cancellationToken);
    }

    public Task<IReadOnlyList<string>> GetChosenGameTemplatesAsync(CancellationToken cancellationToken) =>
        _readers.RunAsync<IReadOnlyList<string>>(LibraryStore.GetChosenTemplates, cancellationToken);

    public Task<long> BeginSessionAsync(GameKey game, string emulatorId, string profile, DateTimeOffset startedAt, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(emulatorId);
        ArgumentNullException.ThrowIfNull(profile);
        var started = startedAt.ToUnixTimeMilliseconds();
        return _writer.RunAsync(c => LibraryStore.BeginSession(c, game, emulatorId, profile, started), cancellationToken);
    }

    public Task EndSessionAsync(PlaySessionEnd end, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(end);
        return _writer.RunAsync(c =>
        {
            LibraryStore.EndSession(c, end);
            return true;
        }, cancellationToken);
    }

    public Task<PlayStats?> GetPlayStatsAsync(GameKey game, CancellationToken cancellationToken)
    {
        var profile = Profile;
        return _readers.RunAsync(c => LibraryStore.GetPlayStats(c, game, profile), cancellationToken);
    }

    public Task SetFavouriteAsync(GameKey game, bool favourite, CancellationToken cancellationToken)
    {
        var now = _clock.GetUtcNow().ToUnixTimeMilliseconds();
        var profile = Profile;
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetFavourite(c, game, favourite, profile, now);
            return true;
        }, cancellationToken);
    }

    /// <summary>
    /// Gives the favourites and play history of profile <paramref name="from"/> to <paramref name="to"/>; '' is what
    /// there is with no profiles (A5 Profiles). The settings call it when the first profile is made and the last removed.
    /// </summary>
    public Task MoveUserDataAsync(string from, string to, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(from);
        ArgumentNullException.ThrowIfNull(to);
        return _writer.RunAsync(c =>
        {
            LibraryStore.MoveUserData(c, from, to);
            return true;
        }, cancellationToken);
    }

    /// <summary>The full path of each of the system's games' files (A5 Profiles: finding their saves).</summary>
    public Task<IReadOnlyList<string>> GetRomPathsAsync(string systemId, CancellationToken cancellationToken) =>
        _readers.RunAsync<IReadOnlyList<string>>(c => LibraryStore.LoadRomPaths(c, systemId), cancellationToken);

    /// <summary>The current profile's id in the user data, '' with no profiles (A5 Profiles): <see cref="Config"/>'s.</summary>
    private string Profile => LibraryStore.ProfileOf(Config);

    public Task SetTitleOverrideAsync(GameKey game, string? title, CancellationToken cancellationToken)
    {
        var trimmed = string.IsNullOrWhiteSpace(title) ? null : title.Trim();
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetTitleOverride(c, game, trimmed);
            return true;
        }, cancellationToken);
    }

    public Task SetSortTitleOverrideAsync(GameKey game, string? sortTitle, CancellationToken cancellationToken)
    {
        var trimmed = string.IsNullOrWhiteSpace(sortTitle) ? null : sortTitle.Trim();
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetSortTitleOverride(c, game, trimmed);
            return true;
        }, cancellationToken);
    }

    public Task SetMetadataOverrideAsync(GameKey game, MetadataOverride values, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(values);
        static string? Clean(string? value) => string.IsNullOrWhiteSpace(value) ? null : value.Trim();
        var cleaned = new MetadataOverride(
            Clean(values.Description), Clean(values.ReleaseDate), Clean(values.Developer), Clean(values.Publisher),
            Clean(values.Genre), Clean(values.Players), values.Rating is { } r ? Math.Clamp(r, 0, 1) : null);
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetMetadataOverride(c, game, cleaned);
            return true;
        }, cancellationToken);
    }

    /// <summary>A read on a pooled connection on the thread pool (the scraping services' queries).</summary>
    internal Task<T> ReadAsync<T>(Func<SqliteConnection, T> work, CancellationToken cancellationToken) =>
        _readers.RunAsync(work, cancellationToken);

    /// <summary>A job on the writer thread (the scraping services' writes).</summary>
    internal Task<T> WriteAsync<T>(Func<SqliteConnection, T> work, CancellationToken cancellationToken) =>
        _writer.RunAsync(work, cancellationToken);

    public Task SetHiddenAsync(GameKey game, bool hidden, CancellationToken cancellationToken) =>
        _writer.RunAsync(c =>
        {
            LibraryStore.SetHidden(c, game, hidden);
            return true;
        }, cancellationToken);

    /// <summary>
    /// What deleting a game would delete (2026-10-03): its file and, for a playlist, the files it lists. Reads the
    /// playlists from disk on the thread pool. Null if the game isn't in the library.
    /// </summary>
    public async Task<GameDeletePlan?> PlanDeleteAsync(GameKey game, CancellationToken cancellationToken)
    {
        var profile = Profile;
        var (details, playlists) = await _readers.RunAsync(
            c => (LibraryStore.GetGame(c, game, profile), LibraryStore.LoadPlaylists(c, game.SystemId)), cancellationToken).ConfigureAwait(false);
        return details is null
            ? null
            : await Task.Run(() => GameDeleter.Plan(details, playlists), cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// Deletes the files of <paramref name="plan"/> (the game's own file first: if it can't go, nothing does), then
    /// takes the game out of the library, without a rescan. Waits for a running scan, which could otherwise add the
    /// game back from a listing made before the delete. userdata.db and the media folder keep its rows and files, as
    /// for any file that disappears, so adding the game again brings them back.
    /// </summary>
    public async Task<GameDeleteResult> DeleteGameAsync(GameDeletePlan plan, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(plan);
        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var (result, deletedKeys) = await Task.Run(() => GameDeleter.Delete(plan), CancellationToken.None).ConfigureAwait(false);
            if (result.Deleted)
            {
                await _writer.RunAsync(c =>
                {
                    LibraryStore.RemoveDeletedGame(c, plan.Game, deletedKeys);
                    return true;
                }, CancellationToken.None).ConfigureAwait(false);
            }

            return result;
        }
        finally
        {
            _jobLock.Release();
        }
    }

    public Task<ScanSummary> RescanAsync(
        string? systemId, IProgress<JobProgress>? progress, CancellationToken cancellationToken) =>
        RescanAsync(systemId, RescanMedia.All, progress, cancellationToken);

    public async Task<ScanSummary> RescanAsync(
        string? systemId, RescanMedia media, IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        var config = Config;
        IReadOnlyList<SystemConfig> systems;
        if (systemId is null)
        {
            systems = config.Systems;
        }
        else
        {
            var system = config.FindSystem(systemId)
                ?? throw new ArgumentException($"'{systemId}' isn't an enabled system.", nameof(systemId));
            systems = [system];
        }

        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var stopwatch = Stopwatch.StartNew();
            var indexMedia = IndexMedia;
            var onlyWhereNew = indexMedia && media == RescanMedia.SystemsWithNewGames;
            var caches = await _readers.RunAsync(
                c => systems.Select(s => new ScanCache(
                    LibraryStore.LoadPlaylists(c, s.Id),
                    indexMedia ? LibraryStore.LoadMedia(c, s.Id) : null,
                    onlyWhereNew ? LibraryStore.LoadGameKeys(c, s.Id).ToHashSet(StringComparer.Ordinal) : null,
                    indexMedia ? LibraryStore.LoadGameKeys(c, s.Id, remoteOnly: true) : [])).ToList(),
                cancellationToken).ConfigureAwait(false);
            var scans = await Task.Run(() => Scan(systems, caches, indexMedia, media, progress, cancellationToken), cancellationToken).ConfigureAwait(false);
            var keepOnly = systemId is null ? config.Systems.Select(s => s.Id).ToHashSet(StringComparer.Ordinal) : null;
            var now = _clock.GetUtcNow().ToUnixTimeMilliseconds();
            var mediaChanged = new List<GameKey>();
            var summaries = await _writer.RunAsync(
                c =>
                {
                    var added = new List<GameKey>();
                    var written = LibraryStore.Apply(c, scans.Roms, scans.Media, keepOnly, now, added, mediaChanged);

                    // Games that are new to the library get their scraped metadata back from saved responses, if any (M4).
                    ScrapedRestore.Apply(c, DataDir, config, added, added.Count == 0 ? new Dictionary<GameKey, IReadOnlyList<string>>() : ScrapeStore.ManualOrders(c));
                    return written;
                }, cancellationToken).ConfigureAwait(false);
            if (mediaChanged.Count > 0)
            {
                RaiseMediaChanged(mediaChanged);
            }

            return Logged(new ScanSummary(summaries, scans.Diagnostics(), stopwatch.Elapsed, scans.Timings));
        }
        finally
        {
            _jobLock.Release();
        }
    }

    /// <summary>Writes how a scan ended to the scan log (the writes to library.db included in its time).</summary>
    private ScanSummary Logged(ScanSummary summary)
    {
        _scanLog.Write(LogLevel.Info, string.Create(CultureInfo.InvariantCulture,
            $"Scan finished in {summary.Elapsed.TotalSeconds:0.0} s: {summary.Added:N0} added, {summary.Updated:N0} updated, {summary.Removed:N0} removed, {summary.Unchanged:N0} unchanged."));
        return summary;
    }

    /// <summary>
    /// Indexes one system's media folder again, without scanning its ROM folders (the import and art services, after
    /// they write or remove a file), and raises <see cref="MediaChanged"/> for the games whose rows changed. Needs
    /// <see cref="IndexMedia"/>. Returns those games.
    /// </summary>
    public async Task<IReadOnlyList<GameKey>> RefreshMediaAsync(string systemId, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(systemId);
        if (!IndexMedia)
        {
            throw new InvalidOperationException("IndexMedia is off, so there's no media to index.");
        }

        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var changed = await IndexMediaAsync(systemId, cancellationToken).ConfigureAwait(false);
            if (changed.Count > 0)
            {
                RaiseMediaChanged(changed);
            }

            return changed;
        }
        finally
        {
            _jobLock.Release();
        }
    }

    /// <summary>Indexes one system's media folder for every game it has, under the job lock the caller holds.</summary>
    private async Task<List<GameKey>> IndexMediaAsync(string systemId, CancellationToken cancellationToken)
    {
        var (cache, games) = await _readers.RunAsync(c => (LibraryStore.LoadMedia(c, systemId), LibraryStore.LoadGameKeys(c, systemId)), cancellationToken).ConfigureAwait(false);
        var scan = await Task.Run(() => MediaScanner.Scan(MediaDir, systemId, cache, games, cancellationToken), cancellationToken).ConfigureAwait(false);
        return await _writer.RunAsync(c =>
        {
            var changed = new List<GameKey>();
            LibraryStore.ApplyMediaOnly(c, systemId, scan, changed);
            return changed;
        }, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>The media clean-up's log, <c>DataDir/logs/media-cleanup.log</c>: every file archived or deleted.</summary>
    public string MediaCleanupLogPath() => Path.Combine(DataDir, "logs", MediaCleanup.LogFileName);

    /// <summary>
    /// What a media clean-up would take on (A4, "Cleaning up the media folder"): one system's (<paramref name="systemId"/>)
    /// or every enabled system's media no game would use. It rescans the ROM folders first, so a drive back since the last
    /// scan brings its games back before anything counts as unused, and it leaves out a system whose ROM folders can't
    /// all be reached now, or that was never scanned, naming it when it has a media folder.
    /// </summary>
    /// <exception cref="ArgumentException"><paramref name="systemId"/> isn't an enabled system.</exception>
    public async Task<MediaCleanupPlan> PlanMediaCleanupAsync(string? systemId, IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        await RescanAsync(systemId, RescanMedia.SystemsWithNewGames, progress, cancellationToken).ConfigureAwait(false);
        var config = Config;
        var systems = systemId is null ? config.Systems : [config.FindSystem(systemId)!];
        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var (scanned, keys) = await _readers.RunAsync(c => (
                LibraryStore.GetSystems(c, config).Where(s => s.ScannedAt is not null).Select(s => s.SystemId).ToHashSet(StringComparer.Ordinal),
                systems.ToDictionary(s => s.Id, s => KeepKeys(c, s.Id), StringComparer.Ordinal)), cancellationToken).ConfigureAwait(false);
            var mediaDir = MediaDir;
            return await Task.Run(() =>
            {
                var files = new List<MediaCleanupFile>();
                var skipped = new List<string>();
                var diagnostics = new List<Diagnostic>();
                foreach (var system in systems)
                {
                    if (!scanned.Contains(system.Id) || !RomFoldersThere(system))
                    {
                        if (Directory.Exists(Path.Combine(mediaDir, system.Id)))
                        {
                            skipped.Add(system.Id);
                        }

                        continue;
                    }

                    files.AddRange(MediaCleanup.Find(mediaDir, system.Id, keys[system.Id], diagnostics, cancellationToken));
                }

                var log = new FileLog(MediaCleanupLogPath(), "media-cleanup.1.log", _clock);
                foreach (var diagnostic in diagnostics)
                {
                    log.Write(LogLevel.Warning, diagnostic.ToString());
                }

                return new MediaCleanupPlan(systemId, files, files.Sum(f => f.SizeBytes), skipped);
            }, cancellationToken).ConfigureAwait(false);
        }
        finally
        {
            _jobLock.Release();
        }
    }

    /// <summary>
    /// Archives or deletes a clean-up's files (<see cref="PlanMediaCleanupAsync"/>), each one logged. A file a game now
    /// uses (a scan added the game since the plan) is left alone. No library row changes: no game used these files.
    /// Cancelling stops between files; the result says what was done.
    /// </summary>
    public async Task<MediaCleanupResult> CleanUpMediaAsync(
        MediaCleanupPlan plan, MediaCleanupAction action, IProgress<MediaMoveProgress>? progress, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(plan);
        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var systems = plan.Files.Select(f => f.SystemId).Distinct(StringComparer.Ordinal).ToList();
            var keep = await _readers.RunAsync(
                c => systems.ToDictionary(id => id, id => MediaScanner.MatchKeys(KeepKeys(c, id)), StringComparer.Ordinal),
                cancellationToken).ConfigureAwait(false);
            var files = plan.Files.Where(f => !keep[f.SystemId].Contains(f.MatchKey)).ToList();
            var mediaDir = MediaDir;
            var log = new FileLog(MediaCleanupLogPath(), "media-cleanup.1.log", _clock);
            log.Write(LogLevel.Info, string.Create(CultureInfo.InvariantCulture,
                $"{(action == MediaCleanupAction.Archive ? "Archiving" : "Deleting")} {files.Count} unused file(s) in {mediaDir}{(plan.SystemId is { } id ? $", {id} only" : string.Empty)}."));
            var result = await Task.Run(
                () => MediaCleanup.Run(mediaDir, files, action, _clock.GetLocalNow(), log, progress, cancellationToken),
                CancellationToken.None).ConfigureAwait(false);
            return result with { Kept = plan.Files.Count - files.Count };
        }
        finally
        {
            _jobLock.Release();
        }
    }

    /// <summary>The keys a system's media may be named after: its games', and the files its playlists hide, which are on disk too.</summary>
    private static List<string> KeepKeys(SqliteConnection connection, string systemId)
    {
        var keys = LibraryStore.LoadGameKeys(connection, systemId);
        foreach (var playlist in LibraryStore.LoadPlaylists(connection, systemId).Values)
        {
            keys.AddRange(playlist.Refs);
        }

        return keys;
    }

    /// <summary>
    /// Whether a scan now would see the system's games: its default folder (or an alias's) exists, or every folder it
    /// lists does. Otherwise its games may just be out of sight (A4 Missing folders), so its media isn't judged.
    /// </summary>
    private static bool RomFoldersThere(SystemConfig system) =>
        system.RomDirSource == RomDirSource.Default ? system.RomDirs.Any(Directory.Exists) : system.RomDirs.All(Directory.Exists);

    /// <summary>
    /// Indexes one game's files of one <paramref name="kind"/> again (the art and model services, after they write or
    /// remove one), with every game sharing their name (<see cref="MediaStore.NameOf"/>), by looking up the names the
    /// files can have instead of listing the system's media folder (<see cref="MediaScanner.Probe"/>), and raises
    /// <see cref="MediaChanged"/> for the games whose rows changed. Needs <see cref="IndexMedia"/>. Returns those games.
    /// </summary>
    public async Task<IReadOnlyList<GameKey>> RefreshGameMediaAsync(GameKey game, string kind, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(kind);
        if (!IndexMedia)
        {
            throw new InvalidOperationException("IndexMedia is off, so there's no media to index.");
        }

        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var changed = await ProbeGameMediaAsync(game, kind, cancellationToken).ConfigureAwait(false);
            if (changed.Count > 0)
            {
                RaiseMediaChanged(changed);
            }

            return changed;
        }
        finally
        {
            _jobLock.Release();
        }
    }

    /// <summary>One game's files of one kind indexed again by their names (<see cref="RefreshGameMediaAsync"/>), under the job lock the caller holds.</summary>
    private async Task<List<GameKey>> ProbeGameMediaAsync(GameKey game, string kind, CancellationToken cancellationToken)
    {
        var (games, cache) = await _readers.RunAsync(c =>
        {
            var sharing = LibraryStore.LoadGamesSharingMedia(c, game);
            return (sharing, LibraryStore.LoadMediaOf(c, sharing, kind));
        }, cancellationToken).ConfigureAwait(false);
        if (games.Count == 0)
        {
            return [];
        }

        var files = await Task.Run(() => MediaScanner.Probe(MediaDir, game.SystemId, kind, games.Select(g => g.RelPath), cache), cancellationToken).ConfigureAwait(false);
        return await _writer.RunAsync(c =>
        {
            var keys = new List<GameKey>();
            LibraryStore.ApplyGameMedia(c, game.SystemId, kind, games, files, keys);
            return keys;
        }, cancellationToken).ConfigureAwait(false);
    }

    public async Task<ScanSummary> RebuildAsync(IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        var config = Config;
        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var stopwatch = Stopwatch.StartNew();
            var rebuildPath = _libraryPath + ".rebuild";
            var indexMedia = IndexMedia;

            // The new file has no userdata.db attached: the manual matches (for the restore's merge order) are read first.
            var manualOrders = await _readers.RunAsync(ScrapeStore.ManualOrders, cancellationToken).ConfigureAwait(false);
            var (scans, summaries) = await Task.Run(() =>
            {
                // Offline and from scratch: no playlist or header cache, nothing from the current library.
                Sqlite.DeleteFiles(rebuildPath);
                LibraryDatabase.Prepare(rebuildPath, out _);
                var scanned = Scan(config.Systems, null, indexMedia, RescanMedia.All, progress, cancellationToken);
                using var connection = Sqlite.Open(rebuildPath);
                var added = new List<GameKey>();
                var written = LibraryStore.Apply(
                    connection, scanned.Roms, scanned.Media, null, _clock.GetUtcNow().ToUnixTimeMilliseconds(), added);

                // Scraped metadata and matches come back from saved responses, if any, offline (M4); media is indexed from disk.
                ScrapedRestore.Apply(connection, DataDir, config, added, manualOrders);

                // The RomM server's games come back from its catalogue, offline, with their media (A5 RomM).
                RebuildRemote(connection, config, indexMedia, cancellationToken);

                // Leave a single self-contained file behind, with no -wal to carry over.
                MigrationRunner.Execute(connection, "PRAGMA journal_mode = DELETE");
                return (scanned, written);
            }, cancellationToken).ConfigureAwait(false);

            progress?.Report(new JobProgress("swap", 0, 1));
            await _writer.RunDisconnectedAsync(
                () => _readers.Exclusive(() =>
                {
                    SqliteConnection.ClearAllPools();
                    File.Delete(_libraryPath + "-wal");
                    File.Delete(_libraryPath + "-shm");
                    File.Move(rebuildPath, _libraryPath, overwrite: true);
                }),
                CancellationToken.None).ConfigureAwait(false);
            progress?.Report(new JobProgress("swap", 1, 1));
            RaiseMediaChanged(null);
            return Logged(new ScanSummary(summaries, scans.Diagnostics(), stopwatch.Elapsed, scans.Timings));
        }
        finally
        {
            _jobLock.Release();
        }
    }

    public void Dispose()
    {
        _writer.Dispose();
        _readers.Dispose();
        _jobLock.Dispose();
    }

    /// <summary>
    /// Scans systems in parallel on dedicated threads. Scanning is latency-bound on network shares (every
    /// listing refill is a round trip), and blocking that many thread-pool threads would starve the pool.
    /// Results keep config order, so the writes and diagnostics don't depend on timing.
    /// </summary>
    private ScanResults Scan(
        IReadOnlyList<SystemConfig> systems,
        IReadOnlyList<ScanCache>? caches,
        bool indexMedia,
        RescanMedia mediaMode,
        IProgress<JobProgress>? progress,
        CancellationToken cancellationToken)
    {
        var count = systems.Count;
        var results = new SystemScan[count];
        var media = new MediaScan?[count];
        var timings = new SystemScanTiming[count];
        var next = -1;
        var done = 0;
        var mediaDir = MediaDir;
        var steam = Config.Settings.Scanning.FindSteamGames ? Steam : null;
        Exception? failure = null;
        var threadCount = Math.Clamp(ScanParallelism, 1, Math.Max(count, 1));
        progress?.Report(new JobProgress("scan", 0, count));
        var folders = !indexMedia ? "ROM folders" : mediaMode == RescanMedia.SystemsWithNewGames ? "ROM folders, and media folders of systems with new games" : "ROM and media folders";
        _scanLog.Write(LogLevel.Info, $"Scan started: {count} system(s), {threadCount} at a time; {folders}.");

        void Work()
        {
            while (Volatile.Read(ref failure) is null)
            {
                var i = Interlocked.Increment(ref next);
                if (i >= count)
                {
                    return;
                }

                try
                {
                    // Names the system for the progress card; Done and Total are the finished reports' to give.
                    progress?.Report(new JobProgress("scanning", 0, count, systems[i].Name));
                    var started = Stopwatch.GetTimestamp();
                    if (systems[i].Id == SteamLibrarySync.SystemId && steam is not null)
                    {
                        SteamLibrarySync.Sync(systems[i], steam, _scanLog);
                    }

                    results[i] = _scanner.Scan(systems[i], caches?[i].Playlists, cancellationToken);
                    var listed = Stopwatch.GetElapsedTime(started);
                    if (indexMedia)
                    {
                        // Only the media of the games just found: their names, so nothing else's header is read.
                        var keys = new List<string>(results[i].Games.Count);
                        var known = caches?[i].GameKeys;
                        var anyNew = known is null;
                        foreach (var game in results[i].Games)
                        {
                            keys.Add(game.PathKey);
                            anyNew = anyNew || !known!.Contains(game.PathKey);
                        }

                        keys.AddRange(caches?[i].RemoteKeys ?? []);

                        // RescanMedia.SystemsWithNewGames: a system with no new game keeps its media rows (null leaves them alone).
                        if (anyNew)
                        {
                            media[i] = MediaScanner.Scan(mediaDir, systems[i].Id, caches?[i].Media, keys, cancellationToken);
                        }
                    }

                    timings[i] = new SystemScanTiming(
                        systems[i].Id, systems[i].Name, listed, Stopwatch.GetElapsedTime(started) - listed,
                        results[i].FilesSeen, results[i].PlaylistsRead);
                    if (timings[i].Total >= SlowSystem)
                    {
                        _scanLog.Write(LogLevel.Info, string.Create(CultureInfo.InvariantCulture,
                            $"{timings[i].Name}: {timings[i].Total.TotalSeconds:0.0} s (listing {timings[i].Listing.TotalSeconds:0.0} s, media {timings[i].Media.TotalSeconds:0.0} s), {timings[i].FilesSeen:N0} files, {timings[i].PlaylistsRead:N0} playlists read."));
                    }

                    progress?.Report(new JobProgress("scan", Interlocked.Increment(ref done), count));
                }
                catch (Exception e)
                {
                    Interlocked.CompareExchange(ref failure, e, null);
                }
            }
        }

        var threads = new Thread[threadCount];
        for (var t = 0; t < threads.Length; t++)
        {
            threads[t] = new Thread(Work) { IsBackground = true, Name = "ROM scan" };
            threads[t].Start();
        }

        foreach (var thread in threads)
        {
            thread.Join();
        }

        if (failure is not null)
        {
            _scanLog.Write(failure is OperationCanceledException ? LogLevel.Warning : LogLevel.Error, $"Scan stopped: {failure.Message}");
            ExceptionDispatchInfo.Throw(failure);
        }

        return new ScanResults(results, media, timings);
    }

    /// <summary>What the previous scan left in the library, so unchanged playlists and images aren't read again.</summary>
    /// <param name="GameKeys">
    /// The system's games before the scan, for <see cref="RescanMedia.SystemsWithNewGames"/>: its media folder is indexed
    /// only if the scan finds a game not among them. Null: always indexed.
    /// </param>
    /// <param name="RemoteKeys">The system's remote games (A5 RomM), whose media a scan indexes too, though it doesn't find their files.</param>
    private sealed record ScanCache(
        Dictionary<string, PlaylistEntry> Playlists, Dictionary<string, MediaEntry>? Media, HashSet<string>? GameKeys, List<string> RemoteKeys);

    /// <summary>Per system, in config order: the ROM scan and the media found (null when media isn't indexed).</summary>
    private sealed record ScanResults(IReadOnlyList<SystemScan> Roms, IReadOnlyList<MediaScan?> Media, IReadOnlyList<SystemScanTiming> Timings)
    {
        public List<Diagnostic> Diagnostics()
        {
            var diagnostics = new List<Diagnostic>();
            for (var i = 0; i < Roms.Count; i++)
            {
                diagnostics.AddRange(Roms[i].Diagnostics);
                if (Media[i] is { } media)
                {
                    diagnostics.AddRange(media.Diagnostics);
                }
            }

            return diagnostics;
        }
    }
}

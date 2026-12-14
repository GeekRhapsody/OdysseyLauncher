using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

/// <summary>A check's outcome, and whether it showed or hid the server's games.</summary>
public sealed record RommCheck(RommStatus Status, bool ShownChanged);

/// <summary>What a sync did to the catalogue, then to the library, and how long each took.</summary>
public sealed record RommSyncOutcome(RommSyncResult Catalogue, RommApplyResult Library, RommSyncTimes Times);

/// <summary>
/// A sync's stages: fetching from the server (into the catalogue), waiting for another library job, updating the
/// library, and indexing the media of the RomM games added or changed.
/// </summary>
public sealed record RommSyncTimes(TimeSpan Server, TimeSpan Waited, TimeSpan Library, TimeSpan Media);

/// <summary>
/// The launcher's RomM server (A5 RomM), for the app and <c>odyssey-scrape</c>: checks it, which shows its games while
/// it's online (and <c>[romm] show_remote</c> is on) and hides them otherwise; syncs its catalogue into the library;
/// applies the catalogue again without the network (after a platform's system changed); and forgets it. Syncs, applies
/// and forgets run one at a time. Network and file I/O: never on the main thread.
/// </summary>
public sealed partial class RommService : IDisposable
{
    private readonly LibraryService _library;
    private readonly Func<string?> _token;
    private readonly Func<string?, Action<string>, HttpClient> _clients;
    private readonly TimeProvider _clock;
    private readonly ILog _log;
    private readonly SemaphoreSlim _catalogue = new(1, 1);

    /// <param name="token">Reads the token (secrets.toml, <c>ODYSSEY_ROMM_TOKEN</c>) at each use, so a new one counts at once.</param>
    /// <param name="clients">Makes the HttpClients, as <see cref="RommConnection"/>'s do; tests pass one over a fake handler.</param>
    public RommService(
        LibraryService library, Func<string?> token, Func<string?, Action<string>, HttpClient>? clients = null, TimeProvider? clock = null, ILog? log = null)
    {
        ArgumentNullException.ThrowIfNull(library);
        ArgumentNullException.ThrowIfNull(token);
        _library = library;
        _token = token;
        _clients = clients ?? RommClient.CreateHttpClient;
        _clock = clock ?? TimeProvider.System;
        _log = log ?? new NullLog();
        Connection = new RommConnection(_clients, _clock, _log);
    }

    public RommConnection Connection { get; }

    private string CataloguePath => RommCatalogue.PathIn(_library.DataDir);

    /// <summary>Checks the server (<see cref="RommConnection.CheckAsync"/>), then shows or hides its games (<see cref="UpdateShown"/>).</summary>
    public async Task<RommCheck> CheckAsync(CancellationToken cancellationToken)
    {
        var status = await Connection.CheckAsync(_library.Config.Settings.Romm, _token(), cancellationToken).ConfigureAwait(false);
        return new RommCheck(status, UpdateShown());
    }

    /// <summary>
    /// Shows the server's games in the library (<see cref="LibraryService.ShowRemote"/>) while the last check found it
    /// online and <c>[romm] show_remote</c> is on, else hides them; true when that changed. Also for after a config change.
    /// </summary>
    public bool UpdateShown()
    {
        var show = Connection.Status.State == RommState.Online && _library.Config.Settings.Romm.ShowRemote;
        if (show == _library.ShowRemote)
        {
            return false;
        }

        _library.ShowRemote = show;
        return true;
    }

    /// <summary>
    /// Brings the catalogue up to date with the server (<see cref="RommSync"/>), then makes the library's remote games
    /// its ROMs (<see cref="LibraryService.ApplyRommAsync"/>), reporting "library" as soon as the server's part is done,
    /// since what's left has no counts. Throws <see cref="ProviderException"/> when the server fails, and
    /// <see cref="InvalidOperationException"/> without an address or a token.
    /// </summary>
    public async Task<RommSyncOutcome> SyncAsync(IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        var settings = _library.Config.Settings.Romm;
        var token = _token();
        if (settings.Url is not { } server || string.IsNullOrWhiteSpace(token))
        {
            throw new InvalidOperationException("RomM needs the server's address and a token.");
        }

        await _catalogue.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            using var http = _clients(settings.Certificate, static _ => { });
            var client = Client(server, token, http);
            var start = _clock.GetTimestamp();
            RommSyncResult sync;
            TimeSpan fetched;
            RommSnapshot snapshot;
            using (var catalogue = await Task.Run(() => RommCatalogue.Open(CataloguePath, server, _log), cancellationToken).ConfigureAwait(false))
            {
                sync = await RommSync.RunAsync(client, catalogue, progress, cancellationToken).ConfigureAwait(false);
                fetched = _clock.GetElapsedTime(start);
                progress?.Report(new JobProgress("library", 0, 0));
                snapshot = catalogue.Read();
            }

            var applied = await _library.ApplyRommAsync(snapshot, progress, cancellationToken).ConfigureAwait(false);
            var times = new RommSyncTimes(fetched, applied.Waited, _clock.GetElapsedTime(start) - fetched - applied.Waited - applied.Media, applied.Media);
            return new RommSyncOutcome(sync, applied, times);
        }
        finally
        {
            _catalogue.Release();
        }
    }

    /// <summary>
    /// Exchanges the code RomM shows for pairing (<see cref="RommAddress.ParsePairingCode"/>) for its token,
    /// which the caller saves in secrets.toml. Throws <see cref="ProviderException"/> when the server refuses the code or
    /// fails, and <see cref="InvalidOperationException"/> without an address.
    /// </summary>
    public async Task<RommPairing> PairAsync(string code, CancellationToken cancellationToken)
    {
        var settings = _library.Config.Settings.Romm;
        if (settings.Url is not { } server)
        {
            throw new InvalidOperationException("RomM needs the server's address.");
        }

        using var http = _clients(settings.Certificate, static _ => { });
        return await Client(server, null, http).ExchangeCodeAsync(code, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// The catalogue's platforms as the last sync left them, without the network, for choosing their systems; none
    /// without a server or a catalogue.
    /// </summary>
    public Task<IReadOnlyList<RommPlatform>> ReadPlatformsAsync(CancellationToken cancellationToken) =>
        WithCatalogueAsync<IReadOnlyList<RommPlatform>>(snapshot => Task.FromResult(snapshot?.Platforms ?? []), cancellationToken);

    /// <summary>
    /// The catalogue applied to the library again as it is, without the network: after <c>[romm.platforms]</c> changed.
    /// Null without a server or a catalogue.
    /// </summary>
    public Task<RommApplyResult?> ApplyCatalogueAsync(CancellationToken cancellationToken) =>
        WithCatalogueAsync(async snapshot => snapshot is null ? null : await _library.ApplyRommAsync(snapshot, null, cancellationToken).ConfigureAwait(false),
            cancellationToken);

    /// <summary>
    /// Forgets the server, for a disconnect: its games are hidden, the catalogue's file goes, and the library's remote
    /// games and links go with it, and their art.
    /// </summary>
    public async Task<RommApplyResult> ForgetAsync(CancellationToken cancellationToken)
    {
        await _catalogue.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            _library.ShowRemote = false;
            foreach (var suffix in (ReadOnlySpan<string>)["", "-wal", "-shm"])
            {
                if (File.Exists(CataloguePath + suffix))
                {
                    File.Delete(CataloguePath + suffix);
                }
            }

            var result = await _library.ApplyRommAsync(RommSnapshot.Empty, null, cancellationToken).ConfigureAwait(false);

            // The remote games' art went with their rows (A5 RomM, "Art on demand").
            if (Directory.Exists(_library.RommArtDir))
            {
                Directory.Delete(_library.RommArtDir, recursive: true);
            }

            return result;
        }
        finally
        {
            _catalogue.Release();
        }
    }

    /// <summary>
    /// What downloading <paramref name="game"/> takes (<see cref="RommDownloader.Plan"/>), from the catalogue, without
    /// the network: its files, what's already here, the free space, or why it can't be downloaded. Null when it isn't
    /// in the library or isn't a remote game any more.
    /// </summary>
    public async Task<RommDownloadPlan?> PlanDownloadAsync(GameKey game, CancellationToken cancellationToken)
    {
        var details = await _library.GetGameAsync(game, cancellationToken).ConfigureAwait(false);
        if (details is not { Remote: true, RommId: { } romId })
        {
            return null;
        }

        var found = await LockedAsync(
            () => Task.Run(() => _library.Config.Settings.Romm.Url is { } server && File.Exists(CataloguePath) ? FindRom(server, (int)romId) : null, cancellationToken),
            cancellationToken).ConfigureAwait(false);
        return found is { } rom
            ? await Task.Run(() => RommDownloader.Plan(details, rom.Rom, rom.Platform, _log), cancellationToken).ConfigureAwait(false)
            : new RommDownloadPlan(details, details.RomDir, [], 0, 0, null,
                "The server's catalogue doesn't have it any more. Sync with it (Settings > Library > RomM server), then try again.");
    }

    /// <summary>
    /// Downloads <paramref name="plan"/>'s game (<see cref="RommDownloader.DownloadAsync"/>), then makes it a local game
    /// (<see cref="LibraryService.MarkDownloadedAsync"/>); returns it as it is now, to launch. Throws
    /// <see cref="RommDownloadException"/> when it fails, and <see cref="InvalidOperationException"/> without an address or a token.
    /// </summary>
    public async Task<GameDetails> DownloadAsync(RommDownloadPlan plan, IProgress<RommDownloadProgress>? progress, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(plan);
        var settings = _library.Config.Settings.Romm;
        var token = _token();
        if (settings.Url is not { } server || string.IsNullOrWhiteSpace(token))
        {
            throw new InvalidOperationException("RomM needs the server's address and a token.");
        }

        using (var http = _clients(settings.Certificate, static _ => { }))
        {
            await Task.Run(() => RommDownloader.DownloadAsync(plan, http, server, token, _clock, progress, cancellationToken), cancellationToken)
                .ConfigureAwait(false);
        }

        _log.Write(LogLevel.Info, $"RomM: downloaded {plan.Game.Title} into {plan.Folder}.");
        await _library.MarkDownloadedAsync(plan.Game, CancellationToken.None).ConfigureAwait(false);
        return await _library.GetGameAsync(plan.Game.Key, CancellationToken.None).ConfigureAwait(false) ?? plan.Game with { Remote = false };
    }

    private (RommRom Rom, RommPlatform Platform)? FindRom(Uri server, int romId)
    {
        using var catalogue = RommCatalogue.Open(CataloguePath, server, _log);
        return catalogue.Find(romId);
    }

    private RommClient Client(Uri server, string? token, HttpClient http) =>
        new(server,
            token,
            new ScraperHttp(http, _clock, ScraperHttp.RealDelay(_clock), RetryPolicy.Default, _log),
            new ProviderGate(RommClient.Provider, 2, null, null, _clock, ScraperHttp.RealDelay(_clock)));

    /// <summary>Reads the catalogue (null without a server or one) and runs <paramref name="use"/> with it, one at a time with syncs and forgets.</summary>
    /// <param name="platforms">Picks the platforms whose ROMs are read (<see cref="RommCatalogue.ReadOn"/>); null: every ROM.</param>
    private Task<T> WithCatalogueAsync<T>(
        Func<RommSnapshot?, Task<T>> use, CancellationToken cancellationToken, Func<IReadOnlyList<RommPlatform>, IEnumerable<int>>? platforms = null) =>
        LockedAsync(async () =>
        {
            RommSnapshot? snapshot = null;
            if (_library.Config.Settings.Romm.Url is { } server && File.Exists(CataloguePath))
            {
                snapshot = await Task.Run(() =>
                {
                    using var catalogue = RommCatalogue.Open(CataloguePath, server, _log);
                    return platforms is null ? catalogue.Read() : catalogue.ReadOn(platforms);
                }, cancellationToken).ConfigureAwait(false);
            }

            return await use(snapshot).ConfigureAwait(false);
        }, cancellationToken);

    /// <summary>Runs <paramref name="use"/> while no sync, apply or forget changes the catalogue.</summary>
    private async Task<T> LockedAsync<T>(Func<Task<T>> use, CancellationToken cancellationToken)
    {
        await _catalogue.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            return await use().ConfigureAwait(false);
        }
        finally
        {
            _catalogue.Release();
        }
    }

    public void Dispose() => _catalogue.Dispose();
}

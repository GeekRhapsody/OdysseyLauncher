using System.Net;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

/// <summary>
/// RomM's art for its remote games, fetched only as it's shown (2026-12-11, A5 RomM, "Art on demand"), instead of every
/// game's after each sync: the grid asks for the games around the focus (<see cref="RequestAsync"/>, a queue the newest
/// request replaces), the details screen for one game's every kind (<see cref="FetchAsync"/>). Each file goes into
/// <c>DataDir/romm/art</c>, laid out as the media folder is (<see cref="MediaStore"/>), with a <c>romm_art</c> row the
/// grid's queries read after the media folder's; <see cref="LibraryService.MediaChanged"/> is raised for the games that
/// got some, at most every <see cref="RaiseEvery"/>. A game's art goes into the media folder only when it's downloaded
/// (a RomM scrape of it), after which <see cref="ForgetAsync"/> drops it here. Downloads go through a client of their
/// own, as the scraper's do (the certificate the user trusted, no redirects), 4 at a time; the art needs no token.
/// A kind the ROM has none of, or whose download failed, isn't asked again until <see cref="Reset"/> (after a sync).
/// The art lasts one session: <see cref="ClearAsync"/> empties the cache at start-up (2026-12-12).
/// Network and file I/O: never on the main thread.
/// </summary>
public sealed class RommArtCache : IDisposable
{
    private const int Workers = 4;

    /// <summary>The most often <see cref="LibraryService.MediaChanged"/> is raised for art arriving: each makes the grid read its list's media again.</summary>
    private static readonly TimeSpan RaiseEvery = TimeSpan.FromMilliseconds(300);

    /// <summary>An image's download; a video's or a manual's has <see cref="ScraperHttp.LongTimeout"/>.</summary>
    private static readonly TimeSpan ImageTimeout = TimeSpan.FromSeconds(30);

    private readonly LibraryService _library;
    private readonly ILog _log;
    private readonly Func<string?, HttpClient> _clients;
    private readonly TimeProvider _clock;
    private readonly CancellationTokenSource _shutdown = new();
    private readonly CancellationToken _stopping;
    private readonly object _lock = new();
    private readonly List<Work> _pending = [];
    private readonly HashSet<(long, string)> _busy = [];
    private readonly HashSet<(long, string)> _tried = [];
    private readonly List<GameKey> _arrived = [];
    private (string? Certificate, HttpClient Client)? _http;
    private Task _cleared = Task.CompletedTask;
    private int _running;
    private long _requests;
    private long _lastRaise;

    /// <param name="clients">Makes the client for the trusted certificate; <see cref="RommClient.CreateHttpClient"/> unless a test gives one.</param>
    public RommArtCache(LibraryService library, ILog? log = null, Func<string?, HttpClient>? clients = null, TimeProvider? clock = null)
    {
        ArgumentNullException.ThrowIfNull(library);
        _library = library;
        _log = log ?? new NullLog();
        _clients = clients ?? (certificate => RommClient.CreateHttpClient(certificate));
        _clock = clock ?? TimeProvider.System;
        _stopping = _shutdown.Token;
    }

    /// <summary>
    /// Queues the art of <paramref name="kinds"/> the remote games among <paramref name="gameIds"/> (nearest the focus
    /// first) have no file of, in place of what an earlier request queued and no download has started on yet. Returns
    /// once it's queued.
    /// </summary>
    public async Task RequestAsync(IReadOnlyList<long> gameIds, IReadOnlyList<string> kinds, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(gameIds);
        ArgumentNullException.ThrowIfNull(kinds);
        var request = Interlocked.Increment(ref _requests);
        var work = await ResolveAsync(gameIds, kinds, cancellationToken).ConfigureAwait(false);
        lock (_lock)
        {
            // A later request, resolved first, stands.
            if (request != Interlocked.Read(ref _requests))
            {
                return;
            }

            _pending.Clear();
            _pending.AddRange(work);
            while (_running < Workers && _pending.Count > 0)
            {
                _running++;
                _ = Task.Run(WorkAsync, CancellationToken.None);
            }
        }
    }

    /// <summary>
    /// Fetches the art of <paramref name="kinds"/> a remote game has no file of, now and all at once, and returns once
    /// it's here (its details screen). A kind a queued request is already downloading isn't waited for.
    /// </summary>
    public async Task FetchAsync(long gameId, IReadOnlyList<string> kinds, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(kinds);
        var work = await ResolveAsync([gameId], kinds, cancellationToken).ConfigureAwait(false);
        lock (_lock)
        {
            work.RemoveAll(item => !_busy.Add((item.Want.GameId, item.Want.Kind)));
        }

        await Task.WhenAll(work.Select(item => Task.Run(() => RunAsync(item, cancellationToken), CancellationToken.None))).ConfigureAwait(false);
        Raise(force: true);
    }

    /// <summary>
    /// Drops a game's art here, its rows and files: once it's downloaded and its art is in the media folder, or when a
    /// sync changed its ROM (<see cref="LibraryService.ApplyRommAsync"/> does that itself).
    /// </summary>
    public async Task ForgetAsync(GameKey game, CancellationToken cancellationToken)
    {
        var paths = await _library.WriteAsync(c => LibraryStore.DeleteRommArt(c, [game]), cancellationToken).ConfigureAwait(false);
        _library.DeleteRommArtFiles(paths);
    }

    /// <summary>
    /// Empties the cache, at start-up, so it never holds more than one session's browsing (A5 RomM, "Art on demand"):
    /// every row goes and the folder is moved aside, and nothing is asked for until they have; then what was moved aside
    /// is deleted, with anything an earlier start didn't finish deleting, while art comes. Returns once it's deleted.
    /// </summary>
    public async Task ClearAsync()
    {
        var cleared = Task.Run(MoveAsideAsync, _stopping);
        Volatile.Write(ref _cleared, cleared);
        await cleared.ConfigureAwait(false);
        await Task.Run(DeleteMovedAside, _stopping).ConfigureAwait(false);
    }

    /// <summary>Asks again for what a ROM had none of or failed to download (after a sync, which may have changed the server's art).</summary>
    public void Reset()
    {
        lock (_lock)
        {
            _tried.Clear();
        }
    }

    public void Dispose()
    {
        _shutdown.Cancel();
        lock (_lock)
        {
            _pending.Clear();
            _http?.Client.Dispose();
            _http = null;
        }

        _shutdown.Dispose();
    }

    /// <summary>What's wanted and not being fetched or given up on, with each kind's address on the server, from the catalogue (no request).</summary>
    private async Task<List<Work>> ResolveAsync(IReadOnlyList<long> gameIds, IReadOnlyList<string> kinds, CancellationToken cancellationToken)
    {
        var settings = _library.Config.Settings;
        if (settings.Romm.Url is not { } server || gameIds.Count == 0)
        {
            return [];
        }

        // The last session's art goes first (ClearAsync), so none of this session's is moved aside with it.
        await Volatile.Read(ref _cleared).ConfigureAwait(false);

        // Only what Scraping > Media asks for, as a scrape would download.
        var asked = kinds.Where(settings.Scraping.Media.Contains).ToList();
        if (asked.Count == 0)
        {
            return [];
        }

        var wants = await _library.ReadAsync(c => LibraryStore.RommArtWants(c, gameIds, asked), cancellationToken).ConfigureAwait(false);
        lock (_lock)
        {
            wants.RemoveAll(w => _busy.Contains((w.GameId, w.Kind)) || _tried.Contains((w.GameId, w.Kind)));
        }

        if (wants.Count == 0)
        {
            return [];
        }

        return await Task.Run(() => Addresses(wants, server), cancellationToken).ConfigureAwait(false);
    }

    private List<Work> Addresses(List<RommArtWant> wants, Uri server)
    {
        var work = new List<Work>();
        var path = RommCatalogue.PathIn(_library.DataDir);
        if (!File.Exists(path))
        {
            return work;
        }

        var media = new Dictionary<long, IReadOnlyList<ScrapedMedia>>();
        using var catalogue = RommCatalogue.Open(path, server, _log);
        foreach (var want in wants)
        {
            if (!media.TryGetValue(want.RommId, out var art))
            {
                media[want.RommId] = art = catalogue.Find((int)want.RommId) is { } found ? RommScraper.Parse(found.Rom, server).MediaOrEmpty : [];
            }

            if (art.FirstOrDefault(m => m.Kind == want.Kind) is { } url)
            {
                work.Add(new Work(want, url.Url));
                continue;
            }

            lock (_lock)
            {
                _tried.Add((want.GameId, want.Kind));
            }
        }

        return work;
    }

    /// <summary>One of the workers: takes the queue's first item until it's empty.</summary>
    private async Task WorkAsync()
    {
        while (true)
        {
            Work work;
            lock (_lock)
            {
                if (_pending.Count == 0 || _stopping.IsCancellationRequested)
                {
                    _running--;
                    break;
                }

                work = _pending[0];
                _pending.RemoveAt(0);
                if (!_busy.Add((work.Want.GameId, work.Want.Kind)))
                {
                    continue;
                }
            }

            await RunAsync(work, _stopping).ConfigureAwait(false);
            Raise(force: false);
        }

        Raise(force: true);
    }

    /// <summary>Fetches one kind of one game's art (or finds it here already, after a rebuild), and records it. Never throws but for cancelling.</summary>
    private async Task RunAsync(Work work, CancellationToken cancellationToken)
    {
        var want = work.Want;
        try
        {
            var store = new MediaStore(_library.RommArtDir);
            var stored = Existing(store, want) ?? await DownloadAsync(store, work, cancellationToken).ConfigureAwait(false);
            if (stored is null)
            {
                Give(want);
                return;
            }

            var row = stored with { RelativePath = MediaFolder.RommArtName + stored.RelativePath[MediaFolder.Name.Length..] };
            if (await _library.WriteAsync(c => LibraryStore.AddRommArt(c, want.GameId, want.Kind, row), cancellationToken).ConfigureAwait(false))
            {
                lock (_lock)
                {
                    _arrived.Add(want.Game);
                }
            }
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested)
        {
        }
        catch (Exception e) when (e is HttpRequestException or IOException or InvalidDataException or UnauthorizedAccessException or OperationCanceledException)
        {
            // OperationCanceledException here is the download's own timeout.
            _log.Write(LogLevel.Warning, $"RomM art: {want.Kind} of {want.Game.SystemId}/{want.RelPath} couldn't be fetched: {e.Message}");
            Give(want);
        }
        finally
        {
            lock (_lock)
            {
                _busy.Remove((want.GameId, want.Kind));
            }
        }
    }

    /// <summary>Where <see cref="ClearAsync"/> moves the last session's art, to delete it in the background.</summary>
    private string MovedAsideDir => _library.RommArtDir + "-old";

    /// <summary>Deletes every row, then moves the folder into <see cref="MovedAsideDir"/>, which is quick, under a name of its own.</summary>
    private async Task MoveAsideAsync()
    {
        await _library.WriteAsync(LibraryStore.ClearRommArt, _stopping).ConfigureAwait(false);
        var folder = _library.RommArtDir;
        if (!Directory.Exists(folder))
        {
            return;
        }

        try
        {
            Directory.CreateDirectory(MovedAsideDir);
            Directory.Move(folder, Path.Combine(MovedAsideDir, Guid.NewGuid().ToString("N")));
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // Its files are then used again as they're shown (Existing), as after a rebuild, and go at the next start.
            _log.Write(LogLevel.Warning, $"RomM art: the last session's art couldn't be moved aside: {e.Message}");
        }
    }

    private void DeleteMovedAside()
    {
        try
        {
            if (Directory.Exists(MovedAsideDir))
            {
                Directory.Delete(MovedAsideDir, recursive: true);
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // What's left goes at the next start.
            _log.Write(LogLevel.Warning, $"RomM art: the last session's art couldn't all be deleted: {e.Message}");
        }
    }

    /// <summary>The game's file of the kind already here (its row went with a rebuild, or a removed game came back), read as a scan reads one.</summary>
    private static StoredMedia? Existing(MediaStore store, RommArtWant want)
    {
        if (store.FilesOf(want.Game.SystemId, want.RelPath, want.Kind) is not [var relative, ..])
        {
            return null;
        }

        var file = new FileInfo(store.FullPath(relative));
        int width = 0, height = 0;
        if (MediaKinds.Images.Contains(want.Kind) && !ImageHeaders.TryReadSize(file.FullName, out width, out height))
        {
            return null;
        }

        return new StoredMedia(relative, file.Length, new DateTimeOffset(file.LastWriteTimeUtc).ToUnixTimeMilliseconds(), width, height);
    }

    /// <summary>Downloads the art and writes it as the game's file of its kind; null when the server no longer has it.</summary>
    private async Task<StoredMedia?> DownloadAsync(MediaStore store, Work work, CancellationToken cancellationToken)
    {
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeout.CancelAfter(work.Want.Kind is MediaKinds.Video or MediaKinds.Manual ? ScraperHttp.LongTimeout : ImageTimeout);
        using var reply = await Http().GetAsync(work.Url, HttpCompletionOption.ResponseHeadersRead, timeout.Token).ConfigureAwait(false);
        if (reply.StatusCode == HttpStatusCode.NotFound)
        {
            return null;
        }

        reply.EnsureSuccessStatusCode();
        var content = await reply.Content.ReadAsByteArrayAsync(timeout.Token).ConfigureAwait(false);
        return await store.SaveAsync(work.Want.Game.SystemId, work.Want.RelPath, work.Want.Kind, content, cancellationToken).ConfigureAwait(false);
    }

    private void Give(RommArtWant want)
    {
        lock (_lock)
        {
            _tried.Add((want.GameId, want.Kind));
        }
    }

    /// <summary>Raises <see cref="LibraryService.MediaChanged"/> for the games whose art arrived, unless it was raised less than <see cref="RaiseEvery"/> ago.</summary>
    private void Raise(bool force)
    {
        List<GameKey> games;
        lock (_lock)
        {
            var now = _clock.GetTimestamp();
            if (_arrived.Count == 0 || (!force && _clock.GetElapsedTime(_lastRaise, now) < RaiseEvery))
            {
                return;
            }

            games = [.. _arrived.Distinct()];
            _arrived.Clear();
            _lastRaise = now;
        }

        _library.RaiseMediaChanged(games);
    }

    /// <summary>The client for the certificate the user trusts now, made again when that changed.</summary>
    private HttpClient Http()
    {
        var certificate = _library.Config.Settings.Romm.Certificate;
        lock (_lock)
        {
            if (_http is { } current && current.Certificate == certificate)
            {
                return current.Client;
            }

            _http?.Client.Dispose();
            var client = _clients(certificate);
            _http = (certificate, client);
            return client;
        }
    }

    private sealed record Work(RommArtWant Want, string Url);
}

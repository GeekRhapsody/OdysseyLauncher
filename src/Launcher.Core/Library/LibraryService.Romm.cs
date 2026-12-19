using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Media;
using Launcher.Core.Romm;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

/// <summary>A game's title id (16 hex digits, the base game's) and where it was learned: <see cref="GameTitleId.FromRomm"/>, the file's name or contents, a session, or a server's save.</summary>
public sealed record GameTitleId(string TitleId, string Source)
{
    public const string FromRomm = "romm";
    public const string FromName = "name";
    public const string FromFile = "file";
    public const string FromSession = "session";
    public const string FromServerSave = "server-save";
}

/// <summary>What applying the RomM catalogue did, with the platforms no system took.</summary>
/// <param name="Waited">How long it waited for another library job (a scan, say) to finish first.</param>
/// <param name="Media">How long indexing the media of <see cref="RemoteApplyResult.Written"/> took.</param>
public sealed record RommApplyResult(RemoteApplyResult Library, IReadOnlyList<RommUnmapped> Unmapped, TimeSpan Waited, TimeSpan Media);

// A RomM server's games in the library (2026-12-08, A5 RomM).
public sealed partial class LibraryService
{
    /// <summary>
    /// The most of a system's games a sync looks up by name (about 60 ms each on the owner's NAS, all 11 kinds) before
    /// it lists the system's media folders instead (0.5 to 1 s), measured 2026-12-10 (A5 RomM, "The app").
    /// </summary>
    private const int MaxGamesProbed = 16;

    private volatile bool _showRemote;

    /// <summary>
    /// Whether the grids and the systems' counts take in the RomM server's games (A5 RomM): the app sets it while the
    /// server is online. Off by default, so an offline start never shows them.
    /// </summary>
    public bool ShowRemote
    {
        get => _showRemote;
        set => _showRemote = value;
    }

    /// <summary>
    /// Makes the library's remote games the catalogue's (<see cref="RommGames"/>, through <see cref="RommPlatformMap"/>),
    /// and indexes the media of the remote games added or changed; an empty snapshot removes them all (RomM turned
    /// off). Raises <see cref="MediaChanged"/> for the games added, changed or removed. Reports "waiting" while another
    /// library job has the library, then "library" once it's writing (A5 RomM, "The app"). Does I/O: never on the main
    /// thread.
    /// </summary>
    public async Task<RommApplyResult> ApplyRommAsync(RommSnapshot snapshot, IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(snapshot);
        var config = Config;
        var mapping = RommPlatformMap.Map(snapshot.Platforms, config);
        var games = await Task.Run(() => RommGames.From(snapshot, mapping), cancellationToken).ConfigureAwait(false);
        var waitStart = _clock.GetTimestamp();
        if (!await _jobLock.WaitAsync(0, cancellationToken).ConfigureAwait(false))
        {
            progress?.Report(new JobProgress("waiting", 0, 0));
            await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        }

        var waited = _clock.GetElapsedTime(waitStart);
        try
        {
            progress?.Report(new JobProgress("library", 0, 0));
            var result = await _writer.RunAsync(c => LibraryStore.ApplyRemote(c, config.Systems, games), cancellationToken).ConfigureAwait(false);

            // A ROM the server changed may have new art: what was fetched of it goes, to be fetched again when shown (A5 RomM, "Art on demand").
            DeleteRommArtFiles(await _writer.RunAsync(c => LibraryStore.DeleteRommArt(c, result.Written), cancellationToken).ConfigureAwait(false));
            var changed = new List<GameKey>(result.Changed);
            var mediaStart = _clock.GetTimestamp();
            if (IndexMedia)
            {
                foreach (var system in result.Written.GroupBy(g => g.SystemId, StringComparer.Ordinal))
                {
                    changed.AddRange(await IndexRemoteMediaAsync(system.Key, [.. system], cancellationToken).ConfigureAwait(false));
                }
            }

            var media = _clock.GetElapsedTime(mediaStart);
            if (changed.Count > 0)
            {
                RaiseMediaChanged(changed);
            }

            return new RommApplyResult(result, mapping.Unmapped, waited, media);
        }
        finally
        {
            _jobLock.Release();
        }
    }

    /// <summary>
    /// Indexes the media of a system's remote games added or changed by a sync, under the job lock the caller holds:
    /// each game's files looked up by name, or past <see cref="MaxGamesProbed"/> of them, the system's media folders
    /// listed. Returns the games whose rows changed.
    /// </summary>
    private async Task<List<GameKey>> IndexRemoteMediaAsync(string systemId, List<GameKey> games, CancellationToken cancellationToken)
    {
        if (games.Count > MaxGamesProbed)
        {
            return await IndexMediaAsync(systemId, cancellationToken).ConfigureAwait(false);
        }

        var changed = new List<GameKey>();
        foreach (var game in games)
        {
            foreach (var kind in MediaKinds.All)
            {
                changed.AddRange(await ProbeGameMediaAsync(game, kind, cancellationToken).ConfigureAwait(false));
            }
        }

        return changed;
    }

    /// <summary>
    /// A remote game is downloaded (A5 RomM, "Downloading"): its row becomes local without a rescan, as a deleted game's
    /// goes without one, with its file's size and times read as a scan reads them (a folder game's size is 0), and
    /// <see cref="MediaChanged"/> is raised for it. False when it was no longer a remote game. Does I/O: never on the main thread.
    /// </summary>
    public async Task<bool> MarkDownloadedAsync(GameDetails game, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        FileSystemInfo entry = Directory.Exists(game.RomPath) ? new DirectoryInfo(game.RomPath) : new FileInfo(game.RomPath);
        var size = entry is FileInfo file ? file.Length : 0;
        var created = new DateTimeOffset(entry.CreationTimeUtc).ToUnixTimeMilliseconds();
        var modified = new DateTimeOffset(entry.LastWriteTimeUtc).ToUnixTimeMilliseconds();
        await _jobLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            var marked = await _writer.RunAsync(
                c => LibraryStore.MarkDownloaded(c, game.Key, size, modified, Math.Max(created, 0)),
                cancellationToken).ConfigureAwait(false);
            if (marked)
            {
                RaiseMediaChanged([game.Key]);
            }

            return marked;
        }
        finally
        {
            _jobLock.Release();
        }
    }

    /// <summary>
    /// Deletes RomM art files (<see cref="MediaFolder.RommArtName"/> paths, as stored) whose rows went; one that won't go
    /// is logged and left. Does I/O: never on the main thread.
    /// </summary>
    internal void DeleteRommArtFiles(IReadOnlyList<string> paths)
    {
        foreach (var path in paths)
        {
            try
            {
                File.Delete(MediaPath(path));
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                _scanLog.Write(LogLevel.Warning, $"RomM art: {path} couldn't be deleted: {e.Message}");
            }
        }
    }

    /// <summary>The RomM ROM <paramref name="game"/> was saved to on <paramref name="server"/> (A5 RomM, "Saving to RomM"); null when none.</summary>
    public Task<int?> GetRommLinkAsync(GameKey game, Uri server, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(server);
        return _readers.RunAsync(c => LibraryStore.GetRommLink(c, game, server.AbsoluteUri), cancellationToken);
    }

    /// <summary>The game's title id, once it's known (A5 RomM, "Title ids"); null when it isn't yet.</summary>
    public Task<GameTitleId?> GetTitleIdAsync(GameKey game, CancellationToken cancellationToken) =>
        _readers.RunAsync(c => LibraryStore.GetTitleId(c, game), cancellationToken);

    /// <summary>Keeps the game's title id, and where it came from.</summary>
    public Task SetTitleIdAsync(GameKey game, GameTitleId id, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(id);
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetTitleId(c, game, id);
            return true;
        }, cancellationToken);
    }

    /// <summary>Links <paramref name="game"/> to the RomM ROM it was saved to, or with null unlinks it.</summary>
    public Task SetRommLinkAsync(GameKey game, Uri server, int? romId, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(server);
        return _writer.RunAsync(c =>
        {
            LibraryStore.SetRommLink(c, game, server.AbsoluteUri, romId);
            return true;
        }, cancellationToken);
    }

    /// <summary>A rebuild's remote games, from the catalogue as it is (no network), with their media; nothing without a server or a catalogue.</summary>
    private void RebuildRemote(SqliteConnection connection, AppConfig config, bool indexMedia, CancellationToken cancellationToken)
    {
        var path = RommCatalogue.PathIn(DataDir);
        if (config.Settings.Romm.Url is not { } server || !File.Exists(path))
        {
            return;
        }

        RommSnapshot snapshot;
        using (var catalogue = RommCatalogue.Open(path, server))
        {
            snapshot = catalogue.Read();
        }

        var games = RommGames.From(snapshot, RommPlatformMap.Map(snapshot.Platforms, config));
        var result = LibraryStore.ApplyRemote(connection, config.Systems, games);
        if (!indexMedia)
        {
            return;
        }

        // The scan indexed the media of the games it found; the remote games' needs every game's keys again. In a rebuild
        // every remote game is new, so their systems' folders are listed.
        foreach (var systemId in result.Written.Select(g => g.SystemId).Distinct(StringComparer.Ordinal))
        {
            var scan = MediaScanner.Scan(MediaDir, systemId, null, LibraryStore.LoadGameKeys(connection, systemId), cancellationToken);
            LibraryStore.ApplyMediaOnly(connection, systemId, scan, []);
        }
    }
}

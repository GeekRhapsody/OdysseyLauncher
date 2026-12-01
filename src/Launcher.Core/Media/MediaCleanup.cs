using System.Globalization;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Scanning;

namespace Launcher.Core.Media;

/// <summary>A file in the media folder no game would use (<see cref="MediaCleanup.Find"/>).</summary>
/// <param name="Path">'/'-separated, as a <c>media</c> row stores it: <c>media/&lt;system&gt;/&lt;folder&gt;/...</c>.</param>
/// <param name="MatchKey">Its <see cref="MediaFile.MatchKey"/>: checked again before anything is done to it.</param>
public sealed record MediaCleanupFile(string SystemId, string Kind, string Path, string MatchKey, long SizeBytes);

/// <summary>What a clean-up would take on.</summary>
/// <param name="SystemId">The one system it looked at; null for every enabled system.</param>
/// <param name="SkippedSystems">
/// Systems with a media folder that weren't looked at, as their ROM folders can't all be reached now (an unplugged drive,
/// a share that's down) or they were never scanned: their games may just be out of sight.
/// </param>
public sealed record MediaCleanupPlan(string? SystemId, IReadOnlyList<MediaCleanupFile> Files, long Bytes, IReadOnlyList<string> SkippedSystems);

public enum MediaCleanupAction
{
    /// <summary>Moved into <c>Archived media/&lt;date and time&gt;/</c> in the media folder, keeping their paths.</summary>
    Archive,

    /// <summary>Deleted for good.</summary>
    Delete,
}

/// <summary>How a clean-up ended.</summary>
/// <param name="Done">Files archived or deleted.</param>
/// <param name="Failed">Files that couldn't be (in use, refused): they stay where they were.</param>
/// <param name="Gone">Files gone from the media folder since the plan.</param>
/// <param name="Kept">Files a game now uses (a scan added it since the plan): left alone.</param>
/// <param name="ArchiveFolder">The run's folder, in full, when anything was archived.</param>
public sealed record MediaCleanupResult(
    MediaCleanupAction Action, int Done, int Failed, int Gone, int Kept, string? ArchiveFolder, bool Cancelled);

/// <summary>
/// Finds and removes the media folder's orphans (docs/ARCHITECTURE.md A4, "Cleaning up the media folder"): files in a
/// kind's folder, of that kind's formats, that no game in the library and no file a playlist hides would match, as
/// <see cref="MediaScanner"/> matches them. Nothing else is touched: other folders (ES-DE's <c>fanart</c>,
/// <c>miximages</c>...), other formats, a second file of one kind, or <see cref="ArchiveFolderName"/>. Does file I/O:
/// never on the main thread.
/// </summary>
public static class MediaCleanup
{
    /// <summary>The archive in the media folder. It can't be a system id (a space, capitals), so no scan looks in it.</summary>
    public const string ArchiveFolderName = "Archived media";

    /// <summary>Every file archived or deleted, or why it couldn't be: <c>DataDir/logs/media-cleanup.log</c>.</summary>
    public const string LogFileName = "media-cleanup.log";

    /// <summary>
    /// The system's files no game would use. <paramref name="keepKeys"/> are the <c>path_key</c>s of the system's games
    /// and of the files its playlists hide (they're on disk too); a file matches one with or without the ROM's extension.
    /// </summary>
    public static IReadOnlyList<MediaCleanupFile> Find(
        string mediaDir, string systemId, IReadOnlyCollection<string> keepKeys, List<Diagnostic> diagnostics, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(mediaDir);
        ArgumentNullException.ThrowIfNull(systemId);
        ArgumentNullException.ThrowIfNull(keepKeys);
        var files = new List<MediaCleanupFile>();
        var systemDir = Path.Combine(mediaDir, systemId);
        if (!Directory.Exists(systemDir))
        {
            return files;
        }

        var keep = MediaScanner.MatchKeys(keepKeys);
        foreach (var kind in MediaKinds.All)
        {
            var folder = MediaKinds.FolderOf(kind);
            var kindDir = Path.Combine(systemDir, folder);
            if (!Directory.Exists(kindDir))
            {
                continue;
            }

            var found = MediaScanner.List(kindDir, MediaKinds.ExtensionsOf(kind), diagnostics);
            found.Sort(static (a, b) => string.CompareOrdinal(a.RelPath, b.RelPath));
            foreach (var (relPath, size, _) in found)
            {
                cancellationToken.ThrowIfCancellationRequested();
                var matchKey = PathKeys.ToPathKey(relPath[..^Path.GetExtension(relPath).Length]);
                if (!keep.Contains(matchKey))
                {
                    files.Add(new MediaCleanupFile(systemId, kind, $"{MediaFolder.Name}/{systemId}/{folder}/{relPath}", matchKey, size));
                }
            }
        }

        return files;
    }

    /// <summary>
    /// Archives or deletes <paramref name="files"/>, one at a time. A file that can't be is counted and logged, and the
    /// rest carry on; cancelling stops between files, and what's done stays done. Then the folders it emptied go, up to
    /// but not including the system's folder.
    /// </summary>
    /// <param name="localNow">Names the archive's folder for this run.</param>
    public static MediaCleanupResult Run(
        string mediaDir, IReadOnlyList<MediaCleanupFile> files, MediaCleanupAction action, DateTimeOffset localNow, ILog log,
        IProgress<MediaMoveProgress>? progress, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(mediaDir);
        ArgumentNullException.ThrowIfNull(files);
        ArgumentNullException.ThrowIfNull(log);
        var archive = action == MediaCleanupAction.Archive && files.Count > 0 ? ArchiveFolder(mediaDir, localNow) : null;
        long totalBytes = 0;
        foreach (var file in files)
        {
            totalBytes += file.SizeBytes;
        }

        int done = 0, failed = 0, gone = 0;
        long bytes = 0;
        var emptied = new HashSet<(string Folder, string SystemDir)>();
        var cancelled = false;
        for (var i = 0; i < files.Count; i++)
        {
            if (cancellationToken.IsCancellationRequested)
            {
                cancelled = true;
                break;
            }

            var file = files[i];
            var source = MediaFolder.FullPath(mediaDir, file.Path);
            switch (Clean(source, archive, file, log, cancellationToken))
            {
                case Outcome.Done:
                    done++;
                    emptied.Add((Path.GetDirectoryName(source)!, Path.Combine(mediaDir, file.SystemId)));
                    break;
                case Outcome.Gone:
                    gone++;
                    break;
                default:
                    failed++;
                    break;
            }

            bytes += file.SizeBytes;
            progress?.Report(new MediaMoveProgress(i + 1, files.Count, bytes, totalBytes));
        }

        RemoveEmptied(emptied);
        if (archive is not null && done == 0)
        {
            // Nothing went in: no empty run folder, nor an empty archive.
            MediaMove.TryRemoveEmpty(archive);
            MediaMove.TryRemoveEmpty(Path.GetDirectoryName(archive)!);
            archive = null;
        }

        log.Write(LogLevel.Info, string.Create(CultureInfo.InvariantCulture,
            $"{(cancelled ? "Stopped" : "Finished")}: {done} {(action == MediaCleanupAction.Archive ? "archived" : "deleted")}, {failed} failed, {gone} gone."));
        return new MediaCleanupResult(action, done, failed, gone, 0, archive, cancelled);
    }

    private enum Outcome
    {
        Done,
        Gone,
        Failed,
    }

    /// <summary>Archives the file into <paramref name="archive"/>, or deletes it when that's null.</summary>
    private static Outcome Clean(string source, string? archive, MediaCleanupFile file, ILog log, CancellationToken cancellationToken)
    {
        if (!File.Exists(source))
        {
            log.Write(LogLevel.Info, $"Gone already: {file.Path}");
            return Outcome.Gone;
        }

        try
        {
            if (archive is not null)
            {
                var target = MediaFolder.FullPath(archive, file.Path);
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                Retry(() => File.Move(source, target, overwrite: false), cancellationToken);
                log.Write(LogLevel.Info, $"Archived: {file.Path}");
            }
            else
            {
                // The user asked for it to go, so a read-only flag doesn't stop it (as deleting a game, A4).
                if ((File.GetAttributes(source) & FileAttributes.ReadOnly) != 0)
                {
                    File.SetAttributes(source, File.GetAttributes(source) & ~FileAttributes.ReadOnly);
                }

                Retry(() => File.Delete(source), cancellationToken);
                log.Write(LogLevel.Info, $"Deleted: {file.Path}");
            }

            return Outcome.Done;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            log.Write(LogLevel.Warning, $"Not {(archive is null ? "deleted" : "archived")}: {file.Path}: {e.Message}");
            return Outcome.Failed;
        }
    }

    /// <summary>Tries again a moment later while another program has the file open (the derivative baker, say), as a media folder move does.</summary>
    private static void Retry(Action action, CancellationToken cancellationToken)
    {
        for (var attempt = 1; ; attempt++)
        {
            try
            {
                action();
                return;
            }
            catch (IOException e) when (attempt < MediaFolderMove.Attempts && MediaFolderMove.InUse(e))
            {
                cancellationToken.WaitHandle.WaitOne(250);
            }
        }
    }

    /// <summary><c>Archived media/2026-12-01 14.32</c>, or with " (2)" and on when a run that minute has one already.</summary>
    private static string ArchiveFolder(string mediaDir, DateTimeOffset localNow)
    {
        var stamp = localNow.ToString("yyyy-MM-dd HH.mm", CultureInfo.InvariantCulture);
        var folder = Path.Combine(mediaDir, ArchiveFolderName, stamp);
        for (var n = 2; Directory.Exists(folder); n++)
        {
            folder = Path.Combine(mediaDir, ArchiveFolderName, string.Create(CultureInfo.InvariantCulture, $"{stamp} ({n})"));
        }

        return folder;
    }

    /// <summary>Removes each folder a file left, and the ones above it, while they're empty, stopping at the system's folder.</summary>
    private static void RemoveEmptied(HashSet<(string Folder, string SystemDir)> emptied)
    {
        foreach (var (start, systemDir) in emptied.OrderByDescending(e => e.Folder.Length))
        {
            for (var folder = start; MediaFolder.Inside(folder, systemDir); folder = Path.GetDirectoryName(folder)!)
            {
                if (!MediaMove.TryRemoveEmpty(folder))
                {
                    break;
                }
            }
        }
    }
}

using SharpCompress.Archives;
using SharpCompress.Readers;

namespace Launcher.Core.RetroAchievements;

/// <summary>
/// A ROM's bytes as the emulator gets them: the file's own, or those of the ROM inside a <c>.zip</c> or <c>.7z</c>
/// (SharpCompress). Archives come from outside the app: whatever is wrong with one is an <see cref="InvalidDataException"/>.
/// </summary>
internal static class RaRomFile
{
    /// <summary>The largest ROM taken out of an archive whole (a DS card is 512 MB at most).</summary>
    private const long MaxExtracted = 1L << 30;

    public static bool IsArchive(string path) =>
        Path.GetExtension(path).ToLowerInvariant() is ".zip" or ".7z";

    /// <summary>The ROM at <paramref name="path"/> as a stream that seeks; null for an archive with no one ROM to pick.</summary>
    /// <param name="extensions">The system's file extensions, which tell the ROM from an archive's other files.</param>
    /// <param name="limit">How much of an archive's ROM is wanted: held in memory. Null: all of it, in a file of <paramref name="tempDir"/> deleted when it's closed.</param>
    /// <exception cref="InvalidDataException">The archive can't be read.</exception>
    public static Stream? Open(string path, IReadOnlyList<string> extensions, int? limit, string tempDir, CancellationToken cancellationToken)
    {
        if (!IsArchive(path))
        {
            return new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read);
        }

        try
        {
            // Our own stream: given a path, the library leaves a damaged archive open.
            using var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read);
            using var archive = ArchiveFactory.Open(file, new ReaderOptions { LeaveStreamOpen = true });
            return Pick(archive, extensions) is { } entry ? Extract(entry, limit, tempDir, cancellationToken) : null;
        }
        catch (Exception e) when (e is not (OperationCanceledException or IOException or UnauthorizedAccessException))
        {
            // The library's own exceptions, and whatever a corrupt archive makes it throw.
            throw new InvalidDataException($"the archive couldn't be read ({e.Message})", e);
        }
    }

    /// <summary>The first file with one of the system's extensions, as RetroArch picks it; else the archive's only file.</summary>
    private static IArchiveEntry? Pick(IArchive archive, IReadOnlyList<string> extensions)
    {
        var files = archive.Entries.Where(e => !e.IsDirectory && e.Key is not null).ToList();
        return files.Find(e => !IsArchive(e.Key!) && extensions.Contains(Path.GetExtension(e.Key!), StringComparer.OrdinalIgnoreCase))
            ?? (files.Count == 1 ? files[0] : null);
    }

    private static Stream Extract(IArchiveEntry entry, int? limit, string tempDir, CancellationToken cancellationToken)
    {
        Stream into;
        if (limit is null)
        {
            Directory.CreateDirectory(tempDir);
            into = new FileStream(Path.Combine(tempDir, Path.GetRandomFileName()), FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None, 1 << 16, FileOptions.DeleteOnClose);
        }
        else
        {
            into = new MemoryStream();
        }

        try
        {
            using var from = entry.OpenEntryStream();
            Copy(from, into, limit ?? MaxExtracted, cancellationToken);
            into.Position = 0;
            return into;
        }
        catch
        {
            into.Dispose();
            throw;
        }
    }

    /// <summary>Copies at most <paramref name="limit"/> bytes: an archive can claim to hold any size.</summary>
    private static void Copy(Stream from, Stream into, long limit, CancellationToken cancellationToken)
    {
        var buffer = new byte[1 << 16];
        while (limit > 0)
        {
            cancellationToken.ThrowIfCancellationRequested();
            var read = from.Read(buffer, 0, (int)Math.Min(buffer.Length, limit));
            if (read == 0)
            {
                return;
            }

            into.Write(buffer, 0, read);
            limit -= read;
        }
    }
}

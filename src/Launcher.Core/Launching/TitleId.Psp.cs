using System.Buffers.Binary;
using System.Text;

namespace Launcher.Core.Launching;

// A PSP game's id (R2: the save folders PPSSPP names after it, SAVEDATA/<id>... in its PSP folder): its name's tag, else the
// DISC_ID of PSP_GAME/PARAM.SFO in a plain ISO 9660 image. A CSO or CHD is compressed, so it isn't read: its saves are
// the folders the game writes in a session (Saves.SyncedSaves.Learn).
public static partial class TitleId
{
    private const int Sector = 2048;

    /// <summary>The PSP game's id, from its file name's tag or its ISO's <c>PARAM.SFO</c>; null when neither has one. Does file I/O.</summary>
    public static string? ReadPsp(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        if (FromName(path) is { } named)
        {
            return named;
        }

        if (!path.EndsWith(".iso", StringComparison.OrdinalIgnoreCase) || !File.Exists(path))
        {
            return null;
        }

        try
        {
            using var iso = File.OpenRead(path);
            return PspDiscId(iso);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    /// <summary>The DISC_ID in an ISO 9660 image's <c>PSP_GAME/PARAM.SFO</c>, or null.</summary>
    internal static string? PspDiscId(Stream iso)
    {
        // The primary volume descriptor is sector 16 ("\x01CD001"); its root directory's record is at byte 156.
        var descriptor = Read(iso, 16L * Sector, Sector);
        if (descriptor is null || descriptor[0] != 1 || !descriptor.AsSpan(1, 5).SequenceEqual("CD001"u8))
        {
            return null;
        }

        var root = Record(descriptor.AsSpan(156));
        var game = root is { } r ? Find(iso, r, "PSP_GAME", directory: true) : null;
        var sfo = game is { } g ? Find(iso, g, "PARAM.SFO", directory: false) : null;
        if (sfo is not { } file || file.Size > MaxSfoSize)
        {
            return null;
        }

        var bytes = Read(iso, file.Sector * Sector, (int)file.Size);
        return bytes is null ? null : SfoValue(bytes, "DISC_ID\0"u8);
    }

    /// <summary>The entry called <paramref name="name"/> in a directory's extent, ignoring a file's ";1" version.</summary>
    private static (long Sector, long Size, bool Directory)? Find(Stream iso, (long Sector, long Size, bool Directory) folder, string name, bool directory)
    {
        if (!folder.Directory || folder.Size > 64 * Sector)
        {
            return null;
        }

        var extent = Read(iso, folder.Sector * Sector, (int)folder.Size);
        for (var at = 0; extent is not null && at < extent.Length;)
        {
            int length = extent[at];
            if (length == 0)
            {
                // Records don't cross a sector: the rest of this one is padding.
                at = ((at / Sector) + 1) * Sector;
                continue;
            }

            if (at + length > extent.Length || length < 34)
            {
                return null;
            }

            var record = extent.AsSpan(at, length);
            var nameLength = record[32];
            var entryName = Encoding.ASCII.GetString(record.Slice(33, Math.Min(nameLength, length - 33))).Split(';')[0];
            if (Record(record) is { } entry && entry.Directory == directory && string.Equals(entryName, name, StringComparison.OrdinalIgnoreCase))
            {
                return entry;
            }

            at += length;
        }

        return null;
    }

    /// <summary>A directory record's extent (its first sector and size, both-endian; the little-endian half read) and whether it's a directory.</summary>
    private static (long Sector, long Size, bool Directory)? Record(ReadOnlySpan<byte> record) =>
        record.Length < 34 ? null
            : (BinaryPrimitives.ReadUInt32LittleEndian(record[2..]), BinaryPrimitives.ReadUInt32LittleEndian(record[10..]), (record[25] & 2) != 0);

    private static byte[]? Read(Stream iso, long offset, int count)
    {
        if (offset + count > iso.Length)
        {
            return null;
        }

        iso.Position = offset;
        var bytes = new byte[count];
        iso.ReadExactly(bytes);
        return bytes;
    }
}

using System.Buffers.Binary;
using System.Text;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A disc's ISO 9660 file system, as far as finding one small file by its path: the primary volume descriptor in sector
/// 16 (<c>\x01CD001</c>), its root directory's record at byte 156, then each directory's records. A file's <c>;1</c>
/// version is ignored, as are names' case. A PSP game's <c>PSP_GAME/PARAM.SFO</c> and a PS2 game's <c>SYSTEM.CNF</c>.
/// </summary>
internal static class Iso9660
{
    /// <summary>The largest directory read: a disc's root holds a few dozen records.</summary>
    private const int MaxDirectorySectors = 64;

    /// <summary>The file at <paramref name="path"/> (folders and the file, separated by '/'), or null when it isn't there or is larger than <paramref name="maxBytes"/>.</summary>
    /// <param name="first">Only this many of its bytes; null for all.</param>
    /// <exception cref="InvalidDataException">The image is corrupt.</exception>
    public static byte[]? ReadFile(DiscImage image, string path, int maxBytes, int? first = null) =>
        Find(image, path) is { } file && file.Size <= maxBytes ? Read(image, file.Sector, (int)Math.Min(file.Size, first ?? file.Size)) : null;

    /// <summary>Where the file at <paramref name="path"/> is, and its size; null when it isn't there.</summary>
    /// <param name="start">The sector the volume starts at: a Dreamcast disc's isn't the disc's first.</param>
    /// <exception cref="InvalidDataException">The image is corrupt.</exception>
    public static (long Sector, long Size)? Find(DiscImage image, string path, long start = 0)
    {
        var descriptor = new byte[DiscImage.SectorSize];
        if (!image.ReadSector(start + 16, descriptor) || descriptor[0] != 1 || !descriptor.AsSpan(1, 5).SequenceEqual("CD001"u8))
        {
            return null;
        }

        var entry = Record(descriptor.AsSpan(156));
        var parts = path.Split('/');
        for (var i = 0; i < parts.Length && entry is not null; i++)
        {
            entry = Find(image, entry.Value, parts[i], directory: i < parts.Length - 1);
        }

        return entry is { } file ? (file.Sector, file.Size) : null;
    }

    /// <summary>The entry called <paramref name="name"/> in a directory's extent.</summary>
    private static (long Sector, long Size, bool Directory)? Find(DiscImage image, (long Sector, long Size, bool Directory) folder, string name, bool directory)
    {
        if (!folder.Directory || folder.Size > MaxDirectorySectors * DiscImage.SectorSize)
        {
            return null;
        }

        var extent = Read(image, folder.Sector, (int)folder.Size);
        for (var at = 0; extent is not null && at < extent.Length;)
        {
            int length = extent[at];
            if (length == 0)
            {
                // Records don't cross a sector: the rest of this one is padding.
                at = ((at / DiscImage.SectorSize) + 1) * DiscImage.SectorSize;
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

    /// <summary><paramref name="size"/> bytes from <paramref name="sector"/> on; null when the image ends first.</summary>
    private static byte[]? Read(DiscImage image, long sector, int size)
    {
        var bytes = new byte[size];
        var buffer = new byte[DiscImage.SectorSize];
        for (var done = 0; done < size; done += DiscImage.SectorSize, sector++)
        {
            if (!image.ReadSector(sector, buffer))
            {
                return null;
            }

            buffer.AsSpan(0, Math.Min(DiscImage.SectorSize, size - done)).CopyTo(bytes.AsSpan(done));
        }

        return bytes;
    }
}

using System.Buffers.Binary;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// A file that is a zip, as RomM hashes one (R6; docs/romm-api.md, "PS2"): RomM 5.5.2 hashes a save or state whose bytes
/// are a zip, its entries starting at its first byte, by its contents (<c>zip_archive_hash</c>: each file's
/// <c>"&lt;name&gt;:&lt;md5&gt;"</c>, sorted by name, the MD5 of the entry's decompressed bytes), not by the file's MD5. A
/// PCSX2 state (<c>.p2s</c>) is such a zip, its entries stored, deflated or zstd-compressed, which .NET's
/// <see cref="ZipArchive"/> doesn't read, so its central directory is read here. Names are read as Python's
/// <c>zipfile</c> reads them (UTF-8 when the entry's flag says so, else code page 437). Past RomM's limits (10,000
/// entries, 512 MB decompressed), or a zip64 or encrypted one, isn't hashed here.
/// </summary>
internal static class ZipContents
{
    private const int MaxEntries = 10_000;
    private const long MaxDecompressed = 512L * 1024 * 1024;
    private const int EndRecordSize = 22;
    private const ushort Stored = 0;
    private const ushort Deflated = 8;
    private const ushort Zstandard = 93;

    /// <summary>RomM's hash of the bytes, when they're a zip it hashes by its contents; else null (a file's MD5 is its hash).</summary>
    /// <exception cref="IOException">The stream can't be read.</exception>
    /// <exception cref="InvalidDataException">An entry is corrupt.</exception>
    public static string? Hash(Stream stream)
    {
        if (Entries(stream) is not { } entries)
        {
            return null;
        }

        var lines = new List<string>();
        var budget = MaxDecompressed;
        foreach (var entry in entries.Where(e => !e.Name.EndsWith('/')).OrderBy(e => e.Name, StringComparer.Ordinal))
        {
            using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
            if (!Decompress(stream, entry, ref budget, md5.AppendData))
            {
                return null;
            }

            lines.Add($"{entry.Name}:{Convert.ToHexStringLower(md5.GetHashAndReset())}");
        }

        return Convert.ToHexStringLower(MD5.HashData(Encoding.UTF8.GetBytes(string.Join('\n', lines))));
    }

    /// <summary>The entry called <paramref name="name"/>, decompressed, when the bytes are such a zip and it's at most <paramref name="maxBytes"/>; else null.</summary>
    /// <exception cref="IOException">The stream can't be read.</exception>
    public static byte[]? Read(Stream stream, string name, int maxBytes)
    {
        var entries = Entries(stream);
        var index = entries?.FindIndex(e => e.Name == name) ?? -1;
        if (index < 0 || entries![index].Size > maxBytes)
        {
            return null;
        }

        var entry = entries[index];

        using var bytes = new MemoryStream();
        long budget = maxBytes;
        return Decompress(stream, entry, ref budget, data => bytes.Write(data)) ? bytes.ToArray() : null;
    }

    /// <summary>The zip's entries, when the bytes are a zip whose first entry starts at its first byte, as RomM opens one; else null.</summary>
    private static List<Entry>? Entries(Stream stream)
    {
        Span<byte> start = stackalloc byte[4];
        if (stream.Length < EndRecordSize + 30 || !ReadAt(stream, 0, start) || BinaryPrimitives.ReadUInt32LittleEndian(start) != 0x04034B50)
        {
            return null;
        }

        // The end record is last, after a comment of up to 64 KB: the last one found.
        var tail = new byte[(int)Math.Min(stream.Length, EndRecordSize + 0xFFFF)];
        var tailStart = stream.Length - tail.Length;
        ReadAt(stream, tailStart, tail);
        var end = tail.AsSpan().LastIndexOf("PK\x05\x06"u8);
        if (end < 0 || end + EndRecordSize > tail.Length)
        {
            return null;
        }

        var record = tail.AsSpan(end);
        var count = BinaryPrimitives.ReadUInt16LittleEndian(record[10..]);
        var size = BinaryPrimitives.ReadUInt32LittleEndian(record[12..]);
        var offset = BinaryPrimitives.ReadUInt32LittleEndian(record[16..]);

        // A zip64's or one with data before it (Python's "concat") isn't read; neither is one past RomM's limits.
        if (count == 0xFFFF || size == uint.MaxValue || offset == uint.MaxValue || count > MaxEntries || offset + size != tailStart + end)
        {
            return null;
        }

        var directory = new byte[size];
        return ReadAt(stream, offset, directory) ? Directory(directory, count) : null;
    }

    /// <summary>The central directory's records: name, flags, method, sizes and where the entry's local header is.</summary>
    private static List<Entry>? Directory(byte[] directory, int count)
    {
        var entries = new List<Entry>(count);
        for (var at = 0; entries.Count < count;)
        {
            if (at + 46 > directory.Length || BinaryPrimitives.ReadUInt32LittleEndian(directory.AsSpan(at)) != 0x02014B50)
            {
                return null;
            }

            var record = directory.AsSpan(at);
            var flags = BinaryPrimitives.ReadUInt16LittleEndian(record[8..]);
            var nameLength = BinaryPrimitives.ReadUInt16LittleEndian(record[28..]);
            var next = at + 46 + nameLength + BinaryPrimitives.ReadUInt16LittleEndian(record[30..]) + BinaryPrimitives.ReadUInt16LittleEndian(record[32..]);
            if (next > directory.Length || (flags & 1) != 0)
            {
                return null;
            }

            var nameBytes = record.Slice(46, nameLength);
            var name = (flags & 0x800) != 0 ? Encoding.UTF8.GetString(nameBytes) : CodePagesEncodingProvider.Instance.GetEncoding(437)!.GetString(nameBytes);
            entries.Add(new Entry(name, BinaryPrimitives.ReadUInt16LittleEndian(record[10..]), BinaryPrimitives.ReadUInt32LittleEndian(record[20..]),
                BinaryPrimitives.ReadUInt32LittleEndian(record[24..]), BinaryPrimitives.ReadUInt32LittleEndian(record[42..])));
            at = next;
        }

        return entries.Min(e => e.LocalOffset) == 0 ? entries : null;
    }

    /// <summary>Passes the entry's decompressed bytes to <paramref name="sink"/>, within <paramref name="budget"/>; false for one it doesn't read (another method, past the budget).</summary>
    /// <exception cref="InvalidDataException">The entry is corrupt.</exception>
    private static bool Decompress(Stream stream, Entry entry, ref long budget, Action<ReadOnlySpan<byte>> sink)
    {
        Span<byte> local = stackalloc byte[30];
        if (!ReadAt(stream, entry.LocalOffset, local) || BinaryPrimitives.ReadUInt32LittleEndian(local) != 0x04034B50)
        {
            return false;
        }

        var dataAt = entry.LocalOffset + 30 + BinaryPrimitives.ReadUInt16LittleEndian(local[26..]) + BinaryPrimitives.ReadUInt16LittleEndian(local[28..]);
        var compressed = new byte[entry.CompressedSize];
        if (entry.CompressedSize > stream.Length || !ReadAt(stream, dataAt, compressed))
        {
            return false;
        }

        using var source = new MemoryStream(compressed);
        using Stream? data = entry.Method switch
        {
            Stored => source,
            Deflated => new DeflateStream(source, CompressionMode.Decompress),
            Zstandard => new ZstdSharp.DecompressionStream(source),
            _ => null,
        };
        if (data is null)
        {
            return false;
        }

        var buffer = new byte[81920];
        try
        {
            for (int read; (read = data.Read(buffer)) > 0;)
            {
                budget -= read;
                if (budget < 0)
                {
                    return false;
                }

                sink(buffer.AsSpan(0, read));
            }
        }
        catch (ZstdSharp.ZstdException e)
        {
            // As a corrupt deflate entry's InvalidDataException: the sync reports it, and the next one tries again.
            throw new InvalidDataException($"An entry of the zip ({entry.Name}) is corrupt.", e);
        }

        return true;
    }

    private static bool ReadAt(Stream stream, long offset, Span<byte> into)
    {
        if (offset < 0 || offset + into.Length > stream.Length)
        {
            return false;
        }

        stream.Position = offset;
        stream.ReadExactly(into);
        return true;
    }

    private readonly record struct Entry(string Name, ushort Method, long CompressedSize, long Size, long LocalOffset);
}

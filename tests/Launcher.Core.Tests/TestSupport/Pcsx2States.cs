using System.Buffers.Binary;
using System.IO.Compression;
using System.Text;

namespace Launcher.Core.Tests.TestSupport;

/// <summary>
/// Made-up PCSX2 states (R6), zips laid out as PCSX2's libzip writes one (docs/romm-api.md, "PS2"): a version entry,
/// <c>eeMemory.bin</c> deflated or zstd-compressed, and a stored <c>Screenshot.png</c>. .NET's zip writer has no zstd,
/// so the zip is written here.
/// </summary>
internal static class Pcsx2States
{
    /// <summary>A screenshot's bytes (a PNG's signature, then made-up data).</summary>
    public static byte[] Screenshot { get; } = [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 1, 2, 3, 4];

    /// <summary>A state whose memory is <paramref name="value"/> throughout.</summary>
    public static byte[] State(byte value, bool zstd = false, bool screenshot = true)
    {
        var entries = new List<(string, byte[], ushort)>
        {
            ("PCSX2 Savestate Version.id", [0x00, 0x00, 0x53, 0x9A], 0),
            ("eeMemory.bin", Memory(value), zstd ? (ushort)93 : (ushort)8),
        };
        if (screenshot)
        {
            entries.Add(("Screenshot.png", Screenshot, 0));
        }

        return Zip(entries);
    }

    /// <summary>The memory of a state made with <paramref name="value"/>.</summary>
    public static byte[] Memory(byte value) => [.. Enumerable.Repeat(value, 4096)];

    /// <summary>A zip of the entries, each stored (0), deflated (8) or zstd-compressed (93), its local headers from byte 0.</summary>
    public static byte[] Zip(IEnumerable<(string Name, byte[] Data, ushort Method)> entries)
    {
        using var zip = new MemoryStream();
        var directory = new MemoryStream();
        var count = 0;
        foreach (var (name, data, method) in entries)
        {
            var packed = method switch
            {
                8 => Deflate(data),
                93 => new ZstdSharp.Compressor().Wrap(data).ToArray(),
                _ => data,
            };
            var nameBytes = Encoding.UTF8.GetBytes(name);
            var offset = (uint)zip.Position;
            zip.Write(Header(0x04034B50, method, Crc32(data), packed.Length, data.Length, nameBytes.Length, central: false, 0));
            zip.Write(nameBytes);
            zip.Write(packed);
            directory.Write(Header(0x02014B50, method, Crc32(data), packed.Length, data.Length, nameBytes.Length, central: true, offset));
            directory.Write(nameBytes);
            count++;
        }

        var end = new byte[22];
        BinaryPrimitives.WriteUInt32LittleEndian(end, 0x06054B50);
        BinaryPrimitives.WriteUInt16LittleEndian(end.AsSpan(8), (ushort)count);
        BinaryPrimitives.WriteUInt16LittleEndian(end.AsSpan(10), (ushort)count);
        BinaryPrimitives.WriteUInt32LittleEndian(end.AsSpan(12), (uint)directory.Length);
        BinaryPrimitives.WriteUInt32LittleEndian(end.AsSpan(16), (uint)zip.Position);
        directory.WriteTo(zip);
        zip.Write(end);
        return zip.ToArray();
    }

    private static byte[] Header(uint signature, ushort method, uint crc, int packed, int size, int nameLength, bool central, uint offset)
    {
        var header = new byte[central ? 46 : 30];
        BinaryPrimitives.WriteUInt32LittleEndian(header, signature);
        // A central header's fields are a local one's two bytes on, after its "version made by".
        var at = central ? 2 : 0;
        BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(at + 4), 63);
        BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(at + 8), method);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(at + 14), crc);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(at + 18), (uint)packed);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(at + 22), (uint)size);
        BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(at + 26), (ushort)nameLength);
        if (central)
        {
            BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(42), offset);
        }

        return header;
    }

    private static byte[] Deflate(byte[] data)
    {
        using var packed = new MemoryStream();
        using (var deflate = new DeflateStream(packed, CompressionLevel.Optimal, leaveOpen: true))
        {
            deflate.Write(data);
        }

        return packed.ToArray();
    }

    private static uint Crc32(byte[] data)
    {
        var crc = uint.MaxValue;
        foreach (var b in data)
        {
            crc ^= b;
            for (var bit = 0; bit < 8; bit++)
            {
                crc = (crc & 1) != 0 ? (crc >> 1) ^ 0xEDB88320 : crc >> 1;
            }
        }

        return ~crc;
    }
}

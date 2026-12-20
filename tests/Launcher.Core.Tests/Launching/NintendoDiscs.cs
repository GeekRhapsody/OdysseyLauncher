using System.Buffers.Binary;
using System.IO.Compression;
using System.Text;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// Made-up GameCube and Wii disc images in each format the launcher reads (R7), from Dolphin's layouts
/// (Source/Core/DiscIO): no game's data, and only what the id and a Wii disc's ticket need. Checked against the
/// owner's real images (docs/ROADMAP.md, R7) rather than committed, as no tool here writes RVZ, GCZ or WBFS.
/// </summary>
internal static class NintendoDiscs
{
    /// <summary>A Wii disc's game partition, where its ticket is.</summary>
    public const int Partition = 0x50000;

    /// <summary>A GameCube disc: its six-byte id and magic word, and some data after them.</summary>
    public static byte[] GameCube(string id)
    {
        var disc = new byte[0x30000];
        Encoding.ASCII.GetBytes(id).CopyTo(disc, 0);
        BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x1C), 0xC2339F3D);
        disc.AsSpan(0x20000, 0x100).Fill(0x5A);
        return disc;
    }

    /// <summary>A Wii disc: its id and magic word, a partition table with one game partition, and its ticket's title.</summary>
    public static byte[] Wii(string id, uint category = 0x00010000)
    {
        var disc = new byte[0x60000];
        Encoding.ASCII.GetBytes(id).CopyTo(disc, 0);
        BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x18), 0x5D1C9EA3);
        BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x40000), 1);
        BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x40004), 0x40020 >> 2);
        BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x40020), Partition >> 2);
        BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x40024), 0);
        BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(Partition + 0x1DC), category);
        Encoding.ASCII.GetBytes(id[..4]).CopyTo(disc, Partition + 0x1E0);
        return disc;
    }

    /// <summary>A CISO of <paramref name="disc"/>: blocks of zeros aren't stored, as the format's map allows.</summary>
    public static byte[] Ciso(byte[] disc, int blockSize = 0x10000)
    {
        var header = new byte[0x8000];
        "CISO"u8.CopyTo(header);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(4), (uint)blockSize);
        using var file = new MemoryStream();
        file.Write(header);
        for (var block = 0; block * blockSize < disc.Length; block++)
        {
            var data = disc.AsSpan(block * blockSize, blockSize);
            if (data.ContainsAnyExcept((byte)0))
            {
                header[8 + block] = 1;
                file.Write(data);
            }
        }

        var bytes = file.ToArray();
        header.CopyTo(bytes, 0);
        return bytes;
    }

    /// <summary>A GCZ of <paramref name="disc"/>: every other block zlib, the others stored as they are (the top bit of their offset set).</summary>
    public static byte[] Gcz(byte[] disc, int blockSize = 0x8000)
    {
        var blocks = disc.Length / blockSize;
        var data = new MemoryStream();
        var pointers = new ulong[blocks];
        for (var block = 0; block < blocks; block++)
        {
            pointers[block] = (ulong)data.Length;
            var raw = disc.AsSpan(block * blockSize, blockSize);
            if (block % 2 == 1)
            {
                pointers[block] |= 1UL << 63;
                data.Write(raw);
                continue;
            }

            using var zlib = new ZLibStream(data, CompressionLevel.Optimal, leaveOpen: true);
            zlib.Write(raw);
        }

        var header = new byte[32 + (blocks * 12)];
        BinaryPrimitives.WriteUInt32LittleEndian(header, 0xB10BC001);
        BinaryPrimitives.WriteInt64LittleEndian(header.AsSpan(8), data.Length);
        BinaryPrimitives.WriteInt64LittleEndian(header.AsSpan(16), disc.Length);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(24), (uint)blockSize);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(28), (uint)blocks);
        for (var block = 0; block < blocks; block++)
        {
            BinaryPrimitives.WriteUInt64LittleEndian(header.AsSpan(32 + (block * 8)), pointers[block]);
        }

        return [.. header, .. data.ToArray()];
    }

    /// <summary>A WBFS file of <paramref name="disc"/>: 512-byte sectors, 32 KB blocks stored from block 1 in reverse order, zeros not stored.</summary>
    public static byte[] Wbfs(byte[] disc)
    {
        const int Block = 0x8000;
        var count = disc.Length / Block;
        var file = new byte[Block * (count + 1)];
        "WBFS"u8.CopyTo(file);
        file[8] = 9;
        file[9] = 15;
        disc.AsSpan(0, 0x100).CopyTo(file.AsSpan(0x200));
        var at = (ushort)1;
        for (var block = count - 1; block >= 0; block--)
        {
            var data = disc.AsSpan(block * Block, Block);
            if (!data.ContainsAnyExcept((byte)0))
            {
                continue;
            }

            BinaryPrimitives.WriteUInt16BigEndian(file.AsSpan(0x300 + (block * 2)), at);
            data.CopyTo(file.AsSpan(at * Block));
            at++;
        }

        return file[..(at * Block)];
    }

    /// <summary>An RVZ (or WIA) of <paramref name="disc"/>: its headers alone, the disc's first 0x80 bytes at 0x58, as the format keeps them.</summary>
    public static byte[] Rvz(byte[] disc, string magic = "RVZ\x01")
    {
        var file = new byte[0x200];
        Encoding.ASCII.GetBytes(magic).CopyTo(file, 0);
        disc.AsSpan(0, 0x80).CopyTo(file.AsSpan(0x58));
        return file;
    }

    /// <summary>A Dolphin <c>.gci</c> save: its 0x40-byte header (the game code and maker first) and one 0x2000-byte block.</summary>
    public static byte[] Gci(string code, string name, byte fill, string maker = "01")
    {
        var gci = new byte[0x40 + 0x2000];
        Encoding.ASCII.GetBytes(code + maker).CopyTo(gci, 0);
        gci[6] = 0xFF;
        Encoding.ASCII.GetBytes(name).CopyTo(gci, 8);
        BinaryPrimitives.WriteUInt16BigEndian(gci.AsSpan(0x38), 1);
        gci.AsSpan(0x40).Fill(fill);
        return gci;
    }
}

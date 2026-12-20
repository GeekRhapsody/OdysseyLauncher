using System.Buffers.Binary;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// Made-up 3DS ROMs in each format the launcher reads (R8), from Azahar's layouts (file_sys/ncch_container.h,
/// common/file_derived.h): no game's data, only the headers a title id needs. Checked against the owner's real ones
/// (docs/ROADMAP.md, R8) rather than committed.
/// </summary>
internal static class N3dsRoms
{
    /// <summary>An NCCH (<c>.cxi</c>, <c>.app</c>): its magic at 0x100 and its program id at 0x118, then some data.</summary>
    public static byte[] Ncch(ulong programId)
    {
        var ncch = new byte[0x1000];
        "NCCH"u8.CopyTo(ncch.AsSpan(0x100));
        BinaryPrimitives.WriteUInt64LittleEndian(ncch.AsSpan(0x118), programId);
        ncch.AsSpan(0x200, 0x100).Fill(0x5A);
        return ncch;
    }

    /// <summary>An NCSD (<c>.3ds</c>, <c>.cci</c>): its magic, and a partition table whose partition 0, an NCCH, is at 0x4000.</summary>
    public static byte[] Ncsd(ulong programId)
    {
        var ncch = Ncch(programId);
        var cci = new byte[0x4000 + ncch.Length];
        "NCSD"u8.CopyTo(cci.AsSpan(0x100));
        BinaryPrimitives.WriteUInt64LittleEndian(cci.AsSpan(0x108), programId);
        BinaryPrimitives.WriteUInt32LittleEndian(cci.AsSpan(0x120), 0x4000 / 0x200);
        BinaryPrimitives.WriteUInt32LittleEndian(cci.AsSpan(0x124), (uint)(ncch.Length / 0x200));
        ncch.CopyTo(cci, 0x4000);
        return cci;
    }

    /// <summary>
    /// Azahar's compressed form of <paramref name="rom"/> (<c>.zcci</c>, <c>.zcxi</c>): a 0x20-byte Z3DS header naming
    /// what's inside, some metadata, then the ROM as zstd in two frames, as seekable zstd has them.
    /// </summary>
    public static byte[] Z3ds(byte[] rom, string inside)
    {
        var metadata = new byte[0x30];
        metadata.AsSpan().Fill(0xEE);
        var header = new byte[0x20];
        "Z3DS"u8.CopyTo(header);
        System.Text.Encoding.ASCII.GetBytes(inside).CopyTo(header, 4);
        header[8] = 1;
        BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(0x0A), (ushort)header.Length);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(0x0C), (uint)metadata.Length);
        BinaryPrimitives.WriteUInt64LittleEndian(header.AsSpan(0x18), (ulong)rom.Length);
        using var compressor = new ZstdSharp.Compressor();
        var half = rom.Length / 2;
        byte[] body = [.. compressor.Wrap(rom.AsSpan(0, half)).ToArray(), .. compressor.Wrap(rom.AsSpan(half)).ToArray()];
        BinaryPrimitives.WriteUInt64LittleEndian(header.AsSpan(0x10), (ulong)body.Length);
        return [.. header, .. metadata, .. body];
    }
}

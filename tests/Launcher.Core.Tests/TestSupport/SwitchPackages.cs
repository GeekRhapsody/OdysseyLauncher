using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;

namespace Launcher.Core.Tests.TestSupport;

/// <summary>
/// Made-up Switch packages for the title id tests: NSPs (a PFS0) and XCIs (a card header, a root HFS0, its secure
/// HFS0) whose NCAs' headers are encrypted, as Nintendo's are, with a made-up header key. Never a real key.
/// </summary>
internal static class SwitchPackages
{
    /// <summary>A made-up header key: 32 bytes, as a <c>prod.keys</c> holds one.</summary>
    public static readonly byte[] Key = [.. Enumerable.Range(0, 32).Select(i => (byte)(0x41 + (i * 7 % 23)))];

    /// <summary>A <c>prod.keys</c> with the made-up key among others.</summary>
    public static string KeysFile(byte[]? key = null) =>
        $"""
        header_kek_source = 1F12913A4ACBF00D4CDE3AF6D523882A
        header_key = {Convert.ToHexStringLower(key ?? Key)}
        key_area_key_application_source = 7F59971E629F36A13098066F2144C30D
        """;

    /// <summary>An NCA's first 0x400 bytes: its magic, content type (0 Program, 1 Meta, 2 Control) and program id, encrypted with <paramref name="key"/>.</summary>
    public static byte[] NcaHeader(ulong programId, byte contentType = 0, byte[]? key = null, string magic = "NCA3")
    {
        var header = new byte[0x400];
        RandomNumberGenerator.Fill(header.AsSpan(0, 0x200));
        Encoding.ASCII.GetBytes(magic).CopyTo(header, 0x200);
        header[0x205] = contentType;
        BinaryPrimitives.WriteUInt64LittleEndian(header.AsSpan(0x210), programId);
        Encrypt(header, key ?? Key);
        return header;
    }

    /// <summary>An NSP: a PFS0 of <paramref name="files"/> (each its name and data), as a dump tool writes one.</summary>
    public static byte[] Nsp(params (string Name, byte[] Data)[] files) => Partition("PFS0", 0x18, files);

    /// <summary>An XCI: the card's header (<c>HEAD</c>, the root HFS0's offset), the root HFS0 with an <c>update</c> and a <c>secure</c> partition, then the secure partition's files.</summary>
    public static byte[] Xci(params (string Name, byte[] Data)[] files)
    {
        const int RootAt = 0x200;
        var secure = Partition("HFS0", 0x40, files);
        var root = Partition("HFS0", 0x40, ("update", Partition("HFS0", 0x40, ("0.cnmt.nca", NcaHeader(0x0100000000001000UL, 1)))), ("secure", secure));
        var card = new byte[RootAt + root.Length];
        Encoding.ASCII.GetBytes("HEAD").CopyTo(card, 0x100);
        BinaryPrimitives.WriteUInt64LittleEndian(card.AsSpan(0x130), RootAt);
        root.CopyTo(card, RootAt);
        return card;
    }

    /// <summary>A PFS0 or HFS0: the magic, the count, the names' size; an entry a file (its data's offset and size, its name's offset); the names; the data.</summary>
    private static byte[] Partition(string magic, int entrySize, params (string Name, byte[] Data)[] files)
    {
        var names = new MemoryStream();
        var entries = new byte[files.Length * entrySize];
        long offset = 0;
        for (var i = 0; i < files.Length; i++)
        {
            var entry = entries.AsSpan(i * entrySize, entrySize);
            BinaryPrimitives.WriteUInt64LittleEndian(entry, (ulong)offset);
            BinaryPrimitives.WriteUInt64LittleEndian(entry[8..], (ulong)files[i].Data.Length);
            BinaryPrimitives.WriteUInt32LittleEndian(entry[16..], (uint)names.Length);
            names.Write(Encoding.UTF8.GetBytes(files[i].Name + "\0"));
            offset += files[i].Data.Length;
        }

        while (names.Length % 0x20 != 0)
        {
            names.WriteByte(0);
        }

        var all = new MemoryStream();
        all.Write(Encoding.ASCII.GetBytes(magic));
        Span<byte> counts = stackalloc byte[12];
        BinaryPrimitives.WriteUInt32LittleEndian(counts, (uint)files.Length);
        BinaryPrimitives.WriteUInt32LittleEndian(counts[4..], (uint)names.Length);
        all.Write(counts);
        all.Write(entries);
        names.WriteTo(all);
        foreach (var (_, data) in files)
        {
            all.Write(data);
        }

        return all.ToArray();
    }

    /// <summary>AES-128-XTS encryption as an NCA's header has it: 0x200-byte sectors from 0, each sector's number big-endian in its tweak.</summary>
    public static void Encrypt(byte[] buffer, byte[] key)
    {
        using var data = Aes.Create();
        using var tweakKey = Aes.Create();
        data.Key = key[..16];
        tweakKey.Key = key[16..32];
        for (var sector = 0; sector < buffer.Length / 0x200; sector++)
        {
            var number = new byte[16];
            BinaryPrimitives.WriteUInt64BigEndian(number.AsSpan(8), (ulong)sector);
            var tweak = tweakKey.EncryptEcb(number, PaddingMode.None);
            for (var block = 0; block < 0x200 / 16; block++)
            {
                var at = (sector * 0x200) + (block * 16);
                var plain = buffer.AsSpan(at, 16).ToArray();
                Xor(plain, tweak);
                var cipher = data.EncryptEcb(plain, PaddingMode.None);
                Xor(cipher, tweak);
                cipher.CopyTo(buffer, at);
                Double(tweak);
            }
        }
    }

    private static void Xor(byte[] block, byte[] with)
    {
        for (var i = 0; i < 16; i++)
        {
            block[i] ^= with[i];
        }
    }

    /// <summary>The tweak times α in GF(2¹²⁸), as XTS moves from block to block.</summary>
    private static void Double(byte[] tweak)
    {
        var carry = 0;
        for (var i = 0; i < 16; i++)
        {
            var next = tweak[i] >> 7;
            tweak[i] = (byte)((tweak[i] << 1) | carry);
            carry = next;
        }

        if (carry != 0)
        {
            tweak[0] ^= 0x87;
        }
    }
}

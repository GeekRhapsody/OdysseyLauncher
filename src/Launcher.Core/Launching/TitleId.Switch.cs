using System.Buffers.Binary;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching;

// A Switch or Switch 2 game's title id (A5 RomM, "Title ids"): 16 hex digits, the base game's (an update's or DLC's
// folded to it), which names its save folder in Eden's NAND. From a tag in the file's name, or from the program id in
// an NCA's header, which is encrypted with the console's header key: the user's own, read from the prod.keys their
// emulator needs to run games at all, never shipped, kept or logged. Does file I/O: never on the main thread.
public static partial class TitleId
{
    /// <summary>An NCA's header, of which the first 0x400 bytes (two of its 0x200-byte sectors) hold the program id.</summary>
    private const int NcaHeaderBytes = 0x400;

    private const int NcaSector = 0x200;

    /// <summary>At most this many of a package's files are looked at: a game's has a handful, an XCI's secure partition a few dozen.</summary>
    private const int MaxPackageFiles = 256;

    /// <summary>A package's file table is read whole; a larger one isn't a game's.</summary>
    private const int MaxTableBytes = 256 * 1024;

    /// <summary>The bits an update (<c>+0x800</c>) and DLC (<c>+0x1000</c> and up) add to their game's id.</summary>
    private const ulong NotTheBase = 0x1FFF;

    /// <summary>
    /// The title id tagged in <paramref name="path"/>'s file name (<c>Game [0100ABCD12340000][v0].nsp</c>, the last such
    /// tag), folded to its base game's; null without one. Switch ids start <c>01</c>, Switch 2's <c>04</c>. No file I/O.
    /// </summary>
    public static string? SwitchFromName(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        var matches = SwitchTag().Matches(Path.GetFileName(Path.TrimEndingDirectorySeparator(path)));
        return matches.Count == 0 ? null : SwitchBase(matches[^1].Groups[1].Value);
    }

    /// <summary>The base game's id of a Switch id (an update's or a DLC's folded to it), upper case; null when it isn't 16 hex digits.</summary>
    public static string? SwitchBase(string id)
    {
        ArgumentNullException.ThrowIfNull(id);
        return id.Length == 16 && ulong.TryParse(id, NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out var value) && value != 0
            ? (value & ~NotTheBase).ToString("X16", CultureInfo.InvariantCulture)
            : null;
    }

    /// <summary>
    /// The <c>header_key</c> in a <c>prod.keys</c> (<c>name = hex</c> lines): 32 bytes, or null when the file, the key
    /// or its value isn't there. The key is a secret: it never goes in a log or a message.
    /// </summary>
    public static byte[]? SwitchHeaderKey(string keysFile)
    {
        ArgumentNullException.ThrowIfNull(keysFile);
        try
        {
            if (!File.Exists(keysFile) || new FileInfo(keysFile).Length > MaxTableBytes)
            {
                return null;
            }

            foreach (var line in File.ReadLines(keysFile))
            {
                var at = line.IndexOf('=', StringComparison.Ordinal);
                if (at > 0 && line[..at].Trim().Equals("header_key", StringComparison.OrdinalIgnoreCase))
                {
                    var value = line[(at + 1)..].Trim();
                    return value.Length == 64 && IsHex(value) ? Convert.FromHexString(value) : null;
                }
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // An unreadable keys file is a game without an id from its file, as one without keys is.
            return null;
        }

        return null;
    }

    /// <summary>
    /// The base title id of the game in an NSP or NSZ (a PFS0) or an XCI or XCZ, from its NCAs' headers decrypted with
    /// <paramref name="headerKey"/>: its Program NCAs' (else its Meta NCAs'), the lowest when it holds several games.
    /// Null for another kind of file, a wrong key, or a file that can't be read.
    /// </summary>
    public static string? SwitchFromFile(string path, byte[] headerKey)
    {
        ArgumentNullException.ThrowIfNull(path);
        ArgumentNullException.ThrowIfNull(headerKey);
        if (headerKey.Length != 32 || !File.Exists(path))
        {
            return null;
        }

        try
        {
            using var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 4096, FileOptions.RandomAccess);
            var ncas = Pfs0Files(file, 0) ?? XciFiles(file);
            if (ncas is null)
            {
                return null;
            }

            using var aes = new NcaHeaderCipher(headerKey);
            return ProgramId(file, ncas, aes);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or CryptographicException)
        {
            return null;
        }
    }

    /// <summary>
    /// The lowest id of the NCAs' Meta contents (content type 1) that are a game's own, not an update's or a DLC's; else
    /// the lowest base id of their Program contents (0), else of their Meta contents. A game's own meta comes first because
    /// a dump can bundle another release's update with the game (another region's, its id lower), whose Program NCA
    /// carries that release's id.
    /// </summary>
    private static string? ProgramId(FileStream file, List<(string Name, long Offset)> ncas, NcaHeaderCipher cipher)
    {
        ulong? game = null, program = null, meta = null;
        var header = new byte[NcaHeaderBytes];
        foreach (var (name, offset) in ncas)
        {
            if (!name.EndsWith(".nca", StringComparison.OrdinalIgnoreCase) && !name.EndsWith(".ncz", StringComparison.OrdinalIgnoreCase)
                || !ReadAt(file, offset, header))
            {
                continue;
            }

            cipher.Decrypt(header);

            // NCA3 is every game's since firmware 1.0's; NCA2's main header is encrypted the same way.
            if (!header.AsSpan(0x200, 4).SequenceEqual("NCA3"u8) && !header.AsSpan(0x200, 4).SequenceEqual("NCA2"u8))
            {
                continue;
            }

            var raw = BinaryPrimitives.ReadUInt64LittleEndian(header.AsSpan(0x210));
            var id = raw & ~NotTheBase;
            if (id == 0)
            {
                continue;
            }

            if (header[0x205] == 0)
            {
                program = Math.Min(program ?? ulong.MaxValue, id);
            }
            else if (header[0x205] == 1)
            {
                meta = Math.Min(meta ?? ulong.MaxValue, id);
                game = raw == id ? Math.Min(game ?? ulong.MaxValue, id) : game;
            }
        }

        return (game ?? program ?? meta)?.ToString("X16", CultureInfo.InvariantCulture);
    }

    /// <summary>
    /// A PFS0's files at <paramref name="at"/> (an NSP or NSZ), each by name with where its data starts in the file; null
    /// when there's no PFS0 there. Its header: the magic, how many files, the names' size; 24 bytes a file (its data's
    /// offset and size, its name's offset); the names; then the data.
    /// </summary>
    private static List<(string Name, long Offset)>? Pfs0Files(FileStream file, long at) => PartitionFiles(file, at, "PFS0"u8, 0x18);

    /// <summary>An HFS0's files (an XCI's partitions, and each partition's files): as a PFS0's, but 0x40 bytes a file (with its hash).</summary>
    private static List<(string Name, long Offset)>? Hfs0Files(FileStream file, long at) => PartitionFiles(file, at, "HFS0"u8, 0x40);

    private static List<(string Name, long Offset)>? PartitionFiles(FileStream file, long at, ReadOnlySpan<byte> magic, int entrySize)
    {
        var head = new byte[16];
        if (!ReadAt(file, at, head) || !head.AsSpan(0, 4).SequenceEqual(magic))
        {
            return null;
        }

        var count = BinaryPrimitives.ReadUInt32LittleEndian(head.AsSpan(4));
        var namesSize = BinaryPrimitives.ReadUInt32LittleEndian(head.AsSpan(8));
        var tableSize = (long)count * entrySize + namesSize;
        if (count == 0 || count > MaxPackageFiles || tableSize > MaxTableBytes)
        {
            return null;
        }

        var table = new byte[tableSize];
        if (!ReadAt(file, at + 16, table))
        {
            return null;
        }

        var dataStart = at + 16 + tableSize;
        var names = table.AsSpan((int)(count * entrySize));
        var files = new List<(string, long)>((int)count);
        for (var i = 0; i < count; i++)
        {
            var entry = table.AsSpan(i * entrySize, entrySize);
            var offset = BinaryPrimitives.ReadUInt64LittleEndian(entry);
            var nameAt = BinaryPrimitives.ReadUInt32LittleEndian(entry[16..]);
            if (nameAt >= names.Length || offset > long.MaxValue - (ulong)dataStart)
            {
                return null;
            }

            var end = names[(int)nameAt..].IndexOf((byte)0);
            var name = Encoding.UTF8.GetString(end < 0 ? names[(int)nameAt..] : names.Slice((int)nameAt, end));
            files.Add((name, dataStart + (long)offset));
        }

        return files;
    }

    /// <summary>
    /// The files of an XCI's (or XCZ's) secure partition, where its game is; null when it isn't an XCI. The card's
    /// header (<c>HEAD</c> at 0x100) gives where its root HFS0 is (at 0x130); a dump with the card's key area in front
    /// has it all 0x1000 bytes later.
    /// </summary>
    private static List<(string Name, long Offset)>? XciFiles(FileStream file)
    {
        foreach (var start in (long[])[0, 0x1000])
        {
            var head = new byte[0x40];
            if (!ReadAt(file, start + 0x100, head) || !head.AsSpan(0, 4).SequenceEqual("HEAD"u8))
            {
                continue;
            }

            var root = start + (long)BinaryPrimitives.ReadUInt64LittleEndian(head.AsSpan(0x30));
            var partitions = Hfs0Files(file, root);
            var secure = partitions?.Find(p => p.Name == "secure");
            return secure is { Name: not null } found ? Hfs0Files(file, found.Offset) : null;
        }

        return null;
    }

    /// <summary>Fills <paramref name="buffer"/> from <paramref name="offset"/>; false when the file ends first.</summary>
    private static bool ReadAt(FileStream file, long offset, byte[] buffer)
    {
        if (offset < 0 || offset > file.Length - buffer.Length)
        {
            return false;
        }

        file.Position = offset;
        file.ReadExactly(buffer);
        return true;
    }

    private static bool IsHex(string value)
    {
        foreach (var c in value)
        {
            if (!char.IsAsciiHexDigit(c))
            {
                return false;
            }
        }

        return true;
    }

    [GeneratedRegex(@"\[(0[14][0-9A-Fa-f]{14})\]", RegexOptions.CultureInvariant)]
    private static partial Regex SwitchTag();

    /// <summary>
    /// AES-128-XTS as an NCA's header uses it: the header key's first half decrypts, its second encrypts the tweak,
    /// 0x200-byte sectors numbered from 0, and the sector number big-endian in the tweak (Nintendo's; IEEE 1619 has it
    /// little-endian, which is the same for sector 0).
    /// </summary>
    internal sealed class NcaHeaderCipher : IDisposable
    {
        private readonly Aes _data = Aes.Create();
        private readonly Aes _tweak = Aes.Create();

        public NcaHeaderCipher(byte[] key)
        {
            _data.Key = key[..16];
            _tweak.Key = key[16..32];
        }

        /// <summary>Decrypts <paramref name="buffer"/> in place, a whole number of sectors from sector 0.</summary>
        public void Decrypt(byte[] buffer)
        {
            var tweaks = new byte[NcaSector];
            var plain = new byte[NcaSector];
            for (var sector = 0; sector < buffer.Length / NcaSector; sector++)
            {
                var block = buffer.AsSpan(sector * NcaSector, NcaSector);
                Tweaks((ulong)sector, tweaks);
                Xor(block, tweaks);
                _data.DecryptEcb(block, plain, PaddingMode.None);
                plain.CopyTo(block);
                Xor(block, tweaks);
            }
        }

        /// <summary>Each 16-byte block's tweak in a sector: the encrypted sector number, then multiplied by α in GF(2¹²⁸) from block to block.</summary>
        private void Tweaks(ulong sector, byte[] tweaks)
        {
            Span<byte> number = stackalloc byte[16];
            Span<byte> tweak = stackalloc byte[16];
            number.Clear();
            BinaryPrimitives.WriteUInt64BigEndian(number[8..], sector);
            _tweak.EncryptEcb(number, tweak, PaddingMode.None);
            for (var block = 0; block < tweaks.Length / 16; block++)
            {
                tweak.CopyTo(tweaks.AsSpan(block * 16));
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

        private static void Xor(Span<byte> block, byte[] with)
        {
            for (var i = 0; i < block.Length; i++)
            {
                block[i] ^= with[i];
            }
        }

        public void Dispose()
        {
            _data.Dispose();
            _tweak.Dispose();
        }
    }
}

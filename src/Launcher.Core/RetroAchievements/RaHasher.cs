using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;
using Launcher.Core.Launching.Discs;
using Launcher.Core.Scanning;

namespace Launcher.Core.RetroAchievements;

/// <summary>
/// A ROM's hash as RetroAchievements knows its games by: rcheevos' <c>src/rhash/hash_rom.c</c> (MIT, 12.5), its cartridge
/// and arcade systems, in C# (discs are <see cref="RaDiscHasher"/>). <c>RaHasherTests</c> checks it with rcheevos' own made-up ROMs and hashes. Does file I/O:
/// never on the main thread.
/// </summary>
internal static class RaHasher
{
    /// <summary>rcheevos' <c>MAX_BUFFER_SIZE</c>: only a ROM's first 64 MB are hashed.</summary>
    public const int MaxBytes = 64 * 1024 * 1024;

    private const int NeoHeader = 4096;
    private const int NdsHeader = 512;
    private const int NdsIcon = 0xA00;

    /// <summary>Files that aren't a ROM but name or hold others: hashing one as it is would match nothing.</summary>
    private static readonly string[] Containers = [".m3u", ".cue", ".gdi", ".ccd", ".chd", ".lnk", ".desktop", ".sh", ".bat", ".cmd"];

    /// <summary>The folders FBNeo loads console games from, which are part of the set's name there.</summary>
    private static readonly HashSet<string> FbNeoFolders = new(StringComparer.Ordinal)
    {
        "nes", "fds", "sms", "msx", "ngp", "pce", "chf", "sgx", "tg16", "msx1", "neocd", "coleco", "sg1000", "genesis", "gamegear", "megadriv",
        "pcengine", "channelf", "spectrum", "megadrive", "supergrafx", "zxspectrum", "mastersystem", "colecovision",
    };

    /// <summary>The hash (32 lower-case hex digits) of the ROM at <paramref name="path"/>; null when it's one the launcher can't hash.</summary>
    /// <param name="extensions">The system's, to find the ROM in an archive.</param>
    /// <param name="tempDir">For a ROM that must be taken out of its archive whole.</param>
    /// <exception cref="InvalidDataException">An archive can't be read.</exception>
    /// <exception cref="IOException">The file can't be read.</exception>
    public static string? Hash(RaSystem system, string path, IReadOnlyList<string> extensions, string tempDir, CancellationToken cancellationToken)
    {
        if (system.Hash == RaHashKind.None)
        {
            return null;
        }

        if (system.Hash == RaHashKind.Arcade)
        {
            return HasExtension(path, ".neo") ? HashNeo(path) : Md5(Encoding.UTF8.GetBytes(ArcadeName(path)));
        }

        if (system.Playlists && HasExtension(path, ".m3u"))
        {
            path = FirstOf(path) ?? path;
        }

        if (system.Hash >= RaHashKind.Psx && !(system.Hash == RaHashKind.Psp && HasExtension(path, ".pbp")))
        {
            using var disc = DiscImage.Open(path, RaDiscHasher.TrackOf(system.Hash));
            return disc is null ? null : RaDiscHasher.Hash(system.Hash, disc);
        }

        if (Containers.Any(e => HasExtension(path, e)))
        {
            return null;
        }

        using var rom = RaRomFile.Open(path, extensions, system.Hash == RaHashKind.Nds ? null : MaxBytes, tempDir, cancellationToken);
        return rom is null ? null
            : system.Hash == RaHashKind.Nds ? HashNds(rom)
            : HashBytes(system.Hash, ReadUpTo(rom, (int)Math.Min(rom.Length, MaxBytes)));
    }

    private static string? HashBytes(RaHashKind kind, byte[] rom) => kind switch
    {
        RaHashKind.N64 => HashN64(rom),
        RaHashKind.Arduboy => rom.AsSpan().StartsWith("PK"u8) ? null : HashLines(rom),
        _ => Md5(rom.AsSpan(HeaderLength(kind, rom))),
    };

    /// <summary>The header a dump of the system may start with, which isn't part of the game.</summary>
    private static int HeaderLength(RaHashKind kind, ReadOnlySpan<byte> rom) => kind switch
    {
        RaHashKind.Atari7800 when rom.Length > 128 && rom[1..].StartsWith("ATARI7800"u8) => 128,
        RaHashKind.Lynx when rom.Length > 64 && rom.StartsWith("LYNX\0"u8) => 64,
        RaHashKind.Nes when rom.Length > 16 && (rom.StartsWith("NES\x1a"u8) || rom.StartsWith("FDS\x1a"u8)) => 16,
        RaHashKind.Scv when rom.Length > 32 && rom.StartsWith("EmuSCV"u8) => 32,
        RaHashKind.Snes when rom.Length % 0x2000 == 512 => 512,
        RaHashKind.PcEngine when (rom.Length & 512) != 0 => 512,
        _ => 0,
    };

    /// <summary>The set's name: the file's, after its folder's and an underscore for one of FBNeo's console folders.</summary>
    internal static string ArcadeName(string path)
    {
        var parts = path.Split('/', '\\');
        var file = parts[^1];
        var dot = file.LastIndexOf('.');
        if (dot < 0)
        {
            return file;
        }

        var folder = parts.Length > 1 ? parts[^2].ToLowerInvariant() : string.Empty;
        return FbNeoFolders.Contains(folder) ? $"{folder}_{file[..dot]}" : file[..dot];
    }

    /// <summary>A <c>.neo</c> cartridge (Geolith's) without its header, whose texts differ between the tools that write it.</summary>
    private static string? HashNeo(string path)
    {
        using var file = File.OpenRead(path);
        var header = ReadUpTo(file, NeoHeader);
        return header.Length < NeoHeader || file.Length <= NeoHeader || !header.AsSpan().StartsWith("NEO\x01"u8)
            ? null
            : Md5(ReadUpTo(file, (int)Math.Min(file.Length - NeoHeader, MaxBytes)));
    }

    /// <summary>By its first byte: <c>.z64</c> and a 64DD disk as they are, <c>.v64</c> with its bytes swapped in pairs, <c>.n64</c> in fours; null for anything else.</summary>
    private static string? HashN64(byte[] rom)
    {
        if (rom.Length == 0)
        {
            return null;
        }

        switch (rom[0])
        {
            case 0x80 or 0xE8 or 0x22:
                break;
            case 0x37:
                Swap(rom, 2);
                break;
            case 0x40:
                Swap(rom, 4);
                break;
            default:
                return null;
        }

        return Md5(rom);
    }

    private static void Swap(byte[] rom, int unit)
    {
        for (var i = 0; i + unit <= rom.Length; i += unit)
        {
            rom.AsSpan(i, unit).Reverse();
        }
    }

    /// <summary>A DS ROM: its header's first 0x160 bytes, the ARM9 and ARM7 programs and the icon and titles, after a SuperCard's header if it has one.</summary>
    private static string? HashNds(Stream rom)
    {
        long start = 0;
        var header = ReadAt(rom, 0, NdsHeader);
        if (header.Length == NdsHeader && header.AsSpan().StartsWith((ReadOnlySpan<byte>)[0x2E, 0, 0, 0xEA]) && header.AsSpan(0xB0, 4).SequenceEqual((ReadOnlySpan<byte>)[0x44, 0x46, 0x96, 0]))
        {
            start = NdsHeader;
            header = ReadAt(rom, start, NdsHeader);
        }

        if (header.Length < NdsHeader)
        {
            return null;
        }

        long Field(int at) => BinaryPrimitives.ReadUInt32LittleEndian(header.AsSpan(at));
        var (arm9, arm9Size, arm7, arm7Size) = (Field(0x20), Field(0x2C), Field(0x30), Field(0x3C));
        if (arm9Size + arm7Size > 16 * 1024 * 1024)
        {
            // Not a DS ROM: its programs are about 1 MB each at most.
            return null;
        }

        var arm9Code = ReadAt(rom, start + arm9, (int)arm9Size);
        var arm7Code = ReadAt(rom, start + arm7, (int)arm7Size);
        if (arm9Code.Length < arm9Size || arm7Code.Length < arm7Size)
        {
            return null;
        }

        // Homebrew's icon can be cut short: the rest counts as zeros.
        var icon = new byte[NdsIcon];
        ReadAt(rom, start + Field(0x68), NdsIcon).CopyTo(icon, 0);

        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(header.AsSpan(0, 0x160));
        md5.AppendData(arm9Code);
        md5.AppendData(arm7Code);
        md5.AppendData(icon);
        return Hex(md5.GetHashAndReset());
    }

    /// <summary>A text file's lines, each ending in a line feed however the file ends them.</summary>
    private static string HashLines(ReadOnlySpan<byte> text)
    {
        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        do
        {
            var end = text.IndexOfAny((byte)'\r', (byte)'\n');
            md5.AppendData(end < 0 ? text : text[..end]);
            md5.AppendData("\n"u8);
            text = end < 0 ? [] : text[(end + (text[end..].StartsWith("\r\n"u8) ? 2 : 1))..];
        }
        while (!text.IsEmpty);

        return Hex(md5.GetHashAndReset());
    }

    /// <summary>A playlist's first file, in full; null when it lists none.</summary>
    private static string? FirstOf(string playlist)
    {
        if (new FileInfo(playlist).Length > PlaylistParser.MaxBytes)
        {
            return null;
        }

        var files = PlaylistParser.Parse(".m3u", File.ReadAllText(playlist));
        return files.Count == 0 ? null : Path.Combine(Path.GetDirectoryName(playlist)!, files[0].Replace('\\', '/'));
    }

    private static bool HasExtension(string path, string extension) => path.EndsWith(extension, StringComparison.OrdinalIgnoreCase);

    private static byte[] ReadAt(Stream stream, long offset, int count)
    {
        stream.Position = Math.Min(offset, stream.Length);
        return ReadUpTo(stream, count);
    }

    /// <summary>The next <paramref name="count"/> bytes, or as many as there are.</summary>
    private static byte[] ReadUpTo(Stream stream, int count)
    {
        var bytes = new byte[Math.Min(count, stream.Length - stream.Position)];
        var read = stream.ReadAtLeast(bytes, bytes.Length, throwOnEndOfStream: false);
        return read == bytes.Length ? bytes : bytes[..read];
    }

    private static string Md5(ReadOnlySpan<byte> bytes)
    {
        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(bytes);
        return Hex(md5.GetHashAndReset());
    }

    private static string Hex(byte[] hash) => Convert.ToHexStringLower(hash);
}

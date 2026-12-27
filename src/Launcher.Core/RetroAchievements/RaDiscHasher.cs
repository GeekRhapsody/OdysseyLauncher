using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;
using Launcher.Core.Launching.Discs;

namespace Launcher.Core.RetroAchievements;

/// <summary>
/// A disc's hash as RetroAchievements knows its games by: rcheevos' <c>src/rhash/hash_disc.c</c> (MIT, 12.5) in C#. It
/// covers a few files or sectors inside the disc, never the image, so a CHD, a CSO and the image they were made from hash
/// the same. <c>RaDiscHasherTests</c> checks it with rcheevos' own made-up discs and hashes.
/// </summary>
internal static class RaDiscHasher
{
    private const int Sector = DiscImage.SectorSize;

    /// <summary>What rcheevos reads of a <c>SYSTEM.CNF</c>.</summary>
    private const int MaxCnf = Sector - 1;

    /// <summary>A Dreamcast disc's high-density area, where its game is.</summary>
    private const int GdRomStart = 45000;

    /// <summary>The track a system's game is on.</summary>
    public static DiscTrack TrackOf(RaHashKind kind) => kind switch
    {
        RaHashKind.PcEngineCd => DiscTrack.FirstData,
        RaHashKind.PcFx => DiscTrack.LargestData,
        RaHashKind.Dreamcast => DiscTrack.GdRom,
        _ => DiscTrack.First,
    };

    /// <summary>The disc's hash; null when it isn't one of the system's.</summary>
    /// <exception cref="InvalidDataException">The image is corrupt, or stored in a way the reader doesn't read.</exception>
    public static string? Hash(RaHashKind kind, DiscImage disc) => kind switch
    {
        RaHashKind.Psx => HashPlayStation(disc, "BOOT", "cdrom:", isPsx: true),
        RaHashKind.Ps2 => HashPlayStation(disc, "BOOT2", "cdrom0:", isPsx: false),
        RaHashKind.Psp => HashFiles(disc, "PSP_GAME/PARAM.SFO", "PSP_GAME/SYSDIR/EBOOT.BIN"),
        RaHashKind.SegaDisc => HashSega(disc),
        RaHashKind.Dreamcast => HashDreamcast(disc),
        RaHashKind.PcEngineCd => HashPcEngine(disc),
        RaHashKind.PcFx => HashPcFx(disc),
        RaHashKind.ThreeDo => HashThreeDo(disc),
        RaHashKind.NeoGeoCd => HashNeoGeo(disc),
        _ => null,
    };

    /// <summary>The program <c>SYSTEM.CNF</c> starts (or a PlayStation's <c>PSX.EXE</c>): its name as written there, then its bytes.</summary>
    private static string? HashPlayStation(DiscImage disc, string key, string prefix, bool isPsx)
    {
        var name = Iso9660.ReadFile(disc, "SYSTEM.CNF", int.MaxValue, MaxCnf) is { } cnf ? BootFile(Encoding.Latin1.GetString(cnf), key, prefix) : null;
        var file = name is null ? null : Iso9660.Find(disc, name.Replace('\\', '/'));
        if (file is null && isPsx)
        {
            (name, file) = ("PSX.EXE", Iso9660.Find(disc, "PSX.EXE"));
        }

        var header = new byte[Sector];
        if (file is not { } program || !disc.ReadSector(program.Sector, header))
        {
            return null;
        }

        // A PlayStation program's own header says its length, without the header: the directory's can be longer.
        var size = isPsx && header.AsSpan().StartsWith("PS-X EX"u8) ? unchecked(BinaryPrimitives.ReadUInt32LittleEndian(header.AsSpan(28)) + Sector) : program.Size;
        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(Encoding.Latin1.GetBytes(name!));
        Append(md5, disc, program.Sector, size);
        return Hex(md5);
    }

    /// <summary>The file a <c>SYSTEM.CNF</c>'s <paramref name="key"/> line names, without its device and version; null without one.</summary>
    internal static string? BootFile(string cnf, string key, string prefix)
    {
        foreach (var line in cnf.Split('\0')[0].Split('\n'))
        {
            if (!line.StartsWith(key, StringComparison.Ordinal) || line[key.Length..].TrimStart() is not ['=', .. var value])
            {
                continue;
            }

            value = value.TrimStart();
            value = (value.StartsWith(prefix, StringComparison.Ordinal) ? value[prefix.Length..] : value).TrimStart('\\');
            var end = value.AsSpan().IndexOfAny(" \t\r\v\f;");
            return end < 0 ? value : value[..end];
        }

        return null;
    }

    /// <summary>Whole files, one after another; null when one isn't there.</summary>
    private static string? HashFiles(DiscImage disc, params ReadOnlySpan<string> paths)
    {
        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        foreach (var path in paths)
        {
            if (Iso9660.Find(disc, path) is not { } file || !Append(md5, disc, file.Sector, file.Size))
            {
                return null;
            }
        }

        return Hex(md5);
    }

    /// <summary>A Mega-CD's or Saturn's volume and ROM headers.</summary>
    private static string? HashSega(DiscImage disc)
    {
        var sector = new byte[Sector];
        if (!disc.ReadSector(0, sector) || !(sector.AsSpan().StartsWith("SEGADISCSYSTEM  "u8) || sector.AsSpan().StartsWith("SEGA SEGASATURN "u8)))
        {
            return null;
        }

        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(sector, 0, 512);
        return Hex(md5);
    }

    /// <summary>A GD-ROM's boot header (<c>IP.BIN</c>'s first 256 bytes), then the program it names.</summary>
    private static string? HashDreamcast(DiscImage disc)
    {
        var header = new byte[Sector];
        if (!disc.ReadSector(GdRomStart, header) || !header.AsSpan().StartsWith("SEGA SEGAKATANA "u8))
        {
            return null;
        }

        var name = Encoding.Latin1.GetString(header, 96, 16).Split(' ', '\t', '\r', '\n', '\v', '\f')[0].TrimEnd('\0');
        if (name.Length == 0 || Iso9660.Find(disc, name, GdRomStart) is not { } program)
        {
            return null;
        }

        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(header, 0, 256);
        return Append(md5, disc, program.Sector, program.Size) ? Hex(md5) : null;
    }

    /// <summary>The disc's title and the program its second sector points to, or a GameExpress disc's <c>BOOT.BIN</c>.</summary>
    private static string? HashPcEngine(DiscImage disc)
    {
        var header = new byte[Sector];
        if (!disc.ReadSector(1, header))
        {
            return null;
        }

        if (!header.AsSpan(32).StartsWith("PC Engine CD-ROM SYSTEM"u8))
        {
            return HashFiles(disc, "BOOT.BIN");
        }

        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(header, 106, 22);
        AppendSectors(md5, disc, (header[0] << 16) | (header[1] << 8) | header[2], header[3]);
        return Hex(md5);
    }

    private static string? HashPcFx(DiscImage disc)
    {
        var header = new byte[Sector];
        if (!disc.ReadSector(0, header))
        {
            return null;
        }

        if (!header.AsSpan().StartsWith("PC-FX:Hu_CD-ROM"u8))
        {
            // Some of its discs say they're a PC Engine's.
            return disc.ReadSector(1, header) && header.AsSpan(32).StartsWith("PC Engine CD-ROM SYSTEM"u8) ? HashPcEngine(disc) : null;
        }

        if (!disc.ReadSector(1, header))
        {
            return null;
        }

        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(header, 0, 128);
        int Triple(int at) => header[at] | (header[at + 1] << 8) | (header[at + 2] << 16);
        AppendSectors(md5, disc, Triple(32), Triple(36));
        return Hex(md5);
    }

    /// <summary>The Opera file system's volume header, then its <c>LaunchMe</c>.</summary>
    private static string? HashThreeDo(DiscImage disc)
    {
        var sector = new byte[Sector];
        if (!disc.ReadSector(0, sector) || !sector.AsSpan().StartsWith((ReadOnlySpan<byte>)[1, 0x5A, 0x5A, 0x5A, 0x5A, 0x5A, 1]))
        {
            return null;
        }

        using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
        md5.AppendData(sector, 0, 132);
        var blockSize = Big24(sector, 0x4D);
        long root = (long)Big24(sector, 0x65) * blockSize;
        var at = root;

        // A directory is a chain of blocks: no real one is anywhere near this long.
        for (var blocks = 0; blocks < 1024 && disc.ReadSector(at / Sector, sector); blocks++)
        {
            if (LaunchMe(sector) is { } program)
            {
                return Append(md5, disc, program.Sector, program.Size) ? Hex(md5) : null;
            }

            var next = (sector[2] << 8) | sector[3];
            if (next == 0xFFFF)
            {
                return null;
            }

            at = root + ((long)next * blockSize);
        }

        return null;
    }

    /// <summary>A directory block's <c>LaunchMe</c> file, or null.</summary>
    private static (long Sector, long Size)? LaunchMe(byte[] block)
    {
        var stop = Math.Min(Big24(block, 0x0D), Sector);
        for (var at = (block[0x12] << 8) | block[0x13]; at + 0x48 <= stop;)
        {
            var name = Encoding.Latin1.GetString(block, at + 0x20, 32).Split('\0')[0];
            if (block[at + 3] == 2 && name.Equals("LaunchMe", StringComparison.OrdinalIgnoreCase))
            {
                return ((long)Big24(block, at + 0x45) * Big24(block, at + 0x0D) / Sector, Big24(block, at + 0x11));
            }

            at += 0x48 + (block[at + 0x43] * 4);
        }

        return null;
    }

    /// <summary>Every program <c>IPL.TXT</c> loads, in its order.</summary>
    private static string? HashNeoGeo(DiscImage disc)
    {
        if (Iso9660.ReadFile(disc, "IPL.TXT", int.MaxValue, 1023) is not { } list)
        {
            return null;
        }

        var programs = Encoding.Latin1.GetString(list).Split('\0', '\x1a')[0].Split('\n')
            .Select(l => (Line: l, Dot: l.IndexOf('.', StringComparison.Ordinal)))
            .Where(l => l.Dot >= 0 && l.Line.AsSpan(l.Dot).StartsWith(".PRG", StringComparison.OrdinalIgnoreCase))
            .Select(l => l.Line[..(l.Dot + 4)])
            .ToArray();
        return HashFiles(disc, programs);
    }

    private static int Big24(byte[] bytes, int at) => (bytes[at] << 16) | (bytes[at + 1] << 8) | bytes[at + 2];

    /// <summary>A file's bytes, at most <see cref="RaHasher.MaxBytes"/>, or as many as the image has; false when it has none.</summary>
    private static bool Append(IncrementalHash md5, DiscImage disc, long sector, long size)
    {
        var buffer = new byte[Sector];
        if (!disc.ReadSector(sector, buffer))
        {
            return false;
        }

        size = Math.Min(size, RaHasher.MaxBytes);
        do
        {
            md5.AppendData(buffer, 0, (int)Math.Min(size, Sector));
            size -= Sector;
            sector++;
        }
        while (size > 0 && disc.ReadSector(sector, buffer));

        return true;
    }

    private static void AppendSectors(IncrementalHash md5, DiscImage disc, long sector, long count)
    {
        if (count > 0)
        {
            Append(md5, disc, sector, count * Sector);
        }
    }

    private static string Hex(IncrementalHash md5) => Convert.ToHexStringLower(md5.GetHashAndReset());
}

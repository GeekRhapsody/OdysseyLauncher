using System.Buffers.Binary;
using System.Text;

namespace Launcher.Core.Tests.RetroAchievements;

/// <summary>
/// rcheevos' own made-up discs (its <c>test/rhash/data.c</c>, MIT, Copyright (c) 2018 RetroAchievements.org), whose
/// hashes its tests give. Their directories are written as ISO 9660 has them, where rcheevos leaves out what it doesn't
/// read: no hash covers them.
/// </summary>
internal sealed class MadeUpDisc
{
    private const int Sector = 2048;
    private const int Root = 17;

    private readonly byte[] _image;
    private readonly Dictionary<string, int> _folders = new(StringComparer.Ordinal) { [string.Empty] = Root };
    private int _next = Root + 1;

    /// <param name="start">The disc's sector the image starts at, which a GD-ROM's directories count from.</param>
    public MadeUpDisc(int sectors, int start = 0)
    {
        _image = new byte[sectors * Sector];
        Start = start;
        ((byte[])[1, .. "CD001"u8, 1]).CopyTo(_image, 16 * Sector);
        Record("\0", Root, Sector, directory: true).CopyTo(_image, (16 * Sector) + 156);
    }

    public int Start { get; }

    public byte[] Image => _image;

    /// <summary><c>generate_psx_bin</c>.</summary>
    public static byte[] Psx(string program, int size)
    {
        var disc = new MadeUpDisc(((size + 2047) / 2048) + 20);
        disc.Add("SYSTEM.CNF", Encoding.ASCII.GetBytes($"BOOT=cdrom:\\{program};1\nTCB=4\nEVENT=10\nSTACK=801FFFF0\n"));
        disc.Add(program.TrimStart('\\'), PsxProgram(size));
        return disc.Image;
    }

    /// <summary>A PlayStation program whose header gives its size.</summary>
    public static byte[] PsxProgram(int size)
    {
        var program = MadeUpRoms.Generic(size);
        "PS-X EXE"u8.CopyTo(program);
        BinaryPrimitives.WriteInt32LittleEndian(program.AsSpan(28), size - Sector);
        return program;
    }

    /// <summary><c>generate_ps2_bin</c>.</summary>
    public static byte[] Ps2(string name, int size)
    {
        var disc = new MadeUpDisc(((size + 2047) / 2048) + 20);
        disc.Add("SYSTEM.CNF", Encoding.ASCII.GetBytes($"BOOT2 = cdrom0:\\{name};1\nVER = 1.0\nVMODE = NTSC\n"));
        var program = MadeUpRoms.Generic(size);
        "\x7f"u8.CopyTo(program);
        "ELF"u8.CopyTo(program.AsSpan(1));
        disc.Add(name, program);
        return disc.Image;
    }

    /// <summary><c>generate_dreamcast_bin</c>: its third track, and where in it the program is (rcheevos puts it in the last track of a disc with more).</summary>
    public static byte[] Dreamcast(int programTrack, int size)
    {
        const string Header =
            "SEGA SEGAKATANA SEGA ENTERPRISES5966 GD-ROM1/1   U      918FA01 X-1234N   V1.00120200910        1ST_READ.BIN    RETROACHIEVEMENTUNIT TEST       ";
        var sectors = (size + 2047) / 2048;
        var disc = new MadeUpDisc(sectors + 18, 45000);
        Encoding.ASCII.GetBytes(Header.PadRight(256)).CopyTo(disc._image, 0);
        disc.Entry(Root, disc.Record("1ST_READ.BIN;1", programTrack - 45000 + 18, size, directory: false));
        MadeUpRoms.Generic(sectors * Sector).CopyTo(disc._image, 18 * Sector);
        return disc.Image;
    }

    /// <summary><c>generate_pce_cd_bin</c>.</summary>
    public static byte[] PcEngine(int sectors)
    {
        var image = new byte[(sectors + 2) * Sector];
        ((byte[])[0, 0, 2, (byte)sectors, 0, 0x40, 0, 0x40, 0, 1, 2, 3, 4]).CopyTo(image, Sector);
        Encoding.ASCII.GetBytes("PC Engine CD-ROM SYSTEM\0Copyright HUDSON SOFT / NEC Home Electronics,Ltd.\0GAMENAME".PadRight(96)).CopyTo(image, Sector + 32);
        MadeUpRoms.Generic(sectors * Sector).CopyTo(image, 2 * Sector);
        return image;
    }

    /// <summary><c>generate_pcfx_bin</c>.</summary>
    public static byte[] PcFx(int sectors)
    {
        var image = new byte[(sectors + 2) * Sector];
        "PC-FX:Hu_CD-ROM"u8.CopyTo(image);
        var header = image.AsSpan(Sector);
        "GAMENAME"u8.CopyTo(header);
        ((byte[])[2, 0, 0, 0, (byte)sectors, 0, 0, 0, 0, 0x80, 0, 0, 0, 0x80, 0, 0]).CopyTo(header[32..]);
        "N/A\0rcheevostest"u8.CopyTo(header[48..]);
        ((byte[])[0, 0, 0, 0, 0, 1, 1, 0]).CopyTo(header[112..]);
        "2020XXXX"u8.CopyTo(header[120..]);
        MadeUpRoms.Generic(sectors * Sector).CopyTo(image, 2 * Sector);
        return image;
    }

    /// <summary><c>generate_3do_bin</c>: its <c>LaunchMe</c> is listed in the last of <paramref name="directories"/> blocks.</summary>
    public static byte[] ThreeDo(int directories, int size)
    {
        var image = new byte[(directories + 1 + ((size + 2047) / 2048)) * Sector];
        ((byte[])[1, 0x5A, 0x5A, 0x5A, 0x5A, 0x5A, 1]).CopyTo(image, 0);
        "CD-ROM"u8.CopyTo(image.AsSpan(0x28));
        ((byte[])[0x2D, 0x79, 0x6E, 0x96, 0, 0, 8, 0, 0, 0, 5, 0, 0x31, 0x5A, 0xF2, 0xE6, 0, 0, 0, (byte)directories, 0, 0, 8, 0, 0, 0, 0, 6]).CopyTo(image, 0x48);
        for (var copy = 0; copy < 7; copy++)
        {
            image[0x67 + (copy * 4)] = 1;
        }

        for (var i = 0; i < directories; i++)
        {
            var last = i == directories - 1;
            var block = image.AsSpan((i + 1) * Sector, Sector);
            BinaryPrimitives.WriteInt32BigEndian(block, last ? -1 : i + 1);
            BinaryPrimitives.WriteInt32BigEndian(block[4..], i - 1);
            (block[0x0F], block[0x13]) = (0xA4, 0x14);
            OperaEntry(block[0x14..], 7, "folder", 0, 0);
            OperaEntry(block[(0x14 + 0x48)..], 2, last ? "LaunchMe" : "filename", last ? size : 0, last ? i + 2 : 2);
        }

        MadeUpRoms.Generic(size).CopyTo(image, (directories + 1) * Sector);
        return image;
    }

    /// <summary>Adds a file (folders separated by '\'), in the next free sector.</summary>
    public MadeUpDisc Add(string path, byte[] contents)
    {
        var parts = path.Split('\\');
        var folder = Root;
        for (var i = 1; i < parts.Length; i++)
        {
            var name = string.Join('\\', parts[..i]);
            if (!_folders.TryGetValue(name, out var sector))
            {
                _folders[name] = sector = _next++;
                Entry(folder, Record(parts[i - 1], sector, Sector, directory: true));
            }

            folder = sector;
        }

        Entry(folder, Record(parts[^1] + ";1", _next, contents.Length, directory: false));
        contents.CopyTo(_image, _next * Sector);
        _next += (contents.Length + 2047) / 2048;
        return this;
    }

    private static void OperaEntry(Span<byte> entry, byte type, string name, int size, int block)
    {
        (entry[3], entry[0x0E]) = (type, 8);
        BinaryPrimitives.WriteInt32BigEndian(entry[0x10..], size);
        BinaryPrimitives.WriteInt32BigEndian(entry[0x14..], (size + 2047) / 2048);
        Encoding.ASCII.GetBytes(name).CopyTo(entry[0x20..]);
        BinaryPrimitives.WriteInt32BigEndian(entry[0x44..], block);
    }

    private void Entry(int folder, byte[] record)
    {
        var at = folder * Sector;
        while (_image[at] != 0)
        {
            at += _image[at];
        }

        record.CopyTo(_image, at);
    }

    private byte[] Record(string name, int sector, int size, bool directory)
    {
        var record = new byte[(33 + name.Length + 1) / 2 * 2];
        (record[0], record[25], record[32]) = ((byte)record.Length, (byte)(directory ? 2 : 0), (byte)name.Length);
        BinaryPrimitives.WriteInt32LittleEndian(record.AsSpan(2), Start + sector);
        BinaryPrimitives.WriteInt32LittleEndian(record.AsSpan(10), size);
        Encoding.ASCII.GetBytes(name).CopyTo(record, 33);
        return record;
    }
}

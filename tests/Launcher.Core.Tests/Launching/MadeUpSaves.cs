using System.IO.Compression;
using System.Text;

namespace Launcher.Core.Tests.Launching;

/// <summary>Made-up ROMs, discs and saves in each core's own form, for the saves sigil translates (R12): no real game's bytes.</summary>
internal static class MadeUpSaves
{
    /// <summary>MBC3+TIMER+RAM+BATTERY, MBC2+BATTERY and MBC1+RAM+BATTERY, by the ROM header's cartridge type.</summary>
    public const byte Clock = 0x10;

    public const byte Mbc2 = 0x06;

    public const byte Plain = 0x03;

    private const int N64Pak1 = 0x800;
    private const int N64Sram = 0x20800;
    private const int N64Size = 0x48800;

    /// <summary>A Game Boy ROM's header alone, its checksum right, sold outside Japan.</summary>
    public static byte[] GameBoyRom(byte type, string title = "ODYSSEY")
    {
        var rom = new byte[0x8000];
        Encoding.ASCII.GetBytes(title).CopyTo(rom, 0x134);
        rom[0x147] = type;
        rom[0x14A] = 1;
        byte sum = 0;
        for (var i = 0x134; i <= 0x14C; i++)
        {
            sum = (byte)(sum - rom[i] - 1);
        }

        rom[0x14D] = sum;
        return rom;
    }

    /// <summary>A GBA ROM naming its save chip, and Nintendo's clock library with <paramref name="clock"/>.</summary>
    public static byte[] GbaRom(string chip, bool clock)
    {
        var rom = new byte[0x1000];
        rom[0xB2] = 0x96;
        byte sum = 0;
        for (var i = 0xA0; i <= 0xBC; i++)
        {
            sum -= rom[i];
        }

        rom[0xBD] = (byte)(sum - 0x19);
        Encoding.ASCII.GetBytes(chip).CopyTo(rom, 0x400);
        if (clock)
        {
            Encoding.ASCII.GetBytes("SIIRTC_V001").CopyTo(rom, 0x500);
        }

        return rom;
    }

    /// <summary>A Mega-CD disc's first sector, with its product code.</summary>
    public static byte[] SegaCdDisc(string product)
    {
        var disc = new byte[2048 * 16];
        Encoding.ASCII.GetBytes("SEGADISCSYSTEM  ").CopyTo(disc, 0);
        Encoding.ASCII.GetBytes(("GM " + product).PadRight(14)).CopyTo(disc, 0x180);
        return disc;
    }

    /// <summary>A Saturn disc's first sector, with its product code.</summary>
    public static byte[] SaturnDisc(string product)
    {
        var disc = new byte[2048 * 16];
        Encoding.ASCII.GetBytes("SEGA SEGASATURN ").CopyTo(disc, 0);
        Encoding.ASCII.GetBytes(product.PadRight(10) + "V1.000").CopyTo(disc, 0x20);
        return disc;
    }

    /// <summary>A Dreamcast disc's first sectors, with its product number.</summary>
    public static byte[] DreamcastDisc(string product)
    {
        var disc = new byte[2048 * 16];
        Encoding.ASCII.GetBytes("SEGA SEGAKATANA SEGA ENTERPRISES").CopyTo(disc, 0);
        Encoding.ASCII.GetBytes(product.PadRight(10)).CopyTo(disc, 0x40);
        return disc;
    }

    /// <summary>DeSmuME's <c>.dsv</c>: the save, and the footer DeSmuME knows it by.</summary>
    public static byte[] Dsv(byte[] save, uint type, uint addressSize)
    {
        using var bytes = new MemoryStream();
        bytes.Write(save);
        bytes.Write("|<--Snip above here to create a raw sav by excluding this DeSmuME savedata footer:"u8);
        foreach (var value in (uint[])[(uint)save.Length, (uint)save.Length, type, addressSize, (uint)save.Length, 0])
        {
            bytes.Write(BitConverter.GetBytes(value));
        }

        bytes.Write("|-DESMUME SAVE-|"u8);
        return bytes.ToArray();
    }

    public static byte[] Fill(int size, byte value)
    {
        var bytes = new byte[size];
        Array.Fill(bytes, value);
        return bytes;
    }

    /// <summary>The N64 cores' <c>.srm</c>: the first controller pak's notes, SRAM and EEPROM, each used or as the core leaves it.</summary>
    public static byte[] N64(byte? eeprom = null, byte? sram = null, byte? pak = null)
    {
        var srm = Fill(N64Size, 0xFF);
        Array.Clear(srm, N64Pak1, N64Sram - N64Pak1);
        for (var i = 0; i < 4; i++)
        {
            Pak(i == 0 ? pak : null).CopyTo(srm, N64Pak1 + (i * 0x8000));
        }

        if (eeprom is { } e)
        {
            Fill(0x200, e).CopyTo(srm, 0);
        }

        if (sram is { } s)
        {
            Sram(s, swapped: true).CopyTo(srm, N64Sram);
        }

        return srm;
    }

    /// <summary>32 KB of SRAM as the N64 reads it, or with each 32-bit word reversed, as its emulators keep it.</summary>
    public static byte[] Sram(byte value, bool swapped)
    {
        var sram = new byte[0x8000];
        for (var i = 0; i < sram.Length; i++)
        {
            sram[swapped ? i ^ 3 : i] = (byte)(value + (i & 7));
        }

        return sram;
    }

    /// <summary>A controller pak the N64 reads: its id block and its copies right, with one note when <paramref name="note"/> is given.</summary>
    public static byte[] Pak(byte? note)
    {
        var pak = new byte[0x8000];
        var id = new byte[32];
        id[25] = 1;
        id[26] = 1;
        int sum = 0, inverted = 0;
        for (var i = 0; i < 28; i += 2)
        {
            var word = (id[i] << 8) | id[i + 1];
            sum += word;
            inverted += ~word & 0xFFFF;
        }

        (id[28], id[29], id[30], id[31]) = ((byte)(sum >> 8), (byte)sum, (byte)(inverted >> 8), (byte)inverted);
        foreach (var at in (int[])[0x20, 0x60, 0x80, 0xC0])
        {
            id.CopyTo(pak, at);
        }

        // The index table and its copy: every page free, but the note's, then their checksum.
        foreach (var at in (int[])[0x100, 0x200])
        {
            var index = 0;
            for (var page = 5; page < 128; page++)
            {
                pak[at + (page * 2) + 1] = (byte)(page == 5 && note is not null ? 1 : 3);
                index += pak[at + (page * 2) + 1];
            }

            pak[at + 1] = (byte)index;
        }

        if (note is { } value)
        {
            "NODY"u8.CopyTo(pak.AsSpan(0x300));
            pak[0x307] = 5;
            pak[0x308] = 2;
            pak[0x310] = 0x1A;
            Fill(0x100, value).CopyTo(pak, 0x500);
        }

        return pak;
    }

    /// <summary>mGBA's and VBA-M's 48-byte clock: its registers, latched ones, and when it was read.</summary>
    public static byte[] VbaClock(byte hours, long stamp)
    {
        var clock = new byte[48];
        clock[8] = hours;
        clock[28] = hours;
        BitConverter.TryWriteBytes(clock.AsSpan(40), stamp);
        return clock;
    }

    /// <summary>A card of <c>Launching/Cards/</c>, which <c>tools/test-cards/make_cards.c</c> writes.</summary>
    public static byte[] Card(string name)
    {
        using var file = File.OpenRead(Path.Combine(AppContext.BaseDirectory, "Launching", "Cards", name + ".gz"));
        using var gzip = new GZipStream(file, CompressionMode.Decompress);
        using var bytes = new MemoryStream();
        gzip.CopyTo(bytes);
        return bytes.ToArray();
    }

    public static byte[] Zip(params (string Name, byte[] Bytes)[] files)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, content) in files)
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write(content);
            }
        }

        return bytes.ToArray();
    }

    public static Dictionary<string, byte[]> Unzip(byte[] bytes)
    {
        using var zip = new ZipArchive(new MemoryStream(bytes));
        return zip.Entries.ToDictionary(e => e.FullName, e =>
        {
            using var from = e.Open();
            using var to = new MemoryStream();
            from.CopyTo(to);
            return to.ToArray();
        });
    }
}

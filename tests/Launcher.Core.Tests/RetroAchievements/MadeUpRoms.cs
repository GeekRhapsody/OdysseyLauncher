namespace Launcher.Core.Tests.RetroAchievements;

/// <summary>
/// rcheevos' own made-up ROMs (its <c>test/rhash/data.c</c> and <c>test_hash_rom.c</c>, MIT, Copyright (c) 2018
/// RetroAchievements.org), whose hashes its tests give: the bytes come from its pseudo-random generator, by size.
/// </summary>
internal static class MadeUpRoms
{
    public static byte[] Generic(int size)
    {
        var rom = new byte[size];
        Fill(rom);
        return rom;
    }

    public static byte[] WithHeader(byte[] header, int headerSize, int size)
    {
        var rom = new byte[headerSize + size];
        header.CopyTo(rom, 0);
        Fill(rom.AsSpan(headerSize));
        return rom;
    }

    /// <summary><c>generate_nds_file(2, 1234567, 654321)</c>.</summary>
    public static byte[] Nds()
    {
        const uint Arm9Size = 1234567;
        const uint Arm7Size = 654321;
        const uint Arm9 = 65536;
        var rom = Generic(2 * 1024 * 1024);
        foreach (var (at, value) in (ReadOnlySpan<(int, uint)>)
            [(0x20, Arm9), (0x2C, Arm9Size), (0x30, Arm9 + Arm9Size), (0x3C, Arm7Size), (0x68, Arm9 + Arm9Size + Arm7Size)])
        {
            BitConverter.TryWriteBytes(rom.AsSpan(at), value);
        }

        return rom;
    }

    /// <summary><c>fill_image</c>.</summary>
    private static void Fill(Span<byte> image)
    {
        unchecked
        {
            long size = image.Length;
            var seed = (int)(size ^ (size >> 8) ^ ((size - 1) * 25387));
            var at = 0;
            while (size > 0)
            {
                var (count, value) = Run(seed, size);
                do
                {
                    image[at++] = value;
                    size--;
                }
                while (size > 0 && --count > 0);

                seed = ((seed * 0x41C64E6D) + 12345) & 0x7FFFFFFF;
            }
        }
    }

    private static (int Count, byte Value) Run(int seed, long size)
    {
        unchecked
        {
            var high = (byte)(seed >> 16);
            var few = ((seed >> 8) & 3) + 1;
            return (seed & 0xFF) switch
            {
                0 => ((int)Math.Max(1, ((seed >> 8) & 0x3F) & ~(size & 0x0F)), (byte)0),
                1 => (((seed >> 8) & 7) + 1, high),
                2 => (few, (byte)(high ^ 0xFF)),
                3 => (few, (byte)(high ^ 0xA5)),
                4 => (few, (byte)(high ^ 0xC3)),
                5 => (few, (byte)(high ^ 0x96)),
                6 or 7 => (few, (byte)(high ^ 0x78)),
                _ => (1, (byte)((seed >> 8) ^ (seed >> 16))),
            };
        }
    }
}

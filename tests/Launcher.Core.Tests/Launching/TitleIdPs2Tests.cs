using Launcher.Core.Launching;
using Launcher.Core.Launching.Discs;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A PS2 game's serial from its disc (R6), on the committed test discs (<c>Launching/Discs</c>, written by
/// tools/linux/make-test-discs.sh): one made-up disc whose <c>SYSTEM.CNF</c> boots <c>SLUS_209.46</c>, in every format
/// and CHD codec.
/// </summary>
public sealed class TitleIdPs2Tests : IDisposable
{
    private const string Serial = "SLUS-20946";

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    public static TheoryData<string> Images =>
    [
        "game.iso", "game.iso.gz", "game.cso", "game-v2.cso", "game.zso", "game.cue",
        "dvd-lzma.chd", "dvd-zlib.chd", "dvd-huff.chd", "dvd-zstd.chd", "dvd-default.chd",
        "cd-cdlz.chd", "cd-cdzl.chd", "cd-cdzs.chd",
    ];

    /// <summary>The images whose every hunk this reads: chdman's default codecs put FLAC on the boot file's random bytes.</summary>
    public static TheoryData<string> WholeImages => [.. Images.Select(row => (string)row.Data).Where(name => name != "dvd-default.chd")];

    private static string Disc(string name) => Path.Combine(AppContext.BaseDirectory, "Launching", "Discs", name);

    [Theory]
    [MemberData(nameof(Images))]
    public void Reads_the_serial_from_every_format(string name) => Assert.Equal(Serial, TitleId.ReadPs2(Disc(name)));

    [Theory]
    [MemberData(nameof(WholeImages))]
    public void Every_sector_is_the_ISO_s(string name)
    {
        var iso = File.ReadAllBytes(Disc("game.iso"));
        using var image = DiscImage.Open(Disc(name));
        Assert.NotNull(image);
        var sector = new byte[DiscImage.SectorSize];
        for (var lba = 0; lba < iso.Length / DiscImage.SectorSize; lba++)
        {
            Assert.True(image.ReadSector(lba, sector), $"sector {lba}");
            Assert.True(iso.AsSpan(lba * DiscImage.SectorSize, DiscImage.SectorSize).SequenceEqual(sector), $"sector {lba}");
        }

        Assert.False(image.ReadSector(iso.Length / DiscImage.SectorSize + 1, sector));
    }

    [Fact]
    public void A_FLAC_hunk_isn_t_read_but_the_file_system_s_are()
    {
        using var image = DiscImage.Open(Disc("dvd-default.chd"));
        Assert.NotNull(image);
        var sector = new byte[DiscImage.SectorSize];
        var failed = Enumerable.Range(0, 223).Where(lba =>
        {
            try
            {
                return !image.ReadSector(lba, sector);
            }
            catch (InvalidDataException e) when (e.Message.Contains("flac", StringComparison.Ordinal))
            {
                return true;
            }
        }).ToList();
        Assert.NotEmpty(failed);
        Assert.Equal(Serial, TitleId.ReadPs2(Disc("dvd-default.chd")));
    }

    [Fact]
    public void A_chd_that_needs_its_parent_has_no_serial() => Assert.Null(TitleId.ReadPs2(Disc("dvd-child.chd")));

    [Fact]
    public void A_chd_of_another_version_has_no_serial()
    {
        var bytes = File.ReadAllBytes(Disc("dvd-lzma.chd"));
        bytes[15] = 4;
        Assert.Null(TitleId.ReadPs2(Write("old.chd", bytes)));
    }

    [Fact]
    public void A_disc_without_a_SYSTEM_CNF_has_no_serial()
    {
        var bytes = File.ReadAllBytes(Disc("game.iso"));
        var at = bytes.AsSpan().IndexOf("SYSTEM.CNF"u8);
        "SYSTEM.CNX"u8.CopyTo(bytes.AsSpan(at));
        Assert.Null(TitleId.ReadPs2(Write("other.iso", bytes)));
    }

    [Fact]
    public void Files_that_aren_t_images_have_no_serial()
    {
        Assert.Null(TitleId.ReadPs2(_dir.File("junk.chd", "not a disc")));
        Assert.Null(TitleId.ReadPs2(_dir.File("junk.cso", "not a disc")));
        Assert.Null(TitleId.ReadPs2(_dir.File("junk.iso", "not a disc")));
        Assert.Null(TitleId.ReadPs2(_dir.File("junk.gz", "not a disc")));
        Assert.Null(TitleId.ReadPs2(_dir.File("junk.cue", "FILE \"missing.bin\" BINARY\n  TRACK 01 MODE2/2352\n")));
        Assert.Null(TitleId.ReadPs2(_dir.File("game.elf", "not a disc")));
        Assert.Null(TitleId.ReadPs2(_dir.Combine("missing.iso")));
    }

    [Fact]
    public void A_corrupt_chd_hunk_fails_its_CRC()
    {
        var bytes = File.ReadAllBytes(Disc("dvd-zlib.chd"));

        // The hunks are after the header and before the map, which zlib's CHD writes last: flipping the data's middle
        // breaks a hunk the file system needs or leaves the serial readable, but never gives a wrong one.
        for (var at = 200; at < bytes.Length / 2; at += 97)
        {
            var copy = (byte[])bytes.Clone();
            copy[at] ^= 0x5A;
            Assert.Contains(TitleId.ReadPs2(Write("flipped.chd", copy)), new[] { null, Serial });
        }
    }

    /// <summary>Every format's reader, given a cut or corrupted copy (seeded), gives a serial or none: never an exception.</summary>
    [Theory]
    [MemberData(nameof(Images))]
    public void A_damaged_image_never_throws(string name)
    {
        var bytes = File.ReadAllBytes(Disc(name));
        var random = new Random(name.Length * 7919);
        var copyName = "damaged" + Path.GetExtension(name);
        if (name.EndsWith(".cue", StringComparison.Ordinal))
        {
            // The cue sheet's track is what's damaged.
            bytes = File.ReadAllBytes(Disc("game.bin"));
            File.Copy(Disc("game.cue"), _dir.Combine("game.cue"), overwrite: true);
            copyName = "game.bin";
        }

        for (var round = 0; round < 40; round++)
        {
            var copy = round % 4 == 0 ? bytes[..random.Next(bytes.Length)] : (byte[])bytes.Clone();
            for (var flips = round % 4 == 0 ? 0 : random.Next(1, 8); flips > 0; flips--)
            {
                copy[random.Next(copy.Length)] = (byte)random.Next(256);
            }

            Write(copyName, copy);
            _ = TitleId.ReadPs2(copyName == "game.bin" ? _dir.Combine("game.cue") : _dir.Combine(copyName));
        }
    }

    [Theory]
    [InlineData(@"cdrom0:\SLUS_209.46;1", "SLUS-20946")]
    [InlineData(@"cdrom0:\SCES_123.45", "SCES-12345")]
    [InlineData("cdrom:SLPM_655.55;1", "SLPM-65555")]
    [InlineData(@"cdrom0:\slus_209.46;1", "SLUS-20946")]
    [InlineData(@"cdrom0:\SLUS-209.46;1", "SLUS-20946")]
    [InlineData(@"cdrom0:\GAME.ELF;1", null)]
    [InlineData("", null)]
    public void A_boot_path_is_PCSX2_s_serial(string boot, string? serial) => Assert.Equal(serial, TitleId.Ps2SerialOfBoot(boot));

    [Fact]
    public void SYSTEM_CNF_s_BOOT2_line_names_the_serial()
    {
        Assert.Equal(Serial, TitleId.Ps2SerialOfSystemCnf("BOOT2 = cdrom0:\\SLUS_209.46;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n"));
        Assert.Null(TitleId.Ps2SerialOfSystemCnf("BOOT = cdrom:\\SLUS_000.01;1\r\n"));
    }

    [Theory]
    [InlineData("SLUS-20946")]
    [InlineData("SLUS_209.46")]
    [InlineData("slus20946")]
    public void Serials_compare_by_letters_and_digits(string serial) => Assert.Equal("SLUS20946", TitleId.Ps2Key(serial));

    private string Write(string name, byte[] bytes)
    {
        var path = _dir.Combine(name);
        File.WriteAllBytes(path, bytes);
        return path;
    }
}

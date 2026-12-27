using System.Security.Cryptography;
using Launcher.Core.Launching.Discs;
using Launcher.Core.RetroAchievements;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.RetroAchievements;

/// <summary>
/// A5 "RetroAchievements": a disc's hash, checked with rcheevos' own discs and hashes (<see cref="MadeUpDisc"/>), and that a
/// CHD's is its disc's, with CHDs chdman made (tools/linux/make-test-tracks.sh, which works their hashes out on its own).
/// </summary>
public sealed class RaDiscHasherTests : IDisposable
{
    private const string PsxHash = "db433fb038cde4fb15c144e8c7dea6e3";
    private const string PceHash = "6565819195a49323e080e7539b54f251";
    private const string DreamcastHash = "2a550500caee9f06e5d061fe10a46f6e";
    private const string ThreeDoHash = "9b2266b8f5abed9c12cce780750e88d6";

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Write(string name, byte[] bytes)
    {
        var path = _dir.Combine(name);
        File.WriteAllBytes(path, bytes);
        return path;
    }

    private string? Hash(string system, string path) => RaHasher.Hash(RaSystems.Find(system)!, path, [], _dir.Combine("temp"), TestContext.Current.CancellationToken);

    private string? HashOf(string system, byte[] image) => Hash(system, Write("game.iso", image));

    private static string Disc(string name) => Path.Combine(AppContext.BaseDirectory, "Launching", "Discs", name);

    // ---- rcheevos' hashes ----------------------------------------------------------------------------

    [Theory]
    [InlineData("SLUS_007.45", PsxHash)]
    [InlineData("\\SLUS_007.45", PsxHash)]
    [InlineData("bin\\SCES_012.37", "674018e23a4052113665dfb264e9c2fc")]
    public void A_PlayStation_disc_is_its_program_s_name_and_bytes(string program, string expected) =>
        Assert.Equal(expected, HashOf("psx", MadeUpDisc.Psx(program, 0x07D800)));

    [Fact]
    public void A_PlayStation_disc_with_no_SYSTEM_CNF_starts_PSX_EXE() =>
        Assert.Equal("e494c79a7315be0dc3e8571c45df162c", HashOf("psx", new MadeUpDisc(56).Add("PSX.EXE", MadeUpDisc.PsxProgram(0x12000)).Image));

    [Fact]
    public void A_PS2_disc_is_its_program_s_name_and_bytes_and_a_PlayStation_one_isn_t_a_PS2_s()
    {
        Assert.Equal("01a517e4ad72c6c2654d1b839be7579d", HashOf("ps2", MadeUpDisc.Ps2("SLUS_200.64", 0x07D800)));
        Assert.Null(HashOf("ps2", MadeUpDisc.Psx("SLUS_007.45", 0x07D800)));
    }

    [Fact]
    public void A_PSP_disc_is_its_PARAM_SFO_and_EBOOT_and_a_PBP_the_whole_file()
    {
        var disc = new MadeUpDisc(160).Add("PSP_GAME\\PARAM.SFO", MadeUpRoms.Generic(690)).Add("PSP_GAME\\SYSDIR\\EBOOT.BIN", MadeUpRoms.Generic(273470));

        Assert.Equal("27ec2f9b7238b2ef29af31ddd254f201", HashOf("psp", disc.Image));
        Assert.Equal("fcde8760893b09e508e5f4fe642eb132", Hash("psp", Write("game.pbp", MadeUpRoms.Generic(3532124))));
        Assert.Null(HashOf("psp", new MadeUpDisc(160).Add("UMD_VIDEO\\PARAM.SFO", MadeUpRoms.Generic(690)).Image));
    }

    [Theory]
    [InlineData("megacd", "SEGADISCSYSTEM  ", "574498e1453cb8934df60c4ab906e783")]
    [InlineData("segacd", "SEGADISCSYSTEM  ", "574498e1453cb8934df60c4ab906e783")]
    [InlineData("saturn", "SEGA SEGASATURN ", "4cd9c8e41cd8d137be15bbe6a93ae1d8")]
    public void A_Sega_disc_is_its_headers(string system, string marker, string expected)
    {
        var image = new byte[2048];
        MadeUpRoms.Generic(512).CopyTo(image, 0);
        Assert.Null(HashOf(system, image));

        System.Text.Encoding.ASCII.GetBytes(marker).CopyTo(image, 0);
        Assert.Equal(expected, HashOf(system, image));
    }

    [Fact]
    public void A_3DO_disc_is_its_volume_header_and_LaunchMe()
    {
        Assert.Equal(ThreeDoHash, HashOf("3do", MadeUpDisc.ThreeDo(1, 123456)));
        Assert.Equal("257d1d19365a864266b236214dbea29c", HashOf("3do", MadeUpDisc.ThreeDo(1, 9347)));
        Assert.Equal("8979e876ae502e0f79218f7ff7bd8c2a", HashOf("3do", MadeUpDisc.ThreeDo(3, 6543)));
        Assert.Null(HashOf("3do", new byte[4096]));
    }

    [Fact]
    public void A_Neo_Geo_CD_is_the_programs_it_loads()
    {
        var one = new MadeUpDisc(160).Add("IPL.TXT", "FIXA.FIX,0,0\r\nPROG.PRG,0,0\r\nSOUND.PCM,0,0\r\n\x1a"u8.ToArray()).Add("PROG.PRG", MadeUpRoms.Generic(273470));

        Assert.Equal("96f35b20c6cf902286da45e81a50b2a3", HashOf("neogeocd", one.Image));
        Assert.Null(HashOf("neogeocd", new MadeUpDisc(20).Image));
    }

    [Fact]
    public void A_PC_Engine_CD_is_its_title_and_program_and_some_PC_FX_ones_are_too()
    {
        Assert.Equal(PceHash, HashOf("pcenginecd", MadeUpDisc.PcEngine(72)));
        Assert.Equal(PceHash, HashOf("pcfx", MadeUpDisc.PcEngine(72)));
        Assert.Equal("0a03af66559b8529c50c4e7788379598", HashOf("pcfx", MadeUpDisc.PcFx(72)));
        Assert.Null(HashOf("pcenginecd", new byte[8192]));
    }

    [Fact]
    public void A_Dreamcast_GDI_is_its_header_and_program_wherever_the_program_s_track_is()
    {
        Write("track03.bin", MadeUpDisc.Dreamcast(45000, 1458208));
        Assert.Equal(DreamcastHash, Hash("dreamcast", Write("game.gdi", "3\n1 0 4 2352 track01.bin 0\n2 600 0 2352 track02.raw 0\n3 45000 4 2048 track03.bin 0\n"u8.ToArray())));

        // The directory names a sector of the last track.
        Write("track03.bin", MadeUpDisc.Dreamcast(548106, 1830912));
        File.Copy(_dir.Combine("track03.bin"), _dir.Combine("track 26.bin"));
        Assert.Equal("771e56aff169230ede4505013a4bcf9f",
            Hash("dreamcast", Write("last.gdi", "26\n3 45000 4 2048 track03.bin 0\n25 548000 0 2352 a.raw 0\n26 548106 4 2048 \"track 26.bin\" 0\n"u8.ToArray())));
        Assert.Null(Hash("dreamcast", Write("empty.gdi", "3\n"u8.ToArray())));
    }

    [Fact]
    public void A_playlist_is_its_first_disc()
    {
        Write("one.iso", MadeUpDisc.Psx("SLUS_007.45", 0x07D800));

        Assert.Equal(PsxHash, Hash("psx", Write("game.m3u", "one.iso\ntwo.iso\n"u8.ToArray())));
    }

    [Theory]
    [InlineData("BOOT = cdrom:\\SLUS_007.45;1\r\n", "SLUS_007.45")]
    [InlineData("TCB = 4\nBOOT=cdrom:SLUS_007.45 arg\n", "SLUS_007.45")]
    [InlineData("BOOT2 = cdrom0:\\A;1\nBOOT = cdrom:\\B;1\n", "B")]
    [InlineData("\0BOOT = cdrom:\\B;1\n", null)]
    [InlineData("NOTHING = 1\n", null)]
    public void The_program_is_the_one_its_line_names(string cnf, string? expected) => Assert.Equal(expected, RaDiscHasher.BootFile(cnf, "BOOT", "cdrom:"));

    // ---- CHDs and tracks -----------------------------------------------------------------------------

    public static TheoryData<string> Images =>
        ["game.iso", "game.cue", "game.cso", "dvd-lzma.chd", "dvd-default.chd", "dvd-zstd.chd", "cd-cdlz.chd", "cd-cdzl.chd", "cd-cdzs.chd", "cd-mode1.chd"];

    [Theory]
    [MemberData(nameof(Images))]
    public void One_disc_has_one_hash_whatever_it_s_stored_as(string name)
    {
        var hash = Hash("ps2", Disc(name));

        Assert.NotNull(hash);
        Assert.Equal(Hash("ps2", Disc("game.iso")), hash);
    }

    [Theory]
    [InlineData("wave-dvd-flac.chd")]
    [InlineData("wave-cd-cdfl.chd")]
    public void FLAC_hunks_are_read_exactly(string name)
    {
        using var image = DiscImage.Open(Disc(name));
        var bytes = new byte[48 * DiscImage.SectorSize];
        for (var lba = 0; lba < 48; lba++)
        {
            Assert.True(image!.ReadSector(lba, bytes.AsSpan(lba * DiscImage.SectorSize)));
        }

        Assert.Equal("a2a13aa269ecaa91725e6ee035bbb4dd", Convert.ToHexStringLower(MD5.HashData(bytes)));
    }

    [Theory]
    [InlineData("wave-dvd-flac.chd")]
    [InlineData("wave-cd-cdfl.chd")]
    public void A_damaged_FLAC_hunk_is_an_InvalidDataException(string name)
    {
        var bytes = File.ReadAllBytes(Disc(name));
        for (var at = 200; at < bytes.Length; at += bytes.Length / 60)
        {
            var broken = bytes.ToArray();
            broken[at] ^= 0x5A;
            ReadAll(Write("broken.chd", broken));
        }
    }

    /// <summary>Every sector it can: only an <see cref="InvalidDataException"/> may stop it.</summary>
    private static void ReadAll(string path)
    {
        var sector = new byte[DiscImage.SectorSize];
        try
        {
            using var image = DiscImage.Open(path);
            for (var lba = 0; image is not null && lba < 48; lba++)
            {
                image.ReadSector(lba, sector);
            }
        }
        catch (InvalidDataException)
        {
        }
    }

    [Fact]
    public void A_CHD_s_data_is_found_after_its_audio_and_its_pregap()
    {
        Assert.Equal("6d78556043049dffb42b4733a42f1f86", Hash("pcenginecd", Disc("pce.chd")));
        Assert.Null(DiscImage.Open(Disc("pce.chd")));
    }

    [Fact]
    public void A_GD_ROM_s_CHD_is_read_at_the_disc_s_own_sectors() => Assert.Equal("31fdaa9d4b9e961ccff8cb6177cfde6a", Hash("dreamcast", Disc("gd.chd")));

    [Fact]
    public void A_cue_sheet_s_data_track_is_found_in_its_own_file_or_after_the_audio_in_one()
    {
        var data = MadeUpDisc.PcEngine(72);
        var audio = new byte[2352 * 30];
        Write("two.bin", data);
        Write("one.bin", audio);
        var separate = Write("a.cue", "FILE \"one.bin\" BINARY\n  TRACK 01 AUDIO\n    INDEX 01 00:00:00\nFILE \"two.bin\" BINARY\n  TRACK 02 MODE1/2048\n    INDEX 01 00:00:00\n"u8.ToArray());
        Assert.Equal(PceHash, Hash("pcenginecd", separate));

        // One file: 30 frames of audio, 2 of pregap, then the data, each with its own sector size.
        Write("all.bin", [.. audio, .. new byte[2048 * 2], .. data]);
        var together = Write("b.cue", "FILE \"all.bin\" BINARY\n  TRACK 01 AUDIO\n    INDEX 01 00:00:00\n  TRACK 02 MODE1/2048\n    INDEX 00 00:00:30\n    INDEX 01 00:00:32\n"u8.ToArray());
        Assert.Equal(PceHash, Hash("pcenginecd", together));
        Assert.Equal(PceHash, Hash("pcfx", together));

        // A PlayStation's is its first track alone.
        Assert.Null(Hash("psx", together));
    }
}

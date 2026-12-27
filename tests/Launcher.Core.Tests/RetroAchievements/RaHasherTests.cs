using System.IO.Compression;
using Launcher.Core.Config;
using Launcher.Core.RetroAchievements;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.RetroAchievements;

/// <summary>A5 "RetroAchievements": a ROM's hash, checked with rcheevos' own ROMs and hashes (<see cref="MadeUpRoms"/>).</summary>
public sealed class RaHasherTests : IDisposable
{
    private const string Rom32K = "6a2305a2b6675a97ff792709be1ca857";
    private const string Rom512K = "68f0f13b598e0b66461bc578375c3888";
    private const string N64 = "06096d7ce21cb6bcde38391534c4eb91";
    private const string Nds = "56b30c276cba4affa886bd38e8e34d7e";

    /// <summary>rcheevos' <c>test_rom_z64</c>.</summary>
    private const string Z64 =
        "80371240 0000000F 80246000 00001444 635A2BFF 8B022326 00000000 00000000 53555045 52204D41 52494F20 36342020 20202020 00000000 0000004E 534D4500";

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Write(string name, byte[] bytes)
    {
        var path = _dir.Combine(name);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
        return path;
    }

    private string? Hash(string system, string path, params string[] extensions) =>
        RaHasher.Hash(RaSystems.Find(system)!, path, extensions, _dir.Combine("temp"), Ct);

    private static string Archive(string name) => Path.Combine(AppContext.BaseDirectory, "RetroAchievements", "Archives", name);

    [Fact]
    public void Every_system_is_a_built_in_one()
    {
        var known = new ConfigLoader().Load(new ConfigSources { HomeDir = _dir.Path, ConfigDir = _dir.Combine("config") }).Config;

        Assert.All(RaSystems.Ids, id => Assert.NotNull(known.FindSystem(id)));
    }

    [Theory]
    [InlineData("atari2600", "test.bin", 2048, "02c3f2fa186388ba8eede9147fb431c4")]
    [InlineData("atarijaguar", "test.jag", 0x400000, "a247ec8a8c42e18fcb80702dfadac14b")]
    [InlineData("gb", "test.gb", 131072, "a0f425b23200568132ba76b2405e3933")]
    [InlineData("gbc", "test.gbc", 2097152, "cf86acf519625a25a17b1246975e90ae")]
    [InlineData("megadrive", "test.md", 1048576, "da9461b3b0f74becc3ccf6c2a094c516")]
    [InlineData("sega32x", "test.bin", 3145728, "07d733f252896ec41b4fd521fe610e2c")]
    [InlineData("oric", "test.tap", 18119, "953a2baa3232c63286aeae36b2172cef")]
    [InlineData("apple2", "test.dsk", 143360, "88be638f4d78b4072109e55f13e8a0ac")]
    [InlineData("atari7800", "test.a78", 16384, "455f07d8500f3fabc54906737866167f")]
    [InlineData("nes", "test.nes", 32768, Rom32K)]
    [InlineData("nes", "test.nes", 262144, "545d527301b8ae148153988d6c4fcb84")]
    [InlineData("fds", "test.fds", 131000, "fd770d4d34c00760fabda6ad294a8f0b")]
    [InlineData("scv", "test.bin", 32768, Rom32K)]
    [InlineData("pcengine", "test.pce", 524288, Rom512K)]
    [InlineData("pcengine", "test.pce", 524288 + 512, "258c93ebaca1c3f488ab48218e5e8d38")]
    [InlineData("pcengine", "test.pce", 491520 + 512, "ebb565a7f964ccdfaecdce0d6ed540af")]
    [InlineData("snes", "test.smc", 524288, Rom512K)]
    [InlineData("snes", "test.smc", 524288 + 512, "258c93ebaca1c3f488ab48218e5e8d38")]
    public void A_cartridge_hashes_as_rcheevos_does(string system, string name, int size, string expected) =>
        Assert.Equal(expected, Hash(system, Write(name, MadeUpRoms.Generic(size))));

    [Fact]
    public void A_dump_s_header_isn_t_hashed()
    {
        Assert.Equal(Rom32K, Hash("nes", Write("a.nes", MadeUpRoms.WithHeader([.. "NES\x1a"u8, 2], 16, 32768))));
        Assert.Equal("fd770d4d34c00760fabda6ad294a8f0b", Hash("fds", Write("a.fds", MadeUpRoms.WithHeader([.. "FDS\x1a"u8, 2], 16, 131000))));
        Assert.Equal("455f07d8500f3fabc54906737866167f", Hash("atari7800", Write("a.a78", MadeUpRoms.WithHeader([3, .. "ATARI7800"u8], 128, 16384))));
        Assert.Equal(Rom512K, Hash("atarilynx", Write("a.lnx", MadeUpRoms.WithHeader([.. "LYNX\0"u8], 64, 524288))));

        var scv = MadeUpRoms.Generic(32768 + 32);
        "EmuSCV....CART.................."u8.CopyTo(scv);
        Assert.Equal("4309c9844b44f9ff8256dfc04687b8fd", Hash("scv", Write("a.cart", scv)));
    }

    [Theory]
    [InlineData(1)]
    [InlineData(2)]
    [InlineData(4)]
    public void An_N64_ROM_hashes_the_same_in_any_byte_order(int unit)
    {
        var rom = Convert.FromHexString(Z64.Replace(" ", string.Empty, StringComparison.Ordinal));
        for (var i = 0; i < rom.Length; i += unit)
        {
            rom.AsSpan(i, unit).Reverse();
        }

        // The name doesn't say the order: its first byte does.
        Assert.Equal(N64, Hash("n64", Write("game.z64", rom)));
    }

    [Fact]
    public void A_file_that_isn_t_the_system_s_isn_t_hashed()
    {
        Assert.Null(Hash("n64", Write("a.z64", [1, 2, 3, 4])));
        Assert.Null(Hash("n64", Write("empty.z64", [])));
        Assert.Null(Hash("nds", Write("a.nds", new byte[100])));
        Assert.Null(Hash("nds", Write("b.nds", Enumerable.Repeat((byte)0xFF, 1024).ToArray())));
        Assert.Null(Hash("neogeo", Write("a.neo", new byte[5000])));
        Assert.Null(Hash("megadrive", Write("a.lnk", [1])));
        Assert.Null(Hash("psx", Write("a.chd", [1])));
        Assert.Null(Hash("gc", Write("a.rvz", [1])));
    }

    [Fact]
    public void A_DS_ROM_hashes_its_header_programs_and_icon()
    {
        var rom = MadeUpRoms.Nds();
        Assert.Equal(Nds, Hash("nds", Write("game.nds", rom)));

        var superCard = new byte[512 + rom.Length];
        ((byte[])[0x2E, 0, 0, 0xEA]).CopyTo(superCard, 0);
        ((byte[])[0x44, 0x46, 0x96, 0]).CopyTo(superCard, 0xB0);
        rom.CopyTo(superCard, 512);
        Assert.Equal(Nds, Hash("nds", Write("supercard.nds", superCard)));
    }

    [Theory]
    [InlineData("\n", "\n")]
    [InlineData("\r\n", "\r\n")]
    [InlineData("\n", "")]
    public void An_Arduboy_hex_file_hashes_the_same_whatever_its_line_endings(string newline, string last)
    {
        string[] lines = [":100000000C94690D0C94910D0C94910D0C94910D20", ":100010000C94910D0C94910D0C94910D0C94910DE8", ":100020000C94910D0C94910D0C94C32A0C94352BC7", ":00000001FF"];

        Assert.Equal("67b64633285a7f965064ba29dab45148", Hash("arduboy", Write("game.hex", System.Text.Encoding.ASCII.GetBytes(string.Join(newline, lines) + last))));
    }

    [Theory]
    [InlineData("game.zip", "c8d46d341bea4fd5bff866a65ff8aea9")]
    [InlineData("C:\\roms\\game.zip", "c8d46d341bea4fd5bff866a65ff8aea9")]
    [InlineData("/home/user/roms/game.7z", "c8d46d341bea4fd5bff866a65ff8aea9")]
    [InlineData("/home/user/roms/game", "c8d46d341bea4fd5bff866a65ff8aea9")]
    [InlineData("/home/user/snes/game.zip", "c8d46d341bea4fd5bff866a65ff8aea9")]
    [InlineData("C:\\roms\\NES\\game.zip", "9b7aad36b365712fc93728088de4c209")]
    [InlineData("/home/user/colecovision/game.zip", "47279207b94dbf2a45cb13efa56d685e")]
    [InlineData("/home/user/megadriv/game.zip", "f99d0aaf12ba3eb6ced9878c76692c63")]
    [InlineData("/home/user/ngp/game.zip", "d4133b74c4e57274ca514e27a370dcb6")]
    public void An_arcade_game_is_its_set_s_name_without_reading_the_file(string path, string expected) =>
        Assert.Equal(expected, Hash("arcade", path));

    [Fact]
    public void A_neo_cartridge_hashes_without_its_header() =>
        Assert.Equal("a0f425b23200568132ba76b2405e3933", Hash("neogeo", Write("game.neo", MadeUpRoms.WithHeader([.. "NEO\x01"u8], 4096, 131072))));

    [Fact]
    public void A_playlist_is_its_first_disk()
    {
        Write("disks/one.dsk", MadeUpRoms.Generic(143360));
        var playlist = Write("game.m3u", "#EXTM3U\r\n\r\ndisks\\one.dsk\r\ndisks\\two.dsk\r\n"u8.ToArray());

        Assert.Equal("88be638f4d78b4072109e55f13e8a0ac", Hash("apple2", playlist));
        Assert.Null(Hash("nes", playlist));
        Assert.Null(Hash("apple2", Write("none.m3u", "#EXTM3U\n"u8.ToArray())));
    }

    [Fact]
    public void Only_the_first_64_MB_are_hashed()
    {
        var rom = new byte[RaHasher.MaxBytes + 1000];
        rom[0] = 1;
        var whole = Hash("gba", Write("a.gba", rom[..RaHasher.MaxBytes]));
        rom[^1] = 9;

        Assert.Equal(whole, Hash("gba", Write("b.gba", rom)));
    }

    [Fact]
    public void A_zip_s_ROM_is_the_file_with_the_system_s_extension()
    {
        var path = _dir.Combine("game.zip");
        using (var zip = ZipFile.Open(path, ZipArchiveMode.Create))
        {
            foreach (var (name, bytes) in (ReadOnlySpan<(string, byte[])>)[("readme.txt", [1, 2]), ("game.NES", MadeUpRoms.WithHeader([.. "NES\x1a"u8], 16, 32768))])
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write(bytes);
            }
        }

        Assert.Equal(Rom32K, Hash("nes", path, ".nes", ".zip"));

        // Two files, neither the system's: there's no telling which is the ROM.
        Assert.Null(Hash("nes", path, ".sfc"));
    }

    [Fact]
    public void A_DS_ROM_is_taken_out_of_its_archive_whole_and_not_left_behind()
    {
        var path = _dir.Combine("ds.zip");
        using (var zip = ZipFile.Open(path, ZipArchiveMode.Create))
        {
            using var entry = zip.CreateEntry("game.nds").Open();
            entry.Write(MadeUpRoms.Nds());
        }

        Assert.Equal(Nds, Hash("nds", path, ".nds", ".zip"));
        Assert.Empty(Directory.GetFiles(_dir.Combine("temp")));
    }

    [Fact]
    public void A_7z_s_ROM_is_hashed_as_the_ROM()
    {
        // readme.txt, then MadeUpRoms.Generic(32768), in one LZMA2 stream (Windows' tar.exe --format=7zip).
        Assert.Equal(Rom32K, Hash("nes", Archive("solid.7z"), ".nes", ".7z"));
    }

    [Fact]
    public void A_corrupt_archive_is_an_InvalidDataException()
    {
        var bytes = File.ReadAllBytes(Archive("solid.7z"));
        for (var i = 40; i < bytes.Length - 1; i += Math.Max(1, bytes.Length / 40))
        {
            var broken = bytes.ToArray();
            broken[i] ^= 0xFF;
            HashQuietly(Write("broken.7z", broken));
            HashQuietly(Write("short.7z", bytes[..i]));
        }

        Assert.Throws<InvalidDataException>(() => Hash("nes", Write("not.7z", "hello"u8.ToArray()), ".nes"));
        Assert.Throws<InvalidDataException>(() => Hash("nes", Write("not.zip", "PK"u8.ToArray()), ".nes"));
    }

    /// <summary>A damaged archive may still give bytes; if not, only an <see cref="IOException"/> or <see cref="InvalidDataException"/>.</summary>
    private void HashQuietly(string path)
    {
        try
        {
            Hash("nes", path, ".nes");
        }
        catch (Exception e) when (e is InvalidDataException or IOException)
        {
        }
    }
}

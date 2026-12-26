using Launcher.Core.Launching.Saves;
using Launcher.Core.Platform;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// The saves RomM's sigil translates (R12), against the real library: each core's files as they go to RomM, and every form
/// that arrives, Batocera's older one among them, back in the core's. Nothing here is changed by one that can't be used.
/// </summary>
public sealed class SigilSavesTests : IDisposable
{
    private const string Cart = "4Mbit_cart.brm";

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    [Fact]
    public void The_library_is_the_version_pinned()
    {
        Assert.Null(SigilSaves.Problem());
        Assert.Equal("2.2.0", SigilNativeMethods.Version());
    }

    [Theory]
    [InlineData("snes", "snes9x")]
    [InlineData("saturn", "other")]
    [InlineData("nds", "noods")]
    [InlineData("nds", "skyemu")]
    [InlineData("megacd", "picodrive")]
    [InlineData("n64dd", "mupen64plus_next")]
    [InlineData("n64", "other")]
    [InlineData("gb", null)]
    public void Another_system_s_or_core_s_saves_aren_t_translated(string system, string? core) => Assert.Null(SigilSaves.Game(system, core, "Game.bin"));

    [Theory]
    [InlineData(MadeUpSaves.Plain, 0x2000)]
    [InlineData(MadeUpSaves.Clock, 0x8000)]
    public void A_Game_Boy_save_with_no_clock_file_travels_as_the_file_it_is(byte type, int size)
    {
        var (folder, save) = Game("gb", "gambatte", MadeUpSaves.GameBoyRom(type));
        var ram = MadeUpSaves.Fill(size, 7);
        Put(folder, "Game.srm", ram);

        var unit = SigilSaves.Read(folder, save)!;

        Assert.Equal(("Game.srm", SaveFiles.Md5(ram), SaveFiles.Md5(ram)), (unit.Name, unit.ContentHash, unit.Identity));
        Assert.Equal(ram, unit.Bytes);
    }

    [Fact]
    public void A_Game_Boy_clock_travels_with_its_save_and_reaches_a_core_that_keeps_it_another_way()
    {
        var rom = MadeUpSaves.GameBoyRom(MadeUpSaves.Clock);
        var (mgba, from) = Game("gbc", "mgba", rom);
        var (gambatte, to) = Game("gbc", "gambatte", rom);
        var ram = MadeUpSaves.Fill(0x8000, 7);
        Put(mgba, "Game.srm", ram);
        Put(mgba, "Game.rtc", MadeUpSaves.VbaClock(3, 1_790_000_000));

        var unit = SigilSaves.Read(mgba, from)!;
        SigilSaves.Restore(gambatte, to, unit.Bytes, unit.Name);
        var back = SigilSaves.Read(gambatte, to)!;

        Assert.Equal("Game.zip", unit.Name);
        Assert.Equal(["clock.rtc", "save.sram"], MadeUpSaves.Unzip(unit.Bytes).Keys.Order(StringComparer.Ordinal));
        Assert.Equal(ram, Read(gambatte, "Game.srm"));

        // Gambatte keeps when the clock was at nothing: three hours before it was read.
        Assert.Equal(1_790_000_000 - (3 * 3600), BitConverter.ToInt64(Read(gambatte, "Game.rtc")));
        Assert.Equal(unit.Identity, back.Identity);
    }

    [Fact]
    public void A_clock_that_only_ticked_is_the_same_save()
    {
        var (folder, save) = Game("gbc", "mgba", MadeUpSaves.GameBoyRom(MadeUpSaves.Clock));
        Put(folder, "Game.srm", MadeUpSaves.Fill(0x8000, 7));
        Put(folder, "Game.rtc", MadeUpSaves.VbaClock(3, 1_790_000_000));
        var before = SigilSaves.Read(folder, save)!;

        Put(folder, "Game.rtc", MadeUpSaves.VbaClock(5, 1_790_009_000));
        var after = SigilSaves.Read(folder, save)!;

        Assert.Equal(before.Identity, after.Identity);
        Assert.NotEqual(before.ContentHash, after.ContentHash);
    }

    [Fact]
    public void A_clock_reaches_a_game_whose_ROM_sigil_can_t_open()
    {
        var (folder, save) = Game("gbc", "mgba", [1, 2, 3], "Game.7z");
        var unit = MadeUpSaves.Zip(("save.sram", MadeUpSaves.Fill(0x8000, 7)), ("clock.rtc", MadeUpSaves.VbaClock(3, 1_790_000_000)));

        SigilSaves.Restore(folder, save, unit, "Game.zip");

        Assert.Equal(48, Read(folder, "Game.rtc").Length);
        Assert.Equal("Game.zip", SigilSaves.Read(folder, save)!.Name);
    }

    [Fact]
    public void Working_space_in_a_Pokemon_save_isn_t_a_change_but_a_real_save_is()
    {
        var (folder, save) = Game("gb", "gambatte", MadeUpSaves.GameBoyRom(MadeUpSaves.Plain, "POKEMON RED"));
        var ram = new byte[0x8000];
        ram[0x3523] = 0xFF;
        Put(folder, "Game.srm", ram);
        var before = SigilSaves.Read(folder, save)!.Identity;

        ram[0x100] = 9;
        Put(folder, "Game.srm", ram);
        var sprite = SigilSaves.Read(folder, save)!.Identity;
        (ram[0x2600], ram[0x3523]) = (1, 0xFE);
        Put(folder, "Game.srm", ram);

        Assert.Equal(before, sprite);
        Assert.NotEqual(before, SigilSaves.Read(folder, save)!.Identity);
    }

    [Fact]
    public void An_MBC2_save_is_packed_as_mGBA_keeps_it()
    {
        var rom = MadeUpSaves.GameBoyRom(MadeUpSaves.Mbc2);
        var (gambatte, from) = Game("gb", "gambatte", rom);
        var (mgba, to) = Game("gb", "mgba", rom);
        var ram = MadeUpSaves.Fill(0x2000, 0xFF);
        MadeUpSaves.Fill(0x200, 0xF5).CopyTo(ram, 0);
        Put(gambatte, "Game.srm", ram);

        var unit = SigilSaves.Read(gambatte, from)!;
        SigilSaves.Restore(mgba, to, unit.Bytes, unit.Name);

        Assert.Equal(0x200, unit.Bytes.Length);
        Assert.Equal(MadeUpSaves.Fill(0x100, 0x55), Read(mgba, "Game.srm"));
    }

    [Fact]
    public void An_N64_save_goes_up_as_its_file_which_every_sigil_reads()
    {
        var (folder, save) = Game("n64", "mupen64plus_next");
        var srm = MadeUpSaves.N64(eeprom: 5, sram: 6);
        Put(folder, "Game.srm", srm);

        var unit = SigilSaves.Read(folder, save)!;

        Assert.Equal(("Game.srm", SaveFiles.Md5(srm)), (unit.Name, unit.ContentHash));
        Assert.Equal(srm, unit.Bytes);
        Assert.NotEqual(unit.ContentHash, unit.Identity);
    }

    [Fact]
    public void An_N64_game_that_never_saved_has_no_save()
    {
        var (folder, save) = Game("n64", "mupen64plus_next");
        Put(folder, "Game.srm", MadeUpSaves.N64());

        Assert.Null(SigilSaves.Read(folder, save));
    }

    [Theory]
    [InlineData("sram")]
    [InlineData("Game.sra")]
    [InlineData("Game.srm")]
    [InlineData("Game.zip")]
    public void Every_form_of_an_N64_save_lands_in_the_core_s_file(string name)
    {
        var (folder, save) = Game("n64", "mupen64plus_next");
        var unit = name switch
        {
            "sram" => MadeUpSaves.Sram(6, swapped: false),
            "Game.sra" => MadeUpSaves.Sram(6, swapped: true),
            "Game.srm" => MadeUpSaves.N64(sram: 6),
            _ => MadeUpSaves.Zip(("sram", MadeUpSaves.Sram(6, swapped: false))), // Batocera's sigil zips even one.
        };

        SigilSaves.Restore(folder, save, unit, name.Replace(".", " [2026-12-26_10-00-00-000].", StringComparison.Ordinal));

        var srm = Read(folder, "Game.srm");
        Assert.Equal(0x48800, srm.Length);
        Assert.Equal(MadeUpSaves.Sram(6, swapped: true), srm[0x20800..0x28800]);
    }

    [Fact]
    public void A_lone_N64_pak_goes_where_its_name_says_beside_what_the_game_has()
    {
        var (folder, save) = Game("n64", "mupen64plus_next");
        Put(folder, "Game.srm", MadeUpSaves.N64(sram: 6));

        SigilSaves.Restore(folder, save, MadeUpSaves.Pak(4), "pak2");

        var srm = Read(folder, "Game.srm");
        Assert.Equal(MadeUpSaves.Pak(4), srm[0x8800..0x10800]);
        Assert.Equal(MadeUpSaves.Sram(6, swapped: true), srm[0x20800..0x28800]);
    }

    [Fact]
    public void A_GBA_save_arrives_with_a_clock_and_goes_up_as_its_file()
    {
        var (folder, save) = Game("gba", "mgba", MadeUpSaves.GbaRom("FLASH1M_V103", clock: true));
        var chip = MadeUpSaves.Fill(0x20000, 8);

        SigilSaves.Restore(folder, save, MadeUpSaves.Zip(("save.sram", chip), ("clock.rtc", MadeUpSaves.Fill(16, 1))), "Game.zip");
        var unit = SigilSaves.Read(folder, save)!;

        Assert.Equal(chip, Read(folder, "Game.srm"));
        Assert.Equal(["Game.srm"], Names(folder));
        Assert.Equal(("Game.srm", SaveFiles.Md5(chip)), (unit.Name, unit.ContentHash));
    }

    [Fact]
    public void A_Saturn_save_and_its_cartridge_travel_together()
    {
        var (a, save) = Game("saturn", "mednafen_saturn");
        var (b, _) = Game("saturn", "mednafen_saturn");
        Put(a, "Game.srm", MadeUpSaves.Card("saturn-1.bkr"));
        var alone = SigilSaves.Read(a, save)!;
        Put(a, "Game.bcr", MadeUpSaves.Card("saturn-cart-1.bcr"));

        var both = SigilSaves.Read(a, save)!;
        SigilSaves.Restore(b, save, both.Bytes, both.Name);

        Assert.Equal("backup.ram", alone.Name);
        Assert.Equal(["backup.ram", "cart.ram"], MadeUpSaves.Unzip(both.Bytes).Keys.Order(StringComparer.Ordinal));
        Assert.Equal(["Game.bcr", "Game.srm"], Names(b));
        Assert.Equal(both.Identity, SigilSaves.Read(b, save)!.Identity);
    }

    [Theory]
    [InlineData("kronos", "kronos/saturn/Game.ram")]
    [InlineData("yabause", "Game.srm")]
    [InlineData("yabasanshiro", "yabasanshiro/backup.bin")]
    public void A_Beetle_Saturn_save_reaches_another_core_s_own_file_and_comes_back(string core, string file)
    {
        var (beetle, from) = Game("saturn", "mednafen_saturn", MadeUpSaves.SaturnDisc("T-99999G"), "Game.iso");
        var (other, to) = Game("saturn", core, MadeUpSaves.SaturnDisc("T-99999G"), "Game.iso");
        Put(beetle, "Game.srm", MadeUpSaves.Card("saturn-1.bkr"));

        var unit = SigilSaves.Read(beetle, from)!;
        SigilSaves.Restore(other, to, unit.Bytes, unit.Name);
        var back = SigilSaves.Read(other, to)!;
        SigilSaves.Restore(beetle, from, MadeUpSaves.Card("saturn-2.bkr"), "backup.ram");
        SigilSaves.Restore(beetle, from, back.Bytes, back.Name);

        Assert.Equal([file], Tree(other));
        Assert.Equal((unit.Name, unit.Identity), (back.Name, back.Identity));
        Assert.Equal(unit.Identity, SigilSaves.Read(beetle, from)!.Identity);
    }

    [Fact]
    public void Kronos_keeps_its_cartridge_beside_its_save_and_Beetle_Saturn_s_files_when_told_to()
    {
        var (beetle, from) = Game("saturn", "mednafen_saturn");
        Put(beetle, "Game.srm", MadeUpSaves.Card("saturn-1.bkr"));
        Put(beetle, "Game.bcr", MadeUpSaves.Card("saturn-cart-1.bcr"));
        var unit = SigilSaves.Read(beetle, from)!;
        var (own, save) = Game("saturn", "kronos");
        var (theirs, _) = Game("saturn", "kronos");
        var told = save with { Sigil = save.Sigil! with { Options = new Dictionary<string, string> { ["kronos_use_beetle_saves"] = "enabled" } } };

        SigilSaves.Restore(own, save, unit.Bytes, unit.Name);
        SigilSaves.Restore(theirs, told, unit.Bytes, unit.Name);

        Assert.Equal(["kronos/saturn/Game-ext512K.ram", "kronos/saturn/Game.ram"], Tree(own));
        Assert.Equal(["Game.bcr", "Game.bkr"], Tree(theirs));
        Assert.Equal([unit.Identity, unit.Identity], [SigilSaves.Read(own, save)!.Identity, SigilSaves.Read(theirs, told)!.Identity]);
    }

    [Fact]
    public void A_cartridge_s_save_a_core_has_no_place_for_is_refused_and_the_one_here_stays()
    {
        var (folder, save) = Game("saturn", "yabause");
        SigilSaves.Restore(folder, save, MadeUpSaves.Card("saturn-1.bkr"), "backup.ram");
        var here = Read(folder, "Game.srm");

        Assert.Throws<SaveFileException>(() => SigilSaves.Restore(folder, save, MadeUpSaves.Zip(("backup.ram", MadeUpSaves.Card("saturn-2.bkr")), ("cart.ram", MadeUpSaves.Card("saturn-cart-1.bcr"))), "Game.zip"));

        Assert.Equal(here, Read(folder, "Game.srm"));
    }

    [Fact]
    public void Yaba_Sanshiro_s_shared_file_keeps_another_game_s_save_and_a_new_one_is_the_game_s_that_wrote_it()
    {
        const string Shared = "yabasanshiro/backup.bin";
        var (folder, save) = Game("saturn", "yabasanshiro", MadeUpSaves.SaturnDisc("T-99999G"), "Game.iso");
        var other = Assert.Single(SyncedSaves.Of(ProfileSaves.RetroArch, folder, Rom(folder, "Other.iso", MadeUpSaves.SaturnDisc("T-88888G")), [],
            sigilGame: SigilSaves.Game("saturn", "yabasanshiro", Rom(folder, "Other.iso", MadeUpSaves.SaturnDisc("T-88888G")))));
        SigilSaves.Restore(folder, other, MadeUpSaves.Card("saturn-other.bkr"), "backup.ram");
        Assert.Null(SigilSaves.Read(folder, save));
        var theirs = SigilSaves.Read(folder, other)!.Identity;
        var before = Read(folder, Shared);

        // The game writes its own save, as Yaba Sanshiro would: here by way of sigil, then forgotten by it.
        var launch = SigilSaves.AtLaunch(folder, save)!;
        SigilSaves.Restore(folder, save, MadeUpSaves.Card("saturn-1.bkr"), "backup.ram");
        File.Delete(Path.Combine(Path.GetDirectoryName(folder)!, SigilSaves.FolderName, "saturn", "Game.state"));
        Assert.Null(SigilSaves.Read(folder, save));
        var claimed = SigilSaves.Claim(folder, save, launch);

        Assert.StartsWith("ODYSSEYSAVE", Assert.Single(claimed), StringComparison.Ordinal);
        Assert.Equal("backup.ram", SigilSaves.Read(folder, save)!.Name);
        Assert.Equal(theirs, SigilSaves.Read(folder, other)!.Identity);
        var kept = Directory.GetFiles(Path.Combine(Path.GetDirectoryName(folder)!, SaveBackups.FolderName, "saturn", "backup.bin"));
        Assert.Equal(before, File.ReadAllBytes(Assert.Single(kept)));
    }

    [Theory]
    [InlineData(0x2000)]
    [InlineData(0x80000)]
    public void A_DS_save_goes_from_melonDS_DS_to_DeSmuME_to_melonDS_with_the_same_bytes(int size)
    {
        var (melonDsDs, from) = Game("nds", "melondsds");
        var (deSmuMe, over) = Game("nds", "desmume2015");
        var (melonDs, to) = Game("nds", "melonds");
        var chip = MadeUpSaves.Fill(size, 7);
        chip[^1] = 1;
        Put(melonDsDs, "Game.srm", chip);

        var first = SigilSaves.Read(melonDsDs, from)!;
        SigilSaves.Restore(deSmuMe, over, first.Bytes, first.Name);
        var second = SigilSaves.Read(deSmuMe, over)!;
        SigilSaves.Restore(melonDs, to, second.Bytes, second.Name);

        Assert.Equal(("Game.srm", SaveFiles.Md5(chip)), (first.Name, first.ContentHash));
        var dsv = Read(deSmuMe, "Game.dsv");
        Assert.Equal(size + 122, dsv.Length);
        Assert.Equal(chip, dsv[..size]);
        Assert.EndsWith("|-DESMUME SAVE-|", System.Text.Encoding.ASCII.GetString(dsv), StringComparison.Ordinal);
        Assert.Equal((first.Name, first.ContentHash, first.Identity), (second.Name, second.ContentHash, second.Identity));
        Assert.Equal(chip, Read(melonDs, "Game.sav"));
    }

    [Fact]
    public void A_DeSmuME_file_from_another_client_is_read_without_its_footer()
    {
        var (folder, save) = Game("nds", "melondsds");

        SigilSaves.Restore(folder, save, MadeUpSaves.Dsv(MadeUpSaves.Fill(0x10000, 7), type: 4, addressSize: 2), "Game.dsv");

        Assert.Equal(MadeUpSaves.Fill(0x10000, 7), Read(folder, "Game.srm"));
    }

    [Theory]
    [InlineData("saturn", "mednafen_saturn", "kronos", true)]
    [InlineData("nds", "melondsds", "desmume", true)]
    [InlineData("nds", "melondsds", "noods", false)]
    [InlineData("gb", "gambatte", "mgba", true)]
    [InlineData("gb", "gambatte", "skyemu", false)]
    [InlineData("gb", "skyemu", "gambatte", false)]
    [InlineData("gba", "mgba", "vba_next", true)]
    public void A_save_passes_between_two_cores_sigil_knows_alone(string system, string mine, string theirs, bool reads) =>
        Assert.Equal(reads, SigilSaves.Reads(SigilSaves.Game(system, mine, "Game.bin")!, theirs));

    [Fact]
    public void An_older_Beetle_Saturn_s_file_is_read_and_written_where_it_is()
    {
        var (folder, save) = Game("saturn", "mednafen_saturn");
        Put(folder, "Game.bkr", MadeUpSaves.Card("saturn-1.bkr"));

        Assert.Equal("backup.ram", SigilSaves.Read(folder, save)!.Name);
        SigilSaves.Restore(folder, save, MadeUpSaves.Card("saturn-2.bkr"), "backup.ram");

        Assert.Equal(["Game.bkr"], Names(folder));
        Assert.Equal(MadeUpSaves.Card("saturn-2.bkr"), Read(folder, "Game.bkr"));
    }

    [Fact]
    public void A_Mega_CD_save_travels_and_the_shared_backup_RAM_is_never_touched()
    {
        var (folder, save) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"));
        var shared = MadeUpSaves.Card("segacd-2.brm");
        foreach (var region in (string[])["scd_E.brm", "scd_U.brm", "scd_J.brm"])
        {
            Put(folder, region, shared);
        }

        Assert.Null(SigilSaves.Read(folder, save));
        SigilSaves.Restore(folder, save, MadeUpSaves.Card("segacd-1.brm"), "backup.ram");
        var unit = SigilSaves.Read(folder, save)!;

        Assert.Equal(("backup.ram", SaveFiles.HashOf(MadeUpSaves.Card("segacd-1.brm"), zipped: false)), (unit.Name, unit.ContentHash));
        Assert.All((string[])["scd_E.brm", "scd_U.brm", "scd_J.brm"], region => Assert.Equal(shared, Read(folder, region)));
    }

    [Theory]
    [InlineData("megacd", "genesis_plus_gx", "Game.7z", "segacd-1.brm")]
    [InlineData("megacd", "genesis_plus_gx", "Game.m3u", "segacd-1.brm")]
    [InlineData("saturn", "yabasanshiro", "Game.ccd", "saturn-1.bkr")]
    [InlineData("saturn", "yabasanshiro", "Game.m3u", "saturn-1.bkr")]
    public void A_disc_sigil_can_t_read_still_has_its_save_synced_and_one_that_isn_t_there_waits(string system, string core, string name, string card)
    {
        var (folder, save) = Game(system, core, "Disc 1.ccd"u8.ToArray(), name);

        SigilSaves.Restore(folder, save, MadeUpSaves.Card(card), "backup.ram");
        Assert.Equal("backup.ram", SigilSaves.Read(folder, save)!.Name);

        var (away, other) = Game(system, core, "Disc 1.ccd"u8.ToArray(), name);
        File.Delete(other.Sigil!.RomPath);
        Assert.Throws<SaveFileException>(() => SigilSaves.Restore(away, other, MadeUpSaves.Card(card), "backup.ram"));
        Assert.Empty(Tree(away));
    }

    [Fact]
    public void A_cart_save_sigil_knows_goes_by_its_disc_s_id()
    {
        var (folder, save) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("G-6005"));
        var (_, stranger) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"));
        Put(folder, Cart, MadeUpSaves.Card("segacd-cart-known.brm"));

        var unit = SigilSaves.Read(folder, save)!;
        Assert.Equal(("Game.zip", "cart.ram"), (unit.Name, Assert.Single(MadeUpSaves.Unzip(unit.Bytes)).Key)); // Batocera's sigil refuses it outside a zip.
        Assert.Null(SigilSaves.Read(folder, stranger));
    }

    [Fact]
    public void A_save_written_on_the_shared_cart_during_a_game_is_the_game_s_and_another_s_isn_t()
    {
        var (folder, save) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"));
        Put(folder, Cart, MadeUpSaves.Card("segacd-cart-other.brm"));

        var launch = SigilSaves.AtLaunch(folder, save)!;
        Put(folder, Cart, MadeUpSaves.Card("segacd-cart-other-1.brm"));
        var claimed = SigilSaves.Claim(folder, save, launch);
        var again = SigilSaves.Claim(folder, save, SigilSaves.AtLaunch(folder, save)!);

        Assert.StartsWith("ODYSSEYCART", Assert.Single(claimed), StringComparison.Ordinal);
        Assert.Empty(again);
        Assert.NotNull(SigilSaves.Read(folder, save));
    }

    [Fact]
    public void A_cart_that_wasn_t_there_when_the_game_started_is_all_the_game_s()
    {
        var (folder, save) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"));

        var launch = SigilSaves.AtLaunch(folder, save)!;
        Put(folder, Cart, MadeUpSaves.Card("segacd-cart-1.brm"));

        Assert.Single(SigilSaves.Claim(folder, save, launch));
        Assert.NotNull(SigilSaves.Read(folder, save));
    }

    [Fact]
    public void A_game_s_saves_on_the_shared_cart_change_and_another_game_s_stay()
    {
        var (a, save) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"));
        var launch = SigilSaves.AtLaunch(a, save)!;
        Put(a, Cart, MadeUpSaves.Card("segacd-cart-1.brm"));
        SigilSaves.Claim(a, save, launch);
        var unit = SigilSaves.Read(a, save)!;
        var (b, _) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"));
        var before = MadeUpSaves.Card("segacd-cart-other.brm");
        Put(b, Cart, before);

        SigilSaves.Restore(b, save, unit.Bytes, unit.Name);

        Assert.Equal(MadeUpSaves.Card("segacd-cart-other-1.brm"), Read(b, Cart));
        Assert.Equal(unit.Identity, SigilSaves.Read(b, save)!.Identity);
        var kept = Directory.GetFiles(Path.Combine(Path.GetDirectoryName(b)!, SaveBackups.FolderName, "megacd", Cart));
        Assert.Equal(before, File.ReadAllBytes(Assert.Single(kept)));
    }

    [Fact]
    public void Another_game_s_save_of_the_same_name_on_the_cart_isn_t_written_over()
    {
        var (folder, save) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"));
        Put(folder, Cart, MadeUpSaves.Card("segacd-cart-other-1.brm"));

        var refused = Assert.Throws<SaveFileException>(() => SigilSaves.Restore(folder, save, MadeUpSaves.Card("segacd-cart-1.brm"), "cart.ram"));

        Assert.Contains("ODYSSEYCART", refused.Message, StringComparison.Ordinal);
        Assert.Equal(MadeUpSaves.Card("segacd-cart-other-1.brm"), Read(folder, Cart));
    }

    [Theory]
    [InlineData("gb", "gambatte", "Game.srm")]
    [InlineData("gba", "mgba", "Game.srm")]
    [InlineData("n64", "mupen64plus_next", "Game.srm")]
    [InlineData("saturn", "mednafen_saturn", "Game.srm")]
    [InlineData("megacd", "genesis_plus_gx", "Game.brm")]
    public void A_damaged_or_foreign_save_is_refused_and_every_file_here_stays(string system, string core, string file)
    {
        var rom = system switch
        {
            "gb" => MadeUpSaves.GameBoyRom(MadeUpSaves.Plain),
            "gba" => MadeUpSaves.GbaRom("SRAM_V113", clock: false),
            "megacd" => MadeUpSaves.SegaCdDisc("T-99999"),
            _ => new byte[16],
        };
        var here = system switch
        {
            "n64" => MadeUpSaves.N64(sram: 6), "saturn" => MadeUpSaves.Card("saturn-1.bkr"), "megacd" => MadeUpSaves.Card("segacd-1.brm"), _ => MadeUpSaves.Fill(0x8000, 7),
        };
        var (folder, save) = Game(system, core, rom);
        Put(folder, file, here);

        foreach (var (bytes, name) in ((byte[], string)[])
            [
                (MadeUpSaves.Zip(("somebody.txt", [1, 2, 3])), "Game.zip"),
                (MadeUpSaves.Zip(("../../evil.srm", [1, 2, 3])), "Game.zip"),
                ([0x50, 0x4B, 3, 4, 9, 9, 9, 9, 9, 9], "Game.zip"),
                ([], "Game.srm"),
            ])
        {
            Assert.Throws<SaveFileException>(() => SigilSaves.Restore(folder, save, bytes, name));
        }

        Assert.Equal([file], Names(folder));
        Assert.Equal(here, Read(folder, file));
    }

    [Fact]
    public void Without_the_library_or_the_game_s_file_a_save_is_left_alone()
    {
        var (folder, save) = Game("gb", "gambatte", MadeUpSaves.GameBoyRom(MadeUpSaves.Plain));
        Put(folder, "Game.srm", MadeUpSaves.Fill(0x2000, 7));

        var missing = Assert.Throws<SaveFileException>(() => SigilSaves.Read(folder, save with { Sigil = save.Sigil! with { Problem = "sigil isn't here" } }));
        File.Delete(save.Sigil!.RomPath);
        var offline = Assert.Throws<SaveFileException>(() => SigilSaves.Restore(folder, save, MadeUpSaves.Fill(0x2000, 8), "Game.srm"));

        Assert.Contains("sigil isn't here", missing.Message, StringComparison.Ordinal);
        Assert.Contains("next sync", offline.Message, StringComparison.Ordinal);
        Assert.Equal(MadeUpSaves.Fill(0x2000, 7), Read(folder, "Game.srm"));
    }

    [Fact]
    public void A_game_named_like_the_shared_backup_RAM_isn_t_synced()
    {
        var (folder, save) = Game("megacd", "genesis_plus_gx", MadeUpSaves.SegaCdDisc("T-99999"), "scd_U.iso");
        Put(folder, "scd_U.brm", MadeUpSaves.Card("segacd-1.brm"));

        Assert.Throws<SaveFileException>(() => SigilSaves.Read(folder, save));
        Assert.Throws<SaveFileException>(() => SigilSaves.Restore(folder, save, MadeUpSaves.Card("segacd-2.brm"), "backup.ram"));
        Assert.Equal(MadeUpSaves.Card("segacd-1.brm"), Read(folder, "scd_U.brm"));
    }

    [Theory]
    [InlineData("cart [2026-12-26_10-00-00-000].ram", ".cart_ram", "cart.ram")]
    [InlineData("pak2 [2026-12-26_10-00-00-000]", ".pak2", "pak2")]
    [InlineData("Game_Cont_3.mpk", ".pak3", "pak3")]
    [InlineData("Game_4Mbit_cart.brm", ".cart_ram", "cart.ram")]
    [InlineData("Game [2026-12-26_10-00-00-000].zip", ".zip", "save.zip")]
    [InlineData("Game.sra", ".sra", "save.sra")]
    public void A_kept_copy_s_extension_says_what_its_bytes_don_t(string stored, string extension, string name)
    {
        Assert.Equal(extension, SigilSaves.KeptExtension(stored));
        Assert.Equal(name, SigilSaves.NameOfKept("20261226-100000-000-here-0123456789abcdef0123456789abcdef" + extension));
    }

    [Fact]
    public void A_kept_copy_of_a_cart_goes_back_on_the_cart()
    {
        var (folder, save) = Game("saturn", "mednafen_saturn");
        var backups = _dir.Combine("backups");
        SigilSaves.Restore(folder, save, MadeUpSaves.Card("saturn-cart-1.bcr"), "cart.ram");
        SaveBackups.KeepHere(backups, "saturn", folder, save, DateTimeOffset.UnixEpoch);
        var before = SigilSaves.Read(folder, save)!.Identity;
        File.Delete(Path.Combine(folder, "Game.bcr"));

        SaveBackups.Restore(backups, "saturn", folder, save, Assert.Single(SaveBackups.List(backups, "saturn", save.Name)), DateTimeOffset.UnixEpoch.AddDays(1));

        Assert.Equal(["Game.bcr"], Names(folder));
        Assert.Equal(before, SigilSaves.Read(folder, save)!.Identity);
    }

    /// <summary>A game with a folder for its saves of its own, as one profile's on one computer.</summary>
    private (string Folder, SyncedSave Save) Game(string system, string core, byte[]? rom = null, string name = "Game.bin")
    {
        var home = _dir.Combine(Guid.NewGuid().ToString("N"));
        var path = Path.Combine(home, "ROMs", name);
        Put(Path.GetDirectoryName(path)!, name, rom ?? [0]);
        var folder = Path.Combine(home, "ana", system);
        Directory.CreateDirectory(folder);
        return (folder, Assert.Single(SyncedSaves.Of(ProfileSaves.RetroArch, folder, path, [], sigilGame: SigilSaves.Game(system, core, path)!)));
    }

    /// <summary>Another game's file beside the folder's own.</summary>
    private static string Rom(string folder, string name, byte[] rom)
    {
        var roms = Path.Combine(folder, "..", "..", "ROMs");
        Put(roms, name, rom);
        return Path.GetFullPath(Path.Combine(roms, name));
    }

    private static IEnumerable<string> Tree(string folder) =>
        Directory.GetFiles(folder, "*", SearchOption.AllDirectories).Select(f => Path.GetRelativePath(folder, f).Replace('\\', '/')).Order(StringComparer.Ordinal);

    private static void Put(string folder, string name, byte[] bytes)
    {
        Directory.CreateDirectory(folder);
        File.WriteAllBytes(Path.Combine(folder, name), bytes);
    }

    private static byte[] Read(string folder, string name) => File.ReadAllBytes(Path.Combine(folder, name));

    private static IEnumerable<string?> Names(string folder) => Directory.GetFiles(folder).Select(Path.GetFileName).Order(StringComparer.Ordinal);
}

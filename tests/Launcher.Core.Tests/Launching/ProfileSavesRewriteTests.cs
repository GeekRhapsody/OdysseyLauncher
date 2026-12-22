using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// The kinds that write the emulator's config before a launch and put it back after (A5 Profiles), each in its
/// portable layout beside a stand-in program, and the copy of its non-save files a profile starts with.
/// </summary>
public sealed class ProfileSavesRewriteTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Folder => _dir.Combine("saves", "claudio", "switch");

    private SaveContext Context(string program) =>
        new(Folder, _dir.Combine(program.Split('/')), _dir.Combine("data"), _dir.Combine("roaming"), _dir.Path);

    [Fact]
    public void Eden_s_NAND_save_data_and_SD_card_move_to_the_profile_with_a_copy_of_all_but_its_saves_and_come_back_after()
    {
        var ini = _dir.File("eden/user/config/qt-config.ini",
            "[Data%20Storage]\r\nnand_directory\\default=true\r\nnand_directory=\r\nsave_directory\\default=false\r\nsave_directory=D:/Elsewhere/\r\n\r\n[UI]\r\ntheme=dark\r\n");
        var original = File.ReadAllText(ini);
        _dir.File("eden/user/nand/system/Contents/registered/firmware.nca", "firmware");
        _dir.File("eden/user/nand/user/Contents/registered/update.nca", "update");
        _dir.File("eden/user/nand/user/save/0000000000000000/0123/0100000000010000/save.bin", "player one's save");
        _dir.File("eden/user/sdmc/atmosphere/contents/0100000000010000/romfs/mod.bin", "a mod");

        var setup = ProfileSaves.Prepare(ProfileSaves.Eden, Context("eden/eden.exe"));

        var nand = Path.Combine(Folder, "nand").Replace('\\', '/');
        var text = File.ReadAllText(ini);
        Assert.Contains("nand_directory\\default=false", text, StringComparison.Ordinal);
        Assert.Contains($"nand_directory={nand}\r\n", text, StringComparison.Ordinal);
        Assert.Contains("save_directory\\default=false", text, StringComparison.Ordinal);
        Assert.Contains($"save_directory={nand}\r\n", text, StringComparison.Ordinal);
        Assert.Contains("sdmc_directory\\default=false", text, StringComparison.Ordinal);
        Assert.Contains($"sdmc_directory={Path.Combine(Folder, "sdmc").Replace('\\', '/')}\r\n", text, StringComparison.Ordinal);
        Assert.Contains("theme=dark", text, StringComparison.Ordinal);
        Assert.True(File.Exists(Path.Combine(nand, "system", "Contents", "registered", "firmware.nca")));
        Assert.True(File.Exists(Path.Combine(nand, "user", "Contents", "registered", "update.nca")));
        Assert.False(Directory.Exists(Path.Combine(nand, "user", "save")));
        Assert.True(File.Exists(Path.Combine(Folder, "sdmc", "atmosphere", "contents", "0100000000010000", "romfs", "mod.bin")));
        Assert.Empty(setup.Arguments);

        Assert.Null(setup.Restore());
        Assert.Equal(original, File.ReadAllText(ini));
        Assert.True(File.Exists(ini + ".odyssey-backup"));
    }

    [Fact]
    public void A_profile_s_NAND_is_copied_once_and_never_from_another_profile()
    {
        _dir.File("eden/user/config/qt-config.ini", string.Empty);
        _dir.File("eden/user/nand/system/firmware.nca", "firmware");
        ProfileSaves.Prepare(ProfileSaves.Eden, Context("eden/eden.exe")).Restore();
        File.Delete(Path.Combine(Folder, "nand", "system", "firmware.nca"));

        ProfileSaves.Prepare(ProfileSaves.Eden, Context("eden/eden.exe")).Restore();

        Assert.False(File.Exists(Path.Combine(Folder, "nand", "system", "firmware.nca")));
        Assert.True(File.Exists(Path.Combine(Folder, ProfileSaves.SeededMarker)));
    }

    [Fact]
    public void A_path_left_by_a_launch_that_never_ended_is_put_back_from_the_backup()
    {
        var ini = _dir.File("eden/user/config/qt-config.ini", "[Data%20Storage]\nnand_directory\\default=false\nnand_directory=D:/Switch/nand\n");
        ProfileSaves.Prepare(ProfileSaves.Eden, Context("eden/eden.exe"));

        // The launcher closed during the game: the profile's NAND is still in the config. The next launch's guard
        // finds the original in the backup.
        var setup = ProfileSaves.Prepare(ProfileSaves.Eden, Context("eden/eden.exe"));
        setup.Restore();

        Assert.Contains("nand_directory=D:/Switch/nand", File.ReadAllText(ini), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData(ProfileSaves.Eden, "eden/eden.exe", "eden/user/config/qt-config.ini",
        "[Data%20Storage]\nnand_directory\\default=true\nnand_directory=\nsave_directory\\default=true\nsave_directory=\nsdmc_directory\\default=true\nsdmc_directory=\n")]
    [InlineData(ProfileSaves.Pcsx2, "pcsx2/pcsx2-qt.exe", "pcsx2/inis/PCSX2.ini", Pcsx2Ini)]
    [InlineData(ProfileSaves.DuckStation, "duckstation/duckstation.exe", "duckstation/settings.ini", "[MemoryCards]\nDirectory = memcards\n\n[Folders]\nSaveStates = savestates\n")]
    public void Keys_a_launch_never_put_back_are_the_emulator_s_own_again_before_a_launch_that_isn_t_managed(string kind, string program, string config, string original)
    {
        _dir.File("pcsx2/portable.ini");
        _dir.File("duckstation/portable.txt");
        var ini = _dir.File(config, original);
        var context = Context(program) with { MemoryCard = kind == ProfileSaves.Pcsx2 ? new MemoryCardChoice(MemoryCardMode.Folder, null) : null };
        ProfileSaves.Prepare(kind, context);
        Assert.True(ConfigGuard.Names(File.ReadAllText(ini), _dir.Combine("saves")));

        // The launcher closed during that game; the next is another profile's, whose saves aren't managed.
        ProfileSaves.PutBackLeft(kind, context with { Folder = _dir.Combine("saves", "anna", "switch"), MemoryCard = null });

        Assert.Equal(Lines(original), Lines(File.ReadAllText(ini)));
        Assert.False(Directory.Exists(_dir.Combine("saves", "anna")));
    }

    private static IEnumerable<string> Lines(string text) => text.Split('\n').Select(l => l.Trim()).Where(l => l.Length > 0);

    [Fact]
    public void An_emulator_s_config_that_names_no_profile_isn_t_written_before_a_launch_that_isn_t_managed()
    {
        var ini = Pcsx2();
        var written = File.GetLastWriteTimeUtc(ini);

        ProfileSaves.PutBackLeft(ProfileSaves.Pcsx2, Context("pcsx2/pcsx2-qt.exe"));

        Assert.Equal((Pcsx2Ini, written), (File.ReadAllText(ini), File.GetLastWriteTimeUtc(ini)));
        Assert.False(File.Exists(ini + ".odyssey-backup"));
    }

    [Fact]
    public void PCSX2_s_memory_cards_and_savestates_move_to_the_profile_and_back()
    {
        _dir.File("pcsx2/portable.ini");
        var ini = _dir.File("pcsx2/inis/PCSX2.ini", "[Folders]\nBios = bios\nMemoryCards = memcards\n");
        var context = Context("pcsx2/pcsx2-qt.exe");
        Assert.Equal((_dir.Combine("pcsx2", "memcards"), _dir.Combine("pcsx2", "sstates")), ProfileSaves.Pcsx2Folders(context));

        var setup = ProfileSaves.Prepare(ProfileSaves.Pcsx2, context);

        Assert.Equal((Folder, Path.Combine(Folder, "states")), ProfileSaves.Pcsx2Folders(context));
        setup.Restore();
        Assert.Equal("[Folders]\nBios = bios\nMemoryCards = memcards\n", File.ReadAllText(ini));
    }

    private const string Pcsx2Ini = "[Folders]\nMemoryCards = memcards\n\n[MemoryCards]\nSlot1_Enable = true\nSlot1_Filename = Mcd001.ps2\nSlot2_Enable = false\nSlot2_Filename = Mcd002.ps2\n";

    private string Pcsx2(string ini = Pcsx2Ini)
    {
        _dir.File("pcsx2/portable.ini");
        return _dir.File("pcsx2/inis/PCSX2.ini", ini);
    }

    private SaveContext Pcsx2Context(MemoryCardMode mode, string? file = null) =>
        Context("pcsx2/pcsx2-qt.exe") with { MemoryCard = new MemoryCardChoice(mode, file) };

    [Fact]
    public void PCSX2_s_slots_get_two_folder_cards_every_game_shares_made_unformatted_beside_the_old_file_card_and_come_back_after()
    {
        var ini = Pcsx2();
        _dir.File("saves/claudio/switch/Mcd001.ps2", "the old card");

        var setup = ProfileSaves.Prepare(ProfileSaves.Pcsx2, Pcsx2Context(MemoryCardMode.Folder));

        var text = File.ReadAllText(ini);
        Assert.Contains("[MemoryCards]\nSlot1_Enable=true\nSlot1_Filename=Folder1.ps2\nSlot2_Enable=true\nSlot2_Filename=Folder2.ps2\n", text, StringComparison.Ordinal);
        foreach (var card in ProfileSaves.Pcsx2FolderCards)
        {
            Assert.Equal(0, new FileInfo(Path.Combine(Folder, card, "_pcsx2_superblock")).Length);
        }

        Assert.Equal("the old card", File.ReadAllText(Path.Combine(Folder, "Mcd001.ps2")));
        Assert.Null(setup.Restore());
        Assert.Equal(Pcsx2Ini, File.ReadAllText(ini));
    }

    [Fact]
    public void A_folder_card_there_already_is_left_as_it_is()
    {
        Pcsx2();
        var superblock = _dir.File("saves/claudio/switch/Folder1.ps2/_pcsx2_superblock", "formatted");
        var save = _dir.File("saves/claudio/switch/Folder1.ps2/BESLES-12345/icon.sys", "a save");

        ProfileSaves.Prepare(ProfileSaves.Pcsx2, Pcsx2Context(MemoryCardMode.Folder)).Restore();

        Assert.Equal("formatted", File.ReadAllText(superblock));
        Assert.Equal("a save", File.ReadAllText(save));
    }

    [Fact]
    public void A_game_s_own_file_card_is_named_in_slot_1_for_PCSX2_to_make_and_slot_2_is_empty()
    {
        var ini = Pcsx2();

        var setup = ProfileSaves.Prepare(ProfileSaves.Pcsx2, Pcsx2Context(MemoryCardMode.File, "Lighthouse Keeper.ps2"));

        var text = File.ReadAllText(ini);
        Assert.Contains("Slot1_Enable=true\nSlot1_Filename=Lighthouse Keeper.ps2\nSlot2_Enable=false\nSlot2_Filename = Mcd002.ps2\n", text, StringComparison.Ordinal);
        Assert.False(File.Exists(Path.Combine(Folder, "Lighthouse Keeper.ps2")));
        Assert.False(Directory.Exists(Path.Combine(Folder, ProfileSaves.Pcsx2FolderCards[0])));
        setup.Restore();
        Assert.Equal(Pcsx2Ini, File.ReadAllText(ini));
    }

    [Fact]
    public void PCSX2_s_slots_left_by_a_launch_never_put_back_get_the_player_s_own_back_from_the_first_backup()
    {
        var ini = Pcsx2();
        ProfileSaves.Prepare(ProfileSaves.Pcsx2, Pcsx2Context(MemoryCardMode.Folder));

        // The launcher closed during the game: the next launch finds the profile's folder and cards in the config.
        var setup = ProfileSaves.Prepare(ProfileSaves.Pcsx2, Pcsx2Context(MemoryCardMode.File, "Lighthouse Keeper.ps2"));
        setup.Restore();

        Assert.Equal(Pcsx2Ini, File.ReadAllText(ini));
    }

    [Fact]
    public void Without_a_memory_card_choice_PCSX2_s_slots_are_left_as_they_are()
    {
        var ini = Pcsx2();

        var setup = ProfileSaves.Prepare(ProfileSaves.Pcsx2, Context("pcsx2/pcsx2-qt.exe"));

        Assert.Contains("Slot1_Filename = Mcd001.ps2\nSlot2_Enable = false", File.ReadAllText(ini), StringComparison.Ordinal);
        setup.Restore();
        Assert.Equal(Pcsx2Ini, File.ReadAllText(ini));
    }

    /// <summary>PPSSPP's own memory stick, the one a profile's first launch copies from: beside the program on Windows (no <c>installed.txt</c>), else <c>$XDG_CONFIG_HOME/ppsspp</c>.</summary>
    private static string PpssppMemstick => OperatingSystem.IsWindows() ? "ppsspp/memstick" : "roaming/ppsspp";

    [Fact]
    public void A_profile_s_psp_folder_is_PPSSPP_s_PSP_folder_itself_so_its_settings_are_copied_straight_into_it()
    {
        _dir.File($"{PpssppMemstick}/PSP/SYSTEM/controls.ini", "mapped");
        _dir.File($"{PpssppMemstick}/PSP/SAVEDATA/ULES00001/DATA.BIN", "save");
        var folder = _dir.Combine("saves", "claudio", "psp");
        var context = new SaveContext(folder, _dir.Combine("ppsspp", "PPSSPPWindows64.exe"), _dir.Combine("data"), _dir.Combine("roaming"), _dir.Path);

        ProfileSaves.Prepare(ProfileSaves.Ppsspp, context).Restore();

        // PPSSPP takes a memory stick folder called PSP (any case) for its PSP folder (GetPSPFolderOf).
        Assert.Equal(folder, ProfileSaves.PpssppPspFolder(folder));
        Assert.Equal(Path.Combine(Folder, "PSP"), ProfileSaves.PpssppPspFolder(Folder));
        Assert.Equal("mapped", File.ReadAllText(Path.Combine(folder, "SYSTEM", "controls.ini")));
        Assert.False(Directory.Exists(Path.Combine(folder, "PSP")));
        Assert.False(Directory.Exists(Path.Combine(folder, "SAVEDATA")));
    }

    [Fact]
    public void PPSSPP_is_given_the_profile_s_memory_stick_for_the_run_with_a_copy_of_its_settings_and_none_of_its_saves()
    {
        _dir.File($"{PpssppMemstick}/PSP/SYSTEM/controls.ini", "mapped");
        _dir.File($"{PpssppMemstick}/PSP/SAVEDATA/ULES00001/DATA.BIN", "save");
        _dir.File($"{PpssppMemstick}/PSP/PPSSPP_STATE/ULES00001_1.00_0.ppst", "state");

        var setup = ProfileSaves.Prepare(ProfileSaves.Ppsspp, Context("ppsspp/PPSSPPWindows64.exe"));

        Assert.Equal([$"--memstick={Folder}"], setup.Arguments);
        Assert.Null(setup.Program);
        Assert.Empty(setup.Guards);
        Assert.Equal("mapped", File.ReadAllText(Path.Combine(Folder, "PSP", "SYSTEM", "controls.ini")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "PSP", "SAVEDATA")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "PSP", "PPSSPP_STATE")));
        Assert.False(File.Exists(_dir.Combine("ppsspp", "installed.txt")));
    }

    [Fact]
    public void PPSSPP_s_installed_txt_is_read_for_its_memory_stick_and_never_written()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Only Windows' PPSSPP reads installed.txt.");
        var stick = _dir.Combine("Documents", "PPSSPP");
        var installed = _dir.File("ppsspp/installed.txt", stick + "\r\n");
        _dir.File("Documents/PPSSPP/PSP/SYSTEM/ppsspp.ini", "settings");

        var setup = ProfileSaves.Prepare(ProfileSaves.Ppsspp, Context("ppsspp/PPSSPPWindows64.exe"));

        Assert.Equal("settings", File.ReadAllText(Path.Combine(Folder, "PSP", "SYSTEM", "ppsspp.ini")));
        Assert.Null(setup.Restore());
        Assert.Equal(stick + "\r\n", File.ReadAllText(installed));
        Assert.False(File.Exists(installed + ".odyssey-backup"));
    }

    [Fact]
    public void Flathub_s_PPSSPP_runs_through_flatpak_run_with_the_profile_s_folder_for_this_run_only()
    {
        var setup = ProfileSaves.Prepare(ProfileSaves.Ppsspp, Context("flatpak/exports/bin/org.ppsspp.PPSSPP"));

        Assert.NotNull(setup.Program);
        Assert.Equal("flatpak", Path.GetFileName(setup.Program[0]));
        Assert.Equal(["run", $"--filesystem={Folder}", "org.ppsspp.PPSSPP"], setup.Program.Skip(1));
        Assert.Equal([$"--memstick={Folder}"], setup.Arguments);
    }

    [Fact]
    public void Flathub_s_PPSSPP_s_settings_are_copied_from_its_sandbox()
    {
        Assert.SkipWhen(OperatingSystem.IsWindows(), "Flathub's PPSSPP is Linux's.");
        _dir.File(".var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SYSTEM/ppsspp.ini", "settings");
        _dir.File(".var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SAVEDATA/ULES00001/DATA.BIN", "save");

        ProfileSaves.Prepare(ProfileSaves.Ppsspp, Context("flatpak/exports/bin/org.ppsspp.PPSSPP"));

        Assert.Equal("settings", File.ReadAllText(Path.Combine(Folder, "PSP", "SYSTEM", "ppsspp.ini")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "PSP", "SAVEDATA")));
    }

    [Fact]
    public void Azahar_s_NAND_and_SD_card_move_with_all_but_the_games_saves()
    {
        var ini = _dir.File("azahar/user/config/qt-config.ini", "[Data%20Storage]\nuse_custom_storage\\default=true\nuse_custom_storage=false\n\n[UI]\nx=1\n");
        var original = File.ReadAllText(ini);
        _dir.File("azahar/user/nand/data/0/sysdata/config", "system settings");
        _dir.File("azahar/user/sdmc/Nintendo 3DS/a/b/title/00040000/00055d00/content/game.app", "installed game");
        _dir.File("azahar/user/sdmc/Nintendo 3DS/a/b/title/00040000/00055d00/data/00000001/save.bin", "save");
        _dir.File("azahar/user/sdmc/Nintendo 3DS/a/b/extdata/00000000/0000055d/data", "extdata");

        var setup = ProfileSaves.Prepare(ProfileSaves.Azahar, Context("azahar/azahar.exe"));

        var text = File.ReadAllText(ini);
        Assert.Contains("use_custom_storage=true", text, StringComparison.Ordinal);
        Assert.Contains($"sdmc_directory={Path.Combine(Folder, "sdmc").Replace('\\', '/')}/", text, StringComparison.Ordinal);
        Assert.True(File.Exists(Path.Combine(Folder, "nand", "data", "0", "sysdata", "config")));
        Assert.True(File.Exists(Path.Combine(Folder, "sdmc", "Nintendo 3DS", "a", "b", "title", "00040000", "00055d00", "content", "game.app")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "sdmc", "Nintendo 3DS", "a", "b", "title", "00040000", "00055d00", "data")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "sdmc", "Nintendo 3DS", "a", "b", "extdata")));
        setup.Restore();
        Assert.Equal(original, File.ReadAllText(ini));
    }

    [Fact]
    public void DuckStation_s_memory_cards_and_savestates_move_in_their_own_sections()
    {
        _dir.File("duckstation/portable.txt");
        var ini = _dir.File("duckstation/settings.ini", "[MemoryCards]\nCard1Type = PerGameTitle\n\n[Folders]\nCheats = cheats\n");
        var original = File.ReadAllText(ini);
        var context = Context("duckstation/duckstation-qt-x64-ReleaseLTCG.exe");

        var setup = ProfileSaves.Prepare(ProfileSaves.DuckStation, context);

        Assert.Equal((Folder, Path.Combine(Folder, "states")), ProfileSaves.DuckStationFolders(context));
        var text = File.ReadAllText(ini);
        Assert.True(text.IndexOf("Directory=", StringComparison.Ordinal) < text.IndexOf("[Folders]", StringComparison.Ordinal));
        setup.Restore();
        Assert.Equal(original, File.ReadAllText(ini));
    }

    [Fact]
    public void RPCS3_s_hard_disk_moves_with_its_games_and_without_its_saves()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "RPCS3's config is beside it on Windows only.");
        var vfs = _dir.File("rpcs3/config/vfs.yml", "$(EmulatorDir): \"\"\n/dev_hdd0/: $(EmulatorDir)dev_hdd0/\n/dev_hdd1/: $(EmulatorDir)dev_hdd1/\n");
        var original = File.ReadAllText(vfs);
        _dir.File("rpcs3/dev_hdd0/game/BLES00001/USRDIR/EBOOT.BIN", "game");
        _dir.File("rpcs3/dev_hdd0/home/00000001/savedata/BLES00001-SAVE/SYS-DATA", "save");
        _dir.File("rpcs3/dev_hdd0/home/00000001/localusername", "Claudio");

        var setup = ProfileSaves.Prepare(ProfileSaves.Rpcs3, Context("rpcs3/rpcs3.exe"));

        Assert.Contains($"/dev_hdd0/: {Path.Combine(Folder, "dev_hdd0").Replace('\\', '/')}/", File.ReadAllText(vfs), StringComparison.Ordinal);
        Assert.True(File.Exists(Path.Combine(Folder, "dev_hdd0", "game", "BLES00001", "USRDIR", "EBOOT.BIN")));
        Assert.True(File.Exists(Path.Combine(Folder, "dev_hdd0", "home", "00000001", "localusername")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "dev_hdd0", "home", "00000001", "savedata")));
        setup.Restore();
        Assert.Equal(original.Replace("\r\n", "\n", StringComparison.Ordinal), File.ReadAllText(vfs).Replace("\r\n", "\n", StringComparison.Ordinal));
    }

    [Fact]
    public void Vita3K_s_memory_card_is_the_profile_s_unless_it_s_portable()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Vita3K's config is beside it on Windows only.");
        var config = _dir.File("vita3k/config.yml", "---\nlog-level: 2\n...\n");
        _dir.File("roaming/Vita3K/Vita3K/ux0/app/PCSF00024/eboot.bin", "installed game");
        _dir.File("roaming/Vita3K/Vita3K/ux0/user/00/savedata/PCSF00024/sce_sys/param.sfo", "save");
        var context = Context("vita3k/Vita3K.exe");

        var setup = ProfileSaves.Prepare(ProfileSaves.Vita3K, context);

        Assert.Contains($"pref-path: {Folder}{Path.DirectorySeparatorChar}", File.ReadAllText(config), StringComparison.Ordinal);
        Assert.True(File.Exists(Path.Combine(Folder, "ux0", "app", "PCSF00024", "eboot.bin")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "ux0", "user")));
        setup.Restore();
        Assert.DoesNotContain("pref-path", File.ReadAllText(config), StringComparison.Ordinal);

        Directory.CreateDirectory(_dir.Combine("vita3k", "portable"));
        Assert.Empty(ProfileSaves.Prepare(ProfileSaves.Vita3K, context).Guards);
    }

    [Fact]
    public void Cemu_and_Xenia_take_their_storage_for_this_run_only()
    {
        _dir.File("cemu/portable/mlc01/sys/title/0005001b/10056000/content/firmware", "system");
        _dir.File("cemu/portable/mlc01/usr/save/00050000/101c9500/user/80000001/game.sav", "save");
        _dir.File("xenia/portable.txt");
        _dir.File("xenia/content/0000000000000000/4D5307E6/00000002/dlc", "dlc");
        _dir.File("xenia/content/E030000012345678/4D5307E6/00000001/save", "save");

        var cemu = ProfileSaves.Prepare(ProfileSaves.Cemu, Context("cemu/Cemu.exe"));
        var xbox360 = _dir.Combine("saves", "claudio", "xbox360");
        var xenia = ProfileSaves.Prepare(ProfileSaves.Xenia, Context("xenia/xenia_canary.exe") with { Folder = xbox360 });

        Assert.Equal(["--mlc", Path.Combine(Folder, "mlc01")], cemu.Arguments);
        Assert.Equal([$"--content_root={Path.Combine(xbox360, "content")}"], xenia.Arguments);
        Assert.Empty(cemu.Guards);
        Assert.True(File.Exists(Path.Combine(Folder, "mlc01", "sys", "title", "0005001b", "10056000", "content", "firmware")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "mlc01", "usr")));
        Assert.True(File.Exists(Path.Combine(xbox360, "content", "0000000000000000", "4D5307E6", "00000002", "dlc")));
        Assert.False(Directory.Exists(Path.Combine(xbox360, "content", "E030000012345678")));
    }

    [Fact]
    public void Xemu_s_profile_gets_a_copy_of_the_hard_disk_image()
    {
        var image = _dir.File("xemu/xbox_hdd.qcow2", "disk");
        var toml = _dir.File("xemu/xemu.toml", $"[sys.files]\nbootrom_path = 'mcpx.bin'\nhdd_path = '{image}'\n");
        var original = File.ReadAllText(toml);

        var setup = ProfileSaves.Prepare(ProfileSaves.Xemu, Context("xemu/xemu.exe"));

        Assert.Equal("disk", File.ReadAllText(Path.Combine(Folder, ProfileSaves.XemuImage)));
        Assert.Contains($"hdd_path='{Path.Combine(Folder, ProfileSaves.XemuImage)}'", File.ReadAllText(toml), StringComparison.Ordinal);
        setup.Restore();
        Assert.Equal(original, File.ReadAllText(toml));
    }

    [Fact]
    public void The_first_profile_gets_a_copy_of_each_kind_s_saves()
    {
        _dir.File("eden/user/config/qt-config.ini", string.Empty);
        var save = _dir.File("eden/user/nand/user/save/0/1/2/save.bin", "save");
        _dir.File("eden/user/nand/system/firmware.nca", "firmware");

        var copies = ExistingSaves.Find(ProfileSaves.Eden, Context("eden/eden.exe"), "switch", ["game.nsp"]);

        Assert.Equal([new SaveCopy(save, Path.Combine(Folder, "nand", "user", "save", "0", "1", "2", "save.bin"))], copies);
    }
}

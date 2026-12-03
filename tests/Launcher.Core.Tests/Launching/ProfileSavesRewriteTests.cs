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
    public void Eden_s_NAND_moves_to_the_profile_with_a_copy_of_all_but_its_saves_and_comes_back_after()
    {
        var ini = _dir.File("eden/user/config/qt-config.ini", "[Data%20Storage]\r\nnand_directory\\default=true\r\nnand_directory=\r\n\r\n[UI]\r\ntheme=dark\r\n");
        var original = File.ReadAllText(ini);
        _dir.File("eden/user/nand/system/Contents/registered/firmware.nca", "firmware");
        _dir.File("eden/user/nand/user/Contents/registered/update.nca", "update");
        _dir.File("eden/user/nand/user/save/0000000000000000/0123/0100000000010000/save.bin", "player one's save");

        var setup = ProfileSaves.Prepare(ProfileSaves.Eden, Context("eden/eden.exe"));

        var nand = Path.Combine(Folder, "nand");
        var text = File.ReadAllText(ini);
        Assert.Contains("nand_directory\\default=false", text, StringComparison.Ordinal);
        Assert.Contains($"nand_directory={nand.Replace('\\', '/')}", text, StringComparison.Ordinal);
        Assert.Contains("theme=dark", text, StringComparison.Ordinal);
        Assert.True(File.Exists(Path.Combine(nand, "system", "Contents", "registered", "firmware.nca")));
        Assert.True(File.Exists(Path.Combine(nand, "user", "Contents", "registered", "update.nca")));
        Assert.False(Directory.Exists(Path.Combine(nand, "user", "save")));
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

    [Fact]
    public void PPSSPP_s_memory_stick_is_the_profile_s_with_a_copy_of_its_settings_and_none_of_its_saves()
    {
        _dir.File("ppsspp/memstick/PSP/SYSTEM/controls.ini", "mapped");
        _dir.File("ppsspp/memstick/PSP/SAVEDATA/ULES00001/DATA.BIN", "save");
        _dir.File("ppsspp/memstick/PSP/PPSSPP_STATE/ULES00001_1.00_0.ppst", "state");
        var context = Context("ppsspp/PPSSPPWindows64.exe");
        var installed = _dir.Combine("ppsspp", "installed.txt");

        var setup = ProfileSaves.Prepare(ProfileSaves.Ppsspp, context);

        Assert.Equal(Folder, ProfileSaves.PpssppMemstick(context));
        Assert.Equal("mapped", File.ReadAllText(Path.Combine(Folder, "PSP", "SYSTEM", "controls.ini")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "PSP", "SAVEDATA")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "PSP", "PPSSPP_STATE")));
        setup.Restore();
        Assert.False(File.Exists(installed));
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

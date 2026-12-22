using System.IO.Compression;
using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// Which folders are a Wii U or Vita game's saves, and whose (R11; A5 RomM, "Save sync", cemu and vita3k): Cemu's account
/// and Vita3K's user as they choose them, before the profile's first launch too, and a zip in and out of them.
/// </summary>
public sealed class WiiUVitaSavesTests : IDisposable
{
    private const string Saves = "mlc01/usr/save/00050000/101f2800";
    private const string Accounts = "usr/save/system/act";

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Profile(string system) => _dir.Combine("data", "saves", "ana", system);

    private SaveContext Context(string system, string program) =>
        new(Profile(system), _dir.Combine(program.Split('/')), _dir.Combine("data"), _dir.Combine("roaming"), _dir.Path) { LocalApplicationData = _dir.Combine("local") };

    private void Settings(uint account) =>
        _dir.File("roaming/Cemu/settings.xml", $"<content><mlc_path>{_dir.Combine("mlc")}</mlc_path><AccountService><SelectedService PersistentId=\"7\"/></AccountService><Account><PersistentId>{account}</PersistentId></Account></content>");

    /// <summary>Vita3K's config where each OS has it.</summary>
    private void VitaConfig(string user)
    {
        foreach (var path in (string[])["vita3k/config.yml", "roaming/Vita3K/config.yml"])
        {
            _dir.File(path, $"pref-path: {_dir.Combine("card")}\nuser-id: {user}\nuser-auto-connect: false\n");
        }
    }

    [Fact]
    public void Both_kinds_sync()
    {
        Assert.True(SyncedSaves.Supports(ProfileSaves.Cemu, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Vita3K, MemoryCardMode.Folder));
    }

    [Fact]
    public void Cemu_s_account_is_its_settings_when_the_profile_has_it_else_the_first_there()
    {
        var context = Context("wiiu", "cemu/Cemu.exe");
        _dir.File("data/saves/ana/wiiu/" + ProfileSaves.SeededMarker, "x");
        Assert.Equal("80000001", ProfileSaves.CemuAccount(context));

        _dir.File($"data/saves/ana/wiiu/mlc01/{Accounts}/80000003/account.dat", "x");
        _dir.File($"data/saves/ana/wiiu/mlc01/{Accounts}/80000002/account.dat", "x");
        _dir.File($"data/saves/ana/wiiu/mlc01/{Accounts}/persisid.dat", "x");
        Assert.Equal("80000002", ProfileSaves.CemuAccount(context));

        Settings(0x80000003);
        Assert.Equal("80000003", ProfileSaves.CemuAccount(context));

        Settings(0x80000009);
        Assert.Equal("80000002", ProfileSaves.CemuAccount(context));
    }

    [Fact]
    public void Before_a_profile_s_first_launch_the_account_is_the_one_that_will_be_copied_into_it()
    {
        Settings(0x80000005);
        _dir.File($"mlc/{Accounts}/80000001/account.dat", "x");
        _dir.File($"mlc/{Accounts}/80000005/account.dat", "x");

        Assert.Equal("80000005", ProfileSaves.CemuAccount(Context("wiiu", "cemu/Cemu.exe")));
    }

    [Fact]
    public void Vita3K_s_user_is_its_config_s_when_the_memory_card_has_it_else_the_first_there()
    {
        var context = Context("psvita", "vita3k/Vita3K.exe");
        VitaConfig("01");
        Assert.Equal("00", ProfileSaves.Vita3KUser(context));

        // The card's that will be copied into the profile, then the profile's own.
        _dir.File("card/ux0/user/01/user.xml", "<user/>");
        Assert.Equal("01", ProfileSaves.Vita3KUser(context));

        _dir.File("data/saves/ana/psvita/" + ProfileSaves.SeededMarker, "x");
        _dir.File("data/saves/ana/psvita/ux0/user/02/user.xml", "<user/>");
        _dir.File("data/saves/ana/psvita/ux0/user/01/savedata/PCSF00024/data.bin", "no user.xml");
        Assert.Equal("02", ProfileSaves.Vita3KUser(context));
    }

    [Fact]
    public void A_Wii_U_save_travels_without_its_account_s_name_or_Cemu_s_own_folder()
    {
        _dir.File($"data/saves/ana/wiiu/{Saves}/user/80000005/save.bin", "mine");
        _dir.File($"data/saves/ana/wiiu/{Saves}/user/80000006/save.bin", "another account's");
        _dir.File($"data/saves/ana/wiiu/{Saves}/user/common/shared.bin", "everyone's");
        _dir.File($"data/saves/ana/wiiu/{Saves}/meta/saveinfo.xml", "a time");
        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Cemu, Profile("wiiu"), "game.wux", [], wiiUGame: new WiiUGame("00050000/101f2800", "80000005")));

        var before = SaveFiles.Hash(Profile("wiiu"), save);
        _dir.File($"data/saves/ana/wiiu/{Saves}/meta/saveinfo.xml", "another time");

        Assert.Equal("00050000101F2800.zip", save.Name);
        Assert.Equal(["101f2800/user/account/save.bin", "101f2800/user/common/shared.bin"], Entries(SaveFiles.Read(Profile("wiiu"), save)!));
        Assert.Equal(before, SaveFiles.Hash(Profile("wiiu"), save));
    }

    [Fact]
    public void A_zip_from_Batocera_goes_in_without_its_meta_folder_and_a_stranger_s_file_refuses_it()
    {
        _dir.File($"data/saves/ana/wiiu/{Saves}/user/80000005/stale.bin", "old");
        _dir.File($"data/saves/ana/wiiu/{Saves}/user/80000006/save.bin", "another account's");
        _dir.File($"data/saves/ana/wiiu/{Saves}/meta/meta.xml", "Cemu's");
        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Cemu, Profile("wiiu"), "game.wux", [], wiiUGame: new WiiUGame("00050000/101f2800", "80000005")));

        SaveFiles.Write(Profile("wiiu"), save, Zip("101f2800/meta/meta.xml", "101f2800/user/account/save.bin"));

        string At(string relative) => Path.Combine(Profile("wiiu"), Saves, relative);
        Assert.True(File.Exists(At("user/80000005/save.bin")));
        Assert.False(File.Exists(At("user/80000005/stale.bin")));
        Assert.Equal("another account's", File.ReadAllText(At("user/80000006/save.bin")));
        Assert.Equal("Cemu's", File.ReadAllText(At("meta/meta.xml")));
        Assert.Throws<SaveFileException>(() => SaveFiles.Write(Profile("wiiu"), save, Zip("101f2800/user/account/new.bin", "10143500/user/account/save.bin")));
        Assert.False(File.Exists(At("user/80000005/new.bin")));
    }

    [Fact]
    public void A_Wii_U_session_teaches_the_game_s_folder_not_an_update_s_or_Cemu_s_own()
    {
        var since = new DateTimeOffset(2019, 1, 1, 0, 0, 0, TimeSpan.Zero);
        _dir.File($"data/saves/ana/wiiu/{Saves}/user/80000001/save.bin", "x");
        _dir.File("data/saves/ana/wiiu/mlc01/usr/save/00050000/10143500/meta/saveinfo.xml", "x");
        _dir.File("data/saves/ana/wiiu/mlc01/usr/save/system/act/80000001/account.dat", "x");

        var learned = SyncedSaves.Learn(ProfileSaves.Cemu, Profile("wiiu"), since);

        Assert.Equal([Saves], learned);
        Assert.Equal("00050000/101f2800", SyncedSaves.CemuTarget(learned[0]));
        Assert.Null(SyncedSaves.CemuTarget("mlc01/usr/save/0005000e/101f2800"));
    }

    private static byte[] Zip(params string[] names)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var name in names)
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write("from elsewhere"u8);
            }
        }

        return bytes.ToArray();
    }

    private static string[] Entries(byte[] zip)
    {
        using var archive = new ZipArchive(new MemoryStream(zip));
        return [.. archive.Entries.Select(e => e.FullName).Order(StringComparer.Ordinal)];
    }
}

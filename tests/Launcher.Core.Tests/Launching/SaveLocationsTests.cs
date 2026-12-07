using System.Buffers.Binary;
using System.Text;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Platform;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>Finding a PC game's save locations (A5 Profiles, "PC games"): the rules, the paths, the globs and shortcuts.</summary>
public sealed class SaveLocationsTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly FakeSteam _steam = new();
    private SaveManifest _manifest = null!;
    private SaveRoots _roots = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        var home = _dir.Combine("home");
        _roots = new SaveRoots(home, Path.Combine(home, "AppData", "Roaming"), Path.Combine(home, "AppData", "Local"), Path.Combine(home, "Documents"),
            _dir.Combine("public"), _dir.Combine("programdata"), _dir.Combine("windows"), Path.Combine(home, ".local", "share"), Path.Combine(home, ".config"), "claudio");
        var http = new FakeHttpHandler().On("GET", u => u.AbsoluteUri == SaveManifest.ManifestUrl,
            _ => FakeHttpHandler.Text(SaveManifestTests.Fixture + """

                Celestial Drift:
                  files:
                    <winAppData>/Celestial Drift/save*.dat:
                      tags:
                        - save
                Lighthouse Keeper:
                  files:
                    <base>/Saves:
                      tags:
                        - save
                    <winLocalAppData>/Packages/Lighthouse_8wekyb3d8bbwe/SystemAppData/wgs:
                      tags:
                        - save
                      when:
                        - os: windows
                          store: microsoft
                  installDir:
                    Lighthouse: {}
                "Valkyrie Drive: Bhikkhuni":
                  cloud:
                    steam: true
                  files:
                    "<base>/DeploymentRoot/savedata":
                      tags:
                        - save
                      when:
                        - store: steam
                    "<root>/userdata/<storeUserId>/550080/remote":
                      tags:
                        - save
                      when:
                        - store: steam
                  installDir:
                    Valkyrie Drive: {}
                  launch:
                    "<base>/DeploymentRoot/VD_BHIKKHUNI.exe":
                      - when:
                          - os: windows
                            store: steam
                  steam:
                    id: 550080
                "Draw a Stickman: EPIC 2":
                  files:
                    <winAppData>/Stickman2:
                      tags:
                        - save
                Grapple:
                  files:
                    <winAppData>/Grapple:
                      tags:
                        - save
                Hero by Chance:
                  files:
                    <winAppData>/HeroByChance:
                      tags:
                        - save
                Dave the Diver:
                  files:
                    <home>/AppData/LocalLow/mintrocket/DAVE THE DIVER/<storeUserId>:
                      tags:
                        - save
                      when:
                        - store: epic
                    <home>/AppData/LocalLow/nexon/DAVE THE DIVER/SteamSData/<storeUserId>:
                      tags:
                        - save
                      when:
                        - store: steam
                    <home>/Packages/Dave_8wekyb3d8bbwe/SystemAppData/wgs:
                      tags:
                        - save
                      when:
                        - store: microsoft
                Bloons TD 6:
                  files:
                    <root>/userdata/<storeUserId>/960090:
                      tags:
                        - save
                      when:
                        - store: steam
                  steam:
                    id: 960090
                """, System.Net.HttpStatusCode.OK));
        _manifest = new SaveManifest(_dir.Combine("ludusavi"), http, TimeProvider.System, (_, _) => Task.CompletedTask, null);
        await _manifest.UpdateAsync(force: true, null, Ct);
    }

    public ValueTask DisposeAsync()
    {
        _manifest.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private SaveLocations Locations() => new(_manifest, _steam, _roots);

    private string SteamShortcut(uint appId) => _dir.File($"ROMs/steam/Game {appId}.url", $"[InternetShortcut]\nURL=steam://rungameid/{appId}\n");

    [Fact]
    public void A_Steam_game_is_found_by_its_app_id_and_its_base_is_Steam_s_install_folder()
    {
        _steam.Folders[504230] = _dir.Combine("steamapps", "common", "Celeste");

        var rule = Locations().For("Something Else", SteamShortcut(504230), GameSaveSettings.None);

        Assert.True(rule.Swaps, rule.Shared);
        Assert.Equal("Celeste", rule.Entry);
        Assert.Equal([new SaveLocation(string.Empty, _dir.Combine("steamapps", "common", "Celeste"), "Saves")], rule.Locations);
    }

    [Fact]
    public void Steam_Cloud_keeps_a_Steam_game_shared_until_the_player_says_it_s_off()
    {
        var shortcut = SteamShortcut(1145360);

        var shared = Locations().For("Hades", shortcut, GameSaveSettings.None);
        var swapped = Locations().For("Hades", shortcut, GameSaveSettings.None with { SteamCloudOff = true });

        Assert.False(shared.Swaps);
        Assert.Contains("Steam Cloud", shared.Shared, StringComparison.Ordinal);
        Assert.Equal("Hades", shared.Entry);
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Hades' save location is Windows'.");
        Assert.Equal([new SaveLocation(string.Empty, Path.Combine(_dir.Combine("home"), "Documents", "Saved Games"), "Hades")], swapped.Locations);
    }

    [Fact]
    public void A_game_s_title_finds_its_entry_exactly_or_nearly_and_no_match_is_shared()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "The fixture's locations are Windows'.");
        var exe = _dir.File("Games/Celestial Drift/drift.exe");

        Assert.Equal("Celestial Drift", Locations().For("Celestial Drift", exe, GameSaveSettings.None).Entry);
        Assert.Equal("Celestial Drift", Locations().For("Celestial Drift!", exe, GameSaveSettings.None).Entry);

        var none = Locations().For("Something Else Entirely", exe, GameSaveSettings.None);
        Assert.False(none.Swaps);
        Assert.Contains("doesn't have this game", none.Shared, StringComparison.Ordinal);
    }

    [Fact]
    public void The_player_s_own_folder_comes_first_and_their_choice_of_none_is_shared()
    {
        var own = Path.Combine(_roots.AppData, "Unlisted Game", "Saves");
        var stored = SavePaths.Placeholderise(own, folder: true, _roots);
        Assert.Equal(OperatingSystem.IsWindows() ? "<winAppData>/Unlisted Game/Saves/" : stored, stored);

        var rule = Locations().For("Hades", _dir.File("Games/Hades.exe"), GameSaveSettings.None with { OwnPaths = [stored] });

        Assert.True(rule.Own);
        Assert.Single(rule.Locations);
        Assert.False(Locations().For("Hades", _dir.File("Games/Hades.exe"), GameSaveSettings.None with { ChosenEntry = "" }).Swaps);
    }

    [Fact]
    public void Base_comes_from_a_shortcut_s_target_folder_named_as_the_game_installs()
    {
        var target = _dir.File("Games/Lighthouse/bin/keeper.exe");
        var link = _dir.File("ROMs/windows/Lighthouse Keeper.lnk");
        File.WriteAllBytes(link, Shortcut(target));

        Assert.Equal(target, ShellLink.TargetOf(link));
        var rule = Locations().For("Lighthouse Keeper", link, GameSaveSettings.None);

        Assert.Equal([new SaveLocation(string.Empty, _dir.Combine("Games", "Lighthouse"), "Saves")], rule.Locations);
        Assert.False(Locations().For("Lighthouse Keeper", _dir.File("ROMs/windows/Keeper.bat"), GameSaveSettings.None).Swaps);
    }

    [Fact]
    public void The_player_s_own_folders_are_kept_by_their_name_and_files_straight_in_the_copy()
    {
        var profile = _dir.Combine("Recomps", "Donkey Kong Bananza", "profile");
        Directory.CreateDirectory(profile);
        var other = _dir.Combine("Elsewhere", "profile");
        var file = _dir.File("Games/Lighthouse/keeper.sav");

        var locations = SavePaths.Own(
            [SavePaths.Placeholderise(profile, folder: true, _roots), SavePaths.Placeholderise(other, folder: true, _roots),
             SavePaths.Placeholderise(file, folder: false, _roots), SavePaths.Placeholderise(Path.Combine(_roots.AppData, "Game", "slot.sav"), folder: false, _roots)],
            _roots);

        Assert.Equal(
        [
            new SaveLocation("profile", profile, string.Empty),
            new SaveLocation("profile (2)", other, string.Empty),
            new SaveLocation(string.Empty, _dir.Combine("Games", "Lighthouse"), "keeper.sav"),
            new SaveLocation(string.Empty, Path.Combine(_roots.AppData, "Game"), "slot.sav"),
        ], locations);
    }

    [Fact]
    public void A_renamed_install_folder_is_found_from_the_entry_s_program_and_Steam_s_own_folder_paths_serve_any_copy()
    {
        var target = _dir.File("Games/VALKYRIE DRIVE -BHIKKHUNI-/DeploymentRoot/VD_BHIKKHUNI.exe");
        var link = _dir.File("ROMs/windows/Valkyrie Drive -Bhikkhuni-.lnk");
        File.WriteAllBytes(link, Shortcut(target));

        var rule = Locations().For("VALKYRIE DRIVE -BHIKKHUNI-", link, GameSaveSettings.None);

        // Its Steam Cloud flag is Steam's: this copy isn't run through Steam. Steam's <root> path is Steam's alone.
        Assert.True(rule.Swaps, rule.Shared);
        Assert.Equal("Valkyrie Drive: Bhikkhuni", rule.Entry);
        Assert.Equal([new SaveLocation(string.Empty, _dir.Combine("Games", "VALKYRIE DRIVE -BHIKKHUNI-", "DeploymentRoot"), "savedata")], rule.Locations);
    }

    [Fact]
    public void A_shortcut_to_a_Steam_library_s_copy_is_a_Steam_game()
    {
        var target = _dir.File("Steam/steamapps/common/Valkyrie Drive/DeploymentRoot/VD_BHIKKHUNI.exe");
        var link = _dir.File("ROMs/windows/Valkyrie Drive.lnk");
        File.WriteAllBytes(link, Shortcut(target));

        var cloud = Locations().For("Valkyrie Drive: Bhikkhuni", link, GameSaveSettings.None);
        var optedIn = Locations().For("Valkyrie Drive: Bhikkhuni", link, GameSaveSettings.None with { SteamCloudOff = true });

        Assert.Contains("Steam Cloud", cloud.Shared, StringComparison.Ordinal);
        Assert.Equal(
        [
            new SaveLocation(string.Empty, _dir.Combine("Steam", "steamapps", "common", "Valkyrie Drive", "DeploymentRoot"), "savedata"),
            new SaveLocation(string.Empty, _dir.Combine("Steam"), "userdata/*/550080/remote"),
        ], optedIn.Locations);
    }

    [Fact]
    public void A_copy_whose_store_isn_t_known_uses_another_store_s_folder_that_holds_its_saves()
    {
        var game = _dir.File("Games/Dave the Diver/Goldberg_Loader.exe");
        var before = Locations().For("DAVE THE DIVER", game, GameSaveSettings.None);
        _dir.File("home/AppData/LocalLow/nexon/DAVE THE DIVER/SteamSData/22202/GameSave_00_GD.sav", "save");
        _dir.File("home/Packages/Dave_8wekyb3d8bbwe/SystemAppData/wgs/container", "the Xbox app's");

        var rule = Locations().For("DAVE THE DIVER", game, GameSaveSettings.None);

        Assert.False(before.Swaps);
        Assert.True(before.Unknown);
        Assert.True(rule.Swaps, rule.Shared);
        Assert.Equal([new SaveLocation(string.Empty, _dir.Combine("home", "AppData", "LocalLow", "nexon", "DAVE THE DIVER"), "SteamSData/*")], rule.Locations);
    }

    [Fact]
    public void A_copy_run_through_a_Steam_emulator_swaps_its_Steam_Cloud_folder_too()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Steam emulators' folders are Windows'.");
        var game = _dir.File("Games/Dave the Diver/Goldberg_Loader.exe");
        _dir.File("Games/Dave the Diver/steam_settings/steam_appid.txt", "1868140\n");
        _dir.File("Games/Dave the Diver/steam_settings/configs.user.ini", "[user::saves]\nlocal_save_path=\nsaves_folder_name=\n");
        _dir.File("home/AppData/LocalLow/nexon/DAVE THE DIVER/SteamSData/22202/GameSave_00_GD.sav", "save");
        var cloud = new SaveLocation(string.Empty, Path.Combine(_roots.AppData, "GSE Saves", "1868140"), "remote");
        Directory.CreateDirectory(Path.Combine(cloud.Root, cloud.Pattern));

        var rule = Locations().For("DAVE THE DIVER", game, GameSaveSettings.None);
        var own = Locations().For("DAVE THE DIVER", game, GameSaveSettings.None with { OwnPaths = ["<winAppData>/Dave/"] });

        Assert.Equal([new SaveLocation(string.Empty, _dir.Combine("home", "AppData", "LocalLow", "nexon", "DAVE THE DIVER"), "SteamSData/*"), cloud], rule.Locations);
        Assert.Equal(cloud, rule.EmulatorCloud);
        Assert.Equal(cloud, own.Locations[^1]);
        Assert.Equal(cloud, own.EmulatorCloud);
    }

    [Fact]
    public void A_Steam_emulator_s_cloud_folder_the_game_never_made_isn_t_swapped()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Steam emulators' folders are Windows'.");
        var game = _dir.File("Games/Dungeon Warfare 3/Dungeon Warfare 3.exe");
        _dir.File("Games/Dungeon Warfare 3/Dungeon Warfare 3_Data/Plugins/x86_64/steam_settings/steam_appid.txt", "3419220");
        _dir.File("Games/Dungeon Warfare 3/Dungeon Warfare 3_Data/Plugins/x86_64/steam_settings/configs.main.ini");
        _dir.File("home/AppData/Roaming/GSE Saves/3419220/playtime.txt", "42");
        var save = _dir.File("Games/Dungeon Warfare 3/SaveData_0.dat", "save");

        var rule = Locations().For("Dungeon Warfare 3", game, GameSaveSettings.None with { OwnPaths = [SavePaths.Placeholderise(save, folder: false, _roots)] });

        Assert.True(rule.Swaps, rule.Shared);
        Assert.Null(rule.EmulatorCloud);
        Assert.Single(rule.Locations);
    }

    [Fact]
    public void A_Steam_emulator_s_cloud_folder_is_where_its_settings_say()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Steam emulators' folders are Windows'.");
        _dir.File("Named/steam_settings/steam_appid.txt", "10");
        _dir.File("Named/steam_settings/configs.user.ini", "[user::saves]\nsaves_folder_name=My Saves\n");
        _dir.File("Local/bin/steam_settings/steam_appid.txt", "20");
        _dir.File("Local/bin/steam_settings/configs.user.ini", "[user::saves]\nlocal_save_path=./saves\n");
        _dir.File("Goldberg/Game_Data/Plugins/x86_64/steam_appid.txt", "30");
        _dir.File("Goldberg/Game_Data/Plugins/x86_64/steam_settings/force_language.txt", "english");
        _dir.File("NoAppId/steam_settings/configs.main.ini");

        Assert.Equal(new SaveLocation(string.Empty, Path.Combine(_roots.AppData, "My Saves", "10"), "remote"), SteamEmulator.CloudFolder(_dir.Combine("Named"), _roots));
        Assert.Equal(new SaveLocation(string.Empty, _dir.Combine("Local", "bin", "saves", "20"), "remote"), SteamEmulator.CloudFolder(_dir.Combine("Local"), _roots));
        Assert.Equal(
            new SaveLocation(string.Empty, Path.Combine(_roots.AppData, "Goldberg SteamEmu Saves", "30"), "remote"),
            SteamEmulator.CloudFolder(_dir.Combine("Goldberg"), _roots));
        Assert.Null(SteamEmulator.CloudFolder(_dir.Combine("NoAppId"), _roots));
        Assert.Null(SteamEmulator.CloudFolder(_dir.Combine("Elsewhere"), _roots));
    }

    [Theory]
    [InlineData("Draw a Stickman: EPIC 3")]
    [InlineData("Hero By Chance II")]
    [InlineData("Grapple Dogs: Cosmic Canines")]
    [InlineData("Grapples")]
    public void A_sequel_or_a_longer_title_isn_t_matched_to_another_game(string title)
    {
        var rule = Locations().For(title, _dir.File("Games/game.exe"), GameSaveSettings.None);

        Assert.Null(rule.Entry);
        Assert.False(rule.Swaps);
    }

    [Fact]
    public void Steam_s_userdata_is_in_Steam_s_own_folder_and_needs_Steam_Cloud_s_opt_in()
    {
        _steam.Folders[960090] = _dir.Combine("SteamLibrary", "steamapps", "common", "BloonsTD6");
        _steam.Folder = _dir.Combine("Steam");

        var cloud = Locations().For("Bloons TD 6", SteamShortcut(960090), GameSaveSettings.None);
        var optedIn = Locations().For("Bloons TD 6", SteamShortcut(960090), GameSaveSettings.None with { SteamCloudOff = true });

        Assert.Contains("Steam Cloud", cloud.Shared, StringComparison.Ordinal);
        Assert.Equal([new SaveLocation(string.Empty, _dir.Combine("Steam"), "userdata/*/960090")], optedIn.Locations);
    }

    [Fact]
    public void A_location_is_kept_from_its_last_named_segment_and_two_that_would_mix_are_kept_apart()
    {
        var home = _dir.Combine("home");
        SaveLocation At(string pattern) => new("home", home, pattern);

        var named = SavePaths.Named(
        [
            At("AppData/Studio/Game/Saves/*"),
            At("AppData/Studio/Game/Saves/*/slot_*.sav"),
            At("Documents/Game/options.cfg"),
            At("save*.dat"),
            At("Documents/Other/Saves"),
            At("AppData/../Steam/userdata/*/42"),
        ]);

        Assert.Equal(
        [
            new SaveLocation(string.Empty, Path.Combine(home, "AppData", "Studio", "Game"), "Saves/*"),
            new SaveLocation(string.Empty, Path.Combine(home, "AppData", "Studio", "Game"), "Saves/*/slot_*.sav"),
            new SaveLocation(string.Empty, Path.Combine(home, "Documents", "Game"), "options.cfg"),
            new SaveLocation(string.Empty, home, "save*.dat"),
            new SaveLocation("Saves (2)", Path.Combine(home, "Documents", "Other"), "Saves"),
            new SaveLocation(string.Empty, Path.Combine(home, "Steam"), "userdata/*/42"),
        ], named);
    }

    [Fact]
    public void A_game_whose_folder_isn_t_found_says_so_and_names_its_entry()
    {
        var rule = Locations().For("Valkyrie Drive: Bhikkhuni", _dir.File("Elsewhere/vd.bat"), GameSaveSettings.None);

        Assert.False(rule.Swaps);
        Assert.Equal("Valkyrie Drive: Bhikkhuni", rule.Entry);
        Assert.Contains("game's own folder", rule.Shared, StringComparison.Ordinal);
    }

    [Fact]
    public void Globs_match_files_and_folders_and_a_folder_means_all_of_it()
    {
        var root = _dir.Combine("root");
        _dir.File("root/Game/save1.dat", "1");
        _dir.File("root/Game/save2.dat", "2");
        _dir.File("root/Game/options.ini", "not a save");
        _dir.File("root/Game/Slots/a/slot.bin", "a");
        _dir.File("root/Game/Slots/b/slot.bin", "b");

        Assert.Equal(["Game/save1.dat", "Game/save2.dat"], Relative(new SaveLocation("x", root, "Game/save?.dat")));
        Assert.Equal(["Game/Slots/a/slot.bin", "Game/Slots/b/slot.bin"], Relative(new SaveLocation("x", root, "Game/Slots")));
        Assert.Equal(["Game/Slots/a/slot.bin", "Game/Slots/b/slot.bin"], Relative(new SaveLocation("x", root, "Game/**/slot.bin")));
        Assert.Equal(["Game/save1.dat"], Relative(new SaveLocation("x", root, "Game/save[1].dat")));
        Assert.Empty(Relative(new SaveLocation("x", root, "Missing/*")));
    }

    [Fact]
    public void Placeholders_in_the_middle_are_replaced_and_an_unknown_one_leaves_the_path_out()
    {
        var folders = new SavePaths.GameFolders(_dir.Combine("steam", "common", "Hades"), "Hades", "1145360");

        Assert.Equal(new SaveLocation("root", _dir.Combine("steam", "common"), "../../userdata/*/1145360/remote"),
            SavePaths.Resolve("<root>/../../userdata/<storeUserId>/<storeGameId>/remote", _roots, folders));
        Assert.Equal(new SaveLocation("home", _roots.Home, ".config/Hades/claudio"),
            SavePaths.Resolve("<home>/.config/<game>/<osUserName>", _roots, folders));
        Assert.Null(SavePaths.Resolve("<home>/<somethingNew>/x", _roots, folders));
        Assert.Equal(new SaveLocation("drive-C", "C:" + Path.DirectorySeparatorChar, "Users/claudio/Documents/My Games/Hades"),
            SavePaths.Resolve("C:/Users/<osUserName>/Documents/My Games/<game>", _roots, folders));
        Assert.Null(SavePaths.Resolve("Windows", _roots, folders));
        Assert.Null(SavePaths.Resolve("<base>/Saves", _roots, folders with { Base = null }));
    }

    private static List<string> Relative(SaveLocation location) => [.. SavePaths.Files(location).Select(f => f.Relative).Order(StringComparer.Ordinal)];

    /// <summary>A minimal shortcut: the header, then link info with an ANSI local base path (MS-SHLLINK).</summary>
    private static byte[] Shortcut(string target)
    {
        var path = Encoding.Latin1.GetBytes(target + "\0");
        var info = new byte[0x1C + path.Length + 1];
        BinaryPrimitives.WriteUInt32LittleEndian(info, (uint)info.Length);
        BinaryPrimitives.WriteUInt32LittleEndian(info.AsSpan(4), 0x1C);
        BinaryPrimitives.WriteUInt32LittleEndian(info.AsSpan(8), 1);
        BinaryPrimitives.WriteUInt32LittleEndian(info.AsSpan(16), 0x1C);
        BinaryPrimitives.WriteUInt32LittleEndian(info.AsSpan(24), (uint)(0x1C + path.Length));
        path.CopyTo(info, 0x1C);
        var header = new byte[0x4C];
        BinaryPrimitives.WriteUInt32LittleEndian(header, 0x4C);
        BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(20), 0x2);
        return [.. header, .. info];
    }

    private sealed class FakeSteam : ISteamClient
    {
        public Dictionary<uint, string> Folders { get; } = [];

        public string? Folder { get; set; }

        public string? SteamFolder => Folder;

        public string? ClientPath => null;

        public SteamAppState GetAppState(uint appId) => default;

        public string? InstallFolder(uint appId) => Folders.GetValueOrDefault(appId);
    }
}

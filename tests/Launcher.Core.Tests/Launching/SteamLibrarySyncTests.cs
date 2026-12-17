using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

public sealed class SteamLibrarySyncTests : IDisposable
{
    private readonly TempDir _dir = new();
    private readonly ListLog _log = new();
    private readonly FakeSteamFolder _steam;

    public SteamLibrarySyncTests() => _steam = new FakeSteamFolder(_dir.Combine("Steam"));

    public void Dispose() => _dir.Dispose();

    private string SteamRoms => _dir.Combine("ROMs", "steam");

    private SystemConfig SteamSystem(string? systems = null)
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n"),
            Systems = systems is null ? null : new ConfigFile("systems.toml", systems),
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));

        // Windows' Steam system's extensions wherever the tests run (Linux's takes .desktop: Desktop).
        return result.Config.FindSystem("steam")! with { Extensions = [".bat", ".cmd", ".lnk", ".url"] };
    }

    private static SystemConfig Desktop(SystemConfig system) => system with { Extensions = [".desktop", ".sh"] };

    private SteamLibrarySyncResult Sync(SystemConfig? system = null) => SteamLibrarySync.Sync(system ?? SteamSystem(), _steam, _log);

    private string[] Files() => [.. Directory.GetFiles(SteamRoms).Select(Path.GetFileName).Order(StringComparer.Ordinal)!];

    [Fact]
    public void Writes_a_steam_shortcut_for_each_installed_game_that_reads_back_as_its_app_id()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));
        _steam.App(620, "Portal 2");
        _steam.App(220, "Half-Life 2");

        var result = Sync();

        Assert.Equal((SteamRoms, 2, 0, 0), (result.Folder, result.Added, result.Removed, result.Kept));
        Assert.Equal(["Half-Life 2.url", "Portal 2.url"], Files());
        Assert.Equal(620u, SteamShortcut.ReadAppId(Path.Combine(SteamRoms, "Portal 2.url")));
        Assert.True(SteamLibrarySync.IsManaged(Path.Combine(SteamRoms, "Portal 2.url")));
        Assert.StartsWith("[InternetShortcut]\r\nURL=steam://rungameid/620\r\n", File.ReadAllText(Path.Combine(SteamRoms, "Portal 2.url")), StringComparison.Ordinal);
    }

    [Fact]
    public void Writes_desktop_shortcuts_where_the_system_takes_those_through_the_steam_in_use()
    {
        Directory.CreateDirectory(SteamRoms);
        _steam.App(620, "Portal 2");

        Sync(Desktop(SteamSystem()));

        var path = Path.Combine(SteamRoms, "Portal 2.desktop");
        Assert.Contains("\nExec=steam steam://rungameid/620\n", File.ReadAllText(path), StringComparison.Ordinal);
        Assert.Equal(620u, SteamShortcut.ReadAppId(path));
        Assert.True(SteamLibrarySync.IsManaged(path));

        var flatpak = new FakeSteamFolder(_dir.Combine(".var", "app", "com.valvesoftware.Steam", ".steam", "steam"));
        flatpak.App(220, "Half-Life 2");
        SteamLibrarySync.Sync(Desktop(SteamSystem()), flatpak, _log);
        var flatpakPath = Path.Combine(SteamRoms, "Half-Life 2.desktop");
        Assert.Contains("\nExec=flatpak run com.valvesoftware.Steam steam://rungameid/220\n", File.ReadAllText(flatpakPath), StringComparison.Ordinal);
        Assert.Equal(220u, SteamShortcut.ReadAppId(flatpakPath));
    }

    [Fact]
    public void A_game_the_user_already_has_a_shortcut_for_gets_none()
    {
        _dir.File("ROMs/steam/My Portal.url", "[InternetShortcut]\nURL=steam://rungameid/620\n");
        _steam.App(620, "Portal 2");

        var result = Sync();

        Assert.Equal(0, result.Added);
        Assert.Equal(["My Portal.url"], Files());
    }

    [Fact]
    public void An_uninstalled_games_marked_shortcut_goes_and_a_users_own_stays()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));
        _steam.App(620, "Portal 2");
        _steam.App(220, "Half-Life 2");
        Sync();
        _dir.File("ROMs/steam/Portal.url", "[InternetShortcut]\nURL=steam://rungameid/400\n");
        _steam.Uninstall(620);

        var result = Sync();

        Assert.Equal((0, 1, 1), (result.Added, result.Removed, result.Kept));
        Assert.Equal(["Half-Life 2.url", "Portal.url"], Files());
    }

    [Fact]
    public void A_marked_shortcut_goes_once_the_user_has_their_own_for_the_game()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));
        _steam.App(620, "Portal 2");
        Sync();
        _dir.File("ROMs/steam/Portal Two.url", "[InternetShortcut]\nURL=steam://rungameid/620\n");

        var result = Sync();

        Assert.Equal((0, 1), (result.Added, result.Removed));
        Assert.Equal(["Portal Two.url"], Files());
    }

    [Fact]
    public void A_game_on_a_library_out_of_reach_keeps_its_shortcut()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));
        var external = _dir.Combine("External");
        _steam.Libraries((_steam.Root, []), (external, [620]));
        _steam.App(620, "Portal 2", library: external);
        Sync();
        Directory.Delete(external, recursive: true);

        var result = Sync();

        Assert.Equal((0, 0, 1), (result.Added, result.Removed, result.Kept));
        Assert.Equal(["Portal 2.url"], Files());
    }

    [Fact]
    public void A_game_renamed_in_steam_keeps_its_shortcuts_name()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));
        _steam.App(620, "Portal 2");
        Sync();
        _steam.App(620, "Portal 2: Remastered");

        var result = Sync();

        Assert.Equal((0, 0, 1), (result.Added, result.Removed, result.Kept));
        Assert.Equal(["Portal 2.url"], Files());
    }

    [Fact]
    public void Names_are_made_safe_and_a_clash_takes_the_app_id()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));
        _dir.File("ROMs/steam/Portal 2.url", "[InternetShortcut]\nURL=https://example.com/\n");
        _steam.App(620, "Portal 2");
        _steam.App(220, "Half-Life 2: Episode One");
        _steam.App(300, "Fate/Stay <Night>?");
        _steam.App(500, "???");

        Sync();

        Assert.Equal(["(500).url", "Fate Stay Night.url", "Half-Life 2 - Episode One.url", "Portal 2 (620).url", "Portal 2.url"], Files());
    }

    [Theory]
    [InlineData("Half-Life 2: Episode One", "Half-Life 2 - Episode One")]
    [InlineData("A  Game...", "A Game")]
    [InlineData("Tab\tand\nline", "Tab and line")]
    [InlineData("Plain Name™", "Plain Name™")]
    public void File_names_are_safe_on_windows(string name, string expected) =>
        Assert.Equal(expected, SteamLibrarySync.FileName(name));

    [Fact]
    public void Makes_the_steam_folder_only_when_the_rom_root_exists_and_there_is_a_game()
    {
        _steam.App(620, "Portal 2");
        Assert.Null(Sync().Folder);
        Assert.False(Directory.Exists(_dir.Combine("ROMs")));

        Directory.CreateDirectory(_dir.Combine("ROMs"));
        _steam.Uninstall(620);
        Assert.Null(Sync().Folder);
        Assert.False(Directory.Exists(SteamRoms));

        _steam.App(620, "Portal 2");
        Assert.Equal(SteamRoms, Sync().Folder);
        Assert.Equal(["Portal 2.url"], Files());
    }

    [Fact]
    public void Writes_into_the_first_configured_folder_that_exists()
    {
        var mine = _dir.Combine("Mine", "Steam");
        Directory.CreateDirectory(mine);
        _steam.App(620, "Portal 2");

        var result = Sync(SteamSystem($"[systems.steam]\nrom_dirs = ['{_dir.Combine("Missing")}', '{mine}']\n"));

        Assert.Equal(mine, result.Folder);
        Assert.True(File.Exists(Path.Combine(mine, "Portal 2.url")));
    }

    [Fact]
    public void Does_nothing_without_steam()
    {
        Directory.CreateDirectory(SteamRoms);
        _dir.File("ROMs/steam/Portal 2.url", SteamShortcutText(620, managed: true));

        Assert.Equal(SteamLibrarySyncResult.None, Sync());
        Directory.CreateDirectory(_steam.Root); // Steam's folder, but not its library
        Assert.Equal(SteamLibrarySyncResult.None, Sync());
        Assert.Equal(["Portal 2.url"], Files());
    }

    [Fact]
    public void A_folder_that_cant_be_written_is_logged_and_nothing_throws()
    {
        Directory.CreateDirectory(SteamRoms);
        _steam.App(620, "Portal 2");
        var blocker = Path.Combine(SteamRoms, "Portal 2.url");
        Directory.CreateDirectory(blocker); // a folder by the shortcut's name: listed as no file, and in the way of writing one
        Directory.CreateDirectory(Path.Combine(SteamRoms, "Portal 2 (620).url"));

        var result = Sync();

        Assert.Equal(0, result.Added);
        Assert.Contains(_log.Lines, l => l.StartsWith("Warning: Steam: some shortcuts", StringComparison.Ordinal));
    }

    private static string SteamShortcutText(uint appId, bool managed) =>
        $"[InternetShortcut]\r\nURL=steam://rungameid/{appId}\r\n" + (managed ? "[OdysseyLauncher]\r\nManaged=1\r\n" : string.Empty);
}

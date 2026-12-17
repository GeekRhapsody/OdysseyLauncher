using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Library;

/// <summary>A scan of the Steam system with Steam's installed games found first (A5, "Finding Steam's games").</summary>
public sealed class SteamLibraryScanTests : IDisposable
{
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 17, 10, 0, 0, TimeSpan.Zero));
    private readonly FakeSteamFolder _steam;

    public SteamLibraryScanTests()
    {
        _steam = new FakeSteamFolder(_dir.Combine("Steam"));
        Directory.CreateDirectory(_dir.Combine("ROMs"));
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public void Dispose()
    {
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
    }

    private async Task<LibraryService> Open(string settings = "")
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n{settings}"),

            // Windows' shortcuts wherever the tests run (Linux's Steam system takes .desktop).
            Systems = new ConfigFile("systems.toml", "[systems.steam]\nextensions = [\".url\"]\n"),
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
        var library = await LibraryService.OpenAsync(result.Config, _dir.Combine("data"), _clock, Ct);
        library.Steam = _steam;
        return library;
    }

    private static async Task<string[]> Titles(LibraryService library) =>
        [.. (await library.GetGamesAsync("steam", Ct)).Games.Select(g => g.Title).Order(StringComparer.Ordinal)];

    [Fact]
    public async Task A_rescan_adds_steams_installed_games_and_drops_uninstalled_ones()
    {
        _steam.App(620, "Portal 2");
        _steam.App(220, "Half-Life 2");
        using var library = await Open();

        await library.RescanAsync("steam", null, Ct);
        Assert.Equal(["Half-Life 2", "Portal 2"], await Titles(library));

        _steam.Uninstall(220);
        await library.RescanAsync("steam", null, Ct);
        Assert.Equal(["Portal 2"], await Titles(library));
    }

    [Fact]
    public async Task Deleting_a_found_game_says_steam_brings_it_back_and_a_users_own_shortcut_doesnt()
    {
        _steam.App(620, "Portal 2");
        _dir.File("ROMs/steam/Portal.url", "[InternetShortcut]\nURL=steam://rungameid/400\n");
        using var library = await Open();
        await library.RescanAsync("steam", null, Ct);

        Assert.True((await library.PlanDeleteAsync(new GameKey("steam", "portal 2.url"), Ct))!.FoundInSteam);
        Assert.False((await library.PlanDeleteAsync(new GameKey("steam", "portal.url"), Ct))!.FoundInSteam);
    }

    [Fact]
    public async Task Turned_off_nothing_is_written()
    {
        _steam.App(620, "Portal 2");
        using var library = await Open("[scanning]\nfind_steam_games = false\n");

        await library.RescanAsync("steam", null, Ct);

        Assert.Empty(await Titles(library));
        Assert.False(Directory.Exists(_dir.Combine("ROMs", "steam")));
    }
}

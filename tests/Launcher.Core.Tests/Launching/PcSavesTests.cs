using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>A PC game's saves swapped between profiles around its launches (A5 Profiles, "PC games").</summary>
public sealed class PcSavesTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 3, 10, 0, 0, TimeSpan.Zero));
    /// <summary>A game file the Windows system takes on this OS (Linux's has no .bat).</summary>
    private static readonly string GameFile = OperatingSystem.IsWindows() ? "Lighthouse.bat" : "Lighthouse.sh";

    private readonly GameKey _key = new("windows", GameFile.ToLowerInvariant());
    private LibraryService _library = null!;
    private PcSaves _saves = null!;
    private SaveRoots _roots = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Live => Path.Combine(_roots.AppData, "Lighthouse", "Saves");

    private string SaveRoot => _dir.Combine("saves");

    public async ValueTask InitializeAsync()
    {
        var home = _dir.Combine("home");
        _roots = new SaveRoots(home, Path.Combine(home, "AppData", "Roaming"), Path.Combine(home, "AppData", "Local"), Path.Combine(home, "Documents"),
            string.Empty, string.Empty, string.Empty, Path.Combine(home, ".local", "share"), Path.Combine(home, ".config"), "claudio");
        _dir.File($"ROMs/windows/{GameFile}", "echo");
        _library = await LibraryService.OpenAsync(Config(), _dir.Combine("data"), _clock, Ct);
        await _library.RescanAsync("windows", null, Ct);
        _saves = new PcSaves(_library, new SaveLocations(null, null, _roots));
        await _saves.SetSettingsAsync(_key, new GameSaveSettings([SavePaths.Placeholderise(Live, folder: true, _roots)], null, false), Ct);
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private AppConfig Config()
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n"),
        });
        return result.Config;
    }

    private static ProfileSettings Profiles(string? current) => current is null
        ? ProfileSettings.None
        : new ProfileSettings([new Profile("claudio", "Claudio"), new Profile("anna", "Anna")], new Profile(current, current == "anna" ? "Anna" : "Claudio"), null);

    private async Task<PcSwap?> Begin(string? profile)
    {
        var game = (await _library.GetGameAsync(_key, Ct))!;
        var (swap, shared) = await _saves.BeginAsync(game, Profiles(profile), SaveRoot, Ct);
        Assert.Null(shared);
        return swap;
    }

    private string[] LiveFiles() => Directory.Exists(Live)
        ? [.. Directory.EnumerateFiles(Live, "*", SearchOption.AllDirectories).Select(f => Path.GetRelativePath(Live, f).Replace('\\', '/')).Order(StringComparer.Ordinal)]
        : [];

    /// <summary>A file of the game's saves in a profile's copy: under its location's key, then its path from the location's root.</summary>
    /// <summary>A file of the game's saves in a profile's copy: in the save folder's own name, wherever it is.</summary>
    private string Copied(string profile, string file) => Path.Combine(SaveRoot, profile, "windows", "Lighthouse", "Saves", file);

    [Fact]
    public async Task Each_player_gets_their_own_saves_and_the_first_keeps_the_ones_there_were()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "Claudio's, from before profiles");

        // Anna plays first: the saves there were are the first profile's, and Anna starts fresh.
        var anna = (await Begin("anna"))!;
        Assert.Empty(LiveFiles());
        Assert.Equal("Claudio's, from before profiles", File.ReadAllText(Copied("claudio", "slot1.sav")));
        File.WriteAllText(Path.Combine(Directory.CreateDirectory(Live).FullName, "slot2.sav"), "Anna's");
        Assert.Null(PcSaves.End(anna));
        Assert.Equal("Anna's", File.ReadAllText(Copied("anna", "slot2.sav")));

        // Claudio's turn: Anna's go back into her copy, his come back.
        var claudio = (await Begin("claudio"))!;
        Assert.Equal(["slot1.sav"], LiveFiles());
        File.WriteAllText(Path.Combine(Live, "slot1.sav"), "Claudio's, played on");
        PcSaves.End(claudio);

        // And Anna's again, with Claudio's latest kept in his copy.
        await Begin("anna");
        Assert.Equal(["slot2.sav"], LiveFiles());
        Assert.Equal("Claudio's, played on", File.ReadAllText(Copied("claudio", "slot1.sav")));
        Assert.True(Directory.Exists(Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse.previous")));
    }

    [Fact]
    public async Task A_save_file_of_the_player_s_own_is_kept_straight_in_the_copy()
    {
        var save = _dir.File("home/AppData/Roaming/Lighthouse/keeper.sav", "Claudio's");
        await _saves.SetSettingsAsync(_key, new GameSaveSettings([SavePaths.Placeholderise(save, folder: false, _roots)], null, false), Ct);

        var anna = (await Begin("anna"))!;
        Assert.False(File.Exists(save));
        Assert.Equal("Claudio's", File.ReadAllText(Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse", "keeper.sav")));
        File.WriteAllText(save, "Anna's");
        PcSaves.End(anna);

        await Begin("claudio");
        Assert.Equal("Claudio's", File.ReadAllText(save));
        Assert.Equal("Anna's", File.ReadAllText(Path.Combine(SaveRoot, "anna", "windows", "Lighthouse", "keeper.sav")));
    }

    [Fact]
    public async Task The_same_player_again_changes_nothing_before_the_game()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "mine");
        PcSaves.End((await Begin("claudio"))!);

        await Begin("claudio");

        Assert.Equal(["slot1.sav"], LiveFiles());
    }

    [Fact]
    public async Task Without_profiles_nothing_is_swapped()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "everyone's");

        Assert.Null(await Begin(null));

        Assert.Equal(["slot1.sav"], LiveFiles());
        Assert.False(Directory.Exists(SaveRoot));
    }

    [Fact]
    public async Task A_save_that_can_t_be_copied_stops_the_swap_and_nothing_is_deleted()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Only Windows refuses to read a file another program has open.");
        var save = _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "Claudio's");
        var game = (await _library.GetGameAsync(_key, Ct))!;

        using (new FileStream(save, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
        {
            await Assert.ThrowsAsync<PcSaveException>(() => _saves.BeginAsync(game, Profiles("anna"), SaveRoot, Ct));
        }

        Assert.Equal("Claudio's", File.ReadAllText(save));
        var (swap, _) = await _saves.BeginAsync(game, Profiles("anna"), SaveRoot, Ct);
        Assert.NotNull(swap);
        Assert.Empty(LiveFiles());
    }

    [Fact]
    public async Task A_game_with_no_location_is_shared_and_says_why()
    {
        await _saves.SetSettingsAsync(_key, GameSaveSettings.None, Ct);
        var game = (await _library.GetGameAsync(_key, Ct))!;

        var (swap, shared) = await _saves.BeginAsync(game, Profiles("anna"), SaveRoot, Ct);

        Assert.Null(swap);
        Assert.Contains("isn't downloaded", shared, StringComparison.Ordinal);
        Assert.Equal(GameSaveSettings.None.OwnPaths, (await _saves.SettingsAsync(_key, Ct)).OwnPaths);
    }
}

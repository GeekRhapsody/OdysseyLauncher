using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Scanning;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A game played as a profile other than the current one (P1, the picker before a launch; A5 Profiles): its saves and
/// its play are that profile's, and the current profile, its saves and its history are as they were, however the
/// launch ends. Claudio is current; Anna plays.
/// </summary>
public sealed class LaunchAsProfileTests : IAsyncLifetime
{
    private static readonly string PcGameFile = OperatingSystem.IsWindows() ? "Lighthouse.bat" : "Lighthouse.sh";

    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 13, 10, 0, 0, TimeSpan.Zero));
    private readonly GameKey _key = new("megadrive", "sonic.md");
    private readonly GameKey _pcKey = new("windows", PcGameFile.ToLowerInvariant());
    private LibraryService _library = null!;
    private LaunchService _launcher = null!;
    private string _exe = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Log => _dir.Combine("fake-log.json");

    private string DataDir => _dir.Combine("data");

    private string FolderOf(string profile, string system = "megadrive") => _dir.Combine("data", "saves", profile, system);

    public async ValueTask InitializeAsync()
    {
        _exe = FakeEmulator.InstallAt(_dir.Combine("Emulators", "Fake"));
        _dir.File("ROMs/megadrive/Sonic.md", "rom");
        _dir.File($"ROMs/windows/{PcGameFile}", "echo");
        var config = LoadConfig("mame");
        _library = await LibraryService.OpenAsync(config, DataDir, _clock, Ct);
        await _library.RescanAsync("megadrive", null, Ct);
        await _library.RescanAsync("windows", null, Ct);
        _launcher = NewLauncher(config, PlatformServices.CreateProcessRunner());
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private LaunchService NewLauncher(AppConfig config, IProcessRunner runner) =>
        new(config, runner, _library, _clock) { DataDir = DataDir, ApplicationData = _dir.Combine("roaming"), HomeDir = _dir.Path };

    /// <param name="saves">The fake profile's <c>saves</c> kind.</param>
    /// <param name="args">More of the fake's arguments (<c>--fake-exit</c>, <c>--fake-sleep</c>).</param>
    /// <param name="current">The current profile; null: no profiles.</param>
    private AppConfig LoadConfig(string saves, string args = "", string? current = "claudio")
    {
        var profiles = current is null ? string.Empty : $"""

            [profiles]
            current = "{current}"

            [profiles.claudio]
            name = "Claudio"

            [profiles.anna]
            name = "Anna"
            """;
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n{profiles}"),
            Systems = new ConfigFile("systems.toml", "[systems.megadrive]\nemulator = \"fake\"\n"),
            Emulators = new ConfigFile("emulators.toml", $"""
                [emulators.fake]
                name = "Fake Emu"
                executable = '{_exe}'
                args = ['--fake-log={Template.Escape(Log)}', {args}"{"{rom}"}"]
                saves = "{saves}"
                """),
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
        return result.Config;
    }

    private void Use(AppConfig config)
    {
        _launcher.Config = config;
        _library.Config = config;
    }

    private Profile Anna => _launcher.Config.Settings.Profiles.List.Single(p => p.Id == "anna");

    private async Task<LaunchOutcome> LaunchAsAnna(GameKey? key = null, CancellationToken? cancellationToken = null, LaunchService? launcher = null) =>
        await (launcher ?? _launcher).LaunchAsync((await _library.GetGameAsync(key ?? _key, Ct))!, null, null, Anna, null, cancellationToken ?? Ct);

    /// <summary>The game's play statistics in <paramref name="profile"/>'s history, read as the lists read them: with it current.</summary>
    private async Task<PlayStats?> StatsOf(string profile, GameKey? key = null)
    {
        var shown = _library.Config;
        _library.Config = LoadConfig("mame", current: profile);
        try
        {
            return await _library.GetPlayStatsAsync(key ?? _key, Ct);
        }
        finally
        {
            _library.Config = shown;
        }
    }

    private long SessionsOf(string profile)
    {
        using var connection = new SqliteConnection($"Data Source={Path.Combine(DataDir, "userdata.db")};Mode=ReadOnly;Pooling=False");
        connection.Open();
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT COUNT(*) FROM play_sessions WHERE profile = $profile";
        command.Parameters.AddWithValue("$profile", profile);
        return (long)command.ExecuteScalar()!;
    }

    /// <summary>Claudio is still current, and nothing of his changed.</summary>
    private async Task AssertClaudioUntouched()
    {
        Assert.Equal("claudio", _launcher.Config.Settings.Profiles.Current!.Id);
        Assert.Equal("claudio", _library.Config.Settings.Profiles.Current!.Id);
        Assert.Null(await StatsOf("claudio"));
        Assert.Equal(0, SessionsOf("claudio"));
        Assert.False(Directory.Exists(FolderOf("claudio")));
    }

    [Fact]
    public async Task A_game_played_as_another_profile_saves_in_its_folders_and_counts_in_its_history()
    {
        string? player = null;
        _launcher.Starting += (_, e) => player = e.Player;

        var outcome = await LaunchAsAnna();

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Equal("Anna", player);
        Assert.Equal(["-nvram_directory", Path.Combine(FolderOf("anna"), "nvram")], FakeEmulator.ReadLog(Log).Args.Take(2));
        Assert.Equal(1, (await StatsOf("anna"))!.PlayCount);
        await AssertClaudioUntouched();
    }

    [Fact]
    public async Task Without_a_profile_given_the_current_one_plays()
    {
        await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, Ct);

        Assert.Equal(Path.Combine(FolderOf("claudio"), "nvram"), FakeEmulator.ReadLog(Log).Args[1]);
        Assert.Equal(1, (await StatsOf("claudio"))!.PlayCount);
        Assert.Null(await StatsOf("anna"));
    }

    [Fact]
    public async Task A_written_config_names_the_player_s_folders_during_the_game_and_is_put_back_after()
    {
        Use(LoadConfig("duckstation"));
        _dir.File("Emulators/Fake/portable.txt");
        var settings = _dir.File("Emulators/Fake/settings.ini", "[MemoryCards]\nDirectory = memcards\n");
        string? during = null;
        _launcher.Starting += (_, _) => during = File.ReadAllText(settings);

        await LaunchAsAnna();

        Assert.Contains(FolderOf("anna"), during, StringComparison.Ordinal);
        Assert.DoesNotContain(Path.Combine("saves", "claudio"), during, StringComparison.Ordinal);
        Assert.Contains("Directory = memcards", File.ReadAllText(settings), StringComparison.Ordinal);
        await AssertClaudioUntouched();
    }

    [Fact]
    public async Task A_storage_kind_seeds_the_player_s_own_storage_but_not_the_saves()
    {
        Use(LoadConfig("ppsspp"));
        // PPSSPP's own memory stick: beside the program on Windows (no installed.txt), $XDG_CONFIG_HOME/ppsspp elsewhere.
        var memstick = OperatingSystem.IsWindows() ? "Emulators/Fake/memstick" : "roaming/ppsspp";
        _dir.File($"{memstick}/PSP/SYSTEM/ppsspp.ini", "settings");
        _dir.File($"{memstick}/PSP/SAVEDATA/ULES00001/DATA.BIN", "Claudio's save");

        await LaunchAsAnna();

        Assert.Equal($"--memstick={FolderOf("anna")}", FakeEmulator.ReadLog(Log).Args[0]);
        Assert.False(File.Exists(_dir.Combine("Emulators", "Fake", "installed.txt")));
        Assert.True(File.Exists(Path.Combine(FolderOf("anna"), "PSP", "SYSTEM", "ppsspp.ini")));
        Assert.False(Directory.Exists(Path.Combine(FolderOf("anna"), "PSP", "SAVEDATA")));
        Assert.True(File.Exists(Path.Combine(FolderOf("anna"), ProfileSaves.SeededMarker)));
        await AssertClaudioUntouched();
    }

    [Fact]
    public async Task Flathub_s_PPSSPP_is_started_through_flatpak_run_with_the_player_s_folder()
    {
        _exe = FakeEmulator.InstallAt(_dir.Combine("flatpak", "exports", "bin"), "org.ppsspp.PPSSPP");
        var runner = new PlanRunner();
        var launcher = NewLauncher(LoadConfig("ppsspp"), runner);

        await LaunchAsAnna(launcher: launcher);

        var folder = FolderOf("anna");
        Assert.Equal("flatpak", Path.GetFileNameWithoutExtension(runner.Started!.Executable));
        Assert.Equal(["run", $"--filesystem={folder}", "org.ppsspp.PPSSPP", $"--memstick={folder}", $"--fake-log={Log}"], runner.Started.Arguments.Take(5));
        Assert.EndsWith("Sonic.md", runner.Started.Arguments[^1], StringComparison.Ordinal);
    }

    /// <summary>Keeps the plan it's asked to start, then reports a normal end, as <see cref="GameRunner"/> does.</summary>
    private sealed class PlanRunner : IProcessRunner
    {
        public LaunchPlan? Started { get; private set; }

        public IRunningProcess Start(LaunchPlan plan)
        {
            Started = plan;
            return new GameRunner(() => { }).Start(plan);
        }
    }

    [Fact]
    public async Task PCSX2_s_cards_are_the_player_s()
    {
        Use(LoadConfig("pcsx2"));
        var ini = _dir.File("Emulators/Fake/inis/PCSX2.ini", "[MemoryCards]\nSlot1_Filename = Mcd001.ps2\n");
        _dir.File("Emulators/Fake/portable.ini");
        _launcher.MemoryCards = new MemoryCards(_library);
        string? during = null;
        _launcher.Starting += (_, _) => during = File.ReadAllText(ini);

        await LaunchAsAnna();

        Assert.Contains("Slot1_Filename=Folder1.ps2", during, StringComparison.Ordinal);
        Assert.Contains($"MemoryCards={FolderOf("anna")}", during, StringComparison.Ordinal);
        Assert.True(Directory.Exists(Path.Combine(FolderOf("anna"), "Folder1.ps2")));
        await AssertClaudioUntouched();
    }

    /// <summary>The PC game saves in AppData's Lighthouse/Saves, as its options say; Claudio's save is there.</summary>
    private async Task<(PcSaves Saves, string Live)> PcGame()
    {
        var roots = new SaveRoots(_dir.Combine("home"), _dir.Combine("home", "AppData", "Roaming"), _dir.Combine("home", "AppData", "Local"),
            _dir.Combine("home", "Documents"), string.Empty, string.Empty, string.Empty, _dir.Combine("home", ".local", "share"),
            _dir.Combine("home", ".config"), "claudio");
        var live = Path.Combine(roots.AppData, "Lighthouse", "Saves");
        var pcSaves = new PcSaves(_library, new SaveLocations(null, null, roots));
        await pcSaves.SetSettingsAsync(_pcKey, new GameSaveSettings([SavePaths.Placeholderise(live, folder: true, roots)], null, false), Ct);
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "Claudio's");
        return (pcSaves, live);
    }

    [Fact]
    public async Task Without_profiles_a_PC_game_s_folders_are_left_as_they_are()
    {
        Use(LoadConfig("mame", current: null));
        var (pcSaves, live) = await PcGame();
        var launcher = NewLauncher(_launcher.Config, new GameRunner(() => { }));
        launcher.PcSaves = pcSaves;

        await launcher.LaunchAsync((await _library.GetGameAsync(_pcKey, Ct))!, null, Ct);

        Assert.Equal(["slot1.sav"], Directory.GetFiles(live).Select(Path.GetFileName));
        Assert.False(Directory.Exists(_dir.Combine("data", "saves")));
    }

    [Fact]
    public async Task A_PC_game_s_folders_get_the_player_s_saves_and_its_copy_gets_them_back_after()
    {
        var (pcSaves, live) = await PcGame();

        // The game finds the folders empty (Anna's first time) and saves into them.
        string[]? found = null;
        var runner = new GameRunner(() =>
        {
            found = Directory.GetFiles(live);
            File.WriteAllText(Path.Combine(live, "slot2.sav"), "Anna's");
        });
        var launcher = NewLauncher(_launcher.Config, runner);
        launcher.PcSaves = pcSaves;

        var outcome = await LaunchAsAnna(_pcKey, launcher: launcher);

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Empty(found!);
        Assert.Equal("Claudio's", File.ReadAllText(Path.Combine(FolderOf("claudio", "windows"), "Lighthouse", "Saves", "slot1.sav")));
        Assert.Equal("Anna's", File.ReadAllText(Path.Combine(FolderOf("anna", "windows"), "Lighthouse", "Saves", "slot2.sav")));
        Assert.Equal(1, (await StatsOf("anna", _pcKey))!.PlayCount);
        Assert.Null(await StatsOf("claudio", _pcKey));
        Assert.Equal("claudio", _launcher.Config.Settings.Profiles.Current!.Id);

        // Claudio's next game has his saves back.
        runner.During = () => found = Directory.GetFiles(live).Select(Path.GetFileName).ToArray()!;
        await launcher.LaunchAsync((await _library.GetGameAsync(_pcKey, Ct))!, null, Ct);
        Assert.Equal(["slot1.sav"], found!);
    }

    /// <summary>The config with <paramref name="unmanaged"/>'s saves not managed (P5), and a save root on a drive that isn't there.</summary>
    private static AppConfig Unmanaged(AppConfig config, string saveRoot, params string[] unmanaged)
    {
        var profiles = config.Settings.Profiles;
        List<Profile> list = [.. profiles.List.Select(p => p with { ManageSaves = !unmanaged.Contains(p.Id) })];
        return config with { Settings = config.Settings with { Profiles = profiles with { List = list, Current = list[0], SaveRoot = saveRoot } } };
    }

    [Theory]
    [InlineData("mame")]
    [InlineData("eden")]
    [InlineData("pcsx2")]
    [InlineData("retroarch")]
    [InlineData("cemu")]
    public async Task A_player_whose_saves_aren_t_managed_gets_the_emulator_s_own_folders_and_a_play_of_their_own(string kind)
    {
        Use(Unmanaged(LoadConfig(kind), _dir.Combine("unplugged"), "anna"));
        _launcher.MemoryCards = new MemoryCards(_library);
        LaunchStartingEventArgs? starting = null;
        _launcher.Starting += (_, e) => starting = e;

        var outcome = await LaunchAsAnna();

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Equal(2, outcome.Plan!.Arguments.Count);
        Assert.Null(starting!.SaveFolder);
        Assert.Contains("aren't managed", starting.SavesShared, StringComparison.Ordinal);
        Assert.False(Directory.Exists(_dir.Combine("unplugged")));
        Assert.False(Directory.Exists(_dir.Combine("data", "saves")));
        Assert.Equal(1, (await StatsOf("anna"))!.PlayCount);

        // Claudio's still are, so a save root that isn't there stops his.
        var claudio = await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, Ct);
        Assert.Equal(LaunchFailure.MissingFile, claudio.Failure);
    }

    [Fact]
    public async Task A_PC_game_s_saves_are_put_away_for_a_player_whose_own_aren_t_managed_only_when_they_re_a_managed_player_s()
    {
        var (pcSaves, live) = await PcGame();
        var runner = new GameRunner(() => File.WriteAllText(Path.Combine(live, "slot2.sav"), "Anna's"));

        // Nobody's saves are managed: the folders are left alone, though the save root isn't there.
        Use(Unmanaged(LoadConfig("mame"), _dir.Combine("unplugged"), "anna", "claudio"));
        var launcher = NewLauncher(_launcher.Config, new GameRunner(() => { }));
        launcher.PcSaves = pcSaves;
        Assert.Equal(LaunchStatus.Exited, (await LaunchAsAnna(_pcKey, launcher: launcher)).Status);
        Assert.Equal(["slot1.sav"], Directory.GetFiles(live).Select(Path.GetFileName));

        // Claudio's are, and are in the folders: without the save root, Anna's game would save over them.
        Use(Unmanaged(LoadConfig("mame"), _dir.Combine("unplugged"), "anna"));
        launcher = NewLauncher(_launcher.Config, runner);
        launcher.PcSaves = pcSaves;
        Assert.Equal(LaunchFailure.Saves, (await LaunchAsAnna(_pcKey, launcher: launcher)).Failure);
        Assert.Equal(["slot1.sav"], Directory.GetFiles(live).Select(Path.GetFileName));

        // With it, his are put away; hers stay in the folders after her game, not copied.
        Directory.CreateDirectory(_dir.Combine("unplugged"));
        Assert.Equal(LaunchStatus.Exited, (await LaunchAsAnna(_pcKey, launcher: launcher)).Status);
        Assert.Equal("Claudio's", File.ReadAllText(_dir.Combine("unplugged", "claudio", "windows", "Lighthouse", "Saves", "slot1.sav")));
        Assert.Equal(["slot2.sav"], Directory.GetFiles(live).Select(Path.GetFileName));
        Assert.False(Directory.Exists(_dir.Combine("unplugged", "anna")));
    }

    [Fact]
    public async Task A_profile_removed_since_it_was_chosen_starts_nothing()
    {
        // Anna was chosen in the picker, then removed (from another screen) before the launch.
        var anna = Anna;
        var config = LoadConfig("mame");
        var profiles = config.Settings.Profiles;
        Use(config with { Settings = config.Settings with { Profiles = profiles with { List = [.. profiles.List.Where(p => p.Id != "anna")] } } });

        var outcome = await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, null, anna, null, Ct);

        Assert.Equal(LaunchFailure.Config, outcome.Failure);
        Assert.Contains("Anna isn't a profile any more", outcome.Reason, StringComparison.Ordinal);
        Assert.False(File.Exists(Log));
        Assert.False(Directory.Exists(FolderOf("anna")));
        Assert.Equal(0, SessionsOf("anna"));
        await AssertClaudioUntouched();
    }

    [Fact]
    public async Task A_launch_that_fails_before_the_start_leaves_everything_as_it_was()
    {
        File.Delete(_dir.Combine("ROMs", "megadrive", "Sonic.md"));

        var outcome = await LaunchAsAnna();

        Assert.Equal(LaunchFailure.MissingFile, outcome.Failure);
        Assert.Null(await StatsOf("anna"));
        await AssertClaudioUntouched();
    }

    [Fact]
    public async Task A_game_that_quits_at_once_is_the_player_s_session_but_not_a_play()
    {
        Use(LoadConfig("mame", "'--fake-exit=3', "));

        var outcome = await LaunchAsAnna();

        Assert.Equal(LaunchFailure.QuickExit, outcome.Failure);
        Assert.Equal(1, SessionsOf("anna"));
        Assert.Null(await StatsOf("anna"));
        await AssertClaudioUntouched();
    }

    [Fact]
    public async Task A_cancelled_game_is_still_the_player_s()
    {
        Use(LoadConfig("mame", "'--fake-sleep=30000', "));
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(Ct);
        _launcher.Running += (_, _) => cancel.Cancel();

        var outcome = await LaunchAsAnna(cancellationToken: cancel.Token);

        Assert.True(outcome.Terminated);
        Assert.Equal(1, SessionsOf("anna"));
        await AssertClaudioUntouched();
    }
}

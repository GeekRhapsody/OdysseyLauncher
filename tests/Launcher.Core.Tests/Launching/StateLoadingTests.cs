using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>A game started from one of its savestates (A5 Profiles, "Savestate picker"): each emulator's option, and RetroArch's own settings put back, launched end to end.</summary>
public sealed class StateLoadingTests : IAsyncLifetime
{
    private const string OwnConfig = "savestate_auto_load = \"false\"\nstate_slot = \"1\"\ncheevos_hardcore_mode_enable = \"true\"\n";

    private readonly TempDir _dir = new();
    private LibraryService _library = null!;
    private LaunchService _launcher = null!;
    private string _exe = null!;
    private string _main = null!;
    private GameKey _key;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Log => _dir.Combine("fake-log.json");

    private string DataDir => _dir.Combine("data");

    private string Rom => _dir.Combine("ROMs", "psp", "Lumines.iso");

    private string Folder => _dir.Combine("data", "saves", "claudio", "psp");

    private string SavesAppend => Path.Combine(DataDir, "profiles", ProfileSaves.RetroArchAppendFile);

    /// <summary>RetroArch loads no state in hardcore mode, so that's off for the launch (LaunchAchievementsTests).</summary>
    private string HardcoreAppend => Path.Combine(DataDir, "profiles", LaunchAchievements.AppendFile);

    private string StateAppend => Path.Combine(DataDir, "profiles", StateLoading.AppendFile);

    public async ValueTask InitializeAsync()
    {
        _exe = FakeEmulator.InstallAt(_dir.Combine("Emulators", "Fake"));
        _main = _dir.File("Emulators/Fake/retroarch.cfg", OwnConfig);
        _dir.File("ROMs/psp/Lumines.iso", "rom");
        _key = new GameKey("psp", "lumines.iso");
        var config = Load("retroarch");
        _library = await LibraryService.OpenAsync(config, DataDir, null, Ct);
        await _library.RescanAsync("psp", null, Ct);
        _launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), _library)
        {
            DataDir = DataDir,
            ApplicationData = _dir.Combine("roaming"),
            HomeDir = _dir.Path,
        };
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private AppConfig Load(string saves)
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[profiles]\ncurrent = \"claudio\"\n[profiles.claudio]\nname = \"Claudio\"\n"),
            Systems = new ConfigFile("systems.toml", "[systems.psp]\nemulator = \"fake\"\n"),
            Emulators = new ConfigFile("emulators.toml", $"""
                [emulators.fake]
                name = "Fake Emu"
                executable = '{_exe}'
                args = ['--fake-log={Template.Escape(Log)}', "--", "{"{rom}"}"]
                saves = "{saves}"
                """),
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
        return result.Config;
    }

    private async Task<string[]> LaunchArgs(string saves, SyncedSave state)
    {
        _launcher.Config = _library.Config = Load(saves);
        var outcome = await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, null, null, state, Ct);
        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Null(outcome.SavesProblem);
        return FakeEmulator.ReadLog(Log).Args;
    }

    [Fact]
    public async Task RetroArch_loads_a_slot_by_its_number_and_keeps_the_player_s_current_slot()
    {
        // RetroArch saves its settings on exit, the slot it was given with them.
        _launcher.Starting += (_, _) => File.WriteAllText(_main, OwnConfig.Replace("\"1\"", "\"3\"", StringComparison.Ordinal).Replace("\"true\"", "\"false\"", StringComparison.Ordinal));

        var args = await LaunchArgs("retroarch", SyncedStates.ForSlot(Rom, "3")!);

        Assert.Equal([$"--appendconfig={SavesAppend}|{HardcoreAppend}", "--entryslot=3", $"--fake-log={Log}", "--", Rom], args);
        Assert.Equal(OwnConfig, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task RetroArch_s_auto_state_is_loaded_by_its_own_setting_for_the_launch_alone()
    {
        _launcher.Starting += (_, _) => File.WriteAllText(_main, OwnConfig.Replace("\"false\"", "\"true\"", StringComparison.Ordinal));

        var args = await LaunchArgs("retroarch", SyncedStates.ForSlot(Rom, "auto")!);

        Assert.Equal([$"--appendconfig={SavesAppend}|{StateAppend}|{HardcoreAppend}", $"--fake-log={Log}", "--", Rom], args);
        Assert.Equal("savestate_auto_load = \"true\"\n", await File.ReadAllTextAsync(StateAppend, Ct));
        Assert.Equal(OwnConfig, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task PCSX2_is_given_the_state_s_file_before_the_disc()
    {
        var args = await LaunchArgs("pcsx2", SyncedStates.ForPcsx2Slot("auto", "SLUS-20946 (1A2B3C4D).resume.p2s")!);

        Assert.Equal(["-statefile", Path.Combine(Folder, "states", "SLUS-20946 (1A2B3C4D).resume.p2s"), $"--fake-log={Log}", "--", Rom], args);
    }

    [Fact]
    public async Task PPSSPP_is_given_the_state_s_file()
    {
        var state = SyncedStates.ForPpssppSlot(Folder, "2", "ULUS10041_1.00_2.ppst")!;

        var args = await LaunchArgs("ppsspp", state);

        Assert.Equal([$"--memstick={Folder}", "--disable-config-bool=AchievementsChallengeMode", $"--state={Path.GetFullPath(Path.Combine(Folder, state.Paths[0]))}", $"--fake-log={Log}", "--", Rom], args);
    }
}

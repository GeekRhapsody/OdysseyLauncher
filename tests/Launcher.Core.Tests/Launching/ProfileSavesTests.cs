using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Scanning;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>A profile's saves (A5 Profiles): each kind's options, the guarded config keys, and a launch end to end.</summary>
public sealed class ProfileSavesTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 3, 10, 0, 0, TimeSpan.Zero));
    private LibraryService _library = null!;
    private LaunchService _launcher = null!;
    private string _exe = null!;
    private GameKey _key;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Log => _dir.Combine("fake-log.json");

    private string DataDir => _dir.Combine("data");

    public async ValueTask InitializeAsync()
    {
        _exe = FakeEmulator.InstallAt(_dir.Combine("Emulators", "Fake"));
        _dir.File("ROMs/megadrive/Sonic.md", "rom");
        _key = new GameKey("megadrive", "sonic.md");
        var config = LoadConfig("mame");
        _library = await LibraryService.OpenAsync(config, DataDir, _clock, Ct);
        await _library.RescanAsync("megadrive", null, Ct);
        _launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), _library, _clock)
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

    /// <param name="saves">The fake profile's <c>saves</c> kind.</param>
    /// <param name="profiles">Whether there are profiles (Claudio's current).</param>
    /// <param name="saveRoot">settings.toml's <c>save_root</c>, if any.</param>
    /// <param name="system">More of the Mega Drive's keys in systems.toml.</param>
    private AppConfig LoadConfig(string saves, bool profiles = true, string? saveRoot = null, string system = "")
    {
        var profileSettings = !profiles ? string.Empty
            : $"[profiles]\ncurrent = \"claudio\"\n{(saveRoot is null ? string.Empty : $"save_root = '{saveRoot}'\n")}\n[profiles.claudio]\nname = \"Claudio\"\n";
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n\n{profileSettings}"),
            Systems = new ConfigFile("systems.toml", $"[systems.megadrive]\nemulator = \"fake\"\n{system}"),
            Emulators = new ConfigFile("emulators.toml", $"""
                [emulators.fake]
                name = "Fake Emu"
                executable = '{_exe}'
                args = ['--fake-log={Template.Escape(Log)}', "{"{rom}"}"]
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

    private async Task<LaunchOutcome> Launch() =>
        await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, Ct);

    private string Folder => _dir.Combine("data", "saves", "claudio", "megadrive");

    [Fact]
    public async Task A_launch_puts_the_options_before_the_profile_s_own_and_makes_the_folders()
    {
        var outcome = await Launch();

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Equal(
            ["-nvram_directory", Path.Combine(Folder, "nvram"), "-state_directory", Path.Combine(Folder, "states"),
             "-diff_directory", Path.Combine(Folder, "diff"), $"--fake-log={Log}", _dir.Combine("ROMs", "megadrive", "Sonic.md")],
            FakeEmulator.ReadLog(Log).Args);
        Assert.True(Directory.Exists(Path.Combine(Folder, "nvram")));
    }

    [Fact]
    public async Task Without_profiles_the_emulator_keeps_its_own_folders()
    {
        Use(LoadConfig("mame", profiles: false));

        await Launch();

        Assert.Equal([$"--fake-log={Log}", _dir.Combine("ROMs", "megadrive", "Sonic.md")], FakeEmulator.ReadLog(Log).Args);
        Assert.False(Directory.Exists(_dir.Combine("data", "saves")));
    }

    [Fact]
    public async Task A_save_root_that_isn_t_there_stops_the_launch()
    {
        Use(LoadConfig("mame", saveRoot: _dir.Combine("NAS", "saves")));

        var outcome = await Launch();

        Assert.Equal(LaunchFailure.MissingFile, outcome.Failure);
        Assert.Contains("isn't there", outcome.Reason, StringComparison.Ordinal);
        Assert.False(File.Exists(Log));
    }

    [Fact]
    public async Task RetroArch_gets_an_appended_config_and_its_own_config_is_put_back_after_the_game()
    {
        Use(LoadConfig("retroarch"));
        var main = _dir.File("Emulators/Fake/retroarch.cfg", "video_fullscreen = \"true\"\nsavefile_directory = \":\\saves\"\n");

        // RetroArch saves its settings on exit, the appended ones with them.
        _launcher.Starting += (_, _) => File.WriteAllText(main,
            $"video_fullscreen = \"true\"\nsavefile_directory = \"{Folder}\"\nsavestate_directory = \"{Folder}\"\n");
        var outcome = await Launch();

        Assert.Null(outcome.SavesProblem);
        var append = Path.Combine(DataDir, "profiles", ProfileSaves.RetroArchAppendFile);
        Assert.Equal($"--appendconfig={append}", FakeEmulator.ReadLog(Log).Args[0]);
        Assert.Contains($"savefile_directory = \"{Folder}\"", File.ReadAllText(append), StringComparison.Ordinal);
        Assert.Contains($"savestate_directory = \"{Folder}\"", File.ReadAllText(append), StringComparison.Ordinal);
        Assert.False(Directory.Exists(Path.Combine(Folder, "states")));
        Assert.Contains("savefiles_in_content_dir = \"false\"", File.ReadAllText(append), StringComparison.Ordinal);
        Assert.Contains("sort_savefiles_enable = \"false\"", File.ReadAllText(append), StringComparison.Ordinal);
        Assert.Contains("sort_savestates_enable = \"false\"", File.ReadAllText(append), StringComparison.Ordinal);
        Assert.Equal("video_fullscreen = \"true\"\nsavefile_directory = \":\\saves\"\n", File.ReadAllText(main));
    }

    [Fact]
    public void Dolphin_s_options_are_for_this_run_only()
    {
        var setup = ProfileSaves.Prepare(ProfileSaves.Dolphin, Context());

        Assert.Empty(setup.Guards);
        Assert.Equal(
        [
            "-C", $"Dolphin.Core.GCIFolderAPathOverride={Path.Combine(Folder, "Card A")}",
            "-C", $"Dolphin.Core.GCIFolderBPathOverride={Path.Combine(Folder, "Card B")}",
            "-C", $"Dolphin.Core.MemcardAPath={Path.Combine(Folder, "MemoryCardA.raw")}",
            "-C", $"Dolphin.Core.MemcardBPath={Path.Combine(Folder, "MemoryCardB.raw")}",
            "-C", $"Dolphin.General.NANDRootPath={Path.Combine(Folder, "nand")}",
        ], setup.Arguments);
    }

    [Fact]
    public void Mednafen_s_config_is_guarded()
    {
        var setup = ProfileSaves.Prepare(ProfileSaves.Mednafen, Context());

        Assert.Equal(["-filesys.path_sav", Folder, "-filesys.path_state", Path.Combine(Folder, "states")], setup.Arguments);
        var guard = Assert.Single(setup.Guards);
        Assert.EndsWith("mednafen.cfg", guard.File, StringComparison.Ordinal);
    }

    [Fact]
    public void A_guard_puts_back_changed_keys_removes_new_ones_and_leaves_the_rest()
    {
        var file = _dir.File("emu.cfg", "a = \"1\"\r\nkeep me\r\nb \"2\"\r\n");
        var guard = ConfigGuard.Record(file, ["a", "b", "c"]);
        Assert.False(guard.Restore());

        File.WriteAllText(file, "a = \"changed\"\r\nkeep me\r\nnew line\r\nc = \"added\"\r\n");

        Assert.True(guard.Restore());
        Assert.Equal("a = \"1\"\r\nkeep me\r\nnew line\r\nb \"2\"\r\n", File.ReadAllText(file));
    }

    [Fact]
    public void A_guarded_file_that_didn_t_exist_loses_only_the_guarded_keys()
    {
        var file = _dir.Combine("made.cfg");
        var guard = ConfigGuard.Record(file, ["savefile_directory"]);
        File.WriteAllText(file, "savefile_directory = \"x\"\nother = \"y\"\n");

        guard.Restore();

        Assert.Equal("other = \"y\"\n", File.ReadAllText(file));
    }

    [Fact]
    public void An_unknown_saves_kind_is_a_warning_and_ignored()
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Emulators = new ConfigFile("emulators.toml", $"[emulators.fake]\nname = \"Fake\"\nexecutable = '{_exe}'\nsaves = \"pcsx3\"\n"),
            FileExists = null,
        });

        var warning = Assert.Single(result.Diagnostics, d => d.Key == "emulators.fake.saves");
        Assert.Equal(Severity.Warning, warning.Severity);
        Assert.Null(result.Config.Emulators["fake"].Saves);
    }

    [Fact]
    public void RetroArch_s_saves_are_found_by_the_game_s_name_and_copied_flat_without_replacing_any()
    {
        _dir.File("Emulators/Fake/retroarch.cfg", """
            savefile_directory = ":\saves"
            savestate_directory = ":\states"

            """);
        var old = new DateTime(2026, 1, 1, 0, 0, 0, DateTimeKind.Utc);
        _dir.File("Emulators/Fake/saves/Sonic.srm", "older, from before sorting", old);
        var sorted = _dir.File("Emulators/Fake/saves/Genesis Plus GX/Sonic.srm", "newer, sorted by core", old.AddDays(1));
        var rtc = _dir.File("Emulators/Fake/saves/Genesis Plus GX/Sonic.rtc", "clock");
        _dir.File("Emulators/Fake/saves/Sonic 2.srm", "not this game's");
        var state = _dir.File("Emulators/Fake/states/Genesis Plus GX/Sonic.state1", "state");
        var thumbnail = _dir.File("Emulators/Fake/states/Sonic.state1.png", "thumbnail");
        var rom = _dir.Combine("ROMs", "megadrive", "Sonic.md");

        var copies = ExistingSaves.Find(ProfileSaves.RetroArch, Context(), "megadrive", [rom]);

        SaveCopy[] expected =
        [
            new(sorted, Path.Combine(Folder, "Sonic.srm")),
            new(rtc, Path.Combine(Folder, "Sonic.rtc")),
            new(state, Path.Combine(Folder, "Sonic.state1")),
            new(thumbnail, Path.Combine(Folder, "Sonic.state1.png")),
        ];
        Assert.Equal(expected.OrderBy(c => c.To, StringComparer.Ordinal), copies.OrderBy(c => c.To, StringComparer.Ordinal));

        _dir.File("data/saves/claudio/megadrive/Sonic.rtc", "the profile's own");
        Assert.Equal(3, ExistingSaves.Copy(copies, Ct));
        Assert.Equal("newer, sorted by core", File.ReadAllText(Path.Combine(Folder, "Sonic.srm")));
        Assert.Equal("the profile's own", File.ReadAllText(Path.Combine(Folder, "Sonic.rtc")));
        Assert.False(Directory.Exists(Path.Combine(Folder, "Genesis Plus GX")));
        Assert.True(File.Exists(sorted));
    }

    [Fact]
    public void RetroArch_saves_kept_in_the_game_s_folder_are_found_there_but_not_the_game()
    {
        _dir.File("Emulators/Fake/retroarch.cfg", """
            savefile_directory = ":\saves"
            savefiles_in_content_dir = "true"

            """);
        var srm = _dir.File("ROMs/megadrive/Sonic.srm", "save");
        _dir.File("ROMs/megadrive/Sonic.cue", "the game");

        var copies = ExistingSaves.Find(ProfileSaves.RetroArch, Context(), "megadrive", [_dir.Combine("ROMs", "megadrive", "Sonic.md")]);

        Assert.Equal([new SaveCopy(srm, Path.Combine(Folder, "Sonic.srm"))], copies);
    }

    [Fact]
    public async Task PCSX2_gets_the_folder_cards_or_the_game_s_own_named_after_its_file_and_its_slots_back_after()
    {
        var ini = _dir.File("Emulators/Fake/inis/PCSX2.ini", "[MemoryCards]\nSlot1_Filename = Mcd001.ps2\n");
        _dir.File("Emulators/Fake/portable.ini");
        _launcher.MemoryCards = new MemoryCards(_library);
        string? during = null;
        _launcher.Starting += (_, _) => during = File.ReadAllText(ini);

        Use(LoadConfig("pcsx2"));
        await Launch();
        Assert.Contains("Slot1_Filename=Folder1.ps2", during, StringComparison.Ordinal);
        Assert.True(Directory.Exists(Path.Combine(Folder, "Folder2.ps2")));

        Use(LoadConfig("pcsx2", system: "memory_card = \"file\"\n"));
        await _library.SetTitleOverrideAsync(_key, "Sonic the Hedgehog", Ct);
        await Launch();
        Assert.Contains("Slot1_Filename=Sonic.ps2", during, StringComparison.Ordinal);
        Assert.Contains("Slot2_Enable=false", during, StringComparison.Ordinal);

        Assert.Contains("Slot1_Filename = Mcd001.ps2\n", File.ReadAllText(ini), StringComparison.Ordinal);
        Assert.DoesNotContain("Slot2", File.ReadAllText(ini), StringComparison.Ordinal);
    }

    [Fact]
    public void MAME_s_saves_are_each_game_s_set_folder()
    {
        var home = OperatingSystem.IsWindows() ? "Emulators/Fake" : ".mame";
        _dir.File($"{home}/mame.ini", "nvram_directory    mynvram");
        var nvram = _dir.File($"{home}/mynvram/sonic/eeprom", "nv");
        var state = _dir.File($"{home}/sta/sonic/1.sta", "st");
        _dir.File($"{home}/sta/other/1.sta", "not ours");

        var copies = ExistingSaves.Find(ProfileSaves.Mame, Context(), "megadrive", [_dir.Combine("ROMs", "arcade", "sonic.zip")]);

        Assert.Equal(
            [new SaveCopy(nvram, Path.Combine(Folder, "nvram", "sonic", "eeprom")), new SaveCopy(state, Path.Combine(Folder, "states", "sonic", "1.sta"))],
            copies);
    }

    private SaveContext Context() => new(Folder, _exe, DataDir, _dir.Combine("roaming"), _dir.Path);
}

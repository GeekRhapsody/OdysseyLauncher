using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// The RetroAchievements account an emulator plays with (A5, "RetroAchievements"): the player's for the launch, the
/// emulator's own before and after, launched end to end. The fake emulator doesn't write its config, so each test does it for it.
/// </summary>
public sealed class LaunchAchievementsTests : IAsyncLifetime
{
    private const string AnaToken = "anaToken0123456789";
    private const string Own = "video_driver = \"d3d11\"\ncheevos_enable = \"true\"\ncheevos_username = \"Owner\"\ncheevos_password = \"\"\ncheevos_token = \"ownToken\"\n";
    private const string AsAna = "cheevos_enable = \"true\"\ncheevos_username = \"AnaPlays\"\ncheevos_password = \"\"\ncheevos_token = \"anaToken0123456789\"\n";

    private readonly TempDir _dir = new();
    private readonly List<LaunchStartingEventArgs> _started = [];
    private LibraryService _library = null!;
    private LaunchService _launcher = null!;
    private string _exe = null!;
    private string _main = null!;
    private GameKey _key;
    private string? _appended;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Profiles => _dir.Combine("data", "profiles");

    private string Append => Path.Combine(Profiles, LaunchAchievements.AppendFile);

    private string Original => Path.Combine(Profiles, LaunchAchievements.OriginalFile);

    private string Keychain => _dir.Combine("Emulators", "Fake", LaunchAchievements.KeychainFile);

    private string Log => _dir.Combine("fake-log.json");

    public async ValueTask InitializeAsync()
    {
        _exe = FakeEmulator.InstallAt(_dir.Combine("Emulators", "Fake"));
        _main = _dir.File("Emulators/Fake/retroarch.cfg", Own);
        _dir.File("ROMs/megadrive/Sonic.md", "rom");
        _key = new GameKey("megadrive", "sonic.md");
        var config = Load("ana");
        _library = await LibraryService.OpenAsync(config, _dir.Combine("data"), null, Ct);
        await _library.RescanAsync("megadrive", null, Ct);
        _launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), _library)
        {
            DataDir = _dir.Combine("data"),
            ApplicationData = _dir.Combine("roaming"),
            HomeDir = _dir.Path,
            RetroAchievementsToken = id => id == "ana" ? AnaToken : null,
        };
        _launcher.Starting += (_, e) =>
        {
            _started.Add(e);
            _appended = File.Exists(Append) ? File.ReadAllText(Append) : null;
        };
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    /// <summary>Ana is signed in unless <paramref name="signedIn"/> is false; Ben only shows his progress; Cat has no account.</summary>
    private AppConfig Load(string current, bool signedIn = true, string saves = "retroarch")
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"""
                [paths]
                rom_root = '{_dir.Combine("ROMs")}'
                [profiles]
                current = "{current}"
                [profiles.ana]
                retroachievements = "AnaPlays"
                manage_saves = false
                [profiles.ben]
                retroachievements = "BenPlays"
                [profiles.cat]
                name = "Cat"
                """),
            Systems = new ConfigFile("systems.toml", "[systems.megadrive]\nemulator = \"fake\"\n"),
            Emulators = new ConfigFile("emulators.toml", $"""
                [emulators.fake]
                name = "Fake Emu"
                executable = '{_exe}'
                args = ['--fake-log={Template.Escape(Log)}', "--", "{"{rom}"}"]
                saves = "{saves}"
                """),
            SignedIn = id => signedIn && id == "ana",
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
        return result.Config;
    }

    private async Task<LaunchOutcome> LaunchAsync(AppConfig config, Profile? player = null, SyncedSave? state = null)
    {
        _launcher.Config = _library.Config = config;
        var outcome = await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, null, player, state, Ct);
        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        return outcome;
    }

    /// <summary>RetroArch saves its settings on exit, this launch's account with them.</summary>
    private void SavesOnExit(string config) => _launcher.Starting += (_, _) => File.WriteAllText(_main, config);

    [Fact]
    public async Task The_player_s_account_is_passed_for_the_launch_alone_and_leaves_nothing_behind()
    {
        SavesOnExit("video_driver = \"d3d11\"\n" + AsAna);

        var outcome = await LaunchAsync(Load("ana"));

        // Ana's saves aren't managed: the account doesn't depend on them.
        Assert.Equal(AsAna, _appended);
        Assert.Equal($"--appendconfig={Append}", FakeEmulator.ReadLog(Log).Args[0]);
        Assert.Null(outcome.SavesProblem);
        Assert.Equal(Own, await File.ReadAllTextAsync(_main, Ct));
        Assert.False(File.Exists(Append));
        Assert.False(File.Exists(Original));
        Assert.Equal("as AnaPlays", _started[0].Achievements);
        Assert.DoesNotContain(FakeEmulator.ReadLog(Log).Args, a => a.Contains(AnaToken, StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("ben")]
    [InlineData("cat")]
    public async Task A_player_who_isn_t_signed_in_plays_with_achievements_off(string player)
    {
        await LaunchAsync(Load(player));

        Assert.Equal("cheevos_enable = \"false\"\n", _appended);
        Assert.StartsWith("off: ", _started[0].Achievements, StringComparison.Ordinal);
        Assert.Equal(Own, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task Playing_one_game_as_someone_else_uses_their_account()
    {
        var config = Load("cat");

        await LaunchAsync(config, config.Settings.Profiles.List[0]);

        Assert.Equal(AsAna, _appended);
    }

    [Theory]
    [InlineData(false, "retroarch")]
    [InlineData(true, "mednafen")]
    public async Task RetroArch_s_own_account_is_left_alone_while_no_one_is_signed_in_and_other_emulators_always(bool signedIn, string saves)
    {
        await LaunchAsync(Load("ana", signedIn, saves));

        Assert.Null(_appended);
        Assert.Null(_started[0].Achievements);
        Assert.Equal(Own, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task The_next_RetroArch_s_own_file_is_put_back_and_its_other_secrets_kept()
    {
        // It moves every credential there as it first saves: the account goes, the other isn't the launcher's to touch.
        _launcher.Starting += (_, _) =>
        {
            File.WriteAllText(_main, "video_driver = \"d3d11\"\ncheevos_enable = \"true\"\n");
            File.WriteAllText(Keychain, "keychain_version = \"1\"\ncheevos_username = \"sealed:a\"\ncheevos_password = \"\"\ncheevos_token = \"sealed:b\"\nwebdav_password = \"sealed:c\"\n");
        };

        await LaunchAsync(Load("ana"));

        Assert.Equal("keychain_version = \"1\"\nwebdav_password = \"sealed:c\"\n", await File.ReadAllTextAsync(Keychain, Ct));
        Assert.Equal(Own.Split('\n').Order(), (await File.ReadAllTextAsync(_main, Ct)).Split('\n').Order());
    }

    [Fact]
    public async Task What_a_closed_launcher_left_is_put_back_at_the_next_launch_whoever_plays()
    {
        // Ana's launch never ended: RetroArch saved her account, and the launcher was gone.
        var context = new SaveContext(string.Empty, _exe, _dir.Combine("data"), _dir.Combine("roaming"), _dir.Path);
        LaunchAchievements.Prepare("retroarch", new AchievementChange(true, new RaSignIn("AnaPlays", AnaToken), false), context);
        await File.WriteAllTextAsync(_main, "video_driver = \"d3d11\"\n" + AsAna, Ct);
        Assert.True(File.Exists(Append));

        // Even once no one is signed in any more.
        await LaunchAsync(Load("cat", signedIn: false));

        Assert.Equal(Own, await File.ReadAllTextAsync(_main, Ct));
        Assert.False(File.Exists(Append));
        Assert.False(File.Exists(Original));
    }

    [Fact]
    public async Task A_record_cut_short_doesn_t_stop_a_launch()
    {
        _dir.File("data/profiles/" + LaunchAchievements.OriginalFile, "[{\"File\": \"C:/x\", \"Li");

        await LaunchAsync(Load("ana"));

        Assert.Equal(AsAna, _appended);
        Assert.Equal(Own, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task A_config_that_can_t_be_put_back_is_said_and_tried_again_at_the_next_launch()
    {
        if (!OperatingSystem.IsWindows())
        {
            Assert.Skip("Only Windows refuses to write a file another program has open.");
        }

        FileStream? open = null;
        void Hold(object? sender, LaunchStartingEventArgs e)
        {
            File.WriteAllText(_main, "video_driver = \"d3d11\"\n" + AsAna);
            open = new FileStream(_main, FileMode.Open, FileAccess.Read, FileShare.Read);
        }

        _launcher.Starting += Hold;
        var outcome = await LaunchAsync(Load("ana"));
        _launcher.Starting -= Hold;
        await open!.DisposeAsync();

        Assert.Contains("couldn't be put back", outcome.SavesProblem, StringComparison.Ordinal);
        Assert.False(File.Exists(Append));

        await LaunchAsync(Load("cat"));
        Assert.Equal(Own, await File.ReadAllTextAsync(_main, Ct));
    }

    // ---- PCSX2 and Dolphin: in their own settings ------------------------------------------------------

    private const string Pcsx2Own = "[UI]\nSettingsVersion = 1\n\n[Folders]\nBios = bios\n\n[Achievements]\nEnabled = true\nChallengeMode = true\nUsername = Owner\nLoginTimestamp = 5\n";
    private const string Pcsx2OwnSecrets = "[Achievements]\nToken = ownToken\n";
    private const string DolphinOwn = "[Achievements]\nEnabled = False\nHardcoreEnabled = True\nUsername = Owner\nApiToken = ownToken\n";

    /// <summary>The emulator's folder beside the program, as a portable one has it, so no test goes near the user's.</summary>
    private string Settings(string kind, string file, string text)
    {
        _dir.File($"Emulators/Fake/portable.{(kind == "pcsx2" ? "ini" : "txt")}");
        return _dir.File($"Emulators/Fake/{(kind == "pcsx2" ? "inis" : "User/Config")}/{file}", text);
    }

    [Fact]
    public async Task PCSX2_plays_as_the_player_and_both_its_files_are_put_back()
    {
        var ini = Settings("pcsx2", "PCSX2.ini", Pcsx2Own);
        var secrets = Settings("pcsx2", LaunchAchievements.Pcsx2SecretsFile, Pcsx2OwnSecrets);
        string? during = null;
        _launcher.Starting += (_, _) =>
        {
            // PCSX2 moves the token it finds in PCSX2.ini into its secrets as it starts.
            during = File.ReadAllText(ini);
            File.WriteAllText(ini, during.Replace($"Token={AnaToken}\n", string.Empty, StringComparison.Ordinal));
            File.WriteAllText(secrets, Pcsx2OwnSecrets.Replace("ownToken", AnaToken, StringComparison.Ordinal));
        };

        var outcome = await LaunchAsync(Load("ana", saves: "pcsx2"));

        Assert.Equal($"[UI]\nSettingsVersion = 1\n\n[Folders]\nBios = bios\n\n[Achievements]\nEnabled=true\nChallengeMode = true\nUsername=AnaPlays\nLoginTimestamp = 5\nToken={AnaToken}\n", during);
        Assert.Null(outcome.SavesProblem);
        Assert.Equal(Pcsx2Own, await File.ReadAllTextAsync(ini, Ct));
        Assert.Equal(Pcsx2OwnSecrets, await File.ReadAllTextAsync(secrets, Ct));
        Assert.Equal("as AnaPlays", _started[0].Achievements);
        Assert.Null(_appended);
        Assert.DoesNotContain(FakeEmulator.ReadLog(Log).Args, a => a.Contains(AnaToken, StringComparison.Ordinal) || a.Contains("append", StringComparison.Ordinal));
        AssertNoTokenLeft();
    }

    [Fact]
    public async Task Dolphin_plays_as_the_player_and_its_file_is_put_back()
    {
        var ini = Settings("dolphin", "RetroAchievements.ini", DolphinOwn);
        string? during = null;
        _launcher.Starting += (_, _) => during = File.ReadAllText(ini);

        await LaunchAsync(Load("ana", saves: "dolphin"));

        Assert.Equal($"[Achievements]\nEnabled=True\nHardcoreEnabled = True\nUsername=AnaPlays\nApiToken={AnaToken}\n", during);
        Assert.Equal(DolphinOwn, await File.ReadAllTextAsync(ini, Ct));
        AssertNoTokenLeft();
    }

    [Theory]
    [InlineData("pcsx2", "PCSX2.ini", Pcsx2Own, "Enabled=false")]
    [InlineData("dolphin", "RetroAchievements.ini", DolphinOwn, "Enabled=False")]
    public async Task A_player_who_isn_t_signed_in_plays_there_with_achievements_off_too(string kind, string file, string own, string expected)
    {
        var ini = Settings(kind, file, own);
        string? during = null;
        _launcher.Starting += (_, _) => during = File.ReadAllText(ini);

        await LaunchAsync(Load("cat", saves: kind));

        Assert.Contains(expected, during, StringComparison.Ordinal);
        Assert.DoesNotContain(AnaToken, during, StringComparison.Ordinal);
        Assert.Equal(own, await File.ReadAllTextAsync(ini, Ct));
    }

    [Theory]
    [InlineData("pcsx2", "PCSX2.ini")]
    [InlineData("dolphin", "RetroAchievements.ini")]
    public async Task An_emulator_never_run_before_is_left_without_an_account(string kind, string file)
    {
        var ini = Settings(kind, file, string.Empty);
        File.Delete(ini);

        await LaunchAsync(Load("ana", saves: kind));

        Assert.Equal("[Achievements]\n", await File.ReadAllTextAsync(ini, Ct));
        AssertNoTokenLeft();
    }

    [Fact]
    public async Task What_PCSX2_was_left_with_is_put_back_by_the_next_launch_of_any_of_them()
    {
        var ini = Settings("pcsx2", "PCSX2.ini", Pcsx2Own);
        var context = new SaveContext(string.Empty, _exe, _dir.Combine("data"), _dir.Combine("roaming"), _dir.Path);
        LaunchAchievements.Prepare("pcsx2", new AchievementChange(true, new RaSignIn("AnaPlays", AnaToken), true), context);
        Assert.Contains("ChallengeMode=false", await File.ReadAllTextAsync(ini, Ct), StringComparison.Ordinal);

        await LaunchAsync(Load("ana"));

        Assert.Equal(Pcsx2Own, await File.ReadAllTextAsync(ini, Ct));
        AssertNoTokenLeft();
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task A_game_started_from_a_savestate_has_hardcore_mode_off_whoever_is_signed_in(bool signedIn)
    {
        var ini = Settings("pcsx2", "PCSX2.ini", Pcsx2Own);
        string? during = null;
        _launcher.Starting += (_, _) => during = File.ReadAllText(ini);

        await LaunchAsync(Load("ben", signedIn, "pcsx2"), state: SyncedStates.ForPcsx2Slot("1", "SLUS-20946 (1A2B3C4D).01.p2s")!);

        Assert.Contains("ChallengeMode=false", during, StringComparison.Ordinal);
        Assert.Contains(signedIn ? "Enabled=false" : "Enabled = true", during, StringComparison.Ordinal);
        Assert.Equal(Pcsx2Own, await File.ReadAllTextAsync(ini, Ct));

        await LaunchAsync(Load("ben", signedIn), state: SyncedStates.ForSlot(_dir.Combine("ROMs", "megadrive", "Sonic.md"), "3")!);

        Assert.EndsWith("cheevos_hardcore_mode_enable = \"false\"\n", _appended, StringComparison.Ordinal);
        Assert.Equal(Own, await File.ReadAllTextAsync(_main, Ct));
    }

    /// <summary>No file of the launcher's or the emulator's has the player's token once the game has ended: a backup neither.</summary>
    private void AssertNoTokenLeft()
    {
        foreach (var file in new[] { _dir.Combine("data"), _dir.Combine("Emulators") }.SelectMany(f => Directory.EnumerateFiles(f, "*", SearchOption.AllDirectories)))
        {
            if (Path.GetExtension(file) is ".ini" or ".cfg" or ".json" or ".odyssey-backup" or ".odyssey-tmp" or ".saving")
            {
                Assert.DoesNotContain(AnaToken, File.ReadAllText(file), StringComparison.Ordinal);
            }
        }

        Assert.False(File.Exists(Append));
        Assert.False(File.Exists(Original));
    }

    [Fact]
    public void A_sign_in_is_never_written_out_with_its_token() =>
        Assert.DoesNotContain(AnaToken, new RaSignIn("AnaPlays", AnaToken).ToString(), StringComparison.Ordinal);
}

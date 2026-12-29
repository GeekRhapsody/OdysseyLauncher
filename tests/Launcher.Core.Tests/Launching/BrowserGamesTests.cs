using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Scanning;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>Browser Games (A5): the built-in system, <c>{launcher}</c>, each player's own browser folder, and why it couldn't start.</summary>
public sealed class BrowserGamesTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly GameKey _key = new("webgames", "ironbound.url");
    private LibraryService _library = null!;
    private string _exe = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Log => _dir.Combine("fake-log.json");

    private string DataDir => _dir.Combine("data");

    public async ValueTask InitializeAsync()
    {
        _exe = FakeEmulator.InstallAt(_dir.Combine("Fake"));
        _dir.File("ROMs/webgames/Ironbound.url", "[InternetShortcut]\r\nURL=https://example.com/play\r\n");
        _library = await LibraryService.OpenAsync(Load().Config, DataDir, null, Ct);
        await _library.RescanAsync("webgames", null, Ct);
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    /// <summary>The user's files on top of the built-in ones, the browser's program a stand-in's.</summary>
    /// <param name="args">The stand-in's own arguments.</param>
    private ConfigLoadResult Load(string settings = "", string args = "")
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            LauncherDir = _dir.Combine("Odyssey {Launcher}"),
            FileExists = null,
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n{settings}"),
            Emulators = _exe is null ? null : new ConfigFile("emulators.toml", $"""
                [emulators.odyssey-browser]
                executable = '{_exe}'
                args = ['--fake-log={Template.Escape(Log)}', {args}"{"{rom}"}"]
                """),
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
        return result;
    }

    private async Task<LaunchOutcome> Launch(string settings = "", string args = "")
    {
        var launcher = new LaunchService(Load(settings, args).Config, PlatformServices.CreateProcessRunner(), _library) { DataDir = DataDir };
        return await launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, Ct);
    }

    private static string Profiles(string anna = "") => $"[profiles]\ncurrent = \"anna\"\n\n[profiles.anna]\nname = \"Anna\"\n{anna}";

    [Theory]
    [InlineData(BuiltInDefaults.WindowsEmulatorsFileName)]
    [InlineData(BuiltInDefaults.LinuxEmulatorsFileName)]
    public void The_system_is_built_in_and_its_browser_is_beside_the_launcher(string emulators)
    {
        var launcherDir = TestPaths.OnDrive('C', "Odyssey {Launcher}");
        var config = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path, ConfigDir = _dir.Path, LauncherDir = launcherDir, FileExists = null, DefaultEmulators = BuiltInDefaults.Read(emulators),
        }).Config;

        var system = config.FindSystem("webgames")!;
        Assert.Equal([".url"], system.Extensions);
        Assert.Empty(system.IgdbPlatforms ?? []); // two systems with IGDB's 82 would take RomM's Browser platform from flash
        var browser = config.Emulators[system.Emulator];
        Assert.Equal(Path.GetFullPath(Path.Combine(launcherDir, "OdysseyBrowser.exe")), browser.Executable);
        Assert.Equal(ProfileSaves.OdysseyBrowser, browser.Saves);
    }

    [Fact]
    public void The_launcher_s_folder_can_be_used_in_variables_but_not_redefined()
    {
        var sources = new ConfigSources { HomeDir = _dir.Path, ConfigDir = _dir.Path, LauncherDir = _dir.Combine("App"), FileExists = null };
        var used = new ConfigLoader().Load(sources with { Settings = new ConfigFile("settings.toml", "[variables]\ntools = \"{launcher}/tools\"\n") });
        Assert.Equal(_dir.Combine("App") + "/tools", used.Config.Settings.Variables["tools"]);

        var redefined = new ConfigLoader().Load(sources with { Settings = new ConfigFile("settings.toml", "[variables]\nlauncher = \"C:/x\"\n") });
        Assert.Contains(redefined.Diagnostics, d => d.Key == "variables.launcher" && d.Message.Contains("can't be redefined", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("anna", "profiles/anna")]
    [InlineData("unmanaged", "shared")]
    [InlineData("none", "shared")]
    public async Task Each_player_has_their_own_browser_folder_and_the_rest_share_one(string player, string folder)
    {
        var settings = player switch { "anna" => Profiles(), "unmanaged" => Profiles("manage_saves = false\n"), _ => string.Empty };

        Assert.Equal(LaunchStatus.Exited, (await Launch(settings)).Status);

        var args = FakeEmulator.ReadLog(Log).Args;
        Assert.Equal($"--profile={Path.Combine([DataDir, "browser", .. folder.Split('/')])}", args[0]);
        Assert.Equal($"--log={Path.Combine(DataDir, "logs", "browser.log")}", args[1]);
        Assert.EndsWith("Ironbound.url", args[^1], StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_game_s_own_options_are_kept_and_told_to_the_browser()
    {
        await Launch();
        Assert.DoesNotContain(FakeEmulator.ReadLog(Log).Args, a => a is "--whole-page" or "--cursor");

        await _library.SetBrowserOptionsAsync(_key, new BrowserGameOptions(WholePage: true, CursorOn: true), Ct);
        Assert.Equal(new BrowserGameOptions(true, true), (await _library.GetGameAsync(_key, Ct))!.Browser);
        await Launch();
        Assert.Subset(FakeEmulator.ReadLog(Log).Args.ToHashSet(), new HashSet<string> { "--whole-page", "--cursor" });

        await _library.SetBrowserOptionsAsync(_key, BrowserGameOptions.Default, Ct);
        Assert.Equal(BrowserGameOptions.Default, (await _library.GetGameAsync(_key, Ct))!.Browser);
    }

    [Fact]
    public async Task A_save_folder_on_a_drive_that_isn_t_there_doesn_t_stop_a_browser_game()
    {
        var missing = OperatingSystem.IsWindows() ? "Q:/no-such-drive/saves" : "/no-such-folder/saves";

        Assert.Equal(LaunchStatus.Exited, (await Launch(Profiles().Replace("[profiles]\n", $"[profiles]\nsave_root = \"{missing}\"\n", StringComparison.Ordinal))).Status);
    }

    [Theory]
    [InlineData(2, "'Ironbound.url' has no web address")]
    [InlineData(3, "need Microsoft's WebView2")]
    [InlineData(1, "closed after")]
    public async Task What_stopped_it_is_said_in_words(int exitCode, string says)
    {
        var outcome = await Launch(args: $"'--fake-exit={exitCode}', ");

        Assert.Equal(LaunchStatus.Failed, outcome.Status);
        Assert.Contains(says, outcome.Reason, StringComparison.Ordinal);
    }
}

using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>The shader RetroArch uses for a system or a game (A5, "RetroArch shaders"): what it has, what's stored, and launches end to end.</summary>
public sealed class RetroArchShadersTests : IAsyncLifetime
{
    private const string Geom = "shaders_slang/crt/crt-geom.slangp";
    private const string Lcd = "shaders_slang/handheld/lcd-grid-v2.slangp";
    private const string OwnConfig = "video_driver = \"d3d11\"\nvideo_shader_dir = \":\\shaders\"\nvideo_shader_enable = \"false\"\n";

    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 25, 10, 0, 0, TimeSpan.Zero));
    private LibraryService _library = null!;
    private LaunchService _launcher = null!;
    private string _exe = null!;
    private string _main = null!;
    private GameKey _key;
    private string? _shaderError;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Log => _dir.Combine("fake-log.json");

    private string DataDir => _dir.Combine("data");

    private string Rom => _dir.Combine("ROMs", "megadrive", "Sonic.md");

    private string Append => Path.Combine(DataDir, "profiles", RetroArchShaders.AppendFile);

    private string SavesAppend => Path.Combine(DataDir, "profiles", ProfileSaves.RetroArchAppendFile);

    public async ValueTask InitializeAsync()
    {
        _exe = FakeEmulator.InstallAt(_dir.Combine("Emulators", "Fake"));
        _main = _dir.File("Emulators/Fake/retroarch.cfg", OwnConfig);
        _dir.File("Emulators/Fake/shaders/" + Geom, "shaders = 1");
        _dir.File("Emulators/Fake/shaders/" + Lcd, "shaders = 1");
        _dir.File("Emulators/Fake/shaders/shaders_glsl/crt/crt-geom.glslp", "shaders = 1");
        _dir.File("ROMs/megadrive/Sonic.md", "rom");
        _key = new GameKey("megadrive", "sonic.md");
        var config = Load().Config;
        _library = await LibraryService.OpenAsync(config, DataDir, _clock, Ct);
        await _library.RescanAsync("megadrive", null, Ct);
        _launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), _library, _clock)
        {
            DataDir = DataDir,
            ApplicationData = _dir.Combine("roaming"),
            HomeDir = _dir.Path,
        };
        _launcher.Starting += (_, e) => _shaderError = e.ShaderError;
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    /// <param name="shader">The Mega Drive's <c>shader</c>, if any.</param>
    /// <param name="profile">More of the current profile's keys; null for no profiles.</param>
    private ConfigLoadResult Load(string? shader = null, string? profile = null, string saves = "retroarch", string args = "")
    {
        var profiles = profile is null ? string.Empty : $"[profiles]\ncurrent = \"claudio\"\n\n[profiles.claudio]\nname = \"Claudio\"\n{profile}";
        return new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n\n{profiles}"),
            Systems = new ConfigFile("systems.toml", $"[systems.megadrive]\nemulator = \"fake\"\n{(shader is null ? string.Empty : $"shader = '{shader}'\n")}"),
            Emulators = new ConfigFile("emulators.toml", $"""
                [emulators.fake]
                name = "Fake Emu"
                executable = '{_exe}'
                args = ['--fake-log={Template.Escape(Log)}', {args}"{"{rom}"}"]
                saves = "{saves}"
                """),
        });
    }

    private async Task<string[]> LaunchArgs(string? shader = null, string? profile = null, string saves = "retroarch", string args = "")
    {
        var loaded = Load(shader, profile, saves, args);
        Assert.False(loaded.HasErrors, string.Join('\n', loaded.Diagnostics));
        _launcher.Config = _library.Config = loaded.Config;
        var outcome = await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, Ct);
        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Null(outcome.SavesProblem);
        return FakeEmulator.ReadLog(Log).Args;
    }

    private string PathOf(string preset) => _dir.Combine(["Emulators", "Fake", "shaders", .. preset.Split('/')]);

    private SaveContext Context() => new(string.Empty, _exe, DataDir, _dir.Combine("roaming"), _dir.Path);

    // ---- Launches ------------------------------------------------------------------------------------

    [Fact]
    public async Task Without_a_shader_a_launch_is_as_it_was()
    {
        Assert.Equal([$"--fake-log={Log}", Rom], await LaunchArgs());
        Assert.False(File.Exists(Append));

        Assert.Equal([$"--appendconfig={SavesAppend}", $"--fake-log={Log}", Rom], await LaunchArgs(profile: ""));
        Assert.Null(_shaderError);
        Assert.Equal(OwnConfig, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task A_system_s_shader_is_passed_and_turned_on_for_the_launch_alone()
    {
        // RetroArch saves its settings on exit, the appended one with them.
        _launcher.Starting += (_, _) => File.WriteAllText(_main, OwnConfig.Replace("\"false\"", "\"true\"", StringComparison.Ordinal));

        var args = await LaunchArgs(Geom);

        Assert.Equal([$"--appendconfig={Append}", $"--set-shader={PathOf(Geom)}", $"--fake-log={Log}", Rom], args);
        Assert.Equal("video_shader_enable = \"true\"\n", await File.ReadAllTextAsync(Append, Ct));
        Assert.Equal(OwnConfig, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task With_a_profile_s_saves_both_configs_are_appended_and_both_put_back()
    {
        var folder = _dir.Combine("data", "saves", "claudio", "megadrive");
        _launcher.Starting += (_, _) => File.WriteAllText(_main,
            OwnConfig.Replace("\"false\"", "\"true\"", StringComparison.Ordinal) + $"savefile_directory = \"{folder}\"\nsavestate_directory = \"{folder}\"\n");

        var args = await LaunchArgs(Geom, profile: "");

        Assert.Equal([$"--set-shader={PathOf(Geom)}", $"--appendconfig={SavesAppend}|{Append}", $"--fake-log={Log}", Rom], args);
        Assert.Contains($"savefile_directory = \"{folder}\"", await File.ReadAllTextAsync(SavesAppend, Ct), StringComparison.Ordinal);
        Assert.Equal(OwnConfig, await File.ReadAllTextAsync(_main, Ct));
    }

    [Fact]
    public async Task A_player_whose_saves_aren_t_managed_gets_the_shader_too()
    {
        var args = await LaunchArgs(Geom, profile: "manage_saves = false\n");

        Assert.Equal([$"--appendconfig={Append}", $"--set-shader={PathOf(Geom)}", $"--fake-log={Log}", Rom], args);
    }

    [Fact]
    public async Task A_config_the_profile_appends_itself_is_kept()
    {
        var args = await LaunchArgs(Geom, args: "\"--appendconfig=mine.cfg\", ");

        Assert.Equal([$"--set-shader={PathOf(Geom)}", $"--fake-log={Log}", $"--appendconfig=mine.cfg|{Append}", Rom], args);
    }

    [Fact]
    public async Task A_game_s_own_choice_beats_its_system_s()
    {
        await _library.SetShaderOverrideAsync(_key, Lcd, Ct);
        Assert.Equal(Lcd, (await _library.GetGameAsync(_key, Ct))!.ShaderOverride);
        Assert.Contains($"--set-shader={PathOf(Lcd)}", await LaunchArgs(Geom));

        await _library.SetShaderOverrideAsync(_key, RetroArchShaders.None, Ct);
        Assert.Equal(["--set-shader=", $"--fake-log={Log}", Rom], await LaunchArgs(Geom));

        await _library.SetShaderOverrideAsync(_key, RetroArchShaders.Own, Ct);
        Assert.Equal([$"--fake-log={Log}", Rom], await LaunchArgs(Geom));

        await _library.SetShaderOverrideAsync(_key, null, Ct);
        Assert.Contains($"--set-shader={PathOf(Geom)}", await LaunchArgs(Geom));
    }

    [Theory]
    [InlineData("shaders_slang/crt/gone.slangp", "doesn't exist")]
    [InlineData("shaders_glsl/crt/crt-geom.glslp", "video driver (d3d11) can't use")]
    public async Task A_shader_that_can_t_be_used_is_said_and_the_game_starts_without_it(string shader, string reason)
    {
        Assert.Equal([$"--fake-log={Log}", Rom], await LaunchArgs(shader));
        Assert.Contains(reason, _shaderError, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Another_emulator_never_gets_a_shader()
    {
        Assert.DoesNotContain(await LaunchArgs(Geom, saves: "mame"), a => a.Contains("shader", StringComparison.Ordinal));
        Assert.Null(_shaderError);
    }

    // ---- What RetroArch has --------------------------------------------------------------------------

    [Theory]
    [InlineData("d3d11", ".slangp")]
    [InlineData("glcore", ".slangp")]
    [InlineData("vulkan", ".slangp")]
    [InlineData("gl", ".glslp")]
    [InlineData("sdl2", null)]
    public void The_video_driver_decides_the_format(string driver, string? extension)
    {
        File.WriteAllText(_main, $"video_driver = \"{driver}\"\n");

        var source = RetroArchShaders.Find(Context());

        Assert.Equal((driver, extension), (source.Driver, source.Extension));
    }

    [Fact]
    public void The_shader_folder_is_the_one_RetroArch_s_config_names()
    {
        Assert.Equal(_dir.Combine("Emulators", "Fake", "shaders"), RetroArchShaders.Find(Context()).Folder);

        File.WriteAllText(_main, $"video_shader_dir = \"{_dir.Combine("elsewhere")}\"\n");
        Assert.Equal(_dir.Combine("elsewhere"), RetroArchShaders.Find(Context()).Folder);
    }

    [Fact]
    public void Only_the_presets_RetroArch_has_in_its_driver_s_format_are_offered()
    {
        var slang = RetroArchShaders.Find(Context());
        Assert.Equal([Geom, Lcd], RetroArchShaders.Recommended(slang).Select(p => p.Value));
        Assert.Equal(_dir.Combine("Emulators", "Fake", "shaders", "shaders_slang"), RetroArchShaders.BrowseFolder(slang));

        File.WriteAllText(_main, "video_driver = \"gl\"\nvideo_shader_dir = \":\\shaders\"\n");
        Assert.Equal(["shaders_glsl/crt/crt-geom.glslp"], RetroArchShaders.Recommended(RetroArchShaders.Find(Context())).Select(p => p.Value));

        File.WriteAllText(_main, "video_driver = \"sdl2\"\nvideo_shader_dir = \":\\shaders\"\n");
        Assert.Empty(RetroArchShaders.Recommended(RetroArchShaders.Find(Context())));
    }

    [Theory]
    [InlineData(null, "RetroArch's own settings")]
    [InlineData("retroarch", "RetroArch's own settings")]
    [InlineData("none", "No shader")]
    [InlineData(Geom, "CRT Geom")]
    [InlineData("shaders_glsl/interpolation/sharp-bilinear.glslp", "Sharp Bilinear")]
    [InlineData("shaders_slang/crt/crt-sines.slangp", "crt-sines")]
    public void A_choice_has_a_name(string? value, string name) => Assert.Equal(name, RetroArchShaders.NameOf(value));

    [Fact]
    public void A_chosen_file_is_stored_by_its_path_in_the_shader_folder()
    {
        var source = RetroArchShaders.Find(Context());

        Assert.Equal(Geom, RetroArchShaders.ToValue(source, PathOf(Geom)));
        Assert.Equal("Mine.slangp", RetroArchShaders.ToValue(source, PathOf("Mine.slangp")));
        Assert.Null(RetroArchShaders.ToValue(source, _dir.Combine("Emulators", "Fake", "other.slangp")));
        Assert.Null(RetroArchShaders.ToValue(source, PathOf("shaders_slang/readme.txt")));
    }

    // ---- systems.toml --------------------------------------------------------------------------------

    [Theory]
    [InlineData(@"shaders_slang\crt\crt-geom.slangp", Geom)]
    [InlineData("none", "none")]
    [InlineData("retroarch", null)]
    public void A_system_s_shader_is_read(string written, string? shader)
    {
        var result = Load(written);

        Assert.DoesNotContain(result.Diagnostics, d => d.Key.EndsWith(".shader", StringComparison.Ordinal));
        Assert.Equal(shader, result.Config.FindSystem("megadrive")!.Shader);
    }

    [Theory]
    [InlineData("crt-geom")]
    [InlineData("../crt-geom.slangp")]
    [InlineData("shaders_slang/../../crt-geom.slangp")]
    [InlineData("C:/shaders/crt-geom.slangp")]
    [InlineData("/shaders/crt-geom.slangp")]
    public void Anything_else_is_a_warning_and_leaves_RetroArch_s_own_settings(string written)
    {
        var result = Load(written);

        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Warning && d.Key == "systems.megadrive.shader");
        Assert.Null(result.Config.FindSystem("megadrive")!.Shader);
    }
}

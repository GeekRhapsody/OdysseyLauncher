using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// The Mega-CD's backup RAM per game (A5 Profiles, "The Mega-CD's backup RAM"): the core options file a Genesis Plus GX
/// launch has RetroArch read, the keys guarded, and a game's first copy of the shared backup RAM.
/// </summary>
public sealed class ProfileSavesSegaCdTests : IDisposable
{
    private const string Rom = "Snatcher (Europe).cue";

    private readonly TempDir _dir = new();

    private string Program => _dir.Combine("RetroArch");

    private string Folder => _dir.Combine("data", "saves", "claudio", "megacd");

    private string Profiles => _dir.Combine("data", "profiles");

    private string Options => Path.Combine(Profiles, ProfileSaves.RetroArchCoreOptionsFile);

    private string Append => Path.Combine(Profiles, ProfileSaves.RetroArchAppendFile);

    public void Dispose() => _dir.Dispose();

    [Fact]
    public void A_Mega_CD_game_in_Genesis_Plus_GX_reads_the_core_s_options_with_its_own_backup_RAM()
    {
        Config(string.Empty);
        _dir.File("RetroArch/config/Genesis Plus GX/Genesis Plus GX.opt",
            "genesis_plus_gx_region_detect = \"auto\"\ngenesis_plus_gx_system_bram = \"per bios\"\ngenesis_plus_gx_cart_bram = \"per cart\"\n");

        var setup = ProfileSaves.Prepare(ProfileSaves.RetroArch, Context());

        Assert.Equal($"--appendconfig={Append}", Assert.Single(setup.Arguments));
        Assert.EndsWith(
            $"game_specific_options = \"false\"\nglobal_core_options = \"true\"\ncore_options_path = \"{Options}\"\n",
            File.ReadAllText(Append), StringComparison.Ordinal);
        Assert.Equal(
            "genesis_plus_gx_region_detect = \"auto\"\ngenesis_plus_gx_cart_bram = \"per cart\"\ngenesis_plus_gx_system_bram = \"per game\"\n",
            File.ReadAllText(Options));
    }

    [Fact]
    public void Genesis_Plus_GX_Wide_has_its_own_folder_and_prefix()
    {
        Config(string.Empty);
        _dir.File("RetroArch/config/Genesis Plus GX Wide/Genesis Plus GX Wide.opt", "genesis_plus_gx_wide_overscan = \"disabled\"\n");

        ProfileSaves.Prepare(ProfileSaves.RetroArch, Context(core: "genesis_plus_gx_wide_libretro.dll"));

        Assert.Equal("genesis_plus_gx_wide_overscan = \"disabled\"\ngenesis_plus_gx_wide_system_bram = \"per game\"\n", File.ReadAllText(Options));
    }

    [Theory]
    [InlineData("megadrive", "genesis_plus_gx_libretro.dll")]
    [InlineData("megacd", "picodrive_libretro.dll")]
    [InlineData("megacd", null)]
    public void Other_systems_and_cores_keep_RetroArch_s_options(string system, string? core)
    {
        Config(string.Empty);

        var setup = ProfileSaves.Prepare(ProfileSaves.RetroArch, Context(system, core));

        Assert.Equal($"--appendconfig={Append}", Assert.Single(setup.Arguments));
        Assert.DoesNotContain("core_options", File.ReadAllText(Append), StringComparison.Ordinal);
        Assert.False(File.Exists(Options));
    }

    [Theory]
    [InlineData("", "game,folder,core,global", "Genesis Plus GX/Snatcher (Europe).opt")]
    [InlineData("", "folder,core,global", "Genesis Plus GX/megacd.opt")]
    [InlineData("", "core,global", "Genesis Plus GX/Genesis Plus GX.opt")]
    [InlineData("", "global", "../retroarch-core-options.cfg")]
    [InlineData("game_specific_options = \"false\"", "game,folder,core,global", "Genesis Plus GX/Genesis Plus GX.opt")]
    [InlineData("global_core_options = \"true\"", "core,global", "../retroarch-core-options.cfg")]
    [InlineData("global_core_options = \"true\"\ncore_options_path = \":\\mine.cfg\"", "core,global", "../mine.cfg")]
    [InlineData("rgui_config_directory = \":\\elsewhere\"", "core", "../elsewhere/Genesis Plus GX/Genesis Plus GX.opt")]
    public void The_options_are_those_RetroArch_would_read(string config, string present, string expected)
    {
        Config(config);
        foreach (var file in present.Split(','))
        {
            _dir.File(file switch
            {
                "game" => "RetroArch/config/Genesis Plus GX/Snatcher (Europe).opt",
                "folder" => "RetroArch/config/Genesis Plus GX/megacd.opt",
                "core" => config.Contains("elsewhere", StringComparison.Ordinal)
                    ? "RetroArch/elsewhere/Genesis Plus GX/Genesis Plus GX.opt"
                    : "RetroArch/config/Genesis Plus GX/Genesis Plus GX.opt",
                _ => "RetroArch/retroarch-core-options.cfg",
            });
        }

        var source = ProfileSaves.RetroArchCoreOptionsSource(Context(), "Genesis Plus GX", Profiles);

        Assert.Equal(Path.GetFullPath(Path.Combine(Program, "config", expected)), Path.GetFullPath(source));
    }

    [Fact]
    public void Keys_a_launch_never_put_back_are_RetroArch_s_defaults_and_go_after_the_game()
    {
        // The launcher closed during a Mega-CD game, and RetroArch saved the appended keys into its config.
        var main = Config($"video_fullscreen = \"true\"\ngame_specific_options = \"false\"\nglobal_core_options = \"true\"\ncore_options_path = \"{Options}\"");
        _dir.File("RetroArch/config/Genesis Plus GX/Snatcher (Europe).opt", "genesis_plus_gx_bram = \"the game's\"\n");

        var setup = ProfileSaves.Prepare(ProfileSaves.RetroArch, Context());

        Assert.StartsWith("genesis_plus_gx_bram = \"the game's\"\n", File.ReadAllText(Options), StringComparison.Ordinal);
        Assert.Null(setup.Restore());
        Assert.Equal("video_fullscreen = \"true\"\n", File.ReadAllText(main));
    }

    [Fact]
    public void The_keys_are_put_back_after_any_RetroArch_game()
    {
        var main = Config("game_specific_options = \"true\"\nglobal_core_options = \"false\"");
        var setup = ProfileSaves.Prepare(ProfileSaves.RetroArch, Context(system: "megadrive"));

        // RetroArch saves its settings on exit, the appended ones with them.
        File.WriteAllText(main, $"game_specific_options = \"false\"\nglobal_core_options = \"true\"\ncore_options_path = \"{Options}\"\n");

        Assert.Null(setup.Restore());
        Assert.Equal("game_specific_options = \"true\"\nglobal_core_options = \"false\"\n", File.ReadAllText(main));
    }

    [Theory]
    [InlineData("Snatcher (Europe).cue", "europe")]
    [InlineData("Snatcher (USA).cue", "usa")]
    [InlineData("Snatcher.cue", "japan, the newest")]
    public void A_game_s_first_launch_copies_its_region_s_shared_backup_RAM(string rom, string expected)
    {
        Config(string.Empty);
        var europe = _dir.File("data/saves/claudio/megacd/scd_E.brm", "europe", new DateTime(2026, 1, 1, 0, 0, 0, DateTimeKind.Utc));
        _dir.File("data/saves/claudio/megacd/scd_U.brm", "usa", new DateTime(2026, 2, 1, 0, 0, 0, DateTimeKind.Utc));
        _dir.File("data/saves/claudio/megacd/scd_J.brm", "japan, the newest", new DateTime(2026, 3, 1, 0, 0, 0, DateTimeKind.Utc));

        ProfileSaves.Prepare(ProfileSaves.RetroArch, Context(rom: rom));

        Assert.Equal(expected, File.ReadAllText(Path.Combine(Folder, Path.GetFileNameWithoutExtension(rom) + ".brm")));
        Assert.Equal("europe", File.ReadAllText(europe));
    }

    [Fact]
    public void A_game_s_own_backup_RAM_is_never_replaced_and_an_empty_shared_one_never_chosen()
    {
        Config(string.Empty);
        var own = _dir.File("data/saves/claudio/megacd/Snatcher (Europe).brm", "the game's own, from RomM");
        _dir.File("data/saves/claudio/megacd/scd_E.brm", "europe");
        _dir.File("data/saves/claudio/megacd/scd_U.brm");

        ProfileSaves.Prepare(ProfileSaves.RetroArch, Context());
        ProfileSaves.Prepare(ProfileSaves.RetroArch, Context(rom: "Snatcher (USA).cue"));

        Assert.Equal("the game's own, from RomM", File.ReadAllText(own));
        Assert.Equal("europe", File.ReadAllText(Path.Combine(Folder, "Snatcher (USA).brm")));
    }

    [Fact]
    public void A_Mega_Drive_game_never_copies_the_shared_backup_RAM()
    {
        Config(string.Empty);
        _dir.File("data/saves/claudio/megacd/scd_E.brm", "europe");

        ProfileSaves.Prepare(ProfileSaves.RetroArch, Context(system: "megadrive"));

        Assert.False(File.Exists(Path.Combine(Folder, "Snatcher (Europe).brm")));
    }

    /// <summary>retroarch.cfg beside the program (a portable RetroArch), with <paramref name="lines"/>.</summary>
    private string Config(string lines) => _dir.File("RetroArch/retroarch.cfg", lines.Length == 0 ? "video_fullscreen = \"true\"\n" : lines + "\n");

    private SaveContext Context(string system = "megacd", string? core = "genesis_plus_gx_libretro.dll", string rom = Rom) =>
        new(Folder, Path.Combine(Program, "retroarch.exe"), _dir.Combine("data"), _dir.Combine("roaming"), _dir.Path)
        {
            SystemId = system,
            RomPath = _dir.Combine("ROMs", "megacd", rom),
            Core = core is null ? null : Path.Combine(Program, "cores", core),
        };
}

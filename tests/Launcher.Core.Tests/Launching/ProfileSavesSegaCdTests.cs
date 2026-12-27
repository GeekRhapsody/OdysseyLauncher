using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// The Mega-CD's backup RAM per game (A5 Profiles, "The Mega-CD's backup RAM"): the core options file a Genesis Plus GX
/// launch has RetroArch read, and the keys guarded.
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

    [Fact]
    public void A_Dreamcast_game_in_Flycast_has_its_own_memory_cards()
    {
        Config(string.Empty);
        _dir.File("RetroArch/config/Flycast/Flycast.opt", "reicast_region = \"Europe\"\nreicast_per_content_vmus = \"disabled\"\n");

        ProfileSaves.Prepare(ProfileSaves.RetroArch, Context("dreamcast", "flycast_libretro.dll"));

        Assert.Equal("reicast_region = \"Europe\"\nreicast_per_content_vmus = \"All VMUs\"\n", File.ReadAllText(Options));
        Assert.Contains($"core_options_path = \"{Options}\"", File.ReadAllText(Append), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("naomi", "flycast_libretro.dll")]
    [InlineData("dreamcast", null)]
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

    [Fact]
    public void A_game_starts_with_no_copy_of_the_shared_backup_RAM_as_on_Batocera()
    {
        Config(string.Empty);
        var shared = _dir.File("data/saves/claudio/megacd/scd_E.brm", "europe");

        ProfileSaves.Prepare(ProfileSaves.RetroArch, Context());

        Assert.False(File.Exists(Path.Combine(Folder, "Snatcher (Europe).brm")));
        Assert.Equal("europe", File.ReadAllText(shared));
    }

    [Fact]
    public void The_RAM_cart_s_options_are_the_core_s_own_the_Wide_one_s_too()
    {
        Config(string.Empty);
        _dir.File("RetroArch/config/Genesis Plus GX Wide/Genesis Plus GX Wide.opt", "genesis_plus_gx_wide_cart_size = \"1meg\"\ngenesis_plus_gx_wide_overscan = \"disabled\"\n");

        Assert.Empty(ProfileSaves.SigilOptions(Context()));
        Assert.Equal([new("genesis_plus_gx_cart_size", "1meg")], ProfileSaves.SigilOptions(Context(core: "genesis_plus_gx_wide_libretro.dll")));
    }

    [Fact]
    public void Kronos_s_options_say_whose_files_it_keeps()
    {
        Config(string.Empty);
        _dir.File("RetroArch/config/Kronos/Kronos.opt", "kronos_use_beetle_saves = \"enabled\"\nkronos_addon_cartridge = \"4M_backup_ram\"\nkronos_meshmode = \"disabled\"\n");

        var options = ProfileSaves.SigilOptions(Context(system: "saturn", core: "kronos_libretro.dll"));

        Assert.Equal([new("kronos_use_beetle_saves", "enabled"), new("kronos_addon_cartridge", "4M_backup_ram")], options);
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

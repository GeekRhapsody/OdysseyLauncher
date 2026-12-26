using Launcher.Core.Scanning;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// The Mega-CD's and Sega CD's backup RAM in Genesis Plus GX (docs/ARCHITECTURE.md A5 Profiles, "The Mega-CD's backup
/// RAM"), as Batocera has it (the owner's decision, 2026-12-26). By default the core keeps one file a region that every
/// game shares (<c>scd_E.brm</c>); its <c>system_bram</c> option set to <c>per game</c> gives each game
/// <c>&lt;rom&gt;.brm</c>. The RAM cart stays shared, and sigil finds each game's saves on it (<see cref="SigilSaves"/>).
/// </summary>
public static partial class ProfileSaves
{
    /// <summary>The core options file the launcher writes for a Mega-CD game, in <c>DataDir/profiles/</c>.</summary>
    public const string RetroArchCoreOptionsFile = "retroarch-core-options.cfg";

    /// <summary>retroarch.cfg's keys that choose the core options file, which a Mega-CD game's launch appends.</summary>
    private static readonly string[] RetroArchCoreOptionKeys = ["game_specific_options", "global_core_options", "core_options_path"];

    private static readonly string[] SegaCdSystems = ["megacd", "segacd"];

    /// <summary>Genesis Plus GX's cores by their file's name: their options' prefix, and their name, which is their folder in RetroArch's config folder.</summary>
    private static readonly Dictionary<string, (string Prefix, string Name)> GenesisPlusGx = new(StringComparer.OrdinalIgnoreCase)
    {
        ["genesis_plus_gx_libretro"] = ("genesis_plus_gx", "Genesis Plus GX"),
        ["genesis_plus_gx_wide_libretro"] = ("genesis_plus_gx_wide", "Genesis Plus GX Wide"),
    };

    /// <summary>
    /// Guards the keys a Mega-CD launch appends, for every RetroArch launch, as RetroArch may write them into its config
    /// on exit. When <c>core_options_path</c> names the launcher's file, a launch never put them back (the launcher
    /// closed during the game), so all three go back to RetroArch's defaults.
    /// </summary>
    private static ConfigGuard GuardCoreOptionKeys(SaveContext context, string profiles)
    {
        var config = RetroArchConfig(context);
        return ConfigGuard.Record(config, RetroArchCoreOptionKeys, profiles, left: LeftCoreOptions(ExistingSaves.ReadKeys(config, '='), profiles));
    }

    private static bool LeftCoreOptions(Dictionary<string, string> keys, string profiles) =>
        keys.GetValueOrDefault("core_options_path") is { } path && ConfigGuard.Names(path, profiles);

    /// <summary>
    /// For a Mega-CD or Sega CD game in Genesis Plus GX: writes the core options file the launch has RetroArch read.
    /// Null for any other launch.
    /// </summary>
    private static string? SegaCdBram(SaveContext context, string profiles)
    {
        if (context.RomPath is null || context.Core is not { } corePath || context.SystemId is not { } system || !SegaCdSystems.Contains(system)
            || !GenesisPlusGx.TryGetValue(Path.GetFileNameWithoutExtension(corePath), out var core))
        {
            return null;
        }

        return WriteSegaCdCoreOptions(RetroArchCoreOptionsSource(context, core.Name, profiles), core.Prefix, profiles);
    }

    /// <summary>
    /// The core options file RetroArch would read for this game, in its order (runloop.c,
    /// <c>runloop_init_core_options_path</c>), the first that's there: the game's <c>&lt;core&gt;/&lt;rom&gt;.opt</c> and
    /// its folder's <c>&lt;core&gt;/&lt;folder&gt;.opt</c> in its config folder (unless <c>game_specific_options</c> is
    /// off), the core's <c>&lt;core&gt;/&lt;core&gt;.opt</c> (unless <c>global_core_options</c> is on), else
    /// <c>core_options_path</c> or <c>retroarch-core-options.cfg</c> beside retroarch.cfg. Keys a launch never put back
    /// are RetroArch's defaults.
    /// </summary>
    internal static string RetroArchCoreOptionsSource(SaveContext context, string coreName, string profiles)
    {
        ArgumentNullException.ThrowIfNull(context);
        var config = RetroArchConfig(context);
        var keys = ExistingSaves.ReadKeys(config, '=');
        if (LeftCoreOptions(keys, profiles))
        {
            keys.Clear();
        }

        var folder = Path.Combine(RetroArchFolder(context, "rgui_config_directory", "config"), coreName);
        var target = FolderGame.LaunchTarget(context.RomPath ?? string.Empty);
        string?[] own = keys.GetValueOrDefault("game_specific_options") == "false" ? []
            : [Path.GetFileNameWithoutExtension(target), Path.GetFileName(Path.GetDirectoryName(target))];
        foreach (var name in (IEnumerable<string?>)[.. own, keys.GetValueOrDefault("global_core_options") == "true" ? null : coreName])
        {
            if (!string.IsNullOrEmpty(name) && File.Exists(Path.Combine(folder, name + ".opt")))
            {
                return Path.Combine(folder, name + ".opt");
            }
        }

        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        return keys.GetValueOrDefault("core_options_path") is { Length: > 0 } path
            ? ExistingSaves.RetroArchPath(path.StartsWith("~/", StringComparison.Ordinal) ? Path.Combine(context.HomeDir, path[2..]) : path, program)
            : Path.Combine(Path.GetDirectoryName(config) ?? program, RetroArchCoreOptionsFile);
    }

    /// <summary>
    /// The launcher's core options file: <paramref name="source"/>'s options (every key it leaves out is the core's
    /// default, as RetroArch has it), with <c>&lt;prefix&gt;_system_bram</c> set to <c>per game</c>. Options changed
    /// during the game are saved in it, and not kept (the owner's choice, 2026-12-14).
    /// </summary>
    private static string WriteSegaCdCoreOptions(string source, string prefix, string profiles)
    {
        var key = prefix + "_system_bram";
        var lines = File.Exists(source) ? File.ReadAllLines(source).Where(l => !IsKeyLine(l, key)).ToList() : [];
        lines.Add($"{key} = \"per game\"");
        var file = Path.Combine(profiles, RetroArchCoreOptionsFile);
        File.WriteAllText(file, string.Join('\n', lines) + "\n");
        return file;
    }

    private static bool IsKeyLine(string line, string key)
    {
        var trimmed = line.TrimStart();
        return trimmed.StartsWith(key, StringComparison.Ordinal) && trimmed.Length > key.Length && trimmed[key.Length] is ' ' or '\t' or '=';
    }

    /// <summary>
    /// The core's options that decide a game's save files, by sigil's keys (R12), those RetroArch has set: where a Mega-CD
    /// game's RAM cart is, the Wide core's under the other's prefix, and whether Kronos keeps Beetle Saturn's files or
    /// its own, and which cartridge.
    /// </summary>
    internal static Dictionary<string, string> SigilOptions(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var core = Path.GetFileNameWithoutExtension(context.Core) ?? string.Empty;
        var (prefix, sigil, name, keys) = GenesisPlusGx.TryGetValue(core, out var genesis)
            ? (genesis.Prefix, "genesis_plus_gx", genesis.Name, (string[])["_cart_bram", "_cart_size", "_region_detect"])
            : ("kronos", "kronos", "Kronos", ["_use_beetle_saves", "_addon_cartridge"]);
        var set = ExistingSaves.ReadKeys(RetroArchCoreOptionsSource(context, name, Path.Combine(context.DataDir, "profiles")), '=');
        return keys.Where(k => !string.IsNullOrEmpty(set.GetValueOrDefault(prefix + k))).ToDictionary(k => sigil + k, k => set[prefix + k], StringComparer.Ordinal);
    }
}

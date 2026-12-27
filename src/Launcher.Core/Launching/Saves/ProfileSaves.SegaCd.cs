using Launcher.Core.Scanning;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// The RetroArch cores whose games share a save file unless an option gives each its own, which the launch sets, as
/// Batocera does (docs/ARCHITECTURE.md A5 Profiles, "The Mega-CD's backup RAM" and "The Dreamcast's memory cards").
/// The Mega-CD's and Sega CD's in Genesis Plus GX (the owner's decision, 2026-12-26): one file a region
/// (<c>scd_E.brm</c>), or <c>&lt;rom&gt;.brm</c>; the RAM cart stays shared, and sigil finds each game's saves on it
/// (<see cref="SigilSaves"/>). The Dreamcast's in Flycast (2026-12-27): <c>vmu_save_A1.bin</c> to <c>D2</c> in RetroArch's
/// system folder, or <c>&lt;product number&gt;.A1.bin</c> in its save folder.
/// </summary>
public static partial class ProfileSaves
{
    /// <summary>The core options file the launcher writes for a Mega-CD or Dreamcast game, in <c>DataDir/profiles/</c>.</summary>
    public const string RetroArchCoreOptionsFile = "retroarch-core-options.cfg";

    /// <summary>retroarch.cfg's keys that choose the core options file, which such a game's launch appends.</summary>
    private static readonly string[] RetroArchCoreOptionKeys = ["game_specific_options", "global_core_options", "core_options_path"];

    private static readonly string[] SegaCdSystems = ["megacd", "segacd"];

    /// <summary>Genesis Plus GX's cores by their file's name: their options' prefix, and their name, which is their folder in RetroArch's config folder.</summary>
    private static readonly Dictionary<string, (string Prefix, string Name)> GenesisPlusGx = new(StringComparer.OrdinalIgnoreCase)
    {
        ["genesis_plus_gx_libretro"] = ("genesis_plus_gx", "Genesis Plus GX"),
        ["genesis_plus_gx_wide_libretro"] = ("genesis_plus_gx_wide", "Genesis Plus GX Wide"),
    };

    /// <summary>Flycast's option for a game's own memory cards, and its value for all eight, as Batocera sets it: with <c>VMU A1</c>, the others stay in the system folder, every game's.</summary>
    internal const string FlycastCards = "reicast_per_content_vmus";

    internal const string FlycastOwnCards = "All VMUs";

    /// <summary>
    /// Guards the keys such a launch appends, for every RetroArch launch, as RetroArch may write them into its config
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
    /// For a Mega-CD or Sega CD game in Genesis Plus GX, or a Dreamcast one in Flycast: writes the core options file the
    /// launch has RetroArch read. Null for any other launch.
    /// </summary>
    private static string? OwnSaveOptions(SaveContext context, string profiles)
    {
        if (context.RomPath is null || context.Core is not { } corePath || context.SystemId is not { } system)
        {
            return null;
        }

        var core = Path.GetFileNameWithoutExtension(corePath);
        (string Name, string Key, string Value)? own = SegaCdSystems.Contains(system) && GenesisPlusGx.TryGetValue(core, out var genesis) ? (genesis.Name, genesis.Prefix + "_system_bram", "per game")
            : system == "dreamcast" && core.Equals("flycast_libretro", StringComparison.OrdinalIgnoreCase) ? ("Flycast", FlycastCards, FlycastOwnCards)
            : null;
        return own is { } option ? WriteCoreOptions(RetroArchCoreOptionsSource(context, option.Name, profiles), option.Key, option.Value, profiles) : null;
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
    /// default, as RetroArch has it), with <paramref name="key"/> set to <paramref name="value"/>. Options changed
    /// during the game are saved in it, and not kept (the owner's choice, 2026-12-14).
    /// </summary>
    private static string WriteCoreOptions(string source, string key, string value, string profiles)
    {
        var lines = File.Exists(source) ? File.ReadAllLines(source).Where(l => !IsKeyLine(l, key)).ToList() : [];
        lines.Add($"{key} = \"{value}\"");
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

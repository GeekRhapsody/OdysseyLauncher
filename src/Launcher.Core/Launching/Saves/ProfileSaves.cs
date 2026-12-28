namespace Launcher.Core.Launching.Saves;

/// <summary>Where a launch's saves go, and how the emulator was pointed there (A5 Profiles).</summary>
/// <param name="Folder">The current profile's folder for the game's system, <c>&lt;save root&gt;/&lt;profile&gt;/&lt;system&gt;</c>.</param>
/// <param name="Arguments">Put before the profile's own arguments, for this launch only.</param>
/// <param name="Guards">The emulator's own config keys, put back as they were once the game has ended.</param>
public sealed record SaveSetup(string Folder, IReadOnlyList<string> Arguments, IReadOnlyList<ConfigGuard> Guards)
{
    /// <summary>
    /// The program to run instead of the emulator's, and its own arguments, put before <see cref="Arguments"/>; null
    /// runs the emulator's. A Flatpak that can't write outside its sandbox runs through <c>flatpak run</c>, which gives
    /// it the profile's folder for this run only.
    /// </summary>
    public IReadOnlyList<string>? Program { get; init; }

    /// <summary>Puts every guarded key back. Returns what couldn't be, for the user, or null.</summary>
    public string? Restore()
    {
        List<string>? problems = null;
        foreach (var guard in Guards)
        {
            try
            {
                guard.Restore();
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                (problems ??= []).Add($"{guard.File} couldn't be put back as it was ({e.Message}), so the emulator started on its own may still save in this profile's folder");
            }
        }

        return problems is null ? null : string.Join(". ", problems);
    }
}

/// <summary>What a kind needs to know about the launch and the machine.</summary>
/// <param name="Folder">The profile's folder for the game's system.</param>
/// <param name="Executable">The emulator's program, as found.</param>
/// <param name="DataDir">The launcher's data folder, for files it writes for the emulator.</param>
/// <param name="ApplicationData">Roaming application data (Windows) or <c>$XDG_CONFIG_HOME</c> (Linux).</param>
/// <param name="HomeDir">The user's home folder.</param>
public sealed record SaveContext(string Folder, string Executable, string DataDir, string ApplicationData, string HomeDir)
{
    /// <summary>The emulator's working folder (Eden's portable <c>user</c> folder is there on Linux); its program's by default.</summary>
    public string WorkingDirectory { get; init; } = Path.GetDirectoryName(Executable) ?? string.Empty;

    /// <summary>Local application data (Windows) or <c>$XDG_DATA_HOME</c> (Linux).</summary>
    public string LocalApplicationData { get; init; } = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    /// <summary>The memory cards the game uses (PCSX2's slots); null leaves the emulator's slots as they are.</summary>
    public MemoryCardChoice? MemoryCard { get; init; }

    /// <summary>The game's own system's id, for the Mega-CD's backup RAM (<see cref="ProfileSaves"/>, ProfileSaves.SegaCd.cs).</summary>
    public string? SystemId { get; init; }

    /// <summary>The game's file or folder, as the library has it.</summary>
    public string? RomPath { get; init; }

    /// <summary>The emulator profile's expanded <c>core</c>, if it has one.</summary>
    public string? Core { get; init; }
}

/// <summary>
/// Points an emulator's saves and savestates at the current profile's folder (A5 Profiles), by its profile's
/// <c>saves</c> kind. Some kinds use the emulator's own per-launch options, so nothing of the emulator's is changed;
/// those that save their settings on exit get the keys they'd write guarded (<see cref="ConfigGuard"/>). The others
/// (ProfileSaves.Rewrites.cs) write the emulator's config before the launch and put it back after.
/// </summary>
public static partial class ProfileSaves
{
    /// <summary>RetroArch: <c>--appendconfig</c> with its save and savestate folders, both the system's. Its main config is guarded.</summary>
    public const string RetroArch = "retroarch";

    /// <summary>Dolphin: <c>-C</c> for the GameCube's memory cards and the Wii's NAND, for this run only.</summary>
    public const string Dolphin = "dolphin";

    /// <summary>MAME: its NVRAM, savestate and hard-disk difference folders.</summary>
    public const string Mame = "mame";

    /// <summary>Mednafen: <c>filesys.path_sav</c> and <c>filesys.path_state</c>, which it saves in mednafen.cfg, so that's guarded.</summary>
    public const string Mednafen = "mednafen";

    /// <summary>
    /// The launcher's own browser: a folder a player for all browser games, outside the save root, so a launch asks
    /// <see cref="Launching.OdysseyBrowser.Prepare"/> and never <see cref="Prepare"/>.
    /// </summary>
    public const string OdysseyBrowser = "odyssey-browser";

    /// <summary>A profile system folder's savestates, for the emulators that keep them apart (not RetroArch).</summary>
    public const string StatesFolder = "states";

    /// <summary>The file the launcher writes for RetroArch's <c>--appendconfig</c>, in <c>DataDir/profiles/</c>.</summary>
    public const string RetroArchAppendFile = "retroarch.cfg";

    /// <summary>The settings a launch turns off: saves beside the ROM, and saves sorted into a folder per core or per game's folder.</summary>
    private static readonly string[] RetroArchOffKeys =
    [
        "savefiles_in_content_dir", "savestates_in_content_dir", "sort_savefiles_enable", "sort_savestates_enable",
        "sort_savefiles_by_content_enable", "sort_savestates_by_content_enable",
    ];

    private static readonly string[] RetroArchKeys = ["savefile_directory", "savestate_directory", .. RetroArchOffKeys];

    private static readonly string[] MednafenKeys = ["filesys.path_sav", "filesys.path_state"];

    /// <summary>Every kind the launcher knows, for checking a profile's <c>saves</c>.</summary>
    public static IReadOnlyList<string> Kinds { get; } =
        [RetroArch, Dolphin, Mame, Mednafen, Eden, Pcsx2, Ppsspp, DuckStation, Vita3K, Azahar, Rpcs3, Cemu, Xemu, Xenia, OdysseyBrowser];

    /// <summary>A profile's folder for a system's saves: <c>&lt;save root&gt;/&lt;profile&gt;/&lt;system&gt;</c>.</summary>
    public static string Folder(string saveRoot, string profileId, string systemId) => Path.Combine(saveRoot, profileId, systemId);

    /// <summary>Makes the profile's folders and says how the launch uses them.</summary>
    /// <exception cref="ArgumentException"><paramref name="kind"/> isn't one of <see cref="Kinds"/>.</exception>
    /// <exception cref="IOException">A folder or file couldn't be made.</exception>
    public static SaveSetup Prepare(string kind, SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var folder = context.Folder;
        if (kind == RetroArch)
        {
            Directory.CreateDirectory(folder);
            var profiles = Path.Combine(context.DataDir, "profiles");
            Directory.CreateDirectory(profiles);

            var guards = RetroArchGuards(context, profiles);
            var coreOptions = OwnSaveOptions(context, profiles);
            return new SaveSetup(folder, WithAppended([], WriteRetroArchAppend(profiles, folder, coreOptions)), guards);
        }

        var states = Path.Combine(folder, StatesFolder);
        Directory.CreateDirectory(states);
        switch (kind)
        {
            case Dolphin:
                return new SaveSetup(folder,
                [
                    "-C", $"Dolphin.Core.GCIFolderAPathOverride={Path.Combine(folder, "Card A")}",
                    "-C", $"Dolphin.Core.GCIFolderBPathOverride={Path.Combine(folder, "Card B")}",
                    "-C", $"Dolphin.Core.MemcardAPath={Path.Combine(folder, "MemoryCardA.raw")}",
                    "-C", $"Dolphin.Core.MemcardBPath={Path.Combine(folder, "MemoryCardB.raw")}",
                    "-C", $"Dolphin.General.NANDRootPath={Path.Combine(folder, "nand")}",
                ], []);
            case Mame:
                var nvram = Path.Combine(folder, "nvram");
                var diff = Path.Combine(folder, "diff");
                Directory.CreateDirectory(nvram);
                Directory.CreateDirectory(diff);
                return new SaveSetup(folder, ["-nvram_directory", nvram, "-state_directory", states, "-diff_directory", diff], []);
            case Mednafen:
                return new SaveSetup(folder, ["-filesys.path_sav", folder, "-filesys.path_state", states],
                    [ConfigGuard.Record(MednafenConfig(context), MednafenKeys, SaveRootOf(context))]);
            case Ppsspp:
                // PPSSPP 2.0's --memstick wins over Windows' installed.txt and is read before the settings in it (its
                // NativeInit); PPSSPP is taken to be 2.0 or later, as an older one ignores it (the owner's decision, 2026-12-20).
                Seed(kind, context);
                return new SaveSetup(folder, [$"--memstick={folder}"], [])
                {
                    Program = PpssppFlatpak(context) ? [ProgramSearch.System.Find(["flatpak"]) ?? "flatpak", "run", $"--filesystem={folder}", PpssppFlatpakId] : null,
                };
            default:
                if (!Kinds.Contains(kind))
                {
                    throw new ArgumentException($"'{kind}' isn't a saves kind.", nameof(kind));
                }

                Seed(kind, context);
                return new SaveSetup(folder, StorageArguments(kind, context), Rewrite(kind, context));
        }
    }

    /// <summary>The keys RetroArch may write into its main config on exit, guarded.</summary>
    private static List<ConfigGuard> RetroArchGuards(SaveContext context, string profiles) =>
        [ConfigGuard.Record(RetroArchConfig(context), RetroArchKeys, SaveRootOf(context)), GuardCoreOptionKeys(context, profiles)];

    /// <summary>
    /// RetroArch's main config, which it may write on exit (<c>config_save_on_exit</c>): beside the program when it's
    /// there (Windows builds keep it there), else Windows' roaming folder, Flathub's sandbox, or the XDG config folder.
    /// </summary>
    public static string RetroArchConfig(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var beside = Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "retroarch.cfg");
        if (File.Exists(beside))
        {
            return beside;
        }

        if (OperatingSystem.IsWindows())
        {
            return Path.Combine(context.ApplicationData, "RetroArch", "retroarch.cfg");
        }

        return Path.GetFileName(context.Executable) == "org.libretro.RetroArch"
            ? Path.Combine(context.HomeDir, ".var", "app", "org.libretro.RetroArch", "config", "retroarch", "retroarch.cfg")
            : Path.Combine(context.ApplicationData, "retroarch", "retroarch.cfg");
    }

    /// <summary>Mednafen's config: in <c>MEDNAFEN_HOME</c> if set, else beside the program on Windows, else <c>~/.mednafen</c>.</summary>
    public static string MednafenConfig(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var home = Environment.GetEnvironmentVariable("MEDNAFEN_HOME");
        var folder = !string.IsNullOrEmpty(home) ? home
            : OperatingSystem.IsWindows() ? Path.GetDirectoryName(context.Executable) ?? string.Empty
            : Path.Combine(context.HomeDir, ".mednafen");
        return Path.Combine(folder, "mednafen.cfg");
    }

    /// <summary>
    /// RetroArch's appended config for this launch: the profile's folder for saves and savestates alike (the owner's
    /// choice, 2026-12-05), saves kept out of the game's folder (a user's <c>savefiles_in_content_dir</c> would put
    /// them next to the ROM, shared by every profile), and no subfolder per core or per game's folder
    /// (<c>sort_save*_enable</c>), so a system's saves sit in its folder, as every other emulator's do (the owner's
    /// choice, 2026-12-03). With <paramref name="coreOptions"/>, RetroArch reads that core options file alone
    /// (ProfileSaves.SegaCd.cs).
    /// </summary>
    private static string WriteRetroArchAppend(string profiles, string folder, string? coreOptions)
    {
        var file = Path.Combine(profiles, RetroArchAppendFile);
        var lines = new List<string> { $"savefile_directory = \"{folder}\"", $"savestate_directory = \"{folder}\"" };
        foreach (var key in RetroArchOffKeys)
        {
            lines.Add($"{key} = \"false\"");
        }

        if (coreOptions is not null)
        {
            lines.Add("game_specific_options = \"false\"");
            lines.Add("global_core_options = \"true\"");
            lines.Add($"core_options_path = \"{coreOptions}\"");
        }

        File.WriteAllText(file, string.Join('\n', lines) + "\n");
        return file;
    }

    /// <summary>
    /// RetroArch's <paramref name="arguments"/> with <paramref name="file"/> appended to its config. It reads only its last
    /// <c>--appendconfig</c>, which can name several files with <c>|</c> between them, so the file joins one that's there.
    /// </summary>
    internal static IReadOnlyList<string> WithAppended(IReadOnlyList<string> arguments, string file)
    {
        const string Argument = "--appendconfig=";
        var result = arguments.ToList();
        var appended = result.FindLastIndex(a => a.StartsWith(Argument, StringComparison.Ordinal));
        if (appended < 0)
        {
            result.Insert(0, Argument + file);
        }
        else
        {
            result[appended] += "|" + file;
        }

        return result;
    }

    /// <summary>
    /// A folder RetroArch's config names (<paramref name="key"/>), unless it's <c>default</c> or unset: then
    /// <paramref name="name"/> beside the program on Windows (RetroArch's <c>:\system</c>, <c>:\config</c>), beside
    /// retroarch.cfg elsewhere (<c>~/.config/retroarch/system</c>, or Flathub's).
    /// </summary>
    internal static string RetroArchFolder(SaveContext context, string key, string name)
    {
        ArgumentNullException.ThrowIfNull(context);
        var config = RetroArchConfig(context);
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        if (ExistingSaves.ReadKeys(config, '=').GetValueOrDefault(key) is { Length: > 0 } value && value != "default")
        {
            return ExistingSaves.RetroArchPath(value.StartsWith("~/", StringComparison.Ordinal) ? Path.Combine(context.HomeDir, value[2..]) : value, program);
        }

        return Path.Combine(OperatingSystem.IsWindows() ? program : Path.GetDirectoryName(config) ?? program, name);
    }
}

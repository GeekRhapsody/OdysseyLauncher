namespace Launcher.Core.Launching.Saves;

/// <summary>A file of an emulator's own saves, and where it goes in a profile's folder.</summary>
public sealed record SaveCopy(string From, string To);

/// <summary>What <see cref="ExistingSaves.CopyIntoAsync"/> did: the files it copied, and each system it couldn't.</summary>
public sealed record SaveImportResult(int Copied, IReadOnlyList<string> Problems);

/// <summary>
/// The saves an emulator already has in its own folders, for the first profile to start with (A5 Profiles): when the
/// first profile is made, nothing reads those folders any more, so a copy of each system's saves goes into its folder.
/// Each kind finds them where the emulator keeps them by default or by its config. Nothing is moved or deleted, and a
/// file already in the profile's folder is never replaced.
/// </summary>
public static class ExistingSaves
{
    /// <summary>What follows a game's name in RetroArch's save files (<c>Game.srm</c>).</summary>
    private static readonly string[] RetroArchSaves = [".srm", ".rtc", ".sav"];

    /// <summary>What follows a game's name in RetroArch's savestates (<c>Game.state3</c>, <c>Game.state.auto</c>, their thumbnails).</summary>
    private static readonly string[] RetroArchStates = [".state"];

    /// <summary>The files of <paramref name="romPaths"/>' games in the emulator's own folders.</summary>
    /// <param name="systemId">The system the games are in (Dolphin keeps the GameCube's and the Wii's apart).</param>
    public static List<SaveCopy> Find(string kind, SaveContext context, string systemId, IReadOnlyList<string> romPaths)
    {
        ArgumentNullException.ThrowIfNull(context);
        ArgumentNullException.ThrowIfNull(romPaths);
        var copies = new List<SaveCopy>();
        switch (kind)
        {
            case ProfileSaves.RetroArch:
                FindRetroArch(context, romPaths, copies);
                break;
            case ProfileSaves.Mame:
                FindMame(context, romPaths, copies);
                break;
            case ProfileSaves.Mednafen:
                FindMednafen(context, romPaths, copies);
                break;
            case ProfileSaves.Dolphin:
                FindDolphin(context, systemId, copies);
                break;
            case ProfileSaves.Pcsx2:
                var (cards, states) = ProfileSaves.Pcsx2Folders(context);
                AddTree(cards, context.Folder, copies);
                AddTree(states, Path.Combine(context.Folder, ProfileSaves.StatesFolder), copies);
                break;
            case ProfileSaves.DuckStation:
                var (duckCards, duckStates) = ProfileSaves.DuckStationFolders(context);
                AddTree(duckCards, context.Folder, copies);
                AddTree(duckStates, Path.Combine(context.Folder, ProfileSaves.StatesFolder), copies);
                break;
            default:
                // The kinds with a storage of their own: its saves (the rest is copied at the profile's first launch).
                foreach (var storage in ProfileSaves.Storages(kind, context))
                {
                    copies.AddRange(ProfileSaves.Files(storage, save: true).Select(f => new SaveCopy(f.From, f.To)));
                }

                break;
        }

        return copies;
    }

    /// <summary>
    /// Copies every system's saves from its emulator's own folders into <paramref name="profile"/>'s, system by system
    /// (the systems with a <c>saves</c> kind). A system whose saves can't be read or written is reported and skipped.
    /// </summary>
    /// <param name="paths">The emulator context's folders: the launcher's data folder, roaming application data and home.</param>
    public static async Task<SaveImportResult> CopyIntoAsync(
        Library.LibraryService library, Config.Profile profile, (string DataDir, string ApplicationData, string HomeDir) paths,
        IProgress<Library.JobProgress>? progress, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(library);
        ArgumentNullException.ThrowIfNull(profile);
        var config = library.Config;
        var root = config.Settings.Profiles.SaveRootOf(paths.DataDir);
        var systems = config.Systems.Where(s => config.Emulators.TryGetValue(s.Emulator, out var e) && e.Saves is not null).ToList();
        var (copied, problems) = (0, new List<string>());
        for (var i = 0; i < systems.Count; i++)
        {
            var system = systems[i];
            progress?.Report(new Library.JobProgress("Copying", i, systems.Count));
            var romPaths = await library.GetRomPathsAsync(system.Id, cancellationToken).ConfigureAwait(false);
            if (romPaths.Count == 0)
            {
                continue;
            }

            var emulator = ProgramSearch.System.Resolve(config.Emulators[system.Emulator]).Emulator;
            var context = new SaveContext(ProfileSaves.Folder(root, profile.Id, system.Id), emulator.Executable, paths.DataDir, paths.ApplicationData, paths.HomeDir);
            try
            {
                copied += Copy(Find(emulator.Saves!, context, system.Id, romPaths), cancellationToken);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                problems.Add($"{system.Name}: {e.Message}");
            }
        }

        progress?.Report(new Library.JobProgress("Copying", systems.Count, systems.Count));
        return new SaveImportResult(copied, problems);
    }

    /// <summary>Copies each file that isn't at its destination yet. Returns how many were copied.</summary>
    /// <exception cref="IOException">A file couldn't be read or written.</exception>
    public static int Copy(IReadOnlyList<SaveCopy> copies, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(copies);
        var copied = 0;
        foreach (var copy in copies)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (File.Exists(copy.To))
            {
                continue;
            }

            Directory.CreateDirectory(Path.GetDirectoryName(copy.To)!);
            File.Copy(copy.From, copy.To);
            copied++;
        }

        return copied;
    }

    /// <summary>
    /// RetroArch's save and savestate folders from its config (<c>:</c> is its own folder), or the game's folder when it
    /// saves there, both into the profile's folder, where a launch has RetroArch keep them. A core's subfolder
    /// (<c>sort_savefiles_enable</c>) goes straight in too (sorting is off there); of two files of the same name, the
    /// newest is copied.
    /// </summary>
    private static void FindRetroArch(SaveContext context, IReadOnlyList<string> romPaths, List<SaveCopy> copies)
    {
        var found = new List<SaveCopy>();
        AddRetroArch(context, romPaths, found);
        foreach (var same in found.GroupBy(c => c.To, StringComparer.OrdinalIgnoreCase))
        {
            copies.Add(same.MaxBy(c => File.GetLastWriteTimeUtc(c.From))!);
        }
    }

    private static void AddRetroArch(SaveContext context, IReadOnlyList<string> romPaths, List<SaveCopy> copies)
    {
        var config = ReadKeys(ProfileSaves.RetroArchConfig(context), '=');
        var home = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        foreach (var (key, inContent, suffixes, to) in (ReadOnlySpan<(string, string, string[], string)>)[
            ("savefile_directory", "savefiles_in_content_dir", RetroArchSaves, context.Folder),
            ("savestate_directory", "savestates_in_content_dir", RetroArchStates, context.Folder)])
        {
            var folder = config.GetValueOrDefault(key) is { Length: > 0 } value && value != "default" && config.GetValueOrDefault(inContent) != "true"
                ? RetroArchPath(value, home)
                : null;
            foreach (var rom in romPaths)
            {
                AddNamed(folder ?? Path.GetDirectoryName(rom)!, Path.GetFileNameWithoutExtension(rom), suffixes, to, subfolders: folder is not null, copies);
            }
        }
    }

    /// <summary>MAME's NVRAM, savestate and difference folders from mame.ini, each game's set a folder in them.</summary>
    private static void FindMame(SaveContext context, IReadOnlyList<string> romPaths, List<SaveCopy> copies)
    {
        var home = OperatingSystem.IsWindows() ? Path.GetDirectoryName(context.Executable) ?? string.Empty : Path.Combine(context.HomeDir, ".mame");
        var ini = ReadKeys(Path.Combine(home, "mame.ini"), ' ');
        foreach (var (key, fallback, to) in (ReadOnlySpan<(string, string, string)>)[
            ("nvram_directory", "nvram", "nvram"), ("state_directory", "sta", ProfileSaves.StatesFolder), ("diff_directory", "diff", "diff")])
        {
            var folder = Resolve(ini.GetValueOrDefault(key) ?? fallback, home);
            foreach (var rom in romPaths)
            {
                var set = Path.GetFileNameWithoutExtension(rom);
                AddTree(Path.Combine(folder, set), Path.Combine(context.Folder, to, set), copies);
            }
        }
    }

    /// <summary>Mednafen's save and savestate folders from mednafen.cfg, its files named after the game.</summary>
    private static void FindMednafen(SaveContext context, IReadOnlyList<string> romPaths, List<SaveCopy> copies)
    {
        var file = ProfileSaves.MednafenConfig(context);
        var home = Path.GetDirectoryName(file) ?? string.Empty;
        var cfg = ReadKeys(file, ' ');
        var saves = Resolve(cfg.GetValueOrDefault("filesys.path_sav") ?? "sav", home);
        var states = Resolve(cfg.GetValueOrDefault("filesys.path_state") ?? "mcs", home);
        foreach (var rom in romPaths)
        {
            var stem = Path.GetFileNameWithoutExtension(rom);
            AddNamed(saves, stem, [string.Empty], context.Folder, subfolders: false, copies);
            AddNamed(states, stem, [string.Empty], Path.Combine(context.Folder, ProfileSaves.StatesFolder), subfolders: false, copies);
        }
    }

    /// <summary>
    /// Dolphin's user folder (<c>User</c> beside it when it's portable): the GameCube's memory cards (each region's
    /// folder of saves into one, as the profile's override has it), or the Wii's whole NAND.
    /// </summary>
    private static void FindDolphin(SaveContext context, string systemId, List<SaveCopy> copies)
    {
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        var user = File.Exists(Path.Combine(program, "portable.txt")) ? Path.Combine(program, "User")
            : OperatingSystem.IsWindows() ? DolphinWindowsUser(context)
            : Path.Combine(context.HomeDir, ".local", "share", "dolphin-emu");
        if (systemId == "wii")
        {
            AddTree(Path.Combine(user, "Wii"), Path.Combine(context.Folder, "nand"), copies);
            return;
        }

        var gc = Path.Combine(user, "GC");
        if (!Directory.Exists(gc))
        {
            return;
        }

        foreach (var region in Directory.EnumerateDirectories(gc))
        {
            AddTree(Path.Combine(region, "Card A"), Path.Combine(context.Folder, "Card A"), copies);
            AddTree(Path.Combine(region, "Card B"), Path.Combine(context.Folder, "Card B"), copies);
        }

        foreach (var card in Directory.EnumerateFiles(gc, "MemoryCard*.raw"))
        {
            copies.Add(new SaveCopy(card, Path.Combine(context.Folder, Path.GetFileName(card))));
        }
    }

    /// <summary>Dolphin on Windows: Documents' "Dolphin Emulator" when it's there (older installs), else the roaming one.</summary>
    private static string DolphinWindowsUser(SaveContext context)
    {
        var documents = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Dolphin Emulator");
        return Directory.Exists(documents) ? documents : Path.Combine(context.ApplicationData, "Dolphin Emulator");
    }

    /// <summary>
    /// The files in <paramref name="folder"/> named <paramref name="stem"/> then '.' and one of <paramref name="suffixes"/>
    /// ('' for any), and in its subfolders one level down when <paramref name="subfolders"/>, each to
    /// <paramref name="to"/> itself.
    /// </summary>
    private static void AddNamed(string folder, string stem, IReadOnlyList<string> suffixes, string to, bool subfolders, List<SaveCopy> copies)
    {
        if (!Directory.Exists(folder))
        {
            return;
        }

        foreach (var file in Directory.EnumerateFiles(folder, stem + ".*"))
        {
            var rest = Path.GetFileName(file)[stem.Length..];
            if (suffixes.Any(s => rest.StartsWith(s, StringComparison.OrdinalIgnoreCase)))
            {
                copies.Add(new SaveCopy(file, Path.Combine(to, Path.GetFileName(file))));
            }
        }

        if (!subfolders)
        {
            return;
        }

        foreach (var sub in Directory.EnumerateDirectories(folder))
        {
            AddNamed(sub, stem, suffixes, to, subfolders: false, copies);
        }
    }

    /// <summary>Every file under <paramref name="folder"/>, to the same place under <paramref name="to"/>.</summary>
    private static void AddTree(string folder, string to, List<SaveCopy> copies)
    {
        if (!Directory.Exists(folder))
        {
            return;
        }

        foreach (var file in Directory.EnumerateFiles(folder, "*", SearchOption.AllDirectories))
        {
            copies.Add(new SaveCopy(file, Path.Combine(to, Path.GetRelativePath(folder, file))));
        }
    }

    private static string Resolve(string path, string home) => Path.GetFullPath(Path.IsPathRooted(path) ? path : Path.Combine(home, path));

    /// <summary>A folder in retroarch.cfg: <c>:\x</c> (RetroArch's own notation) and a relative path are from <paramref name="home"/>, RetroArch's program folder.</summary>
    internal static string RetroArchPath(string value, string home) =>
        Resolve(value.StartsWith(':') ? Path.Combine(home, value[1..].TrimStart('/', '\\').Replace('\\', Path.DirectorySeparatorChar)) : value, home);

    /// <summary>
    /// A config's <c>key = "value"</c> (RetroArch) or <c>key value</c> (MAME, Mednafen) lines, unquoted, outside sections;
    /// an unreadable or missing file has none.
    /// </summary>
    internal static Dictionary<string, string> ReadKeys(string file, char separator)
    {
        var keys = new Dictionary<string, string>(StringComparer.Ordinal);
        if (!File.Exists(file))
        {
            return keys;
        }

        foreach (var raw in File.ReadLines(file))
        {
            var line = raw.Trim();
            var at = separator == '=' ? line.IndexOf('=', StringComparison.Ordinal) : line.IndexOfAny([' ', '\t']);
            if (line.Length == 0 || line[0] is '#' or ';' or '[' || at <= 0)
            {
                continue;
            }

            keys.TryAdd(line[..at].Trim(), line[(at + 1)..].Trim().Trim('"'));
        }

        return keys;
    }
}

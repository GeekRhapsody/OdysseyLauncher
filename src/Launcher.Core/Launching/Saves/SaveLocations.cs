using Launcher.Core.Platform;
using Launcher.Core.Scraping;

namespace Launcher.Core.Launching.Saves;

/// <summary>What a player set for one PC game's saves (A5 Profiles, "PC games"; <c>userdata.db</c>).</summary>
/// <param name="OwnPaths">Folders or files the player gave, stored as <see cref="SavePaths.Placeholderise"/> writes them.</param>
/// <param name="ChosenEntry">The manifest entry the player chose; '' for none; null to match one.</param>
/// <param name="SteamCloudOff">The player turned Steam Cloud off for the game, so its saves can be swapped.</param>
public sealed record GameSaveSettings(IReadOnlyList<string> OwnPaths, string? ChosenEntry, bool SteamCloudOff)
{
    public static readonly GameSaveSettings None = new([], null, false);
}

/// <summary>
/// Where a PC game's saves are, and whose rule says so (A5 Profiles, "PC games"). <see cref="Shared"/> says why they
/// can't be swapped; the locations are then empty.
/// </summary>
/// <param name="Entry">The manifest entry's title, when the manifest gave them.</param>
public sealed record SaveRule(bool Own, string? Entry, IReadOnlyList<SaveLocation> Locations, string? Shared)
{
    public bool Swaps => Shared is null;

    /// <summary>Shared because where the game saves isn't known (not because of Steam Cloud or the player's choice): worth looking after it has run.</summary>
    public bool Unknown { get; init; }

    /// <summary>The Steam emulator's cloud folder, when it's one of the locations: added for the player, not given (<see cref="SteamEmulator"/>).</summary>
    public SaveLocation? EmulatorCloud { get; init; }

    public static SaveRule SharedBecause(string why, string? entry = null) => new(false, entry, [], why);

    /// <summary>Shared because where the game saves isn't known.</summary>
    public static SaveRule NotKnown(string why, string? entry = null) => new(false, entry, [], why) { Unknown = true };
}

/// <summary>
/// Finds a PC game's save locations (A5 Profiles, "PC games"), in order: the player's own; the manifest entry the player
/// chose; the entry of its Steam app id; the entry of its title, exactly or nearly (<see cref="TitleMatcher"/>).
/// Does file I/O (the manifest, Steam's libraries, a shortcut): not on the main thread.
/// </summary>
public sealed class SaveLocations(SaveManifest? manifest, ISteamClient? steam, SaveRoots roots)
{
    /// <summary>How alike a title and an entry's must be for the entry to be the game's.</summary>
    public const double MinSimilarity = 0.85;

    /// <summary>The folders the manifest's placeholders stand for here.</summary>
    public SaveRoots Roots => roots;

    public SaveRule For(string title, string gamePath, GameSaveSettings settings)
    {
        ArgumentNullException.ThrowIfNull(title);
        ArgumentNullException.ThrowIfNull(gamePath);
        ArgumentNullException.ThrowIfNull(settings);
        var appId = SteamShortcut.ReadAppId(gamePath);
        var target = appId is not null ? null
            : Path.GetExtension(gamePath).Equals(".lnk", StringComparison.OrdinalIgnoreCase) ? ShellLink.TargetOf(gamePath) : gamePath;
        if (settings.OwnPaths.Count > 0)
        {
            var own = SavePaths.Own(settings.OwnPaths, roots);
            if (own.Count == 0)
            {
                return SaveRule.SharedBecause("The save locations you gave can't be found on this computer.");
            }

            var (withCloud, ownCloud) = Emulated(own, Path.GetDirectoryName(target));
            return new SaveRule(true, null, withCloud, null) { EmulatorCloud = ownCloud };
        }

        if (settings.ChosenEntry is "")
        {
            return SaveRule.SharedBecause("You chose no entry from Ludusavi's list and gave no save folder.");
        }

        if (manifest?.Info is null)
        {
            return SaveRule.NotKnown("Ludusavi's list of save locations isn't downloaded yet.");
        }

        var entry = settings.ChosenEntry is { } chosen ? manifest.Find(chosen)
            : appId is { } id ? manifest.FindBySteamId(id) ?? ByTitle(title)
            : ByTitle(title);
        if (entry is null)
        {
            return SaveRule.NotKnown("Ludusavi's list doesn't have this game. Give its save folder on its Saves page (X on the game).");
        }

        var baseFolder = BaseFolder(entry, target, appId);
        var steamGame = appId is not null || InSteamLibrary(baseFolder);
        if (entry.SteamCloud && steamGame && !settings.SteamCloudOff)
        {
            return SaveRule.SharedBecause("Steam Cloud keeps its saves. Turn Steam Cloud off for it in Steam, then say so on its Saves page.", entry.Title);
        }

        var (locations, needBase) = Locations(entry, baseFolder, steamGame, appId);

        // Steam's userdata is Steam Cloud's own copy, whatever the entry says of Steam Cloud.
        if (steamGame && !settings.SteamCloudOff && locations.Exists(l => l.Key == "root" && l.Pattern.StartsWith("userdata/", StringComparison.Ordinal)))
        {
            return SaveRule.SharedBecause("Steam Cloud keeps its saves. Turn Steam Cloud off for it in Steam, then say so on its Saves page.", entry.Title);
        }

        if (locations.Count > 0)
        {
            var (swapped, cloud) = steamGame ? (locations, null) : Emulated(locations, baseFolder ?? Path.GetDirectoryName(target));
            return new SaveRule(false, entry.Title, SavePaths.Named(swapped), null) { EmulatorCloud = cloud };
        }

        if (entry.Registry && !needBase)
        {
            return SaveRule.SharedBecause("It keeps its saves in the Windows registry, which isn't swapped yet.", entry.Title);
        }

        return SaveRule.NotKnown(needBase
            ? "Its saves are in the game's own folder, which wasn't found from its file. Give its save folder on its Saves page, or choose another entry there."
            : "Ludusavi's list has no save location for it on this computer (only for other systems, or other stores' folders that hold no saves here).", entry.Title);
    }

    /// <summary>
    /// The entry whose title is the game's, normalised, else the most alike at least <see cref="MinSimilarity"/> with
    /// the same numbers (a sequel's "3" or "II" isn't its first game's save), at least half the words of the longer
    /// ("Grapple" isn't "Grapple Dogs: Cosmic Canines") and two words at least on both sides ("Overlord" isn't
    /// "Overload"): a wrong entry would swap another game's saves.
    /// </summary>
    private SaveEntry? ByTitle(string title)
    {
        var norm = TitleMatcher.Normalise(title);
        var words = norm.Split(' ');
        var numbers = Numbers(words);
        string? best = null;
        var bestScore = MinSimilarity;
        foreach (var candidate in manifest!.Titles())
        {
            if (candidate.Norm == norm)
            {
                return manifest.Find(candidate.Title);
            }

            var score = TitleMatcher.SimilarityOfNormalised(norm, candidate.Norm);
            if (score < bestScore)
            {
                continue;
            }

            var theirs = candidate.Norm.Split(' ');
            var fewer = Math.Min(words.Length, theirs.Length);
            if (fewer < 2 || fewer * 2 < Math.Max(words.Length, theirs.Length) || Numbers(theirs) != numbers)
            {
                continue;
            }

            if (score >= bestScore && (best is null || score > bestScore))
            {
                (best, bestScore) = (candidate.Title, score);
            }
        }

        return best is null ? null : manifest.Find(best);
    }

    /// <summary>A title's numbers, in order: its digits and its Roman numerals from II to XX.</summary>
    private static string Numbers(string[] words) =>
        string.Join(' ', words.Where(w => w.All(char.IsAsciiDigit) || RomanNumerals.Contains(w)));

    private static readonly HashSet<string> RomanNumerals =
        ["ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"];

    /// <summary>
    /// The entry's paths for this OS and the game's store (another store's too when it holds saves here: see
    /// <see cref="MaybeThisCopys"/>), resolved; those that can't be are left out. Also whether
    /// any was left out only because the game's install folder wasn't found.
    /// </summary>
    private (List<SaveLocation> Locations, bool NeedBase) Locations(SaveEntry entry, string? baseFolder, bool steamGame, uint? appId)
    {
        var os = OperatingSystem.IsWindows() ? "windows" : "linux";
        var folders = new SavePaths.GameFolders(
            baseFolder, entry.InstallDirs.Count > 0 ? entry.InstallDirs[0] : entry.Title, appId?.ToString(System.Globalization.CultureInfo.InvariantCulture),
            steamGame ? steam?.SteamFolder : null);
        var locations = new List<SaveLocation>();
        var needBase = false;
        foreach (var path in entry.Paths)
        {
            var forThisCopy = ForThisCopy(path, steamGame);
            if ((path.Os is not null && path.Os != os) || !(forThisCopy || MaybeThisCopys(path, steamGame)))
            {
                continue;
            }

            if (SavePaths.Resolve(path.Path, roots, folders) is { } location)
            {
                if (!locations.Contains(location) && (forThisCopy || SavePaths.Files(location).Any()))
                {
                    locations.Add(location);
                }
            }
            else if (baseFolder is null && (path.Path.StartsWith("<base>", StringComparison.Ordinal) || path.Path.StartsWith("<root>", StringComparison.Ordinal)))
            {
                needBase = true;
            }
        }

        return (locations, needBase);
    }

    /// <summary>
    /// Whether a path is for this copy of the game: one for any store; Steam's for a Steam copy, and Steam's inside the
    /// game's own folder (<c>&lt;base&gt;/...</c>) for any copy, as a game's folder is laid out the same whoever sold
    /// it (PCGamingWiki lists most under Steam alone). The other stores' are left out: a shortcut's store isn't known,
    /// and the Microsoft Store's are its Xbox app's, which its cloud syncs.
    /// </summary>
    private static bool ForThisCopy(SavePath path, bool steamGame) =>
        path.Store is null || (path.Store == "steam" && (steamGame || path.Path.StartsWith("<base>/", StringComparison.Ordinal)));

    /// <summary>
    /// Whether a store's path may be this copy's, which is so when the folder holds saves already: a copy whose store
    /// isn't known (a shortcut, a program) can be any store's, or a stand-in for one (a Steam emulator writes Steam's
    /// folders). Not the Microsoft Store's (its cloud syncs them) nor a store's <c>&lt;root&gt;</c> (its own folders).
    /// </summary>
    private static bool MaybeThisCopys(SavePath path, bool steamGame) =>
        !steamGame && path.Store is not ("microsoft" or null) && !path.Path.StartsWith("<root>", StringComparison.Ordinal);

    /// <summary>
    /// The locations and, for a copy run through a Steam emulator, the emulator's Steam Cloud folder (also returned on
    /// its own): the game takes its saves back from there when its folders are empty, so a profile's game would start
    /// with another's (<see cref="SteamEmulator"/>). Only once the folder is there: a game that doesn't use it (Dungeon
    /// Warfare 3) would show a location that's never written; one that does is caught up at its next launch. A Steam
    /// game's cloud is Steam's, kept shared unless the player turned it off.
    /// </summary>
    private (List<SaveLocation> Locations, SaveLocation? Cloud) Emulated(List<SaveLocation> locations, string? gameFolder) =>
        SteamEmulator.CloudFolder(gameFolder, roots) is { } cloud && !locations.Contains(cloud) && Directory.Exists(Path.Combine(cloud.Root, cloud.Pattern))
            ? ([.. locations, cloud], cloud)
            : (locations, null);

    /// <summary>
    /// The game's install folder: Steam's for a Steam game; else, from what the game's file is (<paramref name="target"/>,
    /// a shortcut's target or the file itself), the folder one of the entry's programs is in (<c>launch</c>, whatever
    /// the folder is named), else the first folder named one of its install folders up from it.
    /// </summary>
    private string? BaseFolder(SaveEntry entry, string? target, uint? appId)
    {
        if (appId is { } id)
        {
            return steam?.InstallFolder(id);
        }

        if (target is null)
        {
            return null;
        }

        var comparison = OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal;
        foreach (var launch in entry.Launches)
        {
            var program = Path.DirectorySeparatorChar + launch.Replace('/', Path.DirectorySeparatorChar);
            if (target.EndsWith(program, comparison) && target.Length > program.Length)
            {
                return target[..^program.Length];
            }
        }

        for (var folder = Path.GetDirectoryName(target); folder is not null; folder = Path.GetDirectoryName(folder))
        {
            var name = Path.GetFileName(folder);
            if (entry.InstallDirs.Any(d => string.Equals(d, name, StringComparison.OrdinalIgnoreCase)))
            {
                return folder;
            }
        }

        return null;
    }

    /// <summary>Whether an install folder is a Steam library's (<c>steamapps/common/&lt;folder&gt;</c>): a Steam copy, run through Steam even from its program.</summary>
    private static bool InSteamLibrary(string? folder) =>
        folder is not null && Path.GetDirectoryName(folder) is { } common
        && string.Equals(Path.GetFileName(common), "common", StringComparison.OrdinalIgnoreCase)
        && string.Equals(Path.GetFileName(Path.GetDirectoryName(common)), "steamapps", StringComparison.OrdinalIgnoreCase);
}

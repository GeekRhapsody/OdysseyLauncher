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

    public static SaveRule SharedBecause(string why, string? entry = null) => new(false, entry, [], why);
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

    public SaveRule For(string title, string gamePath, GameSaveSettings settings)
    {
        ArgumentNullException.ThrowIfNull(title);
        ArgumentNullException.ThrowIfNull(gamePath);
        ArgumentNullException.ThrowIfNull(settings);
        if (settings.OwnPaths.Count > 0)
        {
            var own = settings.OwnPaths.Select(p => SavePaths.Own(p, roots)).OfType<SaveLocation>().ToList();
            return own.Count > 0 ? new SaveRule(true, null, own, null) : SaveRule.SharedBecause("The save locations you gave can't be found on this computer.");
        }

        if (settings.ChosenEntry is "")
        {
            return SaveRule.SharedBecause("You chose no entry from Ludusavi's list and gave no save folder.");
        }

        if (manifest?.Info is null)
        {
            return SaveRule.SharedBecause("Ludusavi's list of save locations isn't downloaded yet.");
        }

        var appId = SteamShortcut.ReadAppId(gamePath);
        var entry = settings.ChosenEntry is { } chosen ? manifest.Find(chosen)
            : appId is { } id ? manifest.FindBySteamId(id) ?? ByTitle(title)
            : ByTitle(title);
        if (entry is null)
        {
            return SaveRule.SharedBecause("Ludusavi's list doesn't have this game. Give its save folder in its options.");
        }

        if (entry.SteamCloud && appId is not null && !settings.SteamCloudOff)
        {
            return SaveRule.SharedBecause("Steam Cloud keeps its saves. Turn Steam Cloud off for it in Steam, then say so in its options.", entry.Title);
        }

        var locations = Locations(entry, gamePath, appId);
        if (locations.Count > 0)
        {
            return new SaveRule(false, entry.Title, locations, null);
        }

        return SaveRule.SharedBecause(entry.Registry
            ? "It keeps its saves in the Windows registry, which isn't swapped yet."
            : "Ludusavi's list has no save location for it on this computer.", entry.Title);
    }

    /// <summary>The entry whose title is the game's, normalised, else the most alike at least <see cref="MinSimilarity"/>.</summary>
    private SaveEntry? ByTitle(string title)
    {
        var norm = TitleMatcher.Normalise(title);
        string? best = null;
        var bestScore = MinSimilarity;
        foreach (var candidate in manifest!.Titles())
        {
            if (candidate.Norm == norm)
            {
                return manifest.Find(candidate.Title);
            }

            var score = TitleMatcher.SimilarityOfNormalised(norm, candidate.Norm);
            if (score >= bestScore && (best is null || score > bestScore))
            {
                (best, bestScore) = (candidate.Title, score);
            }
        }

        return best is null ? null : manifest.Find(best);
    }

    /// <summary>The entry's paths for this OS and the game's store, resolved; those that can't be are left out.</summary>
    private List<SaveLocation> Locations(SaveEntry entry, string gamePath, uint? appId)
    {
        var os = OperatingSystem.IsWindows() ? "windows" : "linux";
        var folders = new SavePaths.GameFolders(
            BaseFolder(entry, gamePath, appId), entry.InstallDirs.Count > 0 ? entry.InstallDirs[0] : entry.Title, appId?.ToString(System.Globalization.CultureInfo.InvariantCulture));
        var locations = new List<SaveLocation>();
        foreach (var path in entry.Paths)
        {
            // A store's path is for a game of that store: Steam's for a Steam game. A shortcut's store isn't known, so
            // another store's paths are left out (the Microsoft Store's are its Xbox app's, which its cloud syncs).
            var store = path.Store is null || (path.Store == "steam" && appId is not null);
            if ((path.Os is not null && path.Os != os) || !store)
            {
                continue;
            }

            if (SavePaths.Resolve(path.Path, roots, folders) is { } location && !locations.Contains(location))
            {
                locations.Add(location);
            }
        }

        return locations;
    }

    /// <summary>
    /// The game's install folder: Steam's for a Steam game; else the first folder named one of the entry's install
    /// folders up from what the game's file is (a shortcut's target, or the file itself).
    /// </summary>
    private string? BaseFolder(SaveEntry entry, string gamePath, uint? appId)
    {
        if (appId is { } id)
        {
            return steam?.InstallFolder(id);
        }

        var target = Path.GetExtension(gamePath).Equals(".lnk", StringComparison.OrdinalIgnoreCase) ? ShellLink.TargetOf(gamePath) : gamePath;
        for (var folder = target is null ? null : Path.GetDirectoryName(target); folder is not null; folder = Path.GetDirectoryName(folder))
        {
            var name = Path.GetFileName(folder);
            if (entry.InstallDirs.Any(d => string.Equals(d, name, StringComparison.OrdinalIgnoreCase)))
            {
                return folder;
            }
        }

        return null;
    }
}

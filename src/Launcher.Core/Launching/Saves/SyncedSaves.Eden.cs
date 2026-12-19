namespace Launcher.Core.Launching.Saves;

/// <summary>
/// What a Switch or Switch 2 game's save needs to be found in a profile's Eden NAND: its title id (A5 RomM, "Title
/// ids") and the folder name of the NAND's current Eden user (<see cref="EdenUsers.Current"/>), when they're known.
/// </summary>
public sealed record SwitchGame(string? TitleId, string? User);

// Eden and its forks (A5 RomM, "Save sync", eden): a game's save is its title folder in the profile's NAND,
// nand/user/save/0000000000000000/<user>/<title id>, which travels as one zip named after the title id, its names
// relative to the title folder, so each computer's own Eden user takes it.
public static partial class SyncedSaves
{
    /// <summary>Where the users' save folders are in the profile's system folder, with '/'.</summary>
    private const string EdenSaveFolders = "nand/" + EdenUsers.SaveFolders;

    /// <summary>
    /// A Switch game's save: the title folder the game wrote in a session (under whichever user: a fork may name its
    /// users' folders its own way), else its current user's. Without a title id, the title folder it wrote, the newest
    /// when it wrote several. None without either.
    /// </summary>
    private static List<SyncedSave> Eden(string folder, SwitchGame? game, IReadOnlyCollection<string> learned)
    {
        var written = learned.Where(p => EdenTitle(p) is not null).ToList();
        var title = game?.TitleId;
        if (title is null && Newest(folder, written) is { } newest)
        {
            return [EdenSave(EdenTitle(newest)!, newest)];
        }

        if (title is null)
        {
            return [];
        }

        var place = written.FindLast(p => EdenTitle(p) == title)
            ?? (game?.User is { } user ? $"{EdenSaveFolders}/{user}/{title}" : null);
        return place is null ? [] : [EdenSave(title, place)];
    }

    /// <summary>The save of <paramref name="title"/> in the title folder <paramref name="place"/> (relative to the system folder), as one zip.</summary>
    internal static SyncedSave EdenSave(string title, string place) => new(Autosave, title + ".zip", ["."], Zipped: true) { Whole = place };

    /// <summary>The title id of a learned path that's a user's title folder in the NAND (<c>nand/user/save/0000000000000000/&lt;user&gt;/&lt;id&gt;</c>), or null.</summary>
    internal static string? EdenTitle(string path)
    {
        var parts = path.Split('/');
        return path.StartsWith(EdenSaveFolders + "/", StringComparison.Ordinal) && parts.Length == 6 && EdenUsers.IsUser(parts[4])
            && Launching.TitleId.SwitchBase(parts[5]) is { } title && title == parts[5]
            ? title
            : null;
    }

    /// <summary>The users' title folders with a file written since <paramref name="since"/>, relative to the system folder.</summary>
    private static List<string> EdenWritten(string folder, DateTimeOffset since)
    {
        var root = Path.Combine(folder, "nand", EdenUsers.SaveFolders);
        var written = new List<string>();
        if (!Directory.Exists(root))
        {
            return written;
        }

        foreach (var user in new DirectoryInfo(root).EnumerateDirectories().Where(d => EdenUsers.IsUser(d.Name)))
        {
            written.AddRange(user.EnumerateDirectories()
                .Where(title => title.EnumerateFiles("*", SearchOption.AllDirectories).Any(f => f.LastWriteTimeUtc >= since.UtcDateTime))
                .Select(title => $"{EdenSaveFolders}/{user.Name}/{title.Name}")
                .Where(path => EdenTitle(path) is not null));
        }

        return written;
    }

    /// <summary>Of the title folders, the one written last that's still there.</summary>
    private static string? Newest(string folder, List<string> places) =>
        places.Select(p => (Place: p, Info: new DirectoryInfo(Path.Combine(folder, p))))
            .Where(p => p.Info.Exists)
            .OrderByDescending(p => p.Info.LastWriteTimeUtc)
            .Select(p => p.Place)
            .FirstOrDefault();
}

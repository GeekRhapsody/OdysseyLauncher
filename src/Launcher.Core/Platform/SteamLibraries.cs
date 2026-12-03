namespace Launcher.Core.Platform;

/// <summary>
/// Where Steam installed a game (A5 Profiles, "PC games": the manifest's <c>&lt;base&gt;</c>): Steam's library folders
/// are listed in <c>steamapps/libraryfolders.vdf</c> under its own folder, and each library's
/// <c>steamapps/appmanifest_&lt;id&gt;.acf</c> names an installed game's folder (<c>installdir</c>) in its
/// <c>steamapps/common</c>.
/// </summary>
internal static class SteamLibraries
{
    /// <summary>Bigger than any library list or app manifest Steam writes; a bigger file isn't read.</summary>
    private const long MaxBytes = 4 * 1024 * 1024;

    /// <summary>The game's install folder, or null if no library of Steam's at <paramref name="steamRoot"/> has it.</summary>
    public static string? InstallFolder(string steamRoot, uint appId)
    {
        foreach (var library in Libraries(steamRoot))
        {
            var manifest = Path.Combine(library, "steamapps", $"appmanifest_{appId}.acf");
            if (Read(manifest) is { } app && KeyValues.Text(KeyValues.Find(app, "AppState"), "installdir") is { Length: > 0 } folder)
            {
                return Path.Combine(library, "steamapps", "common", folder);
            }
        }

        return null;
    }

    /// <summary>Steam's own folder, then each library <c>libraryfolders.vdf</c> lists.</summary>
    private static List<string> Libraries(string steamRoot)
    {
        var libraries = new List<string> { steamRoot };
        if (KeyValues.Find(Read(Path.Combine(steamRoot, "steamapps", "libraryfolders.vdf")), "libraryfolders") is not { } folders)
        {
            return libraries;
        }

        foreach (var entry in folders.Values)
        {
            if (KeyValues.Text(entry as Dictionary<string, object>, "path") is { Length: > 0 } path
                && !libraries.Exists(l => string.Equals(Path.GetFullPath(l), Path.GetFullPath(path), StringComparison.OrdinalIgnoreCase)))
            {
                libraries.Add(path);
            }
        }

        return libraries;
    }

    private static Dictionary<string, object>? Read(string file)
    {
        try
        {
            var info = new FileInfo(file);
            return info.Exists && info.Length <= MaxBytes ? KeyValues.Parse(File.ReadAllText(file)) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }
}

using System.Globalization;

namespace Launcher.Core.Platform;

/// <summary>A game Steam has installed, from its app manifest (A5, "Windows and Steam games").</summary>
/// <param name="Name">The manifest's <c>name</c>: the game's name in Steam.</param>
internal sealed record SteamApp(uint AppId, string Name);

/// <summary>What Steam's libraries hold now (<see cref="SteamLibraries.Installed"/>).</summary>
/// <param name="Apps">The apps fully installed in the libraries that can be read, by app id.</param>
/// <param name="OutOfReach">
/// The apps <c>libraryfolders.vdf</c> lists in a library whose folder isn't there now (an external drive unplugged):
/// neither installed nor uninstalled, as far as anyone can tell.
/// </param>
internal sealed record SteamInstalls(IReadOnlyList<SteamApp> Apps, IReadOnlySet<uint> OutOfReach);

/// <summary>
/// Steam's library folders are listed in <c>steamapps/libraryfolders.vdf</c> under its own folder, each with the apps
/// it holds, and each library's <c>steamapps/appmanifest_&lt;id&gt;.acf</c> names an installed game and its folder
/// (<c>installdir</c>) in its <c>steamapps/common</c>: where Steam installed a game (A5 Profiles, "PC games": the
/// manifest's <c>&lt;base&gt;</c>), and which games it has installed (A5, "Windows and Steam games").
/// </summary>
internal static class SteamLibraries
{
    /// <summary>Bigger than any library list or app manifest Steam writes; a bigger file isn't read.</summary>
    private const long MaxBytes = 4 * 1024 * 1024;

    /// <summary>The manifest's <c>StateFlags</c> bit Steam sets once an app is fully installed (an update pending keeps it).</summary>
    private const uint FullyInstalled = 4;

    /// <summary>Steamworks Common Redistributables: installed with many games, and nothing to play.</summary>
    private const uint Redistributables = 228980;

    /// <summary>Steam's compatibility tools, which it installs as apps: nothing to play either.</summary>
    private static readonly string[] ToolPrefixes = ["Proton ", "Steam Linux Runtime"];

    /// <summary>The game's install folder, or null if no library of Steam's at <paramref name="steamRoot"/> has it.</summary>
    public static string? InstallFolder(string steamRoot, uint appId)
    {
        foreach (var library in Libraries(steamRoot))
        {
            var manifest = Path.Combine(library.Path, "steamapps", $"appmanifest_{appId}.acf");
            if (Read(manifest) is { } app && KeyValues.Text(KeyValues.Find(app, "AppState"), "installdir") is { Length: > 0 } folder)
            {
                return Path.Combine(library.Path, "steamapps", "common", folder);
            }
        }

        return null;
    }

    /// <summary>
    /// The apps fully installed in the libraries of Steam's at <paramref name="steamRoot"/>, leaving out Steam's
    /// redistributables and compatibility tools; a manifest that can't be read, or has no id or name, is skipped. Reads
    /// files: not on the main thread.
    /// </summary>
    public static SteamInstalls Installed(string steamRoot)
    {
        var apps = new SortedDictionary<uint, SteamApp>();
        var outOfReach = new HashSet<uint>();
        foreach (var library in Libraries(steamRoot))
        {
            var steamapps = Path.Combine(library.Path, "steamapps");
            if (!Directory.Exists(steamapps))
            {
                outOfReach.UnionWith(library.Apps);
                continue;
            }

            foreach (var manifest in Manifests(steamapps))
            {
                if (App(manifest) is { } app)
                {
                    apps.TryAdd(app.AppId, app);
                }
            }
        }

        return new SteamInstalls([.. apps.Values], outOfReach);
    }

    private static string[] Manifests(string steamapps)
    {
        try
        {
            return Directory.GetFiles(steamapps, "appmanifest_*.acf");
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // Gone since it was looked for, or not ours to list: as good as a library with nothing installed.
            return [];
        }
    }

    private static SteamApp? App(string manifest)
    {
        var state = KeyValues.Find(Read(manifest), "AppState");
        var appId = KeyValues.Number(state, "appid");
        var name = KeyValues.Text(state, "name")?.Trim();
        if (appId == 0 || string.IsNullOrEmpty(name) || (KeyValues.Number(state, "StateFlags") & FullyInstalled) == 0
            || appId == Redistributables || Array.Exists(ToolPrefixes, p => name.StartsWith(p, StringComparison.OrdinalIgnoreCase)))
        {
            return null;
        }

        return new SteamApp(appId, name);
    }

    /// <summary>Steam's own folder, then each library <c>libraryfolders.vdf</c> lists, with the app ids it lists in each.</summary>
    private static List<(string Path, List<uint> Apps)> Libraries(string steamRoot)
    {
        var libraries = new List<(string Path, List<uint> Apps)> { (steamRoot, []) };
        if (KeyValues.Find(Read(Path.Combine(steamRoot, "steamapps", "libraryfolders.vdf")), "libraryfolders") is not { } folders)
        {
            return libraries;
        }

        foreach (var entry in folders.Values)
        {
            var folder = entry as Dictionary<string, object>;
            if (KeyValues.Text(folder, "path") is not { Length: > 0 } path)
            {
                continue;
            }

            var index = libraries.FindIndex(l => string.Equals(Path.GetFullPath(l.Path), Path.GetFullPath(path), StringComparison.OrdinalIgnoreCase));
            if (index < 0)
            {
                libraries.Add((path, []));
                index = libraries.Count - 1;
            }

            libraries[index].Apps.AddRange(AppIds(KeyValues.Find(folder, "apps")));
        }

        return libraries;
    }

    private static IEnumerable<uint> AppIds(Dictionary<string, object>? apps)
    {
        foreach (var key in apps?.Keys ?? Enumerable.Empty<string>())
        {
            if (uint.TryParse(key, NumberStyles.None, CultureInfo.InvariantCulture, out var appId) && appId != 0)
            {
                yield return appId;
            }
        }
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

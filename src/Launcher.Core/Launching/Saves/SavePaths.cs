using System.Text;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// A place a PC game keeps saves (A5 Profiles, "PC games"): a folder it starts from (<paramref name="Root"/>, what a
/// placeholder of Ludusavi's manifest stands for), and a glob under it. A profile's copy keeps its files' paths from
/// the root under <paramref name="Key"/>: '' for most (the root is the folder above what's kept: see
/// <see cref="SavePaths.Named"/>), a folder of the player's own's name, or a name of its own where two would mix
/// (<c>Saves (2)</c>). So the copy survives another Windows user, drive or install folder.
/// </summary>
public sealed record SaveLocation(string Key, string Root, string Pattern);

/// <summary>The folders the manifest's placeholders stand for on this computer, for this user.</summary>
public sealed record SaveRoots(
    string Home, string AppData, string LocalAppData, string Documents, string Public, string ProgramData, string WindowsDir,
    string XdgData, string XdgConfig, string UserName)
{
    /// <summary>This computer's.</summary>
    public static SaveRoots Current()
    {
        var home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        return new SaveRoots(
            home,
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),
            Environment.GetEnvironmentVariable("PUBLIC") ?? string.Empty,
            Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),
            Environment.GetFolderPath(Environment.SpecialFolder.Windows),
            Environment.GetEnvironmentVariable("XDG_DATA_HOME") is { Length: > 0 } data ? data : Path.Combine(home, ".local", "share"),
            Environment.GetEnvironmentVariable("XDG_CONFIG_HOME") is { Length: > 0 } config ? config : Path.Combine(home, ".config"),
            Environment.UserName);
    }

    /// <summary>
    /// The placeholders a folder can start with, the longest first, as a path of the player's own is stored. Windows'
    /// on Windows, Linux's elsewhere; empty ones left out.
    /// </summary>
    public IReadOnlyList<(string Name, string Folder)> Named()
    {
        List<(string, string)> named = OperatingSystem.IsWindows()
            ? [("winLocalAppDataLow", Path.Combine(Home, "AppData", "LocalLow")), ("winLocalAppData", LocalAppData), ("winAppData", AppData),
               ("winDocuments", Documents), ("winPublic", Public), ("winProgramData", ProgramData), ("winDir", WindowsDir), ("home", Home)]
            : [("xdgData", XdgData), ("xdgConfig", XdgConfig), ("home", Home)];
        named.RemoveAll(n => n.Item2.Length == 0);
        named.Sort((a, b) => b.Item2.Length.CompareTo(a.Item2.Length));
        return named;
    }

    /// <summary>The folder a placeholder at the start of a path stands for, or null when it isn't one of these.</summary>
    public string? Folder(string name) => name switch
    {
        "home" => Home,
        "winAppData" => AppData,
        "winLocalAppData" => LocalAppData,
        "winLocalAppDataLow" => Path.Combine(Home, "AppData", "LocalLow"),
        "winDocuments" => Documents,
        "winPublic" => Public,
        "winProgramData" => ProgramData,
        "winDir" => WindowsDir,
        "xdgData" => XdgData,
        "xdgConfig" => XdgConfig,
        _ => null,
    } is { Length: > 0 } folder ? folder : null;
}

/// <summary>Turning the manifest's paths, and the player's own, into <see cref="SaveLocation"/>s, and finding their files.</summary>
public static class SavePaths
{
    private static readonly Regex Placeholder = new("<([A-Za-z]+)>", RegexOptions.CultureInvariant);

    private static readonly StringComparer PathComparer = OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;

    /// <summary>A game's install folder and what it's known by, for <c>&lt;base&gt;</c>, <c>&lt;root&gt;</c> and <c>&lt;game&gt;</c>.</summary>
    /// <param name="SteamFolder">Steam's own folder, for a Steam game: <c>&lt;root&gt;/userdata</c> is there, whichever library the game is in.</param>
    public sealed record GameFolders(string? Base, string Game, string? StoreGameId, string? SteamFolder = null);

    /// <summary>
    /// A manifest path for this computer: its first placeholder is where it starts (the <see cref="SaveLocation.Key"/>),
    /// the others are replaced (<c>&lt;storeUserId&gt;</c> by <c>*</c>: every Steam user). A path from a drive
    /// (<c>C:/Users/&lt;osUserName&gt;/...</c>, a few of the manifest's) starts from the drive, <c>drive-C</c>. Null when
    /// it starts with neither, or uses a placeholder that isn't known here (<c>&lt;base&gt;</c> of a game whose folder
    /// wasn't found).
    /// </summary>
    public static SaveLocation? Resolve(string path, SaveRoots roots, GameFolders game)
    {
        ArgumentNullException.ThrowIfNull(path);
        ArgumentNullException.ThrowIfNull(roots);
        ArgumentNullException.ThrowIfNull(game);
        var first = Placeholder.Match(path);
        var drive = path.Length >= 3 && char.IsAsciiLetter(path[0]) && path[1] == ':' && path[2] == '/';
        if (!drive && (!first.Success || first.Index != 0))
        {
            return null;
        }

        var key = drive ? $"drive-{char.ToUpperInvariant(path[0])}" : first.Groups[1].Value;
        var root = drive ? path[..2] + Path.DirectorySeparatorChar : key switch
        {
            "base" => game.Base,
            "root" when game.SteamFolder is { } steam && path.AsSpan(first.Length).StartsWith("/userdata/", StringComparison.Ordinal) => steam,
            "root" => game.Base is null ? null : Root(game.Base),
            _ => roots.Folder(key),
        };
        if (root is null)
        {
            return null;
        }

        var unknown = false;
        var rest = Placeholder.Replace(path[(drive ? 3 : first.Length)..], m => m.Groups[1].Value switch
        {
            "game" => game.Game,
            "storeUserId" => "*",
            "storeGameId" when game.StoreGameId is { } id => id,
            "osUserName" => roots.UserName,
            var other => Unknown(other, ref unknown),
        });
        return unknown ? null : new SaveLocation(key, root, rest.Trim('/'));
    }

    /// <summary>
    /// <c>&lt;root&gt;</c> of an install folder: a Steam library's own folder for a game in it
    /// (<c>&lt;base&gt;</c> is <c>&lt;root&gt;/steamapps/common/&lt;game&gt;</c>), else the folder it's in.
    /// </summary>
    private static string? Root(string baseFolder)
    {
        var parent = Path.GetDirectoryName(baseFolder);
        var steamapps = parent is null ? null : Path.GetDirectoryName(parent);
        return string.Equals(Path.GetFileName(parent), "common", StringComparison.OrdinalIgnoreCase)
            && string.Equals(Path.GetFileName(steamapps), "steamapps", StringComparison.OrdinalIgnoreCase)
            ? Path.GetDirectoryName(steamapps)
            : parent;
    }

    /// <summary>
    /// A folder or file of the player's own, stored as the manifest would write it: under the longest placeholder folder
    /// it's in (<c>&lt;winAppData&gt;/Game/Saves</c>), else as it is; a folder ends with '/'.
    /// </summary>
    public static string Placeholderise(string path, bool folder, SaveRoots roots) =>
        Placeholderise(path, roots) + (folder ? "/" : string.Empty);

    private static string Placeholderise(string path, SaveRoots roots)
    {
        ArgumentNullException.ThrowIfNull(path);
        ArgumentNullException.ThrowIfNull(roots);
        var full = Path.GetFullPath(path);
        foreach (var (name, folder) in roots.Named())
        {
            var prefix = Path.TrimEndingDirectorySeparator(folder) + Path.DirectorySeparatorChar;
            if (full.StartsWith(prefix, OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal))
            {
                return $"<{name}>/{full[prefix.Length..].Replace('\\', '/')}";
            }
        }

        return full.Replace('\\', '/');
    }

    /// <summary>
    /// The player's own folders and files (<see cref="Placeholderise"/>'s) for this computer. A profile's copy keeps
    /// each folder by its own name (<c>E:/Games/Bananza/profile/</c> is <c>profile</c>) and each file straight in it, so
    /// the copy is the same wherever the game is installed (the save root can be shared between computers); a name two
    /// of them share gets " (2)". A path ending with '/' is a folder; one without, a folder if there is one, else a file.
    /// </summary>
    public static List<SaveLocation> Own(IReadOnlyList<string> stored, SaveRoots roots)
    {
        ArgumentNullException.ThrowIfNull(stored);
        ArgumentNullException.ThrowIfNull(roots);
        var names = new HashSet<string>(PathComparer);
        var locations = new List<SaveLocation>();
        foreach (var entry in stored)
        {
            if (Expand(entry, roots) is not { } path || Path.GetDirectoryName(path) is not { } parent)
            {
                continue;
            }

            var leaf = Path.GetFileName(path);
            var name = Unique(names, leaf);

            var folder = entry.EndsWith('/') || Directory.Exists(path);
            locations.Add(folder ? new SaveLocation(name, path, string.Empty) : new SaveLocation(name == leaf ? string.Empty : name, parent, leaf));
        }

        return locations;
    }

    /// <summary>
    /// The manifest's locations as a profile's copy keeps them, by their own name as the player's own are: the path
    /// from the last fixed segment before a glob (the last segment without one) is kept, and the folders above it
    /// are the root, so Dave the Diver's <c>AppData/LocalLow/nexon/DAVE THE DIVER/SteamSData/*</c> is kept as
    /// <c>SteamSData/...</c>. File or folder, it's the same, so nothing depends on the disk. Two from different
    /// folders whose kept paths start with the same name would mix: the later is kept in a folder of its own,
    /// <c>Saves (2)</c>.
    /// </summary>
    public static List<SaveLocation> Named(IReadOnlyList<SaveLocation> locations)
    {
        ArgumentNullException.ThrowIfNull(locations);
        var firsts = new Dictionary<string, string>(PathComparer);
        var names = new HashSet<string>(PathComparer);
        var named = new List<SaveLocation>();
        foreach (var location in locations)
        {
            var segments = location.Pattern.Length == 0 ? [] : location.Pattern.Split('/');
            var glob = Array.FindIndex(segments, s => s.IndexOfAny(['*', '?', '[']) >= 0);
            // A "." or ".." (a few of the manifest's paths climb out of their placeholder) is never the name kept.
            var kept = Math.Max(glob < 0 ? segments.Length - 1 : glob - 1, Array.FindLastIndex(segments, s => s is "." or "..") + 1);
            kept = Math.Max(kept, 0);
            var root = Path.GetFullPath(Path.Combine([location.Root, .. segments[..kept]]));
            var pattern = string.Join('/', segments[kept..]);
            var first = segments.Length > kept ? segments[kept] : string.Empty;
            names.Add(first);
            var mixes = !firsts.TryAdd(first, root) && !PathComparer.Equals(firsts[first], root);
            named.Add(new SaveLocation(mixes ? Unique(names, first) : string.Empty, root, pattern));
        }

        return named;
    }

    /// <summary>Whether a folder at the top of a profile's copy is the location's: its key, or the first segment it keeps.</summary>
    public static bool Keeps(SaveLocation location, string name)
    {
        ArgumentNullException.ThrowIfNull(location);
        return location.Key.Length > 0 ? PathComparer.Equals(location.Key, name) : Glob(location.Pattern.Split('/')[0]).IsMatch(name ?? string.Empty);
    }

    /// <summary><paramref name="name"/>, or with " (2)", " (3)"... when it's taken; then taken.</summary>
    private static string Unique(HashSet<string> names, string name)
    {
        var unique = name;
        for (var n = 2; !names.Add(unique); n++)
        {
            unique = $"{name} ({n})";
        }

        return unique;
    }

    /// <summary>A stored path of the player's own as a full path here, or null when its placeholder isn't known.</summary>
    private static string? Expand(string stored, SaveRoots roots)
    {
        var trimmed = stored.TrimEnd('/');
        var first = Placeholder.Match(trimmed);
        if (first.Success && first.Index == 0)
        {
            return roots.Folder(first.Groups[1].Value) is { } folder
                ? Path.GetFullPath(Path.Combine(folder, trimmed[first.Length..].TrimStart('/')))
                : null;
        }

        return Path.IsPathRooted(trimmed) ? Path.GetFullPath(trimmed) : null;
    }

    /// <summary>
    /// The files a location holds now: what its glob matches (<c>*</c>, <c>?</c>, <c>[...]</c>, <c>**</c>), a folder
    /// meaning every file in it. Each with its path relative to the location's root, '/'-separated.
    /// </summary>
    public static IEnumerable<(string Path, string Relative)> Files(SaveLocation location)
    {
        ArgumentNullException.ThrowIfNull(location);
        var seen = new HashSet<string>(PathComparer);
        foreach (var match in Match(location.Root, location.Pattern.Length == 0 ? [] : location.Pattern.Split('/')))
        {
            IEnumerable<string> files = Directory.Exists(match) ? Directory.EnumerateFiles(match, "*", SearchOption.AllDirectories) : [match];
            foreach (var file in files)
            {
                if (seen.Add(file))
                {
                    yield return (file, Path.GetRelativePath(location.Root, file).Replace('\\', '/'));
                }
            }
        }
    }

    /// <summary>The existing files and folders under <paramref name="folder"/> that <paramref name="segments"/> match.</summary>
    private static IEnumerable<string> Match(string folder, string[] segments)
    {
        IEnumerable<string> current = Directory.Exists(folder) ? [folder] : [];
        for (var i = 0; i < segments.Length; i++)
        {
            var segment = segments[i];
            var last = i == segments.Length - 1;
            if (segment == "**")
            {
                current = current.SelectMany(d => Directory.EnumerateDirectories(d, "*", SearchOption.AllDirectories).Prepend(d)).ToList();
                continue;
            }

            if (segment.IndexOfAny(['*', '?', '[']) < 0)
            {
                current = current.Select(d => Path.Combine(d, segment)).Where(p => last ? Path.Exists(p) : Directory.Exists(p)).ToList();
                continue;
            }

            var pattern = Glob(segment);
            current = current
                .SelectMany(d => last ? Directory.EnumerateFileSystemEntries(d) : Directory.EnumerateDirectories(d))
                .Where(p => pattern.IsMatch(Path.GetFileName(p)))
                .ToList();
        }

        return current.Where(Path.Exists);
    }

    /// <summary>One path segment's glob as a regular expression (case ignored on Windows).</summary>
    private static Regex Glob(string segment)
    {
        var pattern = new StringBuilder("^");
        for (var i = 0; i < segment.Length; i++)
        {
            var c = segment[i];
            var close = c == '[' ? segment.IndexOf(']', i + 1) : -1;
            if (close > i + 1)
            {
                pattern.Append('[').Append(Regex.Escape(segment[(i + 1)..close]).Replace("\\-", "-", StringComparison.Ordinal)).Append(']');
                i = close;
                continue;
            }

            pattern.Append(c switch
            {
                '*' => ".*",
                '?' => ".",
                _ => Regex.Escape(c.ToString()),
            });
        }

        return new Regex(pattern.Append('$').ToString(),
            RegexOptions.CultureInvariant | (OperatingSystem.IsWindows() ? RegexOptions.IgnoreCase : RegexOptions.None));
    }

    private static string Unknown(string name, ref bool unknown)
    {
        unknown = true;
        return name;
    }
}

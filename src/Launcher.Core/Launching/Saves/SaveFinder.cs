using System.IO.Enumeration;
using System.Text.RegularExpressions;
using Launcher.Core.Scraping;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// A folder a PC game wrote to while it ran, offered as its save folder, or a file it wrote straight into its own
/// folder (<paramref name="IsFile"/>), offered as its save file (A5 Profiles, "PC games").
/// </summary>
/// <param name="Files">How many of its files were written.</param>
public sealed record FoundSave(string Path, int Files, bool IsFile);

/// <summary>A folder or file found and kept for a game (<c>pc_save_found</c>), with the profile that was playing: the files in it are theirs.</summary>
public sealed record FoundFolder(string Path, int Files, bool IsFile, string Profile);

/// <summary>
/// Finds where a PC game Ludusavi's list doesn't place saved, after it has run (A5 Profiles, "PC games"): the files
/// written since it started in the usual places (Documents, Saved Games, AppData's three folders; Linux's XDG data and
/// config) and in the game's own folder, grouped into the deepest folder whose name is the game's (its title, its
/// program's or its folder's, or their initials), or, written straight into the game's own folder, each on its own;
/// and the noise left out (caches, logs, crash dumps, other programs').
/// Only offered: the player confirms one on the game's Saves page. Reads the disk: not on the main thread.
/// </summary>
public static class SaveFinder
{
    /// <summary>How deep under a place a written file is looked for.</summary>
    private const int MaxDepth = 8;

    /// <summary>A file written a little before the start counts too (file times are coarse on some file systems).</summary>
    private static readonly TimeSpan Slack = TimeSpan.FromSeconds(2);

    /// <summary>Folders whose files are never saves: caches, logs and other programs'.</summary>
    private static readonly HashSet<string> Noise = new(StringComparer.OrdinalIgnoreCase)
    {
        "temp", "tmp", "cache", "caches", "cache2", "code cache", "gpucache", "shadercache", "shader cache", "d3dscache", "dxcache",
        "nvidia", "nvidia corporation", "amd", "intel", "microsoft", "packages", "crashdumps", "crashes", "crashreportclient",
        "logs", "log", "google", "mozilla", "steam", "discord", "unity", "webcache", "pipelinecache", "fontcache",
    };

    /// <summary>A title's words, a capital letter starting one inside another ("GemCraft" is Gem and Craft).</summary>
    private static readonly Regex Words = new("[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+", RegexOptions.CultureInvariant);

    /// <summary>Files that are never saves.</summary>
    private static readonly string[] NoiseExtensions = [".log", ".tmp", ".dmp", ".lock"];

    /// <param name="gameFolder">The game's own folder (a shortcut's target's), or null.</param>
    /// <param name="names">What the game is called: its title, its program's name, its folder's.</param>
    /// <param name="leaveOut">Folders whose writes aren't the game's (the launcher's own).</param>
    public static List<FoundSave> Find(
        IReadOnlyList<string> names, string? gameFolder, DateTimeOffset since, SaveRoots roots, IReadOnlyList<string> leaveOut, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(names);
        ArgumentNullException.ThrowIfNull(roots);
        ArgumentNullException.ThrowIfNull(leaveOut);
        var keys = Keys(names);
        var after = since.UtcDateTime - Slack;
        var comparer = OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;
        var found = new Dictionary<string, int>(comparer);
        var loose = new HashSet<string>(comparer);
        foreach (var place in Places(roots))
        {
            foreach (var file in Written(place, after, leaveOut, cancellationToken))
            {
                if (Related(place, file, keys) is { } folder)
                {
                    found[folder] = found.GetValueOrDefault(folder) + 1;
                }
            }
        }

        // In the game's own folder every folder is the game's: the folder its written files share, below the game's.
        // The game's folder itself is never offered whole (its program is in it), so a file written straight into it
        // is offered on its own (Dungeon Warfare 3's SaveData_0.dat).
        if (gameFolder is not null && Directory.Exists(gameFolder))
        {
            var files = Written(gameFolder, after, leaveOut, cancellationToken).ToList();
            loose.UnionWith(files.Where(f => !Path.GetRelativePath(gameFolder, f).Contains(Path.DirectorySeparatorChar, StringComparison.Ordinal)));
            var below = files.Where(f => !loose.Contains(f)).ToList();
            if (Common(below.Select(Path.GetDirectoryName).OfType<string>().ToList()) is { } shared && Path.GetRelativePath(gameFolder, shared) != ".")
            {
                found[shared] = below.Count;
            }

            foreach (var file in loose)
            {
                found[file] = 1;
            }
        }

        // A folder or file found inside another found folder is part of it.
        return [.. found
            .Where(f => !found.Keys.Any(other => other != f.Key && f.Key.StartsWith(other + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)))
            .OrderByDescending(f => f.Value)
            .Select(f => new FoundSave(f.Key, f.Value, loose.Contains(f.Key)))];
    }

    /// <summary>The usual places a game saves in, for this OS.</summary>
    private static IEnumerable<string> Places(SaveRoots roots)
    {
        IEnumerable<string> places = OperatingSystem.IsWindows()
            ? [roots.Documents, Path.Combine(roots.Home, "Saved Games"), roots.AppData, roots.LocalAppData, Path.Combine(roots.Home, "AppData", "LocalLow")]
            : [roots.XdgData, roots.XdgConfig];
        return places.Where(p => p.Length > 0 && Directory.Exists(p));
    }

    /// <summary>The files under <paramref name="folder"/> written after <paramref name="after"/>, but for noise.</summary>
    /// <remarks>
    /// Each file's time comes with its folder's listing and noise folders aren't opened: asking for each file's time
    /// took 42 s on the owner's AppData (2026-12-07), long enough for the launcher to be closed before it ended.
    /// </remarks>
    private static IEnumerable<string> Written(string folder, DateTime after, IReadOnlyList<string> leaveOut, CancellationToken cancellationToken)
    {
        var options = new EnumerationOptions
        {
            RecurseSubdirectories = true,
            MaxRecursionDepth = MaxDepth,
            IgnoreInaccessible = true,
            AttributesToSkip = FileAttributes.ReparsePoint | FileAttributes.System,
        };
        var written = new FileSystemEnumerable<string>(folder, (ref FileSystemEntry entry) => entry.ToFullPath(), options)
        {
            ShouldIncludePredicate = (ref FileSystemEntry entry) => !entry.IsDirectory && entry.LastWriteTimeUtc.UtcDateTime >= after,
            ShouldRecursePredicate = (ref FileSystemEntry entry) =>
            {
                cancellationToken.ThrowIfCancellationRequested();
                return !Noise.Contains(entry.FileName.ToString());
            },
        };
        return written.Where(file => !NoiseExtensions.Any(e => file.EndsWith(e, StringComparison.OrdinalIgnoreCase))
            && !leaveOut.Any(l => file.StartsWith(l + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)));
    }

    /// <summary>The deepest folder from the place down to the file's whose name is the game's, or null.</summary>
    private static string? Related(string place, string file, IReadOnlyList<string> keys)
    {
        var parts = Path.GetRelativePath(place, file).Split(Path.DirectorySeparatorChar);
        string? found = null;
        var folder = place;
        foreach (var part in parts.SkipLast(1))
        {
            folder = Path.Combine(folder, part);
            if (IsGames(part, keys))
            {
                found = folder;
            }
        }

        return found;
    }

    /// <summary>Whether a folder's name is the game's: one of its names, normalised and without spaces, holds the other (four letters at least), or is its initials.</summary>
    private static bool IsGames(string folder, IReadOnlyList<string> keys)
    {
        var name = Squash(TitleMatcher.Normalise(folder));
        return name.Length >= 3 && keys.Any(key => name == key
            || (name.Length >= 4 && key.Length >= 4 && (key.Contains(name, StringComparison.Ordinal) || name.Contains(key, StringComparison.Ordinal))));
    }

    /// <summary>
    /// Each name normalised without spaces, and its initials when it has three words or more, words split at capitals
    /// too ("GemCraft: Chasing Shadows" is GCCS).
    /// </summary>
    private static List<string> Keys(IReadOnlyList<string> names)
    {
        var keys = new List<string>();
        foreach (var name in names)
        {
            var norm = TitleMatcher.Normalise(name);
            if (norm.Length == 0)
            {
                continue;
            }

            keys.Add(Squash(norm));
            foreach (var words in (IEnumerable<string[]>)[norm.Split(' '), [.. Words.Matches(name).Select(m => m.Value.ToLowerInvariant())]])
            {
                if (words.Length >= 3)
                {
                    keys.Add(new string([.. words.Select(w => w[0])]));
                }
            }
        }

        return keys;
    }

    private static string Squash(string norm) => norm.Replace(" ", string.Empty, StringComparison.Ordinal);

    /// <summary>The folder every one of <paramref name="folders"/> is in, or null for none.</summary>
    private static string? Common(List<string> folders)
    {
        if (folders.Count == 0)
        {
            return null;
        }

        var common = folders[0];
        foreach (var folder in folders)
        {
            while (common is not null && !(folder + Path.DirectorySeparatorChar).StartsWith(common + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
            {
                common = Path.GetDirectoryName(common);
            }
        }

        return common;
    }
}

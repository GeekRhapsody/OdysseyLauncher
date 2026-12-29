using System.Globalization;
using System.Text;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Platform;

namespace Launcher.Core.Launching;

/// <summary>What keeping the Steam system's shortcuts did.</summary>
/// <param name="Folder">The folder it kept them in; null when it did nothing (no Steam, no folder, or no kind of shortcut to write).</param>
public sealed record SteamLibrarySyncResult(string? Folder, int Added, int Removed, int Kept)
{
    public static readonly SteamLibrarySyncResult None = new(null, 0, 0, 0);
}

/// <summary>
/// Keeps a Steam shortcut in the Steam system's folder for every game Steam has installed (A5, "Windows and Steam
/// games", "Finding Steam's games", 2026-12-17), before a scan lists it, so each one is a game like a shortcut Steam
/// makes itself: an internet shortcut (<c>.url</c>) where the system takes those, else a desktop shortcut
/// (<c>.desktop</c>). A shortcut it writes carries a marker, and it only ever deletes a marked one, of a game no longer
/// installed; a user's own shortcut is never touched, and a game the user already has one for gets none. A marked
/// shortcut keeps its name while its game is installed, as the name is the game's identity in the library.
/// Does file I/O: never on the main thread.
/// </summary>
public static class SteamLibrarySync
{
    /// <summary>The system whose folder holds the shortcuts: ES-DE's Steam folder.</summary>
    public const string SystemId = "steam";

    /// <summary>The <c>.url</c> marker: a section of its own, which Windows ignores.</summary>
    private const string UrlMarker = "[OdysseyLauncher]";

    /// <summary>The <c>.desktop</c> marker: an <c>X-</c> key, which the desktop entry spec leaves to applications.</summary>
    private const string DesktopMarker = "X-OdysseyLauncher-Managed=true";

    /// <summary>Bigger than any shortcut; a bigger file isn't read (and so isn't a Steam game's, or ours).</summary>
    private const long MaxBytes = 64 * 1024;

    /// <summary>Longer names are cut, leaving room for a clash's " (app id)" within any file system's limit.</summary>
    private const int MaxNameLength = 120;

    private const string FlatpakSteam = "com.valvesoftware.Steam";

    /// <param name="steamSystem">The <c>steam</c> system, whose folder is the one its scan lists first.</param>
    public static SteamLibrarySyncResult Sync(SystemConfig steamSystem, ISteamClient steam, ILog log)
    {
        ArgumentNullException.ThrowIfNull(steamSystem);
        ArgumentNullException.ThrowIfNull(steam);
        ArgumentNullException.ThrowIfNull(log);

        // Without Steam's own library (where its library list is too) nothing is known to be uninstalled, so nothing is
        // written or deleted.
        var extension = ShortcutExtension(steamSystem);
        if (steam.SteamFolder is not { } root || !Directory.Exists(Path.Combine(root, "steamapps")) || extension is null)
        {
            return SteamLibrarySyncResult.None;
        }

        var installs = SteamLibraries.Installed(root);
        try
        {
            if (Folder(steamSystem, create: installs.Apps.Count > 0) is not { } folder)
            {
                return SteamLibrarySyncResult.None;
            }

            var desktop = extension == ".desktop";
            var flatpak = root.Replace('\\', '/').Contains("/" + FlatpakSteam + "/", StringComparison.Ordinal);
            var result = Apply(folder, Shortcuts(folder), installs, desktop, flatpak, log);
            if (result.Added + result.Removed > 0)
            {
                log.Write(LogLevel.Info, string.Create(CultureInfo.InvariantCulture,
                    $"Steam: {result.Added} shortcut(s) added and {result.Removed} removed in {folder}, {result.Kept} kept."));
            }

            return result;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            log.Write(LogLevel.Warning, $"Steam: the Steam system's folder couldn't be listed or made, so its shortcuts weren't brought up to date: {e.Message}");
            return SteamLibrarySyncResult.None;
        }
    }

    private static SteamLibrarySyncResult Apply(
        string folder, List<Shortcut> shortcuts, SteamInstalls installs, bool desktop, bool flatpak, ILog log)
    {
        var installed = installs.Apps.Select(a => a.AppId).ToHashSet();
        var usersOwn = shortcuts.Where(s => !s.Managed && s.AppId is not null).Select(s => s.AppId!.Value).ToHashSet();
        var names = shortcuts.Select(s => Path.GetFileName(s.Path)).ToHashSet(StringComparer.OrdinalIgnoreCase);
        var have = new HashSet<uint>(usersOwn);
        int removed = 0, kept = 0, added = 0;
        string? failure = null;
        foreach (var shortcut in shortcuts.Where(s => s.Managed && s.AppId is not null))
        {
            var appId = shortcut.AppId!.Value;

            // A game on a library out of reach may still be installed; one the user has a shortcut of their own for has it.
            var keep = (installed.Contains(appId) || installs.OutOfReach.Contains(appId)) && !usersOwn.Contains(appId) && have.Add(appId);
            if (keep)
            {
                kept++;
            }
            else if (TryDelete(shortcut.Path, ref failure))
            {
                removed++;
            }
        }

        foreach (var app in installs.Apps)
        {
            if (!have.Contains(app.AppId) && Write(folder, app, desktop, flatpak, names, ref failure))
            {
                added++;
            }
        }

        if (failure is not null)
        {
            log.Write(LogLevel.Warning, $"Steam: some shortcuts in {folder} couldn't be written or deleted: {failure}");
        }

        return new SteamLibrarySyncResult(folder, added, removed, kept);
    }

    /// <summary>The shortcut kind the system takes: <c>.url</c> first (Windows' Steam system), else <c>.desktop</c> (Linux's); null for neither.</summary>
    private static string? ShortcutExtension(SystemConfig system) =>
        system.Extensions.Contains(".url") ? ".url" : system.Extensions.Contains(".desktop") ? ".desktop" : null;

    /// <summary>
    /// The first of the system's folders that exists, as a scan's first; with none, and the default folders, the first
    /// default (<c>{rom_root}/steam</c>) is made when <paramref name="create"/> and <c>{rom_root}</c> exists.
    /// </summary>
    internal static string? Folder(SystemConfig system, bool create)
    {
        foreach (var dir in system.RomDirs)
        {
            if (Directory.Exists(dir))
            {
                return Path.TrimEndingDirectorySeparator(dir);
            }
        }

        if (!create || system.RomDirSource != RomDirSource.Default || system.RomDirs.Count == 0)
        {
            return null;
        }

        var first = Path.TrimEndingDirectorySeparator(system.RomDirs[0]);
        if (Path.GetDirectoryName(first) is not { } romRoot || !Directory.Exists(romRoot))
        {
            return null;
        }

        Directory.CreateDirectory(first);
        return first;
    }

    private sealed record Shortcut(string Path, uint? AppId, bool Managed);

    /// <summary>The top level's <c>.url</c> and <c>.desktop</c> files, each with its Steam app id (if any) and marker.</summary>
    private static List<Shortcut> Shortcuts(string folder)
    {
        var shortcuts = new List<Shortcut>();
        foreach (var path in Directory.EnumerateFiles(folder))
        {
            var extension = Path.GetExtension(path);
            var desktop = extension.Equals(".desktop", StringComparison.OrdinalIgnoreCase);
            if (!desktop && !extension.Equals(".url", StringComparison.OrdinalIgnoreCase))
            {
                // Any other file still takes its name, so a shortcut isn't written over it.
                shortcuts.Add(new Shortcut(path, null, Managed: false));
                continue;
            }

            var text = ReadText(path);
            var appId = text is null ? null : desktop ? SteamShortcut.ParseDesktopAppId(text) : SteamShortcut.ParseAppId(text);
            shortcuts.Add(new Shortcut(path, appId, text is not null && IsMarked(text, desktop ? DesktopMarker : UrlMarker)));
        }

        shortcuts.Sort(static (a, b) => string.CompareOrdinal(a.Path, b.Path));
        return shortcuts;
    }

    private static string? ReadText(string path)
    {
        try
        {
            return new FileInfo(path).Length <= MaxBytes ? File.ReadAllText(path) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    /// <summary>
    /// Whether the file at <paramref name="path"/> is a shortcut this class wrote, which the next scan writes again while
    /// its game is installed (so deleting it from the launcher doesn't keep it away: hiding it does). Reads the file: not
    /// on the main thread.
    /// </summary>
    public static bool IsManaged(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        var extension = Path.GetExtension(path);
        var desktop = extension.Equals(".desktop", StringComparison.OrdinalIgnoreCase);
        if (!desktop && !extension.Equals(".url", StringComparison.OrdinalIgnoreCase))
        {
            return false;
        }

        return File.Exists(path) && ReadText(path) is { } text && IsMarked(text, desktop ? DesktopMarker : UrlMarker);
    }

    private static bool IsMarked(string text, string marker)
    {
        foreach (var line in text.Split('\n'))
        {
            if (line.Trim().Equals(marker, StringComparison.OrdinalIgnoreCase))
            {
                return true;
            }
        }

        return false;
    }

    private static bool TryDelete(string path, ref string? failure)
    {
        try
        {
            File.Delete(path);
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            failure ??= e.Message;
            return false;
        }
    }

    /// <summary>Writes the app's shortcut under its name, or with " (app id)" when that's taken; never over a file.</summary>
    private static bool Write(string folder, SteamApp app, bool desktop, bool flatpak, HashSet<string> names, ref string? failure)
    {
        var extension = desktop ? ".desktop" : ".url";
        var name = FileName(app.Name);
        var id = app.AppId.ToString(CultureInfo.InvariantCulture);
        var file = name.Length > 0 && !names.Contains(name + extension) ? name + extension : $"{(name.Length > 0 ? name + " " : string.Empty)}({id}){extension}";
        if (!names.Add(file))
        {
            return false;
        }

        try
        {
            using var stream = new FileStream(Path.Combine(folder, file), FileMode.CreateNew, FileAccess.Write);
            using var writer = new StreamWriter(stream, new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
            writer.Write(desktop ? DesktopText(app, flatpak) : UrlText(app.AppId));
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            failure ??= e.Message;
            return false;
        }
    }

    /// <summary>An internet shortcut as Steam writes one (CRLF), with the marker's section after it.</summary>
    private static string UrlText(uint appId) => string.Create(CultureInfo.InvariantCulture,
        $"[InternetShortcut]\r\nURL=steam://rungameid/{appId}\r\n{UrlMarker}\r\nManaged=1\r\n");

    /// <summary>A desktop shortcut as Steam writes one, run through Flathub's Steam when that's the Steam in use.</summary>
    private static string DesktopText(SteamApp app, bool flatpak)
    {
        var steam = flatpak ? "flatpak run " + FlatpakSteam : "steam";
        var name = new string([.. app.Name.Where(c => !char.IsControl(c))]);
        return string.Create(CultureInfo.InvariantCulture,
            $"[Desktop Entry]\nType=Application\nName={name}\nComment=Play this game on Steam\nExec={steam} steam://rungameid/{app.AppId}\n" +
            $"Icon=steam_icon_{app.AppId}\nTerminal=false\nCategories=Game;\n{DesktopMarker}\n");
    }

    /// <summary>
    /// A game's name as a file name that's safe on Windows and on a share: a colon before a subtitle becomes " - " (as
    /// ES-DE's names write it), other characters Windows refuses become spaces, runs of spaces one, and trailing dots
    /// and spaces go. Empty when nothing is left.
    /// </summary>
    internal static string FileName(string name)
    {
        ArgumentNullException.ThrowIfNull(name);
        var text = new StringBuilder(name.Replace(": ", " - ", StringComparison.Ordinal));
        for (var i = 0; i < text.Length; i++)
        {
            if (char.IsControl(text[i]) || text[i] is '<' or '>' or ':' or '"' or '/' or '\\' or '|' or '?' or '*')
            {
                text[i] = ' ';
            }
        }

        var collapsed = string.Join(' ', text.ToString().Split(' ', StringSplitOptions.RemoveEmptyEntries));
        if (collapsed.Length > MaxNameLength)
        {
            collapsed = collapsed[..MaxNameLength];
        }

        return collapsed.TrimEnd('.', ' ');
    }
}

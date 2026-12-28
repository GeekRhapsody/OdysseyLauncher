using Launcher.Core.Config;

namespace Launcher.Core.Launching;

/// <param name="Path">The game's shortcut.</param>
/// <param name="AlreadyThere">The page had a shortcut already, so none was written.</param>
public sealed record AddedBrowserGame(string Path, bool AlreadyThere);

/// <summary>How a game on a web page is played (<c>game_overrides</c>; A5 "Browser games"): for when finding the game by rule isn't enough.</summary>
/// <param name="WholePage">The page is shown as it is, without looking for the game on it.</param>
/// <param name="CursorOn">The gamepad cursor is on from the start.</param>
public sealed record BrowserGameOptions(bool WholePage = false, bool CursorOn = false)
{
    public static BrowserGameOptions Default { get; } = new();
}

/// <summary>Adding a game on a web page from the launcher: its address, its name and its shortcut (A5 "Browser games").</summary>
public static class BrowserGames
{
    public const string SystemId = "webgames";

    /// <summary>What the user typed or pasted as a page's address, <c>https://</c> added when there's no scheme; null when it isn't one.</summary>
    public static Uri? ParseAddress(string text)
    {
        ArgumentNullException.ThrowIfNull(text);
        var typed = text.Trim();
        if (typed.Length == 0 || typed.Any(char.IsWhiteSpace))
        {
            return null;
        }

        var full = typed.Contains("://", StringComparison.Ordinal) ? typed : "https://" + typed;
        return Uri.TryCreate(full, UriKind.Absolute, out var address) && InternetShortcut.IsWeb(address)
            && (address.Host.Contains('.', StringComparison.Ordinal) || address.IsLoopback) ? address : null;
    }

    /// <summary>A name to offer for a page that couldn't be read: its address's last words (<c>/dont-flock-up</c> is "Dont flock up").</summary>
    public static string NameFrom(Uri address)
    {
        ArgumentNullException.ThrowIfNull(address);
        var last = address.Segments.Select(s => Uri.UnescapeDataString(s).Trim('/')).LastOrDefault(s => s.Length > 0 && s != "play" && s != "index.html");
        var words = (last is null ? address.Host.Split('.')[0] : Path.GetFileNameWithoutExtension(last)).Replace('-', ' ').Replace('_', ' ').Trim();
        return words.Length == 0 ? address.Host : char.ToUpperInvariant(words[0]) + words[1..];
    }

    /// <summary>The name as its shortcut's file name, safe on Windows and on a share; empty when nothing of it is left.</summary>
    public static string FileName(string name) => SteamLibrarySync.FileName(name);

    /// <summary>
    /// Writes the page's shortcut in the system's folder (the first that exists, else <c>{rom_root}/webgames</c>, made),
    /// named <paramref name="name"/>, or with a number when that name is another page's. A page that has a shortcut there
    /// keeps it. Does file I/O.
    /// </summary>
    /// <exception cref="IOException">There's no folder for it, or it couldn't be written. The message is for the user.</exception>
    public static AddedBrowserGame Add(SystemConfig system, string name, Uri address)
    {
        ArgumentNullException.ThrowIfNull(system);
        ArgumentNullException.ThrowIfNull(address);
        var folder = SteamLibrarySync.Folder(system, create: true)
            ?? throw new IOException($"{system.Name} has no folder, and the ROM root isn't there to make one in. Choose the ROM root in Settings > Library.");
        var file = FileName(name);
        if (file.Length == 0)
        {
            throw new IOException("The name has nothing a file name can have in it.");
        }

        foreach (var shortcut in Directory.EnumerateFiles(folder, "*" + InternetShortcut.Extension))
        {
            if (InternetShortcut.ReadWebAddress(shortcut) == address)
            {
                return new AddedBrowserGame(shortcut, AlreadyThere: true);
            }
        }

        var path = Path.Combine(folder, file + InternetShortcut.Extension);
        for (var n = 2; File.Exists(path); n++)
        {
            path = Path.Combine(folder, $"{file} ({n}){InternetShortcut.Extension}");
        }

        InternetShortcut.Write(path, address);
        return new AddedBrowserGame(path, AlreadyThere: false);
    }
}

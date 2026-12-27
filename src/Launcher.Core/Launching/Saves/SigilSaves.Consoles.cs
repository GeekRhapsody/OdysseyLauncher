using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

// PS3 games on RPCS3 and Xbox 360 games on Xenia (R12; docs/ARCHITECTURE.md A5 RomM, "Saves sigil translates"): folders by
// the game's id under the emulator's user, in the profile's storage. sigil zips them without the user, so each computer's
// own takes them, and turns the header Xenia keeps beside a save into the form the Xenia here reads: Canary's and Edge's
// differ. It's told of the game's own folders alone.
public static partial class SigilSaves
{
    internal const string Ps3 = "ps3";
    internal const string Xbox360 = "xbox360";

    private const string Rpcs3Homes = "dev_hdd0/home";
    private const string XeniaContent = "content";

    /// <summary>The Xbox 360's saves of no profile: those a game shares between them.</summary>
    private const string NoXuid = "0000000000000000";

    /// <summary>A PS3 game on RPCS3.</summary>
    /// <param name="saveId">What its save folders' names start with (<c>BLUS31426</c>), when it's known.</param>
    /// <param name="user">RPCS3's user (<see cref="ProfileSaves.Rpcs3User"/>).</param>
    public static SigilGame Ps3Game(string romPath, string? saveId, string user) => new(Ps3, "rpcs3", romPath) { SaveId = saveId, User = user };

    /// <summary>An Xbox 360 game on Xenia.</summary>
    /// <param name="saveId">Its title id (<c>4D5307DC</c>), when it's known.</param>
    /// <param name="user">The Xenia profile's XUID (<see cref="ProfileSaves.XeniaUser"/>), or null when it has none yet.</param>
    /// <param name="edge">Xenia Edge runs it, not Canary.</param>
    public static SigilGame Xbox360Game(string romPath, string? saveId, string? user, bool edge) =>
        new(Xbox360, edge ? "xenia_edge" : "xenia_canary", romPath) { SaveId = saveId, User = user };

    /// <summary>The id a PS3 or Xbox 360 game's own file or folder has, or null when sigil can't read it (a package, an encrypted game). File I/O.</summary>
    public static string? ReadConsoleId(SigilGame game)
    {
        ArgumentNullException.ThrowIfNull(game);
        return game.Problem is null && Problem() is null && (File.Exists(game.RomPath) || Directory.Exists(game.RomPath)) ? ReadFacts(game).Ids.Select(id => ConsoleId(game.Platform, id)).FirstOrDefault(id => id is not null) : null;
    }

    /// <summary><paramref name="id"/> as the console's save folders are named by it, or null when it isn't one.</summary>
    public static string? ConsoleId(string platform, string? id) =>
        id is null ? null : (platform == Ps3 ? Ps3Id() : Xbox360Id()).Match(id.ToUpperInvariant()) is { Success: true } match ? match.Value : null;

    /// <summary>The id of a learned path that's a game's save folder in RPCS3's or Xenia's storage (<see cref="ConsoleWritten"/>), or null.</summary>
    internal static string? ConsoleIdOf(string path)
    {
        var parts = path.Split('/');
        return path.StartsWith(Rpcs3Homes + "/", StringComparison.Ordinal) && parts.Length == 5 ? ConsoleId(Ps3, parts[4].Length > 9 ? parts[4][..9] : parts[4])
            : path.StartsWith(XeniaContent + "/", StringComparison.Ordinal) && parts.Length == 3 ? ConsoleId(Xbox360, parts[2])
            : null;
    }

    /// <summary>The games' save folders with a file written since <paramref name="since"/>, relative to the system folder, with '/': a user's PS3 save folders, a Xenia profile's titles.</summary>
    internal static List<string> ConsoleWritten(string kind, string folder, DateTimeOffset since)
    {
        var users = new DirectoryInfo(Path.Combine(folder, kind == ProfileSaves.Rpcs3 ? Rpcs3Homes : XeniaContent));
        var below = kind == ProfileSaves.Rpcs3 ? "savedata" : string.Empty;
        return !users.Exists ? [] :
        [
            .. users.EnumerateDirectories().Select(user => new DirectoryInfo(Path.Combine(user.FullName, below))).Where(d => d.Exists).SelectMany(d => d.EnumerateDirectories())
                .Where(d => Written(kind == ProfileSaves.Rpcs3 ? d : new DirectoryInfo(Path.Combine(d.FullName, "00000001")), since))
                .Select(d => Path.GetRelativePath(folder, d.FullName).Replace('\\', '/')).Where(p => ConsoleIdOf(p) is not null),
        ];
    }

    private static bool Written(DirectoryInfo folder, DateTimeOffset since) =>
        folder.Exists && folder.EnumerateFiles("*", SearchOption.AllDirectories).Any(f => f.LastWriteTimeUtc >= since.UtcDateTime);

    /// <summary>The folders the game's save is in, those there, relative to the system folder with '/'.</summary>
    private static List<string> ConsoleFolders(string folder, SigilGame game)
    {
        if (game is not { SaveId: { } id, User: { } user })
        {
            return [];
        }

        if (game.Platform == Ps3)
        {
            var saves = $"{Rpcs3Homes}/{user}/savedata";
            return !Directory.Exists(Path.Combine(folder, saves)) ? [] :
                [.. Directory.EnumerateDirectories(Path.Combine(folder, saves), id + "*").Select(d => $"{saves}/{Path.GetFileName(d)}").Order(StringComparer.Ordinal)];
        }

        IEnumerable<string> places = [$"{XeniaContent}/{user}/{id}/00000001", $"{XeniaContent}/{user}/{id}/Headers/00000001", $"{XeniaContent}/{NoXuid}/{id}/00000001", $"{XeniaContent}/{NoXuid}/{id}/Headers/00000001"];
        return [.. places.Where(p => Directory.Exists(Path.Combine(folder, p)))];
    }

    /// <summary>The save's files, within the limits every zipped save has.</summary>
    /// <exception cref="SaveFileException">It's too big.</exception>
    private static List<string> ConsoleFiles(string folder, SigilGame game)
    {
        var files = ConsoleFolders(folder, game).SelectMany(f => new DirectoryInfo(Path.Combine(folder, f)).EnumerateFiles("*", SearchOption.AllDirectories)).ToList();
        return files.Count > SaveFiles.MaxFiles || files.Any(f => f.Length > SaveFiles.MaxFileBytes) || files.Sum(f => f.Length) > SaveFiles.MaxTotalBytes
            ? throw new SaveFileException($"{game.SaveId}'s save is too big to sync: at most {SaveFiles.MaxFiles} files, {SaveFiles.MaxFileBytes / (1024 * 1024)} MB a file and {SaveFiles.MaxTotalBytes / (1024 * 1024)} MB in all.")
            : [.. files.Select(f => Path.GetRelativePath(folder, f.FullName).Replace('\\', '/'))];
    }

    /// <summary>The save's empty folders, which sigil carries as a listing names them, with a '/' after.</summary>
    private static IEnumerable<string> EmptyFolders(string folder, SigilGame game) =>
        !game.HasFolders ? [] : ConsoleFolders(folder, game)
            .SelectMany(f => new DirectoryInfo(Path.Combine(folder, f)).EnumerateDirectories("*", SearchOption.AllDirectories).Prepend(new DirectoryInfo(Path.Combine(folder, f))))
            .Where(d => !d.EnumerateFileSystemInfos().Any())
            .Select(d => Path.GetRelativePath(folder, d.FullName).Replace('\\', '/') + "/");

    [GeneratedRegex("^[A-Z]{4}[0-9]{5}$", RegexOptions.CultureInvariant)]
    private static partial Regex Ps3Id();

    /// <summary>A title id, but for the console's own (<c>FFFE07D1</c>, the dashboard's, where a profile is kept).</summary>
    [GeneratedRegex("^(?!FFFE)[0-9A-F]{8}$", RegexOptions.CultureInvariant)]
    private static partial Regex Xbox360Id();
}

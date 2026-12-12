using Launcher.Core.Config;

namespace Launcher.Core.Media;

/// <summary>
/// Where the media folder is (A4): <c>[paths] media</c> in settings.toml (2026-10-04), else <c>DataDir/media</c>.
/// Stored paths (<c>media.path</c>, <see cref="MediaFile.Path"/>, <see cref="StoredMedia.RelativePath"/>, a derivative's
/// key) start with <c>media/</c>, which stands for the media folder wherever it is, so moving it changes no row and no
/// derivative.
/// </summary>
public static class MediaFolder
{
    /// <summary>The media folder's name in DataDir, and the first part of every stored path.</summary>
    public const string Name = "media";

    /// <summary>The default media folder: <c>DataDir/media</c>.</summary>
    public static string Default(string dataDir)
    {
        ArgumentNullException.ThrowIfNull(dataDir);
        return Path.Combine(dataDir, Name);
    }

    /// <summary>The media folder <paramref name="settings"/> name, else the default in <paramref name="dataDir"/>.</summary>
    public static string Of(Settings settings, string dataDir)
    {
        ArgumentNullException.ThrowIfNull(settings);
        return settings.MediaDir ?? Default(dataDir);
    }

    /// <summary>
    /// A stored path's file: <c>media/ps2/covers/Game.png</c> is <c>&lt;media folder&gt;\ps2\covers\Game.png</c>.
    /// Either separator is read.
    /// </summary>
    public static string FullPath(string mediaDir, string stored)
    {
        ArgumentNullException.ThrowIfNull(mediaDir);
        ArgumentNullException.ThrowIfNull(stored);
        var rest = stored.Length > Name.Length && stored.StartsWith(Name, StringComparison.Ordinal) && stored[Name.Length] is '/' or '\\'
            ? stored[(Name.Length + 1)..]
            : stored;
        // Linux keeps '\' as part of a name, so it's turned into the separator first.
        return Path.Combine(mediaDir, rest.Replace('\\', '/').Replace('/', Path.DirectorySeparatorChar));
    }

    /// <summary>
    /// The first part of the stored path of RomM's art for a remote game (<c>romm_art.path</c>, A5 RomM, "Art on
    /// demand"), which stands for <c>DataDir/romm/art</c> (<see cref="RommArtDir"/>) as <see cref="Name"/> stands for the
    /// media folder.
    /// </summary>
    public const string RommArtName = "romm-art";

    /// <summary>Where RomM's art for remote games is kept: <c>DataDir/romm/art</c>, laid out as the media folder is.</summary>
    public static string RommArtDir(string dataDir)
    {
        ArgumentNullException.ThrowIfNull(dataDir);
        return Path.Combine(dataDir, "romm", "art");
    }

    /// <summary>
    /// A stored path's file, <c>media/</c> in the media folder and <c>romm-art/</c> in <paramref name="rommArtDir"/>:
    /// what the grid and the screens read, which show both.
    /// </summary>
    public static string FullPath(string mediaDir, string rommArtDir, string stored)
    {
        ArgumentNullException.ThrowIfNull(rommArtDir);
        ArgumentNullException.ThrowIfNull(stored);
        return IsRommArt(stored) ? FullPath(rommArtDir, stored[(RommArtName.Length + 1)..]) : FullPath(mediaDir, stored);
    }

    /// <summary>Whether a stored path is RomM's art for a remote game (<see cref="RommArtName"/>), not a file in the media folder.</summary>
    public static bool IsRommArt(string stored)
    {
        ArgumentNullException.ThrowIfNull(stored);
        return stored.Length > RommArtName.Length && stored.StartsWith(RommArtName, StringComparison.Ordinal) && stored[RommArtName.Length] is '/' or '\\';
    }

    /// <summary>Whether two folders are the same folder (ignoring case on Windows, and a trailing separator).</summary>
    public static bool Same(string a, string b) =>
        string.Equals(Normalise(a), Normalise(b), PathComparison);

    /// <summary>Whether <paramref name="folder"/> is inside <paramref name="parent"/> (not the same folder).</summary>
    public static bool Inside(string folder, string parent)
    {
        var child = Normalise(folder);
        var root = Normalise(parent);
        if (child.Length <= root.Length || !child.StartsWith(root, PathComparison))
        {
            return false;
        }

        return Path.EndsInDirectorySeparator(root) || child[root.Length] == Path.DirectorySeparatorChar;
    }

    internal static StringComparison PathComparison =>
        OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal;

    /// <summary>Full, with the OS's separators and no trailing separator (a drive's or share's root keeps its own).</summary>
    internal static string Normalise(string folder)
    {
        ArgumentNullException.ThrowIfNull(folder);
        return Path.TrimEndingDirectorySeparator(Path.GetFullPath(folder));
    }
}

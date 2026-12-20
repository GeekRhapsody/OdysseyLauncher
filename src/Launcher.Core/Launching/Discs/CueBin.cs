using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A BIN/CUE image: the cue sheet's first track, in the file its first <c>FILE</c> line names beside it. A cooked track
/// (<c>MODE1/2048</c>) is an ISO's sectors; a raw one is 2,352 bytes a sector, the user data after a 16-byte header
/// (<c>MODE1/2352</c>) or a 24-byte header and subheader (<c>MODE2/2352</c>, a PS2 CD's), and <c>MODE2/2336</c> after
/// its 8-byte subheader.
/// </summary>
internal static partial class CueBin
{
    /// <summary>A cue sheet is a few lines: a larger file isn't one.</summary>
    private const int MaxCueBytes = 64 * 1024;

    /// <summary>The cue sheet's first track as an image; null when the sheet names no file or track it reads.</summary>
    /// <exception cref="IOException">A file can't be read.</exception>
    public static DiscImage? Open(string cuePath)
    {
        if (new FileInfo(cuePath).Length > MaxCueBytes)
        {
            return null;
        }

        string? bin = null;
        foreach (var line in File.ReadLines(cuePath))
        {
            if (bin is null && FileLine().Match(line) is { Success: true } file)
            {
                bin = file.Groups["name"].Value;
            }
            else if (bin is not null && TrackLine().Match(line) is { Success: true } track)
            {
                return Layout(track.Groups["mode"].Value) is { } layout ? OpenTrack(Path.Combine(Path.GetDirectoryName(cuePath)!, bin), layout) : null;
            }
        }

        return null;
    }

    private static SectorFile? OpenTrack(string binPath, (int Stride, int Offset) layout) =>
        File.Exists(binPath) ? new SectorFile(File.OpenRead(binPath), layout.Stride, layout.Offset) : null;

    /// <summary>A track mode's sector size and where its user data starts; null for one with no 2,048-byte data (audio).</summary>
    private static (int Stride, int Offset)? Layout(string mode) => mode.ToUpper(CultureInfo.InvariantCulture) switch
    {
        "MODE1/2048" => (2048, 0),
        "MODE1/2352" => (2352, 16),
        "MODE2/2352" => (2352, 24),
        "MODE2/2336" => (2336, 8),
        _ => null,
    };

    [GeneratedRegex("""^\s*FILE\s+(?:"(?<name>[^"]+)"|(?<name>\S+))\s+\S+\s*$""", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase)]
    private static partial Regex FileLine();

    [GeneratedRegex(@"^\s*TRACK\s+\d+\s+(?<mode>\S+)\s*$", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase)]
    private static partial Regex TrackLine();
}

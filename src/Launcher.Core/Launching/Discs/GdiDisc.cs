using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A Dreamcast GD-ROM as a <c>.gdi</c>: a line a track, <c>&lt;number&gt; &lt;first sector&gt; &lt;type&gt; &lt;sector size&gt; &lt;file&gt;
/// &lt;offset&gt;</c>, each in a file of its own beside it. Type 4 is data. Its data tracks are read at their places on the disc.
/// </summary>
internal sealed partial class GdiDisc : DiscImage
{
    private const int MaxBytes = 64 * 1024;

    private readonly List<(long Start, long Count, SectorFile Track)> _tracks;

    private GdiDisc(List<(long, long, SectorFile)> tracks) => _tracks = tracks;

    /// <summary>The disc; null when the sheet names no data track that's there.</summary>
    /// <exception cref="IOException">A file can't be read.</exception>
    public static GdiDisc? Open(string path)
    {
        if (new FileInfo(path).Length > MaxBytes)
        {
            return null;
        }

        var tracks = new List<(long, long, SectorFile)>();
        try
        {
            foreach (var line in File.ReadLines(path))
            {
                if (TrackLine().Match(line) is not { Success: true } match || match.Groups["type"].Value != "4")
                {
                    continue;
                }

                var stride = int.Parse(match.Groups["size"].Value, CultureInfo.InvariantCulture);
                var file = Path.Combine(Path.GetDirectoryName(path)!, match.Groups["name"].Value);
                if (stride is 2048 or 2352 && File.Exists(file))
                {
                    tracks.Add((long.Parse(match.Groups["start"].Value, CultureInfo.InvariantCulture), new FileInfo(file).Length / stride,
                        new SectorFile(File.OpenRead(file), stride, stride == 2048 ? 0 : 16)));
                }
            }
        }
        catch
        {
            tracks.ForEach(t => t.Item3.Dispose());
            throw;
        }

        return tracks.Count == 0 ? null : new GdiDisc(tracks);
    }

    public override bool ReadSector(long lba, Span<byte> sector)
    {
        foreach (var (start, count, track) in _tracks)
        {
            if (lba >= start && lba < start + count)
            {
                return track.ReadSector(lba - start, sector);
            }
        }

        return false;
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _tracks.ForEach(t => t.Track.Dispose());
        }
    }

    [GeneratedRegex("""^\s*\d{1,2}\s+(?<start>\d{1,7})\s+(?<type>\d)\s+(?<size>\d{1,4})\s+(?:"(?<name>[^"]+)"|(?<name>\S+))""", RegexOptions.CultureInvariant)]
    private static partial Regex TrackLine();
}

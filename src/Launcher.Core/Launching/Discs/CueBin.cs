using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A BIN/CUE image: a track of the cue sheet, in the file its <c>FILE</c> line names beside it. A cooked track
/// (<c>MODE1/2048</c>) is an ISO's sectors; a raw one is 2,352 bytes a sector, the user data after a 16-byte header
/// (<c>MODE1/2352</c>) or a 24-byte header and subheader (<c>MODE2/2352</c>, a PS2 CD's), and <c>MODE2/2336</c> after
/// its 8-byte subheader.
/// </summary>
internal static partial class CueBin
{
    /// <summary>A cue sheet is a few lines: a larger file isn't one.</summary>
    private const int MaxCueBytes = 64 * 1024;

    /// <summary>A track of the sheet: its file, its mode, and the frames its <c>INDEX</c> lines give, counted in its file.</summary>
    /// <param name="Pregap"><c>INDEX 00</c>, where its frames start in the file when it has one.</param>
    /// <param name="Start"><c>INDEX 01</c>, where the track itself does.</param>
    private sealed record Track(string File, string Mode)
    {
        public long? Pregap { get; set; }

        public long Start { get; set; }

        public long First => Pregap ?? Start;
    }

    /// <summary>The track <paramref name="wanted"/> picks, as an image; null when the sheet has none it reads.</summary>
    /// <exception cref="IOException">A file can't be read.</exception>
    public static DiscImage? Open(string cuePath, DiscTrack wanted = DiscTrack.First)
    {
        if (wanted == DiscTrack.GdRom || new FileInfo(cuePath).Length > MaxCueBytes)
        {
            return null;
        }

        var folder = Path.GetDirectoryName(cuePath)!;
        var tracks = Read(cuePath);
        var data = new List<(int Index, string Path, (int Stride, int Offset) Layout, long At, long Bytes)>();
        for (var i = 0; i < tracks.Count; i++)
        {
            var path = Path.Combine(folder, tracks[i].File);
            if (Layout(tracks[i].Mode) is { } layout && File.Exists(path))
            {
                var at = PlaceOf(tracks, i);
                var end = i + 1 < tracks.Count && tracks[i + 1].File == tracks[i].File ? PlaceOf(tracks, i + 1) : new FileInfo(path).Length;
                data.Add((i, path, layout, at, end - at));
            }
        }

        var picked = wanted switch
        {
            DiscTrack.First => data.Where(t => t.Index == 0).ToList(),
            DiscTrack.FirstData => data.Take(1).ToList(),
            _ => data.OrderByDescending(t => t.Bytes).Take(1).ToList(),
        };
        return picked is [var track] ? new SectorFile(File.OpenRead(track.Path), track.Layout.Stride, track.Layout.Offset, track.At) : null;
    }

    private static List<Track> Read(string cuePath)
    {
        var tracks = new List<Track>();
        string? file = null;
        foreach (var line in File.ReadLines(cuePath))
        {
            if (FileLine().Match(line) is { Success: true } named)
            {
                file = named.Groups["name"].Value;
            }
            else if (file is not null && TrackLine().Match(line) is { Success: true } track)
            {
                tracks.Add(new Track(file, track.Groups["mode"].Value));
            }
            else if (tracks.Count > 0 && IndexLine().Match(line) is { Success: true } index)
            {
                long Part(string name) => long.Parse(index.Groups[name].Value, CultureInfo.InvariantCulture);
                var frame = (((Part("m") * 60) + Part("s")) * 75) + Part("f");
                switch (Part("n"))
                {
                    case 0:
                        tracks[^1].Pregap = frame;
                        break;
                    case 1:
                        tracks[^1].Start = frame;
                        break;
                }
            }
        }

        return tracks;
    }

    /// <summary>Where a track starts in its file: after the tracks before it there, each with its own sector size, and its own pregap.</summary>
    private static long PlaceOf(List<Track> tracks, int index)
    {
        var first = index;
        while (first > 0 && tracks[first - 1].File == tracks[index].File)
        {
            first--;
        }

        var at = tracks[first].First * StrideOf(tracks[first].Mode);
        for (var i = first; i < index; i++)
        {
            at += (tracks[i + 1].First - tracks[i].First) * StrideOf(tracks[i].Mode);
        }

        return at + ((tracks[index].Start - tracks[index].First) * StrideOf(tracks[index].Mode));
    }

    /// <summary>A mode's bytes a sector: <c>MODE1/2048</c>'s 2,048; audio's 2,352.</summary>
    private static int StrideOf(string mode) => mode.Split('/') is [_, var size] && int.TryParse(size, NumberStyles.None, CultureInfo.InvariantCulture, out var stride) ? stride : 2352;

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

    [GeneratedRegex(@"^\s*INDEX\s+(?<n>\d{1,2})\s+(?<m>\d{1,3}):(?<s>\d{1,2}):(?<f>\d{1,2})\s*$", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase)]
    private static partial Regex IndexLine();

    [GeneratedRegex(@"^\s*TRACK\s+\d+\s+(?<mode>\S+)\s*$", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase)]
    private static partial Regex TrackLine();
}

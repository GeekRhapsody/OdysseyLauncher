using System.Buffers.Binary;
using System.Globalization;
using System.Text;

namespace Launcher.Core.Launching.Discs;

/// <summary>A run of a CD's sectors in a CHD's frames.</summary>
/// <param name="Start">The first's number.</param>
/// <param name="Frame">The frame it's in.</param>
/// <param name="DataOffset">Where its user data starts in the frame.</param>
internal readonly record struct ChdSpan(long Start, long Count, long Frame, int DataOffset);

/// <summary>
/// A CD's or GD-ROM's tracks in a CHD: its <c>CHT2</c>, <c>CHTR</c> or <c>CHGD</c> metadata (MAME's cdrom.h), an entry a
/// track. Each track's frames start at a multiple of 4, and a pregap is stored before them when its <c>PGTYPE</c> starts
/// with <c>V</c>. A GD-ROM's tracks add up to their places on the disc, its high-density area at 45000.
/// </summary>
internal static class ChdTracks
{
    private const uint TagCht2 = 0x43485432;
    private const uint TagChtr = 0x43485452;
    private const uint TagChgd = 0x43484744;
    private const int FramesAlign = 4;

    /// <summary>A CD has 99 tracks at most, and a CHD a few other entries.</summary>
    private const int MaxEntries = 256;

    private readonly record struct Track(int? DataOffset, long Frames, long Pregap);

    /// <summary>The sectors of the track <paramref name="wanted"/> picks; null when there's none. A CD with no track metadata is one raw data track.</summary>
    public static ChdSpan[]? Read(Stream file, long metaOffset, DiscTrack wanted)
    {
        var tracks = ReadAll(file, metaOffset);
        if (tracks.Count == 0)
        {
            return wanted == DiscTrack.GdRom ? null : [new ChdSpan(0, long.MaxValue, 0, 16)];
        }

        var data = new List<(ChdSpan Span, int Index)>();
        long frame = 0;
        long sector = 0;
        for (var i = 0; i < tracks.Count; i++)
        {
            var track = tracks[i];
            if (track.DataOffset is { } offset)
            {
                data.Add((new ChdSpan(sector + track.Pregap, track.Frames - track.Pregap, frame + track.Pregap, offset), i));
            }

            sector += track.Frames;
            frame += (track.Frames + FramesAlign - 1) / FramesAlign * FramesAlign;
        }

        if (wanted == DiscTrack.GdRom)
        {
            return data.Count > 0 ? [.. data.Select(d => d.Span)] : null;
        }

        var picked = wanted switch
        {
            DiscTrack.First => data.Where(d => d.Index == 0),
            DiscTrack.FirstData => data.Take(1),
            _ => data.OrderByDescending(d => d.Span.Count).Take(1),
        };

        // Its sectors are counted from its own first, and read as far as the image goes.
        return picked.Select(d => d.Span with { Start = 0, Count = long.MaxValue }).ToArray() is { Length: > 0 } spans ? spans : null;
    }

    private static List<Track> ReadAll(Stream file, long metaOffset)
    {
        var tracks = new List<Track>();
        var entry = new byte[16];
        for (var (at, seen) = (metaOffset, 0); at != 0 && seen < MaxEntries && ReadAt(file, at, entry); seen++)
        {
            var tag = BinaryPrimitives.ReadUInt32BigEndian(entry);
            var length = (entry[5] << 16) | (entry[6] << 8) | entry[7];
            if ((tag is TagCht2 or TagChtr or TagChgd) && length <= 1024)
            {
                var text = new byte[length];
                if (ReadAt(file, at + 16, text))
                {
                    tracks.Add(Parse(Encoding.ASCII.GetString(text).TrimEnd('\0')));
                }
            }

            at = BinaryPrimitives.ReadInt64BigEndian(entry.AsSpan(8));
        }

        return tracks;
    }

    /// <summary>A track's metadata: <c>TRACK:1 TYPE:MODE2_RAW SUBTYPE:NONE FRAMES:223 PREGAP:0 PGTYPE:MODE1 ...</c>.</summary>
    private static Track Parse(string metadata)
    {
        string? Field(string name) => metadata.Split(' ').FirstOrDefault(f => f.StartsWith(name + ":", StringComparison.Ordinal))?[(name.Length + 1)..];
        long Number(string name) => long.TryParse(Field(name), NumberStyles.None, CultureInfo.InvariantCulture, out var number) && number <= int.MaxValue ? number : 0;
        int? offset = Field("TYPE") switch
        {
            "MODE1" or "MODE2_FORM1" => 0,
            "MODE1_RAW" => 16,
            "MODE2" or "MODE2_FORM_MIX" => 8,
            "MODE2_RAW" => 24,
            _ => null,
        };
        var pregap = Field("PGTYPE") is { } type && type.StartsWith('V') ? Number("PREGAP") : 0;
        return new Track(offset, Number("FRAMES"), pregap);
    }

    private static bool ReadAt(Stream file, long offset, Span<byte> into)
    {
        if (offset < 0 || offset + into.Length > file.Length)
        {
            return false;
        }

        file.Position = offset;
        file.ReadExactly(into);
        return true;
    }
}

namespace Launcher.Core.Launching.Discs;

/// <summary>Which track of a CD <see cref="DiscImage.Open"/> reads; an image with no tracks (an ISO, a CSO) is the whole disc.</summary>
internal enum DiscTrack
{
    /// <summary>The first, if it's data.</summary>
    First,

    /// <summary>The first that's data: a PC Engine CD starts with an audio track.</summary>
    FirstData,

    /// <summary>The longest that's data.</summary>
    LargestData,

    /// <summary>A Dreamcast GD-ROM's data tracks, each at its place on the disc, so sectors are counted from the disc's start.</summary>
    GdRom,
}

/// <summary>
/// A disc image read as its 2048-byte user-data sectors, whatever it's stored as (R6: a PS2 game's serial is in its disc's
/// <c>SYSTEM.CNF</c>, <see cref="TitleId.ReadPs2"/>). The images come from outside the app: a format's reader checks
/// every length and offset against the file, and corrupt data is an <see cref="InvalidDataException"/>, never a crash.
/// </summary>
internal abstract class DiscImage : IDisposable
{
    /// <summary>A sector's user data.</summary>
    public const int SectorSize = 2048;

    /// <summary>Reads sector <paramref name="lba"/>'s user data into <paramref name="sector"/> (2,048 bytes); false past the image's end.</summary>
    /// <exception cref="InvalidDataException">The image is corrupt, or stored in a way the reader doesn't read.</exception>
    public abstract bool ReadSector(long lba, Span<byte> sector);

    public void Dispose()
    {
        Dispose(disposing: true);
        GC.SuppressFinalize(this);
    }

    protected abstract void Dispose(bool disposing);

    /// <summary>
    /// The image at <paramref name="path"/>, by its extension: <c>.iso</c>, <c>.cue</c> or <c>.gdi</c> (the track's file), <c>.gz</c>
    /// (a gzipped ISO), <c>.cso</c> or <c>.zso</c>, or <c>.chd</c>; null for another or one whose header isn't its format's.
    /// </summary>
    /// <exception cref="IOException">The file can't be read.</exception>
    /// <exception cref="UnauthorizedAccessException">The file can't be opened.</exception>
    public static DiscImage? Open(string path, DiscTrack track = DiscTrack.First)
    {
        var extension = Path.GetExtension(path).ToLowerInvariant();
        if (extension == ".cue")
        {
            return CueBin.Open(path, track);
        }

        if (extension == ".gdi")
        {
            return track == DiscTrack.GdRom ? GdiDisc.Open(path) : null;
        }

        if (extension is not (".iso" or ".gz" or ".cso" or ".zso" or ".chd"))
        {
            return null;
        }

        var file = File.OpenRead(path);
        try
        {
            DiscImage? image = extension switch
            {
                ".iso" => new SectorFile(file, SectorSize, 0),
                ".gz" => new GzipImage(file),
                ".cso" or ".zso" => CsoImage.Open(file),
                _ => ChdImage.Open(file, track),
            };
            if (image is null)
            {
                file.Dispose();
            }

            return image;
        }
        catch
        {
            file.Dispose();
            throw;
        }
    }

    /// <summary>Reads exactly <paramref name="into"/>'s length at <paramref name="offset"/>; false when the file ends first.</summary>
    protected static bool ReadAt(Stream file, long offset, Span<byte> into)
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

/// <summary>An image whose sectors are stored one after another, from <paramref name="start"/> on: an ISO (2,048 bytes each), or a raw CD track (2,352, the user data after its header).</summary>
internal sealed class SectorFile(Stream file, int stride, int dataOffset, long start = 0) : DiscImage
{
    public override bool ReadSector(long lba, Span<byte> sector) => lba >= 0 && ReadAt(file, start + (lba * stride) + dataOffset, sector[..SectorSize]);

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            file.Dispose();
        }
    }
}

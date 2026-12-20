using System.IO.Compression;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A gzipped ISO (PCSX2's <c>.gz</c>), read forward from its start, a sector behind the last one read starting the stream
/// again: a file can be anywhere on a disc (a PS2 DVD's <c>SYSTEM.CNF</c> past its first 64 MB, often), so one far in is
/// a read of everything before it, once a game, in the background.
/// </summary>
internal sealed class GzipImage(Stream file) : DiscImage
{
    private GZipStream? _stream;

    /// <summary>Where <see cref="_stream"/> is, in the disc's bytes.</summary>
    private long _position;

    public override bool ReadSector(long lba, Span<byte> sector)
    {
        var offset = lba * SectorSize;
        if (lba < 0)
        {
            return false;
        }

        if (_stream is null || offset < _position)
        {
            _stream?.Dispose();
            file.Position = 0;
            _stream = new GZipStream(file, CompressionMode.Decompress, leaveOpen: true);
            _position = 0;
        }

        Span<byte> skipped = stackalloc byte[SectorSize];
        while (_position < offset)
        {
            var skip = (int)Math.Min(SectorSize, offset - _position);
            if (_stream.ReadAtLeast(skipped[..skip], skip, throwOnEndOfStream: false) < skip)
            {
                return false;
            }

            _position += skip;
        }

        var read = _stream.ReadAtLeast(sector[..SectorSize], SectorSize, throwOnEndOfStream: false);
        _position += read;
        return read == SectorSize;
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _stream?.Dispose();
            file.Dispose();
        }
    }
}

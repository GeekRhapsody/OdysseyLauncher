using System.Buffers.Binary;
using System.IO.Compression;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A CSO or ZSO (maxcso's README_CSO.md and README_ZSO.md): a 24-byte header (<c>CISO</c> or <c>ZISO</c>, the disc's
/// size, the block size, the version, the index's shift), then an index of 32-bit offsets, one a block and one more for
/// the end, each shifted by the index's shift. A block's size is the next offset less its own. CSO v1: the offset's high
/// bit marks a block stored whole, else raw deflate. CSO v2: a block as large as a whole one is stored whole, else the
/// high bit marks LZ4, else deflate. ZSO: the high bit marks a block stored whole, else LZ4. Only the index entries of a
/// block read are read, and the last block decoded is kept.
/// </summary>
internal sealed class CsoImage : DiscImage
{
    private const int HeaderSize = 24;
    private const uint HighBit = 0x80000000;

    private readonly Stream _file;
    private readonly long _size;
    private readonly int _blockSize;
    private readonly int _version;
    private readonly int _shift;
    private readonly bool _lz4;
    private readonly byte[] _block;
    private long _cached = -1;

    private CsoImage(Stream file, long size, int blockSize, int version, int shift, bool lz4)
    {
        _file = file;
        _size = size;
        _blockSize = blockSize;
        _version = version;
        _shift = shift;
        _lz4 = lz4;
        _block = new byte[blockSize];
    }

    /// <summary>The image, or null when its header isn't a CSO's or a ZSO's, or has a block size no disc has.</summary>
    public static CsoImage? Open(Stream file)
    {
        Span<byte> header = stackalloc byte[HeaderSize];
        if (!ReadAt(file, 0, header))
        {
            return null;
        }

        var lz4 = header[..4].SequenceEqual("ZISO"u8);
        if (!lz4 && !header[..4].SequenceEqual("CISO"u8))
        {
            return null;
        }

        var size = BinaryPrimitives.ReadInt64LittleEndian(header[8..]);
        var blockSize = BinaryPrimitives.ReadInt32LittleEndian(header[16..]);
        int shift = header[21];

        // A sector lies in one block, which is at most 1 MB (maxcso's largest).
        return size <= 0 || blockSize < SectorSize || blockSize > 1024 * 1024 || blockSize % SectorSize != 0 || shift > 31
            ? null
            : new CsoImage(file, size, blockSize, header[20], shift, lz4);
    }

    public override bool ReadSector(long lba, Span<byte> sector)
    {
        var offset = lba * SectorSize;
        if (lba < 0 || offset + SectorSize > _size)
        {
            return false;
        }

        var block = offset / _blockSize;
        if (block != _cached)
        {
            Decode(block);
            _cached = block;
        }

        _block.AsSpan((int)(offset % _blockSize), SectorSize).CopyTo(sector);
        return true;
    }

    /// <summary>Decodes <paramref name="block"/> into <see cref="_block"/>.</summary>
    private void Decode(long block)
    {
        Span<byte> entries = stackalloc byte[8];
        if (!ReadAt(_file, HeaderSize + (block * 4), entries))
        {
            throw new InvalidDataException("The CSO's index ends early.");
        }

        var entry = BinaryPrimitives.ReadUInt32LittleEndian(entries);
        var start = (long)(entry & ~HighBit) << _shift;
        var length = ((long)(BinaryPrimitives.ReadUInt32LittleEndian(entries[4..]) & ~HighBit) << _shift) - start;
        var expected = (int)Math.Min(_blockSize, _size - (block * _blockSize));
        if (length <= 0 || length > 2L * _blockSize)
        {
            throw new InvalidDataException("A CSO block's size is out of range.");
        }

        var flagged = (entry & HighBit) != 0;
        var into = _block.AsSpan(0, expected);
        if (_version == 2 && !_lz4 ? length >= _blockSize : flagged)
        {
            if (!ReadAt(_file, start, into))
            {
                throw new InvalidDataException("A CSO block is past the file's end.");
            }

            return;
        }

        // The index's shift pads blocks (the last one past the file's end, perhaps): a block's codec stops once it's whole.
        if (start >= _file.Length)
        {
            throw new InvalidDataException("A CSO block is past the file's end.");
        }

        var stored = new byte[Math.Min(length, _file.Length - start)];
        if (!ReadAt(_file, start, stored))
        {
            throw new InvalidDataException("A CSO block is past the file's end.");
        }

        if (_lz4 || flagged)
        {
            Fill(Lz4Block.Decode(stored, into), expected);
            return;
        }

        using var deflate = new DeflateStream(new MemoryStream(stored), CompressionMode.Decompress);
        Fill(deflate.ReadAtLeast(into, expected, throwOnEndOfStream: false), expected);
    }

    private static void Fill(int decoded, int expected)
    {
        if (decoded != expected)
        {
            throw new InvalidDataException("A CSO block decodes to the wrong size.");
        }
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _file.Dispose();
        }
    }
}

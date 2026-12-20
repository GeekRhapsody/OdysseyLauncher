using System.Buffers.Binary;
using System.IO.Compression;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A GameCube or Wii disc image read at its disc offsets, whatever it's stored as (R7: its game id, and a Wii game's
/// title from its game partition's ticket, <see cref="TitleId.ReadDolphin"/>). The layouts are Dolphin's own
/// (Source/Core/DiscIO: CISOBlob, CompressedBlob, WbfsBlob, WIABlob). The images come from outside the app: every length
/// and offset is checked against the file, and corrupt data is an <see cref="InvalidDataException"/>, never a crash.
/// </summary>
internal abstract class NintendoDisc : IDisposable
{
    /// <summary>A Wii disc's largest size (dual layer): WBFS's block table covers it.</summary>
    private const long MaxDiscSize = 143432L * 2 * 0x8000;

    private readonly Stream _file;

    private NintendoDisc(Stream file) => _file = file;

    /// <summary>Reads <paramref name="into"/>'s length at disc offset <paramref name="offset"/>; false past what the image holds or can be read.</summary>
    /// <exception cref="InvalidDataException">The image is corrupt.</exception>
    public abstract bool Read(long offset, Span<byte> into);

    public void Dispose()
    {
        _file.Dispose();
        GC.SuppressFinalize(this);
    }

    /// <summary>
    /// The image at <paramref name="path"/>, by its extension: <c>.iso</c> or <c>.gcm</c> (NKit's too), <c>.ciso</c>,
    /// <c>.gcz</c>, <c>.wbfs</c> (its first file alone), <c>.rvz</c> or <c>.wia</c> (only their disc header, which they
    /// keep whole: the rest is compressed in groups this doesn't decode); null for another, or one whose header isn't its
    /// format's.
    /// </summary>
    /// <exception cref="IOException">The file can't be read.</exception>
    /// <exception cref="UnauthorizedAccessException">The file can't be opened.</exception>
    public static NintendoDisc? Open(string path)
    {
        var extension = Path.GetExtension(path).ToLowerInvariant();
        if (extension is not (".iso" or ".gcm" or ".ciso" or ".gcz" or ".wbfs" or ".rvz" or ".wia"))
        {
            return null;
        }

        var file = File.OpenRead(path);
        try
        {
            NintendoDisc? disc = extension switch
            {
                ".iso" or ".gcm" => new Plain(file),
                ".ciso" => Ciso.Open(file),
                ".gcz" => Gcz.Open(file),
                ".wbfs" => Wbfs.Open(file),
                _ => Wia.Open(file),
            };
            if (disc is null)
            {
                file.Dispose();
            }

            return disc;
        }
        catch
        {
            file.Dispose();
            throw;
        }
    }

    /// <summary>Reads exactly <paramref name="into"/>'s length at file offset <paramref name="offset"/>; false when the file ends first.</summary>
    private bool ReadFile(long offset, Span<byte> into)
    {
        if (offset < 0 || offset + into.Length > _file.Length)
        {
            return false;
        }

        _file.Position = offset;
        _file.ReadExactly(into);
        return true;
    }

    /// <summary>
    /// Reads across the image's blocks of <paramref name="blockSize"/> bytes, each by <paramref name="block"/> (block,
    /// offset in it, where to); a block the image doesn't store is zeros, as Dolphin reads it.
    /// </summary>
    private static bool ReadBlocks(long offset, Span<byte> into, long blockSize, ReadBlock block)
    {
        if (offset < 0 || offset + into.Length > MaxDiscSize)
        {
            return false;
        }

        while (!into.IsEmpty)
        {
            var within = offset % blockSize;
            var count = (int)Math.Min(into.Length, blockSize - within);
            if (!block(offset / blockSize, within, into[..count]))
            {
                return false;
            }

            offset += count;
            into = into[count..];
        }

        return true;
    }

    private delegate bool ReadBlock(long block, long within, Span<byte> into);

    /// <summary>An ISO or GCM: the disc as it is (an NKit ISO keeps its header and partition table where the disc has them).</summary>
    private sealed class Plain(Stream file) : NintendoDisc(file)
    {
        public override bool Read(long offset, Span<byte> into) => ReadFile(offset, into);
    }

    /// <summary>A CISO: <c>CISO</c>, the block size (little-endian), a byte a block (1 if stored), then the stored blocks in order from 0x8000.</summary>
    private sealed class Ciso : NintendoDisc
    {
        private const int HeaderSize = 0x8000;
        private readonly long _blockSize;
        private readonly long[] _stored;

        private Ciso(Stream file, long blockSize, long[] stored)
            : base(file)
        {
            _blockSize = blockSize;
            _stored = stored;
        }

        public static Ciso? Open(Stream file)
        {
            var header = new byte[HeaderSize];
            if (file.Length < HeaderSize || file.ReadAtLeast(header, HeaderSize, throwOnEndOfStream: false) < HeaderSize || !header.AsSpan(0, 4).SequenceEqual("CISO"u8))
            {
                return null;
            }

            var blockSize = BinaryPrimitives.ReadUInt32LittleEndian(header.AsSpan(4));
            if (blockSize is 0 or > 0x10000000)
            {
                throw new InvalidDataException($"A CISO's block size is {blockSize}.");
            }

            // Where each stored block is among those stored, -1 for one that isn't.
            var stored = new long[HeaderSize - 8];
            long next = 0;
            for (var i = 0; i < stored.Length; i++)
            {
                stored[i] = header[8 + i] == 1 ? next++ : -1;
            }

            return new Ciso(file, blockSize, stored);
        }

        public override bool Read(long offset, Span<byte> into) => ReadBlocks(offset, into, _blockSize, (block, within, to) =>
        {
            if (block >= _stored.Length)
            {
                return false;
            }

            if (_stored[block] < 0)
            {
                to.Clear();
                return true;
            }

            return ReadFile(HeaderSize + (_stored[block] * _blockSize) + within, to);
        });
    }

    /// <summary>
    /// A GCZ: a 32-byte header (little-endian), each block's offset (the top bit set for one stored as it is, else
    /// zlib), each block's hash, then the blocks.
    /// </summary>
    private sealed class Gcz : NintendoDisc
    {
        private const uint Magic = 0xB10BC001;
        private const ulong StoredFlag = 1UL << 63;
        private readonly long _compressedSize;
        private readonly long _blockSize;
        private readonly long _blocks;
        private readonly long _dataStart;
        private long _cachedBlock = -1;
        private byte[] _cached = [];

        private Gcz(Stream file, long compressedSize, long blockSize, long blocks)
            : base(file)
        {
            _compressedSize = compressedSize;
            _blockSize = blockSize;
            _blocks = blocks;
            _dataStart = 32 + (blocks * 12);
        }

        public static Gcz? Open(Stream file)
        {
            Span<byte> header = stackalloc byte[32];
            if (file.Length < 32 || file.ReadAtLeast(header, 32, throwOnEndOfStream: false) < 32 || BinaryPrimitives.ReadUInt32LittleEndian(header) != Magic)
            {
                return null;
            }

            var compressedSize = BinaryPrimitives.ReadInt64LittleEndian(header[8..]);
            var blockSize = BinaryPrimitives.ReadUInt32LittleEndian(header[24..]);
            var blocks = BinaryPrimitives.ReadUInt32LittleEndian(header[28..]);
            if (blockSize is 0 or > 0x1000000 || blocks == 0 || compressedSize < 0 || 32 + (blocks * 12L) + compressedSize > file.Length)
            {
                throw new InvalidDataException("A GCZ's header doesn't match its file.");
            }

            return new Gcz(file, compressedSize, blockSize, blocks);
        }

        public override bool Read(long offset, Span<byte> into) => ReadBlocks(offset, into, _blockSize, (block, within, to) =>
        {
            if (block >= _blocks)
            {
                return false;
            }

            if (block != _cachedBlock)
            {
                _cached = Decode(block);
                _cachedBlock = block;
            }

            if (within + to.Length > _cached.Length)
            {
                return false;
            }

            _cached.AsSpan((int)within, to.Length).CopyTo(to);
            return true;
        });

        private byte[] Decode(long block)
        {
            Span<byte> pointers = stackalloc byte[16];
            var last = block + 1 == _blocks;
            if (!ReadFile(32 + (block * 8), pointers[..(last ? 8 : 16)]))
            {
                throw new InvalidDataException("A GCZ's block table is cut short.");
            }

            var pointer = BinaryPrimitives.ReadUInt64LittleEndian(pointers);
            var start = (long)(pointer & ~StoredFlag);
            var end = last ? _compressedSize : (long)(BinaryPrimitives.ReadUInt64LittleEndian(pointers[8..]) & ~StoredFlag);
            if (start > end || end > _compressedSize || end - start > _blockSize + 0x1000)
            {
                throw new InvalidDataException($"A GCZ's block {block} is out of place.");
            }

            var stored = new byte[end - start];
            if (!ReadFile(_dataStart + start, stored))
            {
                throw new InvalidDataException($"A GCZ's block {block} is cut short.");
            }

            if ((pointer & StoredFlag) != 0)
            {
                return stored;
            }

            using var zlib = new ZLibStream(new MemoryStream(stored), CompressionMode.Decompress);
            var decoded = new byte[_blockSize];
            var length = 0;
            for (int read; length < decoded.Length && (read = zlib.Read(decoded, length, decoded.Length - length)) > 0;)
            {
                length += read;
            }

            return decoded[..length];
        }
    }

    /// <summary>
    /// A WBFS file: <c>WBFS</c>, its sector shifts at 8 and 9, then (at its first sector) the disc's header copy and the
    /// table of where each of the disc's WBFS blocks is (big-endian, 0 for one not stored). A split image's other files
    /// (<c>.wbf1</c> on) aren't read: a header or ticket past the first is no id.
    /// </summary>
    private sealed class Wbfs : NintendoDisc
    {
        private const int DiscInfoHeader = 0x100;
        private readonly long _tableAt;
        private readonly int _blockShift;

        private Wbfs(Stream file, long tableAt, int blockShift)
            : base(file)
        {
            _tableAt = tableAt;
            _blockShift = blockShift;
        }

        public static Wbfs? Open(Stream file)
        {
            Span<byte> header = stackalloc byte[12];
            if (file.Length < 12 || file.ReadAtLeast(header, 12, throwOnEndOfStream: false) < 12 || !header[..4].SequenceEqual("WBFS"u8))
            {
                return null;
            }

            int sectorShift = header[8], blockShift = header[9];
            if (sectorShift is < 9 or > 16 || blockShift is < 15 or > 30)
            {
                throw new InvalidDataException("A WBFS file's sector sizes are out of range.");
            }

            return new Wbfs(file, (1L << sectorShift) + DiscInfoHeader, blockShift);
        }

        public override bool Read(long offset, Span<byte> into) => ReadBlocks(offset, into, 1L << _blockShift, (block, within, to) =>
        {
            Span<byte> entry = stackalloc byte[2];
            if (!ReadFile(_tableAt + (block * 2), entry))
            {
                return false;
            }

            var at = BinaryPrimitives.ReadUInt16BigEndian(entry);
            if (at == 0)
            {
                to.Clear();
                return true;
            }

            return ReadFile(((long)at << _blockShift) + within, to);
        });
    }

    /// <summary>A WIA or RVZ: its 0x48-byte first header, then the second, whose disc header (the disc's first 0x80 bytes, kept whole) is at 0x58.</summary>
    private sealed class Wia(Stream file) : NintendoDisc(file)
    {
        private const int DiscHeaderAt = 0x58;
        private const int DiscHeaderSize = 0x80;

        public static Wia? Open(Stream file)
        {
            Span<byte> magic = stackalloc byte[4];
            return file.Length >= DiscHeaderAt + DiscHeaderSize && file.ReadAtLeast(magic, 4, throwOnEndOfStream: false) == 4 && (magic.SequenceEqual("WIA\x01"u8) || magic.SequenceEqual("RVZ\x01"u8))
                ? new Wia(file)
                : null;
        }

        public override bool Read(long offset, Span<byte> into) =>
            offset >= 0 && offset + into.Length <= DiscHeaderSize && ReadFile(DiscHeaderAt + offset, into);
    }
}

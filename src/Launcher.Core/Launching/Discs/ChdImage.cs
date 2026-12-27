// Ported from MAME's src/lib/util/chd.cpp and chdcodec.cpp (license: BSD-3-Clause, copyright-holders: Aaron Giles): its logic, in C#.

using System.Buffers.Binary;
using System.IO.Compression;
using System.Text;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A CHD v5 (MAME's src/lib/util/chd.cpp and chdcodec.cpp, BSD-3-Clause), a DVD's (<c>chdman createdvd</c>, 2,048-byte
/// sectors) or a CD's (<c>createcd</c>, 2,448-byte frames: the sector and its subcode, a track's user data after
/// its header: <see cref="ChdTracks"/>). Only the hunks a read touches are decoded, the last kept; the map is <see cref="ChdMap"/>. Codecs: <c>zlib</c>, <c>lzma</c>, <c>huff</c>,
/// <c>zstd</c> and <c>flac</c>, and the CD's <c>cdzl</c>, <c>cdlz</c>, <c>cdzs</c> and <c>cdfl</c> (<see cref="Flac"/>: about half of the owner's PS2 discs,
/// 2026-12-27, have their program in FLAC hunks); a hunk of another is an <see cref="InvalidDataException"/>. A CHD that needs a parent isn't read. A hunk's CRC-16 is checked, but a CD's,
/// whose subcode and ECC this doesn't rebuild.
/// </summary>
internal sealed class ChdImage : DiscImage
{
    private const int HeaderSize = 124;
    private const int CdFrame = 2448;
    private const int CdSector = 2352;

    private readonly Stream _file;
    private readonly uint[] _codecs;
    private readonly int _hunkBytes;
    private readonly long _logicalBytes;
    private readonly ChdMap _map;

    /// <summary>A CD's sectors, in its frames; null for a DVD.</summary>
    private readonly ChdSpan[]? _cd;

    private readonly byte[] _hunk;
    private long _cached = -1;

    private ChdImage(Stream file, uint[] codecs, int hunkBytes, long logicalBytes, ChdMap map, ChdSpan[]? cd)
    {
        _file = file;
        _codecs = codecs;
        _hunkBytes = hunkBytes;
        _logicalBytes = logicalBytes;
        _map = map;
        _cd = cd;
        _hunk = new byte[hunkBytes];
    }

    /// <summary>The image, or null when it isn't a CHD v5 this reads (another version, one needing a parent, a CD without the track).</summary>
    /// <exception cref="InvalidDataException">Its map is corrupt.</exception>
    public static ChdImage? Open(Stream file, DiscTrack track = DiscTrack.First)
    {
        var header = new byte[HeaderSize];
        if (!ReadAt(file, 0, header) || !header.AsSpan(0, 8).SequenceEqual("MComprHD"u8)
            || BinaryPrimitives.ReadUInt32BigEndian(header.AsSpan(8)) != HeaderSize || BinaryPrimitives.ReadUInt32BigEndian(header.AsSpan(12)) != 5
            || header.AsSpan(104, 20).ContainsAnyExcept((byte)0))
        {
            return null;
        }

        var codecs = new uint[4];
        for (var i = 0; i < 4; i++)
        {
            codecs[i] = BinaryPrimitives.ReadUInt32BigEndian(header.AsSpan(16 + (i * 4)));
        }

        var logicalBytes = BinaryPrimitives.ReadInt64BigEndian(header.AsSpan(32));
        var mapOffset = BinaryPrimitives.ReadInt64BigEndian(header.AsSpan(40));
        var metaOffset = BinaryPrimitives.ReadInt64BigEndian(header.AsSpan(48));
        var hunkBytes = BinaryPrimitives.ReadInt32BigEndian(header.AsSpan(56));
        var unitBytes = BinaryPrimitives.ReadInt32BigEndian(header.AsSpan(60));
        if (logicalBytes <= 0 || hunkBytes <= 0 || hunkBytes > 1024 * 1024 || unitBytes <= 0 || unitBytes > hunkBytes || mapOffset <= 0)
        {
            return null;
        }

        var isCd = unitBytes == CdFrame;
        var cd = isCd ? ChdTracks.Read(file, metaOffset, track) : null;
        if (isCd && cd is null)
        {
            return null;
        }

        var hunkCount = (logicalBytes + hunkBytes - 1) / hunkBytes;
        if (hunkCount > ChdMap.MaxHunks)
        {
            return null;
        }

        var map = ChdMap.Read(file, mapOffset, compressed: codecs[0] != 0, hunkCount, hunkBytes, unitBytes);
        var image = new ChdImage(file, codecs, hunkBytes, logicalBytes, map, cd);
        image.CorrectModes();
        return image;
    }

    /// <summary>
    /// A track said to be raw MODE1 whose sectors say MODE2 (some of the owner's PlayStation discs, 2026-12-27) is read
    /// as MODE2: its user data is after a subheader. The mode is a raw sector's sixteenth byte.
    /// </summary>
    private void CorrectModes()
    {
        const int Mode1Data = 16;
        for (var i = 0; _cd is not null && i < _cd.Length; i++)
        {
            var at = _cd[i].Frame * CdFrame;
            if (_cd[i].DataOffset != Mode1Data || at + CdSector > _logicalBytes)
            {
                continue;
            }

            Load(at / _hunkBytes, depth: 0);
            if (_hunk[(int)(at % _hunkBytes) + Mode1Data - 1] == 2)
            {
                _cd[i] = _cd[i] with { DataOffset = 24 };
            }
        }
    }

    public override bool ReadSector(long lba, Span<byte> sector)
    {
        if (lba < 0)
        {
            return false;
        }

        var offset = _cd is null ? lba * SectorSize : OffsetOf(lba);
        if (offset < 0 || offset + SectorSize > _logicalBytes)
        {
            return false;
        }

        // A sector lies in one hunk but for a hunk size no chdman writes; then it's read in pieces.
        for (var done = 0; done < SectorSize;)
        {
            var at = offset + done;
            Load(at / _hunkBytes, depth: 0);
            var within = (int)(at % _hunkBytes);
            var count = Math.Min(SectorSize - done, _hunkBytes - within);
            _hunk.AsSpan(within, count).CopyTo(sector[done..]);
            done += count;
        }

        return true;
    }

    /// <summary>Where a CD sector's user data is; -1 for one in none of the tracks.</summary>
    private long OffsetOf(long lba)
    {
        foreach (var span in _cd!)
        {
            if (lba >= span.Start && lba - span.Start < span.Count)
            {
                return ((span.Frame + lba - span.Start) * CdFrame) + span.DataOffset;
            }
        }

        return -1;
    }

    /// <summary>Decodes hunk <paramref name="number"/> into <see cref="_hunk"/>, unless it's there.</summary>
    private void Load(long number, int depth)
    {
        if (number == _cached)
        {
            return;
        }

        if (depth > 8)
        {
            throw new InvalidDataException("A CHD hunk refers to itself.");
        }

        _cached = -1;
        var (offset, length, crc, type) = _map.Entry(number);
        switch (type)
        {
            case < ChdMap.TypeNone:
                Decompress(_codecs[type], Stored(offset, length), _hunk);
                CheckCrc(_codecs[type], crc);
                break;
            case ChdMap.TypeNone:
                Stored(offset, (uint)_hunkBytes).CopyTo(_hunk, 0);
                CheckCrc(0, crc);
                break;
            case ChdMap.TypeRaw:
                Stored(offset, length).CopyTo(_hunk, 0);
                break;
            case ChdMap.TypeZeros:
                Array.Clear(_hunk);
                break;
            case ChdMap.TypeSelf:
                Load(offset, depth + 1);
                break;
            default:
                throw new InvalidDataException("A CHD hunk needs a parent.");
        }

        _cached = number;
    }

    private byte[] Stored(long offset, uint length)
    {
        if (length > _hunkBytes * 2L)
        {
            throw new InvalidDataException("A CHD hunk is larger than a hunk.");
        }

        var bytes = new byte[length];
        if (!ReadAt(_file, offset, bytes))
        {
            throw new InvalidDataException("A CHD hunk is past the file's end.");
        }

        return bytes;
    }

    private void CheckCrc(uint codec, ushort crc)
    {
        if (!IsCd(codec) && Crc16(_hunk) != crc)
        {
            throw new InvalidDataException("A CHD hunk doesn't match its CRC.");
        }
    }

    private static bool IsCd(uint codec) => codec is CodecCdlz or CodecCdzl or CodecCdzs or CodecCdfl;

    private const uint CodecZlib = 0x7A6C6962;
    private const uint CodecLzma = 0x6C7A6D61;
    private const uint CodecHuff = 0x68756666;
    private const uint CodecZstd = 0x7A737464;
    private const uint CodecCdlz = 0x63646C7A;
    private const uint CodecCdzl = 0x63647A6C;
    private const uint CodecCdzs = 0x63647A73;
    private const uint CodecFlac = 0x666C6163;
    private const uint CodecCdfl = 0x6364666C;

    /// <summary>A hunk's bytes from its codec (chdcodec.cpp's decompressors), exactly <paramref name="into"/>'s length.</summary>
    private static void Decompress(uint codec, ReadOnlySpan<byte> source, Span<byte> into)
    {
        switch (codec)
        {
            case CodecZlib:
                Inflate(source, into);
                break;
            case CodecLzma:
                Lzma.Decode(source, into);
                break;
            case CodecHuff:
                DecodeHuffman(source, into);
                break;
            case CodecZstd:
                Unzstd(source, into);
                break;
            case CodecFlac when source is [(byte)'L' or (byte)'B', ..]:
                Flac.Decode(source[1..], into, bigEndian: source[0] == 'B');
                break;
            case CodecCdfl:
                DecompressCdFlac(source, into);
                break;
            case CodecCdlz or CodecCdzl or CodecCdzs:
                DecompressCd(codec, source, into);
                break;
            default:
                throw new InvalidDataException($"A CHD hunk is compressed with a codec this doesn't read ({Tag(codec)}).");
        }
    }

    /// <summary>
    /// A CD hunk: a bit a frame saying its ECC was dropped, the base data's compressed length (2 or 3 bytes), the frames'
    /// sectors compressed together, then their subcode, not read. Each sector goes to its frame's start, as MAME puts it.
    /// </summary>
    private static void DecompressCd(uint codec, ReadOnlySpan<byte> source, Span<byte> into)
    {
        var frames = into.Length / CdFrame;
        var lengthBytes = into.Length < 65536 ? 2 : 3;
        var eccBytes = (frames + 7) / 8;
        var headerBytes = eccBytes + lengthBytes;
        if (source.Length < headerBytes)
        {
            throw new InvalidDataException("A CHD CD hunk is too short.");
        }

        var baseLength = lengthBytes == 2 ? BinaryPrimitives.ReadUInt16BigEndian(source[eccBytes..]) : (source[eccBytes] << 16) | (source[eccBytes + 1] << 8) | source[eccBytes + 2];
        if (baseLength > source.Length - headerBytes)
        {
            throw new InvalidDataException("A CHD CD hunk is too short.");
        }

        var sectors = new byte[frames * CdSector];
        var data = source.Slice(headerBytes, baseLength);
        Decompress(codec switch { CodecCdlz => CodecLzma, CodecCdzl => CodecZlib, _ => CodecZstd }, data, sectors);
        ToFrames(sectors, into);
    }

    /// <summary>A CD hunk in FLAC: the frames' sectors, as big-endian samples, with nothing before them, then their subcode, not read.</summary>
    private static void DecompressCdFlac(ReadOnlySpan<byte> source, Span<byte> into)
    {
        var sectors = new byte[into.Length / CdFrame * CdSector];
        Flac.Decode(source, sectors, bigEndian: true);
        ToFrames(sectors, into);
    }

    private static void ToFrames(ReadOnlySpan<byte> sectors, Span<byte> into)
    {
        into.Clear();
        for (var frame = 0; frame * CdSector < sectors.Length; frame++)
        {
            sectors.Slice(frame * CdSector, CdSector).CopyTo(into[(frame * CdFrame)..]);
        }
    }

    private static void Inflate(ReadOnlySpan<byte> source, Span<byte> into)
    {
        using var deflate = new DeflateStream(new MemoryStream(source.ToArray()), CompressionMode.Decompress);
        if (deflate.ReadAtLeast(into, into.Length, throwOnEndOfStream: false) != into.Length)
        {
            throw new InvalidDataException("A CHD zlib hunk is short.");
        }
    }

    private static void Unzstd(ReadOnlySpan<byte> source, Span<byte> into)
    {
        try
        {
            using var zstd = new ZstdSharp.Decompressor();
            if (zstd.Unwrap(source, into) != into.Length)
            {
                throw new InvalidDataException("A CHD zstd hunk is short.");
            }
        }
        catch (ZstdSharp.ZstdException e)
        {
            throw new InvalidDataException("A CHD zstd hunk is corrupt.", e);
        }
    }

    private static void DecodeHuffman(ReadOnlySpan<byte> source, Span<byte> into)
    {
        var bits = new ChdBits(source);
        var tree = new ChdHuffman(256, 16);
        tree.ImportTreeHuffman(ref bits);
        for (var i = 0; i < into.Length; i++)
        {
            into[i] = (byte)tree.DecodeOne(ref bits);
        }

        if (bits.Overflowed)
        {
            throw new InvalidDataException("A CHD huff hunk runs past its data.");
        }
    }

    /// <summary>The CRC-16 MAME checks a hunk with: CCITT's, from 0xFFFF.</summary>
    private static ushort Crc16(ReadOnlySpan<byte> bytes)
    {
        var crc = 0xFFFF;
        foreach (var b in bytes)
        {
            crc ^= b << 8;
            for (var bit = 0; bit < 8; bit++)
            {
                crc = (crc & 0x8000) != 0 ? (crc << 1) ^ 0x1021 : crc << 1;
            }
        }

        return (ushort)crc;
    }

    private static string Tag(uint codec) => Encoding.ASCII.GetString(BitConverter.GetBytes(BinaryPrimitives.ReverseEndianness(codec)));

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _file.Dispose();
        }
    }

}

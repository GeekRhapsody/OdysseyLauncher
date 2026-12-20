// Ported from MAME's src/lib/util/chd.cpp and chdcodec.cpp (license: BSD-3-Clause, copyright-holders: Aaron Giles): its logic, in C#.

using System.Buffers.Binary;
using System.IO.Compression;
using System.Text;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// A CHD v5 (MAME's src/lib/util/chd.cpp and chdcodec.cpp, BSD-3-Clause), a DVD's (<c>chdman createdvd</c>, 2,048-byte
/// sectors) or a CD's (<c>createcd</c>, 2,448-byte frames: the sector and its subcode, the first track's user data after
/// its header). Only the hunks a read touches are decoded, the last kept; the map is <see cref="ChdMap"/>. Codecs: <c>zlib</c>, <c>lzma</c>, <c>huff</c>
/// and <c>zstd</c>, and the CD's <c>cdzl</c>, <c>cdlz</c> and <c>cdzs</c>; a hunk of another (<c>flac</c>, <c>cdfl</c>:
/// chdman's default lists include them, and on the owner's 895 PS2 discs, 2026-12-20, one disc's file system had a
/// <c>cdfl</c> hunk) is an <see cref="InvalidDataException"/>. A CHD that needs a parent isn't read. A hunk's CRC-16 is checked, but a CD's,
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

    /// <summary>A CD's frames: where the first track's user data starts in a frame, and the frames before it (a stored pregap).</summary>
    private readonly (int DataOffset, long FirstFrame)? _cd;

    private readonly byte[] _hunk;
    private long _cached = -1;

    private ChdImage(Stream file, uint[] codecs, int hunkBytes, long logicalBytes, ChdMap map, (int, long)? cd)
    {
        _file = file;
        _codecs = codecs;
        _hunkBytes = hunkBytes;
        _logicalBytes = logicalBytes;
        _map = map;
        _cd = cd;
        _hunk = new byte[hunkBytes];
    }

    /// <summary>The image, or null when it isn't a CHD v5 this reads (another version, one needing a parent, a CD whose first track is audio).</summary>
    /// <exception cref="InvalidDataException">Its map is corrupt.</exception>
    public static ChdImage? Open(Stream file)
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

        var cd = unitBytes == CdFrame ? CdTrack(file, metaOffset) : (0, 0);
        if (cd is null)
        {
            return null;
        }

        var hunkCount = (logicalBytes + hunkBytes - 1) / hunkBytes;
        if (hunkCount > ChdMap.MaxHunks)
        {
            return null;
        }

        var map = ChdMap.Read(file, mapOffset, compressed: codecs[0] != 0, hunkCount, hunkBytes, unitBytes);
        return new ChdImage(file, codecs, hunkBytes, logicalBytes, map, unitBytes == CdFrame ? cd : null);
    }

    public override bool ReadSector(long lba, Span<byte> sector)
    {
        if (lba < 0)
        {
            return false;
        }

        var offset = _cd is { } cd ? ((cd.FirstFrame + lba) * CdFrame) + cd.DataOffset : lba * SectorSize;
        if (offset + SectorSize > _logicalBytes)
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

    private static bool IsCd(uint codec) => codec is CodecCdlz or CodecCdzl or CodecCdzs;

    private const uint CodecZlib = 0x7A6C6962;
    private const uint CodecLzma = 0x6C7A6D61;
    private const uint CodecHuff = 0x68756666;
    private const uint CodecZstd = 0x7A737464;
    private const uint CodecCdlz = 0x63646C7A;
    private const uint CodecCdzl = 0x63647A6C;
    private const uint CodecCdzs = 0x63647A73;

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
        into.Clear();
        for (var frame = 0; frame < frames; frame++)
        {
            sectors.AsSpan(frame * CdSector, CdSector).CopyTo(into[(frame * CdFrame)..]);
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

    /// <summary>
    /// A CD's first track (its <c>CHT2</c> or <c>CHTR</c> metadata, cdrom.h): where its user data starts in a frame, and
    /// the frames of a pregap stored before it (a <c>PGTYPE</c> starting <c>V</c>); null for an audio first track. A CD
    /// with no track metadata is read as MODE1_RAW.
    /// </summary>
    private static (int, long)? CdTrack(Stream file, long metaOffset)
    {
        Span<byte> entry = stackalloc byte[16];
        for (var (at, seen) = (metaOffset, 0); at != 0 && seen < 64 && ReadAt(file, at, entry); seen++)
        {
            var tag = BinaryPrimitives.ReadUInt32BigEndian(entry);
            var length = (entry[5] << 16) | (entry[6] << 8) | entry[7];
            var next = BinaryPrimitives.ReadInt64BigEndian(entry[8..]);
            if ((tag is 0x43485432 or 0x43485452) && length <= 1024)
            {
                var text = new byte[length];
                return ReadAt(file, at + 16, text) ? TrackLayout(Encoding.ASCII.GetString(text).TrimEnd('\0')) : null;
            }

            at = next;
        }

        return (16, 0);
    }

    /// <summary>A track's metadata (<c>TRACK:1 TYPE:MODE2_RAW SUBTYPE:NONE FRAMES:223 PREGAP:0 PGTYPE:MODE1 ...</c>) as its layout.</summary>
    private static (int, long)? TrackLayout(string metadata)
    {
        string? Field(string name) => metadata.Split(' ').FirstOrDefault(f => f.StartsWith(name + ":", StringComparison.Ordinal))?[(name.Length + 1)..];
        int? offset = Field("TYPE") switch
        {
            "MODE1" or "MODE2_FORM1" => 0,
            "MODE1_RAW" => 16,
            "MODE2" or "MODE2_FORM_MIX" => 8,
            "MODE2_RAW" => 24,
            _ => null,
        };
        var pregap = Field("PGTYPE") is { } type && type.StartsWith('V') && long.TryParse(Field("PREGAP"), out var frames) ? frames : 0;
        return offset is { } dataOffset ? (dataOffset, pregap) : null;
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

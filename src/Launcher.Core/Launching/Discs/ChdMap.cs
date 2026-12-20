// Ported from MAME's src/lib/util/chd.cpp (license: BSD-3-Clause, copyright-holders: Aaron Giles): its logic, in C#.

using System.Buffers.Binary;

namespace Launcher.Core.Launching.Discs;

/// <summary>A hunk's map entry: its type, and a stored hunk's offset, length and CRC, or the hunk a reference names (in <see cref="Offset"/>).</summary>
internal readonly record struct ChdMapEntry(long Offset, uint Length, ushort Crc, byte Type);

/// <summary>
/// A CHD v5's map of its hunks (MAME's chd.cpp). An uncompressed CHD's is a 32-bit hunk number a hunk, read when asked.
/// A compressed CHD's (<c>decompress_v5_map</c>) is a 16-byte header, then every hunk's type, Huffman-coded with runs,
/// then each hunk's length and CRC, or reference, in bits whose widths the header gives, a stored hunk's offset following
/// on from the one before. A disc's files can be anywhere on it (a PS2 DVD's <c>SYSTEM.CNF</c> past its first 64 MB on
/// 268 of the owner's 895), so every type is kept (a byte a hunk) and the rest is replayed from the nearest of a checkpoint every
/// <see cref="Stride"/> hunks, rather than a table of every entry.
/// </summary>
internal sealed class ChdMap
{
    // The types (chd.cpp): a compressor's index (0 to 3), then the others; the pseudo-types only appear in the coded map.
    public const byte TypeNone = 4;
    public const byte TypeSelf = 5;
    public const byte TypeParent = 6;
    private const byte RleSmall = 7;
    private const byte RleLarge = 8;
    private const byte Self0 = 9;
    private const byte Self1 = 10;
    private const byte ParentSelf = 11;
    private const byte Parent0 = 12;
    private const byte Parent1 = 13;

    // An uncompressed CHD's hunks (its map has no types): one stored with no CRC, or one of zeros.
    public const byte TypeRaw = 0xFE;
    public const byte TypeZeros = 0xFF;

    /// <summary>The most hunks a map may have: 256 GB of 4 KB hunks, past any disc.</summary>
    public const long MaxHunks = 1L << 26;

    private const int Stride = 256;

    private readonly Stream? _raw;
    private readonly long _rawOffset;
    private readonly byte[] _coded = [];
    private readonly byte[] _types = [];
    private readonly List<Replay> _checkpoints = [];
    private readonly (int Length, int Self, int Parent) _widths;
    private readonly int _hunkBytes;
    private readonly int _unitBytes;
    private readonly long _hunkCount;

    private ChdMap(Stream raw, long rawOffset, long hunkCount, int hunkBytes)
    {
        _raw = raw;
        _rawOffset = rawOffset;
        _hunkCount = hunkCount;
        _hunkBytes = hunkBytes;
    }

    private ChdMap(byte[] coded, byte[] types, (int, int, int) widths, int hunkBytes, int unitBytes)
    {
        _coded = coded;
        _types = types;
        _hunkCount = types.Length;
        _widths = widths;
        _hunkBytes = hunkBytes;
        _unitBytes = unitBytes;
    }

    /// <summary>The map at <paramref name="mapOffset"/>: an uncompressed CHD's, or a compressed one's, decoded.</summary>
    /// <exception cref="InvalidDataException">The map is corrupt.</exception>
    public static ChdMap Read(Stream file, long mapOffset, bool compressed, long hunkCount, int hunkBytes, int unitBytes)
    {
        if (!compressed)
        {
            return new ChdMap(file, mapOffset, hunkCount, hunkBytes);
        }

        var header = new byte[16];
        file.Position = mapOffset;
        if (mapOffset + 16 > file.Length || file.ReadAtLeast(header, 16, throwOnEndOfStream: false) != 16)
        {
            throw new InvalidDataException("A CHD's map is past the file's end.");
        }

        var mapBytes = BinaryPrimitives.ReadUInt32BigEndian(header);
        if (mapBytes > 64 * 1024 * 1024 || mapOffset + 16 + mapBytes > file.Length)
        {
            throw new InvalidDataException("A CHD's map is past the file's end.");
        }

        // A field is at most 32 bits wide: the bit reader's (and MAME's) limit.
        if (header[12] > 32 || header[13] > 32 || header[14] > 32)
        {
            throw new InvalidDataException("A CHD's map is corrupt.");
        }

        var coded = new byte[mapBytes];
        file.ReadExactly(coded);
        var bits = new ChdBits(coded);
        var types = Types(ref bits, hunkCount);
        var map = new ChdMap(coded, types, (header[12], header[13], header[14]), hunkBytes, unitBytes);
        var first = ((long)BinaryPrimitives.ReadUInt16BigEndian(header.AsSpan(4)) << 32) | BinaryPrimitives.ReadUInt32BigEndian(header.AsSpan(6));
        map.Checkpoint(bits.Position, first);
        return map;
    }

    /// <summary>Hunk <paramref name="hunk"/>'s entry.</summary>
    /// <exception cref="InvalidDataException">The map is corrupt, or past the file's end.</exception>
    public ChdMapEntry Entry(long hunk)
    {
        // A hunk a self reference names can be any number, in a corrupt map.
        if (hunk < 0 || hunk >= _hunkCount)
        {
            throw new InvalidDataException("A CHD hunk refers outside the disc.");
        }

        if (_raw is not null)
        {
            Span<byte> number = stackalloc byte[4];
            _raw.Position = _rawOffset + (hunk * 4);
            if (_rawOffset + (hunk * 4) + 4 > _raw.Length || _raw.ReadAtLeast(number, 4, throwOnEndOfStream: false) != 4)
            {
                throw new InvalidDataException("A CHD's map is past the file's end.");
            }

            var block = BinaryPrimitives.ReadUInt32BigEndian(number);
            return block == 0 ? new ChdMapEntry(0, 0, 0, TypeZeros) : new ChdMapEntry((long)block * _hunkBytes, (uint)_hunkBytes, 0, TypeRaw);
        }

        var replay = _checkpoints[(int)(hunk / Stride)];
        var bits = new ChdBits(_coded, replay.Bit);
        ChdMapEntry entry = default;
        for (var at = hunk - (hunk % Stride); at <= hunk; at++)
        {
            entry = Step(ref bits, ref replay, at);
        }

        return entry;
    }

    /// <summary>Every hunk's type: a type, or a run of the last one (one, then 2 and more).</summary>
    private static byte[] Types(ref ChdBits bits, long hunkCount)
    {
        var tree = new ChdHuffman(16, 8);
        tree.ImportTreeRle(ref bits);
        var types = new byte[hunkCount];
        byte last = 0;
        var repeat = 0L;
        for (var hunk = 0L; hunk < hunkCount; hunk++)
        {
            if (repeat > 0)
            {
                repeat--;
            }
            else
            {
                var value = (byte)tree.DecodeOne(ref bits);
                repeat = value switch
                {
                    RleSmall => 2 + tree.DecodeOne(ref bits),
                    RleLarge => 2 + 16 + (tree.DecodeOne(ref bits) << 4) + tree.DecodeOne(ref bits),
                    _ => 0,
                };
                last = value is RleSmall or RleLarge ? last : value;
            }

            types[hunk] = last;
        }

        if (bits.Overflowed)
        {
            throw new InvalidDataException("A CHD's map runs past its data.");
        }

        return types;
    }

    /// <summary>Goes through every hunk's entry once, keeping where each stride's first starts.</summary>
    private void Checkpoint(long bit, long firstOffset)
    {
        var replay = new Replay(bit, firstOffset, 0, 0);
        var bits = new ChdBits(_coded, bit);
        for (var hunk = 0L; hunk < _types.Length; hunk++)
        {
            if (hunk % Stride == 0)
            {
                _checkpoints.Add(replay with { Bit = bits.Position });
            }

            Step(ref bits, ref replay, hunk);
        }

        if (bits.Overflowed)
        {
            throw new InvalidDataException("A CHD's map runs past its data.");
        }
    }

    /// <summary>One hunk's entry, from the bits and the state the hunks before it left.</summary>
    private ChdMapEntry Step(ref ChdBits bits, ref Replay replay, long hunk)
    {
        var type = _types[hunk];
        switch (type)
        {
            case < TypeNone or TypeNone:
                var length = type == TypeNone ? (uint)_hunkBytes : bits.Read(_widths.Length);
                var entry = new ChdMapEntry(replay.Offset, length, (ushort)bits.Read(16), type);
                replay = replay with { Offset = replay.Offset + length };
                return entry;
            case TypeSelf or Self0 or Self1:
                var self = type == TypeSelf ? bits.Read(_widths.Self) : type == Self1 ? replay.LastSelf + 1 : replay.LastSelf;
                replay = replay with { LastSelf = self };
                return new ChdMapEntry(self, 0, 0, TypeSelf);
            case TypeParent or ParentSelf or Parent0 or Parent1:
                var parent = type switch
                {
                    TypeParent => bits.Read(_widths.Parent),
                    ParentSelf => hunk * _hunkBytes / _unitBytes,
                    Parent1 => replay.LastParent + (_hunkBytes / _unitBytes),
                    _ => replay.LastParent,
                };
                replay = replay with { LastParent = parent };
                return new ChdMapEntry(parent, 0, 0, TypeParent);
            default:
                throw new InvalidDataException("A CHD's map has a hunk of no known type.");
        }
    }

    /// <summary>Where the second pass is: its bit, the next stored hunk's offset, and the last self and parent references.</summary>
    private readonly record struct Replay(long Bit, long Offset, long LastSelf, long LastParent);
}

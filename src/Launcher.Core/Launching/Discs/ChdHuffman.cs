// Ported from MAME's src/lib/util/bitstream.h and huffman.cpp (license: BSD-3-Clause, copyright-holders: Aaron Giles): its logic, in C#.

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// The bits of a CHD's map and <c>huff</c> hunks, most significant first; past the end they read as zeros, as MAME's
/// <c>bitstream_in</c> does (its callers then check <see cref="Overflowed"/>).
/// </summary>
internal ref struct ChdBits(ReadOnlySpan<byte> source, long bit = 0)
{
    private readonly ReadOnlySpan<byte> _source = source;
    private long _bit = bit;

    /// <summary>The bits read so far: where a reader started there goes on from.</summary>
    public readonly long Position => _bit;

    /// <summary>Whether more bits were read than there are.</summary>
    public readonly bool Overflowed => _bit > (long)_source.Length * 8;

    /// <summary>The next <paramref name="count"/> bits (0 to 32) without taking them.</summary>
    public readonly uint Peek(int count)
    {
        if (count == 0)
        {
            return 0;
        }

        // The eight bytes from the one the next bit is in: enough for 32 bits at any bit offset.
        var at = _bit >> 3;
        var window = 0UL;
        for (var i = 0; i < 8; i++)
        {
            window = (window << 8) | (at + i < _source.Length ? _source[(int)(at + i)] : 0UL);
        }

        return (uint)((window << (int)(_bit & 7)) >> (64 - count));
    }

    public void Skip(int count) => _bit += count;

    public uint Read(int count)
    {
        var value = Peek(count);
        _bit += count;
        return value;
    }
}

/// <summary>
/// MAME's Huffman decoder (src/lib/util/huffman.cpp, BSD-3-Clause), as a CHD's map (16 codes, 8 bits at most, its tree
/// run-length coded) and its <c>huff</c> codec (256 codes, 16 bits, its tree itself Huffman-coded) use it: each code's
/// length read, canonical codes assigned from the lengths, and a table that looks a code up by its next bits.
/// </summary>
internal sealed class ChdHuffman
{
    private readonly int _numCodes;
    private readonly int _maxBits;
    private readonly byte[] _lengths;

    /// <summary>By the next <see cref="_maxBits"/> bits, the code (above the low 5 bits) and its length (in them).</summary>
    private readonly uint[] _lookup;

    public ChdHuffman(int numCodes, int maxBits)
    {
        _numCodes = numCodes;
        _maxBits = maxBits;
        _lengths = new byte[numCodes];
        _lookup = new uint[1 << maxBits];
    }

    public uint DecodeOne(ref ChdBits bits)
    {
        var lookup = _lookup[bits.Peek(_maxBits)];
        bits.Skip((int)(lookup & 0x1F));
        return lookup >> 5;
    }

    /// <summary>Reads the tree as the map writes it: each length in 3 to 5 bits, a 1 escaping a repeat or a 1 itself.</summary>
    /// <exception cref="InvalidDataException">The tree is corrupt.</exception>
    public void ImportTreeRle(ref ChdBits bits)
    {
        var numBits = _maxBits >= 16 ? 5 : _maxBits >= 8 ? 4 : 3;
        for (var node = 0; node < _numCodes;)
        {
            var length = (int)bits.Read(numBits);
            if (length != 1)
            {
                _lengths[node++] = (byte)length;
                continue;
            }

            length = (int)bits.Read(numBits);
            if (length == 1)
            {
                _lengths[node++] = 1;
                continue;
            }

            var repeat = (int)bits.Read(numBits) + 3;
            if (node + repeat > _numCodes)
            {
                throw new InvalidDataException("A CHD's Huffman tree is corrupt.");
            }

            _lengths.AsSpan(node, repeat).Fill((byte)length);
            node += repeat;
        }

        Build(ref bits);
    }

    /// <summary>Reads the tree as the <c>huff</c> codec writes it: a small tree of 24 codes, then the lengths coded with it, a 0 a run.</summary>
    /// <exception cref="InvalidDataException">The tree is corrupt.</exception>
    public void ImportTreeHuffman(ref ChdBits bits)
    {
        var small = new ChdHuffman(24, 6);
        small._lengths[0] = (byte)bits.Read(3);
        var start = (int)bits.Read(3) + 1;
        var count = 0;
        for (var index = 1; index < 24; index++)
        {
            if (index < start || count == 7)
            {
                continue;
            }

            count = (int)bits.Read(3);
            small._lengths[index] = (byte)(count == 7 ? 0 : count);
        }

        small.Build(ref bits);
        var runBits = 0;
        for (var rest = (uint)(_numCodes - 9); rest != 0; rest >>= 1)
        {
            runBits++;
        }

        byte last = 0;
        for (var code = 0; code < _numCodes;)
        {
            var value = small.DecodeOne(ref bits);
            if (value != 0)
            {
                _lengths[code++] = last = (byte)(value - 1);
                continue;
            }

            var run = (int)bits.Read(3) + 2;
            if (run == 7 + 2)
            {
                run += (int)bits.Read(runBits);
            }

            for (; run != 0 && code < _numCodes; run--)
            {
                _lengths[code++] = last;
            }
        }

        Build(ref bits);
    }

    /// <summary>Assigns canonical codes by length (MAME's <c>assign_canonical_codes</c>) and fills the lookup table.</summary>
    private void Build(ref ChdBits bits)
    {
        var histogram = new uint[33];
        foreach (var length in _lengths)
        {
            if (length > _maxBits)
            {
                throw new InvalidDataException("A CHD's Huffman tree is corrupt.");
            }

            histogram[length]++;
        }

        var start = 0u;
        for (var length = 32; length > 0; length--)
        {
            var next = (start + histogram[length]) >> 1;
            if (length != 1 && next * 2 != start + histogram[length])
            {
                throw new InvalidDataException("A CHD's Huffman tree is corrupt.");
            }

            histogram[length] = start;
            start = next;
        }

        for (var code = 0; code < _numCodes; code++)
        {
            int length = _lengths[code];
            if (length == 0)
            {
                continue;
            }

            var shift = _maxBits - length;
            var first = histogram[length]++ << shift;
            var last = ((histogram[length]) << shift) - 1;
            if (last >= _lookup.Length)
            {
                throw new InvalidDataException("A CHD's Huffman tree is corrupt.");
            }

            _lookup.AsSpan((int)first, (int)(last - first + 1)).Fill(((uint)code << 5) | (uint)length);
        }

        if (bits.Overflowed)
        {
            throw new InvalidDataException("A CHD's Huffman tree runs past its data.");
        }
    }
}

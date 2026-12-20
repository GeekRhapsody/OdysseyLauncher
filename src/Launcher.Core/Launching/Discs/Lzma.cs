namespace Launcher.Core.Launching.Discs;

/// <summary>
/// An LZMA decoder for a CHD's <c>lzma</c> and <c>cdlz</c> hunks: a raw stream (no header) of known length, decoded into a
/// buffer that is its own window. Ported from the reference decoder in the LZMA SDK's <c>lzma-specification.txt</c>
/// (Igor Pavlov, placed in the public domain), its names kept; the SDK's optimised decoders aren't needed for a hunk's
/// few kilobytes. MAME's CHD writer uses lc 3, lp 0 and pb 2 (level 6's defaults, chdcodec.cpp).
/// </summary>
internal sealed class Lzma
{
    private const int NumStates = 12;
    private const int NumPosBitsMax = 4;
    private const int NumLenToPosStates = 4;
    private const int EndPosModelIndex = 14;
    private const int NumFullDistances = 1 << (EndPosModelIndex >> 1);
    private const int NumAlignBits = 4;
    private const int MatchMinLen = 2;

    private readonly int _lc;
    private readonly int _lp;
    private readonly int _pb;
    private readonly ushort[] _literals;
    private readonly ushort[] _isMatch = Probs(NumStates << NumPosBitsMax);
    private readonly ushort[] _isRep = Probs(NumStates);
    private readonly ushort[] _isRepG0 = Probs(NumStates);
    private readonly ushort[] _isRepG1 = Probs(NumStates);
    private readonly ushort[] _isRepG2 = Probs(NumStates);
    private readonly ushort[] _isRep0Long = Probs(NumStates << NumPosBitsMax);
    private readonly ushort[] _posSlot = Probs(NumLenToPosStates << 6);
    private readonly ushort[] _posDecoders = Probs(1 + NumFullDistances - EndPosModelIndex);
    private readonly ushort[] _align = Probs(1 << NumAlignBits);
    private readonly LenDecoder _len = new();
    private readonly LenDecoder _repLen = new();

    private Lzma(int lc, int lp, int pb)
    {
        _lc = lc;
        _lp = lp;
        _pb = pb;
        _literals = Probs(0x300 << (lc + lp));
    }

    /// <summary>Decodes <paramref name="source"/> to exactly <paramref name="output"/>'s length.</summary>
    /// <exception cref="InvalidDataException">The stream is corrupt, or ends before or after that length.</exception>
    public static void Decode(ReadOnlySpan<byte> source, Span<byte> output, int lc = 3, int lp = 0, int pb = 2) =>
        new Lzma(lc, lp, pb).Run(source, output);

    private void Run(ReadOnlySpan<byte> source, Span<byte> output)
    {
        var rc = new RangeDecoder(source);
        uint rep0 = 0, rep1 = 0, rep2 = 0, rep3 = 0;
        var state = 0;
        var pos = 0;
        while (pos < output.Length)
        {
            var posState = pos & ((1 << _pb) - 1);
            var state2 = (state << NumPosBitsMax) + posState;
            if (rc.DecodeBit(ref _isMatch[state2]) == 0)
            {
                output[pos] = DecodeLiteral(ref rc, output, pos, state, rep0);
                pos++;
                state = state < 4 ? 0 : state < 10 ? state - 3 : state - 6;
                continue;
            }

            int len;
            if (rc.DecodeBit(ref _isRep[state]) != 0)
            {
                if (pos == 0)
                {
                    throw new InvalidDataException("An LZMA stream repeats before it has written anything.");
                }

                if (rc.DecodeBit(ref _isRepG0[state]) != 0)
                {
                    (rep0, rep1, rep2, rep3) = RepDistances(ref rc, state, rep0, rep1, rep2, rep3);
                }
                else if (rc.DecodeBit(ref _isRep0Long[state2]) == 0)
                {
                    // A short rep: one byte from rep0.
                    state = state < 7 ? 9 : 11;
                    output[pos] = output[pos - (int)rep0 - 1];
                    pos++;
                    continue;
                }

                len = _repLen.Decode(ref rc, posState);
                state = state < 7 ? 8 : 11;
            }
            else
            {
                (rep3, rep2, rep1) = (rep2, rep1, rep0);
                len = _len.Decode(ref rc, posState);
                state = state < 7 ? 7 : 10;
                rep0 = DecodeDistance(ref rc, len);
                if (rep0 == uint.MaxValue || rep0 >= pos)
                {
                    // The end marker, before the hunk is whole, or a distance before the start.
                    throw new InvalidDataException("An LZMA stream ends early, or reaches back before its start.");
                }
            }

            pos = CopyMatch(output, pos, (int)rep0 + 1, len + MatchMinLen);
        }
    }

    /// <summary>The distances after a rep match of rep1, rep2 or rep3: the one it uses moves to the front.</summary>
    private (uint, uint, uint, uint) RepDistances(ref RangeDecoder rc, int state, uint rep0, uint rep1, uint rep2, uint rep3)
    {
        if (rc.DecodeBit(ref _isRepG1[state]) == 0)
        {
            return (rep1, rep0, rep2, rep3);
        }

        return rc.DecodeBit(ref _isRepG2[state]) == 0 ? (rep2, rep0, rep1, rep3) : (rep3, rep0, rep1, rep2);
    }

    private byte DecodeLiteral(ref RangeDecoder rc, Span<byte> output, int pos, int state, uint rep0)
    {
        var prevByte = pos > 0 ? output[pos - 1] : 0;
        var litState = ((pos & ((1 << _lp) - 1)) << _lc) + (prevByte >> (8 - _lc));
        var probs = _literals.AsSpan(0x300 * litState, 0x300);
        var symbol = 1;
        if (state >= 7)
        {
            int matchByte = output[pos - (int)rep0 - 1];
            do
            {
                var matchBit = (matchByte >> 7) & 1;
                matchByte <<= 1;
                var bit = rc.DecodeBit(ref probs[((1 + matchBit) << 8) + symbol]);
                symbol = (symbol << 1) | bit;
                if (matchBit != bit)
                {
                    break;
                }
            }
            while (symbol < 0x100);
        }

        while (symbol < 0x100)
        {
            symbol = (symbol << 1) | rc.DecodeBit(ref probs[symbol]);
        }

        return (byte)(symbol - 0x100);
    }

    private uint DecodeDistance(ref RangeDecoder rc, int len)
    {
        var lenState = Math.Min(len, NumLenToPosStates - 1);
        var posSlot = BitTreeDecode(ref rc, _posSlot.AsSpan(lenState << 6, 1 << 6), 6);
        if (posSlot < 4)
        {
            return (uint)posSlot;
        }

        var numDirectBits = (posSlot >> 1) - 1;
        var dist = (uint)(2 | (posSlot & 1)) << numDirectBits;
        if (posSlot < EndPosModelIndex)
        {
            return dist + BitTreeReverseDecode(ref rc, _posDecoders.AsSpan((int)dist - posSlot), numDirectBits);
        }

        dist += rc.DecodeDirectBits(numDirectBits - NumAlignBits) << NumAlignBits;
        return dist + BitTreeReverseDecode(ref rc, _align, NumAlignBits);
    }

    /// <summary>Copies a match of <paramref name="len"/> bytes from <paramref name="distance"/> back; the position after it.</summary>
    private static int CopyMatch(Span<byte> output, int pos, int distance, int len)
    {
        if (len > output.Length - pos)
        {
            throw new InvalidDataException("An LZMA stream runs past its hunk.");
        }

        for (var end = pos + len; pos < end; pos++)
        {
            output[pos] = output[pos - distance];
        }

        return pos;
    }

    private static int BitTreeDecode(ref RangeDecoder rc, Span<ushort> probs, int numBits)
    {
        var m = 1;
        for (var i = 0; i < numBits; i++)
        {
            m = (m << 1) + rc.DecodeBit(ref probs[m]);
        }

        return m - (1 << numBits);
    }

    private static uint BitTreeReverseDecode(ref RangeDecoder rc, Span<ushort> probs, int numBits)
    {
        var m = 1;
        var symbol = 0u;
        for (var i = 0; i < numBits; i++)
        {
            var bit = rc.DecodeBit(ref probs[m]);
            m = (m << 1) + bit;
            symbol |= (uint)bit << i;
        }

        return symbol;
    }

    /// <summary>An array of probabilities, each at one half.</summary>
    private static ushort[] Probs(int count)
    {
        var probs = new ushort[count];
        Array.Fill(probs, (ushort)(RangeDecoder.BitModelTotal / 2));
        return probs;
    }

    /// <summary>The lengths of matches (one decoder for simple matches, one for rep matches).</summary>
    private sealed class LenDecoder
    {
        private readonly ushort[] _choice = Probs(2);
        private readonly ushort[] _low = Probs((1 << NumPosBitsMax) << 3);
        private readonly ushort[] _mid = Probs((1 << NumPosBitsMax) << 3);
        private readonly ushort[] _high = Probs(1 << 8);

        public int Decode(ref RangeDecoder rc, int posState)
        {
            if (rc.DecodeBit(ref _choice[0]) == 0)
            {
                return BitTreeDecode(ref rc, _low.AsSpan(posState << 3, 1 << 3), 3);
            }

            return rc.DecodeBit(ref _choice[1]) == 0
                ? 8 + BitTreeDecode(ref rc, _mid.AsSpan(posState << 3, 1 << 3), 3)
                : 16 + BitTreeDecode(ref rc, _high, 8);
        }
    }

    /// <summary>The range decoder: one big-endian number read a byte at a time, its first byte zero.</summary>
    private ref struct RangeDecoder
    {
        public const int BitModelTotal = 1 << 11;
        private const uint TopValue = 1u << 24;
        private const int NumMoveBits = 5;

        private readonly ReadOnlySpan<byte> _source;
        private int _position;
        private uint _range;
        private uint _code;

        public RangeDecoder(ReadOnlySpan<byte> source)
        {
            if (source.Length < 5 || source[0] != 0)
            {
                throw new InvalidDataException("An LZMA stream doesn't start as one.");
            }

            _source = source;
            _range = uint.MaxValue;
            for (_position = 1; _position < 5; _position++)
            {
                _code = (_code << 8) | source[_position];
            }
        }

        public int DecodeBit(ref ushort prob)
        {
            uint v = prob;
            var bound = (_range >> 11) * v;
            int symbol;
            if (_code < bound)
            {
                v += (BitModelTotal - v) >> NumMoveBits;
                _range = bound;
                symbol = 0;
            }
            else
            {
                v -= v >> NumMoveBits;
                _code -= bound;
                _range -= bound;
                symbol = 1;
            }

            prob = (ushort)v;
            Normalize();
            return symbol;
        }

        public uint DecodeDirectBits(int numBits)
        {
            var res = 0u;
            do
            {
                _range >>= 1;
                _code -= _range;
                var t = 0u - (_code >> 31);
                _code += _range & t;
                Normalize();
                res = (res << 1) + t + 1;
            }
            while (--numBits > 0);
            return res;
        }

        private void Normalize()
        {
            if (_range >= TopValue)
            {
                return;
            }

            // Past the end, a corrupt stream reads zeros: the hunk's CRC then rejects what it decodes to.
            _range <<= 8;
            _code = (_code << 8) | (_position < _source.Length ? _source[_position] : 0u);
            _position++;
        }
    }
}

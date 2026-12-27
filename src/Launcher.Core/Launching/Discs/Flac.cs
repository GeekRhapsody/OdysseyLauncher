using System.Buffers.Binary;

namespace Launcher.Core.Launching.Discs;

/// <summary>
/// FLAC frames (RFC 9639) as a CHD's <c>flac</c> and <c>cdfl</c> hunks hold them: 16-bit stereo, with no stream header
/// before them. chdman picks FLAC for any hunk it makes smallest, a program's as well as music's. Each frame's CRC-16 is
/// checked; anything else wrong is an <see cref="InvalidDataException"/>.
/// </summary>
internal static class Flac
{
    private const int Channels = 2;
    private const int SampleBits = 16;
    private const int MaxBlock = 65536;
    private const int MaxOrder = 32;

    private static readonly int[][] FixedCoefficients = [[], [1], [2, -1], [3, -3, 1], [4, -6, 4, -1]];

    /// <summary>
    /// Decodes frames from <paramref name="source"/> until <paramref name="into"/> is full, its samples interleaved, each
    /// in the byte order asked for. Returns how many bytes of the source they took.
    /// </summary>
    /// <exception cref="InvalidDataException">The frames are corrupt, or end first.</exception>
    public static int Decode(ReadOnlySpan<byte> source, Span<byte> into, bool bigEndian)
    {
        const int Pair = Channels * SampleBits / 8;
        var left = new long[MaxBlock];
        var right = new long[MaxBlock];
        var at = 0;
        while (!into.IsEmpty)
        {
            var bits = new Bits(source[at..]);
            var count = Frame(ref bits, left, right);
            var pairs = Math.Min(count, into.Length / Pair);
            if (pairs == 0)
            {
                throw Corrupt();
            }

            for (var i = 0; i < pairs; i++)
            {
                Put(into[(i * Pair)..], (short)left[i], bigEndian);
                Put(into[((i * Pair) + 2)..], (short)right[i], bigEndian);
            }

            into = into[(pairs * Pair)..];
            at += bits.BytesRead;
        }

        return at;
    }

    private static void Put(Span<byte> into, short sample, bool bigEndian)
    {
        if (bigEndian)
        {
            BinaryPrimitives.WriteInt16BigEndian(into, sample);
        }
        else
        {
            BinaryPrimitives.WriteInt16LittleEndian(into, sample);
        }
    }

    /// <summary>One frame: its header, a subframe a channel, and its CRC. Returns its samples in each channel.</summary>
    private static int Frame(ref Bits bits, long[] left, long[] right)
    {
        // The sync code, then a reserved bit; the next says how frames are numbered, which doesn't matter here.
        if (bits.Read(15) != 0x7FFC)
        {
            throw Corrupt();
        }

        bits.Read(1);
        var blockCode = (int)bits.Read(4);
        var rateCode = (int)bits.Read(4);
        var assignment = (int)bits.Read(4);
        var sizeCode = (int)bits.Read(3);

        // Two channels, on their own or as one and its difference; 16 bits, said here or by the header CHD leaves out.
        if (assignment is not (1 or 8 or 9 or 10) || sizeCode is not (0 or 4) || bits.Read(1) != 0)
        {
            throw Corrupt();
        }

        SkipNumber(ref bits);
        var count = blockCode switch
        {
            1 => 192,
            >= 2 and <= 5 => 576 << (blockCode - 2),
            6 => (int)bits.Read(8) + 1,
            7 => (int)bits.Read(16) + 1,
            >= 8 => 256 << (blockCode - 8),
            _ => throw Corrupt(),
        };
        bits.Read(rateCode switch { 12 => 8, 13 or 14 => 16, 15 => throw Corrupt(), _ => 0 });

        // The header's CRC-8: the frame's CRC-16 covers it too.
        bits.Read(8);

        // A difference takes a bit more than a sample.
        Subframe(ref bits, left.AsSpan(0, count), SampleBits + (assignment == 9 ? 1 : 0));
        Subframe(ref bits, right.AsSpan(0, count), SampleBits + (assignment is 8 or 10 ? 1 : 0));
        Rejoin(assignment, left.AsSpan(0, count), right.AsSpan(0, count));
        bits.Align();
        var crc = bits.Crc16();
        if (bits.Read(16) != crc)
        {
            throw Corrupt();
        }

        return count;
    }

    /// <summary>The frame's or sample's number, coded as UTF-8 codes a character: its first byte's leading ones count its bytes.</summary>
    private static void SkipNumber(ref Bits bits)
    {
        var first = (byte)bits.Read(8);
        var length = System.Numerics.BitOperations.LeadingZeroCount((uint)(byte)~first) - 24;
        for (var i = 1; i < length; i++)
        {
            bits.Read(8);
        }
    }

    /// <summary>Two channels again, from one and their difference (8 and 9), or their average and difference (10).</summary>
    private static void Rejoin(int assignment, Span<long> left, Span<long> right)
    {
        for (var i = 0; i < left.Length && assignment != 1; i++)
        {
            switch (assignment)
            {
                case 8:
                    right[i] = left[i] - right[i];
                    break;
                case 9:
                    left[i] += right[i];
                    break;
                default:
                    var middle = (left[i] << 1) | (right[i] & 1);
                    (left[i], right[i]) = ((middle + right[i]) >> 1, (middle - right[i]) >> 1);
                    break;
            }
        }
    }

    private static void Subframe(ref Bits bits, Span<long> samples, int size)
    {
        if (bits.Read(1) != 0)
        {
            throw Corrupt();
        }

        var type = (int)bits.Read(6);
        var wasted = bits.Read(1) == 0 ? 0 : bits.Unary() + 1;
        size -= wasted;
        if (size <= 0)
        {
            throw Corrupt();
        }

        switch (type)
        {
            case 0:
                samples.Fill(bits.Signed(size));
                break;
            case 1:
                for (var i = 0; i < samples.Length; i++)
                {
                    samples[i] = bits.Signed(size);
                }

                break;
            case >= 8 and <= 12:
                Predicted(ref bits, samples, size, type - 8, isFixed: true);
                break;
            case >= 32:
                Predicted(ref bits, samples, size, type - 31, isFixed: false);
                break;
            default:
                throw Corrupt();
        }

        for (var i = 0; i < samples.Length && wasted > 0; i++)
        {
            samples[i] <<= wasted;
        }
    }

    /// <summary>Samples told by the ones before them and what that gets wrong: the first few as they are, the coefficients, then the differences.</summary>
    private static void Predicted(ref Bits bits, Span<long> samples, int size, int order, bool isFixed)
    {
        if (order > samples.Length)
        {
            throw Corrupt();
        }

        for (var i = 0; i < order; i++)
        {
            samples[i] = bits.Signed(size);
        }

        Span<int> coefficients = stackalloc int[MaxOrder];
        var shift = 0;
        if (isFixed)
        {
            FixedCoefficients[order].CopyTo(coefficients);
        }
        else
        {
            var precision = (int)bits.Read(4) + 1;
            shift = (int)bits.Signed(5);
            if (precision == 16 || shift < 0)
            {
                throw Corrupt();
            }

            for (var i = 0; i < order; i++)
            {
                coefficients[i] = (int)bits.Signed(precision);
            }
        }

        Residual(ref bits, samples, order);
        for (var i = order; i < samples.Length; i++)
        {
            long sum = 0;
            for (var j = 0; j < order; j++)
            {
                sum += coefficients[j] * samples[i - 1 - j];
            }

            samples[i] += sum >> shift;
        }
    }

    /// <summary>The differences, Rice-coded in partitions each with its own parameter, or stored as they are.</summary>
    private static void Residual(ref Bits bits, Span<long> samples, int order)
    {
        var method = (int)bits.Read(2);
        if (method > 1)
        {
            throw Corrupt();
        }

        var parameterBits = method == 0 ? 4 : 5;
        var partitions = 1 << (int)bits.Read(4);
        var length = samples.Length / partitions;
        if (length * partitions != samples.Length || length < order)
        {
            throw Corrupt();
        }

        var at = order;
        for (var partition = 1; partition <= partitions; partition++)
        {
            var parameter = (int)bits.Read(parameterBits);
            var stored = parameter == (1 << parameterBits) - 1 ? (int)bits.Read(5) : -1;
            for (; at < partition * length; at++)
            {
                if (stored >= 0)
                {
                    samples[at] = bits.Signed(stored);
                    continue;
                }

                var folded = ((long)bits.Unary() << parameter) | bits.Read(parameter);
                samples[at] = (folded >> 1) ^ -(folded & 1);
            }
        }
    }

    private static InvalidDataException Corrupt() => new("A CHD FLAC hunk is corrupt.");

    /// <summary>Bits from the most significant on.</summary>
    private ref struct Bits(ReadOnlySpan<byte> source)
    {
        private readonly ReadOnlySpan<byte> _source = source;
        private long _at;

        public readonly int BytesRead => (int)((_at + 7) / 8);

        public uint Read(int count)
        {
            if (_at + count > _source.Length * 8L)
            {
                throw Corrupt();
            }

            uint value = 0;
            while (count > 0)
            {
                var within = (int)(_at & 7);
                var take = Math.Min(8 - within, count);
                value = (value << take) | (uint)((_source[(int)(_at >> 3)] >> (8 - within - take)) & ((1 << take) - 1));
                _at += take;
                count -= take;
            }

            return value;
        }

        public long Signed(int count) => count == 0 ? 0 : (long)((ulong)Read(count) << (64 - count)) >> (64 - count);

        /// <summary>The zeros before the next one, which is read too.</summary>
        public int Unary()
        {
            var zeros = 0;
            while (Read(1) == 0)
            {
                zeros++;
            }

            return zeros;
        }

        public void Align() => _at = (_at + 7) / 8 * 8;

        /// <summary>The CRC-16 of every byte read: polynomial 0x8005, from 0.</summary>
        public readonly uint Crc16()
        {
            var crc = 0u;
            foreach (var b in _source[..BytesRead])
            {
                crc ^= (uint)b << 8;
                for (var bit = 0; bit < 8; bit++)
                {
                    crc = ((crc & 0x8000) != 0 ? (crc << 1) ^ 0x8005 : crc << 1) & 0xFFFF;
                }
            }

            return crc;
        }
    }
}

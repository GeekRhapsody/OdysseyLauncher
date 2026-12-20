namespace Launcher.Core.Launching.Discs;

/// <summary>
/// LZ4's block format (lz4's doc/lz4_Block_format.md), with no frame around it: a ZSO's and a version 2 CSO's blocks.
/// Each sequence is a token (the literals' length in its high four bits, the match's less four in its low), its
/// literals, then, but for the last sequence, the match's distance back (16 bits, little-endian), a length of 15 going on
/// in bytes that add up while they're 255. Decoding stops once the destination is full, as PCSX2's does
/// (<c>LZ4_decompress_safe_partial</c>): a CSO's index shift pads a block with bytes that aren't a sequence.
/// </summary>
internal static class Lz4Block
{
    private const int MinMatch = 4;

    /// <summary>Decodes <paramref name="source"/> into <paramref name="destination"/>; the bytes written.</summary>
    /// <exception cref="InvalidDataException">The block is corrupt or larger than <paramref name="destination"/>.</exception>
    public static int Decode(ReadOnlySpan<byte> source, Span<byte> destination)
    {
        var input = 0;
        var output = 0;
        while (input < source.Length)
        {
            var token = source[input++];
            var literals = Length(source, ref input, token >> 4);
            if (literals > source.Length - input || literals > destination.Length - output)
            {
                throw new InvalidDataException("An LZ4 block's literals run past its end.");
            }

            source.Slice(input, literals).CopyTo(destination[output..]);
            input += literals;
            output += literals;
            if (input == source.Length || output == destination.Length)
            {
                return output;
            }

            if (input + 2 > source.Length)
            {
                throw new InvalidDataException("An LZ4 block ends inside a match.");
            }

            var distance = source[input] | (source[input + 1] << 8);
            input += 2;
            var match = Length(source, ref input, token & 0xF) + MinMatch;
            if (distance == 0 || distance > output || match > destination.Length - output)
            {
                throw new InvalidDataException("An LZ4 block's match is outside its output.");
            }

            // A match may overlap what it writes (a run), so it's copied a byte at a time.
            for (var end = output + match; output < end; output++)
            {
                destination[output] = destination[output - distance];
            }

            if (output == destination.Length)
            {
                return output;
            }
        }

        return output;
    }

    /// <summary>A length from its token's four bits, and the bytes after it when those are 15.</summary>
    private static int Length(ReadOnlySpan<byte> source, ref int input, int nibble)
    {
        var length = nibble;
        if (nibble != 15)
        {
            return length;
        }

        byte more;
        do
        {
            if (input >= source.Length)
            {
                throw new InvalidDataException("An LZ4 block ends inside a length.");
            }

            more = source[input++];
            length += more;
        }
        while (more == 255 && length < int.MaxValue / 2);
        return length;
    }
}

using System.Buffers.Binary;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching;

// A 3DS game's title id (R8; A5 RomM, "Save sync", azahar): 16 hex digits, 00040000 and its low half, which name its
// save folder on Azahar's SD card (title/<high>/<low>/data) and its extdata (the low half shifted right 8 bits). Read
// from the ROM's header, as RomM's sigil reads it (docs/romm-api.md, "3DS"): an NCCH's program id, or an NCSD's
// partition 0's; Azahar's compressed .zcci, .zcxi and .z3dsx hold one of those in seekable zstd. No keys are needed:
// the headers are plain, and Azahar runs only decrypted ROMs anyway.
public static partial class TitleId
{
    /// <summary>The headers' size, and where an NCSD's or NCCH's magic and an NCCH's program id are in one.</summary>
    private const int N3dsHeader = 0x200;

    private const int N3dsMagic = 0x100;

    private const int NcchProgramId = 0x118;

    /// <summary>Where an NCSD's partition table is: partition 0's offset first, in units of 0x200 bytes.</summary>
    private const int NcsdPartitions = 0x120;

    /// <summary>The most of a compressed ROM decompressed to find its header (sigil's limit): partition 0 is normally at 0x4000.</summary>
    private const int Z3dsReadLimit = 4 * 1024 * 1024;

    /// <summary>
    /// The title id of the 3DS ROM at <paramref name="path"/> (an NCSD, <c>.3ds</c> or <c>.cci</c>; an NCCH, <c>.cxi</c>
    /// or <c>.app</c>; either compressed by Azahar, <c>.zcci</c> or <c>.zcxi</c>), upper case; null when it can't be read,
    /// isn't one, or isn't a game's (homebrew's ids don't start with <c>0004</c>). Does file I/O.
    /// </summary>
    public static string? ReadN3ds(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        if (!File.Exists(path))
        {
            return null;
        }

        try
        {
            using var file = File.OpenRead(path);
            Span<byte> magic = stackalloc byte[4];
            if (file.ReadAtLeast(magic, 4, throwOnEndOfStream: false) < 4)
            {
                return null;
            }

            if (!magic.SequenceEqual("Z3DS"u8))
            {
                return N3dsHeaders((at, header) => ReadAt(file, at, header));
            }

            if (!Z3dsStart(file))
            {
                return null;
            }

            using var zstd = new ZstdSharp.DecompressionStream(file, leaveOpen: true);
            var reader = new ForwardReader(zstd, Z3dsReadLimit);
            return N3dsHeaders(reader.Read);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or ZstdSharp.ZstdException)
        {
            return null;
        }
    }

    /// <summary>
    /// A 3DS game's title id as RomM has it: its <c>title_id</c> when that's one (16 hex digits, <c>0004…</c>), else its
    /// <c>save_target</c> (<c>00040000/0008b600</c>) made one; upper case, or null.
    /// </summary>
    public static string? N3dsTitle(string? rommTitleId, string? rommSaveTarget)
    {
        if (rommTitleId is not null && N3dsShape().IsMatch(rommTitleId))
        {
            return rommTitleId.ToUpperInvariant();
        }

        return rommSaveTarget is not null && N3dsTargetShape().IsMatch(rommSaveTarget) ? rommSaveTarget.Replace("/", string.Empty, StringComparison.Ordinal).ToUpperInvariant() : null;
    }

    /// <summary>A 3DS title id's save target as RomM writes it, its halves in lower case: <c>000400000008B600</c> is <c>00040000/0008b600</c>.</summary>
    public static string N3dsSaveTarget(string titleId)
    {
        ArgumentNullException.ThrowIfNull(titleId);
        return $"{titleId[..8]}/{titleId[8..]}".ToLowerInvariant();
    }

    /// <summary>Whether <paramref name="value"/> is a 3DS game's title id (16 hex digits, <c>0004…</c>).</summary>
    public static bool IsN3dsTitle(string value) => N3dsShape().IsMatch(value);

    /// <summary>
    /// The title id in the headers <paramref name="read"/> gives (0x200 bytes at an offset; false past the end): an
    /// NCCH's program id, or an NCSD's partition 0's NCCH's.
    /// </summary>
    private static string? N3dsHeaders(Func<long, byte[], bool> read)
    {
        var header = new byte[N3dsHeader];
        if (!read(0, header))
        {
            return null;
        }

        var magic = header.AsSpan(N3dsMagic, 4);
        if (magic.SequenceEqual("NCCH"u8))
        {
            return ProgramId(header);
        }

        if (!magic.SequenceEqual("NCSD"u8))
        {
            return null;
        }

        var partition = (long)BinaryPrimitives.ReadUInt32LittleEndian(header.AsSpan(NcsdPartitions)) * N3dsHeader;
        return partition > 0 && read(partition, header) && header.AsSpan(N3dsMagic, 4).SequenceEqual("NCCH"u8) ? ProgramId(header) : null;
    }

    /// <summary>An NCCH header's program id, when it's a game's.</summary>
    private static string? ProgramId(byte[] ncch)
    {
        var id = BinaryPrimitives.ReadUInt64LittleEndian(ncch.AsSpan(NcchProgramId)).ToString("X16", System.Globalization.CultureInfo.InvariantCulture);
        return IsN3dsTitle(id) ? id : null;
    }

    /// <summary>
    /// Puts <paramref name="file"/> where a compressed ROM's zstd starts: Azahar's header (Z3DS, the format inside, its
    /// version, then its own size and its metadata's, at 0x0A and 0x0C) is followed by the metadata, then the ROM as
    /// seekable zstd, whose frames are plain zstd. False for a header that doesn't fit.
    /// </summary>
    private static bool Z3dsStart(FileStream file)
    {
        Span<byte> header = stackalloc byte[0x20];
        file.Position = 0;
        if (file.ReadAtLeast(header, header.Length, throwOnEndOfStream: false) < header.Length)
        {
            return false;
        }

        var start = (long)BinaryPrimitives.ReadUInt16LittleEndian(header[0x0A..]) + BinaryPrimitives.ReadUInt32LittleEndian(header[0x0C..]);
        if (start < header.Length || start >= file.Length)
        {
            return false;
        }

        file.Position = start;
        return true;
    }

    /// <summary>Reads a stream that only goes forward (decompressed zstd) at rising offsets, up to a limit, skipping what's between.</summary>
    private sealed class ForwardReader(Stream stream, long limit)
    {
        private long _at;

        public bool Read(long at, byte[] into)
        {
            if (at < _at || at + into.Length > limit)
            {
                return false;
            }

            var skip = new byte[Math.Min(at - _at, 64 * 1024)];
            while (_at < at)
            {
                var read = stream.Read(skip, 0, (int)Math.Min(skip.Length, at - _at));
                if (read == 0)
                {
                    return false;
                }

                _at += read;
            }

            var got = stream.ReadAtLeast(into, into.Length, throwOnEndOfStream: false);
            _at += got;
            return got == into.Length;
        }
    }

    [GeneratedRegex("^0004[0-9a-fA-F]{12}$", RegexOptions.CultureInvariant)]
    private static partial Regex N3dsShape();

    [GeneratedRegex("^0004[0-9a-fA-F]{4}/[0-9a-fA-F]{8}$", RegexOptions.CultureInvariant)]
    private static partial Regex N3dsTargetShape();
}

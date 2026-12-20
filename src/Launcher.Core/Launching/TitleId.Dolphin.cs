using System.Buffers.Binary;
using System.Text;
using System.Text.RegularExpressions;
using Launcher.Core.Launching.Discs;

namespace Launcher.Core.Launching;

// A GameCube or Wii game's save target on Dolphin (R7; A5 RomM, "Save sync", dolphin): where its saves are, in RomM's
// own form (its save_target): a GameCube game's 4-character game code (GILE), which its .gci files carry; a Wii game's
// title, "<category>/<game code in hex>" (00010000/534d3250), whose data/ folder in the NAND is its save. Read from the
// disc (its first six bytes are the game id; a Wii disc's game partition's ticket names its title), or taken from RomM.
public static partial class TitleId
{
    /// <summary>
    /// RomM's <c>title_id</c> of a <c>.ciso</c> it read as a raw disc: <c>CISO</c>, the file's magic, in hex (sigil at
    /// RomM 5.5.2: docs/romm-api.md, "GameCube and Wii"). It's no game's, so it's taken as none, and the disc's is sent over it.
    /// </summary>
    public const string RommCisoBug = "4349534F";

    /// <summary>A Wii disc's magic word, at 0x18; a GameCube disc's is at 0x1C.</summary>
    private const uint WiiMagic = 0x5D1C9EA3;

    private const uint GameCubeMagic = 0xC2339F3D;

    /// <summary>Where a Wii disc's partition table is, and where a ticket keeps its title id.</summary>
    private const long WiiPartitions = 0x40000;

    private const long TicketTitleId = 0x1DC;

    /// <summary>
    /// The save target of the GameCube or Wii disc at <paramref name="path"/> (<see cref="NintendoDisc.Open"/>'s formats):
    /// a GameCube disc's game code; a Wii disc's title from its game partition's ticket, else its game code alone (a
    /// WIA's or RVZ's partitions aren't read). Null when it can't be read or isn't a GameCube or Wii disc. Does file I/O.
    /// </summary>
    public static string? ReadDolphin(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        if (!File.Exists(path))
        {
            return null;
        }

        try
        {
            using var disc = NintendoDisc.Open(path);
            Span<byte> header = stackalloc byte[0x20];
            if (disc is null || !disc.Read(0, header) || GameCode(header[..4]) is not { } code)
            {
                return null;
            }

            var wii = BinaryPrimitives.ReadUInt32BigEndian(header[0x18..]) == WiiMagic;
            if (!wii && BinaryPrimitives.ReadUInt32BigEndian(header[0x1C..]) != GameCubeMagic)
            {
                return null;
            }

            return wii ? WiiTitle(disc) ?? code : code;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            return null;
        }
    }

    /// <summary>
    /// The save target RomM has for a ROM: its <c>save_target</c> when that's one (a code, or a Wii title), else its
    /// <c>title_id</c> made one (a WAD's 16 hex digits a title; a disc's 8 its code); null when neither is, the
    /// <see cref="RommCisoBug"/> included.
    /// </summary>
    public static string? DolphinTarget(string? rommTitleId, string? rommSaveTarget)
    {
        if (rommSaveTarget is not null && (WiiTitleShape().IsMatch(rommSaveTarget) || GameCodeShape().IsMatch(rommSaveTarget)))
        {
            return WiiTitleShape().IsMatch(rommSaveTarget) ? rommSaveTarget.ToLowerInvariant() : rommSaveTarget;
        }

        if (rommTitleId is null || rommTitleId.Equals(RommCisoBug, StringComparison.OrdinalIgnoreCase) || !HexShape().IsMatch(rommTitleId))
        {
            return null;
        }

        return rommTitleId.Length == 16
            ? $"{rommTitleId[..8]}/{rommTitleId[8..]}".ToLowerInvariant()
            : rommTitleId.Length == 8 ? GameCode(Convert.FromHexString(rommTitleId)) : null;
    }

    /// <summary>The game code of a save target: a GameCube game's itself, a Wii title's low half read as ASCII; null for one that isn't printable.</summary>
    public static string? DolphinCode(string target)
    {
        ArgumentNullException.ThrowIfNull(target);
        return WiiTitleShape().IsMatch(target) ? GameCode(Convert.FromHexString(target[9..])) : GameCodeShape().IsMatch(target) ? target : null;
    }

    /// <summary>A save target's Wii category (<c>00010000</c> for a disc, <c>00010001</c> a channel's, <c>00010004</c> a disc's with a channel), or null for a game code alone.</summary>
    public static string? DolphinCategory(string target)
    {
        ArgumentNullException.ThrowIfNull(target);
        return WiiTitleShape().IsMatch(target) ? target[..8].ToLowerInvariant() : null;
    }

    /// <summary>The game code in hex, as a Wii title folder is named (<c>SM2P</c> is <c>534d3250</c>).</summary>
    public static string DolphinCodeHex(string code) => Convert.ToHexStringLower(Encoding.ASCII.GetBytes(code));

    /// <summary>A Wii disc's game partition's title (its ticket's title id), from the partition table's four groups; null without one.</summary>
    private static string? WiiTitle(NintendoDisc disc)
    {
        Span<byte> groups = stackalloc byte[32];
        Span<byte> entry = stackalloc byte[8];
        if (!disc.Read(WiiPartitions, groups))
        {
            return null;
        }

        for (var group = 0; group < 4; group++)
        {
            var count = BinaryPrimitives.ReadUInt32BigEndian(groups[(group * 8)..]);
            var table = (long)BinaryPrimitives.ReadUInt32BigEndian(groups[((group * 8) + 4)..]) << 2;
            for (var i = 0; i < Math.Min(count, 16u); i++)
            {
                // A partition of type 0 is the game's.
                if (disc.Read(table + (i * 8), entry) && BinaryPrimitives.ReadUInt32BigEndian(entry[4..]) == 0
                    && TicketTitle(disc, (long)BinaryPrimitives.ReadUInt32BigEndian(entry) << 2) is { } title)
                {
                    return title;
                }
            }
        }

        return null;
    }

    private static string? TicketTitle(NintendoDisc disc, long partition)
    {
        Span<byte> id = stackalloc byte[8];
        return disc.Read(partition + TicketTitleId, id) && GameCode(id[4..]) is not null
            ? $"{Convert.ToHexStringLower(id[..4])}/{Convert.ToHexStringLower(id[4..])}"
            : null;
    }

    /// <summary>Four upper-case letters or digits, as a game code is; null otherwise.</summary>
    private static string? GameCode(ReadOnlySpan<byte> bytes)
    {
        foreach (var b in bytes)
        {
            if (!char.IsAsciiLetterUpper((char)b) && !char.IsAsciiDigit((char)b))
            {
                return null;
            }
        }

        return bytes.Length == 4 ? Encoding.ASCII.GetString(bytes) : null;
    }

    [GeneratedRegex("^[0-9a-fA-F]{8}/[0-9a-fA-F]{8}$", RegexOptions.CultureInvariant)]
    private static partial Regex WiiTitleShape();

    [GeneratedRegex("^[A-Z0-9]{4}$", RegexOptions.CultureInvariant)]
    private static partial Regex GameCodeShape();

    [GeneratedRegex("^([0-9a-fA-F]{8}|[0-9a-fA-F]{16})$", RegexOptions.CultureInvariant)]
    private static partial Regex HexShape();
}

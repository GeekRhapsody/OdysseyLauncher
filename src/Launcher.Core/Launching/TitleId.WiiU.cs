using System.Buffers.Binary;
using System.Text;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching;

// A Wii U game's save target (R11; A5 RomM, "Save sync", cemu): its title id's halves in lower case, 00050000/101f2800,
// which name its save folder in Cemu's storage, as RomM's sigil writes it. Read from a .wua, Cemu's own archive of a
// game: a ZArchive, whose top folders are named <title id>_v<version>, in a list that isn't compressed. A .wud or .wux
// is a disc's image, encrypted, and says nothing without its key.
public static partial class TitleId
{
    /// <summary>A ZArchive's footer (zarchive's zarchivecommon.h): the last bytes of the file, its numbers big-endian.</summary>
    private const int ZArchiveFooter = 0x90;

    private const uint ZArchiveMagic = 0x169F52D6;

    private const uint ZArchiveVersion = 0x61BF3A01;

    /// <summary>An entry of its file tree: its name's offset (the high bit set for a file), its first child, how many it has.</summary>
    private const int ZArchiveEntry = 16;

    /// <summary>The most top folders looked at: a game, its update and its add-ons.</summary>
    private const int MaxTopFolders = 256;

    /// <summary>
    /// The save target of the Wii U game at <paramref name="path"/>: from a title id in brackets in its name
    /// (<c>[0005000010143500]</c>), else a <c>.wua</c>'s list. Null when neither says, or the file can't be read or is
    /// corrupt. Does file I/O.
    /// </summary>
    public static string? ReadWiiU(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        if (WiiUTag().Match(Path.GetFileName(path)) is { Success: true } tag)
        {
            return WiiUFolded(tag.Groups[1].Value);
        }

        if (!path.EndsWith(".wua", StringComparison.OrdinalIgnoreCase) || !File.Exists(path))
        {
            return null;
        }

        try
        {
            using var file = File.OpenRead(path);
            var titles = TopFolders(file).Where(n => WiiUFolder().IsMatch(n)).Select(n => n[..16].ToLowerInvariant()).Order(StringComparer.Ordinal).ToList();

            // The game before a demo; an update and its add-ons are the game's.
            return titles.Find(t => t.StartsWith("00050000", StringComparison.Ordinal)) is { } game ? WiiUFolded(game)
                : titles.Find(t => t.StartsWith("00050002", StringComparison.Ordinal)) is { } demo ? WiiUFolded(demo)
                : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    /// <summary>
    /// A Wii U game's save target as RomM has it: its <c>save_target</c>, else its <c>title_id</c>, all 16 digits or the
    /// game's last 8 (sigil's); null when neither is one.
    /// </summary>
    public static string? WiiUTarget(string? rommTitleId, string? rommSaveTarget) =>
        rommSaveTarget is not null && WiiUTargetShape().IsMatch(rommSaveTarget) ? rommSaveTarget.ToLowerInvariant()
        : rommTitleId is null ? null
        : WiiUTitleShape().IsMatch(rommTitleId) ? WiiUFolded(rommTitleId)
        : rommTitleId.Length == 8 && IsHex(rommTitleId) ? "00050000/" + rommTitleId.ToLowerInvariant()
        : null;

    /// <summary>The save target of a title id: an update's (<c>0005000E</c>) and its add-ons' (<c>0005000C</c>) are the game's.</summary>
    private static string WiiUFolded(string title)
    {
        var id = title.ToLowerInvariant();
        return (id.StartsWith("00050002", StringComparison.Ordinal) ? "00050002/" : "00050000/") + id[8..];
    }

    /// <summary>The names of a ZArchive's top folders; none when it isn't one, or its numbers don't fit the file.</summary>
    private static List<string> TopFolders(FileStream file)
    {
        var names = new List<string>();
        var footer = new byte[ZArchiveFooter];
        if (!ReadAt(file, file.Length - ZArchiveFooter, footer) || BinaryPrimitives.ReadUInt32BigEndian(footer.AsSpan(0x8C)) != ZArchiveMagic
            || BinaryPrimitives.ReadUInt32BigEndian(footer.AsSpan(0x88)) != ZArchiveVersion)
        {
            return names;
        }

        var (nameTable, tree) = (BinaryPrimitives.ReadInt64BigEndian(footer.AsSpan(0x20)), BinaryPrimitives.ReadInt64BigEndian(footer.AsSpan(0x30)));
        var entry = new byte[ZArchiveEntry];
        if (nameTable < 0 || nameTable > file.Length || tree < 0 || tree > file.Length || !ReadAt(file, tree, entry))
        {
            return names;
        }

        // The first entry is the root folder.
        long first = BinaryPrimitives.ReadUInt32BigEndian(entry.AsSpan(4));
        var count = Math.Min(BinaryPrimitives.ReadUInt32BigEndian(entry.AsSpan(8)), MaxTopFolders);
        for (var i = 0L; i < count && ReadAt(file, tree + ((first + i) * ZArchiveEntry), entry); i++)
        {
            var name = BinaryPrimitives.ReadUInt32BigEndian(entry);
            if ((name & 0x80000000) == 0 && ZArchiveName(file, nameTable + name) is { } folder)
            {
                names.Add(folder);
            }
        }

        return names;
    }

    /// <summary>A name in a ZArchive's table: its length, then its letters; null for one over 127 bytes, which no title's folder is.</summary>
    private static string? ZArchiveName(FileStream file, long offset)
    {
        var length = new byte[1];
        if (!ReadAt(file, offset, length) || length[0] > 0x7F)
        {
            return null;
        }

        var name = new byte[length[0]];
        return ReadAt(file, offset + 1, name) ? Encoding.UTF8.GetString(name) : null;
    }

    [GeneratedRegex(@"\[(0005000[02CEce][0-9A-Fa-f]{8})\]", RegexOptions.CultureInvariant)]
    private static partial Regex WiiUTag();

    [GeneratedRegex("^0005000[02][0-9A-Fa-f]{8}(_|$)", RegexOptions.CultureInvariant)]
    private static partial Regex WiiUFolder();

    [GeneratedRegex("^0005000[02CEce][0-9A-Fa-f]{8}$", RegexOptions.CultureInvariant)]
    private static partial Regex WiiUTitleShape();

    [GeneratedRegex("^0005000[02]/[0-9A-Fa-f]{8}$", RegexOptions.CultureInvariant)]
    private static partial Regex WiiUTargetShape();
}

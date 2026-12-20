using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// What a 3DS game's save needs to be found in a profile's folder (R8): its title id (<see cref="TitleId.ReadN3ds"/>,
/// 16 hex digits, upper case), when it's known, and whether RetroArch's Azahar core runs it (its SD card is in
/// <c>Azahar/sdmc</c>, standalone Azahar's in <c>sdmc</c>).
/// </summary>
public sealed record N3dsGame(string? TitleId, bool Core);

// Azahar (A5 RomM, "Save sync", azahar), standalone and RetroArch's core alike, in the shape RomM's sigil converts
// (docs/romm-api.md, "3DS"): a game's title save, title/<high>/<low>/data on the emulated SD card, and its extdata,
// extdata/00000000/<low shifted right 8 bits> there, as one zip of "<high>/<low>/data/..." and "<high>/<low>/extdata/...",
// the hex in lower case (RomM converts nothing else). The launch gives standalone Azahar the profile's sdmc/
// (ProfileSaves.Storages); the core keeps its user folder in RetroArch's save folder plus Azahar/ (its core_settings.cpp,
// with citra_use_libretro_save_path at its default).
public static partial class SyncedSaves
{
    /// <summary>Azahar's own ID0 and ID1, the folders between <c>Nintendo 3DS</c> and a title: a real console's aren't zeros.</summary>
    private static readonly string Zeros = new('0', 32);

    /// <summary>The game's save, whether it's here or not; none without a title id.</summary>
    private static List<SyncedSave> Azahar(string folder, N3dsGame? game)
    {
        if (game?.TitleId is not { } title)
        {
            return [];
        }

        var (high, low) = (title[..8].ToLowerInvariant(), title[8..].ToLowerInvariant());
        var root = AzaharRoot(folder, game.Core, high, low);
        var extdata = $"{root}/extdata/00000000";
        return
        [
            new SyncedSave(Autosave, title + ".zip", [], Zipped: true)
            {
                Parts =
                [
                    new SavePart($"{high}/{low}/data", $"{root}/title/{high}/{low}/data"),
                    new SavePart($"{high}/{low}/extdata", $"{extdata}/{ExtdataFolder(Path.Combine(folder, extdata), low)}"),
                ],
            },
        ];
    }

    /// <summary>
    /// Where the SD card's <c>Nintendo 3DS/&lt;ID0&gt;/&lt;ID1&gt;</c> is, relative to the system folder: the IDs that
    /// have the title's folder, else the only ones there, else Azahar's zeros.
    /// </summary>
    private static string AzaharRoot(string folder, bool core, string high, string low)
    {
        var card = (core ? "Azahar/" : string.Empty) + "sdmc/Nintendo 3DS";
        var pairs = Directory.Exists(Path.Combine(folder, card))
            ? Directory.EnumerateDirectories(Path.Combine(folder, card))
                .SelectMany(id0 => Directory.EnumerateDirectories(id0).Select(id1 => $"{Path.GetFileName(id0)}/{Path.GetFileName(id1)}"))
                .ToList()
            : [];
        var pair = pairs.Find(p => Directory.Exists(Path.Combine(folder, card, p, "title", high, low)))
            ?? (pairs.Count == 1 ? pairs[0] : $"{Zeros}/{Zeros}");
        return $"{card}/{pair}";
    }

    /// <summary>
    /// The game's own extdata folder's name, the title's low half shifted right 8 bits (sigil's rule: never another
    /// id, which may be several games'): the folder there whatever its case (RomM names it in lower case), else
    /// Azahar's upper case (its archive_extsavedata.cpp), which matters where names are case-sensitive.
    /// </summary>
    private static string ExtdataFolder(string extdata, string low)
    {
        var id = (uint.Parse(low, NumberStyles.HexNumber, CultureInfo.InvariantCulture) >> 8).ToString("X8", CultureInfo.InvariantCulture);
        return Directory.Exists(extdata)
            ? Directory.EnumerateDirectories(extdata).Select(Path.GetFileName).OfType<string>().FirstOrDefault(n => n.Equals(id, StringComparison.OrdinalIgnoreCase)) ?? id
            : id;
    }

    /// <summary>The title id of a learned path that's a title folder on Azahar's SD card (<c>[Azahar/]sdmc/Nintendo 3DS/&lt;ID0&gt;/&lt;ID1&gt;/title/&lt;high&gt;/&lt;low&gt;</c>), upper case, or null.</summary>
    public static string? AzaharTitle(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        var match = AzaharTitleFolder().Match(path);
        var title = match.Success ? (match.Groups[1].Value + match.Groups[2].Value).ToUpperInvariant() : null;
        return title is not null && Launching.TitleId.IsN3dsTitle(title) ? title : null;
    }

    /// <summary>The title folders on either SD card (standalone's, the core's) with a file written since <paramref name="since"/> in their <c>data/</c>, relative to the system folder.</summary>
    private static List<string> AzaharWritten(string folder, DateTimeOffset since)
    {
        var written = new List<string>();
        foreach (var card in (string[])["sdmc/Nintendo 3DS", "Azahar/sdmc/Nintendo 3DS"])
        {
            var root = new DirectoryInfo(Path.Combine(folder, card));
            if (!root.Exists)
            {
                continue;
            }

            written.AddRange(root.EnumerateDirectories("data", SearchOption.AllDirectories)
                .Where(data => data.EnumerateFiles("*", SearchOption.AllDirectories).Any(f => f.LastWriteTimeUtc >= since.UtcDateTime))
                .Select(data => Path.GetRelativePath(folder, data.Parent!.FullName).Replace('\\', '/'))
                .Where(path => AzaharTitle(path) is not null));
        }

        return written;
    }

    [GeneratedRegex(@"^(?:Azahar/)?sdmc/Nintendo 3DS/[^/]+/[^/]+/title/([0-9a-f]{8})/([0-9a-f]{8})$", RegexOptions.CultureInvariant)]
    private static partial Regex AzaharTitleFolder();
}

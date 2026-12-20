namespace Launcher.Core.Launching.Saves;

/// <summary>
/// What a GameCube or Wii game's save needs to be found in a profile's folder (R7): its save target
/// (<see cref="TitleId.ReadDolphin"/>: a GameCube game's code, a Wii game's title or code), whether it's a Wii game,
/// and whether RetroArch's Dolphin core runs it (its folders differ from standalone Dolphin's).
/// </summary>
public sealed record DolphinGame(string Target, bool Wii, bool Core)
{
    /// <summary>Its game code, or null for a target that isn't printable.</summary>
    public string? Code => TitleId.DolphinCode(Target);
}

// Dolphin (A5 RomM, "Save sync", dolphin), standalone and RetroArch's core alike, in the shape RomM converts for both
// (docs/romm-api.md, "GameCube and Wii"): a GameCube game's .gci files as one zip, at its root; a Wii game's data/
// folder as one zip of "<code in hex>/data/...". The launch gives standalone Dolphin "Card A" and "nand" in the profile's
// system folder (ProfileSaves.Prepare); the core keeps Dolphin's whole User folder in it (RetroArch's save folder plus
// "User": Boot.cpp), its cards in User/GC/<region>/Card A and its NAND in User/Wii.
public static partial class SyncedSaves
{
    /// <summary>A Wii disc's title category, for a game whose category nothing names.</summary>
    private const string DiscCategory = "00010000";

    private static readonly string[] CoreRegions = ["USA", "EUR", "JAP"];

    /// <summary>The game's save, whether it's here or not; none for a target with no code.</summary>
    private static List<SyncedSave> Dolphin(string folder, DolphinGame? game)
    {
        if (game?.Code is not { } code)
        {
            return [];
        }

        return game.Wii ? [WiiSave(folder, game, code)] : [GameCubeSave(folder, game, code)];
    }

    /// <summary>
    /// A GameCube game's save: its <c>.gci</c> files (by the code in their header, as Dolphin matches them) in the card
    /// folder that has them (the core's region folder with the newest), else the one its save would go in.
    /// </summary>
    private static SyncedSave GameCubeSave(string folder, DolphinGame game, string code)
    {
        var cards = game.Core ? CoreRegions.Select(r => $"User/GC/{r}/Card A").ToList() : ["Card A"];
        var found = cards.Select(card => (Card: card, Files: GciFiles(Path.Combine(folder, card), code)))
            .Where(c => c.Files.Count > 0)
            .OrderByDescending(c => c.Files.Max(f => f.LastWriteTimeUtc))
            .FirstOrDefault();
        var root = found.Card ?? (game.Core ? $"User/GC/{CoreRegion(code)}/Card A" : cards[0]);
        return new SyncedSave(Autosave, code + ".zip", [.. (found.Files ?? []).Select(f => f.Name).Order(StringComparer.Ordinal)], Zipped: true)
        {
            Root = root,
            CardCode = code,
        };
    }

    /// <summary>
    /// A Wii game's save: its title's <c>data/</c> folder in the NAND, in whichever category has the game's title folder
    /// here (the target's when several do), else the target's category, else a disc's.
    /// </summary>
    private static SyncedSave WiiSave(string folder, DolphinGame game, string code)
    {
        var titles = game.Core ? "User/Wii/title" : "nand/title";
        var hex = TitleId.DolphinCodeHex(code);
        var wanted = TitleId.DolphinCategory(game.Target);
        var here = Directory.Exists(Path.Combine(folder, titles))
            ? Directory.EnumerateDirectories(Path.Combine(folder, titles)).Select(Path.GetFileName).OfType<string>()
                .Where(category => Directory.Exists(Path.Combine(folder, titles, category, hex, "data"))).ToList()
            : [];
        var category = here.Contains(wanted ?? string.Empty) ? wanted! : here.Count > 0 ? here.Min(StringComparer.Ordinal)! : wanted ?? DiscCategory;
        return new SyncedSave(Autosave, code + ".zip", [hex + "/data"], Zipped: true)
        {
            Root = $"{titles}/{category}",
            Whole = $"{titles}/{category}/{hex}/data",
        };
    }

    /// <summary>The <c>.gci</c> files in <paramref name="card"/> whose header carries <paramref name="code"/> (Dolphin's deleted ones, <c>.gci.deleted</c>, aren't).</summary>
    private static List<FileInfo> GciFiles(string card, string code)
    {
        if (!Directory.Exists(card))
        {
            return [];
        }

        return [.. new DirectoryInfo(card).EnumerateFiles("*.gci").Where(file => file.Extension.Equals(".gci", StringComparison.OrdinalIgnoreCase) && GciCode(file.FullName) == code)];
    }

    /// <summary>The game code in a <c>.gci</c> file's header (its first four bytes), or null for a file too short.</summary>
    internal static string? GciCode(string path)
    {
        Span<byte> code = stackalloc byte[4];
        try
        {
            using var file = File.OpenRead(path);
            return file.ReadAtLeast(code, 4, throwOnEndOfStream: false) == 4 ? System.Text.Encoding.ASCII.GetString(code) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    /// <summary>
    /// The core's region folder for a GameCube game none of whose saves are here yet, by its code's country letter, as
    /// Dolphin maps it (DiscIO/Enums.cpp, CountryCodeToRegion; the legacy names: NTSC-K's is JAP). Dolphin itself takes
    /// the disc's region field, which the letter matches for nearly every game.
    /// </summary>
    private static string CoreRegion(string code) => code[3] switch
    {
        'E' or 'B' or 'N' => "USA",
        'J' or 'W' or 'K' or 'Q' or 'T' => "JAP",
        _ => "EUR",
    };
}

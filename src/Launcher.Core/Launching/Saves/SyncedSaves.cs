using System.Globalization;
using System.Text.RegularExpressions;
using Launcher.Core.Config;
using Launcher.Core.Scanning;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// One save of a game, as synced with RomM (R2, A5 RomM "Save sync"): a slot on the server, its name there and here,
/// and what it is in the profile's system folder.
/// </summary>
/// <param name="Slot">RomM's slot: <c>autosave</c> for the game's main save, <c>autosave</c> and a suffix for the others.</param>
/// <param name="Name">The file's name on RomM (RomM adds a time tag): a plain save's own name, or a zipped save's <c>&lt;id&gt;.zip</c>.</param>
/// <param name="Paths">
/// With '/': a plain save's one file, relative to the profile's system folder, whether it's there or not; a zipped
/// save's folders that are there now, relative to its zip's root (a PSP game's, to <see cref="SyncedSaves.SaveData"/> in PPSSPP's PSP folder).
/// </param>
/// <param name="Zipped">Its folders travel as one zip (a PSP game's save folders, a PC game's copy).</param>
public sealed record SyncedSave(string Slot, string Name, IReadOnlyList<string> Paths, bool Zipped)
{
    /// <summary>
    /// A save that's one folder, relative to the profile's system folder with '/', which its zip's names are relative to
    /// and which a zip from the server replaces whole: a PC game's copy (R3), a Wii game's <c>data/</c> (R7).
    /// Null for a PSP game's (<see cref="IsPsp"/>), which only adds files under <see cref="SyncedSaves.SaveData"/>.
    /// </summary>
    public string? Whole { get; init; }

    /// <summary>
    /// Whether a <see cref="Whole"/> folder replaced by the server's keeps its last version beside it as
    /// <c>.previous</c> (a PC game's, R3). A Wii game's doesn't: the kept copies have it.
    /// </summary>
    public bool KeepPrevious { get; init; }

    /// <summary>
    /// The folder its zip's names are relative to, with '/', when that isn't its <see cref="Whole"/> folder: a Wii
    /// game's title category, as its zip's names are <c>&lt;code in hex&gt;/data/…</c> and its <c>data/</c> folder alone is
    /// replaced (R7); a GameCube game's card folder, where its <c>.gci</c> files are.
    /// </summary>
    public string? Root { get; init; }

    /// <summary>
    /// A GameCube game's code (R7): its save is the <c>.gci</c> files in <see cref="Root"/> that carry it, among every
    /// other game's. A zip from the server holds only such files, and replaces the game's: one here it lacks is removed.
    /// One file alone travels as it is, not in a zip, as sigil sends it.
    /// </summary>
    public string? CardCode { get; init; }

    /// <summary>Whether it's a GameCube game's one <c>.gci</c> file, which travels as it is.</summary>
    public bool IsLoneFile => CardCode is not null && Paths.Count == 1;

    /// <summary>The name it goes to RomM by: its own, or a lone <c>.gci</c> file's.</summary>
    public string SentName => IsLoneFile ? Paths[0] : Name;

    /// <summary>Whether its parts have a size file of the emulator's own (<see cref="SyncedSaves.IsSizeFile"/>), which stays here: a Switch game's.</summary>
    public bool HasSizeFiles { get; init; }

    /// <summary>
    /// A zipped save whose zip's names are in parts, each one folder here (R8: a 3DS game's <c>&lt;high&gt;/&lt;low&gt;/data</c>,
    /// its title's save, and <c>&lt;high&gt;/&lt;low&gt;/extdata</c>, its extdata, which are far apart on Azahar's SD card; a
    /// Switch game's user's and device's saves).
    /// A zip from the server replaces each part it has whole, and leaves a part it lacks as it is. Null for the others.
    /// </summary>
    public IReadOnlyList<SavePart>? Parts { get; init; }

    /// <summary>
    /// A folder of a zip of <see cref="Parts"/> that's the emulator's own to write (a Wii U game's <c>&lt;low&gt;/meta</c>,
    /// R11): never sent, and left out of a zip from the server, which another client puts it in. Null for none.
    /// </summary>
    public string? Skipped { get; init; }

    /// <summary>
    /// The game sigil translates the save of (R12), or null: its bytes and hash are then sigil's, not its file's
    /// (<see cref="SigilSaves"/>).
    /// </summary>
    public SigilGame? Sigil { get; init; }

    /// <summary>A PSP game's save folders, the one zipped save with no place of its own: they're in <see cref="SyncedSaves.SaveData"/>.</summary>
    public bool IsPsp => Zipped && Whole is null && Root is null && Parts is null && Sigil is null;
}

/// <summary>A part of a zipped save (<see cref="SyncedSave.Parts"/>): its names' prefix in the zip, and its folder, relative to the profile's system folder, with '/'.</summary>
public sealed record SavePart(string Prefix, string Folder);

/// <summary>
/// Each saves kind's rules for R2: which of a profile's files are a game's save, and their slots. In R2, single-file
/// saves (RetroArch's <c>.srm</c> and <c>.rtc</c>; Mednafen's; PCSX2's card of the game's own; DuckStation's cards of the
/// game's own) and PSP's save folders, one zip a game. Savestates, shared memory cards and the other kinds aren't
/// synced. Pure but for <see cref="Of"/>, <see cref="Learn"/> and the PSP id, which read the folder or the game's file.
/// </summary>
public static partial class SyncedSaves
{
    /// <summary>RomM's slot for a game's main save, which RomM's web player and other clients pair with too.</summary>
    public const string Autosave = "autosave";

    /// <summary>The slot of a RetroArch game's clock, <c>.rtc</c>, beside its <c>.srm</c>.</summary>
    public const string Clock = Autosave + ".rtc";

    /// <summary>
    /// Where PPSSPP keeps a game's save folders, in its PSP folder (<see cref="ProfileSaves.PpssppPspFolder"/> of the
    /// profile's system folder, which the launch gives it as its memory stick: <c>psp/SAVEDATA</c> for the PSP's).
    /// </summary>
    public const string SaveData = "SAVEDATA";

    /// <summary>A PC game's saves' <c>emulator</c> on RomM (R3): the same under Windows and Proton, as the save is.</summary>
    public const string Pc = "pc";

    private const string DuckStationShared = "shared_card_";

    /// <summary>The kinds whose saves sync, with a PCSX2 game's only when it has a card of its own.</summary>
    public static bool Supports(string? kind, MemoryCardMode card) => kind switch
    {
        ProfileSaves.RetroArch or ProfileSaves.Mednafen or ProfileSaves.DuckStation or ProfileSaves.Ppsspp or ProfileSaves.Eden or ProfileSaves.Dolphin
            or ProfileSaves.Azahar or ProfileSaves.Cemu or ProfileSaves.Vita3K or ProfileSaves.Rpcs3 or ProfileSaves.Xenia => true,
        ProfileSaves.Pcsx2 => card == MemoryCardMode.File,
        _ => false,
    };

    /// <summary>
    /// The game's saves that the rules know, each slot whether its file is here or not: RetroArch's by the launch target's name, Mednafen's and DuckStation's as they are in the folder
    /// (and the cards the game wrote before, <paramref name="learned"/>), PCSX2's card of the game's own, PSP's folders
    /// by the game's id. Reads the folder.
    /// </summary>
    /// <param name="romPath">The game's file or folder, as the library has it.</param>
    /// <param name="switchGame">A Switch game's title id and Eden user (<see cref="ProfileSaves.Eden"/>), when they're known.</param>
    /// <param name="dolphinGame">A GameCube or Wii game's save target (<see cref="ProfileSaves.Dolphin"/>, R7), when it's known.</param>
    /// <param name="n3dsGame">A 3DS game's title id (<see cref="ProfileSaves.Azahar"/>, R8), when it's known.</param>
    /// <param name="wiiUGame">A Wii U game's save target and account (<see cref="ProfileSaves.Cemu"/>, R11).</param>
    /// <param name="vitaGame">A Vita game's save folder and user (<see cref="ProfileSaves.Vita3K"/>, R11).</param>
    /// <param name="sigilGame">A game whose save sigil translates (R12): a RetroArch, PS3 or Xbox 360 one.</param>
    public static IReadOnlyList<SyncedSave> Of(
        string kind, string folder, string romPath, IReadOnlyCollection<string> learned, SwitchGame? switchGame = null, DolphinGame? dolphinGame = null,
        N3dsGame? n3dsGame = null, WiiUGame? wiiUGame = null, VitaGame? vitaGame = null, SigilGame? sigilGame = null)
    {
        ArgumentNullException.ThrowIfNull(folder);
        ArgumentNullException.ThrowIfNull(learned);
        var stem = Stem(romPath);
        return kind switch
        {
            ProfileSaves.RetroArch => RetroArch(folder, stem, sigilGame),
            ProfileSaves.Pcsx2 => [Plain(Autosave, MemoryCards.FileName(romPath))],
            ProfileSaves.Mednafen => Mednafen(folder, stem),
            ProfileSaves.DuckStation => DuckStation(folder, stem, learned),
            ProfileSaves.Ppsspp => Psp(folder, Launching.TitleId.ReadPsp(FolderGame.LaunchTarget(romPath)), learned),
            ProfileSaves.Eden => Eden(folder, switchGame, learned),
            ProfileSaves.Dolphin => Dolphin(folder, dolphinGame),
            ProfileSaves.Azahar => Azahar(folder, n3dsGame),
            ProfileSaves.Cemu => Cemu(wiiUGame),
            ProfileSaves.Vita3K => Vita(vitaGame),
            ProfileSaves.Rpcs3 or ProfileSaves.Xenia => sigilGame is { SaveId: not null, User: not null } ? [SigilSaves.Save(sigilGame)] : [],
            _ => [],
        };
    }

    /// <summary>
    /// Where a save the server has in <paramref name="slot"/> goes here when the rules didn't name it (it isn't here
    /// yet). RetroArch's and Mednafen's are named after this computer's file of the game, whatever the other computer's
    /// was called (RetroArch's by the slot, Mednafen's with the game's MD5 the name carries); the others keep their name on
    /// the server without RomM's time tag, when that's a plain file name the game's could be. Null for one that isn't
    /// (another game's, a path, a stranger's slot, a savestate), or that's part of the save sigil translates (R12).
    /// </summary>
    public static SyncedSave? ForServer(string kind, string romPath, string slot, string serverName, SigilGame? sigilGame = null)
    {
        ArgumentNullException.ThrowIfNull(serverName);
        var name = WithoutTimeTag(serverName);
        if (!IsPlainName(name))
        {
            return null;
        }

        var stem = Stem(romPath);
        return kind switch
        {
            ProfileSaves.RetroArch when RetroArchSuffix(slot) is { } suffix && (sigilGame is null || !SigilSaves.Holds(sigilGame, suffix)) => Plain(slot, stem + "." + suffix),
            ProfileSaves.Mednafen when MednafenEnd().Match(name) is { Success: true } end && MednafenSlot(end.Groups[2].Value) == slot
                => Plain(slot, $"{stem}.{end.Groups[1].Value}.{end.Groups[2].Value}"),
            ProfileSaves.DuckStation when DuckStationSlot(name) == slot && !name.StartsWith(DuckStationShared, StringComparison.OrdinalIgnoreCase) => Plain(slot, name),
            ProfileSaves.Ppsspp when slot == Autosave && name.EndsWith(".zip", StringComparison.OrdinalIgnoreCase) => new SyncedSave(slot, name, [], Zipped: true),
            _ => null,
        };
    }

    /// <summary>
    /// A Switch game's save the server has, when the rules named none (its title id or its Eden user wasn't known):
    /// <c>&lt;title id&gt;.zip</c> in the main slot, into <paramref name="user"/>'s folder for that title. Null for another
    /// name or slot, or without a user.
    /// </summary>
    public static SyncedSave? ForServerSwitch(string slot, string serverName, string? user)
    {
        ArgumentNullException.ThrowIfNull(serverName);
        return slot == Autosave && user is not null && SwitchZipTitle(WithoutTimeTag(serverName)) is { } title ? EdenSave(title, $"{EdenSaveFolders}/{user}/{title}") : null;
    }

    /// <summary>The title id a Switch save's zip is named after (<c>0100ABCD12340000.zip</c>), or null.</summary>
    public static string? SwitchZipTitle(string name)
    {
        ArgumentNullException.ThrowIfNull(name);
        return name.Length == 20 && name.EndsWith(".zip", StringComparison.OrdinalIgnoreCase) && Launching.TitleId.SwitchBase(name[..16]) is { } title
            && title.Equals(name[..16], StringComparison.OrdinalIgnoreCase)
            ? title
            : null;
    }

    /// <summary>
    /// What the game wrote during a session (since <paramref name="since"/>), for the kinds whose saves can't all be
    /// named beforehand: DuckStation's cards (named by title or serial), PSP save folders and PPSSPP's states'
    /// prefixes (a game whose id can't be read: R5), PCSX2's states' prefixes (R6), a Dreamcast game's memory cards (R12), and 3DS, Wii U, PS3 and Xbox 360 save folders (R8, R11, R12).
    /// Relative paths, with '/'.
    /// </summary>
    public static IReadOnlyList<string> Learn(string kind, string folder, DateTimeOffset since)
    {
        var learned = new List<string>();
        if (kind == ProfileSaves.DuckStation && Directory.Exists(folder))
        {
            foreach (var file in new DirectoryInfo(folder).EnumerateFiles("*.mcd"))
            {
                if (file.LastWriteTimeUtc >= since.UtcDateTime && DuckStationSlot(file.Name) is not null
                    && !file.Name.StartsWith(DuckStationShared, StringComparison.OrdinalIgnoreCase))
                {
                    learned.Add(file.Name);
                }
            }
        }
        else if (kind == ProfileSaves.RetroArch && Path.GetFileName(folder) == SigilSaves.Dreamcast)
        {
            learned.AddRange(SigilSaves.VmusWritten(folder, since));
        }
        else if (kind == ProfileSaves.Ppsspp)
        {
            learned.AddRange(PspWritten(folder, since));
            learned.AddRange(SyncedStates.PpssppWritten(folder, since));
        }
        else if (kind == ProfileSaves.Eden)
        {
            learned.AddRange(EdenWritten(folder, since));
        }
        else if (kind == ProfileSaves.Pcsx2)
        {
            learned.AddRange(SyncedStates.Pcsx2Written(folder, since));
        }
        else if (kind == ProfileSaves.Azahar)
        {
            learned.AddRange(AzaharWritten(folder, since));
        }
        else if (kind == ProfileSaves.Cemu)
        {
            learned.AddRange(CemuWritten(folder, since));
        }
        else if (kind is ProfileSaves.Rpcs3 or ProfileSaves.Xenia)
        {
            learned.AddRange(SigilSaves.ConsoleWritten(kind, folder, since));
        }

        return learned;
    }

    /// <summary>The PSP save folders (<c>SAVEDATA/&lt;name&gt;</c>) with a file written since <paramref name="since"/>.</summary>
    private static List<string> PspWritten(string folder, DateTimeOffset since)
    {
        var root = Path.Combine(ProfileSaves.PpssppPspFolder(folder), SaveData);
        if (!Directory.Exists(root))
        {
            return [];
        }

        return [.. new DirectoryInfo(root).EnumerateDirectories()
            .Where(save => save.EnumerateFiles("*", SearchOption.AllDirectories).Any(f => f.LastWriteTimeUtc >= since.UtcDateTime))
            .Select(save => SaveData + "/" + save.Name)];
    }

    /// <summary>
    /// A PC game's saves (R3): the profile's copy of them, <paramref name="copy"/> in its system folder, as one zip in
    /// the main slot.
    /// </summary>
    public static SyncedSave PcGame(string copy) => new(Autosave, copy + ".zip", ["."], Zipped: true) { Whole = copy, KeepPrevious = true };

    /// <summary>A name from RomM without the time tag it adds to a slot's upload: <c>Game (Japan) [2026-12-13_22-08-14-872].srm</c> is <c>Game (Japan).srm</c>.</summary>
    public static string WithoutTimeTag(string name) => TimeTag().Replace(name, string.Empty);

    /// <summary>
    /// When RomM stored a file, from the time tag in its name (in UTC, as its <c>updated_at</c>: docs/romm-api.md,
    /// "Savestates"); null for a name without one.
    /// </summary>
    public static DateTimeOffset? TimeOfTag(string? name) =>
        name is not null && TimeTag().Match(name) is { Success: true } tag
        && DateTimeOffset.TryParseExact(tag.Groups["at"].Value, ["yyyy-MM-dd_HH-mm-ss-fff", "yyyy-MM-dd_HH-mm-ss"], CultureInfo.InvariantCulture,
            DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out var at)
            ? at
            : null;

    /// <summary>What RetroArch names a game's files after: its launch target's name without the extension (a folder game's file, a playlist's).</summary>
    internal static string Stem(string romPath) => Path.GetFileNameWithoutExtension(FolderGame.LaunchTarget(romPath));

    private static SyncedSave Plain(string slot, string name) => new(slot, name, [name], Zipped: false);

    /// <summary>Mednafen's files of the game: <c>&lt;stem&gt;.&lt;its MD5&gt;.&lt;suffix&gt;</c>, a slot each (<c>.sav</c> the main one).</summary>
    private static List<SyncedSave> Mednafen(string folder, string stem)
    {
        var saves = new List<SyncedSave>();
        if (!Directory.Exists(folder))
        {
            return saves;
        }

        foreach (var file in Directory.EnumerateFiles(folder, stem + ".*"))
        {
            var name = Path.GetFileName(file);
            if (MednafenSuffix(stem, name) is { } suffix)
            {
                saves.Add(Plain(MednafenSlot(suffix), name));
            }
        }

        return saves;
    }

    /// <summary>
    /// RetroArch's files of the game in its save folder (the launch's <c>savefile_directory</c>, no core's subfolder):
    /// the <c>.srm</c> and <c>.rtc</c> it writes itself, named here whether they're there or not, and any other
    /// <c>&lt;stem&gt;.&lt;suffix&gt;</c> a core writes beside them (Beetle Saturn's <c>.bcr</c> cartridge and <c>.smpc</c>
    /// clock, Beetle PSX's second card, Genesis Plus GX's Mega-CD backup RAM with a launch's per-game option), each in
    /// <c>autosave.&lt;suffix&gt;</c>. Savestates, their thumbnails and replays aren't saves; a core's files not named
    /// after a game (Genesis Plus GX's <c>scd_E.brm</c> and RAM cart, every Mega-CD game's) are shared, as PCSX2's folder
    /// cards are, and not synced. A game whose save sigil translates (R12) has its core's files in the one slot.
    /// </summary>
    private static List<SyncedSave> RetroArch(string folder, string stem, SigilGame? sigilGame)
    {
        List<SyncedSave> saves = sigilGame is null ? [Plain(Autosave, stem + ".srm"), Plain(Clock, stem + ".rtc")]
            : sigilGame is { NeedsId: true, SaveId: null } ? [] : [SigilSaves.Save(sigilGame)];
        if (!Directory.Exists(folder))
        {
            return saves;
        }

        foreach (var file in Directory.EnumerateFiles(folder, stem + ".*"))
        {
            var name = Path.GetFileName(file);
            if (name.StartsWith(stem + ".", StringComparison.Ordinal) && RetroArchSuffix(Autosave + "." + name[(stem.Length + 1)..]) is { } suffix
                && suffix is not ("srm" or "rtc") && (sigilGame is null || !SigilSaves.Holds(sigilGame, suffix)))
            {
                saves.Add(Plain(Autosave + "." + suffix, name));
            }
        }

        return saves;
    }

    /// <summary>The file suffix a RetroArch slot stands for (<c>autosave</c> is <c>srm</c>), or null for one that isn't a save's.</summary>
    private static string? RetroArchSuffix(string slot)
    {
        var suffix = slot == Autosave ? "srm" : slot.StartsWith(Autosave + ".", StringComparison.Ordinal) ? slot[(Autosave.Length + 1)..] : null;
        return suffix is not null && RetroArchSaveSuffix().IsMatch(suffix) && !RetroArchNotASave().IsMatch(suffix) ? suffix : null;
    }

    private static string? MednafenSuffix(string stem, string name)
    {
        if (!name.StartsWith(stem + ".", StringComparison.Ordinal))
        {
            return null;
        }

        var match = MednafenTail().Match(name[(stem.Length + 1)..]);
        return match.Success ? match.Groups[1].Value : null;
    }

    private static string MednafenSlot(string suffix) => suffix.Equals("sav", StringComparison.OrdinalIgnoreCase) ? Autosave : Autosave + "." + suffix;

    /// <summary>DuckStation's cards of the game's own: by its file's name, and those it wrote before; the newest of a slot's.</summary>
    private static List<SyncedSave> DuckStation(string folder, string stem, IReadOnlyCollection<string> learned)
    {
        var bySlot = new Dictionary<string, (string Name, DateTime Written)>(StringComparer.Ordinal);
        foreach (var name in (IEnumerable<string>)[stem + "_1.mcd", stem + "_2.mcd", .. learned])
        {
            var path = Path.Combine(folder, name);
            if (DuckStationSlot(name) is not { } slot || !IsPlainName(name))
            {
                continue;
            }

            var written = File.Exists(path) ? File.GetLastWriteTimeUtc(path) : DateTime.MinValue;
            if (!bySlot.TryGetValue(slot, out var known) || written > known.Written)
            {
                bySlot[slot] = (name, written);
            }
        }

        return [.. bySlot.OrderBy(s => s.Key, StringComparer.Ordinal).Select(s => Plain(s.Key, s.Value.Name))];
    }

    /// <summary>Card 1 is the main save, card 2 <c>autosave.2</c>.</summary>
    private static string? DuckStationSlot(string name) =>
        name.EndsWith("_1.mcd", StringComparison.OrdinalIgnoreCase) ? Autosave
        : name.EndsWith("_2.mcd", StringComparison.OrdinalIgnoreCase) ? Autosave + ".2"
        : null;

    /// <summary>
    /// A PSP game's save folders (<c>SAVEDATA/&lt;id&gt;…</c> in PPSSPP's PSP folder, a game may have several: its saves, its system data),
    /// and those it wrote before, as one zip named by the id, its names from the save folders as sigil's are (Batocera's
    /// sync reads no other): with no folder here yet, a save that isn't here. None when the id can't be read and the game
    /// wrote nothing yet.
    /// </summary>
    private static List<SyncedSave> Psp(string folder, string? id, IReadOnlyCollection<string> learned)
    {
        var folders = new SortedSet<string>(StringComparer.Ordinal);
        var psp = ProfileSaves.PpssppPspFolder(folder);
        var root = Path.Combine(psp, SaveData);
        if (id is not null && Directory.Exists(root))
        {
            foreach (var save in Directory.EnumerateDirectories(root, id + "*"))
            {
                folders.Add(Path.GetFileName(save));
            }
        }

        foreach (var path in learned)
        {
            if (path.StartsWith(SaveData + "/", StringComparison.Ordinal) && Directory.Exists(Path.Combine(psp, path)))
            {
                folders.Add(path[(SaveData.Length + 1)..]);
            }
        }

        var name = id ?? (folders.Min);
        if (name is null)
        {
            return [];
        }

        // A PSP id is nine characters; a learned folder's name has the id first.
        return [new SyncedSave(Autosave, (name.Length > 9 ? name[..9] : name) + ".zip", [.. folders], Zipped: true)];
    }

    private static bool IsPlainName(string name) =>
        name.Length > 0 && name == Path.GetFileName(name) && name is not ("." or "..") && name.IndexOfAny(['/', '\\', ':']) < 0;

    [GeneratedRegex(@" \[(?<at>\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(-\d{3})?)\](?=\.[^.]*$|$)", RegexOptions.CultureInvariant)]
    private static partial Regex TimeTag();

    [GeneratedRegex(@"^[0-9a-fA-F]{32}\.(.+)$", RegexOptions.CultureInvariant)]
    private static partial Regex MednafenTail();

    /// <summary>A Mednafen save's name, from another computer's: the game's MD5 and the suffix after it.</summary>
    [GeneratedRegex(@"\.([0-9a-fA-F]{32})\.([^/\\]+)$", RegexOptions.CultureInvariant)]
    private static partial Regex MednafenEnd();

    /// <summary>A save's suffix: one to three short parts (<c>srm</c>, <c>bcr</c>, <c>1.mcr</c>), so a longer name's tail isn't taken for one.</summary>
    [GeneratedRegex(@"^[A-Za-z0-9_-]{1,8}(\.[A-Za-z0-9_-]{1,8}){0,2}$", RegexOptions.CultureInvariant)]
    private static partial Regex RetroArchSaveSuffix();

    /// <summary>RetroArch's own files beside the saves: savestates (<c>state</c>, <c>state1</c>, <c>state.auto</c>), their thumbnails, replays.</summary>
    [GeneratedRegex(@"(^|\.)(state[0-9]*|auto|png|bsv|replay|ldci|tmp|bak)(\.|$)|odyssey-", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase)]
    private static partial Regex RetroArchNotASave();
}

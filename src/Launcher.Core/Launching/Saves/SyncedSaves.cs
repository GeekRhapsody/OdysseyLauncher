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
/// Relative to the profile's system folder, with '/': a plain save's one file, whether it's there or not; a zipped
/// save's folders that are there now.
/// </param>
/// <param name="Zipped">Its folders travel as one zip (a PSP game's save folders).</param>
public sealed record SyncedSave(string Slot, string Name, IReadOnlyList<string> Paths, bool Zipped);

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

    /// <summary>Where PPSSPP keeps a game's save folders, under the memory stick (the profile's system folder).</summary>
    public const string PspSaveData = "PSP/SAVEDATA";

    private const string DuckStationShared = "shared_card_";

    /// <summary>The kinds whose saves sync, with a PCSX2 game's only when it has a card of its own.</summary>
    public static bool Supports(string? kind, MemoryCardMode card) => kind switch
    {
        ProfileSaves.RetroArch or ProfileSaves.Mednafen or ProfileSaves.DuckStation or ProfileSaves.Ppsspp => true,
        ProfileSaves.Pcsx2 => card == MemoryCardMode.File,
        _ => false,
    };

    /// <summary>
    /// The game's saves that the rules know, each slot whether its file is here or not: RetroArch's by the launch target's name, Mednafen's and DuckStation's as they are in the folder
    /// (and the cards the game wrote before, <paramref name="learned"/>), PCSX2's card of the game's own, PSP's folders
    /// by the game's id. Reads the folder.
    /// </summary>
    /// <param name="romPath">The game's file or folder, as the library has it.</param>
    public static IReadOnlyList<SyncedSave> Of(string kind, string folder, string romPath, IReadOnlyCollection<string> learned)
    {
        ArgumentNullException.ThrowIfNull(folder);
        ArgumentNullException.ThrowIfNull(learned);
        var stem = Stem(romPath);
        return kind switch
        {
            ProfileSaves.RetroArch => [Plain(Autosave, stem + ".srm"), Plain(Autosave + ".rtc", stem + ".rtc")],
            ProfileSaves.Pcsx2 => [Plain(Autosave, MemoryCards.FileName(romPath))],
            ProfileSaves.Mednafen => Mednafen(folder, stem),
            ProfileSaves.DuckStation => DuckStation(folder, stem, learned),
            ProfileSaves.Ppsspp => Psp(folder, Launching.TitleId.ReadPsp(FolderGame.LaunchTarget(romPath)), learned),
            _ => [],
        };
    }

    /// <summary>
    /// Where a save the server has in <paramref name="slot"/> goes here when the rules didn't name it (it isn't here
    /// yet): its name on the server without RomM's time tag, when that's a plain file name the game's could be. Null
    /// for a name that isn't (another game's, a path, a stranger's slot).
    /// </summary>
    public static SyncedSave? ForServer(string kind, string romPath, string slot, string serverName)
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
            ProfileSaves.Mednafen when MednafenSuffix(stem, name) is { } suffix && MednafenSlot(suffix) == slot => Plain(slot, name),
            ProfileSaves.DuckStation when DuckStationSlot(name) == slot && !name.StartsWith(DuckStationShared, StringComparison.OrdinalIgnoreCase) => Plain(slot, name),
            ProfileSaves.Ppsspp when slot == Autosave && name.EndsWith(".zip", StringComparison.OrdinalIgnoreCase) => new SyncedSave(slot, name, [], Zipped: true),
            _ => null,
        };
    }

    /// <summary>
    /// What the game wrote during a session (since <paramref name="since"/>), for the kinds whose saves can't all be
    /// named beforehand: DuckStation's cards (named by title or serial), and PSP save folders (a game whose id can't be
    /// read). Relative paths, with '/'.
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
        else if (kind == ProfileSaves.Ppsspp && Directory.Exists(Path.Combine(folder, PspSaveData)))
        {
            foreach (var save in new DirectoryInfo(Path.Combine(folder, PspSaveData)).EnumerateDirectories())
            {
                if (save.EnumerateFiles("*", SearchOption.AllDirectories).Any(f => f.LastWriteTimeUtc >= since.UtcDateTime))
                {
                    learned.Add(PspSaveData + "/" + save.Name);
                }
            }
        }

        return learned;
    }

    /// <summary>A name from RomM without the time tag it adds to a slot's upload: <c>Game (Japan) [2026-12-13_22-08-14-872].srm</c> is <c>Game (Japan).srm</c>.</summary>
    public static string WithoutTimeTag(string name) => TimeTag().Replace(name, string.Empty);

    /// <summary>What RetroArch names a game's files after: its launch target's name without the extension (a folder game's file, a playlist's).</summary>
    private static string Stem(string romPath) => Path.GetFileNameWithoutExtension(FolderGame.LaunchTarget(romPath));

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
    /// A PSP game's save folders (<c>PSP/SAVEDATA/&lt;id&gt;…</c>, a game may have several: its saves, its system data),
    /// and those it wrote before, as one zip named by the id: with no folder here yet, a save that isn't here. None when
    /// the id can't be read and the game wrote nothing yet.
    /// </summary>
    private static List<SyncedSave> Psp(string folder, string? id, IReadOnlyCollection<string> learned)
    {
        var folders = new SortedSet<string>(StringComparer.Ordinal);
        var root = Path.Combine(folder, PspSaveData);
        if (id is not null && Directory.Exists(root))
        {
            foreach (var save in Directory.EnumerateDirectories(root, id + "*"))
            {
                folders.Add(PspSaveData + "/" + Path.GetFileName(save));
            }
        }

        foreach (var path in learned)
        {
            if (path.StartsWith(PspSaveData + "/", StringComparison.Ordinal) && Directory.Exists(Path.Combine(folder, path)))
            {
                folders.Add(path);
            }
        }

        var name = id ?? (folders.Count > 0 ? folders.Min![(PspSaveData.Length + 1)..] : null);
        if (name is null)
        {
            return [];
        }

        // A PSP id is nine characters; a learned folder's name has the id first.
        return [new SyncedSave(Autosave, (name.Length > 9 ? name[..9] : name) + ".zip", [.. folders], Zipped: true)];
    }

    private static bool IsPlainName(string name) =>
        name.Length > 0 && name == Path.GetFileName(name) && name is not ("." or "..") && name.IndexOfAny(['/', '\\', ':']) < 0;

    [GeneratedRegex(@" \[\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(-\d{3})?\](?=\.[^.]*$|$)", RegexOptions.CultureInvariant)]
    private static partial Regex TimeTag();

    [GeneratedRegex(@"^[0-9a-fA-F]{32}\.(.+)$", RegexOptions.CultureInvariant)]
    private static partial Regex MednafenTail();
}

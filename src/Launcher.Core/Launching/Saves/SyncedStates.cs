using System.Globalization;
using System.Text.RegularExpressions;
using Launcher.Core.Scanning;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// A RetroArch game's savestates (R4; docs/romm-api.md, "Savestates"): in the profile's system folder with its saves
/// (A5 Profiles, "The kinds"), named after its stem as RetroArch names them, each one of RomM's state slots: <c>.state</c>
/// slot <c>0</c>, <c>.state&lt;N&gt;</c> slot N, <c>.state.auto</c> slot <c>auto</c>. RetroArch's thumbnail of one is
/// beside it, <c>&lt;file&gt;.png</c>. Standalone PPSSPP's are in its PSP folder's <c>PPSSPP_STATE</c> (R5,
/// <see cref="OfPpsspp"/>), standalone PCSX2's in the profile's PS2 <c>states</c> folder (R6, <see cref="OfPcsx2"/>).
/// A state is a <see cref="SyncedSave"/> whose slot is <see cref="SlotPrefix"/> and RomM's slot, so its records, hashes
/// and kept copies are a save's.
/// </summary>
public static partial class SyncedStates
{
    /// <summary>A state's slot among a game's records: <c>state:</c> and RomM's slot (saves' slots never start so).</summary>
    public const string SlotPrefix = "state:";

    /// <summary>RomM's slot for RetroArch's auto state.</summary>
    public const string AutoSlot = "auto";

    /// <summary>The largest state that syncs, either way (the owner's limit, 2026-12-14).</summary>
    public const long MaxBytes = 128L * 1024 * 1024;

    /// <summary>
    /// The bank standalone PPSSPP's states go in (R5): a core name of its own, never <c>ppsspp</c>, the libretro core's,
    /// which RetroArch and RomM's web player load (a <c>.ppst</c> loads in neither).
    /// </summary>
    public const string PpssppBank = "ppsspp-standalone";

    /// <summary>Where PPSSPP keeps its states, in its PSP folder (<see cref="ProfileSaves.PpssppPspFolder"/>).</summary>
    public const string PpssppStates = "PPSSPP_STATE";

    /// <summary>The game's states in <paramref name="folder"/>, by RomM's slot.</summary>
    public static IReadOnlyList<SyncedSave> Of(string folder, string romPath)
    {
        var stem = SyncedSaves.Stem(romPath);
        var states = new List<SyncedSave>();
        if (!Directory.Exists(folder))
        {
            return states;
        }

        foreach (var file in Directory.EnumerateFiles(folder, stem + ".state*"))
        {
            if (RommSlot(stem, Path.GetFileName(file)) is { } slot)
            {
                states.Add(State(slot, Path.GetFileName(file)));
            }
        }

        return states;
    }

    /// <summary>The state in RomM's <paramref name="slot"/> (<c>auto</c>, or a number), named as RetroArch names it; null for a slot RetroArch has none of.</summary>
    public static SyncedSave? ForSlot(string romPath, string slot)
    {
        var stem = SyncedSaves.Stem(romPath);
        if (slot == AutoSlot)
        {
            return State(slot, stem + ".state.auto");
        }

        if (!NumberedSlot().IsMatch(slot))
        {
            return null;
        }

        var number = int.Parse(slot, CultureInfo.InvariantCulture);
        return State(number.ToString(CultureInfo.InvariantCulture), number == 0 ? stem + ".state" : $"{stem}.state{number}");
    }

    /// <summary>
    /// Standalone PPSSPP's states of the game (R5): <c>PPSSPP_STATE/&lt;id&gt;_&lt;version&gt;_&lt;N&gt;.ppst</c> in its PSP
    /// folder (PPSSPP's Core/SaveState.cpp), slot N, the newest of a slot's. The game's by its id (<see cref="TitleId.ReadPsp"/>),
    /// or by the prefixes it wrote in a session (<paramref name="learned"/>, <c>PPSSPP_STATE/&lt;prefix&gt;</c>: a CSO's or
    /// CHD's id isn't read). Undo states, <c>load_undo.ppst</c> (every game's), slot names and a half-written <c>.tmp</c>
    /// aren't slots. Reads the folder and the game's file.
    /// </summary>
    public static IReadOnlyList<SyncedSave> OfPpsspp(string folder, string romPath, IReadOnlyCollection<string> learned)
    {
        ArgumentNullException.ThrowIfNull(learned);
        var root = Path.Combine(ProfileSaves.PpssppPspFolder(folder), PpssppStates);
        var bySlot = new SortedDictionary<string, FileInfo>(StringComparer.Ordinal);
        if (!Directory.Exists(root))
        {
            return [];
        }

        var id = Launching.TitleId.ReadPsp(FolderGame.LaunchTarget(romPath));
        foreach (var file in new DirectoryInfo(root).EnumerateFiles("*.ppst"))
        {
            if (PpssppSlot().Match(file.Name) is { Success: true } match
                && (string.Equals(match.Groups["id"].Value, id, StringComparison.OrdinalIgnoreCase) || learned.Contains(PpssppStates + "/" + match.Groups["prefix"].Value))
                && (!bySlot.TryGetValue(match.Groups["slot"].Value, out var other) || file.LastWriteTimeUtc > other.LastWriteTimeUtc))
            {
                bySlot[match.Groups["slot"].Value] = file;
            }
        }

        return [.. bySlot.Select(s => Ppsspp(folder, s.Key, s.Value.Name))];
    }

    /// <summary>
    /// Where the server's PPSSPP state in <paramref name="slot"/> goes here: under its own name without RomM's time tag,
    /// when that's a PPSSPP slot file of that slot; else null. The channel is the game's ROM file's, so a state there is
    /// the game's whichever device sent it; one from another disc version keeps its name, which PPSSPP here won't list.
    /// </summary>
    public static SyncedSave? ForPpssppSlot(string folder, string slot, string serverName)
    {
        var name = SyncedSaves.WithoutTimeTag(serverName);
        return PpssppSlot().Match(name) is { Success: true } match && match.Groups["slot"].Value == slot ? Ppsspp(folder, slot, name) : null;
    }

    /// <summary>The prefixes (<c>PPSSPP_STATE/&lt;id&gt;_&lt;version&gt;</c>) of PPSSPP's states written since <paramref name="since"/>, learned as the game's.</summary>
    internal static IEnumerable<string> PpssppWritten(string folder, DateTimeOffset since)
    {
        var root = Path.Combine(ProfileSaves.PpssppPspFolder(folder), PpssppStates);
        if (!Directory.Exists(root))
        {
            return [];
        }

        return new DirectoryInfo(root).EnumerateFiles("*.ppst")
            .Where(f => f.LastWriteTimeUtc >= since.UtcDateTime)
            .Select(f => PpssppSlot().Match(f.Name))
            .Where(m => m.Success)
            .Select(m => PpssppStates + "/" + m.Groups["prefix"].Value)
            .Distinct(StringComparer.Ordinal);
    }

    /// <summary>
    /// The state a game's record names (its slot, and its name here: <paramref name="localName"/>), by
    /// <paramref name="emulator"/>'s rules; null for a record that isn't one of that emulator's states (a save's, or the
    /// other PPSSPP's state of a game moved between RetroArch's core and standalone PPSSPP, or between LRPS2 and PCSX2).
    /// </summary>
    public static SyncedSave? ForRecord(string emulator, string folder, string romPath, string slot, string localName)
    {
        if (!IsState(slot))
        {
            return null;
        }

        var rest = slot[SlotPrefix.Length..];
        return emulator switch
        {
            ProfileSaves.Ppsspp => rest.StartsWith(PpssppBank + ":", StringComparison.Ordinal) ? ForPpssppSlot(folder, rest[(PpssppBank.Length + 1)..], localName) : null,
            ProfileSaves.Pcsx2 => rest.StartsWith(Pcsx2Bank + ":", StringComparison.Ordinal) ? ForPcsx2Slot(rest[(Pcsx2Bank.Length + 1)..], localName) : null,
            _ => rest.Contains(':', StringComparison.Ordinal) ? null : ForSlot(romPath, rest),
        };
    }

    /// <summary>
    /// A state's slot as its emulator's menu names it, for the Saves page: RetroArch's <c>Auto</c> and <c>Slot N</c> (its
    /// menu counts from 0, as its files do), PPSSPP's <c>Slot N+1</c> (its menu counts from 1: file 0 is its slot 1),
    /// PCSX2's <c>Resume</c> (the state it writes on shutdown) and <c>Slot N</c> (its files' numbers).
    /// </summary>
    public static string MenuName(string slot)
    {
        ArgumentNullException.ThrowIfNull(slot);
        var romm = slot[(slot.LastIndexOf(':') + 1)..];
        if (romm == AutoSlot)
        {
            return slot.StartsWith(SlotPrefix + Pcsx2Bank + ":", StringComparison.Ordinal) ? "Resume" : "Auto";
        }

        if (!int.TryParse(romm, NumberStyles.None, CultureInfo.InvariantCulture, out var number))
        {
            return romm;
        }

        var ppsspp = slot.StartsWith(SlotPrefix + PpssppBank + ":", StringComparison.Ordinal);
        return string.Create(CultureInfo.InvariantCulture, $"Slot {(ppsspp ? number + 1 : number)}");
    }

    /// <summary>Whether a record's or a status's slot is a state's, not a save's.</summary>
    public static bool IsState(string slot)
    {
        ArgumentNullException.ThrowIfNull(slot);
        return slot.StartsWith(SlotPrefix, StringComparison.Ordinal);
    }

    /// <summary>RomM's slot of a state: its <see cref="SyncedSave.Slot"/>'s last part (<c>state:3</c>, <c>state:ppsspp-standalone:3</c>).</summary>
    public static string RommSlotOf(SyncedSave state)
    {
        ArgumentNullException.ThrowIfNull(state);
        return state.Slot[(state.Slot.LastIndexOf(':') + 1)..];
    }

    /// <summary>
    /// Whether the server's state is one RetroArch can't load, by its file's name: other clients put standalone
    /// PPSSPP's and PCSX2's in the banks RetroArch's cores have here (Batocera's: docs/romm-save-sync.md).
    /// </summary>
    public static bool IsStandaloneFile(string serverName)
    {
        var name = SyncedSaves.WithoutTimeTag(serverName);
        return name.EndsWith(".ppst", StringComparison.OrdinalIgnoreCase) || name.EndsWith(".p2s", StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>Whether a state's thumbnail is a file beside it (<see cref="Thumbnail"/>): PCSX2's is in the state itself.</summary>
    public static bool HasThumbnailBeside(SyncedSave state)
    {
        ArgumentNullException.ThrowIfNull(state);
        return !state.Name.EndsWith(".p2s", StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>A state's thumbnail, beside it: PPSSPP's <c>.jpg</c> in place of <c>.ppst</c>, RetroArch's <c>.png</c> after its name.</summary>
    public static string Thumbnail(string folder, SyncedSave state)
    {
        ArgumentNullException.ThrowIfNull(state);
        var path = Path.Combine(folder, state.Paths[0]);
        return path.EndsWith(".ppst", StringComparison.OrdinalIgnoreCase) ? Path.ChangeExtension(path, ".jpg") : path + ".png";
    }

    /// <summary>A state's thumbnail, when it has one small enough to send or show: beside it (RetroArch's, PPSSPP's), or in it (PCSX2's <c>Screenshot.png</c>, R6).</summary>
    public static byte[]? ReadThumbnail(string folder, SyncedSave state)
    {
        ArgumentNullException.ThrowIfNull(state);
        if (!HasThumbnailBeside(state))
        {
            using var file = File.OpenRead(Path.Combine(folder, state.Paths[0]));
            return ZipContents.Read(file, "Screenshot.png", MaxScreenshotBytes);
        }

        var path = Thumbnail(folder, state);
        return File.Exists(path) && new FileInfo(path).Length <= MaxBytes ? File.ReadAllBytes(path) : null;
    }

    /// <summary>The largest screenshot read out of a PCSX2 state: its 640 × 480 PNG is at most about 1.2 MB.</summary>
    private const int MaxScreenshotBytes = 8 * 1024 * 1024;

    /// <summary>RomM's slot of one of the game's files, or null when it isn't one of its states.</summary>
    private static string? RommSlot(string stem, string name)
    {
        if (!name.StartsWith(stem + ".state", StringComparison.Ordinal))
        {
            return null;
        }

        var tail = name[(stem.Length + ".state".Length)..];
        return tail switch
        {
            "" => "0",
            ".auto" => AutoSlot,
            _ when NumberedSlot().IsMatch(tail) && tail[0] != '0' => tail,
            _ => null,
        };
    }

    private static SyncedSave State(string slot, string name) => new(SlotPrefix + slot, name, [name], Zipped: false);

    /// <summary>
    /// A PPSSPP state: its records' slot names its bank, so a game that moves between RetroArch's PPSSPP core and
    /// standalone PPSSPP never decides one's state by the other's history (R4's <c>state:N</c> shipped in 1.6.0 and stays).
    /// </summary>
    private static SyncedSave Ppsspp(string folder, string slot, string name)
    {
        var path = Path.GetRelativePath(folder, Path.Combine(ProfileSaves.PpssppPspFolder(folder), PpssppStates, name)).Replace('\\', '/');
        return new(SlotPrefix + PpssppBank + ":" + slot, name, [path], Zipped: false);
    }

    /// <summary>RetroArch's numbered slots: 0 to 999.</summary>
    [GeneratedRegex("^[0-9]{1,3}$", RegexOptions.CultureInvariant)]
    private static partial Regex NumberedSlot();

    /// <summary>A PPSSPP slot's file, <c>&lt;DISC_ID&gt;_&lt;DISC_VERSION&gt;_&lt;N&gt;.ppst</c> (<c>%s_%s_%d.ppst</c>): never an undo state or a <c>.tmp</c>.</summary>
    [GeneratedRegex(@"^(?<prefix>(?<id>[A-Za-z0-9]+)_[0-9]+\.[0-9]+)_(?<slot>0|[1-9][0-9]{0,2})\.ppst$", RegexOptions.CultureInvariant)]
    private static partial Regex PpssppSlot();
}

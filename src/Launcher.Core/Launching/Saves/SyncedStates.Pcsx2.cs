using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

// Standalone PCSX2's savestates (R6; docs/romm-api.md, "PS2"): in the profile's PS2 folder's states folder (the launch
// points [Folders] Savestates there, ProfileSaves.Pcsx2Rewrite), named "<serial> (<CRC>).<NN>.p2s" (slot NN, its menu's
// slot NN) and "<serial> (<CRC>).resume.p2s" (written when the game is shut down: RomM's auto slot), by the disc's serial
// and its boot file's CRC (pcsx2/VMManager.cpp, GetSaveStateFileName). An overwritten slot's ".p2s.backup" isn't a slot.
public static partial class SyncedStates
{
    /// <summary>
    /// The bank standalone PCSX2's states go in (R6): a core name of its own, never <c>pcsx2</c>, RetroArch's LRPS2 core's
    /// (R4), as a <c>.p2s</c> loads only in PCSX2.
    /// </summary>
    public const string Pcsx2Bank = "pcsx2-standalone";

    /// <summary>PCSX2's state written on shutdown.</summary>
    private const string Pcsx2Resume = "resume";

    /// <summary>
    /// Standalone PCSX2's states of the game, the newest of a slot's: those whose serial is the game's
    /// (<paramref name="serial"/>, compared by <see cref="Launching.TitleId.Ps2Key"/>), or whose prefix it wrote in a session
    /// (<paramref name="learned"/>, <c>states/&lt;serial&gt; (&lt;CRC&gt;)</c>). Reads the folder.
    /// </summary>
    public static IReadOnlyList<SyncedSave> OfPcsx2(string folder, string? serial, IReadOnlyCollection<string> learned)
    {
        ArgumentNullException.ThrowIfNull(learned);
        var root = Path.Combine(folder, ProfileSaves.StatesFolder);
        if (!Directory.Exists(root))
        {
            return [];
        }

        var key = serial is null ? null : Launching.TitleId.Ps2Key(serial);
        var bySlot = new SortedDictionary<string, FileInfo>(StringComparer.Ordinal);
        foreach (var file in new DirectoryInfo(root).EnumerateFiles("*.p2s"))
        {
            if (Pcsx2Slot().Match(file.Name) is { Success: true } match
                && (Launching.TitleId.Ps2Key(match.Groups["serial"].Value) == key || learned.Contains(Pcsx2Prefix(match)))
                && RommSlotOfPcsx2(match) is var slot
                && (!bySlot.TryGetValue(slot, out var other) || file.LastWriteTimeUtc > other.LastWriteTimeUtc))
            {
                bySlot[slot] = file;
            }
        }

        return [.. bySlot.Select(s => Pcsx2(s.Key, s.Value.Name))];
    }

    /// <summary>
    /// Where the server's PCSX2 state in <paramref name="slot"/> goes here: under its own name without RomM's time tag,
    /// when that's a PCSX2 slot file of that slot; else null. The channel is the game's ROM file's, so a state there is
    /// the game's whichever device sent it; one from another revision (another CRC) keeps its name, which PCSX2 here won't list.
    /// </summary>
    public static SyncedSave? ForPcsx2Slot(string slot, string serverName)
    {
        var name = SyncedSaves.WithoutTimeTag(serverName);
        return Pcsx2Slot().Match(name) is { Success: true } match && RommSlotOfPcsx2(match) == slot ? Pcsx2(slot, name) : null;
    }

    /// <summary>The prefixes (<c>states/&lt;serial&gt; (&lt;CRC&gt;)</c>) of PCSX2's states written since <paramref name="since"/>, learned as the game's.</summary>
    internal static IEnumerable<string> Pcsx2Written(string folder, DateTimeOffset since)
    {
        var root = Path.Combine(folder, ProfileSaves.StatesFolder);
        if (!Directory.Exists(root))
        {
            return [];
        }

        return new DirectoryInfo(root).EnumerateFiles("*.p2s")
            .Where(f => f.LastWriteTimeUtc >= since.UtcDateTime)
            .Select(f => Pcsx2Slot().Match(f.Name))
            .Where(m => m.Success)
            .Select(Pcsx2Prefix)
            .Distinct(StringComparer.Ordinal);
    }

    /// <summary>The serial in a learned PCSX2 prefix (<c>states/SLUS-20946 (1A2B3C4D)</c>), or null for another learned path.</summary>
    public static string? Pcsx2SerialOfLearned(string learned)
    {
        ArgumentNullException.ThrowIfNull(learned);
        var prefix = ProfileSaves.StatesFolder + "/";
        return learned.StartsWith(prefix, StringComparison.Ordinal) && Pcsx2PrefixName().Match(learned[prefix.Length..]) is { Success: true } match
            ? match.Groups["serial"].Value
            : null;
    }

    private static string Pcsx2Prefix(Match match) => ProfileSaves.StatesFolder + "/" + match.Groups["prefix"].Value;

    /// <summary>RomM's slot of a PCSX2 slot file: its number without the leading zero, or <c>auto</c> for the resume state.</summary>
    private static string RommSlotOfPcsx2(Match match) =>
        match.Groups["slot"].Value == Pcsx2Resume ? AutoSlot : int.Parse(match.Groups["slot"].Value, CultureInfo.InvariantCulture).ToString(CultureInfo.InvariantCulture);

    /// <summary>A PCSX2 state: its records' slot names its bank, as PPSSPP's do.</summary>
    private static SyncedSave Pcsx2(string slot, string name) =>
        new(SlotPrefix + Pcsx2Bank + ":" + slot, name, [ProfileSaves.StatesFolder + "/" + name], Zipped: false);

    /// <summary>A PCSX2 slot file, <c>&lt;serial&gt; (&lt;CRC&gt;).&lt;NN&gt;.p2s</c> (<c>{:02d}</c>) or <c>.resume.p2s</c>: never a <c>.p2s.backup</c>.</summary>
    [GeneratedRegex(@"^(?<prefix>(?<serial>[^ ()]+) \([0-9A-F]{8}\))\.(?<slot>[0-9]{2}|resume)\.p2s$", RegexOptions.CultureInvariant)]
    private static partial Regex Pcsx2Slot();

    /// <summary>A learned prefix's file part, <c>&lt;serial&gt; (&lt;CRC&gt;)</c>.</summary>
    [GeneratedRegex(@"^(?<serial>[^ ()]+) \([0-9A-F]{8}\)$", RegexOptions.CultureInvariant)]
    private static partial Regex Pcsx2PrefixName();
}

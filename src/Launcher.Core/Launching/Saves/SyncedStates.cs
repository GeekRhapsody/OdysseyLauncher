using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// A RetroArch game's savestates (R4; docs/romm-api.md, "Savestates"): in the profile's system folder with its saves
/// (A5 Profiles, "The kinds"), named after its stem as RetroArch names them, each one of RomM's state slots: <c>.state</c>
/// slot <c>0</c>, <c>.state&lt;N&gt;</c> slot N, <c>.state.auto</c> slot <c>auto</c>. RetroArch's thumbnail of one is
/// beside it, <c>&lt;file&gt;.png</c>. A state is a <see cref="SyncedSave"/> whose slot is <see cref="SlotPrefix"/> and
/// RomM's slot, so its records, hashes and kept copies are a save's.
/// </summary>
public static partial class SyncedStates
{
    /// <summary>A state's slot among a game's records: <c>state:</c> and RomM's slot (saves' slots never start so).</summary>
    public const string SlotPrefix = "state:";

    /// <summary>RomM's slot for RetroArch's auto state.</summary>
    public const string AutoSlot = "auto";

    /// <summary>The largest state that syncs, either way (the owner's limit, 2026-12-14).</summary>
    public const long MaxBytes = 128L * 1024 * 1024;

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

    /// <summary>RomM's slot of a state (<see cref="SyncedSave.Slot"/> without <see cref="SlotPrefix"/>).</summary>
    public static string RommSlotOf(SyncedSave state)
    {
        ArgumentNullException.ThrowIfNull(state);
        return state.Slot[SlotPrefix.Length..];
    }

    /// <summary>RetroArch's thumbnail of a state, beside it.</summary>
    public static string Thumbnail(string folder, SyncedSave state)
    {
        ArgumentNullException.ThrowIfNull(state);
        return Path.Combine(folder, state.Name + ".png");
    }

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

    /// <summary>RetroArch's numbered slots: 0 to 999.</summary>
    [GeneratedRegex("^[0-9]{1,3}$", RegexOptions.CultureInvariant)]
    private static partial Regex NumberedSlot();
}

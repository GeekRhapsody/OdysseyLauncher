using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Launching;

/// <summary>
/// Before a launch, when a save changed on this computer and on the RomM server since it last synced (R2; ARCHITECTURE.md
/// A5 RomM, "Save sync"): keep this computer's save or the server's, the other kept as a copy, or don't play now. Back
/// doesn't play.
/// </summary>
public sealed partial class SaveConflictPrompt : ListPanel
{
    private static readonly Hint[] Hints = [new("Choose", Prompt.Accept), new("Don't play", Prompt.Back)];
    private static readonly CultureInfo Uk = CultureInfo.GetCultureInfo("en-GB");

    private readonly Action<SaveSide?> _done;
    private bool _answered;

    public SaveConflictPrompt(GameDetails game, string player, IReadOnlyList<SaveConflict> conflicts, Action<SaveSide?> done)
        : base("Which save?", new Vector2(860, 0), dimBelow: true, scrolls: false)
    {
        _done = done;
        var core = conflicts.Select(c => c.ServerCore).FirstOrDefault(c => c is not null);
        var none = conflicts.All(c => c.ChangedHere is null);
        Subtitle = none ? $"RomM has a save of {game.Title}, and this computer has none" : $"{player}'s save of {game.Title} changed here and on RomM";

        // Each side's newest change, when a save and its states are in conflict together.
        AddRow(none ? "Play without it" : "Keep this computer's save", none ? "Your new save then goes to your RomM server, and the server's is kept" : "It goes to your RomM server, and the server's is kept on this computer",
            Changed(conflicts.Max(c => c.ChangedHere)), () => Answer(SaveSide.Here));
        AddRow(none ? "Use the server's save" : "Keep the server's save", none ? "It comes to this computer" : "It replaces this computer's, which is kept", Changed(conflicts.Max(c => c.ChangedOnServer)), () => Answer(SaveSide.Server));
        AddRow("Don't play now", "Nothing changes", activated: () => Answer(null));

        // In the note, which wraps: a device's name ("Odyssey Launcher on <computer>") is too long for the row.
        var device = conflicts.Select(c => c.ServerDevice).FirstOrDefault(d => !string.IsNullOrWhiteSpace(d));
        AddNote((device is null ? string.Empty : $"The server's save is from {device}. ") + (core is null ? string.Empty : $"It was made with {core}, so it may not load here. ")
            + (none ? "If you play without it, it's kept" : "Both changed since they last synced. Either way, the other one is kept") + ", and you can put it back from the Saves tab on the game's screen." +
            (conflicts.Count > 1 ? " Changed on both sides: " + string.Join(", ", conflicts.Select(c => c.Name)) + "." : string.Empty));
        SetHints(Hints);
    }

    public override void GoBack() => Answer(null);

    /// <summary>A side's row value: when it changed, in local time; none when it isn't known.</summary>
    private static string? Changed(DateTimeOffset? at) =>
        at is { } time ? "Changed\n" + time.ToLocalTime().ToString("d MMMM yyyy, HH:mm", Uk) : null;

    public override void OnClosed()
    {
        // Closed by something else (every panel closing): the game doesn't start.
        if (!_answered)
        {
            _answered = true;
            _done(null);
        }
    }

    private void Answer(SaveSide? keep)
    {
        if (_answered)
        {
            return;
        }

        _answered = true;
        Close();
        _done(keep);
    }
}

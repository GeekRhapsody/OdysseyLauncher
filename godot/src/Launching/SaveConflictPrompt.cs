using System;
using System.Collections.Generic;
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

    private readonly Action<SaveSide?> _done;
    private bool _answered;

    public SaveConflictPrompt(GameDetails game, string player, IReadOnlyList<SaveConflict> conflicts, Action<SaveSide?> done)
        : base("Which save?", new Vector2(860, 0), dimBelow: true, scrolls: false)
    {
        _done = done;
        Subtitle = $"{player}'s save of {game.Title} changed on this computer and on your RomM server since they last synced";
        AddRow("Keep this computer's save", "It goes to your RomM server, and the server's is kept on this computer", activated: () => Answer(SaveSide.Here));
        AddRow("Keep the server's save", "It replaces this computer's, which is kept", activated: () => Answer(SaveSide.Server));
        AddRow("Don't play now", "Nothing changes", activated: () => Answer(null));
        AddNote("Either way, the other one is kept: put it back from the game's options, Saves." +
            (conflicts.Count > 1 ? " Changed on both sides: " + string.Join(", ", conflicts.Select(c => c.Name)) + "." : string.Empty));
        SetHints(Hints);
    }

    public override void GoBack() => Answer(null);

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

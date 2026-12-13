using System;
using System.Collections.Generic;
using System.Linq;
using Launcher.App.Launching;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Boot;

// R2 (ARCHITECTURE.md A5 RomM, "Save sync"): profiles' saves synced with their RomM accounts, as the app shows it.
public partial class Main
{
    /// <summary>
    /// The launch controller's <see cref="LaunchController.SaveConflict"/>: which save to keep, asked of the player.
    /// Before the UI is built (a launch at start-up), this computer's save is kept (the server's kept here), as the push
    /// after the game would do anyway.
    /// </summary>
    private void AskSaveConflict(GameDetails game, IReadOnlyList<SaveConflict> conflicts, Action<SaveSide?> done)
    {
        if (_ui is not { } ui)
        {
            done(SaveSide.Here);
            return;
        }

        var id = conflicts[0].Profile;
        var player = _services!.Config.Settings.Profiles.List.FirstOrDefault(p => p.Id == id)?.Name ?? id;
        ui.Push(new SaveConflictPrompt(game, player, conflicts, done));
    }
}

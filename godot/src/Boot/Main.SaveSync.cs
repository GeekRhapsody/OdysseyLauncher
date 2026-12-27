using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Options;
using Launcher.App.Settings;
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

    /// <summary>The launch controller's <see cref="LaunchController.SavesProblem"/>: a card saying what the push after a game couldn't do.</summary>
    private void ShowSavesProblem(string problem)
    {
        if (_jobs is { } jobs)
        {
            var job = jobs.Jobs.Start(Launcher.App.Settings.RommLink.SavesKind, "Sending your saves to RomM", "saves", null);
            jobs.Jobs.End(job, Launcher.App.Ui.JobState.Failed, $"{problem.TrimEnd('.')}. Nothing was lost: the next sync tries again.");
        }
    }

    /// <summary>The launch controller's <see cref="LaunchController.SavesNote"/>: a card saying what became of saves that did go up.</summary>
    private void ShowSavesNote(string note)
    {
        if (_jobs is { } jobs)
        {
            var job = jobs.Jobs.Start(Launcher.App.Settings.RommLink.SavesKind, "Your saves on RomM", "saves", null);
            jobs.Jobs.End(job, Launcher.App.Ui.JobState.Finished, note);
        }
    }

    /// <summary>A game's savestates are being read for the picker: another Y waits for them.</summary>
    private bool _readingStates;

    /// <summary>
    /// The navigator's <see cref="Launcher.App.Screens.Navigator.StatesRequested"/>: the game's savestates are read on a
    /// worker, then shown in the picker. One chosen starts the game with the emulator that made it.
    /// </summary>
    private void OpenStates(long gameId)
    {
        if (_ui!.IsOpen || _readingStates || _settings is not { } settings || _services!.Config.Settings.Profiles.Current is not { } player)
        {
            return;
        }

        _readingStates = true;
        var (library, sync, config) = (_services.Library, _services.SaveSync, _services.Config);
        _ = Task.Run(async () =>
        {
            GameDetails? game = null;
            GameStates? listed = null;
            try
            {
                game = await library.GetGameAsync(gameId, CancellationToken.None).ConfigureAwait(false);
                listed = game is null ? null : await sync.StatesAsync(game, player, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushError($"Savestates: game {gameId}'s couldn't be read: {e.Message}");
            }

            _queue.Post(() =>
            {
                _readingStates = false;
                if (game is not null && listed is not null && !_ui.IsOpen)
                {
                    _ui.Push(new StatePicker(settings.Ui, sync, config, game, player, listed,
                        state => _navigator!.LaunchState(game with { EmulatorOverride = state.EmulatorId ?? game.EmulatorOverride }, state.Save)));
                }
            });
        });
    }

    /// <summary>
    /// <c>--open=romm-account</c> (the current profile's RomM account, from its edit screen), <c>saves</c> (the Saves page
    /// of the game at <c>--start-index</c> of <c>--start-system</c>, from its options) and <c>save-conflict</c> (the
    /// question before that game's launch, for a made-up conflict: its answer is only logged).
    /// </summary>
    private void OpenSavesForDebug(string target)
    {
        var settings = _settings!;
        if (_services!.Config.Settings.Profiles.Current is not { } profile)
        {
            GD.PushWarning($"--open={target} needs a profile.");
            return;
        }

        if (target == "romm-account")
        {
            settings.Open();
            GetTree().CreateTimer(0).Timeout += () => _ui!.Push(new RommAccountPanel(settings, profile));
            return;
        }

        var (library, queue, system, index) = (_services.Library, settings.Ui.Queue, _options.StartSystem, _options.StartIndex ?? 0);
        _ = Task.Run(async () =>
        {
            GameDetails? game = null;
            if (system is not null && (await library.GetGamesAsync(system, CancellationToken.None).ConfigureAwait(false)).Games is { Count: > 0 } games)
            {
                game = await library.GetGameAsync(games[Math.Clamp(index, 0, games.Count - 1)].GameId, CancellationToken.None).ConfigureAwait(false);
            }

            queue.Post(() =>
            {
                if (game is null)
                {
                    GD.PushWarning($"--open={target} needs --start-system with games in it.");
                }
                else if (target == "saves")
                {
                    // The Saves tab, the focus on it: a nav script's accept goes into it.
                    settings.Options!.ShowGame(game, GameTab.Saves);
                }
                else
                {
                    var now = DateTimeOffset.Now;
                    AskSaveConflict(game, [new SaveConflict(game.Key, profile.Id, Launcher.Core.Launching.Saves.SyncedSaves.Autosave, $"{System.IO.Path.GetFileNameWithoutExtension(game.RelPath)}.srm",
                            now.AddMinutes(-12), now.AddDays(-1).AddHours(-3)) { ServerDevice = "Odyssey Launcher on LIVING-ROOM-PC", ServerCore = "RetroArch: FCEUmm" }],
                        keep => GD.Print($"Save conflict: {(keep is { } side ? $"keep {side}" : "don't play")}."));
                }
            });
        });
    }
}

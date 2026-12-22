using System;
using System.Collections.Generic;
using System.Globalization;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Screens;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Options;

/// <summary>
/// A game's saves with RomM on its Saves page (R2, R3; ARCHITECTURE.md A5 RomM, "Save sync"): where each stands, or why
/// they don't sync, and the copies kept before a sync replaced one or as it sent or brought one, the last five a save.
/// A on a copy puts it back (the save as it is kept first), and the next sync sends it. An emulator game's page
/// (<see cref="RommSavesPanel"/>) and a PC game's (<see cref="GameSavesPanel"/>) show them. Read and done on the thread pool.
/// </summary>
public abstract partial class SyncedSavesPanel : ListPanel
{
    private static readonly CultureInfo Uk = CultureInfo.GetCultureInfo("en-GB");

    protected SyncedSavesPanel(string title, ItemOptions options, GameDetails game, Profile? player)
        : base(title)
    {
        Options = options;
        Game = game;
        Player = player;
    }

    protected ItemOptions Options { get; }

    protected GameDetails Game { get; }

    /// <summary>Whose saves these are: the current profile; null with no profiles, when nothing syncs.</summary>
    protected Profile? Player { get; }

    /// <summary>Reads the page again, as after a copy is put back.</summary>
    protected abstract void Reload();

    /// <summary>The game's saves with RomM for <paramref name="player"/>, and their kept copies. No network; thread pool.</summary>
    protected static async Task<(GameSaveStatus Status, IReadOnlyList<KeptSave> Kept)> ReadSyncAsync(RommSaveSync sync, GameDetails game, Profile? player)
    {
        var status = await sync.StatusAsync(game, player, CancellationToken.None).ConfigureAwait(false);
        IReadOnlyList<KeptSave> kept = player is not { ManageSaves: true } ? [] : await sync.KeptCopiesAsync(game, player, CancellationToken.None).ConfigureAwait(false);
        return (status, kept);
    }

    /// <summary>
    /// Where the saves stand with RomM, in a line, then each save's state, then each savestate's under Savestates (R4,
    /// R5), named as its emulator's menu names its slot.
    /// </summary>
    protected void AddSyncStatus(GameSaveStatus status)
    {
        AddNote(DetailsFormatter.Saves(status, DateTimeOffset.Now), status.State is SaveSyncState.Conflict or SaveSyncState.NotLinked ? UiStyle.Warning : UiStyle.Dim);
        var states = new List<SaveSlotStatus>();
        foreach (var slot in status.Saves)
        {
            if (SyncedStates.IsState(slot.Slot))
            {
                states.Add(slot);
                continue;
            }

            AddRow(slot.Name, State(slot.State), Synced(slot));
        }

        if (states.Count > 0)
        {
            AddSection("Savestates");
        }

        foreach (var state in states)
        {
            AddRow(SyncedStates.MenuName(state.Slot), $"{state.Name} · {State(state.State)}", Synced(state));
        }
    }

    /// <summary>The kept copies, A on one putting it back; left out when the game's saves don't sync and none is kept.</summary>
    protected void AddKeptCopies(GameSaveStatus status, IReadOnlyList<KeptSave> kept)
    {
        if (status.State is SaveSyncState.Off or SaveSyncState.NotSynced && kept.Count == 0)
        {
            return;
        }

        AddSection("Kept copies");
        if (kept.Count == 0)
        {
            AddNote("None yet: a copy is kept whenever a sync changes a save, here or on RomM.");
        }

        foreach (var save in kept)
        {
            var state = SyncedStates.IsState(save.Save.Slot);
            AddNote(state ? $"{save.Save.Name} (savestate, {SyncedStates.MenuName(save.Save.Slot)})" : save.Save.Name, UiStyle.Dim);
            var what = state ? "state" : "save";
            foreach (var copy in save.Copies)
            {
                var captured = copy;
                AddRow(copy.At.ToLocalTime().ToString("d MMMM yyyy, HH:mm", Uk), copy.From == KeptFrom.Here ? $"This computer's {what}" : $"The server's {what}", "Put back",
                    () => AskToRestore(save, captured));
            }
        }
    }

    private static string? Synced(SaveSlotStatus slot) =>
        slot.SyncedAt is { } at ? "Synced " + DetailsFormatter.MidSentence(DetailsFormatter.Relative(at, DateTimeOffset.Now)) : null;

    private static string State(SaveSyncState state) => state switch
    {
        SaveSyncState.UpToDate => "The same here and on RomM",
        SaveSyncState.ToSend => "Changed here: it goes to RomM at the next sync",
        SaveSyncState.ToFetch => "Newer on RomM: it's downloaded before the next launch",
        SaveSyncState.Conflict => "Changed here and on RomM: you'll be asked which to keep before the next launch",
        _ => "Too big to sync, or can't be read",
    };

    private void AskToRestore(KeptSave save, KeptCopy copy) =>
        ConfirmDialog.Ask(Layer, "Put this copy back?",
            $"{save.Save.Name} becomes the copy from {copy.At.ToLocalTime().ToString("d MMMM yyyy, HH:mm", Uk)}. The save as it is now is kept first, and the next sync sends the copy to RomM.",
            "Put it back", "Cancel", yes =>
            {
                if (yes)
                {
                    Restore(save, copy);
                }
            });

    private void Restore(KeptSave save, KeptCopy copy)
    {
        ShowStatus("Putting it back…", UiStyle.Dim);

        // A kept copy is a profile's, so there's a player whenever one is shown.
        var (sync, game, player, queue) = (Options.Settings.Services.SaveSync, Game, Player!, Options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            string? failure = null;
            try
            {
                await sync.RestoreAsync(game, player, save, copy, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException or InvalidOperationException or SaveFileException)
            {
                failure = e.Message;
                GD.PushWarning($"Saves: {save.Save.Name} couldn't be put back: {failure}");
            }

            queue.Post(() =>
            {
                if (!IsInstanceValid(this))
                {
                    return;
                }

                ShowStatus(failure is null ? "Put back. The next sync sends it to RomM." : $"Not put back: {failure}", failure is null ? UiStyle.Good : UiStyle.Bad, failure is null ? 5 : 0);
                Reload();
            });
        });
    }
}

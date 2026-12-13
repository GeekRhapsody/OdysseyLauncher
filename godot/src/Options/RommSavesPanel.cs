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
/// An emulator game's options, Saves (R2; ARCHITECTURE.md A5 RomM, "Save sync"): the current profile's saves of it,
/// where each stands with RomM, and the copies kept before a sync replaced one or as it sent or brought one, the last
/// five a save. A on a copy puts it back (the save as it is kept first), and the next sync sends it. Everything is read
/// and done on the thread pool.
/// </summary>
public sealed partial class RommSavesPanel : ListPanel
{
    private static readonly CultureInfo Uk = CultureInfo.GetCultureInfo("en-GB");

    private readonly ItemOptions _options;
    private readonly GameDetails _game;
    private readonly Profile _profile;
    private int _generation;

    public RommSavesPanel(ItemOptions options, GameDetails game, Profile profile)
        : base("Saves")
    {
        _options = options;
        _game = game;
        _profile = profile;
        Subtitle = $"{game.Title}: {profile.Name}'s saves, and the copies kept of them";
        AddNote("Reading…");
        SetHints(CommonHints.ChooseBack);
        Reload();
    }

    private void Reload()
    {
        var generation = ++_generation;
        var (sync, game, profile, queue) = (_options.Settings.Services.SaveSync, _game, _profile, _options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            try
            {
                var status = await sync.StatusAsync(game, profile, CancellationToken.None).ConfigureAwait(false);
                var kept = await sync.KeptCopiesAsync(game, profile, CancellationToken.None).ConfigureAwait(false);
                queue.Post(() =>
                {
                    if (generation == _generation && IsInstanceValid(this))
                    {
                        Build(status, kept);
                    }
                });
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException or Microsoft.Data.Sqlite.SqliteException)
            {
                GD.PushWarning($"Saves: {game.Title}'s couldn't be read: {e.Message}");
                queue.Post(() => ShowStatus($"They couldn't be read: {e.Message}", UiStyle.Bad, 0));
            }
        });
    }

    private void Build(GameSaveStatus status, IReadOnlyList<KeptSave> kept)
    {
        ClearRows(out var focused);
        AddNote(DetailsFormatter.Saves(status, DateTimeOffset.Now), status.State is SaveSyncState.Conflict or SaveSyncState.NotLinked ? UiStyle.Warning : UiStyle.Dim);
        foreach (var slot in status.Saves)
        {
            AddRow(slot.Name, State(slot.State), slot.SyncedAt is { } at ? "Synced " + DetailsFormatter.MidSentence(DetailsFormatter.Relative(at, DateTimeOffset.Now)) : null);
        }

        AddSection("Kept copies");
        if (kept.Count == 0)
        {
            AddNote("None yet: a copy is kept each time a sync sends a save, brings one, or replaces one, on either side.");
        }

        foreach (var save in kept)
        {
            AddNote(save.Save.Name, UiStyle.Dim);
            foreach (var copy in save.Copies)
            {
                var captured = copy;
                AddRow(copy.At.ToLocalTime().ToString("d MMMM yyyy, HH:mm", Uk), copy.From == KeptFrom.Here ? "This computer's save" : "The server's save", "Put back",
                    () => AskToRestore(save, captured));
            }
        }

        FocusRow(Math.Max(focused, 0));
    }

    private static string State(SaveSyncState state) => state switch
    {
        SaveSyncState.UpToDate => "The same here and on RomM",
        SaveSyncState.ToSend => "Changed here: it goes to RomM at the next sync",
        SaveSyncState.ToFetch => "Newer on RomM: it comes before the next launch",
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
        var (sync, game, profile, queue) = (_options.Settings.Services.SaveSync, _game, _profile, _options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            string? failure = null;
            try
            {
                await sync.RestoreAsync(game, profile, save, copy, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException or InvalidOperationException)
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

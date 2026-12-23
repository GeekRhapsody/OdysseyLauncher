using System;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Library;

namespace Launcher.App.Options;

/// <summary>
/// An emulator game's options, Saves (R2, R4, R5; ARCHITECTURE.md A5 RomM, "Save sync"): the current profile's saves and states of it,
/// where each stands with RomM, and their kept copies, which A puts back (<see cref="SyncedSavesPanel"/>).
/// </summary>
public sealed partial class RommSavesPanel : SyncedSavesPanel
{
    private int _generation;

    public RommSavesPanel(ItemOptions options, GameDetails game, Profile profile)
        : base("Saves", options, game, profile)
    {
        Subtitle = $"{game.Title}: {profile.Name}'s saves and savestates, and the copies kept of them";
        AddNote("Reading…");
        SetHints(CommonHints.ChooseBack);
        Reload();
    }

    protected override void Reload()
    {
        var generation = ++_generation;
        var (sync, game, profile, queue) = (Options.Settings.Services.SaveSync, Game, Player, Options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            try
            {
                var (status, kept) = await ReadSyncAsync(sync, game, profile).ConfigureAwait(false);
                queue.Post(() =>
                {
                    if (generation == _generation && IsInstanceValid(this))
                    {
                        ClearRows(out var focused);
                        AddSyncStatus(status);
                        AddKeptCopies(status, kept);
                        FocusRow(focused); // None had it: the focus is on the tab, and stays there.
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
}

using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Options;

// "Save to RomM" (2026-12-09, one row from 2026-12-10, A5 RomM "Saving to RomM"): shown only while the RomM server is
// online, it sends what the launcher shows for the game (its title, metadata, cover and manual) to the ROM it is there,
// adding a game with no file to its system's platform when the server doesn't have it.
public sealed partial class GameOptionsPanel
{
    private Label _rommSection = null!;
    private SettingRow _rommSave = null!;
    private RommSaveTarget? _rommTarget;
    private bool _rommSaving;

    private void AddRommRows()
    {
        _rommSection = AddSection("RomM");
        _rommSave = AddRow("Save to RomM", activated: SaveToRomm);
        if (_options.Settings.Romm is { } romm)
        {
            romm.Changed += OnRommChanged;
        }
    }

    private void RemoveRommHandlers()
    {
        if (_options.Settings.Romm is { } romm)
        {
            romm.Changed -= OnRommChanged;
        }
    }

    /// <summary>Main thread: the server came online or went, so the rows show or hide.</summary>
    private void OnRommChanged() => Reload();

    private bool RommOnline => _options.Settings.Romm?.Status.State == RommState.Online;

    /// <summary>
    /// Off the main thread, in a reload: where a save would go, from the catalogue; null while the server isn't online
    /// (<paramref name="romm"/> null), and when the catalogue can't be read, which leaves the rest of the panel as it is.
    /// </summary>
    private static async Task<RommSaveTarget?> ReadRommTargetAsync(RommLink? romm, GameKey key)
    {
        if (romm is null)
        {
            return null;
        }

        try
        {
            return await romm.Service.DescribeSaveAsync(key, CancellationToken.None).ConfigureAwait(false);
        }
        catch (Exception e)
        {
            GD.PushWarning($"RomM: couldn't read where {key.SystemId}/{key.PathKey} would be saved: {e.Message}");
            return null;
        }
    }

    private void ShowRomm()
    {
        var shown = RommOnline && _rommTarget is not null;
        _rommSection.Visible = _rommSave.Visible = shown;
        if (!shown)
        {
            return;
        }

        var target = _rommTarget!;
        var onto = target.Problem
            ?? (target.RomId is not null
                ? target.RomName is { } name ? $"Onto '{name}' on your RomM server" : "Onto its game on your RomM server"
                : $"Adds it to RomM's {target.Platform?.Name ?? target.Platform?.Slug} platform, with no file");
        _rommSave.Detail = target.Problem ?? $"{onto} · its details, cover and manual";
        _rommSave.DetailColour = target.Problem is null ? UiStyle.Dim : UiStyle.Warning;
        _rommSave.Value = _rommSaving ? "Saving" : null;
    }

    private void SaveToRomm()
    {
        if (_rommSaving || _options.Settings.Romm is not { Status.State: RommState.Online } romm)
        {
            return;
        }

        if (_rommTarget?.Problem is { } problem)
        {
            ShowStatus(problem, UiStyle.Warning, 5);
            return;
        }

        _rommSaving = true;
        ShowRomm();
        ShowStatus("Saving it to RomM…", UiStyle.Dim);
        var (key, title, queue) = (_game.Key, _game.Title, _options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            string message;
            var saved = false;
            try
            {
                var outcome = await romm.Service.SaveAsync(key, CancellationToken.None).ConfigureAwait(false);
                message = Describe(outcome);
                saved = true;
            }
            catch (Exception e)
            {
                GD.PushWarning($"RomM: couldn't save {title}: {e.Message}");
                message = $"Not saved: {e.Message}";
            }

            queue.Post(() =>
            {
                // The catalogue takes the change (and a game the save added) from the server, as a sync does.
                if (saved)
                {
                    romm.Sync();
                }

                if (!IsInstanceValid(this))
                {
                    return;
                }

                _rommSaving = false;
                ShowStatus(message, saved ? UiStyle.Good : UiStyle.Bad, 8);
                Reload();
            });
        });
    }

    private static string Describe(RommSaveOutcome outcome)
    {
        var saved = outcome.Fields.Concat(outcome.Media.Select(MediaName));
        var left = outcome.FieldsLeft.Concat(outcome.MediaLeft.Select(MediaName)).ToList();
        var text = (outcome.Added ? "Added to RomM, with no file, and saved its " : "Saved its ") + List(saved) + ".";
        return left.Count == 0 ? text : $"{text} RomM doesn't take its {List(left)} from apps: it gets those from its own scrapers.";
    }

    private static string MediaName(string kind) => GameMediaPanel.SlotName(kind).ToLowerInvariant();

    private static string List(IEnumerable<string> items)
    {
        var list = items.ToList();
        return list.Count < 2 ? string.Concat(list) : string.Join(", ", list.Take(list.Count - 1)) + " and " + list[^1];
    }
}

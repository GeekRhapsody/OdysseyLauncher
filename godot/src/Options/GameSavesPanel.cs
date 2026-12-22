using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Files;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.App.Options;

/// <summary>
/// A PC game's options, Saves (2026-12-03, A5 Profiles, "PC games"): where it keeps its saves, so each profile has its
/// own, and whose rule says so: the player's own folders or files, the entry of Ludusavi's list they chose or that
/// matched, or why they're shared. The player adds and removes their own, chooses an entry (or none, or matching again),
/// and says Steam Cloud is off for a Steam Cloud game. Then, from R3, the current profile's saves of it with RomM, or why
/// they don't sync, and their kept copies (<see cref="SyncedSavesPanel"/>). Everything is read and saved on the thread pool.
/// </summary>
public sealed partial class GameSavesPanel : SyncedSavesPanel
{
    private const int Choices = 12;

    private GameSaveSettings _settings = GameSaveSettings.None;
    private List<FoundFolder> _found = [];
    private GameSaveStatus _sync = new(SaveSyncState.Off, null, null, []);
    private IReadOnlyList<KeptSave> _kept = [];
    private int _generation;

    public GameSavesPanel(ItemOptions options, GameDetails game)
        : base("Saves", options, game, options.Settings.Services.Config.Settings.Profiles.Current)
    {
        Subtitle = $"{game.Title}: where it keeps its saves, so each profile has its own";
        AddNote("Reading…");
        SetHints(CommonHints.ChooseBack);
        Reload();
    }

    private PcSaves Saves => Options.Settings.Services.PcSaves;

    /// <summary>Reads the game's settings, its rule and its saves with RomM again, off the main thread, then rebuilds the rows.</summary>
    protected override void Reload()
    {
        var generation = ++_generation;
        var (saves, sync, game, player, queue) = (Saves, Options.Settings.Services.SaveSync, Game, Player, Options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            try
            {
                var settings = await saves.SettingsAsync(game.Key, CancellationToken.None).ConfigureAwait(false);
                var rule = await saves.RuleAsync(game, CancellationToken.None).ConfigureAwait(false);
                var found = await saves.FoundAsync(game.Key, CancellationToken.None).ConfigureAwait(false);
                var (status, kept) = await ReadSyncAsync(sync, game, player).ConfigureAwait(false);
                queue.Post(() =>
                {
                    if (generation == _generation && IsInstanceValid(this))
                    {
                        (_settings, _found, _sync, _kept) = (settings, found, status, kept);
                        Build(rule);
                    }
                });
            }
            catch (Exception e)
            {
                GD.PushWarning($"Saves: couldn't read {game.Key.SystemId}/{game.Key.PathKey}'s save locations: {e.Message}");
            }
        });
    }

    private void Build(SaveRule rule)
    {
        ClearRows(out var focused);
        AddSection("Now");
        if (Player is { ManageSaves: false })
        {
            AddNote($"The launcher doesn't manage {Player.Name}'s saves, so what's here is only for the other profiles.", UiStyle.Warning);
        }

        AddNote(rule.Swaps
            ? (rule.Own ? "Your save locations below are swapped between profiles." : $"Ludusavi's list knows it as {rule.Entry}: its save locations below are swapped between profiles.")
            : rule.Entry is { } entry ? $"Shared between profiles. Ludusavi's list knows it as {entry}, but: {rule.Shared}"
            : $"Shared between profiles. {rule.Shared}", rule.Swaps ? UiStyle.Good : UiStyle.Warning);
        foreach (var location in rule.Locations)
        {
            var path = $"{location.Root}{System.IO.Path.DirectorySeparatorChar}{location.Pattern.Replace('/', System.IO.Path.DirectorySeparatorChar)}";
            var cloud = rule.EmulatorCloud is { } c && c.Root == location.Root && c.Pattern == location.Pattern;
            AddNote(cloud ? $"{path} (its Steam emulator's cloud folder, added for you: the game takes saves back from it)" : path);
        }

        AddSection("With RomM");
        AddSyncStatus(_sync);

        if (_found.Count > 0 && !rule.Swaps)
        {
            AddSection("Found while you played");
            var profiles = Options.Settings.Services.Config.Settings.Profiles.List;
            foreach (var found in _found)
            {
                var player = profiles.FirstOrDefault(p => p.Id == found.Profile)?.Name ?? found.Profile;
                AddRow(found.Path, found.IsFile
                        ? $"Written while {player} played: it's {player}'s"
                        : $"{found.Files} file{(found.Files == 1 ? string.Empty : "s")} written while {player} played: what's in it now is {player}'s",
                    "Use it", () => UseFound(found));
            }
        }

        AddSection("Yours");
        foreach (var path in _settings.OwnPaths)
        {
            AddRow(path, "Used instead of Ludusavi's list", "Remove", () => Save(_settings with { OwnPaths = [.. _settings.OwnPaths.Where(p => p != path)] }, "Removed."));
        }

        AddRow("Add a save folder", "Every file in it is the game's saves", null, () => Pick(PickerMode.Folder));
        AddRow("Add a save file", null, null, () => Pick(PickerMode.File));

        AddSection("Ludusavi's list");
        AddRow("Choose its entry", _settings.ChosenEntry switch
        {
            _ when rule.Own => "Not used while you give save locations above",
            null when rule.Entry is { } matched => $"Matched: {matched} (by its Steam app id or its title)",
            null => "Not matched: Ludusavi's list doesn't seem to have it. Search it yourself here",
            "" => "None: its saves are shared unless you give them above",
            var chosen => $"You chose {chosen}",
        }, null, ChooseEntry);
        if (rule.Shared?.Contains("Steam Cloud", StringComparison.Ordinal) == true || _settings.SteamCloudOff)
        {
            var row = AddRow("Steam Cloud is off for this game", "Turn it off in Steam first (the game's Properties, General): Steam Cloud would bring back the last player's saves",
                null, () => Save(_settings with { SteamCloudOff = !_settings.SteamCloudOff }, "Saved."));
            row.Switch = _settings.SteamCloudOff;
        }

        AddKeptCopies(_sync, _kept);
        FocusRow(focused);
    }

    private void Save(GameSaveSettings settings, string saved)
    {
        ShowStatus("Saving…", UiStyle.Dim);
        var (saves, key, queue) = (Saves, Game.Key, Options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            try
            {
                await saves.SetSettingsAsync(key, settings, CancellationToken.None).ConfigureAwait(false);
                queue.Post(() =>
                {
                    if (IsInstanceValid(this))
                    {
                        ShowStatus(saved, UiStyle.Good, 3);
                        Reload();
                    }
                });
            }
            catch (Exception e)
            {
                GD.PushError($"Saves: couldn't save {key.SystemId}/{key.PathKey}'s save locations: {e}");
                queue.Post(() => ShowStatus($"Not saved: {e.Message}", UiStyle.Warning, 5));
            }
        });
    }

    private void UseFound(FoundFolder found)
    {
        ShowStatus("Saving…", UiStyle.Dim);
        var (saves, key, queue) = (Saves, Game.Key, Options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            try
            {
                await saves.UseFoundAsync(key, found, CancellationToken.None).ConfigureAwait(false);
                queue.Post(() =>
                {
                    if (IsInstanceValid(this))
                    {
                        ShowStatus(found.IsFile ? "It's this game's save file now." : "It's this game's save folder now.", UiStyle.Good, 3);
                        Reload();
                    }
                });
            }
            catch (Exception e)
            {
                GD.PushError($"Saves: couldn't use {found.Path} for {key.SystemId}/{key.PathKey}: {e}");
                queue.Post(() => ShowStatus($"Not saved: {e.Message}", UiStyle.Warning, 5));
            }
        });
    }

    private void Pick(PickerMode mode) =>
        FilePicker.Open(Options.Ui, new PickerRequest(
            mode == PickerMode.Folder ? "Choose its save folder" : "Choose its save file",
            mode,
            PickerUses.SaveLocation,
            path => Save(_settings with { OwnPaths = [.. _settings.OwnPaths, SavePaths.Placeholderise(path, mode == PickerMode.Folder, SaveRoots.Current())] }, "Added."),
            Subtitle: mode == PickerMode.Folder ? "Open the folder the game saves in, then press X or choose Use this folder" : null,
            ShowHidden: true));

    /// <summary>Asks for a title, then offers Ludusavi's entries most like it, with none and matching again.</summary>
    private void ChooseEntry() =>
        OnScreenKeyboard.Open(Layer, new KeyboardRequest("Search Ludusavi's list", Game.Title, term =>
        {
            ShowStatus("Searching…", UiStyle.Dim);
            var (manifest, queue) = (Options.Settings.Services.SaveManifest, Options.Ui.Queue);
            _ = Task.Run(() =>
            {
                var norm = TitleMatcher.Normalise(term);
                var found = manifest.Titles()
                    .Select(t => (t.Title, Score: TitleMatcher.SimilarityOfNormalised(norm, t.Norm)))
                    .OrderByDescending(t => t.Score)
                    .Take(Choices)
                    .ToList();
                queue.Post(() => OfferEntries(found));
            });
        }, Placeholder: "The game's title"));

    private void OfferEntries(List<(string Title, double Score)> found)
    {
        if (!IsInstanceValid(this))
        {
            return;
        }

        ShowStatus(null);
        List<Choice> choices =
        [
            new("*auto", "Match it again", "By its Steam app id or its title"),
            new("*none", "None", "Its saves are shared unless you give them yourself"),
            .. found.Select(f => new Choice(f.Title, f.Title, $"{f.Score:P0} like your search")),
        ];
        Layer.Push(new ChoicePanel("Ludusavi's entry", found.Count == 0 ? "Ludusavi's list isn't downloaded yet" : null, choices,
            _settings.ChosenEntry switch { null => "*auto", "" => "*none", var chosen => chosen },
            choice => Save(_settings with { ChosenEntry = choice.Id switch { "*auto" => null, "*none" => string.Empty, var title => title } }, "Saved.")));
    }
}

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Files;

namespace Launcher.App.Settings;

/// <summary>
/// Settings, Library, Profiles (2026-12-03, A5 Profiles): the players who share the launcher, each with their own saves,
/// favourites and play history, and the folder their saves go in. With none, nothing changes. The first profile made
/// gets the favourites and play history there were; removing the last gives them back. The power menu switches profile.
/// </summary>
public sealed partial class ProfilesPage : ListPanel
{
    private readonly SettingsController _settings;

    public ProfilesPage(SettingsController settings)
        : base("Profiles")
    {
        _settings = settings;
        Subtitle = "Each player's saves, favourites and play history";
        Build();
        SetHints(CommonHints.ChooseBack);
        _settings.ConfigApplied += Rebuild;
    }

    public override void OnClosed() => _settings.ConfigApplied -= Rebuild;

    private ProfileSettings Profiles => _settings.Services.Config.Settings.Profiles;

    private string SaveRoot => Profiles.SaveRootOf(_settings.Services.Paths.DataDir);

    private void Rebuild(AppConfig config)
    {
        ClearRows(out var focused);
        Build();
        FocusRow(focused);
    }

    private void Build()
    {
        var profiles = Profiles;
        AddSection("Players");
        foreach (var profile in profiles.List)
        {
            var current = profile == profiles.Current;
            var row = AddRow(profile.Name, current ? "Playing now" : "A: play as them, rename or remove", current ? "Current" : null,
                () => ChooseAction(profile));
            row.ValueColour = UiStyle.Good;
        }

        AddRow("Add a profile", profiles.List.Count == 0 ? "The first one gets the favourites and play history there are now" : null, null, Add);

        AddSection("Saves");
        AddRow("Save folder", profiles.SaveRoot is null ? $"{SaveRoot}, the default" : SaveRoot, "Change", ChooseSaveRoot);
        var manifest = AddRow("PC games' save locations", "Reading…", "Check now", () => _settings.Jobs.UpdateSaveManifest());
        ShowManifest(manifest);
        AddNote(profiles.List.Count == 0
            ? "With no profiles, each emulator keeps its saves where it always has."
            : $"Each profile's saves are in a folder of its own, a folder per system in it: {Path.Combine(SaveRoot, profiles.List[0].Id, "snes")}. " +
              "Games that save into their own files (PC and DOS games, disk images) share their saves.");
    }

    private void ChooseAction(Profile profile)
    {
        List<Choice> choices = [new("rename", "Rename", "Its saves stay where they are")];
        if (profile != Profiles.Current)
        {
            choices.Insert(0, new Choice("play", $"Play as {profile.Name}", "Their favourites, play history and saves"));
        }

        choices.Add(new Choice("remove", "Remove", "Their saves stay in the save folder"));
        Layer.Push(new ChoicePanel(profile.Name, null, choices, null, choice =>
        {
            switch (choice.Id)
            {
                case "play":
                    _settings.SwitchProfile(this, profile);
                    break;
                case "rename":
                    AskName(profile.Name, name => _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["profiles", profile.Id, "name"], name)], "Renamed."));
                    break;
                default:
                    Remove(profile);
                    break;
            }
        }));
    }

    private void Add() => AskName(string.Empty, name =>
    {
        var profiles = Profiles;
        var id = profiles.NewId(name);
        var first = profiles.List.Count == 0;
        List<ConfigEdit> edits = [new(ConfigFileKind.Settings, ["profiles", id, "name"], name)];
        if (first)
        {
            edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], id));
        }

        // The first profile is given what there was before profiles, so nobody's favourites go missing.
        if (first)
        {
            SaveMoving(edits, $"{name} added. Copying the saves there are into their profile…", string.Empty, id,
                () => _settings.Jobs.CopySavesInto(new Profile(id, name)));
        }
        else
        {
            _settings.Save(this, edits, $"{name} added.");
        }
    });

    private void Remove(Profile profile)
    {
        var profiles = Profiles;
        var last = profiles.List.Count == 1;
        var message = last
            ? $"Their saves stay in {Path.Combine(SaveRoot, profile.Id)}. With no profiles, emulators go back to their own save folders, and the favourites and play history become everyone's again."
            : $"Their saves stay in {Path.Combine(SaveRoot, profile.Id)}, and their favourites and play history stay in the library: a profile named the same gets them back.";
        ConfirmDialog.Ask(Layer, $"Remove {profile.Name}?", message, "Remove", "Keep", yes =>
        {
            if (!yes)
            {
                return;
            }

            List<ConfigEdit> edits = [new(ConfigFileKind.Settings, ["profiles", profile.Id, "name"], null)];
            if (profile == profiles.Current)
            {
                var next = profiles.List.FirstOrDefault(p => p != profile);
                edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], next?.Id));
            }

            if (last)
            {
                SaveMoving(edits, $"{profile.Name} removed.", profile.Id, string.Empty);
            }
            else
            {
                _settings.Save(this, edits, $"{profile.Name} removed.");
            }
        }, destructive: true);
    }

    /// <summary>
    /// Saves <paramref name="edits"/>, which turn profiles on or off, giving the favourites and play history of
    /// <paramref name="from"/> to <paramref name="to"/> first, so the lists read once the config applies find them.
    /// They're given back if the save fails; <paramref name="then"/> runs once it's saved and applied.
    /// </summary>
    private void SaveMoving(List<ConfigEdit> edits, string saved, string from, string to, Action? then = null)
    {
        ShowStatus("Saving…", UiStyle.Dim);
        var writer = _settings.Writer();
        var library = _settings.Services.Library;
        _ = Task.Run(async () =>
        {
            ConfigSaveResult result;
            try
            {
                await library.MoveUserDataAsync(from, to, CancellationToken.None).ConfigureAwait(false);
                result = SettingsController.Write(writer, edits);
                if (!result.Saved)
                {
                    await library.MoveUserDataAsync(to, from, CancellationToken.None).ConfigureAwait(false);
                }
            }
            catch (Exception e)
            {
                GD.PushError($"Profiles: the favourites and play history couldn't be moved: {e.Message}");
                result = new ConfigSaveResult($"The favourites and play history couldn't be moved: {e.Message}", [], null, null);
            }

            _settings.Ui.Queue.Post(() => _settings.Apply(this, edits, result, saved, then is null ? null : _ => then()));
        });
    }

    /// <summary>The local copy of Ludusavi's manifest, read on the thread pool: its games and when it was checked.</summary>
    private void ShowManifest(SettingRow row)
    {
        var services = _settings.Services;
        var queue = _settings.Ui.Queue;
        _ = Task.Run(() =>
        {
            var info = services.SaveManifest.Info;
            var text = info is null
                ? "Ludusavi's list isn't downloaded yet: it is the first time a PC game is launched with profiles. From PCGamingWiki."
                : $"{info.Games:N0} games in Ludusavi's list (from PCGamingWiki), checked {info.Checked.LocalDateTime:d}. A game it doesn't have shares its saves until you give its save folder (X on the game).";
            queue.Post(() =>
            {
                if (IsInstanceValid(row))
                {
                    row.Detail = text;
                }
            });
        });
    }

    private void ChooseSaveRoot()
    {
        FilePicker.Open(_settings.Ui, new PickerRequest(
            "Choose the save folder",
            PickerMode.Folder,
            PickerUses.SaveRoot,
            folder => _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["profiles", "save_root"], ConfigWriter.PathValue(folder))],
                "Save folder saved. Saves already made stay where they are.", check: () => ConfigInput.CheckFolder(folder)),
            Start: SaveRoot,
            Subtitle: "Each profile gets a folder in it, then press X or choose Use this folder"));
    }

    private void AskName(string text, Action<string> done) =>
        OnScreenKeyboard.Open(Layer, new KeyboardRequest(
            "Profile name",
            text,
            value => done(value.Trim()),
            Placeholder: "Who's playing?",
            Validate: value => string.IsNullOrWhiteSpace(value) ? "Type a name." : null));
}

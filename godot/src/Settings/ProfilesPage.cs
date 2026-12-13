using System;
using System.Collections.Generic;
using System.IO;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Files;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>
/// Settings, Library, Profiles (2026-12-03, A5 Profiles): the players who share the launcher, each with their own saves,
/// favourites and play history, and the folder their saves go in. With none, nothing changes. The first profile made
/// gets the favourites and play history there were; removing the last gives them back. The power menu's picker switches
/// profile. Each row shows the profile's avatar (P1), loaded off the main thread.
/// </summary>
public sealed partial class ProfilesPage : ListPanel
{
    private static readonly Vector2 AvatarSize = new(44, 44);

    private readonly SettingsController _settings;
    private readonly AvatarLoader _avatars;

    public ProfilesPage(SettingsController settings)
        : base("Profiles")
    {
        _settings = settings;
        _avatars = new AvatarLoader(settings.Ui.Queue, settings.Services.Paths.DataDir);
        Subtitle = "Each player's saves, favourites and play history";
        Build();
        SetHints(CommonHints.ChooseBack);
        _settings.ConfigApplied += Rebuild;
    }

    public override void OnClosed()
    {
        _settings.ConfigApplied -= Rebuild;
        _avatars.Clear();
    }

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
        var rows = new List<(Profile Profile, SettingRow Row)>();
        foreach (var profile in profiles.List)
        {
            var current = profile == profiles.Current;
            var row = AddRow(profile.Name, current ? "Playing now" : "A: play as them, change their avatar, rename or remove", current ? "Current" : null,
                () => ProfileEditor.Open(_settings, this, profile));
            row.ValueColour = UiStyle.Good;
            row.ShowPicture(AvatarSize);
            rows.Add((profile, row));
        }

        _avatars.Load(rows, static (row, texture) => row.SetPicture(texture));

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

    /// <summary>A profile's name, then its avatar (P1).</summary>
    private void Add() => ProfileEditor.AskName(Layer, string.Empty, name =>
    {
        var profiles = Profiles;
        if (profiles.List.Count > 0)
        {
            _settings.AddProfile(this, name, profile => Layer.Push(new AvatarChooser(_settings, profile)));
            return;
        }

        // The first profile is given what there was before profiles, so nobody's favourites go missing.
        var id = profiles.NewId(name);
        var profile = new Profile(id, name, Avatars.NextFree(profiles, id));
        List<ConfigEdit> edits =
        [
            new(ConfigFileKind.Settings, ["profiles", id, "name"], name),
            new(ConfigFileKind.Settings, ["profiles", id, "avatar"], profile.Avatar),
            new(ConfigFileKind.Settings, ["profiles", "current"], id),
        ];
        ProfileEditor.SaveMoving(_settings, this, edits, $"{name} added. Copying the saves there are into their profile…", string.Empty, id, () =>
        {
            _settings.Jobs.CopySavesInto(profile);
            Layer.Push(new AvatarChooser(_settings, profile));
        });
    });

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
}

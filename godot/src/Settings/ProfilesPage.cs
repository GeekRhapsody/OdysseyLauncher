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
/// profile. Each row shows the profile's avatar (P1), loaded off the main thread. A User (P2) sees every player, but opens
/// only its own row, adds only Users, and has no start-up picker, save folder or save locations to change; the first
/// profile is an Admin, which sets its PIN as it's made.
/// </summary>
public sealed partial class ProfilesPage : ListPanel
{
    private static readonly Vector2 AvatarSize = new(44, 44);

    /// <summary><c>[profiles] start_picker</c>'s values, in <see cref="StartPicker"/>'s order (2026-12-14, A5 Profiles, "The start-up picker").</summary>
    private static readonly Choice[] StartPickerChoices =
    [
        new("admin", "Only after an Admin", "When the last player was an Admin, so their PIN is asked before their launcher opens"),
        new("never", "Never", "The last player's launcher opens straight away, an Admin's too, without asking their PIN"),
        new("always", "Always", "Whoever played last, everyone chooses who's playing when the launcher starts"),
    ];

    private readonly SettingsController _settings;
    private readonly AvatarLoader _avatars;

    public ProfilesPage(SettingsController settings)
        : base("Profiles")
    {
        _settings = settings;
        _avatars = new AvatarLoader(settings.Ui.Queue, settings.Services.Paths.DataDir);
        Subtitle = "Each player's saves, favourites and play history";
        Build();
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
        var rules = profiles.Rules;
        var startUp = rules.Allows(AdminRight.Settings) && profiles.List.Count > 0;
        SetHints(startUp ? CommonHints.ChooseChangeBack : CommonHints.ChooseBack);
        AddSection("Players");
        var rows = new List<(Profile Profile, SettingRow Row)>();
        foreach (var profile in profiles.List)
        {
            var current = profile == profiles.Current;
            var role = ProfileEditor.RoleText(profile.Role);
            var opens = rules.IsAdmin || current;
            var detail = current ? $"{role} · Playing now" : rules.IsAdmin ? $"{role} · A: play as them, change their avatar, rename or remove" : role;
            var row = AddRow(profile.Name, detail, current ? "Current" : null, opens ? () => ProfileEditor.Open(_settings, this, profile) : null);
            row.ValueColour = UiStyle.Good;
            row.ShowPicture(AvatarSize);
            rows.Add((profile, row));
        }

        _avatars.Load(rows, static (row, texture) => row.SetPicture(texture));

        AddRow("Add a profile", profiles.List.Count == 0 ? "The first one is an Admin with a PIN, and gets the favourites and play history there are now" : null, null, Add);
        if (!rules.Allows(AdminRight.Settings))
        {
            return;
        }

        if (startUp)
        {
            AddSection("Start-up");
            var picker = AddRow("Profile picker at start-up", "Whether the launcher opens by asking who's playing", StartPickerChoices[(int)profiles.StartPicker].Title, ChooseStartPicker);
            picker.Adjuster = direction => InterfacePage.Step(StartPickerChoices, (int)Profiles.StartPicker, direction, SaveStartPicker);
        }

        AddSection("Saves");
        AddRow("Save folder", profiles.SaveRoot is null ? $"{SaveRoot}, the default" : SaveRoot, "Change", ChooseSaveRoot);
        var manifest = AddRow("PC games' save locations", "Reading…", "Check now", () => _settings.Jobs.UpdateSaveManifest());
        ShowManifest(manifest);
        AddNote(profiles.List.Count == 0
            ? "With no profiles, each emulator keeps its saves where it always has."
            : $"Each profile's saves are in a folder of its own, a folder per system in it: {Path.Combine(SaveRoot, profiles.List[0].Id, "snes")}. " +
              "Games that save into their own files (PC and DOS games, disk images) share their saves.");
    }

    /// <summary>A profile's name, its role and an Admin's PIN, then its avatar (P1, P2).</summary>
    private void Add()
    {
        if (Profiles.List.Count > 0)
        {
            ProfileEditor.Add(_settings, this);
            return;
        }

        ProfileEditor.AskName(Layer, string.Empty, name => PinPad.Choose(_settings.Ui, new Profile(string.Empty, name),
            "The first profile is an Admin: its PIN is asked when someone switches to it", hash => AddFirst(name, hash)));
    }

    /// <summary>The first profile, an Admin with its PIN (P2), is given what there was before profiles, so nobody's favourites go missing.</summary>
    private void AddFirst(string name, string pinHash)
    {
        var profiles = Profiles;
        var id = profiles.NewId(name);
        var profile = new Profile(id, name, Avatars.NextFree(profiles, id), ProfileRole.Admin);
        var edits = SettingsController.NewProfileEdits(profile, pinHash);
        edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], id));
        ProfileEditor.SaveMoving(_settings, this, edits, $"{name} added. Copying the saves there are into their profile…", string.Empty, id, () =>
        {
            _settings.Jobs.CopySavesInto(profile);
            Layer.Push(new AvatarChooser(_settings, profile));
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

    private void ChooseStartPicker() =>
        Layer.Push(new ChoicePanel("Profile picker at start-up", "Used the next time the launcher starts", StartPickerChoices,
            DisplayNames.Name(Profiles.StartPicker), SaveStartPicker));

    private void SaveStartPicker(Choice choice) =>
        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["profiles", "start_picker"], choice.Id)], $"Profile picker at start-up: {choice.Title}.");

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

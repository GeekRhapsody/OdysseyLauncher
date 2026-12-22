using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>
/// The setup (P4, A5 Profiles, "The setup"): shown whenever there's no profile (a first start, or the first after an
/// upgrade from before profiles were required), in four steps, each showing the setting as it is, so an upgrade just
/// goes on: the ROMs folder, the emulators' folders (optional), the first profile (an Admin, its PIN optional), and the
/// RomM server with one sign-in (optional). Pinned, as the start-up picker is: Back goes to the step before, View is the
/// power menu (to quit); nothing else closes it but Finish. The library isn't scanned while it's open (its ROMs folder
/// may change), so Finish hands the profile, and whether the folder changed, to the app, which scans, then copies the
/// emulators' saves into the profile.
/// </summary>
public sealed partial class SetupWizard : ListPanel
{
    private const int Steps = 4;
    private static readonly Hint[] FirstHints = [new("Choose", Prompt.Accept), new("Power", Prompt.Power)];
    private static readonly Hint[] Hints = [new("Choose", Prompt.Accept), new("Back", Prompt.Back), new("Power", Prompt.Power)];

    private readonly SettingsController _settings;
    private readonly Action _power;
    private readonly Action<Profile, bool> _finished;
    private int _step;
    private int _generation;
    private bool _romRootChanged;

    /// <summary>What a worker found for the step shown: the systems with a folder, or the emulators found.</summary>
    private string? _found;

    private static readonly Vector2 PictureSize = new(44, 44);

    /// <summary>The first profile's name, picture (the first built-in, until another is chosen) and PIN hash, until it's made.</summary>
    private string? _name;
    private string _avatar = Avatars.BuiltIn[0];
    private string? _pinHash;
    private bool _manageSaves = true;
    private readonly AvatarLoader _avatars;
    private SettingRow? _pictureRow;

    /// <summary>The profile the setup made, once it's saved.</summary>
    private string? _profileId;

    /// <param name="power">View: the power menu, without its profile picker.</param>
    /// <param name="finished">Finish: the profile made, and whether the ROMs folder changed. The wizard has closed by then.</param>
    public SetupWizard(SettingsController settings, Action power, Action<Profile, bool> finished)
        : base("Welcome to Odyssey Launcher", dimBelow: true)
    {
        _settings = settings;
        _power = power;
        _finished = finished;
        _avatars = new AvatarLoader(settings.Ui.Queue, settings.Services.Paths.DataDir);
        _settings.ConfigApplied += OnConfigApplied;
        if (_settings.Romm is { } romm)
        {
            romm.Changed += OnRommChanged;
        }

        Build();
    }

    public override bool Pinned => true;

    public override bool Handle(NavCommand command)
    {
        if (command != NavCommand.Power)
        {
            return false;
        }

        _power();
        return true;
    }

    public override void GoBack()
    {
        if (_step > 0)
        {
            GoTo(_step - 1);
        }
    }

    public override void OnClosed()
    {
        _avatars.Clear();
        _settings.ConfigApplied -= OnConfigApplied;
        if (_settings.Romm is { } romm)
        {
            romm.Changed -= OnRommChanged;
        }
    }

    private Profile? Created => _profileId is null ? null : _settings.Services.Config.Settings.Profiles.List.FirstOrDefault(p => p.Id == _profileId);

    private void OnConfigApplied(AppConfig config)
    {
        _found = null;
        Rebuild();
    }

    private void GoTo(int step)
    {
        _step = step;
        _found = null;
        ClearRows(out _);
        Build();
        FocusRow(0);

        // The profile's name is the one answer it must have: step 3 starts by asking it.
        if (step == 2 && _name is null && Created is null)
        {
            AskName();
        }
    }

    private void Rebuild()
    {
        ClearRows(out var focused);
        Build();
        FocusRow(Math.Max(focused, 0));
    }

    private void Build()
    {
        SetHints(_step == 0 ? FirstHints : Hints);
        switch (_step)
        {
            case 0:
                BuildRoms();
                break;
            case 1:
                BuildEmulators();
                break;
            case 2:
                BuildProfile();
                break;
            default:
                BuildRomm();
                break;
        }
    }

    private void SetStep(string title, string subtitle)
    {
        Heading = title;
        Subtitle = $"Step {_step + 1} of {Steps}: {subtitle}";
    }

    // ---- Step 1: the ROMs folder ------------------------------------------------------------------------

    private void BuildRoms()
    {
        SetStep("Welcome to Odyssey Launcher", "your games");
        AddNote("A few questions to get you started. You can change any answer later in Settings.");
        var root = _settings.Services.Config.Settings.RomRoot;
        AddRow("ROMs folder", _found is null ? $"{root} · Looking…" : $"{root} · {_found}", "Change", () =>
            LibraryPage.ChooseRomRoot(_settings, this, "ROMs folder saved.", result => _romRootChanged |= result.ChangedFiles.Count > 0));
        AddNote("It holds a folder for each system, such as snes, megadrive or ps2. " +
            "Games you download from RomM go there too, so it can start empty.");
        AddRow("Next", activated: () => GoTo(1));
        if (_found is null)
        {
            Find(FindRomFolders);
        }
    }

    /// <summary>The systems with a folder in the ROMs folder (the first of its id's and aliases' that exists, as a scan looks): on a worker.</summary>
    private static string FindRomFolders(AppConfig config)
    {
        if (!Directory.Exists(config.Settings.RomRoot))
        {
            return "This folder doesn't exist yet";
        }

        var names = config.Systems
            .Where(s => s.RomDirSource == RomDirSource.Default && s.RomDirs.Any(Directory.Exists))
            .Select(s => s.Name)
            .ToList();
        return names.Count == 0 ? "No system folders yet" : $"Folders for {names.Count} system{(names.Count == 1 ? string.Empty : "s")}: {Listed(names)}";
    }

    /// <summary>The first few of <paramref name="names"/>, and how many more.</summary>
    private static string Listed(List<string> names) =>
        string.Join(", ", names.Take(5)) + (names.Count > 5 ? $" and {names.Count - 5} more" : string.Empty);

    /// <summary>Runs <paramref name="find"/> on a worker with the config as it is, then shows its answer on the step that asked.</summary>
    private void Find(Func<AppConfig, string> find)
    {
        var (generation, step, config) = (++_generation, _step, _settings.Services.Config);
        _ = Task.Run(() =>
        {
            string found;
            try
            {
                found = find(config);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                GD.PushWarning($"Setup: {e.Message}");
                found = "Couldn't be read";
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (generation == _generation && step == _step && IsInstanceValid(this))
                {
                    _found = found;
                    Rebuild();
                }
            });
        });
    }

    // ---- Step 2: the emulators -----------------------------------------------------------------------

    private void BuildEmulators()
    {
        SetStep("Your emulators", "your emulators (optional)");
        var variables = _settings.Services.Config.Settings.Variables;
        var folders = EmulatorsPage.Folders.Where(f => variables.ContainsKey(f.Variable)).ToList();
        AddNote(folders.Count > 0
            ? "The launcher looks for your emulators in these folders."
            : "The launcher looks for emulators on the PATH, in Flatpak apps, and in ~/Applications, ~/.local/share/applications, ~/.local/bin and ~/bin.");
        foreach (var (variable, title, detail) in folders)
        {
            AddRow(title, $"{EmulatorsPage.ExpandedFolder(variables[variable])} · {detail}", "Change",
                () => EmulatorsPage.ChooseFolder(_settings, this, variable, title));
        }

        AddRow("Found", _found ?? "Looking…");
        AddNote("You can change each system's emulator later, in Settings > Emulators.");
        AddRow("Next", activated: () => GoTo(2));
        if (_found is null)
        {
            Find(FindEmulators);
        }
    }

    /// <summary>The emulators whose programs are where the built-in profiles look (A5 Finding programs), by name: on a worker.</summary>
    private static string FindEmulators(AppConfig config)
    {
        var names = new List<string>();
        foreach (var emulator in config.Emulators.Values)
        {
            if (emulator.RunFile || !ProgramSearch.System.Resolve(emulator).ProgramFound)
            {
                continue;
            }

            // A RetroArch core's profile is "RetroArch: Snes9x": its program is RetroArch's.
            var name = emulator.Name.Split(':')[0].Trim();
            if (!names.Contains(name))
            {
                names.Add(name);
            }
        }

        names.Sort(StringComparer.CurrentCultureIgnoreCase);
        return names.Count == 0 ? "None yet. You can add them later." : Listed(names);
    }

    // ---- Step 3: the first profile --------------------------------------------------------------------

    private void BuildProfile()
    {
        SetStep("You", "your profile");
        if (Created is { } profile)
        {
            BuildCreated(profile);
            return;
        }

        AddNote("Everyone who plays gets a profile with their own saves, favourites and play history. Yours is the first.");
        var name = AddRow("Who's playing?", "Your name, shown at the top right while you play", _name ?? "Not set", AskName);
        name.ValueColour = _name is null ? UiStyle.Warning : UiStyle.Text;
        AddPictureRow(new Profile(NewId, _name ?? "you", _avatar), ChoosePicture);
        AddRow("PIN", "Optional. Stops others playing as you or changing settings",
            _pinHash is null ? "None" : "Set", ChoosePin);
        AddManageSavesRow(_manageSaves, manage =>
        {
            _manageSaves = manage;
            Rebuild();
        });
        AddNote("You'll be an Admin, so you can change every setting and add players later.");
        AddRow("Next", "Creates your profile", activated: Create);
    }

    /// <summary>
    /// "Manage my saves" (P5), on unless it's turned off, and what each means: the launcher moves everyone's saves unless
    /// told not to, so the setup says so before the first game.
    /// </summary>
    private void AddManageSavesRow(bool manage, Action<bool> changed)
    {
        var row = AddRow("Manage my saves", manage
            ? "Your own save folder, which can sync with RomM"
            : "Off: your emulators keep your saves in their own folders",
            activated: () => changed(!manage));
        row.Adjuster = direction =>
        {
            if (direction > 0 != manage)
            {
                changed(!manage);
            }
        };
        row.Switch = manage;
        var saveRoot = _settings.Services.Config.Settings.Profiles.SaveRootOf(_settings.Services.Paths.DataDir);
        AddNote(manage
            ? $"The launcher keeps your saves in {saveRoot}. Saves your emulators already have are copied there once your games are found; the originals stay where they are."
            : "The launcher won't move, copy or sync your saves. You can turn this on later in Settings > Library > Profiles.");
    }

    /// <summary>The new profile's id, from the name typed (or a stand-in until there's one), for an image's file name.</summary>
    private string NewId => _settings.Services.Config.Settings.Profiles.NewId(_name ?? "player");

    /// <summary>"Select picture", showing <paramref name="profile"/>'s, loaded on a worker.</summary>
    private void AddPictureRow(Profile profile, Action choose)
    {
        var row = _pictureRow = AddRow("Select picture", "Optional. One of the launcher's, or an image", "Change", choose);
        row.ShowPicture(PictureSize);
        _avatars.Load([(profile, row)], static (row, texture) => row.SetPicture(texture));
    }

    /// <summary>A picture for the profile not made yet: kept until Next saves it with the profile.</summary>
    private void ChoosePicture() =>
        Layer.Push(new AvatarChooser(_settings, new Profile(NewId, _name ?? "you", _avatar), picked: avatar =>
        {
            // The row the focus was on is rebuilt: the layer gives the focus back to the new one once the chooser has gone.
            _avatar = avatar;
            ClearRows(out _);
            Build();
            LastFocus = _pictureRow;
        }));

    /// <summary>The profile made: its name, picture, PIN and whether its saves are managed can still be changed here, then Next.</summary>
    private void BuildCreated(Profile profile)
    {
        AddNote("Your profile is ready. Change anything here, then press Next.");
        AddRow("Name", null, profile.Name, () => ProfileEditor.AskName(Layer, profile.Name, name =>
            _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["profiles", profile.Id, "name"], name)], "Renamed.")));
        AddPictureRow(profile, () => Layer.Push(new AvatarChooser(_settings, profile)));
        AddRow("PIN", "Optional. Asked when someone switches to you", profile.HasPin ? "Set" : "None", () =>
            PinPad.Choose(_settings.Ui, profile, "4 to 8 digits, asked when someone switches to you", hash => _settings.SavePin(this, profile, hash, "PIN saved.")));
        AddManageSavesRow(profile.ManageSaves, manage =>
            _settings.Save(this, [SettingsController.ManageSavesEdit(profile.Id, manage)], manage ? "The launcher manages your saves." : "Your saves are left to your emulators."));
        AddRow("Next", activated: () => GoTo(3));
    }

    private void AskName() =>
        ProfileEditor.AskName(Layer, _name ?? string.Empty, name =>
        {
            _name = name;
            Rebuild();
        }, "Who's playing?");

    private void ChoosePin()
    {
        if (_name is null)
        {
            ShowStatus("Type your name first.", UiStyle.Warning, 4);
            AskName();
            return;
        }

        PinPad.Choose(_settings.Ui, new Profile(string.Empty, _name), "Optional. 4 to 8 digits, asked when someone switches to you", hash =>
        {
            _pinHash = hash;
            Rebuild();
        });
    }

    /// <summary>
    /// The first profile (P4): an Admin, the current one, with its PIN if one was chosen, given the favourites and play
    /// history there were before profiles; then its picture.
    /// </summary>
    private void Create()
    {
        if (_name is null)
        {
            ShowStatus("Type your name first.", UiStyle.Warning, 4);
            AskName();
            return;
        }

        var profiles = _settings.Services.Config.Settings.Profiles;
        var id = profiles.NewId(_name);
        var profile = new Profile(id, _name, _avatar, ProfileRole.Admin) { ManageSaves = _manageSaves };
        var edits = SettingsController.NewProfileEdits(profile, _pinHash);
        edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], id));
        ProfileEditor.SaveMoving(_settings, this, edits, $"Welcome, {_name}.", string.Empty, id, () =>
        {
            _profileId = id;
            _settings.DeleteOtherAvatars(id, _avatar);
            GoTo(3);
        });
    }

    private void Finish()
    {
        if (Created is not { } profile)
        {
            GoTo(2);
            return;
        }

        GD.Print($"Setup: done, as '{profile.Id}'{(_romRootChanged ? ", with a new ROMs folder" : string.Empty)}.");
        Close();
        _finished(profile, _romRootChanged);
    }
}

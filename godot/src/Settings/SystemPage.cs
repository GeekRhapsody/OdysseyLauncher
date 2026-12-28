using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Launcher.App.Navigation;
using Launcher.App.Options;
using Launcher.App.Screens;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Files;
using Launcher.Core.Importing;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Models;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// One system's options (M7): its ROM folders (several are allowed, scanned in order; the default is the first of
/// <c>{rom_root}/&lt;id&gt;</c> and its aliases that exists), the emulator it launches with, its models (its own card for
/// the systems grid, and the template its games use: one of the theme's, or the user's own <c>.glb</c>), and
/// how its games are shown (its own layout, its grid's columns and rows, and their order, or the Appearance page's), "scrape this system", which says how many games it
/// will take on first (and since 2026-10-04 three narrower scrapes: games without a front cover, without a screenshot,
/// or not scraped in the last 30 days), "import gamelist.xml" (ES-DE's metadata and media, copied in; 2026-10-04) and "clean up unused media" (2026-12-01). The settings screen opens it from ROM
/// folders, and X on a system in the grid opens it too. Saving folders rescans the system; a model change reloads the
/// theme, so the grid shows it without a restart.
/// <para>
/// Spike (mkw-recomp's layout): from the settings it's one page of all its sections; from the grid it's a
/// <see cref="TabScreen"/> of its own (<see cref="OpenTabs"/>), a page for each <see cref="SystemTab"/>.
/// </para>
/// </summary>
public sealed partial class SystemPage : GamesViewPanel
{
    private const string OwnTemplate = "*own";
    private const string ThemesChoice = "";
    private const string OtherGamelist = "*other";

    private static readonly Hint[] Hints = [new("Change", Prompt.Accept), new("Remove", Prompt.Secondary), new("Back", Prompt.Back)];

    private readonly SettingsController _settings;
    private readonly string _systemId;
    private readonly SystemTab? _tab;
    private readonly List<(SettingRow Row, int Index)> _folderRows = [];
    private SettingRow? _emulator;
    private SettingRow? _shader;
    private SettingRow? _card;
    private SettingRow? _template;
    private readonly List<(SettingRow Row, SystemScrapeFilter Filter)> _scrapeRows = [];
    private SettingRow? _import;
    private ModelReport? _ownCard;
    private ModelReport? _ownTemplate;
    private SystemScrapeCount? _count;
    private int _infoGeneration;

    /// <param name="tab">The sections of one tab of <see cref="OpenTabs"/>; null for all of them, as the settings show it.</param>
    public SystemPage(SettingsController settings, string systemId, SystemTab? tab = null)
        : base(settings.Services.Config.FindSystem(systemId)?.Name ?? systemId, settings, ConfigFileKind.Systems, ["systems", systemId])
    {
        _settings = settings;
        _systemId = systemId;
        _tab = tab;
        Build();
        SetHints(Hints);
        _settings.ConfigApplied += Rebuild;
        _settings.Jobs.Jobs.Changed += ShowScrapeState;
        _settings.Jobs.Jobs.Changed += ShowImportState;
        LoadInfo();
    }

    private ItemOptions? Options => _settings.Options;

    /// <summary>
    /// Main thread: the system's options from the grid (X on its card, or Menu in its games) as a screen of their own,
    /// with a tab for each part (Models and Scraping only with the item options, which the grid always has).
    /// </summary>
    public static UiPanel OpenTabs(SettingsController settings, string systemId)
    {
        ArgumentNullException.ThrowIfNull(settings);
        var name = settings.Services.Config.FindSystem(systemId)?.Name ?? systemId;
        var tabs = new List<ScreenTab>
        {
            new(new("ROM folders", MenuIcon.Folder), () => new SystemPage(settings, systemId, SystemTab.Folders)),
            new(new("Emulator", MenuIcon.Emulators), () => new SystemPage(settings, systemId, SystemTab.Emulator)),
            new(new("Games view", MenuIcon.GamesView), () => new SystemPage(settings, systemId, SystemTab.GamesView)),
        };
        if (settings.Options is not null)
        {
            tabs.Add(new(new("Models", MenuIcon.Model), () => new SystemPage(settings, systemId, SystemTab.Models)));
            tabs.Add(new(new("Scraping", MenuIcon.Scraping), () => new SystemPage(settings, systemId, SystemTab.Scraping)));
        }

        tabs.Add(new(new("Media", MenuIcon.Media), () => new SystemPage(settings, systemId, SystemTab.Media)));
        return new TabScreen(settings.Layer, name, MenuIcon.Systems, tabs).Open();
    }

    private bool Shows(SystemTab tab) => _tab is null || _tab == tab;

    public override void OnClosed()
    {
        _settings.ConfigApplied -= Rebuild;
        _settings.Jobs.Jobs.Changed -= ShowScrapeState;
        _settings.Jobs.Jobs.Changed -= ShowImportState;
    }

    private void Rebuild(AppConfig config)
    {
        ClearRows(out var focused);
        _folderRows.Clear();
        _scrapeRows.Clear();
        Build();
        FocusRow(focused);
    }

    private void Build()
    {
        var config = _settings.Services.Config;
        _emulator = _shader = _card = _template = _import = null;
        if (config.FindSystem(_systemId) is not { } system)
        {
            AddNote("This system isn't enabled any more.", UiStyle.Warning);
            return;
        }

        if (Shows(SystemTab.Folders))
        {
            AddFolderRows(config, system);
        }

        if (Shows(SystemTab.Emulator))
        {
            AddEmulatorRows(config, system);
        }

        if (Shows(SystemTab.GamesView))
        {
            AddSection("Games view");
            AddGroupRows(config, system);
            AddGamesViewRows($"{system.Name}'s", system.View);
            if (config.Settings.Romm.Url is not null)
            {
                AddShowRemoteRow(system);
            }
        }

        if (Options is not null && Shows(SystemTab.Models))
        {
            AddSection("Models");
            _card = AddRow("System model", activated: PickCard);
            _template = AddRow("Game template", activated: ChooseTemplate);
            _template.Opens = true;
            AddNote("A game with a model of its own (X on the game, then Model) shows it instead of the template.");
        }

        if (Options is not null && Shows(SystemTab.Scraping))
        {
            AddSection("Scraping");
            foreach (var filter in ScrapeFilters)
            {
                var captured = filter;
                _scrapeRows.Add((AddRow(ScrapeTitle(filter), "Counting its games…", activated: () => ScrapeSystem(captured)), filter));
            }
        }

        if (Shows(SystemTab.Media))
        {
            AddImportAndMedia();
        }

        ShowModels();
        ShowScrapeState();
    }

    private void AddFolderRows(AppConfig config, SystemConfig system)
    {
        AddSection("ROM folders");
        if (system.RomDirSource == RomDirSource.Default)
        {
            var candidates = string.Join(", then ", system.RomDirs);
            AddRow(system.RomDirs.Count > 0 ? system.RomDirs[0] : config.Settings.RomRoot,
                system.RomDirs.Count > 1 ? $"The default: the first of {candidates} that exists" : "The default, under the ROM root",
                "Change", () => Pick(null));
        }
        else
        {
            for (var i = 0; i < system.RomDirs.Count; i++)
            {
                var index = i;
                var row = AddRow(system.RomDirs[i], i == 0 && system.RomDirs.Count > 1 ? "Scanned first: its games win a clash" : null, "Change", () => Pick(index));
                _folderRows.Add((row, i));
            }

            AddRow("Add another folder", "Scanned after the ones above", null, () => Pick(system.RomDirs.Count));
            AddRow("Use the default folder", $"{config.Settings.RomRoot}{System.IO.Path.DirectorySeparatorChar}{system.Id} (or an alias's folder)", null, UseDefault);
        }
    }

    private void AddEmulatorRows(AppConfig config, SystemConfig system)
    {
        AddSection("Emulator");
        var emulator = config.Emulators.TryGetValue(system.Emulator, out var profile) ? profile.Name : system.Emulator;
        _emulator = AddRow("Emulator", emulator, null, ChooseEmulator);
        _emulator.Opens = true;
        if (RetroArchShaders.Supports(profile?.Saves))
        {
            _shader = AddRow("Shader", RetroArchShaders.NameOf(system.Shader), null, ChooseShader);
            _shader.Opens = true;
        }

        AddControllersRow(config, system);

        // Only for an emulator the firmware list knows (F1): read on a worker after the warm-up, so this is a lookup.
        if (profile is not null && Launcher.Core.Firmware.FirmwareList.BuiltIn.Knows(profile))
        {
            AddRow("Firmware", "The BIOS and firmware files its emulator uses, and getting them from your RomM server", null,
                () => Layer.Push(new FirmwarePage(_settings, system.Id))).Opens = true;
        }

        // An emulator the launcher can't point at a profile's folder shares its saves (A5 Profiles).
        if (profile is { Saves: null })
        {
            AddNote(profile.RunFile
                ? "Each game's saves follow Ludusavi's list of save locations, or the folders you give it (X on the game, Saves). A game it doesn't have shares its saves between profiles."
                : $"Saves are shared between profiles: the launcher can't give each profile its own with {profile.Name}.", profile.RunFile ? UiStyle.Dim : UiStyle.Warning);
        }

        // Everyone's settings, so they show while anyone's saves are managed (P5), the current profile's or not.
        var profiles = config.Settings.Profiles;
        var player = profiles.Current is { ManageSaves: true } current ? current : profiles.List.FirstOrDefault(p => p.ManageSaves);
        if (player is not null && profile is { Saves: ProfileSaves.Pcsx2 })
        {
            AddMemoryCardRow(config, system, player);
        }

        AddProfilePickerRow(config, system);

        // R2: only for an emulator whose saves sync (PCSX2's with a card of each game's own).
        if (player is not null && config.Settings.Romm.Url is not null && SyncedSaves.Supports(profile?.Saves, MemoryCardMode.File))
        {
            AddRommSyncRow(system);
        }
    }

    private void AddImportAndMedia()
    {
        AddSection("Import");
        _import = AddRow("Import gamelist.xml", "Copies in the titles, details, covers, screenshots, logos and videos it lists", activated: ImportGamelist);
        ShowImportState();
        AddSection("Media");
        AddRow("Clean up unused media", "Art, videos, manuals and models of games no longer in its ROM folders: archive or delete them",
            activated: CleanUpMedia);
    }

    /// <summary>The media clean-up (2026-12-01) for this system alone; not while something writes to the media folder.</summary>
    private void CleanUpMedia()
    {
        if (_settings.Jobs.UsingMedia is { } busy)
        {
            ConfirmDialog.Tell(Layer, "Not now", $"Wait for {busy} to finish first: it uses the media folder. Its progress is on the settings screen.");
            return;
        }

        Layer.Push(new MediaCleanupPanel(_settings, _systemId, static () => { }));
    }

    public override bool Handle(NavCommand command)
    {
        if (command != NavCommand.Secondary)
        {
            return false;
        }

        var focused = GetViewport().GuiGetFocusOwner();
        foreach (var (row, index) in _folderRows)
        {
            if (row == focused)
            {
                RemoveFolder(index);
                return true;
            }
        }

        if (ResetGamesView(focused))
        {
            return true;
        }

        if (focused is not null && focused == _emulator)
        {
            UseDefaultEmulator();
            return true;
        }

        if (focused is not null && focused == _shader)
        {
            if (_settings.Services.Config.FindSystem(_systemId)?.Shader is not null)
            {
                SetShader(null);
            }

            return true;
        }

        if (focused is not null && focused == _card)
        {
            RemoveOwn(SystemModelSlot.Card);
            return true;
        }

        if (focused is not null && focused == _template)
        {
            RemoveOwn(SystemModelSlot.GameTemplate);
            return true;
        }

        return false;
    }

    // ---- ROM folders and emulator ----------------------------------------------------------------------

    /// <summary>Replaces folder <paramref name="index"/> (or adds one past the end); null replaces the default with a folder of its own.</summary>
    private void Pick(int? index)
    {
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var start = index is { } i && i < system.RomDirs.Count ? system.RomDirs[i] : system.RomDirs.Count > 0 ? system.RomDirs[0] : null;
        FilePicker.Open(_settings.Ui, new PickerRequest(
            $"A ROM folder for {system.Name}",
            PickerMode.Folder,
            PickerUses.RomFolder,
            folder =>
            {
                var folders = system.RomDirSource == RomDirSource.Configured ? system.RomDirs.ToList() : [];
                if (index is { } at && at < folders.Count)
                {
                    folders[at] = folder;
                }
                else
                {
                    folders.Add(folder);
                }

                SaveFolders(folders, () => ConfigInput.CheckFolder(folder));
            },
            Start: start,
            Subtitle: "Open the folder with the games, then press X or choose Use this folder"));
    }

    private void RemoveFolder(int index)
    {
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var folders = system.RomDirs.ToList();
        var removed = folders[index];
        folders.RemoveAt(index);
        ConfirmDialog.Ask(Layer, "Remove this folder?",
            $"{removed}\n\n{system.Name} won't be scanned there any more, and its games from there leave the library (their favourites and play history are kept, for if you add it back).",
            "Remove it", "Keep it", yes =>
            {
                if (yes)
                {
                    SaveFolders(folders.Count == 0 ? null : folders, null);
                }
            }, destructive: true);
    }

    private void UseDefault() => SaveFolders(null, null);

    /// <summary>Saves the system's <c>rom_dirs</c> (null: the default again), then rescans it.</summary>
    private void SaveFolders(List<string>? folders, Func<string?>? check)
    {
        object? value = folders?.Select(ConfigWriter.PathValue).ToList();
        _settings.Save(this,
            [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "rom_dirs"], value)],
            "Saved. Rescanning this system…",
            then: result =>
            {
                if (result.ChangedFiles.Count > 0)
                {
                    _settings.Rescan?.Invoke([_systemId], RescanMedia.All);
                }
            },
            check: check);
    }

    private void ChooseEmulator()
    {
        var config = _settings.Services.Config;
        var system = config.FindSystem(_systemId)!;
        // Only what the system offers: its default and its alternatives (a profile the user named in systems.toml too).
        var offered = system.OfferedEmulators();
        var choices = new List<Choice>(offered.Count);
        for (var i = 0; i < offered.Count; i++)
        {
            if (config.Emulators.TryGetValue(offered[i], out var e))
            {
                choices.Add(new Choice(e.Id, e.Name, (i == 0 ? "Default · " : string.Empty) + e.ProgramText));
            }
        }

        Layer.Push(new ChoicePanel($"Emulator for {system.Name}", "Games can still choose their own", choices, system.Emulator, choice =>
            _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "emulator"], choice.Id)], $"{system.Name} now launches with {choice.Title}.")));
    }

    /// <summary>Y on the emulator: back to the built-in one. A system the user defined has none, so its own stays.</summary>
    private void UseDefaultEmulator()
    {
        var config = _settings.Services.Config;
        if (config.FindSystem(_systemId) is { DefaultEmulator: { } builtIn } system && builtIn != system.Emulator)
        {
            _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "emulator"], null)],
                $"{system.Name} now launches with its default, {config.Emulators[builtIn].Name}.");
        }
    }

    private void ChooseShader()
    {
        var config = _settings.Services.Config;
        var system = config.FindSystem(_systemId)!;
        ShaderPicker.Open(_settings, this, new ShaderRequest($"Shader for {system.Name}", config.Emulators[system.Emulator], system.Shader, null, SetShader));
    }

    /// <param name="shader">Null goes back to RetroArch's own settings (Y on the row does too).</param>
    private void SetShader(string? shader) =>
        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "shader"], shader)],
            $"{_settings.Services.Config.FindSystem(_systemId)!.Name}'s shader: {RetroArchShaders.NameOf(shader)}.");

    /// <summary>
    /// "Auto-configure controllers" (<c>auto_configure_controllers</c>), for a system that offers an emulator whose
    /// controllers the launcher can set up (Eden): Yes or No on A, left and right.
    /// </summary>
    private void AddControllersRow(AppConfig config, SystemConfig system)
    {
        var able = system.OfferedEmulators()
            .Where(id => config.Emulators.TryGetValue(id, out var e) && e.Controllers is not null)
            .Select(id => config.Emulators[id].Name)
            .ToList();
        if (able.Count == 0)
        {
            return;
        }

        var current = config.Emulators.TryGetValue(system.Emulator, out var emulator) ? emulator : null;
        var detail = current?.Controllers is not null
            ? $"Before each launch, the connected controllers are set up in {current.Name}, the one you launch with as player 1"
            : $"Only with {string.Join(" or ", able)}: {current?.Name ?? system.Emulator}'s controllers aren't set up";
        var row = AddRow("Auto-configure controllers", detail, activated: () => SetAutoControllers(null));
        row.Adjuster = direction => SetAutoControllers(direction > 0);
        ShowYesNo(row, system.AutoConfigureControllers);

        // swap_ab_xy: the Switch's A on the button labelled A of an Xbox pad (RetroBat's "switch_gamepadbuttons").
        var swap = AddRow("Switch mapping for A/B and X/Y",
            system.AutoConfigureControllers
                ? "Yes: an Xbox-style pad's A (at the bottom) is the Switch's A. No: the Switch's positions (A on the right)"
                : "With Auto-configure controllers on: an Xbox-style pad's A (at the bottom) as the Switch's A",
            activated: () => SetControllerKey("swap_ab_xy", s => s.SwapFaceButtons, null));
        swap.Adjuster = direction => SetControllerKey("swap_ab_xy", s => s.SwapFaceButtons, direction > 0);
        ShowYesNo(swap, system.SwapFaceButtons);
    }

    /// <summary>
    /// "Always show the profile picker before starting a game" (<c>profile_picker</c>, P1, A5 Profiles): A on one of its
    /// games asks who's playing, and that profile plays that game only. Yes or No on A, left and right.
    /// </summary>
    private void AddProfilePickerRow(AppConfig config, SystemConfig system)
    {
        var detail = !system.ProfilePicker ? "Its games are played as the current profile"
            : config.Settings.Profiles.List.Count < 2 ? "Once there are two profiles, A on a game asks who's playing"
            : "A on a game asks who's playing, and that game's saves and play history go to them";
        var row = AddRow("Always show the profile picker before starting a game", detail, activated: () => SetProfilePicker(null));
        row.Adjuster = direction => SetProfilePicker(direction > 0);
        ShowYesNo(row, system.ProfilePicker);
    }

    /// <param name="on">Wanted on or off; null turns it the other way.</param>
    private void SetProfilePicker(bool? on)
    {
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var wanted = on ?? !system.ProfilePicker;
        if (wanted == system.ProfilePicker)
        {
            return;
        }

        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "profile_picker"], wanted)],
            wanted ? $"{system.Name}'s games ask who's playing." : $"{system.Name}'s games are played as the current profile.");
    }

    /// <summary>
    /// "Sync saves with RomM" (<c>romm_sync</c>, R2, A5 RomM "Save sync"): its games' saves sync for profiles linked to
    /// their RomM accounts, or stay on this computer. Yes or No on A, left and right.
    /// </summary>
    private void AddRommSyncRow(SystemConfig system)
    {
        var row = AddRow("Sync saves with RomM",
            system.RommSync ? "Linked profiles' saves of its games sync with their RomM accounts" : "Its games' saves stay on this computer",
            activated: () => SetRommSync(null));
        row.Adjuster = direction => SetRommSync(direction > 0);
        ShowYesNo(row, system.RommSync);
    }

    /// <param name="on">Wanted on or off; null turns it the other way.</param>
    private void SetRommSync(bool? on)
    {
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var wanted = on ?? !system.RommSync;
        if (wanted == system.RommSync)
        {
            return;
        }

        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "romm_sync"], wanted)],
            wanted ? $"{system.Name}'s saves sync with RomM again." : $"{system.Name}'s saves stay on this computer.");
    }

    /// <summary>
    /// "Show RomM games" (<c>show_remote</c>, 2026-12-09, A5 RomM): the system's games on the RomM server beside its own,
    /// or only its own, while RomM's games show everywhere else. Yes or No on A, left and right.
    /// </summary>
    private void AddShowRemoteRow(SystemConfig system)
    {
        var row = AddRow("Show RomM games",
            system.ShowRemote ? "Its games on your RomM server show beside yours" : "Only your own games show here; RomM's still show in other systems",
            activated: () => SetShowRemote(null));
        row.Adjuster = direction => SetShowRemote(direction > 0);
        ShowYesNo(row, system.ShowRemote);
    }

    /// <param name="on">Wanted on or off; null turns it the other way.</param>
    private void SetShowRemote(bool? on)
    {
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var wanted = on ?? !system.ShowRemote;
        if (wanted == system.ShowRemote)
        {
            return;
        }

        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "show_remote"], wanted)],
            wanted ? $"{system.Name}'s games on your RomM server show again." : $"{system.Name} shows only your own games.");
    }

    /// <summary>
    /// "Memory cards" (<c>memory_card</c>, A5 Profiles, PCSX2): the two folder cards every game shares, or a file card
    /// of each game's own; a game can choose its own (X on it). Folder or File on A, left and right.
    /// </summary>
    private void AddMemoryCardRow(AppConfig config, SystemConfig system, Profile player)
    {
        var folder = ProfileSaves.Folder(config.Settings.Profiles.SaveRootOf(_settings.Services.Paths.DataDir), player.Id, system.Id);
        var row = AddRow("Memory cards", system.MemoryCard == MemoryCardMode.Folder
            ? "Two shared folder cards. Each game sees only its own saves"
            : "Each game gets its own card, named after its file. Slot 2 is empty",
            activated: () => SetMemoryCards(null));
        row.Adjuster = direction => SetMemoryCards(direction > 0 ? MemoryCardMode.File : MemoryCardMode.Folder);
        row.Value = system.MemoryCard == MemoryCardMode.Folder ? "Folder" : "File";
        AddNote($"To move saves from your old card: launch a game, convert Mcd001.ps2 in PCSX2's Memory Cards settings and quit. Then, in {folder}, delete the empty Folder1.ps2 and rename Mcd001_converted.ps2 to Folder1.ps2.");
    }

    /// <param name="wanted">Folder or File; null turns it to the other.</param>
    private void SetMemoryCards(MemoryCardMode? wanted)
    {
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var mode = wanted ?? (system.MemoryCard == MemoryCardMode.Folder ? MemoryCardMode.File : MemoryCardMode.Folder);
        if (mode == system.MemoryCard)
        {
            return;
        }

        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "memory_card"], mode == MemoryCardMode.File ? "file" : "folder")],
            mode == MemoryCardMode.File
                ? $"{system.Name} games each get their own memory card."
                : $"{system.Name} games share the folder memory cards.");
    }

    private static void ShowYesNo(SettingRow row, bool on)
    {
        row.Switch = on;
    }

    /// <param name="on">Wanted on or off; null turns it the other way.</param>
    private void SetAutoControllers(bool? on) => SetControllerKey("auto_configure_controllers", s => s.AutoConfigureControllers, on);

    /// <summary>Saves one of the system's controller keys, <c>auto_configure_controllers</c> or <c>swap_ab_xy</c>.</summary>
    /// <param name="on">Wanted on or off; null turns it the other way.</param>
    private void SetControllerKey(string key, Func<SystemConfig, bool> current, bool? on)
    {
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var wanted = on ?? !current(system);
        if (wanted == current(system))
        {
            return;
        }

        var message = (key, wanted) switch
        {
            ("auto_configure_controllers", true) => $"{system.Name}'s games set up the connected controllers before they start.",
            ("auto_configure_controllers", false) => $"{system.Name}'s games leave the emulator's controller settings as they are.",
            (_, true) => "An Xbox-style pad's A, B, X and Y are the Switch's A, B, X and Y.",
            _ => "Pads keep the Switch's button positions: A on the right, B at the bottom.",
        };
        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, key], wanted)], message);
    }

    // ---- Games view ------------------------------------------------------------------------------------

    /// <summary>
    /// The system's group (A5 Grouped systems), both ways. A group's own system (the Mega Drive, X on its card) has a row
    /// for each system grouped under it, or grouped by default and taken out: "&lt;system&gt; in this card". A grouped
    /// system (reached from Settings, ROM folders, as it has no card) has "Show under &lt;its system&gt;". Yes keeps its games
    /// in that card, No gives it its own (<c>group = ""</c>).
    /// </summary>
    private void AddGroupRows(AppConfig config, SystemConfig system)
    {
        var grouping = config.Settings.Display.GroupSystems;
        foreach (var member in config.Systems)
        {
            if ((member.Group ?? member.DefaultGroup) != system.Id)
            {
                continue;
            }

            var memberId = member.Id;
            var detail = grouping
                ? $"{GamesOf(memberId)}. Yes: its games are in this card, each in its own box. No: a card of its own"
                : "Settings > Appearance > Group systems is off, so every grouped system has its own card";
            var row = AddRow($"{member.Name} in this card", detail, activated: () => SetGrouped(memberId, null));
            row.Adjuster = direction => SetGrouped(memberId, direction > 0);
            ShowYesNo(row, member.Group is not null);
        }

        if ((system.Group ?? system.DefaultGroup) is not { } parentId || config.FindSystem(parentId) is not { } parent)
        {
            return;
        }

        var own = grouping
            ? $"Yes: its games are in {parent.Name}'s card, each in its own box. No: a card of its own"
            : "Settings > Appearance > Group systems is off, so every grouped system has its own card";
        var shown = AddRow($"Show under {parent.Name}", own, activated: () => SetGrouped(_systemId, null));
        shown.Adjuster = direction => SetGrouped(_systemId, direction > 0);
        ShowYesNo(shown, system.Group is not null);
        if (config.GroupParentOf(system) is not null)
        {
            AddNote($"While it's in {parent.Name}'s card, its games are shown and sorted as {parent.Name}'s.");
        }
    }

    /// <summary>"1 game", "12 games": a system's games, from the library's summaries.</summary>
    private string GamesOf(string systemId)
    {
        foreach (var summary in _settings.Services.Systems)
        {
            if (summary.SystemId == systemId)
            {
                return DetailsFormatter.GamesCount(summary.GameCount);
            }
        }

        return DetailsFormatter.GamesCount(0);
    }

    /// <summary>Saves a system's <c>group</c>: its built-in one again (the key removed), or "" to take it out.</summary>
    /// <param name="systemId">This page's system, or one grouped under it (a row on its group's page).</param>
    /// <param name="on">Grouped or not; null turns it the other way.</param>
    private void SetGrouped(string systemId, bool? on)
    {
        var config = _settings.Services.Config;
        if (config.FindSystem(systemId) is not { } system)
        {
            return;
        }

        var wanted = on ?? system.Group is null;
        if (wanted == system.Group is not null || (system.Group ?? system.DefaultGroup) is not { } parentId)
        {
            return;
        }

        object? value = wanted
            ? parentId == system.DefaultGroup ? null : parentId
            : system.DefaultGroup is null ? null : string.Empty;
        var parent = config.FindSystem(parentId)?.Name ?? parentId;
        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Systems, ["systems", systemId, "group"], value)],
            wanted ? $"{system.Name}'s games are in {parent}'s card." : $"{system.Name} has a card of its own.");
    }

    // ---- Models ----------------------------------------------------------------------------------------

    /// <summary>The user's own models' reports and the scrape count, read off the main thread.</summary>
    private void LoadInfo()
    {
        if (Options is not { } options)
        {
            return;
        }

        var generation = ++_infoGeneration;
        var jobs = _settings.Jobs;
        var systemId = _systemId;
        _ = Task.Run(async () =>
        {
            ModelReport? card = null, template = null;
            SystemScrapeCount? count = null;
            try
            {
                card = await options.Models.GetSystemModelAsync(systemId, SystemModelSlot.Card, CancellationToken.None).ConfigureAwait(false);
                template = await options.Models.GetSystemModelAsync(systemId, SystemModelSlot.GameTemplate, CancellationToken.None).ConfigureAwait(false);
                count = (await jobs.PreviewSystemAsync(systemId, CancellationToken.None).ConfigureAwait(false)).Count;
            }
            catch (Exception e)
            {
                Godot.GD.PushWarning($"Options: couldn't read {systemId}'s models or games: {e.Message}");
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (generation != _infoGeneration || !IsInstanceValid(this))
                {
                    return;
                }

                (_ownCard, _ownTemplate, _count) = (card, template, count);
                ShowModels();
                ShowScrapeState();
            });
        });
    }

    private void ShowModels()
    {
        if (Options is not { } options || _card is null || _template is null)
        {
            return;
        }

        var system = _settings.Services.Config.FindSystem(_systemId);
        _card.Detail = _ownCard is { } card
            ? $"Yours, {ItemOptions.ModelsText(card).Split('\n')[0]} · Y removes it"
            : $"The theme's: {InUse(options.Theme.CardModelInUse(_systemId)?.Description)}";
        _card.Value = _ownCard is null ? "Change" : "Yours";
        _template.Detail = _ownTemplate is { } template
            ? $"Yours, {ItemOptions.ModelsText(template).Split('\n')[0]} · Y removes it"
            : system?.GameModel is { } chosen
                ? $"'{chosen}', chosen from the theme"
                : $"The theme's choice: {InUse(options.Theme.GameModelInUse(_systemId)?.Description)}";
        _template.Value = _ownTemplate is not null ? "Yours" : system?.GameModel is not null ? "Chosen" : null;
    }

    private static string InUse(string? description) => description ?? "none could be loaded";

    private void PickCard() => PickModel(SystemModelSlot.Card);

    private void PickModel(SystemModelSlot slot)
    {
        var options = Options!;
        var name = options.SystemName(_systemId);
        FilePicker.Open(_settings.Ui, new PickerRequest(
            slot == SystemModelSlot.Card ? $"A model for {name}'s card" : $"A game template for {name}",
            PickerMode.File,
            PickerUses.Model,
            file => ImportModel(slot, file),
            Filter: FileFilter.ModelImports,
            Subtitle: slot == SystemModelSlot.Card
                ? "A .glb (or a zip of an OBJ model), shown for this system in the systems grid"
                : "A .glb (or a zip of an OBJ model), shown for every game of this system without a model of its own"));
    }

    private void ImportModel(SystemModelSlot slot, string file)
    {
        var options = Options!;
        ShowStatus("Checking the model…", UiStyle.Dim);
        var systemId = _systemId;
        _ = Task.Run(async () =>
        {
            ModelImportResult result;
            try
            {
                result = await options.Models.ImportSystemModelAsync(systemId, slot, file, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException)
            {
                result = new ModelImportResult(ModelImportStatus.Unsupported, null, false, null, [e.Message]);
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this))
                {
                    return;
                }

                ShowStatus(null);
                if (result.Status == ModelImportStatus.Imported)
                {
                    options.SystemModelsChanged();
                    LoadInfo();
                }

                ConfirmDialog.Tell(Layer, result.Status == ModelImportStatus.Imported ? "Model imported" : "Model not imported",
                    ItemOptions.Describe(result) + (result.Status == ModelImportStatus.Imported ? "\n\nThe theme is reloading to show it." : string.Empty));
            });
        });
    }

    private void RemoveOwn(SystemModelSlot slot)
    {
        var options = Options!;
        if ((slot == SystemModelSlot.Card ? _ownCard : _ownTemplate) is null)
        {
            ShowStatus("That's the theme's model: there's no model of yours to remove.", UiStyle.Dim, 4);
            return;
        }

        var what = slot == SystemModelSlot.Card ? "system model" : "game template";
        ConfirmDialog.Ask(Layer, $"Remove your {what}?",
            $"{ModelImportService.SystemModelPathFor(_systemId, slot)} is deleted, and the theme's {what} shows again.",
            "Remove it", "Keep it", yes =>
            {
                if (!yes)
                {
                    return;
                }

                _ = Task.Run(async () =>
                {
                    await options.Models.RemoveSystemModelAsync(_systemId, slot, CancellationToken.None).ConfigureAwait(false);
                    _settings.Ui.Queue.Post(() =>
                    {
                        options.SystemModelsChanged();
                        if (IsInstanceValid(this))
                        {
                            ShowStatus($"Your {what} was removed. The theme is reloading.", UiStyle.Good, 5);
                            LoadInfo();
                        }
                    });
                });
            }, destructive: true);
    }

    /// <summary>The theme's templates (the active theme's, then the base theme's), or the user's own model.</summary>
    private void ChooseTemplate()
    {
        var options = Options!;
        var system = _settings.Services.Config.FindSystem(_systemId)!;
        var resolver = options.Theme.Plan.Resolver;
        var choices = new List<Choice>
        {
            new(ThemesChoice, "The theme's choice", ThemeDefault(resolver, system.Id) is { } themes ? $"'{themes}' in {resolver.Active.Name}" : "Whatever the theme gives it"),
            new(OwnTemplate, "Your own model…", "A .glb (or an OBJ zip) for every game of this system"),
        };
        choices.AddRange(ItemOptions.TemplateChoices(resolver));

        var current = _ownTemplate is not null ? OwnTemplate : system.GameModel ?? ThemesChoice;
        Layer.Push(new ChoicePanel($"Game template for {system.Name}", "What its games show, unless one has a model of its own", choices, current, choice =>
        {
            if (choice.Id == OwnTemplate)
            {
                PickModel(SystemModelSlot.GameTemplate);
                return;
            }

            var ownRemoved = _ownTemplate is not null;
            _settings.Save(this,
                [new ConfigEdit(ConfigFileKind.Systems, ["systems", _systemId, "game_model"], choice.Id == ThemesChoice ? null : choice.Id)],
                choice.Id == ThemesChoice ? "Saved: the theme chooses. Reloading the theme…" : $"Saved: {choice.Id}. Reloading the theme…",
                then: saved =>
                {
                    // The user's own template would still beat the choice, so it goes.
                    if (ownRemoved)
                    {
                        _ = Task.Run(async () =>
                        {
                            await options.Models.RemoveSystemModelAsync(_systemId, SystemModelSlot.GameTemplate, CancellationToken.None).ConfigureAwait(false);
                            _settings.Ui.Queue.Post(() =>
                            {
                                options.SystemModelsChanged();
                                LoadInfo();
                            });
                        });
                        return;
                    }

                    options.SystemModelsChanged();
                });
        }));
    }

    /// <summary>The template the theme gives the system: the active theme's choice, else the base theme's.</summary>
    private static string? ThemeDefault(Launcher.Core.Theming.ModelResolver resolver, string systemId)
    {
        return Chosen(resolver.Active) ?? Chosen(resolver.Base);

        string? Chosen(Launcher.Core.Theming.Theme theme) =>
            theme.Systems.TryGetValue(systemId, out var entry) && entry.GameTemplate is { } id ? id : theme.Defaults.GameTemplate;
    }

    // ---- Scraping --------------------------------------------------------------------------------------

    /// <summary>The scrape rows, in order: every game, then the games without a front cover, a screenshot, or a recent scrape (2026-10-04).</summary>
    private static readonly SystemScrapeFilter[] ScrapeFilters =
        [SystemScrapeFilter.All, SystemScrapeFilter.NoCover, SystemScrapeFilter.NoScreenshot, SystemScrapeFilter.NotRecent];

    private static int RecentDays => (int)ScrapeService.RecentScrape.TotalDays;

    private static string ScrapeTitle(SystemScrapeFilter filter) => filter switch
    {
        SystemScrapeFilter.NoCover => "Scrape games without a front cover",
        SystemScrapeFilter.NoScreenshot => "Scrape games without a screenshot",
        SystemScrapeFilter.NotRecent => string.Create(CultureInfo.InvariantCulture, $"Scrape games not scraped in the last {RecentDays} days"),
        _ => "Scrape this system",
    };

    /// <summary>The media kind a filter's games lack, or null.</summary>
    private static string? KindOf(SystemScrapeFilter filter) => filter switch
    {
        SystemScrapeFilter.NoCover => MediaKinds.Cover,
        SystemScrapeFilter.NoScreenshot => MediaKinds.Screenshot,
        _ => null,
    };

    private void ShowScrapeState()
    {
        var running = _settings.Jobs.Scraping;
        foreach (var (row, filter) in _scrapeRows)
        {
            row.Value = running ? "Running" : null;
            if (_count is not { } count)
            {
                continue;
            }

            row.Detail = count.Games == 0
                ? "No games yet: rescan it first"
                : filter == SystemScrapeFilter.All
                    ? string.Create(CultureInfo.InvariantCulture, $"{Games(count.Games)}; {count.Missing:N0} never scraped, not found or without a front cover")
                    : string.Create(CultureInfo.InvariantCulture, $"{Games(count.Of(filter))} of {count.Games:N0}; only the media they're missing is downloaded");
        }
    }

    private static string Games(int count) => count == 1 ? "1 game" : string.Create(CultureInfo.InvariantCulture, $"{count:N0} games");

    /// <summary>Counts again, says how many games and which providers, and asks before it starts.</summary>
    private void ScrapeSystem(SystemScrapeFilter filter)
    {
        var jobs = _settings.Jobs;
        if (jobs.Scraping)
        {
            ShowStatus("A scrape is already running: it's on the progress card, and in Settings.", UiStyle.Dim, 4);
            return;
        }

        var name = _settings.Services.Config.FindSystem(_systemId)?.Name ?? _systemId;
        foreach (var (row, rowFilter) in _scrapeRows)
        {
            if (rowFilter == filter)
            {
                row.Value = "Counting…";
            }
        }

        var systemId = _systemId;
        _ = Task.Run(async () =>
        {
            string? failure = null;
            (SystemScrapeCount Count, IReadOnlyList<ProviderStatus> Providers) preview = default;
            try
            {
                preview = await jobs.PreviewSystemAsync(systemId, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                failure = e.Message;
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this) || Layer?.Top != this)
                {
                    return;
                }

                _count = preview.Count ?? _count;
                ShowScrapeState();
                if (failure is not null)
                {
                    ConfirmDialog.Tell(Layer, "Couldn't count the games", failure);
                    return;
                }

                AskToScrape(name, filter, preview.Count!, preview.Providers!);
            });
        });
    }

    private void AskToScrape(string name, SystemScrapeFilter filter, SystemScrapeCount count, IReadOnlyList<ProviderStatus> providers)
    {
        if (count.Games == 0)
        {
            ConfirmDialog.Tell(Layer, "Nothing to scrape", $"{name} has no games in the library yet. Check its ROM folders, then rescan.");
            return;
        }

        var games = count.Of(filter);
        if (games == 0)
        {
            ConfirmDialog.Tell(Layer, "Nothing to scrape", filter switch
            {
                SystemScrapeFilter.NoCover => $"Every game of {name} has a front cover.",
                SystemScrapeFilter.NoScreenshot => $"Every game of {name} has a screenshot.",
                _ => string.Create(CultureInfo.InvariantCulture, $"Every game of {name} was scraped in the last {RecentDays} days."),
            });
            return;
        }

        var usable = providers.Where(p => p.InOrder && p.State == ProviderState.Ready).ToList();
        if (usable.Count == 0)
        {
            ConfirmDialog.Ask(Layer, "No provider can scrape yet",
                "None of the providers you use has its credentials yet. Add them in Settings > Scraping first.",
                "Open Scraping", "Not now", yes =>
                {
                    if (yes)
                    {
                        Layer.Push(new ScrapingPage(_settings));
                    }
                });
            return;
        }

        var text = new StringBuilder();
        switch (filter)
        {
            case SystemScrapeFilter.All:
                text.Append(CultureInfo.InvariantCulture, $"Every game of {name} is looked up: {Games(count.Games)}. ");
                text.Append(count.Missing == 0
                    ? "All of them have been scraped before, so each is fetched again by its match, not searched for."
                    : count.Missing == count.Games
                        ? "None of them has been scraped successfully yet (or each has no front cover)."
                        : string.Create(CultureInfo.InvariantCulture, $"{count.Missing:N0} have never been scraped, weren't found or have no front cover; the others are fetched again by their match."));
                break;
            case SystemScrapeFilter.NotRecent:
                text.Append(games == count.Games
                    ? string.Create(CultureInfo.InvariantCulture, $"None of {name}'s {Games(count.Games)} has been scraped in the last {RecentDays} days, so every one is looked up.")
                    : string.Create(CultureInfo.InvariantCulture, $"{games:N0} of {name}'s {Games(count.Games)} haven't been scraped in the last {RecentDays} days, or ever: those are looked up, and the {count.Games - games:N0} scraped since are skipped."));
                break;
            default:
                var kind = GameMediaPanel.SlotName(KindOf(filter)!).ToLowerInvariant();
                text.Append(games == count.Games
                    ? string.Create(CultureInfo.InvariantCulture, $"None of {name}'s {Games(count.Games)} has a {kind}, so every one is looked up.")
                    : string.Create(CultureInfo.InvariantCulture, $"{games:N0} of {name}'s {Games(count.Games)} have no {kind}: those are looked up, and the {count.Games - games:N0} with one are skipped."));
                break;
        }

        text.Append(" Each game gets only the media it's missing, and its metadata is refreshed.");
        if (KindOf(filter) is { } wanted && !_settings.Services.Config.Settings.Scraping.Media.Contains(wanted))
        {
            text.Append(CultureInfo.InvariantCulture, $" {GameMediaPanel.SlotName(wanted)}s aren't in your media to scrape, though, so none is downloaded: turn them on in Settings > Scraping > Media to scrape.");
        }

        text.Append("\n\nThey'll be looked up ").Append(usable[0].Id == ScraperIds.WebPage
            ? "on each game's own web page"
            : "with " + string.Join(", then ", usable.Select(p => p.DisplayName))).Append('.');
        foreach (var skipped in providers.Where(p => p.InOrder && p.State != ProviderState.Ready))
        {
            text.Append(' ').Append(ScrapingPage.SkippedNote(skipped));
        }

        text.Append("\n\nYour own images and edits are kept. It runs in the background: you can keep browsing, and its games update in the grid as they're done.");
        ConfirmDialog.Ask(Layer, string.Create(CultureInfo.InvariantCulture, $"Scrape {Games(games)}?"), text.ToString(), "Start scraping", "Not now", yes =>
        {
            if (yes && !_settings.Jobs.ScrapeSystem(_systemId, filter))
            {
                ShowStatus("A scrape is already running.", UiStyle.Warning, 4);
            }
        });
    }

    // ---- Gamelist import -------------------------------------------------------------------------------

    private void ShowImportState()
    {
        if (_import is not null)
        {
            _import.Value = _settings.Jobs.Importing ? "Running" : null;
        }
    }

    /// <summary>Looks for the system's gamelists (its ROM folders, then ES-DE's own folder), then reads the one chosen.</summary>
    private void ImportGamelist()
    {
        var jobs = _settings.Jobs;
        if (jobs.Importing)
        {
            ShowStatus("A gamelist is already being imported: it's on the progress card.", UiStyle.Dim, 4);
            return;
        }

        var service = jobs.Gamelists;
        var systemId = _systemId;
        _import!.Value = "Looking…";
        _ = Task.Run(async () =>
        {
            IReadOnlyList<string> found = [];
            string? failure = null;
            try
            {
                found = await service.FindAsync(systemId, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                failure = e.Message;
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this) || Layer?.Top != this)
                {
                    return;
                }

                ShowImportState();
                if (failure is not null)
                {
                    ConfirmDialog.Tell(Layer, "Couldn't look for a gamelist", failure);
                    return;
                }

                ChooseGamelist(found);
            });
        });
    }

    private void ChooseGamelist(IReadOnlyList<string> found)
    {
        if (found.Count == 0)
        {
            PickGamelist();
            return;
        }

        if (found.Count == 1)
        {
            ReadGamelist(found[0]);
            return;
        }

        var choices = found.Select(f => new Choice(f, f)).ToList();
        choices.Add(new Choice(OtherGamelist, "Choose a file…", "A gamelist.xml somewhere else"));
        Layer.Push(new ChoicePanel("Which gamelist?", $"Found for {SystemName()}", choices, found[0], choice =>
        {
            if (choice.Id == OtherGamelist)
            {
                PickGamelist();
            }
            else
            {
                ReadGamelist(choice.Id);
            }
        }));
    }

    private void PickGamelist()
    {
        var system = _settings.Services.Config.FindSystem(_systemId);
        FilePicker.Open(_settings.Ui, new PickerRequest(
            $"A gamelist for {SystemName()}",
            PickerMode.File,
            PickerUses.Gamelist,
            ReadGamelist,
            Filter: FileFilter.Gamelists,
            Start: system is { RomDirs.Count: > 0 } ? system.RomDirs[0] : null,
            Subtitle: "Its games are matched with those in this system's ROM folders"));
    }

    /// <summary>Reads the gamelist and works out what it would add, off the main thread, then asks.</summary>
    private void ReadGamelist(string file)
    {
        var service = _settings.Jobs.Gamelists;
        var systemId = _systemId;
        ShowStatus("Reading the gamelist…", UiStyle.Dim);
        _ = Task.Run(async () =>
        {
            GamelistPlan? plan = null;
            string? failure = null;
            try
            {
                plan = await service.PlanAsync(systemId, file, CancellationToken.None).ConfigureAwait(false);
                failure = plan.Error;
            }
            catch (Exception e)
            {
                failure = e.Message;
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this) || Layer is null)
                {
                    return;
                }

                ShowStatus(null);
                if (failure is not null || plan is null)
                {
                    ConfirmDialog.Tell(Layer, "Couldn't read the gamelist", failure ?? file);
                    return;
                }

                AskToImport(plan);
            });
        });
    }

    private void AskToImport(GamelistPlan plan)
    {
        var name = SystemName();
        if (plan.InLibrary == 0)
        {
            ConfirmDialog.Tell(Layer, "Nothing to import", plan.Entries == 0
                ? $"{plan.File}\n\nThe gamelist has no games."
                : $"{plan.File}\n\nNone of its {Games(plan.Entries)} is in the library. Check {name}'s ROM folders and rescan it, then import again.");
            return;
        }

        if (plan.Games.Count == 0)
        {
            ConfirmDialog.Tell(Layer, "Nothing new to import",
                $"{plan.File}\n\nEvery game it lists already has what it offers: a title and metadata (scraped or yours), and each kind of image and video.");
            return;
        }

        var text = new StringBuilder();
        text.Append(plan.File).Append("\n\n");
        text.Append(plan.InLibrary == plan.Entries
            ? plan.Entries == 1 ? "Its game is in the library" : string.Create(CultureInfo.InvariantCulture, $"All {plan.Entries:N0} of its games are in the library")
            : string.Create(CultureInfo.InvariantCulture, $"{plan.InLibrary:N0} of its {Games(plan.Entries)} are in the library"));
        text.Append(plan.NotInLibrary == 0
            ? ". "
            : string.Create(CultureInfo.InvariantCulture, $"; {plan.NotInLibrary:N0} aren't (not scanned yet, or in another folder). "));
        if (plan.WithMetadata > 0)
        {
            text.Append(CultureInfo.InvariantCulture, $"{Games(plan.WithMetadata)} get titles and metadata where they have none, saved as your own edits: scraping won't replace them, and Reset this game removes them.");
        }

        if (plan.Files > 0)
        {
            var kinds = plan.FilesByKind();
            var parts = new List<string>();
            foreach (var (kind, label) in (ReadOnlySpan<(string, string)>)[(MediaKinds.Cover, "covers"), (MediaKinds.Screenshot, "screenshots"), (MediaKinds.Logo, "logos"), (MediaKinds.Video, "videos"), (MediaKinds.Manual, "manuals")])
            {
                if (kinds.TryGetValue(kind, out var count))
                {
                    parts.Add(string.Create(CultureInfo.InvariantCulture, $"{count:N0} {label}"));
                }
            }

            text.Append("\n\nUp to ").Append(parts.Count == 1 ? parts[0] : string.Join(", ", parts[..^1]) + " and " + parts[^1]);
            text.Append(" are copied into the launcher's media folder. The gamelist's own files aren't moved or changed, and images a game already has are kept.");
        }

        if (plan.Favourites > 0 || plan.Matches > 0)
        {
            text.Append("\n\n");
            if (plan.Favourites > 0)
            {
                text.Append(CultureInfo.InvariantCulture, $"{plan.Favourites:N0} become favourites. ");
            }

            if (plan.Matches > 0)
            {
                text.Append(CultureInfo.InvariantCulture, $"{Games(plan.Matches)} get their ScreenScraper match, so a scrape fetches them by id.");
            }
        }

        if (plan.Hidden > 0)
        {
            text.Append(CultureInfo.InvariantCulture, $"\n\n{Games(plan.Hidden)} it hides stay shown: the launcher can't hide games yet.");
        }

        text.Append("\n\nIt runs in the background: you can keep browsing, and the games update as it goes.");
        ConfirmDialog.Ask(Layer, $"Import {Games(plan.Games.Count)}?", text.ToString(), "Import", "Not now", yes =>
        {
            if (yes && !_settings.Jobs.ImportGamelist(plan))
            {
                ShowStatus("A gamelist is already being imported.", UiStyle.Warning, 4);
            }
        });
    }

    private string SystemName() => _settings.Services.Config.FindSystem(_systemId)?.Name ?? _systemId;
}

/// <summary>The tabs of a system's options from the grid (<see cref="SystemPage.OpenTabs"/>), each a part of the page.</summary>
public enum SystemTab
{
    Folders,
    Emulator,
    GamesView,
    Models,
    Scraping,

    /// <summary>Importing a gamelist, and cleaning up unused media.</summary>
    Media,
}

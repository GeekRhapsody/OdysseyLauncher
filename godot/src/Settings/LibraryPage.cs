using System;
using System.Collections.Generic;
using System.Linq;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Files;
using Launcher.Core.Library;

namespace Launcher.App.Settings;

/// <summary>
/// Settings, Library (2026-11-07): the ROM root and the media folder, adding a browser game (2026-12-28), the players' profiles (2026-12-03), a RomM server
/// (2026-12-09), the rescans, whether the library is scanned at launch, and whether Steam's installed games are found
/// (2026-12-17). Changing the root rescans every system that uses it. Running jobs show on their cards, top right (spike:
/// the settings' main page, which listed them to cancel, made way for the settings screen's tabs).
/// </summary>
public sealed partial class LibraryPage : ListPanel
{
    private readonly SettingsController _settings;
    private readonly SettingRow _root;
    private readonly SettingRow _media;
    private readonly SettingRow _profiles;
    private readonly SettingRow _romm;
    private readonly SettingRow _rescan;
    private readonly SettingRow _rescanMedia;
    private readonly SettingRow _scanAtLaunch;
    private readonly SettingRow _findSteamGames;
    private readonly SettingRow _findSteamNow;
    private readonly BrowserGameForm _addBrowserGame;

    public LibraryPage(SettingsController settings)
        : base("Library")
    {
        _settings = settings;
        Subtitle = "Where your games and media are, and when they're scanned";

        AddSection("Folders");
        _root = AddRow("ROM root", value: "Change", activated: ChooseRoot);
        _media = AddRow("Media folder", activated: () => Layer.Push(new MediaFolderPage(_settings)));
        _media.Opens = true;
        AddNote("Each system's games are in a folder named after it under the ROM root (megadrive, snes…). A system can have folders of its own: Settings > Systems, then the system.");

        AddSection("Browser games");
        _addBrowserGame = new BrowserGameForm(settings, this);
        AddRow("Add a browser game", "A game on a web page, played full screen with your pad: type or paste the page's address",
            activated: () => AddBrowserGame(string.Empty)).Opens = true;

        AddSection("Players");
        _profiles = AddRow("Profiles", activated: () => Layer.Push(new ProfilesPage(_settings)));
        _profiles.Opens = true;

        AddSection("RomM");
        _romm = AddRow("RomM server", activated: () => Layer.Push(new RommPage(_settings)));
        _romm.Opens = true;

        AddSection("Achievements");
        AddRow("RetroAchievements", "The launcher's key, for each player's own achievements on a game's page",
            activated: () => Layer.Push(new ProviderPage(_settings, Launcher.Core.RetroAchievements.RaService.Provider))).Opens = true;

        AddSection("Firmware");
        AddRow("Firmware", "Check each system's BIOS and firmware files, and download missing ones from your RomM server",
            activated: () => Layer.Push(new FirmwareOverviewPage(_settings))).Opens = true;

        AddSection("Scanning");
        _rescan = AddRow("Rescan the library", "Look for new, moved and removed games in every ROM folder, and for media only where there are new games",
            activated: () => Rescan(RescanMedia.SystemsWithNewGames));
        _rescanMedia = AddRow("Rescan the library and media", "Every ROM folder and every media folder: for art, videos or models you added or removed yourself",
            activated: () => Rescan(RescanMedia.All));
        _scanAtLaunch = AddRow("Rescan when the launcher starts", "Look for new and removed games in the ROM folders, in the background, each time the launcher starts",
            activated: () => SetScanAtLaunch(null));
        _scanAtLaunch.Adjuster = direction => SetScanAtLaunch(direction > 0);
        _findSteamGames = AddRow("Find installed Steam games", "At each rescan, add installed Steam games to the Steam system, and remove uninstalled ones",
            activated: () => SetFindSteamGames(null));
        _findSteamGames.Adjuster = direction => SetFindSteamGames(direction > 0);
        _findSteamNow = AddRow("Find Steam games now", "Look for games installed or uninstalled in Steam since the last rescan",
            activated: FindSteamGamesNow);

        SetHints(CommonHints.ChooseChangeBack);
        _settings.ConfigApplied += OnConfigApplied;
        _settings.Jobs.Jobs.Changed += ShowJobs;
        _settings.Romm!.Changed += Refresh;
        Refresh();
        ShowJobs();
    }

    /// <param name="address">Typed already: <c>--open=browser-game</c>'s.</param>
    public void AddBrowserGame(string address) => _addBrowserGame.Open(address);

    public override void OnRevealed() => Refresh();

    public override void OnClosed()
    {
        _settings.ConfigApplied -= OnConfigApplied;
        _settings.Jobs.Jobs.Changed -= ShowJobs;
        _settings.Romm!.Changed -= Refresh;
    }

    private void OnConfigApplied(AppConfig config) => Refresh();

    private void Refresh()
    {
        var services = _settings.Services;
        var config = services.Config;
        var custom = config.Systems.Count(s => s.RomDirSource == RomDirSource.Configured);
        _root.Detail = custom == 0
            ? $"{config.Settings.RomRoot}, a folder per system"
            : $"{config.Settings.RomRoot}; {custom} system{(custom == 1 ? " has" : "s have")} its own";
        _media.Detail = config.Settings.MediaDir is null
            ? $"{services.Library.MediaDir}, the default: covers, videos and models"
            : $"{services.Library.MediaDir}: covers, videos and models";
        var profiles = config.Settings.Profiles;
        _profiles.Detail = profiles.Current is { } current
            ? $"Playing as {current.Name} · {profiles.List.Count} profile{(profiles.List.Count == 1 ? string.Empty : "s")}, each with their own saves"
            : "None: everyone shares the saves, favourites and play history";
        (_romm.Value, _romm.ValueColour, _romm.Detail) = RommPage.Describe(_settings.Romm!);
        _scanAtLaunch.Switch = config.Settings.Scanning.ScanAtLaunch;
        _findSteamGames.Switch = config.Settings.Scanning.FindSteamGames;
    }

    private void ShowJobs()
    {
        var scanning = _settings.Jobs.ScanningMedia;
        _rescan.Value = scanning == RescanMedia.SystemsWithNewGames ? "Running" : null;
        _rescanMedia.Value = scanning == RescanMedia.All ? "Running" : null;
    }

    private void ChooseRoot()
    {
        var usesRoot = UsesRomRoot(_settings.Services.Config);
        ChooseRomRoot(_settings, this, usesRoot.Count == 0 ? "ROM root saved." : "ROM root saved. Rescanning the systems that use it…", result =>
        {
            if (result.ChangedFiles.Count > 0 && usesRoot.Count > 0)
            {
                _settings.Rescan?.Invoke(usesRoot, RescanMedia.All);
            }
        });
    }

    /// <summary>The systems whose ROM folder is the ROM root's, which a new root rescans.</summary>
    internal static List<string> UsesRomRoot(AppConfig config) =>
        config.Systems.Where(s => s.RomDirSource == RomDirSource.Default).Select(s => s.Id).ToList();

    /// <summary>Picks and saves <c>[paths] rom_root</c>; <paramref name="then"/> runs once it's saved. Also the setup's (P4), which rescans when it ends.</summary>
    internal static void ChooseRomRoot(SettingsController settings, UiPanel from, string saved, Action<ConfigSaveResult> then)
    {
        FilePicker.Open(settings.Ui, new PickerRequest(
            "Choose the ROM root",
            PickerMode.Folder,
            PickerUses.RomRoot,
            folder => settings.Save(from,
                [new ConfigEdit(ConfigFileKind.Settings, ["paths", "rom_root"], ConfigWriter.PathValue(folder))],
                saved,
                then,
                check: () => ConfigInput.CheckFolder(folder)),
            Start: settings.Services.Config.Settings.RomRoot,
            Subtitle: "Open the folder that holds a folder per system, then press X or choose Use this folder"));
    }

    /// <param name="media">Every media folder, or only those of systems with new games.</param>
    private void Rescan(RescanMedia media)
    {
        if (_settings.Jobs.Scanning)
        {
            ShowStatus("A scan is already running: it's on the progress card.", UiStyle.Dim, 4);
            return;
        }

        _settings.Rescan?.Invoke(null, media);
    }

    /// <param name="on">Scanned at launch or not; null turns it the other way. It's saved as <c>[scanning] scan_at_launch</c>.</param>
    private void SetScanAtLaunch(bool? on)
    {
        var current = _settings.Services.Config.Settings.Scanning.ScanAtLaunch;
        var wanted = on ?? !current;
        if (current == wanted)
        {
            return;
        }

        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["scanning", "scan_at_launch"], wanted)],
            wanted ? "The library is rescanned each time the launcher starts." : "The library isn't rescanned when the launcher starts (only systems never scanned are).");
    }

    /// <summary>A rescan of the Steam system alone, which finds Steam's games first (A5, "Finding Steam's games").</summary>
    private void FindSteamGamesNow()
    {
        if (!_settings.Services.Config.Settings.Scanning.FindSteamGames)
        {
            ShowStatus("Turn on Find installed Steam games first.", UiStyle.Dim, 4);
            return;
        }

        if (_settings.Jobs.Scanning)
        {
            ShowStatus("A scan is already running: it's on the progress card.", UiStyle.Dim, 4);
            return;
        }

        _settings.Rescan?.Invoke([SteamLibrarySync.SystemId], RescanMedia.SystemsWithNewGames);
    }

    /// <param name="on">Found or not; null turns it the other way. It's saved as <c>[scanning] find_steam_games</c>.</param>
    private void SetFindSteamGames(bool? on)
    {
        var current = _settings.Services.Config.Settings.Scanning.FindSteamGames;
        var wanted = on ?? !current;
        if (current == wanted)
        {
            return;
        }

        // Turned on, Steam's games are scanned at once (with the setting applied); turned off, the shortcuts found stay, as ordinary files.
        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["scanning", "find_steam_games"], wanted)],
            wanted ? "Adding your installed Steam games to the Steam system…" : "Steam's games aren't looked for any more. The ones already found stay; delete any you don't want.",
            then: _ =>
            {
                if (wanted && !_settings.Jobs.Scanning)
                {
                    _settings.Rescan?.Invoke([SteamLibrarySync.SystemId], RescanMedia.SystemsWithNewGames);
                }
            });
    }
}

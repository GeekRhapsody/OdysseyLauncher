using System.Collections.Generic;
using Godot;
using Launcher.App.Settings;
using Launcher.Core.Config;
using Launcher.Core.Library;

namespace Launcher.App.Boot;

// The setup (P4, A5 Profiles, "The setup"): with no profile, the launcher opens on it, and the library's first scans
// wait for it, as its ROMs folder may change; then the emulators' saves are copied into the profile it made.
public partial class Main
{
    private SetupWizard? _setup;

    /// <summary>The warm-up's scans were held back for the setup, and run when it ends.</summary>
    private bool _scansHeld;

    /// <summary>
    /// With no profile, opens the setup (once the settings are built, as the start-up picker is): not for
    /// <c>--launch</c>, a bench, <c>--start-system</c> or <c>--open</c>, which run with no profile (the headless case).
    /// </summary>
    private bool StartSetup()
    {
        if (_services!.Config.Settings.Profiles.List.Count > 0
            || _options.LaunchRequested || _options.BenchRequested || _options.StartSystem is not null || _options.Open is not null)
        {
            return false;
        }

        OpenSetup();
        return true;
    }

    /// <summary>The setup, over everything; also <c>--open=setup</c>, which saves for real (use a copy of a user folder).</summary>
    private void OpenSetup()
    {
        _ui!.CloseAll();
        _setup = new SetupWizard(_settings!, () => OpenPowerMenu(withPicker: false), FinishSetup);
        GD.Print("Profiles: the setup.");
        _ui.Push(_setup);
    }

    /// <summary>
    /// The setup's Finish: the scans held back run (a new ROMs folder rescans the systems that use it, every media
    /// folder, as the Library page's change does), and once they end the emulators' saves are copied into
    /// <paramref name="profile"/>, as they read the library's games, which a new install has none of before; not when its
    /// saves aren't managed (P5).
    /// </summary>
    private void FinishSetup(Profile profile, bool romRootChanged)
    {
        _setup = null;
        var jobs = _jobs!;
        if (romRootChanged && LibraryPage.UsesRomRoot(_services!.Config) is { Count: > 0 } usesRoot)
        {
            _navigator!.Rescan(usesRoot, RescanMedia.All);
        }
        else if (_scansHeld)
        {
            StartScans();
        }

        _scansHeld = false;
        if (!profile.ManageSaves)
        {
            return;
        }

        if (!jobs.Scanning)
        {
            jobs.CopySavesInto(profile);
            return;
        }

        void Copy(IReadOnlyList<SystemSummary>? systems, string? error)
        {
            jobs.ScanCompleted -= Copy;
            jobs.CopySavesInto(profile);
        }

        jobs.ScanCompleted += Copy;
    }

    /// <summary>
    /// The warm-up's scans (A3: nothing is scanned at boot): the systems never scanned, in the background, or every
    /// system with <c>[scanning] scan_at_launch</c>; else the derivatives with none are baked now. Both are "Rescan the
    /// library" (2026-10-18): media folders only where there are new games, as there are in a first scan.
    /// </summary>
    private void StartScans()
    {
        var services = _services!;
        var unscanned = new List<string>();
        foreach (var system in services.Systems)
        {
            if (system.ScannedAt is null)
            {
                unscanned.Add(system.SystemId);
            }
        }

        if (services.Config.Settings.Scanning.ScanAtLaunch)
        {
            _navigator!.Rescan(null, RescanMedia.SystemsWithNewGames);
        }
        else if (unscanned.Count > 0)
        {
            _navigator!.Rescan(unscanned.Count == services.Systems.Count ? null : unscanned, RescanMedia.SystemsWithNewGames);
        }
        else
        {
            _navigator!.BakeDerivatives();
        }
    }
}

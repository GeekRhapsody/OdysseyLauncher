using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;

namespace Launcher.App.Settings;

/// <summary>
/// Settings, Library, Firmware (F1): the systems with games whose emulator needs firmware (the owner's request: none
/// that needs none, or whose emulator isn't installed), each with its firmware in a line; A opens the system's
/// <see cref="FirmwarePage"/>. Every system is checked on a worker, then the rows are made.
/// </summary>
public sealed partial class FirmwareOverviewPage : ListPanel
{
    private readonly SettingsController _settings;
    private int _generation;

    public FirmwareOverviewPage(SettingsController settings)
        : base("Firmware")
    {
        _settings = settings;
        Subtitle = "The BIOS and firmware files each system's emulator uses";
        SetHints(CommonHints.ChooseBack);
        AddNote("Checking…", UiStyle.Dim);
        Check();
    }

    public override void OnRevealed() => Check();

    private void Check()
    {
        var generation = ++_generation;
        var services = _settings.Services;
        var config = services.Config;
        var systems = services.Systems.Where(s => s.GameCount > 0).OrderBy(s => s.Name, StringComparer.CurrentCultureIgnoreCase).ToList();
        _ = Task.Run(() =>
        {
            var found = new List<(string Id, string Name, string Summary)>();
            foreach (var system in systems)
            {
                try
                {
                    if (services.Firmware.CheckSystem(config, system.SystemId) is { } report)
                    {
                        found.Add((system.SystemId, system.Name, FirmwarePage.Summary(report)));
                    }
                }
                catch (Exception e) when (e is IOException or UnauthorizedAccessException)
                {
                    GD.PushWarning($"Firmware: {system.SystemId}'s couldn't be checked: {e.Message}");
                    found.Add((system.SystemId, system.Name, $"It couldn't be checked: {e.Message}"));
                }
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (IsInstanceValid(this) && generation == _generation)
                {
                    Show(found);
                }
            });
        });
    }

    private void Show(List<(string Id, string Name, string Summary)> systems)
    {
        ClearRows(out var focused);
        foreach (var (id, name, summary) in systems)
        {
            AddRow(name, summary, activated: () => Layer.Push(new FirmwarePage(_settings, id))).Opens = true;
        }

        AddNote(systems.Count == 0
            ? "None of your systems' emulators needs firmware the launcher knows of (or they aren't installed)."
            : "Only the files the launcher knows each emulator needs: RetroArch's cores, PCSX2 and DuckStation for now. Systems that need none aren't listed.");
        FocusRow(Math.Max(focused, 0));
    }
}

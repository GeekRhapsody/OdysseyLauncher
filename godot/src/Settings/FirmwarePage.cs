using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Firmware;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// One system's firmware (F1; ARCHITECTURE.md A5, "Firmware"): each file its emulator expects, here, another version
/// or missing, read on a worker. A missing file the RomM server has downloads with A (a folder the emulator searches
/// offers the server's dumps to choose from); another version is replaced with the server's right one only when asked,
/// the old file kept as <c>.odyssey-backup</c>. An Admin's page, as all of Settings (P2).
/// </summary>
public sealed partial class FirmwarePage : ListPanel
{
    private readonly SettingsController _settings;
    private readonly string _systemId;
    private int _generation;
    private bool _busy;

    public FirmwarePage(SettingsController settings, string systemId)
        : base("Firmware")
    {
        _settings = settings;
        _systemId = systemId;
        Subtitle = settings.Services.Config.FindSystem(systemId)?.Name ?? systemId;
        SetHints(CommonHints.ChooseBack);
        AddNote("Checking…", UiStyle.Dim);
        Reload();
    }

    /// <summary>A system's firmware in a line: what's missing or another version, for the pages that open this one. Worker.</summary>
    public static string Summary(FirmwareReport? report)
    {
        if (report is null)
        {
            return "Nothing to check: its emulator needs no firmware the launcher knows of, or isn't installed";
        }

        var missing = report.Files.Count(f => f.State == FirmwareState.Missing);
        var required = report.MissingRequired.Count;
        var other = report.Files.Count(f => f.State == FirmwareState.OtherVersion);
        return missing == 0 && other == 0 ? $"Everything {report.Target.EmulatorName} uses is there"
            : string.Join(" · ", new[]
            {
                required > 0 ? $"{required} required missing" : null,
                missing > required ? $"{missing - required} optional missing" : null,
                other > 0 ? $"{other} another version" : null,
            }.Where(s => s is not null));
    }

    /// <summary>The check and, while the server is online, its files, on a worker; then the rows.</summary>
    private void Reload()
    {
        var generation = ++_generation;
        var services = _settings.Services;
        var config = services.Config;
        var romm = _settings.Romm is { Status.State: RommState.Online } link ? link.Service : null;
        var systemId = _systemId;
        _ = Task.Run(async () =>
        {
            FirmwareReport? report = null;
            IReadOnlyList<RommFirmware> files = [];
            string? problem = null;
            try
            {
                report = services.Firmware.CheckSystem(config, systemId);
                if (romm is not null && report is not null && report.Files.Any(f => f.State != FirmwareState.Present))
                {
                    files = await romm.GetFirmwareAsync(systemId, CancellationToken.None).ConfigureAwait(false);
                }
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or ProviderException or HttpRequestException or InvalidOperationException or TaskCanceledException)
            {
                GD.PushWarning($"Firmware: {systemId}'s couldn't all be read: {e.Message}");
                problem = e.Message;
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (IsInstanceValid(this) && generation == _generation)
                {
                    Show(report, files, romm, problem);
                }
            });
        });
    }

    private void Show(FirmwareReport? report, IReadOnlyList<RommFirmware> files, RommService? romm, string? problem)
    {
        ClearRows(out var focused);
        if (report is null)
        {
            AddNote(problem ?? $"{Subtitle}'s emulator needs no firmware the launcher knows of, or isn't installed.");
            return;
        }

        AddSection($"{report.Target.EmulatorName}: {report.Target.Folder}");
        foreach (var status in report.Files)
        {
            AddFile(status, RommFirmwareMatcher.Match(status, files), romm);
        }

        AddNote(romm is null
            ? "Your RomM server isn't connected or reachable, so nothing can be downloaded from it now."
            : problem ?? "A: download a missing file from your RomM server, or replace another version with the right one.");
        FocusRow(Math.Max(focused, 0));
    }

    private void AddFile(FirmwareStatus status, IReadOnlyList<RommFirmwareMatch> matches, RommService? romm)
    {
        var file = status.File;
        var detail = file.Description is { Length: > 0 } d && d != file.Path ? d : null;
        var (value, colour) = status.State switch
        {
            FirmwareState.Present => ("Here", UiStyle.Good),
            FirmwareState.OtherVersion => ("Another version", UiStyle.Warning),
            _ => (file.Required ? "Missing" : "Missing (optional)", file.Required ? UiStyle.Bad : UiStyle.Dim),
        };
        var sameDump = matches.Where(m => m.Kind == RommFirmwareMatchKind.SameDump).ToList();
        Action? activated = romm is null ? null
            : status.State == FirmwareState.Missing && matches.Count > 0 ? () => Download(romm, status, matches)
            : status.State == FirmwareState.OtherVersion && sameDump.Count > 0 ? () => AskToReplace(romm, status, sameDump[0])
            : null;
        if (activated is not null)
        {
            detail = (detail is null ? string.Empty : detail + " · ") + (status.State == FirmwareState.Missing ? "On your RomM server: A downloads it" : "Your RomM server has the right one: A replaces it");
        }

        var row = AddRow(file.Folder && file.Path == "." ? "Any dump, in this folder" : file.Path, detail, value, activated);
        row.ValueColour = colour;
    }

    /// <summary>The best file, or for a folder with several dumps on the server, the one chosen.</summary>
    private void Download(RommService romm, FirmwareStatus status, IReadOnlyList<RommFirmwareMatch> matches)
    {
        if (!status.File.Folder || matches.Count == 1)
        {
            Run(() => romm.DownloadFirmwareAsync(matches[0], CancellationToken.None), $"{matches[0].File.FileName} downloaded.");
            return;
        }

        var choices = matches.Select((m, i) => new Choice(i.ToString(System.Globalization.CultureInfo.InvariantCulture), m.File.FileName,
            $"{UiStyle.Size(m.File.FileSizeBytes)}{(m.File.IsVerified ? " · RomM verified it" : string.Empty)}")).ToList();
        Layer.Push(new ChoicePanel("Which one?", "Your RomM server has more than one: they may be different regions or revisions", choices, null, choice =>
        {
            var match = matches[int.Parse(choice.Id, System.Globalization.CultureInfo.InvariantCulture)];
            Run(() => romm.DownloadFirmwareAsync(match, CancellationToken.None), $"{match.File.FileName} downloaded.");
        }));
    }

    private void AskToReplace(RommService romm, FirmwareStatus status, RommFirmwareMatch match) =>
        ConfirmDialog.Ask(Layer, $"Replace {status.File.FileName}?",
            $"It isn't a version the launcher knows. Your RomM server's {match.File.FileName} is, and would replace it; the one there now is kept beside it as {Path.GetFileName(status.Target)}{RommService.BackupSuffix}.",
            "Replace it", "Keep it", yes =>
            {
                if (yes)
                {
                    Run(() => romm.ReplaceFirmwareAsync(match, CancellationToken.None), $"{status.File.FileName} replaced.");
                }
            });

    /// <summary>A download or replace on the thread pool, then the page read again.</summary>
    private void Run(Func<Task> work, string done)
    {
        if (_busy)
        {
            return;
        }

        _busy = true;
        ShowStatus("Downloading…", UiStyle.Dim);
        _ = Task.Run(async () =>
        {
            string? problem = null;
            try
            {
                await work().ConfigureAwait(false);
            }
            catch (Exception e) when (e is RommDownloadException or InvalidOperationException or IOException or UnauthorizedAccessException)
            {
                GD.PushWarning($"Firmware: {e.Message}");
                problem = e.Message;
            }

            _settings.Ui.Queue.Post(() =>
            {
                _busy = false;
                if (!IsInstanceValid(this))
                {
                    return;
                }

                ShowStatus(problem ?? done, problem is null ? UiStyle.Good : UiStyle.Bad, 5);
                Reload();
            });
        });
    }
}

using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Firmware;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Launching;

/// <summary>
/// Before a launch whose emulator lacks a required firmware file (F1; ARCHITECTURE.md A5, "Firmware"): what's missing,
/// and download it from the RomM server (only when the server has every one: anyone may, as it only adds files), play
/// anyway, or cancel. Back cancels. A download goes on here, and the game starts once every file is in.
/// </summary>
public sealed partial class FirmwarePrompt : ListPanel
{
    private static readonly Hint[] Hints = [new("Choose", Prompt.Accept), new("Cancel", Prompt.Back)];

    private readonly MainThreadQueue _queue;
    private readonly RommService? _romm;
    private readonly IReadOnlyList<RommFirmwareMatch> _downloads;
    private readonly Action<bool> _done;
    private bool _answered;
    private bool _busy;

    /// <param name="downloads">The server's best file for each missing required one; empty when it hasn't them all (or is offline).</param>
    /// <param name="rommSetUp">A RomM server is set up, so the prompt says why nothing comes from it.</param>
    public FirmwarePrompt(
        GameDetails game, FirmwareReport report, MainThreadQueue queue, RommService? romm, IReadOnlyList<RommFirmwareMatch> downloads, bool rommSetUp, Action<bool> done)
        : base($"{report.Target.EmulatorName} needs its firmware", new Vector2(860, 0), dimBelow: true, scrolls: false)
    {
        _queue = queue;
        _romm = romm;
        _downloads = downloads;
        _done = done;
        Subtitle = $"{game.Title} may not start without it";
        var missing = report.MissingRequired;
        if (downloads.Count > 0 && romm is not null)
        {
            AddRow("Download it from your RomM server", $"{Count(missing.Count)} into {report.Target.Folder}, then {game.Title} starts", activated: Download);
        }

        AddRow("Play anyway", "The emulator may refuse to start, or the game may not work", activated: () => Answer(true));
        AddRow("Cancel", "Nothing starts", activated: () => Answer(false));
        AddNote($"Missing in {report.Target.Folder}: " + string.Join("; ", missing.Select(m => NameOf(m.File))) + "."
            + (downloads.Count > 0 ? string.Empty
                : rommSetUp ? " Your RomM server doesn't have it all, or can't be reached now, so put it there yourself."
                : " Put it there yourself."));
        SetHints(Hints);
    }

    public override void GoBack()
    {
        if (!_busy)
        {
            Answer(false);
        }
    }

    public override void OnClosed()
    {
        // Closed by something else (every panel closing): the launch doesn't go on.
        if (!_answered)
        {
            _answered = true;
            _done(false);
        }
    }

    /// <summary>A file as the player would know it: a folder's rule by its description ("A PlayStation 2 BIOS…"), else its path and description.</summary>
    private static string NameOf(FirmwareFile file) =>
        file.Folder && file.Path == "." ? file.Description ?? "a BIOS"
        : file.Description is { Length: > 0 } description && description != file.Path ? $"{file.Path} ({description})"
        : file.Path;

    private static string Count(int files) => files == 1 ? "1 file" : $"{files} files";

    private void Answer(bool go)
    {
        if (_answered || _busy)
        {
            return;
        }

        _answered = true;
        Close();
        _done(go);
    }

    /// <summary>Each file, one after another, on the thread pool; a failure is said here, leaving Play anyway and Cancel.</summary>
    private void Download()
    {
        if (_busy || _answered || _romm is not { } romm)
        {
            return;
        }

        _busy = true;
        ShowStatus("Downloading…", UiStyle.Dim);
        var downloads = _downloads;
        _ = Task.Run(async () =>
        {
            string? problem = null;
            foreach (var match in downloads)
            {
                try
                {
                    await romm.DownloadFirmwareAsync(match, CancellationToken.None).ConfigureAwait(false);
                }
                catch (Exception e) when (e is RommDownloadException or InvalidOperationException)
                {
                    GD.PushWarning($"Firmware: {match.File.FileName} couldn't be downloaded: {e.Message}");
                    problem = $"{match.File.FileName} couldn't be downloaded: {e.Message}";
                    break;
                }
            }

            _queue.Post(() => Downloaded(problem));
        });
    }

    private void Downloaded(string? problem)
    {
        _busy = false;
        if (!IsInstanceValid(this) || _answered)
        {
            return;
        }

        if (problem is null)
        {
            GD.Print($"Firmware: {_downloads.Count} file(s) downloaded from RomM before the launch.");
            Answer(true);
            return;
        }

        ShowStatus(problem, UiStyle.Bad);
    }
}

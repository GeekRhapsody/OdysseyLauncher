using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Launching;
using Launcher.Core.Firmware;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.App.Boot;

/// <summary>Firmware in the app (F1; ARCHITECTURE.md A5, "Firmware"): the prompt before a launch whose emulator lacks a required file.</summary>
public partial class Main
{
    /// <summary>After the warm-up: the built-in firmware list is read on a worker, so a system's page only looks it up.</summary>
    private static void ReadFirmwareList() => Task.Run(() =>
    {
        try
        {
            GD.Print($"Firmware: the list knows {FirmwareList.BuiltIn.Cores.Count} cores and {FirmwareList.BuiltIn.Emulators.Count} emulators.");
        }
        catch (System.IO.InvalidDataException e)
        {
            GD.PushError($"Firmware: the built-in list couldn't be read: {e.Message}");
        }
    });

    /// <summary>
    /// The launch controller's <see cref="LaunchController.FirmwareMissing"/>: what the RomM server has for the missing
    /// files (asked on a worker, only while it's online), then the prompt. Before the UI is built, the game just starts.
    /// </summary>
    private void AskFirmware(GameDetails game, FirmwareReport report, Action<bool> done)
    {
        if (_ui is not { } ui)
        {
            done(true);
            return;
        }

        var romm = _romm is { Status.State: RommState.Online } link ? link.Service : null;
        var setUp = _services!.Config.Settings.Romm.Url is not null;
        _ = Task.Run(async () =>
        {
            var downloads = romm is null ? [] : await DownloadsFor(romm, game.Key.SystemId, report).ConfigureAwait(false);
            _queue.Post(() => ui.Push(new FirmwarePrompt(game, report, _queue, romm, downloads, setUp, done)));
        });
    }

    /// <summary>The server's best file for each missing required one; none unless it has them all (logged when it can't be asked).</summary>
    private static async Task<IReadOnlyList<RommFirmwareMatch>> DownloadsFor(RommService romm, string systemId, FirmwareReport report)
    {
        try
        {
            var files = await romm.GetFirmwareAsync(systemId, CancellationToken.None).ConfigureAwait(false);
            var best = report.MissingRequired.Select(m => RommFirmwareMatcher.Match(m, files).FirstOrDefault()).ToList();
            return best.Contains(null) ? [] : [.. best.OfType<RommFirmwareMatch>()];
        }
        catch (Exception e) when (e is ProviderException or HttpRequestException or InvalidOperationException or TaskCanceledException)
        {
            GD.PushWarning($"Firmware: the RomM server's firmware couldn't be read: {e.Message}");
            return [];
        }
    }
}

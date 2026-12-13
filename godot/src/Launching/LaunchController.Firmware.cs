using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.Core.Firmware;
using Launcher.Core.Library;

namespace Launcher.App.Launching;

// The firmware check before a launch (F1; ARCHITECTURE.md A5, "Firmware"): on the launch's worker, before anything
// starts; a required file missing is asked about on the main thread, and the launch waits for the answer.
public partial class LaunchController
{
    private readonly Lock _firmwareLock = new();
    private (GameDetails Game, FirmwareReport Report, TaskCompletionSource<bool> Answer)? _firmwareAsk;

    /// <summary>
    /// Raised on the main thread when the emulator a game launches with lacks a required firmware file: the handler
    /// asks (download it, play anyway, or cancel) and calls back with whether to start the game. Without a handler,
    /// the game starts, as before F1.
    /// </summary>
    public event Action<GameDetails, FirmwareReport, Action<bool>>? FirmwareMissing;

    /// <summary>Worker: whether the launch goes on: its firmware is there, or the player said to go on without it.</summary>
    private async Task<bool> FirmwareReadyAsync(GameDetails game, CancellationToken cancellationToken)
    {
        if (FirmwareMissing is null)
        {
            return true;
        }

        var started = Stopwatch.GetTimestamp();
        FirmwareReport? report;
        try
        {
            report = _services.Firmware.CheckGame(_services.Config, game);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            GD.PushWarning($"Launch: the firmware couldn't be checked ({e.Message}), so the game starts anyway.");
            return true;
        }

        GD.Print($"Launch: firmware checked in {Stopwatch.GetElapsedTime(started).TotalMilliseconds:0.0} ms" +
            (report is null ? ": none the launcher knows of." : $", {report.MissingRequired.Count} required missing in {report.Target.Folder}."));
        if (report is not { MissingRequired.Count: > 0 })
        {
            return true;
        }

        var answer = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        lock (_firmwareLock)
        {
            _firmwareAsk = (game, report, answer);
        }

        CallDeferred(MethodName.OnFirmwareMissing);
        using (cancellationToken.Register(() => answer.TrySetCanceled(cancellationToken)))
        {
            return await answer.Task.ConfigureAwait(false);
        }
    }

    private void OnFirmwareMissing()
    {
        (GameDetails Game, FirmwareReport Report, TaskCompletionSource<bool> Answer)? ask;
        lock (_firmwareLock)
        {
            (ask, _firmwareAsk) = (_firmwareAsk, null);
        }

        if (ask is not { } pending)
        {
            return;
        }

        if (FirmwareMissing is { } handler)
        {
            handler(pending.Game, pending.Report, go => pending.Answer.TrySetResult(go));
        }
        else
        {
            pending.Answer.TrySetResult(true);
        }
    }
}

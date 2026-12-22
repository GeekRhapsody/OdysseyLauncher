using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Launching;

// R2 (ARCHITECTURE.md A5 RomM, "Save sync"): a save changed on both sides is asked about on the main thread while the
// launch's worker waits; the push after a game is logged when it ends.
public partial class LaunchController
{
    private readonly Lock _conflictLock = new();
    private (GameDetails Game, IReadOnlyList<SaveConflict> Conflicts, TaskCompletionSource<SaveSide?> Answer)? _conflictAsk;

    /// <summary>
    /// Raised on the main thread when a save of the game changed on this computer and on the RomM server since it last
    /// synced: the handler asks which to keep, and calls back with it, or null not to start the game. Without a handler,
    /// this computer's save is kept (the server's kept here), as the push after the game would do anyway.
    /// </summary>
    public event Action<GameDetails, IReadOnlyList<SaveConflict>, Action<SaveSide?>>? SaveConflict;

    /// <summary>Worker: <see cref="LaunchService.AskConflict"/>, through the main thread.</summary>
    private async Task<SaveSide?> AskConflictAsync(GameDetails game, IReadOnlyList<SaveConflict> conflicts, CancellationToken cancellationToken)
    {
        if (SaveConflict is null)
        {
            return SaveSide.Here;
        }

        var answer = new TaskCompletionSource<SaveSide?>(TaskCreationOptions.RunContinuationsAsynchronously);
        lock (_conflictLock)
        {
            _conflictAsk = (game, conflicts, answer);
        }

        CallDeferred(MethodName.OnSaveConflict);
        using (cancellationToken.Register(() => answer.TrySetCanceled(cancellationToken)))
        {
            return await answer.Task.ConfigureAwait(false);
        }
    }

    private void OnSaveConflict()
    {
        (GameDetails Game, IReadOnlyList<SaveConflict> Conflicts, TaskCompletionSource<SaveSide?> Answer)? ask;
        lock (_conflictLock)
        {
            (ask, _conflictAsk) = (_conflictAsk, null);
        }

        if (ask is not { } pending)
        {
            return;
        }

        if (SaveConflict is { } handler)
        {
            handler(pending.Game, pending.Conflicts, keep => pending.Answer.TrySetResult(keep));
        }
        else
        {
            pending.Answer.TrySetResult(SaveSide.Here);
        }
    }

    /// <summary>Raised on the main thread when a game's push to RomM had a problem, said for a card; nothing was lost.</summary>
    public event Action<string>? SavesProblem;

    /// <summary>Raised on the main thread when a game's push went as it should and the player should know something of it (R10: a hardcore save on RomM), said for a card.</summary>
    public event Action<string>? SavesNote;

    /// <summary>Worker: what the game's push to RomM did, in the log (and a problem raised), once it's done; it never holds anything up.</summary>
    private void LogPush(Task<SaveSyncReport>? push)
    {
        _ = push?.ContinueWith(
            done =>
            {
                if (!done.IsCompletedSuccessfully || done.Result is not { } report || report.Uploaded + report.Downloaded + report.Problems.Count + report.Notes.Count == 0)
                {
                    return;
                }

                GD.Print($"Launch saves: after the game, {report.Uploaded} sent to RomM and {report.Downloaded} brought from it.{string.Concat(report.Problems.Concat(report.Notes).Select(p => " " + p))}");
                if (report.Problems.Count > 0)
                {
                    CallDeferred(MethodName.OnSavesProblem, report.Problems[0]);
                }
                else if (report.Notes.Count > 0)
                {
                    CallDeferred(MethodName.OnSavesNote, report.Notes[0]);
                }
            },
            TaskScheduler.Default);
    }

    private void OnSavesProblem(string problem) => SavesProblem?.Invoke(problem);

    private void OnSavesNote(string note) => SavesNote?.Invoke(note);
}

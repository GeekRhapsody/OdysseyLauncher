namespace Launcher.Core.Romm;

/// <summary>What a sync does with one save.</summary>
public enum SaveAction
{
    /// <summary>Nothing: unchanged on both sides, or gone from the server and unchanged here.</summary>
    Nothing,

    /// <summary>Gone from here and unchanged on the server: whether it comes back is the save's (R10, <c>RommSaveSync.ComesBack</c>).</summary>
    Missing,

    /// <summary>This computer's save goes to the server.</summary>
    Upload,

    /// <summary>The server's save comes here.</summary>
    Download,

    /// <summary>Both sides have the same bytes: only the record changes.</summary>
    Same,

    /// <summary>Both sides changed since the last sync, or differ with no sync before.</summary>
    Conflict,
}

/// <summary>What a save was on both sides at its last sync: MD5s, null for a side that had none.</summary>
public sealed record SyncRecord(string? LocalMd5, string? ServerMd5);

/// <summary>
/// The one rule of R2's sync (A5 RomM, "Save sync"; the owner's answers, 2026-12-13): MD5s against what each side was
/// at the last sync, never file times. Only one side changed: it wins. Both changed: a conflict. Gone from the server:
/// nothing until it changes here (a sync never deletes, nor sends back what the server lost). Gone from here:
/// <see cref="SaveAction.Missing"/>, which a launch brings back for a save no game deletes itself (R10, 2026-12-21).
/// </summary>
public static class SaveDecision
{
    /// <param name="here">The save's MD5 here now; null when it isn't here.</param>
    /// <param name="server">The server's MD5 now; null when it has none.</param>
    /// <param name="last">The record of the last sync; null when it was never synced.</param>
    public static SaveAction Decide(string? here, string? server, SyncRecord? last)
    {
        if (here is null && server is null)
        {
            return SaveAction.Nothing;
        }

        if (here == server)
        {
            return SaveAction.Same;
        }

        if (last is null)
        {
            return here is null ? SaveAction.Download : server is null ? SaveAction.Upload : SaveAction.Conflict;
        }

        var hereChanged = here != last.LocalMd5;
        var serverChanged = server != last.ServerMd5;
        if (here is null)
        {
            return serverChanged ? SaveAction.Download : SaveAction.Missing;
        }

        if (server is null)
        {
            return hereChanged ? SaveAction.Upload : SaveAction.Nothing;
        }

        return (hereChanged, serverChanged) switch
        {
            (false, false) => SaveAction.Nothing,
            (true, false) => SaveAction.Upload,
            (false, true) => SaveAction.Download,
            _ => SaveAction.Conflict,
        };
    }
}

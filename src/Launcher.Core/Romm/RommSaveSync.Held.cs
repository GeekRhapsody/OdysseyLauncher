using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// R10 (ROADMAP.md R10; docs/romm-api.md, "Uploads RomM leaves out"): what a save's channel says that a negotiation
// doesn't. RomM keeps an upload but leaves it out of its slot's current when the current is hardcore or another core's,
// and goes on offering the current: taken for a change on the server, it came back over the newer save. Also which core
// wrote a save of Batocera's, and which device sent the one a conflict is with.
public sealed partial class RommSaveSync
{
    /// <summary>The most a conflict's question waits for the other device's name.</summary>
    private static readonly TimeSpan DeviceLimit = TimeSpan.FromSeconds(1);

    /// <summary>
    /// The conflicts with the device that sent the server's side, when RomM says (another than this one: the current may
    /// be this computer's push of something else). A failure or a slow server leaves them as they are.
    /// </summary>
    public async Task<IReadOnlyList<SaveConflict>> WithDevicesAsync(GameDetails game, Profile player, IReadOnlyList<SaveConflict> conflicts, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        using var within = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        within.CancelAfter(DeviceLimit);
        try
        {
            if (SyncFile is not { } syncFile || (await LinkAsync(game, player, null, within.Token).ConfigureAwait(false)).Link is not { Account.DeviceId: { } device } link
                || await syncFile(link.RomId, within.Token).ConfigureAwait(false) is not { } fileId)
            {
                return conflicts;
            }

            using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
            var channels = await Client(link.Server, link.Token, http, 1).GetChannelsAsync(fileId, device, within.Token).ConfigureAwait(false);
            return [.. conflicts.Select(c => c with { ServerDevice = OtherDevice(channels, c.Slot, device) })];
        }
        catch (Exception e) when (e is ProviderException or Microsoft.Data.Sqlite.SqliteException || (e is OperationCanceledException && !cancellationToken.IsCancellationRequested))
        {
            _log.Write(LogLevel.Info, $"Saves: the other device's name wasn't found ({e.Message}).");
            return conflicts;
        }
    }

    private static string? OtherDevice(IReadOnlyList<RommChannel> channels, string slot, string thisDevice) =>
        channels.FirstOrDefault(c => c.IsOf(SyncedStates.IsState(slot) ? SyncedSaves.Autosave : slot))?.Current?.Device is { } from && from.Id != thisDevice ? from.Name : null;

    /// <summary>
    /// The server's saves without those of Batocera's that another core wrote, or whose core isn't known: its saves are
    /// all "libretro"'s in a negotiation, and only their channel names the core. No request without one.
    /// </summary>
    private async Task<IReadOnlyDictionary<string, ServerSave>> WithoutOtherCoresAsync(
        Target target, Session session, IReadOnlyDictionary<string, ServerSave> server, CancellationToken cancellationToken)
    {
        if (!server.Values.Any(s => s.Emulator == Libretro))
        {
            return server;
        }

        IReadOnlyList<RommChannel> channels = SyncFile is { } syncFile && await syncFile(target.RomId, cancellationToken).ConfigureAwait(false) is { } fileId
            ? await session.Client.GetChannelsAsync(fileId, session.DeviceId, cancellationToken).ConfigureAwait(false)
            : [];
        return server.Where(s => s.Value.Emulator != Libretro || CoreOf(s.Key, s.Value) is { } core && core.Equals(target.SaveCore, StringComparison.OrdinalIgnoreCase))
            .ToDictionary(s => s.Key, s => s.Value, StringComparer.Ordinal);

        string? CoreOf(string slot, ServerSave save) =>
            channels.FirstOrDefault(c => c.IsOf(slot))?.Current?.Save is { } current && current.ContentHash == save.Md5 ? current.Core : null;
    }

    /// <summary>
    /// What to record once a save is sent: both sides as it, unless RomM left it out of its slot's current, which is
    /// still the save it was to replace. Another core's is then replaced by a snapshot of the upload, as the player's
    /// newest save is the game's whichever core wrote it. A hardcore one stays (the owner's decision, 2026-12-21): the
    /// server is recorded as it is and this side as not synced, so the old save never comes back over this one, and a
    /// change to it is asked about.
    /// </summary>
    private async Task<SyncRecord> AfterUploadAsync(
        Target target, Session session, SyncedSave save, ServerSave? server, StoredRecord? before, RommSave sent, string here, Outcome outcome, CancellationToken cancellationToken)
    {
        var synced = new SyncRecord(here, sent.ContentHash ?? here);
        if (server?.Md5 is not { } replaced || sent.ChannelId is not { } channelId || SyncFile is not { } syncFile
            || await syncFile(target.RomId, cancellationToken).ConfigureAwait(false) is not { } fileId)
        {
            return synced;
        }

        var channels = await session.Client.GetChannelsAsync(fileId, session.DeviceId, cancellationToken).ConfigureAwait(false);
        var channel = channels.FirstOrDefault(c => c.Id == channelId);
        if (channel?.Current?.Save?.ContentHash != replaced)
        {
            return synced;
        }

        var hardcore = channel.IsHardcore;
        if (!hardcore)
        {
            var push = new RommSnapshotPush(fileId, channelId, channel.CurrentSnapshotId, target.Kind, target.SaveCore, new Dictionary<string, string>(), [], session.DeviceId) { CopyOfSave = sent.Id };
            var result = await session.Client.PushSnapshotAsync(push, cancellationToken).ConfigureAwait(false);
            if (result.Snapshot is { } made)
            {
                return synced with { ServerMd5 = made.Save?.ContentHash ?? synced.ServerMd5 };
            }

            hardcore = result.HardcoreDowngrade;
        }

        if (hardcore)
        {
            Note(outcome, $"RomM has a hardcore save of {target.Game.Title}, so {save.Name} was stored beside it and your other devices don't get it.");
        }
        else
        {
            outcome.Problems.Add($"RomM stored {save.Name}, but another device sent its own meanwhile. The next sync tries again.");
        }

        return new SyncRecord(before?.Last?.LocalMd5, replaced);
    }

    private static string HardcoreStates(Target target) => $"RomM has a hardcore save of {target.Game.Title}, which takes no savestates, so they stay on this computer.";

    /// <summary>Something for the player to know that isn't a failure (<see cref="SaveSyncReport.Notes"/>).</summary>
    private void Note(Outcome outcome, string note)
    {
        outcome.Notes.Add(note);
        _log.Write(LogLevel.Info, $"Saves: {note}");
    }
}

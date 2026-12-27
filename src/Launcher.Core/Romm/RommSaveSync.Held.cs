using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// R10 (ROADMAP.md R10; docs/romm-api.md, "Uploads RomM leaves out"): what a save's channel says that a negotiation
// doesn't. RomM keeps an upload but leaves it out of its slot's current when the current is hardcore or another core's,
// and goes on offering the current: taken for a change on the server, it came back over the newer save. Also which core
// wrote a save of Batocera's, and which device sent the one a conflict is with. And the default channel's snapshots
// (2026-12-26): Batocera reads a game's current one and nothing else, and a plain upload never makes a channel's first.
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
    /// The server's saves without those of Batocera's whose core isn't known, or that a core the game's can't read wrote, but
    /// for its main save, which is asked about: its saves are all "libretro"'s in a negotiation, as ours are, and only
    /// their channel names the core. The one last synced was looked at then, so a launch with nothing new makes no request
    /// for it.
    /// </summary>
    private async Task<IReadOnlyDictionary<string, ServerSave>> WithoutOtherCoresAsync(
        Target target, Session session, IReadOnlyDictionary<string, ServerSave> server, IReadOnlyDictionary<string, StoredRecord> records, CancellationToken cancellationToken)
    {
        if (!server.Any(Unknown))
        {
            return server;
        }

        IReadOnlyList<RommChannel> channels = SyncFile is { } syncFile && await syncFile(target.RomId, cancellationToken).ConfigureAwait(false) is { } fileId
            ? await session.Client.GetChannelsAsync(fileId, session.DeviceId, cancellationToken).ConfigureAwait(false)
            : [];
        var saves = new Dictionary<string, ServerSave>(StringComparer.Ordinal);
        foreach (var save in server)
        {
            var core = Unknown(save) ? CoreOf(save.Key, save.Value) : null;
            if (!Unknown(save) || (core is not null && target.ReadCore is { } mine && ReadsCore(target, mine, core)))
            {
                saves[save.Key] = save.Value;
            }
            else if (IsAskedAbout(target, save.Key, core))
            {
                saves[save.Key] = save.Value with { OtherCore = core };
            }
        }

        return saves;

        bool Unknown(KeyValuePair<string, ServerSave> s) => s.Value.Emulator == Libretro && records.GetValueOrDefault(s.Key)?.Last?.ServerMd5 != s.Value.Md5;

        string? CoreOf(string slot, ServerSave save) =>
            channels.FirstOrDefault(c => c.IsOf(slot))?.Current?.Save is { } current && current.ContentHash == save.Md5 ? current.Core : null;
    }

    /// <summary>Whether the server's save is one of sigil's own names, for a RetroArch game whose saves it doesn't translate here: written as the <c>.srm</c>, it would break it.</summary>
    private static bool IsUnreadable(Target target, string serverName) => target is { Kind: ProfileSaves.RetroArch, Sigil: null } && SigilSaves.IsMember(serverName);

    private static string UnreadableNote(Target target) =>
        $"RomM has a save of {target.Game.Title} in a form this version can't read yet, so your save stays as it is on this computer and that one stays on RomM.";

    /// <summary>
    /// The emulator a save is sent as: Batocera's name for a RetroArch game's main save, whose snapshot names the core.
    /// A save that gets no snapshot (another slot's, a ROM with no file on RomM) keeps its kind, as <see cref="Libretro"/>
    /// without one is nobody's (<see cref="WithoutOtherCoresAsync"/>).
    /// </summary>
    private static string LabelOf(Target target, SyncedSave save, int? fileId) =>
        save.Slot == SyncedSaves.Autosave && target.SaveCore is not null && fileId is not null ? Libretro : target.Kind;

    /// <summary>A save just sent: RomM's answer, its fingerprint here, the hash of the bytes sent, the emulator it was sent as, and the ROM file its channel is keyed to.</summary>
    private sealed record Upload(RommSave Sent, string Here, string Hash, string Label, int? FileId);

    /// <summary>
    /// What to record once a save is sent: both sides as it, once it's its slot's current. RomM makes it that only when
    /// the channel has a current it may replace. The default channel's first snapshot is made here from the upload; and
    /// when RomM left the upload out as another core's, a snapshot of it replaces that one, as the player's newest save
    /// is the game's whichever core wrote it. A hardcore one stays (the owner's decision, 2026-12-21): the server is
    /// recorded as it is and this side as not synced, so the old save never comes back over this one, and a change to
    /// it is asked about. A failure records nothing, so the next sync sends the save again.
    /// </summary>
    private async Task<SyncRecord> AfterUploadAsync(
        Target target, Session session, SyncedSave save, ServerSave? server, StoredRecord? before, Upload upload, Outcome outcome, CancellationToken cancellationToken)
    {
        var (sent, here, hash, label, file) = upload;
        var synced = new SyncRecord(here, sent.ContentHash ?? hash);
        if ((server?.Md5 is null && save.Slot != SyncedSaves.Autosave) || sent.ChannelId is not { } channelId || file is not { } fileId)
        {
            return synced;
        }

        var channels = await session.Client.GetChannelsAsync(fileId, session.DeviceId, cancellationToken).ConfigureAwait(false);
        if (channels.FirstOrDefault(c => c.Id == channelId) is not { } channel)
        {
            return synced;
        }

        var current = channel.Current?.Save;
        var first = channel.CurrentSnapshotId is null;
        if (first ? save.Slot != SyncedSaves.Autosave
            : current?.ContentHash == synced.ServerMd5 || (label != Libretro && current?.ContentHash != server?.Md5))
        {
            return synced;
        }

        var unsynced = new SyncRecord(before?.Last?.LocalMd5, current?.ContentHash ?? synced.ServerMd5);
        if (channel.IsHardcore)
        {
            Note(outcome, HardcoreSave(target, save));
            return unsynced;
        }

        if (current is not null && IsUnreadable(target, current.FileName))
        {
            Note(outcome, UnreadableNote(target));
            return unsynced;
        }

        // A save no negotiation offered (another core's) isn't kept yet.
        if (current is not null && !await KeepServerSaveAsync(
            target, session, save, new ServerSave(current.Id, current.ContentHash, current.FileName, null, null), outcome, cancellationToken).ConfigureAwait(false))
        {
            return unsynced;
        }

        var result = await session.Client.PushSnapshotAsync(CopyOf(sent.Id, fileId, channel, target, label, session), cancellationToken).ConfigureAwait(false);
        if (result.Snapshot is { } made)
        {
            return synced with { ServerMd5 = made.Save?.ContentHash ?? synced.ServerMd5 };
        }

        if (result.HardcoreDowngrade)
        {
            Note(outcome, HardcoreSave(target, save));
        }
        else
        {
            outcome.Problems.Add($"RomM stored {save.Name}, but another device sent its own meanwhile. The next sync tries again.");
        }

        return unsynced;
    }

    /// <summary>
    /// The first snapshot of a game's default channel, from a save already in sync: one sent before 2026-12-26, or by a
    /// client that makes none. Batocera would take the game for one without a save, and send its own.
    /// </summary>
    private async Task MakeFirstSnapshotAsync(Target target, Session session, SyncedSave save, ServerSave server, CancellationToken cancellationToken)
    {
        if (save.Slot != SyncedSaves.Autosave || SyncFile is not { } syncFile || await syncFile(target.RomId, cancellationToken).ConfigureAwait(false) is not { } fileId)
        {
            return;
        }

        var channels = await session.Client.GetChannelsAsync(fileId, session.DeviceId, cancellationToken).ConfigureAwait(false);
        var channel = channels.FirstOrDefault(c => c.IsOf(save.Slot));
        if (channel is { IsHardcore: true } or { CurrentSnapshotId: not null })
        {
            return;
        }

        // Refused when another device made one meanwhile, which the next sync then sees.
        var result = await session.Client.PushSnapshotAsync(CopyOf(server.SaveId, fileId, channel, target, LabelOf(target, save, fileId), session), cancellationToken).ConfigureAwait(false);
        if (result.Snapshot is not null)
        {
            _log.Write(LogLevel.Info, $"Saves: {save.Name} of {target.Game.Title} made its channel's first snapshot on RomM ({target.Profile.Id}).");
        }
    }

    /// <summary>A push of one of the user's saves as its channel's current, the channel's states carried.</summary>
    private static RommSnapshotPush CopyOf(int saveId, int fileId, RommChannel? channel, Target target, string label, Session session) =>
        new(fileId, channel?.Id, channel?.CurrentSnapshotId, label, target.SaveCore, new Dictionary<string, string>(), [], session.DeviceId) { CopyOfSave = saveId };

    private static string HardcoreSave(Target target, SyncedSave save) =>
        $"RomM has a hardcore save of {target.Game.Title}, so {save.Name} was stored beside it and your other devices don't get it.";

    private static string HardcoreStates(Target target) => $"RomM has a hardcore save of {target.Game.Title}, which takes no savestates, so they stay on this computer.";

    /// <summary>Something for the player to know that isn't a failure (<see cref="SaveSyncReport.Notes"/>).</summary>
    private void Note(Outcome outcome, string note)
    {
        outcome.Notes.Add(note);
        _log.Write(LogLevel.Info, $"Saves: {note}");
    }
}

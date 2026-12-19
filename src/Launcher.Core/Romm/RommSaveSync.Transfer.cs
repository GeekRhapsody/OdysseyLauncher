using System.Globalization;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// A sync's network side (R2; docs/romm-api.md, "Save sync"): the device, a negotiation (only the server's side of its
// answer is read), each save's step, and the session's end.
public sealed partial class RommSaveSync
{
    /// <summary>The server's current save in a slot, from a negotiation, and when it was stored (null when RomM didn't say).</summary>
    private sealed record ServerSave(int SaveId, string? Md5, string FileName, DateTimeOffset? UpdatedAt);

    /// <summary>A negotiated session, and when it was negotiated (Unix ms).</summary>
    private sealed record Session(RommClient Client, string DeviceId, int SessionId, Mode Mode, long NegotiatedAt);

    /// <summary>What a save's decision comes to in a mode.</summary>
    private enum Step
    {
        /// <summary>Nothing moves; what the server has is recorded as seen.</summary>
        Seen,

        /// <summary>The same on both sides: recorded as synced.</summary>
        Record,
        Download,
        Upload,

        /// <summary>A conflict to ask about before the launch.</summary>
        Ask,
    }

    /// <summary>A sync's counts, problems and conflicts as it goes.</summary>
    private sealed class Outcome
    {
        public int Uploaded { get; set; }

        public int Downloaded { get; set; }

        public int Failed { get; set; }

        public List<SaveConflict> Conflicts { get; } = [];

        public List<string> Problems { get; } = [];

        /// <summary>A pass left the game alone: it had been started since the pass looked at it.</summary>
        public bool Playing { get; init; }

        public void Add(Outcome other)
        {
            (Uploaded, Downloaded, Failed) = (Uploaded + other.Uploaded, Downloaded + other.Downloaded, Failed + other.Failed);
            Conflicts.AddRange(other.Conflicts);
            Problems.AddRange(other.Problems);
        }

        public SaveSyncReport Report(bool reached) => new(Uploaded, Downloaded, Conflicts, Problems, reached);
    }

    private static Step StepFor(SaveAction action, Mode mode) => (action, mode) switch
    {
        (SaveAction.Same, _) => Step.Record,
        (SaveAction.Download, _) => Step.Download,
        (SaveAction.Upload, Mode.AfterGame or Mode.Pass) => Step.Upload,
        (SaveAction.Conflict, Mode.Pull) => Step.Ask,
        (SaveAction.Conflict, Mode.KeepHere or Mode.AfterGame) => Step.Upload,
        (SaveAction.Conflict, Mode.KeepServer) => Step.Download,
        _ => Step.Seen,
    };

    /// <summary>
    /// Negotiates (the device registered first, and again if RomM lost it): the server's saves for
    /// <paramref name="romIds"/> (null: all the user's) written by these emulators (the kinds, and the web player's cores).
    /// </summary>
    private async Task<(RommNegotiation Negotiation, string DeviceId)> NegotiateAsync(
        RommClient client, RommAccount account, IReadOnlyList<PresentSave> present, IReadOnlyList<int>? romIds, IReadOnlyList<string> emulators, CancellationToken cancellationToken)
    {
        var deviceId = account.DeviceId ?? await RegisterAsync(client, account, cancellationToken).ConfigureAwait(false);
        var request = new RommNegotiateRequest(deviceId, [.. present.Select(p => p.Client)], romIds, emulators);
        if (await client.NegotiateAsync(request, cancellationToken).ConfigureAwait(false) is { } negotiation)
        {
            return (negotiation, deviceId);
        }

        deviceId = await RegisterAsync(client, account, cancellationToken).ConfigureAwait(false);
        negotiation = await client.NegotiateAsync(request with { DeviceId = deviceId }, cancellationToken).ConfigureAwait(false)
            ?? throw new ProviderException(RommClient.Provider, ProviderFailure.Rejected, "negotiating: RomM doesn't know the device it just registered");
        return (negotiation, deviceId);
    }

    private async Task<string> RegisterAsync(RommClient client, RommAccount account, CancellationToken cancellationToken)
    {
        var device = await client.RegisterDeviceAsync(Device(_library.DataDir), cancellationToken).ConfigureAwait(false);
        await _library.WriteAsync(c =>
        {
            RommSaveStore.SetDevice(c, account.Profile, device.DeviceId);
            return true;
        }, CancellationToken.None).ConfigureAwait(false);
        _log.Write(LogLevel.Info, $"Saves: this computer is RomM device {device.DeviceId} for {account.Username}.");
        return device.DeviceId;
    }

    /// <summary>
    /// The server's current save in each slot of the target's ROM, of its kind's, or of its core's from RomM's web player
    /// (a save another emulator wrote isn't this one's).
    /// </summary>
    private static Dictionary<string, ServerSave> ServerSaves(RommNegotiation negotiation, Target target)
    {
        var saves = new Dictionary<string, ServerSave>(StringComparer.Ordinal);
        foreach (var operation in negotiation.Operations)
        {
            if (operation is { SaveId: { } id, Slot: { } slot } && operation.RomId == target.RomId
                && (operation.Emulator is null || operation.Emulator == target.Kind || string.Equals(operation.Emulator, target.SaveCore, StringComparison.OrdinalIgnoreCase)))
            {
                var updated = DateTimeOffset.TryParse(operation.ServerUpdatedAt, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out var at) ? at : (DateTimeOffset?)null;
                saves[slot] = new ServerSave(id, operation.ServerContentHash, operation.FileName, updated);
            }
        }

        return saves;
    }

    /// <summary>Each of the target's saves and the server's: decided, then done, one game's at a time.</summary>
    private async Task<Outcome> SyncTargetAsync(Target target, Session session, IReadOnlyDictionary<string, ServerSave> server, CancellationToken cancellationToken)
    {
        await _game.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            // A game started since the pass looked at it is left alone, like one being played then: its launch marks it
            // before its pull waits for this lock, so either the mark is seen here or the game starts after this sync.
            if (session.Mode == Mode.Pass && IsPlaying(target.Game.Key))
            {
                return new Outcome { Playing = true };
            }

            var outcome = new Outcome();
            var records = await _library.ReadAsync(c => RommSaveStore.Records(c, target.Profile.Id, target.Game.Key), cancellationToken).ConfigureAwait(false);

            // A launch's sync since this pass negotiated knows better than the pass.
            if (session.Mode == Mode.Pass && records.Values.Any(r => r.SyncedAt > session.NegotiatedAt))
            {
                return outcome;
            }

            target = await TitleFromServerAsync(target, server).ConfigureAwait(false);
            foreach (var save in Slots(target, server))
            {
                server.TryGetValue(save.Slot, out var serverSave);
                await SyncSaveAsync(target, session, save, serverSave, records.GetValueOrDefault(save.Slot), outcome, cancellationToken).ConfigureAwait(false);
            }

            await SyncStatesAsync(target, session, records, outcome, cancellationToken).ConfigureAwait(false);
            await SendTitleIdAsync(target, session.Mode, cancellationToken).ConfigureAwait(false);
            return outcome;
        }
        finally
        {
            _game.Release();
        }
    }

    /// <summary>The target's saves, and the server's in slots the rules didn't name (a save not here yet) when their names are the game's.</summary>
    private static List<SyncedSave> Slots(Target target, IReadOnlyDictionary<string, ServerSave> server)
    {
        var saves = target.Saves.ToList();
        foreach (var (slot, serverSave) in server)
        {
            var named = target.Kind == ProfileSaves.Eden
                ? SyncedSaves.ForServerSwitch(slot, serverSave.FileName, target.Switch?.User)
                : SyncedSaves.ForServer(target.Kind, target.Game.RomPath, slot, serverSave.FileName);
            if (!saves.Any(s => s.Slot == slot) && named is not null)
            {
                saves.Add(named);
            }
        }

        return saves;
    }

    private async Task SyncSaveAsync(
        Target target, Session session, SyncedSave save, ServerSave? server, StoredRecord? record, Outcome outcome, CancellationToken cancellationToken)
    {
        string? here;
        try
        {
            here = await Task.Run(() => SaveFiles.Hash(target.Folder, save), cancellationToken).ConfigureAwait(false);
        }
        catch (SaveFileException e)
        {
            outcome.Problems.Add(e.Message);
            return;
        }

        var step = StepFor(SaveDecision.Decide(here, server?.Md5, record?.Last), session.Mode);
        if (step == Step.Download && session.Mode == Mode.Pass && target.DeferDownloads)
        {
            step = Step.Seen;
        }

        switch (step)
        {
            case Step.Record:
                await RecordAsync(target, save, here!, server!.Md5 ?? here!, server.SaveId).ConfigureAwait(false);
                break;
            case Step.Download:
                await DownloadAsync(target, session, save, server!, here, outcome, cancellationToken).ConfigureAwait(false);
                break;
            case Step.Upload:
                await UploadAsync(target, session, save, server, here!, outcome, cancellationToken).ConfigureAwait(false);
                break;
            default:
                if (step == Step.Ask)
                {
                    var written = here is null ? (DateTimeOffset?)null : await Task.Run(() => SaveFiles.Stat(target.Folder, save).Written, cancellationToken).ConfigureAwait(false);
                    outcome.Conflicts.Add(new SaveConflict(target.Game.Key, target.Profile.Id, save.Slot, save.Name, written, server?.UpdatedAt));
                }

                if (server?.Md5 != record?.SeenServerMd5)
                {
                    await _library.WriteAsync(c =>
                    {
                        RommSaveStore.SetSeen(c, target.Profile.Id, target.Game.Key, save.Slot, target.RomId, save.Name, server?.Md5);
                        return true;
                    }, CancellationToken.None).ConfigureAwait(false);
                }

                break;
        }
    }

    /// <summary>
    /// Brings the server's save here: checked against its hash, this computer's save kept first, then written beside
    /// it and moved over it; the version brought is kept too.
    /// </summary>
    private async Task DownloadAsync(Target target, Session session, SyncedSave save, ServerSave server, string? here, Outcome outcome, CancellationToken cancellationToken)
    {
        var bytes = await session.Client.DownloadSaveAsync(server.SaveId, session.DeviceId, session.SessionId, cancellationToken).ConfigureAwait(false);
        string? brought = null;
        try
        {
            brought = bytes is null ? null : SaveFiles.HashOf(bytes, save.Zipped);
        }
        catch (Exception e) when (e is SaveFileException or InvalidDataException)
        {
            outcome.Problems.Add($"{save.Name} from the server couldn't be read ({e.Message}).");
        }

        if (bytes is null || brought is null || (server.Md5 is { } expected && expected != brought))
        {
            outcome.Failed++;
            outcome.Problems.Add($"{save.Name} from the server isn't what RomM says it is, so it wasn't used.");
            return;
        }

        // Once the bytes are here, the write and its record finish whatever the time limit says: a save is never half-written.
        var system = target.Game.Key.SystemId;
        var local = await Task.Run(() =>
        {
            var at = _clock.GetUtcNow();
            if (here is not null && SaveFiles.Read(target.Folder, save) is { } current)
            {
                SaveBackups.Keep(target.Backups, system, save, current, here, KeptFrom.Here, at);
            }

            SaveFiles.Write(target.Folder, save, bytes);
            SaveBackups.Keep(target.Backups, system, save, bytes, brought, KeptFrom.Server, at);
            return SaveFiles.Hash(target.Folder, save);
        }, CancellationToken.None).ConfigureAwait(false);
        await RecordAsync(target, save, local, server.Md5 ?? brought, server.SaveId).ConfigureAwait(false);
        outcome.Downloaded++;
        _log.Write(LogLevel.Info, $"Saves: {save.Name} of {target.Game.Title} brought from RomM ({target.Profile.Id}).");
    }

    /// <summary>
    /// Sends this computer's save, the server's kept here first (downloaded, unless a kept copy has its hash). With
    /// <c>overwrite</c>, as the launcher decides by its own records and RomM keeps the version it replaces in the slot's
    /// channel; without, RomM would refuse it whenever its own history of the device is behind.
    /// </summary>
    private async Task UploadAsync(Target target, Session session, SyncedSave save, ServerSave? server, string here, Outcome outcome, CancellationToken cancellationToken)
    {
        var system = target.Game.Key.SystemId;
        if (server?.Md5 is { } replaced && await Task.Run(() => SaveBackups.Find(target.Backups, system, save.Name, replaced), cancellationToken).ConfigureAwait(false) is null)
        {
            var old = await session.Client.DownloadSaveAsync(server.SaveId, session.DeviceId, session.SessionId, cancellationToken, keeping: true).ConfigureAwait(false);
            if (old is null)
            {
                outcome.Problems.Add($"The server's {save.Name} couldn't be kept before it was replaced, so it wasn't.");
                outcome.Failed++;
                return;
            }

            await Task.Run(() => SaveBackups.Keep(target.Backups, system, save, old, replaced, KeptFrom.Server, _clock.GetUtcNow()), cancellationToken).ConfigureAwait(false);
        }

        var bytes = await Task.Run(() => SaveFiles.Read(target.Folder, save), cancellationToken).ConfigureAwait(false);
        if (bytes is null)
        {
            return;
        }

        var sent = await session.Client.UploadSaveAsync(
            new RommSaveUpload(target.RomId, save.Slot, target.Kind, session.DeviceId, session.SessionId, here, save.Name, bytes, Overwrite: true, target.SaveCore), cancellationToken)
            .ConfigureAwait(false);
        if (sent is null)
        {
            outcome.Failed++;
            outcome.Problems.Add($"RomM refused {save.Name}: the slot changed meanwhile. The next sync tries again.");
            return;
        }

        await Task.Run(() => SaveBackups.Keep(target.Backups, system, save, bytes, here, KeptFrom.Here, _clock.GetUtcNow()), CancellationToken.None).ConfigureAwait(false);
        await RecordAsync(target, save, here, sent.ContentHash ?? here, sent.Id).ConfigureAwait(false);
        outcome.Uploaded++;
        _log.Write(LogLevel.Info, $"Saves: {save.Name} of {target.Game.Title} sent to RomM ({target.Profile.Id}).");
    }

    /// <summary>Both sides as they now are: the save's record of this sync. Never cancelled once its step is done.</summary>
    private Task RecordAsync(Target target, SyncedSave save, string? local, string serverMd5, int saveId)
    {
        var record = new StoredRecord(save.Name, local, serverMd5, saveId, serverMd5, _clock.GetUtcNow().ToUnixTimeMilliseconds());
        return _library.WriteAsync(c =>
        {
            RommSaveStore.SetRecord(c, target.Profile.Id, target.Game.Key, save.Slot, target.RomId, record);
            return true;
        }, CancellationToken.None);
    }

    /// <summary>Ends the session with its counts; a failure is the report's problem, as the saves are done.</summary>
    private async Task CompleteAsync(Session session, Outcome outcome, CancellationToken cancellationToken)
    {
        try
        {
            await session.Client.CompleteSessionAsync(session.SessionId, outcome.Uploaded + outcome.Downloaded, outcome.Failed, null, cancellationToken)
                .ConfigureAwait(false);
        }
        catch (ProviderException e)
        {
            outcome.Problems.Add($"RomM's sync session couldn't be ended ({e.Message}); RomM closes it itself.");
        }
    }

    private RommClient Client(Uri server, string token, HttpClient http, int attempts) =>
        new(server,
            token,
            new ScraperHttp(http, _clock, ScraperHttp.RealDelay(_clock), new RetryPolicy(attempts, TimeSpan.FromSeconds(1), TimeSpan.FromSeconds(10)), _log),
            new ProviderGate(RommClient.Provider, 2, null, null, _clock, ScraperHttp.RealDelay(_clock)));
}

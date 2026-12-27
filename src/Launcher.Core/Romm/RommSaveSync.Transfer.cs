using System.Globalization;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// A sync's network side (R2; docs/romm-api.md, "Save sync"): the device, a negotiation (only the server's side of its
// answer is read), each save's step, and the session's end.
public sealed partial class RommSaveSync
{
    /// <summary>The server's current save in a slot, from a negotiation, who wrote it, and when it was stored (null when RomM didn't say).</summary>
    private sealed record ServerSave(int SaveId, string? Md5, string FileName, string? Emulator, DateTimeOffset? UpdatedAt)
    {
        /// <summary>The core or client that wrote it, when it may not load in the game's core: it's asked about, never brought unasked.</summary>
        public string? OtherCore { get; init; }
    }

    /// <summary>A negotiated session, when it was negotiated (Unix ms), and RomM's list of its games' saves, read once, when first needed.</summary>
    private sealed record Session(RommClient Client, string DeviceId, int SessionId, Mode Mode, long NegotiatedAt, Lazy<Task<IReadOnlyList<RommSave>>> Saves);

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

        /// <summary><see cref="SaveSyncReport.Notes"/>.</summary>
        public List<string> Notes { get; } = [];

        /// <summary>A pass left the game alone: it had been started since the pass looked at it.</summary>
        public bool Playing { get; init; }

        public void Add(Outcome other)
        {
            (Uploaded, Downloaded, Failed) = (Uploaded + other.Uploaded, Downloaded + other.Downloaded, Failed + other.Failed);
            Conflicts.AddRange(other.Conflicts);
            Problems.AddRange(other.Problems);
            Notes.AddRange(other.Notes);
        }

        public SaveSyncReport Report(bool reached) => new(Uploaded, Downloaded, Conflicts, Problems, reached) { Notes = Notes };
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
    /// Whether a save gone from here comes back before a launch (R10, 2026-12-21, changing R2's rule): a single file, a
    /// RetroArch save or a memory card, which its emulator keeps, so without it the game would start afresh and its new
    /// save replace the good one on RomM. A folder's files are the game's to delete, and a state the player's.
    /// </summary>
    private static bool ComesBack(SyncedSave save) => !save.Zipped && !SyncedStates.IsState(save.Slot);

    /// <summary>
    /// Negotiates (the device registered first, and again if RomM lost it; <paramref name="request"/>'s is filled in):
    /// the server's saves for its ROMs (null: all the user's) written by its emulators (the kinds, the web player's cores
    /// and Batocera's).
    /// </summary>
    private async Task<(RommNegotiation Negotiation, string DeviceId)> NegotiateAsync(
        RommClient client, RommAccount account, RommNegotiateRequest request, CancellationToken cancellationToken)
    {
        var deviceId = account.DeviceId ?? await RegisterAsync(client, account, cancellationToken).ConfigureAwait(false);
        if (await client.NegotiateAsync(request with { DeviceId = deviceId }, cancellationToken).ConfigureAwait(false) is { } negotiation)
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
    /// The server's current save in each slot of the target's ROM, of its kind's, of its core's from RomM's web player, or
    /// a libretro core's from Batocera (a save another emulator wrote isn't this one's, and an empty file is no save);
    /// another core's of the game's main save is asked about (<see cref="IsAskedAbout"/>).
    /// </summary>
    private Dictionary<string, ServerSave> ServerSaves(RommNegotiation negotiation, Target target)
    {
        var saves = new Dictionary<string, ServerSave>(StringComparer.Ordinal);
        foreach (var operation in negotiation.Operations)
        {
            if (operation is not { SaveId: { } id, Slot: { } slot, ServerContentHash: not SaveFiles.EmptyMd5 } || operation.RomId != target.RomId)
            {
                continue;
            }

            var wrote = Wrote(operation.Emulator, target);
            if (wrote || IsAskedAbout(target, slot, operation.Emulator))
            {
                saves[slot] = new ServerSave(id, operation.ServerContentHash, operation.FileName, operation.Emulator, TimeOf(operation.ServerUpdatedAt)) { OtherCore = wrote ? null : operation.Emulator };
            }
        }

        return saves;
    }

    /// <summary>Whether a save <paramref name="emulator"/> wrote may be the target's.</summary>
    private static bool Wrote(string? emulator, Target target) =>
        emulator is null || KindNames(target.Kind).Contains(emulator, StringComparer.Ordinal) || (target.ReadCore is { } core && (emulator == Libretro || ReadsCore(target, core, emulator)));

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

            server = await WithoutOtherCoresAsync(target, session, server, records, cancellationToken).ConfigureAwait(false);
            server = await WithUnofferedAsync(target, session, server, records, cancellationToken).ConfigureAwait(false);
            target = await TitleFromServerAsync(target, server).ConfigureAwait(false);
            foreach (var save in Slots(target, server))
            {
                server.TryGetValue(save.Slot, out var serverSave);
                await AloneAsync(save.Name, outcome, () => SyncSaveAsync(target, session, save, serverSave, records.GetValueOrDefault(save.Slot), outcome, cancellationToken))
                    .ConfigureAwait(false);
            }

            await AloneAsync($"{target.Game.Title}'s states", outcome, () => SyncStatesAsync(target, session, records, outcome, cancellationToken)).ConfigureAwait(false);
            await SendTitleIdAsync(target, session.Mode, cancellationToken).ConfigureAwait(false);
            return outcome;
        }
        finally
        {
            _game.Release();
        }
    }

    /// <summary>
    /// One save's sync, its failure its own (R10): RomM won't store it, or its file can't be read or written (another
    /// program has it open). It's a problem, and the rest go on. The server failing stops them all.
    /// </summary>
    private async Task AloneAsync(string name, Outcome outcome, Func<Task> sync)
    {
        try
        {
            await sync().ConfigureAwait(false);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            outcome.Failed++;
            outcome.Problems.Add(ProblemOf(name, e));
            _log.Write(LogLevel.Warning, $"Saves: {ProblemOf(name, e)}");
        }
    }

    private static string ProblemOf(string name, Exception e) => e is SaveFileException ? e.Message : $"{name} couldn't be read or written ({e.Message}).";

    /// <summary>The target's saves, and the server's in slots the rules didn't name (a save not here yet) when their names are the game's.</summary>
    private static List<SyncedSave> Slots(Target target, IReadOnlyDictionary<string, ServerSave> server)
    {
        var saves = target.Saves.ToList();
        foreach (var (slot, serverSave) in server)
        {
            var named = target.Kind == ProfileSaves.Eden
                ? SyncedSaves.ForServerSwitch(slot, serverSave.FileName, target.Switch?.User)
                : SyncedSaves.ForServer(target.Kind, target.Game.RomPath, slot, serverSave.FileName, target.Sigil);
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
        if (server is not null && IsUnreadable(target, server.FileName))
        {
            Note(outcome, UnreadableNote(target));
            return;
        }

        if (save.Sigil is not null)
        {
            await Task.Run(() => CarryOver(target, session.Mode, save), CancellationToken.None).ConfigureAwait(false);
        }

        var here = await Task.Run(() => SaveFiles.Hash(target.Folder, save), cancellationToken).ConfigureAwait(false);
        var action = SaveDecision.Decide(here, server?.Md5, record?.Last);
        if (action == SaveAction.Conflict && save.Sigil is not null && server?.Md5 is { } there
            && (await Task.Run(() => SigilSaves.Hashes(target.Folder, save), cancellationToken).ConfigureAwait(false)).Contains(there, StringComparer.Ordinal))
        {
            // The very same save, which its fingerprint here doesn't show: sigil's isn't its bytes' hash (R12).
            action = SaveAction.Same;
        }

        if (action == SaveAction.Download && server is { OtherCore: not null })
        {
            // It may not load in the game's core, so the player says, even with no save here.
            action = SaveAction.Conflict;
        }

        var step = action == SaveAction.Missing && session.Mode == Mode.Pull && ComesBack(save) ? Step.Download : StepFor(action, session.Mode);
        if (step == Step.Download && session.Mode == Mode.Pass && target.DeferDownloads)
        {
            step = Step.Seen;
        }

        if (action == SaveAction.Conflict && session.Mode == Mode.AfterGame && record is null && save.Sigil?.Platform == SigilSaves.Xbox360)
        {
            // Xenia's profile may have been made in this very session, so its launch couldn't bring the server's save or
            // ask about it: the session doesn't win, and the next launch asks.
            step = Step.Seen;
        }

        if (step == Step.Upload && here is null)
        {
            // Another core's save turned down, with none here to send.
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
                await UploadAsync(target, session, save, server, record, here!, outcome, cancellationToken).ConfigureAwait(false);
                break;
            default:
                if (step == Step.Ask)
                {
                    var written = here is null ? (DateTimeOffset?)null : await Task.Run(() => SaveFiles.Stat(target.Folder, save).Written, cancellationToken).ConfigureAwait(false);
                    outcome.Conflicts.Add(new SaveConflict(target.Game.Key, target.Profile.Id, save.Slot, save.Name, written, server?.UpdatedAt) { ServerCore = server?.OtherCore is { } other ? CoreTitle(other) : null });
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

        // One sent as Batocera's has its snapshot, or it wouldn't have been taken for the game's.
        if (session.Mode is Mode.AfterGame or Mode.Pass && here is not null && server is { Emulator: not Libretro } && action is SaveAction.Same or SaveAction.Nothing)
        {
            await MakeFirstSnapshotAsync(target, session, save, server, cancellationToken).ConfigureAwait(false);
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
            brought = bytes is null ? null : SaveFiles.HashOf(bytes, save);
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

        // Batocera's zip of the save and its clock: the clock's own slot then carries it on.
        var (mine, clock) = IsPacked(save, server) ? SaveFiles.Unpack(bytes, save.Name) : (bytes, null);
        brought = ReferenceEquals(mine, bytes) ? brought : SaveFiles.HashOf(mine, save);

        // Once the bytes are here, the write and its record finish whatever the time limit says: a save is never half-written.
        var system = target.Game.Key.SystemId;
        var local = await Task.Run(() =>
        {
            var at = _clock.GetUtcNow();
            if (here is not null)
            {
                SaveBackups.KeepHere(target.Backups, system, target.Folder, save, at);
            }

            SaveFiles.Write(target.Folder, save, mine, server.FileName);
            SaveBackups.Keep(target.Backups, system, save, mine, brought, KeptFrom.Server, at, StoredName(save, server));
            if (clock is not null)
            {
                WriteClock(target, clock, at);
            }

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
    private async Task UploadAsync(
        Target target, Session session, SyncedSave save, ServerSave? server, StoredRecord? record, string here, Outcome outcome, CancellationToken cancellationToken)
    {
        var system = target.Game.Key.SystemId;
        if (server is not null && !await KeepServerSaveAsync(target, session, save, server, outcome, cancellationToken).ConfigureAwait(false))
        {
            return;
        }

        // What sigil gathers goes by its own name and hash; any other save by its file's.
        var unit = save.Sigil is null ? null : await Task.Run(() => SigilSaves.Read(target.Folder, save), cancellationToken).ConfigureAwait(false);
        var bytes = save.Sigil is null ? await Task.Run(() => SaveFiles.Read(target.Folder, save), cancellationToken).ConfigureAwait(false) : unit?.Bytes;
        if (bytes is null)
        {
            return;
        }

        var hash = unit?.ContentHash ?? here;
        var fileId = SyncFile is { } syncFile ? await syncFile(target.RomId, cancellationToken).ConfigureAwait(false) : null;
        var label = LabelOf(target, save, fileId);
        var sent = await session.Client.UploadSaveAsync(
            new RommSaveUpload(target.RomId, save.Slot, label, session.DeviceId, session.SessionId, hash, unit?.Name ?? save.SentName, bytes, Overwrite: true, target.SaveCore), cancellationToken)
            .ConfigureAwait(false);
        if (sent is null)
        {
            outcome.Failed++;
            outcome.Problems.Add($"RomM refused {save.Name}: the slot changed meanwhile. The next sync tries again.");
            return;
        }

        await Task.Run(() => SaveBackups.Keep(target.Backups, system, save, bytes, hash, KeptFrom.Here, _clock.GetUtcNow(), unit?.Name ?? save.SentName), CancellationToken.None).ConfigureAwait(false);
        var synced = await AfterUploadAsync(target, session, save, server, record, new Upload(sent, here, hash, label, fileId), outcome, cancellationToken).ConfigureAwait(false);
        await RecordAsync(target, save, synced.LocalMd5, synced.ServerMd5!, sent.Id).ConfigureAwait(false);
        outcome.Uploaded++;
        _log.Write(LogLevel.Info, $"Saves: {save.Name} of {target.Game.Title} sent to RomM ({target.Profile.Id}).");
    }

    /// <summary>The server's save, about to be replaced, kept here first (unless a kept copy has its MD5); false when it couldn't be.</summary>
    private async Task<bool> KeepServerSaveAsync(Target target, Session session, SyncedSave save, ServerSave server, Outcome outcome, CancellationToken cancellationToken)
    {
        var system = target.Game.Key.SystemId;
        if (server.Md5 is not { } replaced || await Task.Run(() => SaveBackups.Find(target.Backups, system, save.Name, replaced), cancellationToken).ConfigureAwait(false) is not null)
        {
            return true;
        }

        if (await session.Client.DownloadSaveAsync(server.SaveId, session.DeviceId, session.SessionId, cancellationToken, keeping: true).ConfigureAwait(false) is not { } old)
        {
            outcome.Problems.Add($"The server's {save.Name} couldn't be kept before it was replaced, so it wasn't.");
            outcome.Failed++;
            return false;
        }

        var kept = IsPacked(save, server) ? SaveFiles.Unpack(old, save.Name).Save : old;
        var md5 = ReferenceEquals(kept, old) ? replaced : SaveFiles.HashOf(kept, save);
        await Task.Run(() => SaveBackups.Keep(target.Backups, system, save, kept, md5, KeptFrom.Server, _clock.GetUtcNow(), StoredName(save, server)), cancellationToken).ConfigureAwait(false);
        return true;
    }

    /// <summary>The name to keep a copy of the server's save by, when it says which form it's in; null for a save with one form, whose copy may have been unpacked.</summary>
    private static string? StoredName(SyncedSave save, ServerSave server) => save.Sigil is null && save.CardCode is null ? null : server.FileName;

    /// <summary>Whether the server's save is a zip of the files we sync one by one (Batocera's, of a save and its clock).</summary>
    private static bool IsPacked(SyncedSave save, ServerSave server) =>
        !save.Zipped && save.Sigil is null && server.FileName.EndsWith(".zip", StringComparison.OrdinalIgnoreCase);

    /// <summary>Puts a clock that came with its save in place, the one here kept first.</summary>
    private static void WriteClock(Target target, byte[] clock, DateTimeOffset at)
    {
        if (SyncedSaves.ForServer(target.Kind, target.Game.RomPath, SyncedSaves.Clock, "clock.rtc") is not { } save)
        {
            return;
        }

        if (SaveFiles.Read(target.Folder, save) is { } current)
        {
            SaveBackups.Keep(target.Backups, target.Game.Key.SystemId, save, current, SaveFiles.HashOf(current, zipped: false), KeptFrom.Here, at);
        }

        SaveFiles.Write(target.Folder, save, clock);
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

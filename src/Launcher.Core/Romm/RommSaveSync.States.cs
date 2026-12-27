using System.Collections.Concurrent;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// R4 (ROADMAP.md R4; docs/romm-api.md, "Savestates"): a RetroArch game's savestates synced with the profile's RomM user,
// in the game's default sync channel beside its save, its core's bank of states in each snapshot; standalone PPSSPP's
// and standalone PCSX2's the same way, each in a bank of their own (R5, R6; docs/romm-api.md, "PSP", "PS2"). A state is decided as a save is (SaveDecision, by
// MD5s against the last sync's); only the bank of the game's core here is read (a state another core wrote is left),
// and a push names every slot of that bank, carrying the channel's save.
public sealed partial class RommSaveSync
{
    /// <summary>
    /// The id of the ROM file a game's channel is keyed to (<see cref="RommService.SyncFileAsync"/>), found with the
    /// device's token. Without it, states don't sync.
    /// </summary>
    public Func<int, CancellationToken, Task<int?>>? SyncFile { get; set; }

    /// <summary>The server's states found to be another core's than the bank they're in (the bank's core, their MD5), so a run downloads each once.</summary>
    private readonly ConcurrentDictionary<(string Core, string Md5), bool> _misfiled = new();

    /// <summary>
    /// The target's states and its channel's, decided and done, after its saves. A pass looks only at a game with states
    /// here (the pull before its launch brings the server's); the channel is read after the saves, whose upload makes a
    /// snapshot of its own.
    /// </summary>
    private async Task SyncStatesAsync(Target target, Session session, IReadOnlyDictionary<string, StoredRecord> records, Outcome outcome, CancellationToken cancellationToken)
    {
        if (StatesOf(target.Kind, target.Core) is not { } rules || SyncFile is not { } syncFile)
        {
            return;
        }

        var here = await Task.Run(() => StatesHere(rules.Emulator, target.Folder, target.Game.RomPath, target.Learned, target.Ps2Serial), cancellationToken).ConfigureAwait(false);
        var sends = session.Mode is Mode.AfterGame or Mode.Pass;
        var owed = sends ? DeletionsOwed(target, rules.Emulator, here, records) : [];
        if ((session.Mode == Mode.Pass && here.Count == 0 && owed.Count == 0) || await syncFile(target.RomId, cancellationToken).ConfigureAwait(false) is not { } fileId)
        {
            return;
        }

        var channels = await session.Client.GetChannelsAsync(fileId, session.DeviceId, cancellationToken).ConfigureAwait(false);
        var channel = channels.FirstOrDefault(c => c.IsOwn && c.Label == RommChannel.DefaultLabel);
        var bank = BankOf(channel?.Current, rules.Bank);
        var uploads = new List<(SyncedSave State, string Md5)>();
        var same = new List<(SyncedSave State, RommSnapshotState Server)>();
        var deleted = owed.Where(s => bank.GetValueOrDefault(SyncedStates.RommSlotOf(s))?.ContentHash == records[s.Slot].ServerMd5).ToList();
        var loading = sends ? null : LoadingOf(target.Game.Key);
        foreach (var state in StateSlots(target, rules.Emulator, here, bank).Where(s => s.Slot != loading && !deleted.Exists(d => d.Slot == s.Slot)))
        {
            bank.TryGetValue(SyncedStates.RommSlotOf(state), out var server);
            var step = await StateStepAsync(target, session, state, server, records.GetValueOrDefault(state.Slot), outcome, cancellationToken).ConfigureAwait(false);
            if (step.Upload is { } upload)
            {
                uploads.Add((state, upload));
            }
            else if (step.Same)
            {
                same.Add((state, server!));
            }
        }

        await SettleGoneAsync(target, owed.Except(deleted), channel?.Current, records).ConfigureAwait(false);
        if (uploads.Count > 0 && channel is { IsHardcore: true })
        {
            Note(outcome, HardcoreStates(target));
        }
        else if (uploads.Count + deleted.Count > 0)
        {
            await PushStatesAsync(target, session, fileId, channel, rules, bank, uploads, deleted, outcome, cancellationToken).ConfigureAwait(false);
        }

        await BringThumbnailsAsync(target, session, same, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>Whether a pass should look at the target's states: a game with some here (R4, R5, R6).</summary>
    private bool HasStatesHere(Target target) =>
        StatesOf(target.Kind, target.Core) is { } rules && SyncFile is not null
        && StatesHere(rules.Emulator, target.Folder, target.Game.RomPath, target.Learned, target.Ps2Serial).Count > 0;

    /// <summary>
    /// Whose states a game's are, and the bank they go in: RetroArch's, in its core's (R4; a game has a core only when
    /// RetroArch runs it, its saves perhaps another kind's: PPSSPP's core, R5), or standalone PPSSPP's or PCSX2's, each in
    /// a bank of their own (R5, R6); null for a kind whose states don't sync.
    /// </summary>
    /// <param name="kind">The kind its saves sync as (<see cref="SavesKind"/>).</param>
    /// <param name="core">Its libretro core (<see cref="LibretroCore"/>).</param>
    private static (string Emulator, string Bank)? StatesOf(string kind, string? core) =>
        core is not null ? (ProfileSaves.RetroArch, core)
        : kind == ProfileSaves.Ppsspp ? (ProfileSaves.Ppsspp, SyncedStates.PpssppBank)
        : kind == ProfileSaves.Pcsx2 ? (ProfileSaves.Pcsx2, SyncedStates.Pcsx2Bank)
        : null;

    /// <summary>The game's states here, by <paramref name="emulator"/>'s rules (a PS2 game's by its serial, R6). Reads the folder.</summary>
    private static IReadOnlyList<SyncedSave> StatesHere(string emulator, string folder, string romPath, IReadOnlyCollection<string> learned, string? ps2Serial) =>
        emulator switch
        {
            ProfileSaves.Ppsspp => SyncedStates.OfPpsspp(folder, romPath, learned),
            ProfileSaves.Pcsx2 => SyncedStates.OfPcsx2(folder, ps2Serial, learned),
            _ => SyncedStates.Of(folder, romPath),
        };

    /// <summary>
    /// The game's states for its status and kept copies (R4 and R5's Saves page): those here, and those its records name
    /// that aren't (one deleted since, or newer on RomM); none when its states don't sync. Reads the folder.
    /// </summary>
    private List<SyncedSave> AllStates(
        string kind, string? core, string folder, string romPath, IReadOnlyCollection<string> learned, IReadOnlyDictionary<string, StoredRecord> records, string? ps2Serial)
    {
        if (StatesOf(kind, core) is not { } rules || SyncFile is null)
        {
            return [];
        }

        var states = StatesHere(rules.Emulator, folder, romPath, learned, ps2Serial).ToList();
        foreach (var (slot, record) in records)
        {
            if (!states.Any(s => s.Slot == slot) && SyncedStates.ForRecord(rules.Emulator, folder, romPath, slot, record.LocalName) is { } recorded)
            {
                states.Add(recorded);
            }
        }

        // As the emulators list them: the auto state, then the slots by number.
        return [.. states.OrderBy(s => SyncedStates.RommSlotOf(s) == SyncedStates.AutoSlot ? -1
            : int.TryParse(SyncedStates.RommSlotOf(s), System.Globalization.NumberStyles.None, System.Globalization.CultureInfo.InvariantCulture, out var number) ? number : int.MaxValue)];
    }

    /// <summary>
    /// The cores whose bank Batocera calls otherwise, our name first. It reads only its own, and RomM's web player and our
    /// versions before 2026-12-27 only ours, so a push names both.
    /// </summary>
    private static readonly string[][] SharedBanks = [["mednafen_psx_hw", "mednafen_psx"], ["mednafen_saturn", "mednafen_saturn_hw"]];

    /// <summary>A core's bank by each name it has, its own first.</summary>
    private static IEnumerable<string> BankNames(string core) =>
        Array.Find(SharedBanks, names => names.Contains(core, StringComparer.OrdinalIgnoreCase)) is { } names ? names.Prepend(core).Distinct(StringComparer.OrdinalIgnoreCase) : [core];

    /// <summary>The bank's slots of <paramref name="core"/> (RomM's record of the core that wrote each), by slot, the newest of those under its names; empty for none.</summary>
    private static Dictionary<string, RommSnapshotState> BankOf(RommSnapshotInfo? snapshot, string core)
    {
        var slots = new Dictionary<string, RommSnapshotState>(StringComparer.Ordinal);
        var banks = BankNames(core).SelectMany(name => snapshot?.States?.Where(c => string.Equals(c.Key, name, StringComparison.OrdinalIgnoreCase)) ?? []);
        foreach (var (slot, state) in banks.SelectMany(b => b.Value))
        {
            if (!slots.TryGetValue(slot, out var other) || SyncedSaves.TimeOfTag(state.FileName) > SyncedSaves.TimeOfTag(other.FileName))
            {
                slots[slot] = state;
            }
        }

        return slots;
    }

    /// <summary>
    /// The states here, and the bank's in slots the emulator has a name for (PPSSPP's and PCSX2's: the server's name, R5,
    /// R6). A RetroArch slot the server has another emulator's state in is left, both ways (R10): neither loads the other's.
    /// </summary>
    private static List<SyncedSave> StateSlots(Target target, string emulator, IReadOnlyList<SyncedSave> here, IReadOnlyDictionary<string, RommSnapshotState> bank)
    {
        var others = emulator == ProfileSaves.RetroArch
            ? bank.Where(s => SyncedStates.IsStandaloneFile(s.Value.FileName)).Select(s => s.Key).ToHashSet(StringComparer.Ordinal)
            : [];
        var states = here.Where(s => !others.Contains(SyncedStates.RommSlotOf(s))).ToList();
        foreach (var (slot, server) in bank.Where(s => !others.Contains(s.Key)))
        {
            var named = emulator switch
            {
                ProfileSaves.Ppsspp => SyncedStates.ForPpssppSlot(target.Folder, slot, server.FileName),
                ProfileSaves.Pcsx2 => SyncedStates.ForPcsx2Slot(slot, server.FileName),
                _ => SyncedStates.ForSlot(target.Game.RomPath, slot),
            };
            if (named is not null && !states.Any(s => SyncedStates.RommSlotOf(s) == slot))
            {
                states.Add(named);
            }
        }

        return states;
    }

    /// <summary>One state's step: its MD5 here when it's to go up (in the push that follows), and whether both sides now have the same state.</summary>
    private async Task<(string? Upload, bool Same)> StateStepAsync(
        Target target, Session session, SyncedSave state, RommSnapshotState? server, StoredRecord? record, Outcome outcome, CancellationToken cancellationToken)
    {
        var path = Path.Combine(target.Folder, state.Paths[0]);
        if ((File.Exists(path) && new FileInfo(path).Length > SyncedStates.MaxBytes) || server?.FileSizeBytes > SyncedStates.MaxBytes)
        {
            outcome.Problems.Add($"{state.Name} is over 128 MB, so it doesn't sync.");
            return (null, false);
        }

        var (here, otherCores) = await Task.Run(() => (SaveFiles.Hash(target.Folder, state), IsAnotherCores(target, state)), cancellationToken).ConfigureAwait(false);
        if (otherCores && (session.Mode is Mode.AfterGame or Mode.Pass || here == server?.ContentHash))
        {
            _log.Write(LogLevel.Info, $"Saves: {state.Name} of {target.Game.Title} was made by another core than {target.Core}, so it stays on this computer.");
            return (null, false);
        }

        // Before a launch, another core's state is as none: the game's core can't load it, so the server's takes its place.
        switch (StepFor(otherCores ? SaveDecision.Decide(null, server?.ContentHash, null) : SaveDecision.Decide(here, server?.ContentHash, record?.Last), session.Mode))
        {
            case Step.Record:
                await RecordAsync(target, state, here!, server!.ContentHash!, server.Id).ConfigureAwait(false);
                return (null, true);
            case Step.Download when target.Core is { } core && server!.ContentHash is { } md5 && _misfiled.ContainsKey((core, md5)):
                return (null, false);
            case Step.Download:
                return (null, await DownloadStateAsync(target, session, state, server!, here, outcome, cancellationToken).ConfigureAwait(false));
            case Step.Upload:
                return (here, false);
            case Step.Ask:
                // A snapshot's state has no time of its own but the one RomM tags its file name with.
                var written = here is null ? (DateTimeOffset?)null : await Task.Run(() => SaveFiles.Stat(target.Folder, state).Written, cancellationToken).ConfigureAwait(false);
                outcome.Conflicts.Add(new SaveConflict(target.Game.Key, target.Profile.Id, state.Slot, state.Name, written, SyncedSaves.TimeOfTag(server?.FileName)));
                break;
        }

        if (server?.ContentHash != record?.SeenServerMd5)
        {
            await _library.WriteAsync(c =>
            {
                RommSaveStore.SetSeen(c, target.Profile.Id, target.Game.Key, state.Slot, target.RomId, state.Name, server?.ContentHash);
                return true;
            }, CancellationToken.None).ConfigureAwait(false);
        }

        return (null, false);
    }

    /// <summary>
    /// The server's thumbnails of the states that are the same on both sides and have none here: PPSSPP's list shows a
    /// state without one black. Last, so the states come first within a launch's time limit, and a thumbnail missed, or
    /// of a state brought before thumbnails were (until 2026-12-22), comes at the next sync. A failure is only logged:
    /// the states are in place.
    /// </summary>
    private async Task BringThumbnailsAsync(
        Target target, Session session, IReadOnlyList<(SyncedSave State, RommSnapshotState Server)> same, CancellationToken cancellationToken)
    {
        foreach (var (state, server) in same)
        {
            var path = SyncedStates.Thumbnail(target.Folder, state);
            if (server.Screenshot is not { } screenshot || !SyncedStates.HasThumbnailBeside(state) || File.Exists(path))
            {
                continue;
            }

            try
            {
                if (await session.Client.DownloadScreenshotAsync(screenshot.Id, cancellationToken).ConfigureAwait(false) is { Length: > 0 } bytes)
                {
                    await Task.Run(() => SaveFiles.Replace(path, bytes, null), CancellationToken.None).ConfigureAwait(false);
                }
            }
            catch (ProviderException e)
            {
                _log.Write(LogLevel.Warning, $"Saves: the screenshot of {state.Name} couldn't be brought from RomM ({e.Message}); the next sync tries again.");
                return;
            }
        }
    }

    /// <summary>Whether the RetroArch state here was written by another core than the game's now: the one it ran before, or one picked in RetroArch.</summary>
    private bool IsAnotherCores(Target target, SyncedSave state)
    {
        if (target.Core is not { } core || !SyncedStates.IsState(state.Slot))
        {
            return false;
        }

        var path = Path.Combine(target.Folder, state.Paths[0]);
        if (!File.Exists(path))
        {
            return false;
        }

        using var file = File.OpenRead(path);
        return IsAnotherCores(file, core, state.Name);
    }

    /// <summary><see cref="SyncedStates.IsFromAnotherCore"/>, a corrupt state logged and taken for the core's: it syncs as before, by its bytes.</summary>
    private bool IsAnotherCores(Stream state, string core, string name)
    {
        try
        {
            return SyncedStates.IsFromAnotherCore(state, core);
        }
        catch (InvalidDataException e)
        {
            _log.Write(LogLevel.Warning, $"Saves: which core made {name} couldn't be read ({e.Message}).");
            return false;
        }
    }

    /// <summary>Brings a state here, checked against its MD5; this computer's kept first, then the one brought. Whether it was used.</summary>
    private async Task<bool> DownloadStateAsync(
        Target target, Session session, SyncedSave state, RommSnapshotState server, string? here, Outcome outcome, CancellationToken cancellationToken)
    {
        var bytes = await session.Client.DownloadStateAsync(server.Id, cancellationToken).ConfigureAwait(false);
        var brought = bytes is null ? null : SaveFiles.HashOf(bytes, zipped: false);
        if (bytes is null || (server.ContentHash is { } expected && expected != brought))
        {
            outcome.Failed++;
            outcome.Problems.Add($"{state.Name} from the server isn't what RomM says it is, so it wasn't used.");
            return false;
        }

        using (var content = new MemoryStream(bytes))
        {
            if (target.Core is { } core && IsAnotherCores(content, core, state.Name))
            {
                _misfiled[(core, brought!)] = true;
                Note(outcome, $"RomM's {state.Name} of {target.Game.Title} was made by another RetroArch core than the one the game uses here, so it wasn't used.");
                return false;
            }
        }

        // Once the bytes are here, the write and its record finish whatever the time limit says.
        var system = target.Game.Key.SystemId;
        var local = await Task.Run(() =>
        {
            var at = _clock.GetUtcNow();
            if (here is not null && SaveFiles.Read(target.Folder, state) is { } current)
            {
                SaveBackups.Keep(target.Backups, system, state, current, here, KeptFrom.Here, at);
            }

            SaveFiles.Write(target.Folder, state, bytes);
            if (SyncedStates.HasThumbnailBeside(state))
            {
                // The replaced state's: BringThumbnailsAsync brings this one's.
                File.Delete(SyncedStates.Thumbnail(target.Folder, state));
            }

            SaveBackups.Keep(target.Backups, system, state, bytes, brought!, KeptFrom.Server, at);
            return SaveFiles.Hash(target.Folder, state);
        }, CancellationToken.None).ConfigureAwait(false);
        await RecordAsync(target, state, local, server.ContentHash ?? brought!, server.Id).ConfigureAwait(false);
        outcome.Downloaded++;
        _log.Write(LogLevel.Info, $"Saves: {state.Name} of {target.Game.Title} brought from RomM ({target.Profile.Id}).");
        return true;
    }

    /// <summary>
    /// One push of the core's whole bank, the states going up in it and the <paramref name="deleted"/> left out of it, which
    /// deletes them: the server's states either way kept here first. A stale push (another device pushed since the channel was read) is left for the next sync.
    /// </summary>
    private async Task PushStatesAsync(
        Target target, Session session, int fileId, RommChannel? channel, (string Emulator, string Bank) rules, IReadOnlyDictionary<string, RommSnapshotState> bank,
        IReadOnlyList<(SyncedSave State, string Md5)> uploads, IReadOnlyList<SyncedSave> deleted, Outcome outcome, CancellationToken cancellationToken)
    {
        var slots = bank.Where(s => s.Value.ContentHash is not null).ToDictionary(s => s.Key, s => s.Value.ContentHash!, StringComparer.Ordinal);
        foreach (var state in deleted)
        {
            var slot = SyncedStates.RommSlotOf(state);
            if (!await KeepServerStateAsync(target, session, state, bank[slot], outcome, cancellationToken).ConfigureAwait(false))
            {
                return;
            }

            slots.Remove(slot);
        }

        var files = new List<RommStateFile>();
        foreach (var (state, md5) in uploads)
        {
            var slot = SyncedStates.RommSlotOf(state);
            if (bank.TryGetValue(slot, out var replaced) && !await KeepServerStateAsync(target, session, state, replaced, outcome, cancellationToken).ConfigureAwait(false))
            {
                return;
            }

            var (bytes, thumbnail) = await Task.Run(() => (SaveFiles.Read(target.Folder, state), SyncedStates.ReadThumbnail(target.Folder, state)), cancellationToken).ConfigureAwait(false);
            if (bytes is null)
            {
                return;
            }

            slots[slot] = md5;
            files.Add(new RommStateFile(slot, state.Name, bytes, thumbnail, Path.GetFileName(SyncedStates.Thumbnail(target.Folder, state))));
        }

        var push = new RommSnapshotPush(fileId, channel?.Id, channel?.CurrentSnapshotId, rules.Emulator == ProfileSaves.RetroArch ? Libretro : rules.Emulator, rules.Bank, slots, files, session.DeviceId) { AlsoBanks = [.. BankNames(rules.Bank).Skip(1)] };
        var result = await session.Client.PushSnapshotAsync(push, cancellationToken).ConfigureAwait(false);
        if (result.HardcoreDowngrade)
        {
            Note(outcome, HardcoreStates(target));
            return;
        }

        if (result.Snapshot is not { } snapshot)
        {
            outcome.Failed += uploads.Count + deleted.Count;
            outcome.Problems.Add($"RomM refused {target.Game.Title}'s states: another device sent its own meanwhile. The next sync tries again.");
            return;
        }

        foreach (var state in deleted)
        {
            await RecordDeletionAsync(target.Profile, target.Game.Key, state, target.RomId, null).ConfigureAwait(false);
            _log.Write(LogLevel.Info, $"Saves: {state.Name} of {target.Game.Title} deleted from RomM ({target.Profile.Id}).");
        }

        var sent = BankOf(snapshot, rules.Bank);
        for (var i = 0; i < uploads.Count; i++)
        {
            var (state, md5) = uploads[i];
            var bytes = files[i].Bytes;
            var stored = sent.GetValueOrDefault(SyncedStates.RommSlotOf(state));
            await Task.Run(() => SaveBackups.Keep(target.Backups, target.Game.Key.SystemId, state, bytes, md5, KeptFrom.Here, _clock.GetUtcNow()), CancellationToken.None)
                .ConfigureAwait(false);
            await RecordAsync(target, state, md5, stored?.ContentHash ?? md5, stored?.Id ?? 0).ConfigureAwait(false);
            outcome.Uploaded++;
            _log.Write(LogLevel.Info, $"Saves: {state.Name} of {target.Game.Title} sent to RomM ({target.Profile.Id}).");
        }
    }

    /// <summary>The server's state a push replaces, kept here first (unless a kept copy has its MD5); false when it couldn't be.</summary>
    private async Task<bool> KeepServerStateAsync(Target target, Session session, SyncedSave state, RommSnapshotState replaced, Outcome outcome, CancellationToken cancellationToken)
    {
        var system = target.Game.Key.SystemId;
        if (replaced.ContentHash is not { } md5 || await Task.Run(() => SaveBackups.Find(target.Backups, system, state.Name, md5), cancellationToken).ConfigureAwait(false) is not null)
        {
            return true;
        }

        if (await session.Client.DownloadStateAsync(replaced.Id, cancellationToken).ConfigureAwait(false) is not { } old)
        {
            outcome.Failed++;
            outcome.Problems.Add($"The server's {state.Name} couldn't be kept before it was replaced, so it wasn't.");
            return false;
        }

        await Task.Run(() => SaveBackups.Keep(target.Backups, system, state, old, md5, KeptFrom.Server, _clock.GetUtcNow()), cancellationToken).ConfigureAwait(false);
        return true;
    }

}

using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

/// <summary>One of a player's savestates of a game, on this computer.</summary>
/// <param name="Folder">The folder <see cref="SyncedSave.Paths"/> are in.</param>
/// <param name="Written">When its file was written: a state brought from RomM, when it came.</param>
/// <param name="EmulatorId">The emulator that made it, by the play session it was written in; null when that isn't known.</param>
public sealed record GameState(SyncedSave Save, string Folder, DateTimeOffset Written, string? EmulatorId);

/// <param name="States">Newest first.</param>
/// <param name="Why">Why its states can't be listed; null when they can, there or not.</param>
/// <param name="OnRomm">They sync, so deleting one deletes it from RomM too.</param>
public sealed record GameStates(IReadOnlyList<GameState> States, string? Why, bool OnRomm);

/// <summary>Where a state was deleted (<see cref="RommSaveSync.DeleteStateAsync"/>).</summary>
public enum StateDeletion
{
    /// <summary>The game's states don't sync.</summary>
    HereOnly,

    /// <summary>Here, and it isn't on RomM any more.</summary>
    Everywhere,

    /// <summary>Here; RomM couldn't be told, so the next sync that sends the game's saves deletes it there.</summary>
    RommLater,
}

// The savestate picker (docs/ARCHITECTURE.md A5 Profiles, "Savestate picker"): a game's states for the current profile,
// synced or not, and deleting one. Loading one is the launch's (StateLoading).
public sealed partial class RommSaveSync
{
    /// <summary>How long before its session a state may have been written and still be its emulator's: the launch's pull brings only its core's.</summary>
    private static readonly TimeSpan BeforeSession = TimeSpan.FromSeconds(15);

    /// <summary>How long after its session's end a state may have been written: the clock and the file system don't agree to the moment.</summary>
    private static readonly TimeSpan AfterSession = TimeSpan.FromSeconds(5);

    /// <summary>The player's savestates of the game on this computer, for the game's emulator. No network but what finds a PS2 game's serial; reads files.</summary>
    public async Task<GameStates> StatesAsync(GameDetails game, Profile? player, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        var (emulator, _) = LaunchPlanner.Resolve(_library.Config, game);
        var rules = SavesKind(emulator) is { } kind ? StatesOf(kind, LibretroCore(emulator)) : null;
        var why = game.Remote ? "It isn't downloaded yet."
            : player is not { ManageSaves: true } ? $"The launcher doesn't manage {player?.Name ?? "this player"}'s saves, so it can't show their savestates."
            : rules is null ? $"The launcher can't show {emulator?.Name ?? "its emulator"}'s savestates."
            : null;
        if (why is not null)
        {
            return new GameStates([], why, OnRomm: false);
        }

        var folder = Places(player!.Id, game.Key.SystemId).Folder;
        var (learned, sessions) = await _library.ReadAsync(
            c => (RommSaveStore.Learned(c, player.Id, game.Key), LibraryStore.Sessions(c, game.Key, player.Id)), cancellationToken).ConfigureAwait(false);
        var serial = rules!.Value.Emulator == ProfileSaves.Pcsx2
            ? (await Ps2SerialAsync(game, (int)(game.RommId ?? 0), learned, cancellationToken).ConfigureAwait(false)).Serial
            : null;
        var states = await Task.Run(() => StatesHere(rules.Value.Emulator, folder, game.RomPath, learned, serial)
            .Select(s => (Save: s, SaveFiles.Stat(folder, s).Written))
            .OrderByDescending(s => s.Written)
            .Select(s => new GameState(s.Save, folder, s.Written, MadeBy(s.Written, sessions, emulator!)))
            .ToList(), cancellationToken).ConfigureAwait(false);
        return new GameStates(states, null, await StatesSyncAsync(game, player, cancellationToken).ConfigureAwait(false) is not null);
    }

    /// <summary>
    /// Deletes one of the player's states, its screenshot with it, a copy kept for the game's Saves page; then, when the
    /// game's states sync, from RomM: the one it last synced as. A newer one another device sent there stays, and comes
    /// before the next launch. With RomM out of reach, the next sync deletes it there.
    /// </summary>
    /// <exception cref="IOException">The state couldn't be read, kept or deleted.</exception>
    public async Task<StateDeletion> DeleteStateAsync(GameDetails game, Profile player, GameState state, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(player);
        ArgumentNullException.ThrowIfNull(state);

        // Its own core's bank, when that isn't the game's now.
        game = game with { EmulatorOverride = state.EmulatorId ?? game.EmulatorOverride };
        var target = await StatesSyncAsync(game, player, cancellationToken).ConfigureAwait(false);
        await _game.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            await DeleteHereAsync(game, player, state, target?.RomId).ConfigureAwait(false);
        }
        finally
        {
            _game.Release();
        }

        if (target is null)
        {
            return StateDeletion.HereOnly;
        }

        await SetUnsentAsync(player, game.Key, true).ConfigureAwait(false);
        var report = await WithinAsync(ResolveLimit, ct => SyncGameAsync(game, player, Mode.Pass, null, ct), cancellationToken).ConfigureAwait(false);
        if (await IsDeletionOwedAsync(game, player, state).ConfigureAwait(false))
        {
            return StateDeletion.RommLater;
        }

        if (report.Problems.Count == 0)
        {
            await SetUnsentAsync(player, game.Key, false).ConfigureAwait(false);
        }

        return StateDeletion.Everywhere;
    }

    /// <summary>The game's target when its states sync with RomM; else null.</summary>
    private async Task<Target?> StatesSyncAsync(GameDetails game, Profile player, CancellationToken cancellationToken) =>
        SyncFile is null ? null : (await TargetAsync(game, player, null, cancellationToken).ConfigureAwait(false)).Target;

    /// <summary>
    /// The state's copy kept, its record saying it's gone from here and what's left on the server, then its files deleted.
    /// Once begun it finishes, whatever is cancelled.
    /// </summary>
    /// <param name="romId">The game's ROM on RomM when its states sync.</param>
    private async Task DeleteHereAsync(GameDetails game, Profile player, GameState state, int? romId)
    {
        var (folder, backups) = Places(player.Id, game.Key.SystemId);
        var here = await Task.Run(() =>
        {
            SaveBackups.KeepHere(backups, game.Key.SystemId, folder, state.Save, _clock.GetUtcNow());
            return SaveFiles.Hash(folder, state.Save);
        }).ConfigureAwait(false);
        var records = await _library.ReadAsync(c => RommSaveStore.Records(c, player.Id, game.Key), CancellationToken.None).ConfigureAwait(false);
        var onServer = records.GetValueOrDefault(state.Save.Slot)?.Last is { } last ? last.ServerMd5 : romId is null ? null : here;
        await RecordDeletionAsync(player, game.Key, state.Save, romId ?? 0, onServer).ConfigureAwait(false);
        await Task.Run(() =>
        {
            File.Delete(Path.Combine(folder, state.Save.Paths[0]));
            if (SyncedStates.HasThumbnailBeside(state.Save))
            {
                File.Delete(SyncedStates.Thumbnail(folder, state.Save));
            }
        }).ConfigureAwait(false);
        _log.Write(LogLevel.Info, $"Saves: {state.Save.Name} of {game.Title} deleted by the player, a copy kept ({player.Id}).");
    }

    /// <summary>
    /// The state's record once it's gone from here: with <paramref name="onServer"/>, its deletion there is owed; null,
    /// it's gone there too, the record left so its kept copies are found.
    /// </summary>
    private Task RecordDeletionAsync(Profile player, GameKey game, SyncedSave state, int romId, string? onServer)
    {
        var record = new StoredRecord(state.Name, null, onServer, null, onServer, _clock.GetUtcNow().ToUnixTimeMilliseconds());
        return _library.WriteAsync(c =>
        {
            RommSaveStore.SetRecord(c, player.Id, game, state.Slot, romId, record);
            return true;
        }, CancellationToken.None);
    }

    private async Task<bool> IsDeletionOwedAsync(GameDetails game, Profile player, GameState state)
    {
        var records = await _library.ReadAsync(c => RommSaveStore.Records(c, player.Id, game.Key), CancellationToken.None).ConfigureAwait(false);
        return records.GetValueOrDefault(state.Save.Slot) is { DeletionOwed: true };
    }

    /// <summary>The emulator's states the player deleted that RomM may still have, none of them saved here again since.</summary>
    private static List<SyncedSave> DeletionsOwed(Target target, string emulator, IReadOnlyList<SyncedSave> here, IReadOnlyDictionary<string, StoredRecord> records) =>
    [
        .. records.Where(r => r.Value.DeletionOwed && !here.Any(s => s.Slot == r.Key))
            .Select(r => SyncedStates.ForRecord(emulator, target.Folder, target.Game.RomPath, r.Key, r.Value.LocalName))
            .OfType<SyncedSave>(),
    ];

    /// <summary>Deleted states the server has no more, in any core's bank: nothing is owed for them.</summary>
    private async Task SettleGoneAsync(Target target, IEnumerable<SyncedSave> owed, RommSnapshotInfo? snapshot, IReadOnlyDictionary<string, StoredRecord> records)
    {
        var onServer = (snapshot?.States?.Values.SelectMany(b => b.Values) ?? []).Select(s => s.ContentHash).ToHashSet(StringComparer.Ordinal);
        foreach (var state in owed.Where(s => !onServer.Contains(records[s.Slot].ServerMd5)))
        {
            await RecordDeletionAsync(target.Profile, target.Game.Key, state, target.RomId, null).ConfigureAwait(false);
        }
    }

    /// <summary>
    /// The emulator a state written at <paramref name="written"/> was made with: the one of the game's session then, for
    /// RetroArch's cores, which share a game's state files; <paramref name="current"/> for the others, which don't.
    /// </summary>
    /// <param name="sessions">The player's sessions of the game, newest first.</param>
    private string? MadeBy(DateTimeOffset written, IReadOnlyList<(string Emulator, DateTimeOffset StartedAt, DateTimeOffset? EndedAt)> sessions, EmulatorConfig current)
    {
        if (current.Saves != ProfileSaves.RetroArch)
        {
            return current.Id;
        }

        var session = sessions.FirstOrDefault(s => s.StartedAt <= written + BeforeSession);

        // One the launcher didn't see end was closed at its start (LibraryStore.CloseOrphanedSessions).
        var after = session.EndedAt is { } ended && ended > session.StartedAt && written > ended + AfterSession;
        return !after && session.Emulator is { } id && _library.Config.Emulators.TryGetValue(id, out var emulator) && emulator.Saves == ProfileSaves.RetroArch ? id : null;
    }
}

using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

/// <summary>Where a game's saves stand with RomM, for its details (worst first: a conflict outranks the rest).</summary>
public enum SaveSyncState
{
    /// <summary>Saves don't sync: no profiles, no server, or sync is off (for everyone, or for the game's system).</summary>
    Off,

    /// <summary>The profile isn't linked to a RomM account (or was linked on another server).</summary>
    NotLinked,

    /// <summary>The game isn't tied to a RomM ROM: neither downloaded from it, matched by a sync, nor saved to it.</summary>
    NotOnRomm,

    /// <summary>Its emulator's saves don't sync in R2 (Dolphin's, a storage's, PCSX2's shared cards…).</summary>
    NotSynced,

    /// <summary>No save on either side yet.</summary>
    NoSave,

    UpToDate,

    /// <summary>A save only here, or changed here: the next sync sends it.</summary>
    ToSend,

    /// <summary>A save only on the server, or changed there: the next sync brings it.</summary>
    ToFetch,

    /// <summary>Changed on both sides: asked before the next launch.</summary>
    Conflict,
}

/// <summary>Whose save is kept when both sides changed.</summary>
public enum SaveSide
{
    Here,
    Server,
}

/// <summary>A save changed on both sides, to ask about before a launch.</summary>
/// <param name="ChangedHere">When the save here was last written; null when it isn't here.</param>
/// <param name="ChangedOnServer">When RomM stored its current one; null when RomM didn't say.</param>
public sealed record SaveConflict(GameKey Game, string Profile, string Slot, string Name, DateTimeOffset? ChangedHere, DateTimeOffset? ChangedOnServer)
{
    /// <summary>The other device that sent the server's (<see cref="RommSaveSync.WithDevicesAsync"/>); null when it isn't known.</summary>
    public string? ServerDevice { get; init; }

    /// <summary>The core that made the server's save, when it isn't the game's here and may keep its saves otherwise; null for the game's own.</summary>
    public string? ServerCore { get; init; }
}

/// <summary>A save's status: its slot, its name, and where it stands.</summary>
public sealed record SaveSlotStatus(string Slot, string Name, SaveSyncState State, DateTimeOffset? SyncedAt);

/// <param name="Why">Why it doesn't sync, for <see cref="SaveSyncState.Off"/> to <see cref="SaveSyncState.NotSynced"/>.</param>
/// <param name="Username">The profile's RomM user, once linked.</param>
public sealed record GameSaveStatus(SaveSyncState State, string? Why, string? Username, IReadOnlyList<SaveSlotStatus> Saves)
{
    /// <summary>Why its saves don't sync though its savestates do, a sentence (a 3DS core's, a GameCube game's raw card on Dolphin's core: R7); null when they sync.</summary>
    public string? Note { get; init; }
}

/// <summary>What a sync did.</summary>
/// <param name="Conflicts">Saves changed on both sides that it left: before a launch, to ask about.</param>
/// <param name="Problems">What failed, for the log and a card; nothing was lost.</param>
/// <param name="Reached">Whether the server answered (an offline, slow or unknown server is passed over).</param>
public sealed record SaveSyncReport(int Uploaded, int Downloaded, IReadOnlyList<SaveConflict> Conflicts, IReadOnlyList<string> Problems, bool Reached)
{
    public static readonly SaveSyncReport None = new(0, 0, [], [], false);

    /// <summary>What the player should know that no later sync changes, so nothing is left to send again: a hardcore save on the server (R10).</summary>
    public IReadOnlyList<string> Notes { get; init; } = [];

    public bool TimedOut { get; init; }

    /// <summary>The game's saves don't sync (not linked, not on RomM, or not its emulator's): there was nothing to send.</summary>
    public bool NothingToSync { get; init; }
}

/// <summary>A save's kept copies (R2), for the game's Saves page.</summary>
public sealed record KeptSave(SyncedSave Save, IReadOnlyList<KeptCopy> Copies);

/// <summary>
/// Syncs profiles' saves with their RomM accounts (R2, A5 RomM "Save sync"; docs/romm-api.md, "Save sync"). Before a
/// launch, a pull of what the server has that's strictly newer, within <see cref="PullLimit"/>; after the game, a push
/// in which the session that ended wins a conflict; and passes over every game with saves, which never settle one.
/// Decided by MD5s against each save's record of its last sync (<see cref="SaveDecision"/>), never by RomM's answer,
/// which goes by times. Nothing is replaced without a kept copy (<see cref="SaveBackups"/>), and nothing is deleted but a state the player deletes (<see cref="DeleteStateAsync"/>).
/// One game's sync at a time. Network and file I/O: never on the main thread, never in a bench.
/// </summary>
public sealed partial class RommSaveSync : IDisposable
{
    /// <summary>The most a launch waits for its pull: an offline or slow server never holds a game up longer.</summary>
    public static readonly TimeSpan PullLimit = TimeSpan.FromSeconds(2);

    /// <summary>The most a launch waits for a conflict's answer to be carried out.</summary>
    public static readonly TimeSpan ResolveLimit = TimeSpan.FromSeconds(10);

    private readonly LibraryService _library;
    private readonly Func<string, string?> _profileToken;
    private readonly Func<string?, Action<string>, HttpClient> _clients;
    private readonly TimeProvider _clock;
    private readonly ILog _log;
    private readonly SemaphoreSlim _game = new(1, 1);

    /// <param name="profileToken">A profile's RomM token, read from secrets.toml at each use (<see cref="ProviderAccounts.ProfileRommToken"/>).</param>
    /// <param name="clients">Makes the HttpClients, as <see cref="RommService"/>'s do; tests pass one over a fake handler.</param>
    public RommSaveSync(
        LibraryService library, Func<string, string?> profileToken, Func<string?, Action<string>, HttpClient>? clients = null, TimeProvider? clock = null, ILog? log = null)
    {
        ArgumentNullException.ThrowIfNull(library);
        ArgumentNullException.ThrowIfNull(profileToken);
        _library = library;
        _profileToken = profileToken;
        _clients = clients ?? RommClient.CreateHttpClient;
        _clock = clock ?? TimeProvider.System;
        _log = log ?? new NullLog();
    }

    /// <summary>The device's last check of the server (<see cref="RommConnection.Status"/>): a server known to be off or offline is passed over at once.</summary>
    public Func<RommState>? ServerState { get; set; }

    /// <summary>
    /// Raised, on the sync's thread, when a sync couldn't reach the server or it answered too late: the app checks the
    /// server again, so the next launch knows at once that it's offline instead of waiting for it (2 s each time).
    /// </summary>
    public event Action? ServerUnreachable;

    /// <summary>
    /// Before a launch: brings what the server has that's strictly newer, within <see cref="PullLimit"/>, and returns
    /// the conflicts to ask about (<see cref="ResolveAsync"/>). Never throws but for cancellation; a failure is a problem.
    /// </summary>
    /// <param name="player">Who's playing (null with no profiles: nothing syncs).</param>
    public Task<SaveSyncReport> BeforeLaunchAsync(GameDetails game, Profile? player, CancellationToken cancellationToken) =>
        WithinAsync(PullLimit, ct => SyncGameAsync(game, player, Mode.Pull, null, ct), cancellationToken);

    /// <summary>The player's answer to conflicts: their save here or the server's, the other kept as a copy.</summary>
    public Task<SaveSyncReport> ResolveAsync(GameDetails game, Profile? player, SaveSide keep, CancellationToken cancellationToken) =>
        WithinAsync(ResolveLimit, ct => SyncGameAsync(game, player, keep == SaveSide.Here ? Mode.KeepHere : Mode.KeepServer, null, ct), cancellationToken);

    /// <summary>
    /// As the game starts: its saves are marked unsent, so a crash or a power cut during it doesn't leave them here
    /// until its next session (R10); the push after the game, or a later pass, clears the mark. A file the game's core
    /// shares between games is looked at too, to know after it what it wrote there (R12).
    /// </summary>
    public async Task StartingAsync(GameDetails game, Profile player)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(player);
        await CarryOverAsync(game, player).ConfigureAwait(false);
        await RememberSharedAsync(game, player).ConfigureAwait(false);
        await SetUnsentAsync(player, game.Key, true).ConfigureAwait(false);
    }

    /// <summary>
    /// After the game: its session is queued for RomM, what it wrote is learned (cards and folders named by the
    /// emulator), then its saves are pushed, and this session wins a conflict (the server's copy kept here first); then
    /// the player's queued sessions are sent.
    /// </summary>
    /// <param name="played">How long the game ran; its session is sent to RomM when it's more than nothing.</param>
    public async Task<SaveSyncReport> AfterGameAsync(GameDetails game, Profile? player, DateTimeOffset startedAt, TimeSpan played, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);

        // Marked unsent until the push is done, so a failed one, or a quit during it, is sent again after the next
        // catalogue sync (SendUnsentAsync) instead of waiting for the game's next session.
        if (player is not null)
        {
            await SetUnsentAsync(player, game.Key, true).ConfigureAwait(false);
            await ClaimSharedAsync(game, player).ConfigureAwait(false);
        }

        // The saves first: a PC game RomM doesn't have is added before they go up, and its session needs its ROM.
        var report = await Guarded(SyncGameAsync(game, player, Mode.AfterGame, startedAt, cancellationToken)).ConfigureAwait(false);
        if (player is not null && (report.NothingToSync || report.Reached && report.Problems.Count == 0))
        {
            await SetUnsentAsync(player, game.Key, false).ConfigureAwait(false);
        }

        if (player is not null && report.NothingToSync)
        {
            await TellIdAsync(game, player, startedAt, cancellationToken).ConfigureAwait(false);
        }

        try
        {
            await QueuePlayAsync(game, player, startedAt, played, cancellationToken).ConfigureAwait(false);
        }
        catch (Microsoft.Data.Sqlite.SqliteException e)
        {
            _log.Write(LogLevel.Warning, $"Saves: the play session of {game.Title} couldn't be queued for RomM ({e.Message}).");
        }

        if (player is not null)
        {
            await FlushPlaysAsync(player, cancellationToken).ConfigureAwait(false);
        }

        return report;
    }


    /// <summary>The game's saves' status for <paramref name="profile"/>, from its files and records: no network.</summary>
    public async Task<GameSaveStatus> StatusAsync(GameDetails game, Profile? profile, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        var (target, state, why) = await TargetAsync(game, profile, null, cancellationToken).ConfigureAwait(false);
        if (target is null)
        {
            return new GameSaveStatus(state, why, null, []);
        }

        return await Task.Run(() => Status(target, AllStates(target.Kind, target.Core, target.Folder, target.Game.RomPath, target.Learned, target.Records, target.Ps2Serial)), cancellationToken)
            .ConfigureAwait(false);
    }

    /// <summary>The kept copies of the game's saves for <paramref name="profile"/>, those it has any of.</summary>
    public async Task<IReadOnlyList<KeptSave>> KeptCopiesAsync(GameDetails game, Profile profile, CancellationToken cancellationToken)
    {
        var place = await PlaceAsync(game, profile, cancellationToken).ConfigureAwait(false);
        if (place is null)
        {
            return [];
        }

        return await Task.Run<IReadOnlyList<KeptSave>>(() =>
        [
            .. place.Value.Saves.Select(s => new KeptSave(s, SaveBackups.List(place.Value.Backups, game.Key.SystemId, s.Name))).Where(k => k.Copies.Count > 0),
        ], cancellationToken).ConfigureAwait(false);
    }

    /// <summary>Puts a kept copy back (the save as it is kept first); the next sync sends it.</summary>
    /// <exception cref="SaveFileException">A zipped copy with a file outside its place.</exception>
    public async Task RestoreAsync(GameDetails game, Profile profile, KeptSave save, KeptCopy copy, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(save);
        var place = await PlaceAsync(game, profile, cancellationToken).ConfigureAwait(false)
            ?? throw new InvalidOperationException($"{game.Title}'s saves aren't a profile's.");
        await _game.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            await Task.Run(() => SaveBackups.Restore(place.Backups, game.Key.SystemId, place.Folder, save.Save, copy, _clock.GetUtcNow()), cancellationToken)
                .ConfigureAwait(false);
            _log.Write(LogLevel.Info, $"Saves: {save.Save.Name} of {game.Title} put back as it was {copy.At:u} ({profile.Id}).");
        }
        finally
        {
            _game.Release();
        }
    }

    /// <summary>The device's name and hostname for RomM: the machine's name, and a hash of the data folder, so two user folders on one machine are two devices.</summary>
    public static RommDeviceRequest Device(string dataDir)
    {
        var folder = Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(Path.GetFullPath(dataDir).ToUpperInvariant())))[..8];
        var platform = OperatingSystem.IsWindows() ? "Windows" : OperatingSystem.IsLinux() ? "Linux" : "Other";
        return new RommDeviceRequest($"Odyssey Launcher on {Environment.MachineName}", platform, "odyssey-launcher", CoreInfo.Version.Split('+')[0],
            $"odyssey-{Environment.MachineName}-{folder}".ToLowerInvariant());
    }

    public void Dispose() => _game.Dispose();

    /// <summary>Runs <paramref name="work"/> within <paramref name="limit"/>: past it, the work is stopped and the report says so.</summary>
    private async Task<SaveSyncReport> WithinAsync(TimeSpan limit, Func<CancellationToken, Task<SaveSyncReport>> work, CancellationToken cancellationToken)
    {
        using var within = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        within.CancelAfter(limit);
        try
        {
            return await Guarded(work(within.Token)).ConfigureAwait(false);
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            _log.Write(LogLevel.Info, $"Saves: the server took over {limit.TotalSeconds:0} s, so the game starts with the saves here.");
            ServerUnreachable?.Invoke();
            return SaveSyncReport.None with { TimedOut = true };
        }
    }

    /// <summary>A sync's failures as the report's problems, logged; only cancellation goes through.</summary>
    private async Task<SaveSyncReport> Guarded(Task<SaveSyncReport> sync)
    {
        try
        {
            return await sync.ConfigureAwait(false);
        }
        catch (Exception e) when (e is ProviderException or IOException or UnauthorizedAccessException or InvalidDataException or Microsoft.Data.Sqlite.SqliteException
            or PcSaveException)
        {
            _log.Write(LogLevel.Warning, $"Saves: the sync with RomM failed ({e.Message}); nothing was lost, and the next sync tries again.");
            if (e is ProviderException { Failure: ProviderFailure.Transient })
            {
                ServerUnreachable?.Invoke();
            }

            return SaveSyncReport.None with { Problems = [e.Message] };
        }
    }

    /// <summary>One game's sync, as <paramref name="mode"/> says: its target, a negotiation, then each save.</summary>
    private async Task<SaveSyncReport> SyncGameAsync(GameDetails game, Profile? player, Mode mode, DateTimeOffset? startedAt, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        if (!ServerReachable())
        {
            return SaveSyncReport.None;
        }

        var (target, _, _) = await TargetAsync(game, player, mode, cancellationToken).ConfigureAwait(false);
        if (target is null)
        {
            return SaveSyncReport.None with { NothingToSync = true };
        }

        if (startedAt is { } since)
        {
            target = await LearnAsync(target, since, cancellationToken).ConfigureAwait(false);
        }

        using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
        var client = Client(target.Server, target.Token, http, mode == Mode.Pull ? 1 : 3);
        var (present, _) = await Task.Run(() => Present([target]), cancellationToken).ConfigureAwait(false);
        // A RetroArch game's can be another core's, which it reads or the player is asked about.
        string[] emulators = target.Sigil is not null || target.SaveCore is not null ? PassEmulators() : target.ReadCore is { } core ? [.. CoreNames(core).Prepend(target.Kind).Append(Libretro).Distinct(StringComparer.Ordinal)] : [.. KindNames(target.Kind)];
        var request = new RommNegotiateRequest(string.Empty, [.. present.Select(p => p.Client)], [target.RomId], emulators, RestoreUnlisted: mode == Mode.Pull);
        var (negotiation, deviceId) = await NegotiateAsync(client, target.Account, request, cancellationToken).ConfigureAwait(false);
        var session = new Session(client, deviceId, negotiation.SessionId, mode, _clock.GetUtcNow().ToUnixTimeMilliseconds(), new(() => client.GetSavesAsync(target.RomId, cancellationToken)));
        var outcome = await SyncTargetAsync(target, session, ServerSaves(negotiation, target), cancellationToken).ConfigureAwait(false);
        await CompleteAsync(session, outcome, cancellationToken).ConfigureAwait(false);
        return outcome.Report(reached: true);
    }

    private bool ServerReachable() =>
        ServerState?.Invoke() is not (RommState.Off or RommState.Offline or RommState.Untrusted or RommState.Moved or RommState.TooOld);

    private enum Mode
    {
        /// <summary>Before a launch: downloads only; a conflict is asked.</summary>
        Pull,

        /// <summary>The player chose their save here: uploaded over the server's.</summary>
        KeepHere,

        /// <summary>The player chose the server's: downloaded over theirs.</summary>
        KeepServer,

        /// <summary>After a game: both ways, and the session wins a conflict.</summary>
        AfterGame,

        /// <summary>A pass: both ways; a conflict is left.</summary>
        Pass,
    }
}

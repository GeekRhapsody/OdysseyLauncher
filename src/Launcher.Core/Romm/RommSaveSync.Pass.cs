using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

// Passes over linked profiles' games (A5 RomM, "Save sync"): one negotiation a profile. Every game with saves, when the
// user asks (Settings > Library > RomM server, "Sync all saves"); or only the games whose saves couldn't be sent after
// they were played, after each catalogue sync (at start-up, and when the server comes back). A pass never settles a
// conflict: that's left for the game's next launch.
public sealed partial class RommSaveSync
{
    /// <summary>
    /// Syncs every linked profile's saves both ways, conflicts left. Games are looked at when the profile has a folder
    /// for their system or a record of them, or the server has a save for them. Never throws but for cancellation.
    /// </summary>
    public Task<SaveSyncReport> PassAsync(IProgress<JobProgress>? progress, CancellationToken cancellationToken) =>
        PassAsync(progress, unsentOnly: false, cancellationToken);

    /// <summary>
    /// Sends the saves of the games each linked profile couldn't send after playing them (a pass over those games
    /// alone), and its queued play sessions; no request for a profile with neither. Never throws but for cancellation.
    /// </summary>
    public Task<SaveSyncReport> SendUnsentAsync(IProgress<JobProgress>? progress, CancellationToken cancellationToken) =>
        PassAsync(progress, unsentOnly: true, cancellationToken);

    private async Task<SaveSyncReport> PassAsync(IProgress<JobProgress>? progress, bool unsentOnly, CancellationToken cancellationToken)
    {
        var romm = _library.Config.Settings.Romm;
        if (!ServerReachable() || romm.Url is not { } server || !romm.SyncSaves)
        {
            return SaveSyncReport.None;
        }

        var accounts = await _library.ReadAsync(RommSaveStore.Accounts, cancellationToken).ConfigureAwait(false);
        var linked = await _library.ReadAsync(c => RommSaveStore.LinkedGames(c, server.AbsoluteUri), cancellationToken).ConfigureAwait(false);
        var total = new Outcome();
        var reached = false;
        foreach (var profile in _library.Config.Settings.Profiles.List)
        {
            // Left out whole, not game by game, so what it had still to send is kept for when its saves are managed again (P5).
            if (!profile.ManageSaves || accounts.FirstOrDefault(a => a.Profile == profile.Id && a.Server == server.AbsoluteUri) is not { } account || _profileToken(profile.Id) is not { } token)
            {
                continue;
            }

            var report = await Guarded(PassProfileAsync(profile, account, token, linked, unsentOnly, progress, cancellationToken)).ConfigureAwait(false);
            await FlushPlaysAsync(profile, cancellationToken).ConfigureAwait(false);
            reached |= report.Reached;
            total.Add(ToOutcome(report));
        }

        var result = total.Report(reached);
        if (result.Uploaded + result.Downloaded + result.Conflicts.Count + result.Problems.Count > 0)
        {
            _log.Write(LogLevel.Info, $"Saves: a pass sent {result.Uploaded} and brought {result.Downloaded}; {result.Conflicts.Count} changed on both sides wait for their game's next launch.");
        }

        return result;
    }

    private async Task<SaveSyncReport> PassProfileAsync(Profile profile, RommAccount account, string token, IReadOnlyList<RommLinkedGame> linked, bool unsentOnly,
        IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        var unsent = await _library.ReadAsync(c => RommSaveStore.UnsentGames(c, profile.Id), cancellationToken).ConfigureAwait(false);
        if (unsentOnly && unsent.Count == 0)
        {
            return SaveSyncReport.None;
        }

        // Each game is reported ("looking"): a PC game's folders are caught up and it may be added to RomM, so a pass over
        // every game spends most of its time here.
        var candidates = await CandidatesAsync(profile, linked, unsentOnly ? unsent : null, cancellationToken).ConfigureAwait(false);
        var targets = new Dictionary<int, Target>();
        var looked = 0;
        foreach (var game in candidates)
        {
            // A game whose saves don't sync (any more) has nothing to send.
            if (await AddTargetAsync(targets, game, profile, cancellationToken).ConfigureAwait(false) == Looked.NoTarget && unsent.Contains(game.Game))
            {
                await SetUnsentAsync(profile, game.Game, false).ConfigureAwait(false);
            }

            progress?.Report(new JobProgress("looking", ++looked, candidates.Count));
        }

        if (unsentOnly && targets.Count == 0)
        {
            return SaveSyncReport.None;
        }

        var (present, unread) = await Task.Run(() => Present(targets.Values), cancellationToken).ConfigureAwait(false);
        using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
        var client = Client(_library.Config.Settings.Romm.Url!, token, http, 3);
        var request = new RommNegotiateRequest(string.Empty, [.. present.Select(p => p.Client)], unsentOnly ? [.. targets.Keys] : null, PassEmulators());
        var (negotiation, deviceId) = await NegotiateAsync(client, account, request, cancellationToken).ConfigureAwait(false);

        // In a pass over every game, those the server has saves for too.
        if (!unsentOnly)
        {
            var byRom = linked.GroupBy(g => g.RomId).ToDictionary(g => g.Key, g => g.First());
            foreach (var romId in negotiation.Operations.Select(o => o.RomId).Distinct().Where(id => !targets.ContainsKey(id) && byRom.ContainsKey(id)).ToList())
            {
                await AddTargetAsync(targets, byRom[romId], profile, cancellationToken).ConfigureAwait(false);
            }
        }

        var session = new Session(client, deviceId, negotiation.SessionId, Mode.Pass, _clock.GetUtcNow().ToUnixTimeMilliseconds(), new(() => client.GetSavesAsync(null, cancellationToken)));
        var outcome = new Outcome();
        var done = 0;
        foreach (var target in targets.Values)
        {
            var server = ServerSaves(negotiation, target);
            var synced = server.Count > 0 || target.Records.Count > 0 || present.Any(p => p.Target == target) || unread.Contains(target.RomId) || HasStatesHere(target)
                ? await SyncTargetAsync(target, session, server, cancellationToken).ConfigureAwait(false)
                : null;
            if (synced is not null)
            {
                outcome.Add(synced);
            }

            if ((synced is null || synced is { Playing: false, Problems.Count: 0 }) && unsent.Contains(target.Game.Key))
            {
                await SetUnsentAsync(profile, target.Game.Key, false).ConfigureAwait(false);
            }

            progress?.Report(new JobProgress("saves", ++done, targets.Count, target.Game.Title));
        }

        await CompleteAsync(session, outcome, cancellationToken).ConfigureAwait(false);
        return outcome.Report(reached: true);
    }

    /// <summary>
    /// The games a pass looks at: with <paramref name="only"/>, those of them it can find; otherwise the games with saves
    /// here or records first, then the PC games RomM doesn't have yet, which are added to it once they have saves (R3).
    /// </summary>
    private async Task<List<RommLinkedGame>> CandidatesAsync(Profile profile, IReadOnlyList<RommLinkedGame> linked, HashSet<GameKey>? only, CancellationToken cancellationToken)
    {
        var unlinkedPc = (await UnlinkedPcGamesAsync(_library.Config.Settings.Romm.Url!, cancellationToken).ConfigureAwait(false)).Select(game => new RommLinkedGame(game, 0));
        if (only is not null)
        {
            return [.. linked.Where(g => only.Contains(g.Game)).Concat(unlinkedPc.Where(g => only.Contains(g.Game)))];
        }

        var recorded = await _library.ReadAsync(c => RommSaveStore.RecordedGames(c, profile.Id), cancellationToken).ConfigureAwait(false);
        var root = Path.GetDirectoryName(Places(profile.Id, "x").Folder)!;
        var systems = await Task.Run(() => Directory.Exists(root) ? Directory.GetDirectories(root).Select(Path.GetFileName).ToHashSet(StringComparer.Ordinal) : [], cancellationToken)
            .ConfigureAwait(false);
        return [.. linked.Where(g => systems.Contains(g.Game.SystemId) || recorded.Contains(g.Game)).Concat(unlinkedPc)];
    }

    private async Task<Looked> AddTargetAsync(Dictionary<int, Target> targets, RommLinkedGame game, Profile profile, CancellationToken cancellationToken)
    {
        // A game being played is left alone: its emulator, or the game, may have its saves open.
        if (IsPlaying(game.Game))
        {
            return Looked.Playing;
        }

        if (targets.ContainsKey(game.RomId))
        {
            return Looked.Target;
        }

        if (await _library.GetGameAsync(game.Game, cancellationToken).ConfigureAwait(false) is not { } details)
        {
            return Looked.NoTarget;
        }

        var (target, _, _) = await TargetAsync(details, profile, Mode.Pass, cancellationToken).ConfigureAwait(false);
        if (target is null)
        {
            return Looked.NoTarget;
        }

        targets.TryAdd(target.RomId, target);
        return Looked.Target;
    }

    /// <summary>Marks the game's saves as not sent yet, or sent; a database that can't be written is logged, as the sync itself went on.</summary>
    private async Task SetUnsentAsync(Profile profile, GameKey game, bool unsent)
    {
        try
        {
            await _library.WriteAsync(c =>
            {
                RommSaveStore.SetUnsent(c, profile.Id, game, unsent);
                return true;
            }, CancellationToken.None).ConfigureAwait(false);
        }
        catch (Microsoft.Data.Sqlite.SqliteException e)
        {
            _log.Write(LogLevel.Warning, $"Saves: {game.PathKey} couldn't be marked as {(unsent ? "not sent yet" : "sent")} ({e.Message}).");
        }
    }

    private static Outcome ToOutcome(SaveSyncReport report)
    {
        var outcome = new Outcome { Uploaded = report.Uploaded, Downloaded = report.Downloaded };
        outcome.Conflicts.AddRange(report.Conflicts);
        outcome.Problems.AddRange(report.Problems);
        outcome.Notes.AddRange(report.Notes);
        return outcome;
    }

    /// <summary>What a pass found for a game it looked at.</summary>
    private enum Looked
    {
        /// <summary>Being played: left alone.</summary>
        Playing,

        Target,

        /// <summary>Gone from the library, or its saves don't sync.</summary>
        NoTarget,
    }
}

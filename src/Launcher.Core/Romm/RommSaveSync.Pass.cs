using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

// A pass over every linked profile's games with saves (R2: after start-up's warm-up, and when the server comes back):
// one negotiation a profile, for every save it has here and every save its RomM user has there. It never settles a
// conflict: that's left for the game's next launch.
public sealed partial class RommSaveSync
{
    /// <summary>
    /// Syncs every linked profile's saves both ways, conflicts left. Games are looked at when the profile has a folder
    /// for their system or a record of them, or the server has a save for them. Never throws but for cancellation.
    /// </summary>
    public async Task<SaveSyncReport> PassAsync(IProgress<JobProgress>? progress, CancellationToken cancellationToken)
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
            if (accounts.FirstOrDefault(a => a.Profile == profile.Id && a.Server == server.AbsoluteUri) is not { } account || _profileToken(profile.Id) is not { } token)
            {
                continue;
            }

            var report = await Guarded(PassProfileAsync(profile, account, token, linked, progress, cancellationToken)).ConfigureAwait(false);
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

    private async Task<SaveSyncReport> PassProfileAsync(
        Profile profile, RommAccount account, string token, IReadOnlyList<RommLinkedGame> linked, IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        var recorded = await _library.ReadAsync(c => RommSaveStore.RecordedGames(c, profile.Id), cancellationToken).ConfigureAwait(false);
        var root = Path.GetDirectoryName(Places(profile.Id, "x").Folder)!;
        var systems = await Task.Run(() => Directory.Exists(root) ? Directory.GetDirectories(root).Select(Path.GetFileName).ToHashSet(StringComparer.Ordinal) : [], cancellationToken)
            .ConfigureAwait(false);

        // The games with saves here or records first; those the server has saves for once it says so.
        var targets = new Dictionary<int, Target>();
        foreach (var game in linked.Where(g => systems.Contains(g.Game.SystemId) || recorded.Contains(g.Game)))
        {
            await AddTargetAsync(targets, game, profile, cancellationToken).ConfigureAwait(false);
        }

        // PC games with saves that RomM doesn't have yet are added to it (R3).
        foreach (var game in await UnlinkedPcGamesAsync(_library.Config.Settings.Romm.Url!, cancellationToken).ConfigureAwait(false))
        {
            await AddTargetAsync(targets, new RommLinkedGame(game, 0), profile, cancellationToken).ConfigureAwait(false);
        }

        var present = await Task.Run(() => Present(targets.Values), cancellationToken).ConfigureAwait(false);
        using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
        var client = Client(_library.Config.Settings.Romm.Url!, token, http, 3);
        var (negotiation, deviceId) = await NegotiateAsync(client, account, present, null, PassEmulators(), cancellationToken).ConfigureAwait(false);
        var byRom = linked.GroupBy(g => g.RomId).ToDictionary(g => g.Key, g => g.First());
        foreach (var romId in negotiation.Operations.Select(o => o.RomId).Distinct().Where(id => !targets.ContainsKey(id) && byRom.ContainsKey(id)).ToList())
        {
            await AddTargetAsync(targets, byRom[romId], profile, cancellationToken).ConfigureAwait(false);
        }

        var session = new Session(client, deviceId, negotiation.SessionId, Mode.Pass, _clock.GetUtcNow().ToUnixTimeMilliseconds());
        var outcome = new Outcome();
        var done = 0;
        foreach (var target in targets.Values)
        {
            var server = ServerSaves(negotiation, target);
            if (server.Count > 0 || target.Records.Count > 0 || present.Any(p => p.Target == target) || HasStatesHere(target))
            {
                outcome.Add(await SyncTargetAsync(target, session, server, cancellationToken).ConfigureAwait(false));
            }

            progress?.Report(new JobProgress("saves", ++done, targets.Count, target.Game.Title));
        }

        await CompleteAsync(session, outcome, cancellationToken).ConfigureAwait(false);
        return outcome.Report(reached: true);
    }

    private async Task AddTargetAsync(Dictionary<int, Target> targets, RommLinkedGame game, Profile profile, CancellationToken cancellationToken)
    {
        // A game being played is left alone: its emulator, or the game, may have its saves open.
        if (targets.ContainsKey(game.RomId) || IsPlaying(game.Game) || await _library.GetGameAsync(game.Game, cancellationToken).ConfigureAwait(false) is not { } details)
        {
            return;
        }

        var (target, _, _) = await TargetAsync(details, profile, Mode.Pass, cancellationToken).ConfigureAwait(false);
        if (target is not null && !targets.ContainsKey(target.RomId))
        {
            targets[target.RomId] = target;
        }
    }

    private static Outcome ToOutcome(SaveSyncReport report)
    {
        var outcome = new Outcome { Uploaded = report.Uploaded, Downloaded = report.Downloaded };
        outcome.Conflicts.AddRange(report.Conflicts);
        outcome.Problems.AddRange(report.Problems);
        return outcome;
    }
}

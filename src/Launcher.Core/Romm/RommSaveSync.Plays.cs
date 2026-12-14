using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// Play sessions with RomM (R2 phase 5; docs/romm-api.md, "Save sync"): each finished session of a game on RomM is
// queued for the profile's RomM user, whatever its emulator, and sent when the server answers (after the game, and in
// each pass), so none is lost offline; RomM skips one sent twice. Time played elsewhere is the ROM's sessions on other
// devices (another computer, RomM's web player).
public sealed partial class RommSaveSync
{
    /// <summary>The most the details screen waits for the time played elsewhere.</summary>
    public static readonly TimeSpan ElsewhereLimit = TimeSpan.FromSeconds(2);

    /// <summary>
    /// The time <paramref name="profile"/>'s RomM user played the game on other devices (another computer, RomM's web
    /// player), within <see cref="ElsewhereLimit"/>; null when it isn't known (not linked, not on RomM, the server
    /// unreachable or slow). Never throws but for cancellation.
    /// </summary>
    public async Task<TimeSpan?> PlayedElsewhereAsync(GameDetails game, Profile? profile, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        if (!ServerReachable() || (await LinkAsync(game, profile, null, cancellationToken).ConfigureAwait(false)).Link is not { } link)
        {
            return null;
        }

        using var within = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        within.CancelAfter(ElsewhereLimit);
        using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
        try
        {
            var plays = await Client(link.Server, link.Token, http, 1).GetPlaySessionsAsync(link.RomId, within.Token).ConfigureAwait(false);
            var elsewhere = plays.Where(p => p.DeviceId != link.Account.DeviceId).Sum(p => p.DurationMs);
            return TimeSpan.FromMilliseconds(elsewhere);
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            return null;
        }
        catch (ProviderException e)
        {
            _log.Write(LogLevel.Info, $"Saves: the time {link.Profile.Id} played {game.Title} elsewhere couldn't be read ({e.Message}).");
            return null;
        }
    }

    /// <summary>Queues a finished session of the game for the player's RomM user, when they're linked and the game is on RomM. No network.</summary>
    private async Task QueuePlayAsync(GameDetails game, Profile? player, DateTimeOffset startedAt, TimeSpan played, CancellationToken cancellationToken)
    {
        if (played <= TimeSpan.Zero || (await LinkAsync(game, player, null, cancellationToken).ConfigureAwait(false)).Link is not { } link)
        {
            return;
        }

        var play = new RommPlaySession(link.RomId, SyncedSaves.Autosave, startedAt, startedAt + played, (long)played.TotalMilliseconds);
        await _library.WriteAsync(c =>
        {
            RommSaveStore.QueuePlay(c, link.Profile.Id, play);
            return true;
        }, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// Sends the profile's queued play sessions, a hundred at a time, and takes those RomM took (or had already) off the
    /// queue; those it didn't take stay for the next time. The number sent; never throws but for cancellation.
    /// </summary>
    private async Task<int> FlushPlaysAsync(Profile profile, CancellationToken cancellationToken)
    {
        var romm = _library.Config.Settings.Romm;
        if (!ServerReachable() || romm.Url is not { } server || _profileToken(profile.Id) is not { } token
            || await _library.ReadAsync(c => RommSaveStore.Account(c, profile.Id), cancellationToken).ConfigureAwait(false) is not { } account
            || account.Server != server.AbsoluteUri)
        {
            return 0;
        }

        var sent = 0;
        using var http = _clients(romm.Certificate, static _ => { });
        var client = Client(server, token, http, 2);
        try
        {
            var deviceId = account.DeviceId;
            for (var queued = await QueuedAsync(profile, cancellationToken).ConfigureAwait(false); queued.Count > 0; queued = await QueuedAsync(profile, cancellationToken).ConfigureAwait(false))
            {
                deviceId ??= await RegisterAsync(client, account, cancellationToken).ConfigureAwait(false);
                await client.SendPlaySessionsAsync(deviceId, [.. queued.Select(q => q.Play)], cancellationToken).ConfigureAwait(false);
                await _library.WriteAsync(c =>
                {
                    RommSaveStore.DeletePlays(c, [.. queued.Select(q => q.Id)]);
                    return true;
                }, CancellationToken.None).ConfigureAwait(false);
                sent += queued.Count;
            }
        }
        catch (ProviderException e)
        {
            _log.Write(LogLevel.Info, $"Saves: {profile.Id}'s play sessions stay queued for the next sync ({e.Message}).");
        }

        return sent;
    }

    private Task<List<(long Id, RommPlaySession Play)>> QueuedAsync(Profile profile, CancellationToken cancellationToken) =>
        _library.ReadAsync(c => RommSaveStore.QueuedPlays(c, profile.Id, RommClient.PlaySessionsPerRequest), cancellationToken);
}

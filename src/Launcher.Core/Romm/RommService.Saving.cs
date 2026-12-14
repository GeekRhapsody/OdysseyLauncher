using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// Saving a game to RomM (2026-12-09, A5 RomM "Saving to RomM"): its title, metadata, cover and manual, onto the ROM it
// is, or onto a game with no file that the save adds to its system's platform.
public sealed partial class RommService
{
    /// <summary>
    /// Where saving <paramref name="key"/> to RomM would go (<see cref="RommSaving.Target"/>), from the catalogue,
    /// without the network; null without a server, or when the game isn't in the library.
    /// </summary>
    public async Task<RommSaveTarget?> DescribeSaveAsync(GameKey key, CancellationToken cancellationToken)
    {
        if (_library.Config.Settings.Romm.Url is not { } server
            || await _library.GetGameAsync(key, cancellationToken).ConfigureAwait(false) is not { } game)
        {
            return null;
        }

        var linked = await _library.GetRommLinkAsync(key, server, cancellationToken).ConfigureAwait(false);
        return await TargetAsync(game, linked, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// Saves the game's title, metadata and media (its cover and manual) to RomM, adding it there first when the server
    /// doesn't have it, and remembers the ROM it went to. A ROM it was saved to before that RomM has since lost is
    /// forgotten, and the game saved as if it never was. Throws <see cref="ProviderException"/> when the server refuses
    /// or fails, and <see cref="InvalidOperationException"/> without an address or a token.
    /// </summary>
    public async Task<RommSaveOutcome> SaveAsync(GameKey key, CancellationToken cancellationToken)
    {
        var settings = _library.Config.Settings.Romm;
        var token = _token();
        if (settings.Url is not { } server || string.IsNullOrWhiteSpace(token))
        {
            throw new InvalidOperationException("RomM needs the server's address and a token.");
        }

        var game = await _library.GetGameAsync(key, cancellationToken).ConfigureAwait(false)
            ?? throw new InvalidOperationException("The game isn't in the library any more.");
        using var http = _clients(settings.Certificate, static _ => { });
        var client = Client(server, token, http);
        var linked = await _library.GetRommLinkAsync(key, server, cancellationToken).ConfigureAwait(false);
        var outcome = await SaveToAsync(client, server, game, linked, cancellationToken).ConfigureAwait(false);
        if (outcome is null && linked is not null && game.RommId is null)
        {
            _log.Write(LogLevel.Info, $"RomM: ROM {linked} that {game.Title} was saved to is gone; saving it afresh.");
            await _library.SetRommLinkAsync(key, server, null, CancellationToken.None).ConfigureAwait(false);
            outcome = await SaveToAsync(client, server, game, null, cancellationToken).ConfigureAwait(false);
        }

        return outcome ?? throw new ProviderException(RommClient.Provider, ProviderFailure.Rejected,
            "RomM doesn't have this game any more: sync with it (Settings > Library > RomM), then try again");
    }

    /// <summary>
    /// R3: the ROM a PC game's saves go on (<see cref="RommSaveSync.AddEntry"/>). The one it's linked to, else one a
    /// "Save to RomM" or another computer added (<see cref="RommSaving.Target"/>, from the catalogue: no network), else,
    /// when <paramref name="add"/>, the game added to its system's platform with no file and its name alone ("Save to
    /// RomM" sends the rest); remembered. Without a ROM, the platform it would be added to, or why it can't be (no
    /// server, no token, no catalogue yet, no platform for its system). Throws <see cref="ProviderException"/> when
    /// the server refuses or fails.
    /// </summary>
    public async Task<RommSaveTarget> EntryForSavesAsync(GameDetails game, bool add, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        var token = _token();
        if (_library.Config.Settings.Romm.Url is not { } server || string.IsNullOrWhiteSpace(token))
        {
            return new RommSaveTarget(null, null, null, "This computer isn't connected to your RomM server (Settings > Library > RomM server)");
        }

        var linked = await _library.GetRommLinkAsync(game.Key, server, cancellationToken).ConfigureAwait(false);
        if ((game.RommId is { } own ? (int)own : linked) is { } known)
        {
            return new RommSaveTarget(known, null, null, null);
        }

        // Only the ROMs of the game's system's platforms are read: before a launch, this is within its pull's 2 s.
        var target = await WithCatalogueAsync(snapshot => Task.FromResult(snapshot is null
            ? new RommSaveTarget(null, null, null, "The launcher hasn't synced with your RomM server yet (Settings > Library > RomM > Sync now)")
            : RommSaving.Target(game, null, snapshot, _library.Config)), cancellationToken, platforms => SystemPlatforms(platforms, game.Key.SystemId)).ConfigureAwait(false);
        var romId = target.RomId;
        if (romId is null && (!add || target.Platform is null))
        {
            if (add)
            {
                _log.Write(LogLevel.Info, $"RomM: {game.Title}'s saves stay here: {target.Problem}.");
            }

            return target;
        }

        if (romId is null)
        {
            using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
            (romId, var added) = await AddAsync(Client(server, token, http), game, target, cancellationToken).ConfigureAwait(false);
            _log.Write(LogLevel.Info, $"RomM: {game.Title} is ROM {romId} for its saves{(added ? ", which it added" : string.Empty)}.");
        }

        if (game.RommId is null)
        {
            await _library.SetRommLinkAsync(game.Key, server, romId, CancellationToken.None).ConfigureAwait(false);
        }

        return target with { RomId = romId };
    }

    /// <summary>The ids of the platforms whose games are the system's (<see cref="RommPlatformMap"/>).</summary>
    private IEnumerable<int> SystemPlatforms(IReadOnlyList<RommPlatform> platforms, string systemId)
    {
        var mapping = RommPlatformMap.Map(platforms, _library.Config);
        return platforms.Where(p => mapping.Systems.TryGetValue(p.Id, out var system) && system.Id == systemId).Select(p => p.Id);
    }

    /// <summary>One save onto the ROM the game is, or a new one; null when that ROM is gone from the server.</summary>
    private async Task<RommSaveOutcome?> SaveToAsync(RommClient client, Uri server, GameDetails game, int? linked, CancellationToken cancellationToken)
    {
        var media = RommSaving.Media(await _library.GetGameMediaInfoAsync(game.GameId, cancellationToken).ConfigureAwait(false));
        var target = await TargetAsync(game, linked, cancellationToken).ConfigureAwait(false);
        var (romId, added) = target.RomId is { } id ? (id, false) : await AddAsync(client, game, target, cancellationToken).ConfigureAwait(false);
        if (game.RommId is null)
        {
            // Kept before the writes, so a ROM this save added is found again even if they fail.
            await _library.SetRommLinkAsync(game.Key, server, romId, CancellationToken.None).ConfigureAwait(false);
        }

        if (await client.GetRomEditAsync(romId, cancellationToken).ConfigureAwait(false) is not { } rom)
        {
            return null;
        }

        // The fields and the cover go in one request; the manual has a request of its own.
        var (fields, saved, left) = RommSaving.Metadata(game, rom.ManualMetadata);
        var cover = media.Cover is null ? null : _library.MediaPath(media.Cover);
        if (!await client.UpdateRomAsync(romId, fields, cover, cancellationToken).ConfigureAwait(false))
        {
            return null;
        }

        var sent = new List<string>();
        if (media.Cover is not null)
        {
            sent.Add(Media.MediaKinds.Cover);
        }

        if (media.Manual is not null)
        {
            if (!await client.UploadManualAsync(romId, _library.MediaPath(media.Manual), cancellationToken).ConfigureAwait(false))
            {
                return null;
            }

            sent.Add(Media.MediaKinds.Manual);
        }

        _log.Write(LogLevel.Info, $"RomM: saved {game.Title}'s {string.Join(", ", saved.Concat(sent))} to ROM {romId}{(added ? ", which it added" : string.Empty)}.");
        return new RommSaveOutcome(romId, added, saved, sent, left, media.Left);
    }

    /// <summary>
    /// Adds the game to its system's platform with no file; its id, and whether it's new. A platform that already has a
    /// game of that name (one a save from elsewhere added, or a retry of one that went through) gives that one, once a
    /// sync has brought it into the catalogue.
    /// </summary>
    private async Task<(int Id, bool Added)> AddAsync(RommClient client, GameDetails game, RommSaveTarget target, CancellationToken cancellationToken)
    {
        if (target.Platform is not { } platform)
        {
            throw new InvalidOperationException(target.Problem ?? "RomM has nowhere to put it.");
        }

        if (await client.CreatePhysicalRomAsync(platform.Id, game.Title, cancellationToken).ConfigureAwait(false) is { } id)
        {
            return (id, true);
        }

        await SyncAsync(null, cancellationToken).ConfigureAwait(false);
        return (await TargetAsync(game, null, cancellationToken).ConfigureAwait(false)).RomId is { } found
            ? (found, false)
            : throw new ProviderException(RommClient.Provider, ProviderFailure.Rejected,
                $"RomM's {platform.Name ?? platform.Slug} platform already has a game called {game.Title}, but the launcher couldn't find it");
    }

    private Task<RommSaveTarget> TargetAsync(GameDetails game, int? linked, CancellationToken cancellationToken) =>
        WithCatalogueAsync(snapshot => Task.FromResult(snapshot is null && game.RommId is null && linked is null
            ? new RommSaveTarget(null, null, null, "The launcher hasn't synced with your RomM server yet (Settings > Library > RomM > Sync now)")
            : RommSaving.Target(game, linked, snapshot ?? RommSnapshot.Empty, _library.Config)), cancellationToken);
}

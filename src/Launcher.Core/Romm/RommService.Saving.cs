using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// Saving a game to RomM (2026-12-09, A5 RomM "Saving to RomM"): its title and metadata, or its cover and manual, onto
// the ROM it is, or onto a game with no file that the save adds to its system's platform.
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
    /// Saves the game's title and metadata, or its media, to RomM, adding it there first when the server doesn't
    /// have it, and remembers the ROM it went to. A ROM it was saved to before that RomM has since lost is forgotten,
    /// and the game saved as if it never was. Throws <see cref="ProviderException"/> when the server refuses or
    /// fails, and <see cref="InvalidOperationException"/> without an address, a token or anything to save.
    /// </summary>
    public async Task<RommSaveOutcome> SaveAsync(GameKey key, RommSaveKind kind, CancellationToken cancellationToken)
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
        var outcome = await SaveToAsync(client, server, game, linked, kind, cancellationToken).ConfigureAwait(false);
        if (outcome is null && linked is not null && game.RommId is null)
        {
            _log.Write(LogLevel.Info, $"RomM: ROM {linked} that {game.Title} was saved to is gone; saving it afresh.");
            await _library.SetRommLinkAsync(key, server, null, CancellationToken.None).ConfigureAwait(false);
            outcome = await SaveToAsync(client, server, game, null, kind, cancellationToken).ConfigureAwait(false);
        }

        return outcome ?? throw new ProviderException(RommClient.Provider, ProviderFailure.Rejected,
            "RomM doesn't have this game any more: sync with it (Settings > Library > RomM), then try again");
    }

    /// <summary>One save onto the ROM the game is, or a new one; null when that ROM is gone from the server.</summary>
    private async Task<RommSaveOutcome?> SaveToAsync(
        RommClient client, Uri server, GameDetails game, int? linked, RommSaveKind kind, CancellationToken cancellationToken)
    {
        // Worked out before anything is added, so a game with nothing RomM can store adds nothing.
        var media = kind == RommSaveKind.Media
            ? RommSaving.Media(await _library.GetGameMediaInfoAsync(game.GameId, cancellationToken).ConfigureAwait(false))
            : default;
        if (kind == RommSaveKind.Media && media.Cover is null && media.Manual is null)
        {
            throw new InvalidOperationException("It has no cover or manual, the only media RomM can store.");
        }

        var target = await TargetAsync(game, linked, cancellationToken).ConfigureAwait(false);
        var (romId, added) = target.RomId is { } id ? (id, false) : await AddAsync(client, game, target, cancellationToken).ConfigureAwait(false);
        if (game.RommId is null)
        {
            // Kept before the writes, so a ROM this save added is found again even if they fail.
            await _library.SetRommLinkAsync(game.Key, server, romId, CancellationToken.None).ConfigureAwait(false);
        }

        List<string>? saved;
        List<string> left;
        if (kind == RommSaveKind.Metadata)
        {
            (saved, left) = await SaveMetadataAsync(client, romId, game, cancellationToken).ConfigureAwait(false);
        }
        else
        {
            saved = await SaveMediaAsync(client, romId, media.Cover, media.Manual, cancellationToken).ConfigureAwait(false);
            left = media.Left;
        }

        if (saved is null)
        {
            return null;
        }

        _log.Write(LogLevel.Info, $"RomM: saved {game.Title}'s {string.Join(", ", saved)} to ROM {romId}{(added ? ", which it added" : string.Empty)}.");
        return new RommSaveOutcome(romId, added, saved, left);
    }

    private async Task<(List<string>? Saved, List<string> Left)> SaveMetadataAsync(RommClient client, int romId, GameDetails game, CancellationToken cancellationToken)
    {
        if (await client.GetRomEditAsync(romId, cancellationToken).ConfigureAwait(false) is not { } rom)
        {
            return (null, []);
        }

        var (fields, saved, left) = RommSaving.Metadata(game, rom.ManualMetadata);
        return await client.UpdateRomAsync(romId, fields, null, cancellationToken).ConfigureAwait(false) ? (saved, left) : (null, []);
    }

    private async Task<List<string>?> SaveMediaAsync(RommClient client, int romId, string? cover, string? manual, CancellationToken cancellationToken)
    {
        var saved = new List<string>();
        if (cover is not null)
        {
            if (!await client.UpdateRomAsync(romId, [], _library.MediaPath(cover), cancellationToken).ConfigureAwait(false))
            {
                return null;
            }

            saved.Add(Media.MediaKinds.Cover);
        }

        if (manual is not null)
        {
            if (!await client.UploadManualAsync(romId, _library.MediaPath(manual), cancellationToken).ConfigureAwait(false))
            {
                return null;
            }

            saved.Add(Media.MediaKinds.Manual);
        }

        return saved;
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

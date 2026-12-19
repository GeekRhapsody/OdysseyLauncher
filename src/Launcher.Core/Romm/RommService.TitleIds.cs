using System.Collections.Concurrent;
using Launcher.Core.Diagnostics;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// A game's title id on RomM (A5 RomM, "Title ids"): read from the catalogue, and told to RomM, with the device's token
// (a profile's can't change ROMs), when RomM has none: RomM never decrypts a Switch dump, so most have none.
public sealed partial class RommService
{
    /// <summary>The ROMs told their title id this run: the catalogue says so only after its next sync.</summary>
    private readonly ConcurrentDictionary<int, string> _titleIdsSent = new();

    /// <summary>RomM refused a title id this run (the token can only read, most likely): it isn't asked again until the next start.</summary>
    private volatile bool _titleIdsRefused;

    /// <summary>RomM's title id of a ROM, from the catalogue, without the network (<see cref="RommSaveSync.RommTitleId"/>); null when it has none.</summary>
    public Task<string?> TitleIdAsync(int romId, CancellationToken cancellationToken) =>
        LockedAsync(
            () => Task.Run(
                () => _library.Config.Settings.Romm.Url is { } server && File.Exists(CataloguePath) && FindRom(server, romId)?.Rom.TitleId is { Length: > 0 } id ? id : null,
                cancellationToken),
            cancellationToken);

    /// <summary>
    /// Tells RomM a ROM's title id, only when RomM has none (never over its own), once a run (<see cref="RommSaveSync.SendTitleId"/>).
    /// A refusal is logged and ends the tries for the run; any other failure is logged, and the next sync tries again.
    /// Never throws but for cancellation.
    /// </summary>
    public async Task SendTitleIdAsync(int romId, string titleId, CancellationToken cancellationToken)
    {
        var token = _token();
        if (_titleIdsRefused || _titleIdsSent.ContainsKey(romId) || _library.Config.Settings.Romm.Url is not { } server || string.IsNullOrWhiteSpace(token)
            || await TitleIdAsync(romId, cancellationToken).ConfigureAwait(false) is not null)
        {
            return;
        }

        try
        {
            using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
            if (await Client(server, token, http).SetTitleIdAsync(romId, titleId, cancellationToken).ConfigureAwait(false))
            {
                _titleIdsSent[romId] = titleId;
                _log.Write(LogLevel.Info, $"RomM: ROM {romId} now has title id {titleId}.");
            }
        }
        catch (ProviderException e) when (e.Failure is ProviderFailure.Rejected or ProviderFailure.AuthFailed)
        {
            _titleIdsRefused = true;
            _log.Write(LogLevel.Warning, $"RomM: the title id of ROM {romId} wasn't saved ({e.Message}); no other is sent until the launcher starts again.");
        }
        catch (ProviderException e)
        {
            _log.Write(LogLevel.Info, $"RomM: the title id of ROM {romId} wasn't saved ({e.Message}); the next sync tries again.");
        }
    }
}

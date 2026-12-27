using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

// Dreamcast games on RetroArch's Flycast (R12; A5 RomM, "Saves sigil translates"): each has memory cards of its own, named
// after its disc's product number. The number is kept once known, as another system's title id is.
public sealed partial class RommSaveSync
{
    /// <summary>
    /// The game with its product number: the one kept; else its disc's, which is what Flycast goes by; else RomM's; else
    /// the one Flycast named its cards by in a session. One found is kept.
    /// </summary>
    private async Task<SigilGame> DreamcastGameAsync(GameDetails game, SigilGame known, int romId, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        if (kept is not null)
        {
            return known with { SaveId = kept.TitleId };
        }

        var found = await Task.Run(() => SigilSaves.ReadProductNumber(known), cancellationToken).ConfigureAwait(false) is { } read ? new GameTitleId(read, GameTitleId.FromFile)
            : SigilSaves.ProductNumber((await RommIdsAsync(romId, cancellationToken).ConfigureAwait(false)).TitleId) is { } romm ? new GameTitleId(romm, GameTitleId.FromRomm)
            : ProductNumberWritten(learned);
        if (found is not null)
        {
            await KeepTitleIdAsync(game, null, found).ConfigureAwait(false);
        }

        return known with { SaveId = found?.TitleId };
    }

    /// <summary>The product number of the one game whose memory cards were written in the game's sessions; null for none or several.</summary>
    private static GameTitleId? ProductNumberWritten(IReadOnlyCollection<string> learned) =>
        learned.Select(SigilSaves.ProductNumberOf).OfType<string>().Distinct(StringComparer.Ordinal).ToList() is [var written] ? new GameTitleId(written, GameTitleId.FromSession) : null;
}

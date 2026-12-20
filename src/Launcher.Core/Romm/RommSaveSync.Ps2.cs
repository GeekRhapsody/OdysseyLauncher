using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

// PS2 games on standalone PCSX2 (R6; A5 RomM, "Save sync", "Standalone PCSX2's savestates", and "Title ids"): a game's
// serial names its states. It's kept once known (userdata.db's game_title_ids, as a Switch game's title id), and RomM is
// told it when RomM has none.
public sealed partial class RommSaveSync
{
    /// <summary>
    /// A PS2 game's serial, and whether RomM has one: the one kept, unless RomM's differs (RomM reads it from the disc at
    /// its scan, so it wins); else the disc's <c>SYSTEM.CNF</c> (<see cref="TitleId.ReadPs2"/>), or the states it wrote
    /// in a session; one found is kept.
    /// </summary>
    private async Task<(string? Serial, bool RommHasIt)> Ps2SerialAsync(GameDetails game, int romId, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        var romm = RommTitleId is { } read ? await read(romId, cancellationToken).ConfigureAwait(false) : null;

        // Reading the disc is file I/O, a few hunks of it: done once, as the serial is kept.
        var fromGame = romm is null && kept is null ? await Task.Run(() => Ps2FromGame(game, learned), cancellationToken).ConfigureAwait(false) : null;
        var found = romm is not null ? new GameTitleId(romm, GameTitleId.FromRomm) : kept ?? fromGame;
        if (found is not null && found != kept)
        {
            await KeepTitleIdAsync(game, kept, found).ConfigureAwait(false);
        }

        return (found?.TitleId, romm is not null);
    }

    /// <summary>The game's serial from its disc, else the one serial of the states it wrote in its sessions.</summary>
    private static GameTitleId? Ps2FromGame(GameDetails game, IReadOnlyCollection<string> learned)
    {
        if (TitleId.ReadPs2(FolderGame.LaunchTarget(game.RomPath)) is { } read)
        {
            return new GameTitleId(read, GameTitleId.FromFile);
        }

        return SessionSerial(learned) is { } written ? new GameTitleId(written, GameTitleId.FromSession) : null;
    }

    /// <summary>
    /// A PS2 game whose serial wasn't known takes the one of the states it wrote in a session here, when they're of one
    /// serial, and keeps it; the target's serial, as it now is.
    /// </summary>
    private async Task<string?> Ps2SerialFromSessionAsync(Target target, IReadOnlyCollection<string> learned)
    {
        if (target is not { Kind: ProfileSaves.Pcsx2, Ps2Serial: null })
        {
            return target.Ps2Serial;
        }

        if (SessionSerial(learned) is not { } written)
        {
            return null;
        }

        await KeepTitleIdAsync(target.Game, null, new GameTitleId(written, GameTitleId.FromSession)).ConfigureAwait(false);
        return written;
    }

    /// <summary>The serial of the PCSX2 states the game wrote in its sessions, when they're all of one.</summary>
    private static string? SessionSerial(IReadOnlyCollection<string> learned)
    {
        var written = learned.Select(SyncedStates.Pcsx2SerialOfLearned).OfType<string>().Distinct(StringComparer.Ordinal).ToList();
        return written.Count == 1 ? written[0] : null;
    }
}

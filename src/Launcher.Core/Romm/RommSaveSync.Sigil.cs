using System.Collections.Concurrent;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

// The games whose saves RomM's sigil translates (R12; SigilSaves), and what a Mega-CD game wrote on the RAM cart every
// game shares: as Batocera, a save there that no game is known to own is the one's that ran when it was written.
public sealed partial class RommSaveSync
{
    /// <summary>The shared cart as each game being played found it, by profile and game.</summary>
    private readonly ConcurrentDictionary<(string Profile, GameKey Game), SigilLaunch> _carts = new();

    /// <summary>Why sigil can't be used on this computer, or null (tests say so).</summary>
    public Func<string?> SigilProblem { get; init; } = SigilSaves.Problem;

    /// <summary>The game as sigil knows it, with its core's options; null when its saves aren't translated.</summary>
    private async Task<SigilGame?> SigilGameAsync(GameDetails game, EmulatorConfig emulator, string folder, CancellationToken cancellationToken)
    {
        if (LibretroCore(emulator) is not { } core || SigilSaves.Game(game.Key.SystemId, core, game.RomPath) is not { } known)
        {
            return null;
        }

        // Loading the library, and finding RetroArch's program and reading its core options, is file I/O.
        return await Task.Run(() => known with
        {
            Problem = SigilProblem(),
            Options = known.SharesCart
                ? ProfileSaves.SegaCdCartOptions(
                    new SaveContext(folder, ProgramSearch.System.Resolve(emulator).Emulator.Executable, _library.DataDir, ApplicationData, HomeDir) { RomPath = game.RomPath, Core = emulator.Core })
                : known.Options,
        }, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>As a Mega-CD game starts: the shared cart as it is, for <see cref="ClaimCartAsync"/>.</summary>
    private async Task RememberCartAsync(GameDetails game, Profile player)
    {
        _carts.TryRemove((player.Id, game.Key), out _);
        await OnCartAsync(game, player, (folder, save) =>
        {
            if (SigilSaves.AtLaunch(folder, save) is { } launch)
            {
                _carts[(player.Id, game.Key)] = launch;
            }
        }).ConfigureAwait(false);
    }

    /// <summary>After a Mega-CD game, before its saves are sent: what it wrote on the shared cart that no game owned is its own.</summary>
    private async Task ClaimCartAsync(GameDetails game, Profile player)
    {
        if (!_carts.TryRemove((player.Id, game.Key), out var launch))
        {
            return;
        }

        await OnCartAsync(game, player, (folder, save) =>
        {
            if (SigilSaves.Claim(folder, save, launch) is { Count: > 0 } names)
            {
                _log.Write(LogLevel.Info, $"Saves: {string.Join(", ", names)} on the RAM cart, written while {game.Title} ran, syncs as its save from now on ({player.Id}).");
            }
        }).ConfigureAwait(false);
    }

    /// <summary>Something done with the save of a game that uses a shared cart; a failure is logged, as the game and its other saves go on without it.</summary>
    private async Task OnCartAsync(GameDetails game, Profile player, Action<string, SyncedSave> act)
    {
        // The system and core are known without reading anything, so any other game goes on at once.
        if (SigilSaves.Game(game.Key.SystemId, LibretroCore(LaunchPlanner.Resolve(_library.Config, game).Emulator), game.RomPath) is not { SharesCart: true })
        {
            return;
        }

        try
        {
            if (await PlaceAsync(game, player, CancellationToken.None).ConfigureAwait(false) is { } place && place.Saves.FirstOrDefault(s => s.Sigil is not null) is { } save)
            {
                await Task.Run(() => act(place.Folder, save)).ConfigureAwait(false);
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or Microsoft.Data.Sqlite.SqliteException)
        {
            _log.Write(LogLevel.Warning, $"Saves: the RAM cart couldn't be looked at for {game.Title} ({e.Message}).");
        }
    }
}

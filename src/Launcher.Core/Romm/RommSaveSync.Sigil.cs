using System.Collections.Concurrent;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

// The games whose saves RomM's sigil translates (R12; SigilSaves), and what a game wrote in a file its core shares between
// games (the Mega-CD's RAM cart, Yaba Sanshiro's backup RAM): as Batocera, a save there that no game is known to own is
// the one's that ran when it was written.
public sealed partial class RommSaveSync
{
    /// <summary>The shared file as each game being played found it, by profile and game.</summary>
    private readonly ConcurrentDictionary<(string Profile, GameKey Game), SigilLaunch> _shared = new();

    /// <summary>Why sigil can't be used on this computer, or null (tests say so).</summary>
    public Func<string?> SigilProblem { get; init; } = SigilSaves.Problem;

    /// <summary>The game as sigil knows it, with its core's options; null when its saves aren't translated.</summary>
    private async Task<SigilGame?> SigilGameAsync(
        GameDetails game, EmulatorConfig emulator, int romId, string folder, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        if (LibretroCore(emulator) is not { } core || SigilSaves.Game(game.Key.SystemId, core, game.RomPath) is not { } known)
        {
            return null;
        }

        // Loading the library, and finding RetroArch's program and reading its core options, is file I/O.
        var usable = await Task.Run(() => known with
        {
            Problem = SigilProblem(),
            Options = known.HasOptions
                ? ProfileSaves.SigilOptions(
                    new SaveContext(folder, ProgramSearch.System.Resolve(emulator).Emulator.Executable, _library.DataDir, ApplicationData, HomeDir) { RomPath = game.RomPath, Core = emulator.Core })
                : known.Options,
        }, cancellationToken).ConfigureAwait(false);
        return usable.Platform == SigilSaves.Dreamcast ? await DreamcastGameAsync(game, usable, romId, learned, cancellationToken).ConfigureAwait(false) : usable;
    }

    /// <summary>
    /// Before a save is compared with the server's: the save of a game whose core was changed carried into this one's
    /// files (<see cref="SigilSaves.CarryOver"/>). After a game, the core it ran on has it.
    /// </summary>
    private void CarryOver(Target target, Mode mode, SyncedSave save)
    {
        if (mode == Mode.AfterGame)
        {
            SigilSaves.Remember(target.Folder, save);
        }
        else if (SigilSaves.CarryOver(target.Folder, save))
        {
            _log.Write(LogLevel.Info, $"Saves: {target.Game.Title}'s save carried into its new core's files ({target.Profile.Id}).");
        }
    }

    /// <summary>
    /// As a game starts, when no sync could do it (the server is off): its save carried into its core's files. One that
    /// can't be stays where it is, and the game goes on with what this core has, as with a save from RomM it can't use.
    /// </summary>
    private Task CarryOverAsync(GameDetails game, Profile player) => OnSaveAsync(game, player, static _ => true, (folder, save) =>
    {
        try
        {
            SigilSaves.CarryOver(folder, save);
        }
        finally
        {
            SigilSaves.Remember(folder, save);
        }
    });

    /// <summary>As a game that uses a shared file starts: the file as it is, for <see cref="ClaimSharedAsync"/>.</summary>
    private async Task RememberSharedAsync(GameDetails game, Profile player)
    {
        _shared.TryRemove((player.Id, game.Key), out _);
        await OnSaveAsync(game, player, static g => g.SharesFile, (folder, save) =>
        {
            if (SigilSaves.AtLaunch(folder, save) is { } launch)
            {
                _shared[(player.Id, game.Key)] = launch;
            }
        }).ConfigureAwait(false);
    }

    /// <summary>After such a game, before its saves are sent: what it wrote in the shared file that no game owned is its own.</summary>
    private async Task ClaimSharedAsync(GameDetails game, Profile player)
    {
        if (!_shared.TryRemove((player.Id, game.Key), out var launch))
        {
            return;
        }

        await OnSaveAsync(game, player, static g => g.SharesFile, (folder, save) =>
        {
            if (SigilSaves.Claim(folder, save, launch) is { Count: > 0 } names)
            {
                _log.Write(LogLevel.Info, $"Saves: {string.Join(", ", names)} in the file its core shares between games, written while {game.Title} ran, syncs as its save from now on ({player.Id}).");
            }
        }).ConfigureAwait(false);
    }

    /// <summary>Something done with the save of a game sigil translates, of those that <paramref name="uses"/> it; a failure is logged, as the game and its other saves go on without it.</summary>
    private async Task OnSaveAsync(GameDetails game, Profile player, Func<SigilGame, bool> uses, Action<string, SyncedSave> act)
    {
        // The system and core are known without reading anything, so any other game goes on at once.
        if (SigilSaves.Game(game.Key.SystemId, LibretroCore(LaunchPlanner.Resolve(_library.Config, game).Emulator), game.RomPath) is not { } known || !uses(known))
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
            _log.Write(LogLevel.Warning, $"Saves: {game.Title}'s save couldn't be looked at in its core's files ({e.Message}).");
        }
    }
}

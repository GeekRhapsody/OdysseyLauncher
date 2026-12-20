using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

// GameCube and Wii games on Dolphin, standalone or RetroArch's core (R7; A5 RomM, "Save sync", dolphin, and "Title
// ids"): a game's save target (its code, a Wii game's title) finds its saves. It's kept once known, RomM's winning, and
// RomM is told the disc's when it has none, or has the CISO it reads from a .ciso.
public sealed partial class RommSaveSync
{
    /// <summary>The Wii's built-in system: a game of it whose save target is a code alone is a Wii game's, any other a GameCube's.</summary>
    private const string WiiSystem = "wii";

    /// <summary>RetroArch's Dolphin core, whose saves are Dolphin's (<see cref="SavesKind"/>).</summary>
    private const string DolphinCore = "dolphin";

    /// <summary>
    /// RomM's own save target of a ROM, from the catalogue, without the network (<see cref="RommService.SaveTargetAsync"/>,
    /// R7); null when it has none. Without it, a Wii game's category comes from its disc or its folder here.
    /// </summary>
    public Func<int, CancellationToken, Task<string?>>? RommSaveTarget { get; set; }

    /// <summary>
    /// A GameCube or Wii game's save target, and whether RomM has one: RomM's (its <c>save_target</c>, else its
    /// <c>title_id</c>; never the CISO it reads from a <c>.ciso</c>), which wins; else the one kept; else the disc's
    /// (<see cref="TitleId.ReadDolphin"/>). One found is kept.
    /// </summary>
    private async Task<(DolphinGame? Game, bool RommHasIt)> DolphinGameAsync(GameDetails game, EmulatorConfig? emulator, int romId, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        var rommTitle = RommTitleId is { } title ? await title(romId, cancellationToken).ConfigureAwait(false) : null;
        var rommTarget = RommSaveTarget is { } target ? await target(romId, cancellationToken).ConfigureAwait(false) : null;
        var romm = TitleId.DolphinTarget(rommTitle, rommTarget);

        // Reading the disc is file I/O, a few blocks of it: done once, as the target is kept.
        var fromGame = romm is null && kept is null
            ? await Task.Run(() => TitleId.ReadDolphin(FolderGame.LaunchTarget(game.RomPath)), cancellationToken).ConfigureAwait(false)
            : null;
        var found = romm is not null ? new GameTitleId(romm, GameTitleId.FromRomm)
            : kept ?? (fromGame is null ? null : new GameTitleId(fromGame, GameTitleId.FromFile));
        if (found is not null && found != kept)
        {
            await KeepTitleIdAsync(game, kept, found).ConfigureAwait(false);
        }

        var wii = found is not null && (TitleId.DolphinCategory(found.TitleId) is not null || game.Key.SystemId == WiiSystem);
        return (found is null ? null : new DolphinGame(found.TitleId, wii, LibretroCore(emulator) is not null), romm is not null);
    }

    /// <summary>
    /// What RomM is told of a GameCube or Wii game it has no save target for: its code in hex as its title id, as RomM
    /// keeps a disc's, and its save target with its layout (a Wii game's only when its category is known).
    /// </summary>
    private static RommIdentity? DolphinIdentity(DolphinGame game)
    {
        if (game.Code is not { } code)
        {
            return null;
        }

        var titleId = TitleId.DolphinCodeHex(code).ToUpperInvariant();
        return !game.Wii ? new RommIdentity(titleId, code, "file-prefix")
            : TitleId.DolphinCategory(game.Target) is not null ? new RommIdentity(titleId, game.Target, "folder-split")
            : new RommIdentity(titleId);
    }
}

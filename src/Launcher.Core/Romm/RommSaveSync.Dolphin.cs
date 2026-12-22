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
    /// RetroArch's cores that keep a game's saves in a folder tree of their own, never an <c>.srm</c>, which doesn't sync:
    /// the 3DS's Citra cores (R7; R8 syncs the Azahar core's, the owner's choice). Their states sync (R4).
    /// </summary>
    private static readonly string[] FolderSaveCores = ["citra", "citra2018"];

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
    /// Why a game's saves don't sync though they're its emulator's kind (R7): a note when its savestates still sync (a
    /// Citra core's saves; a GameCube game's on Dolphin's core with a raw card), or why nothing syncs (standalone Dolphin
    /// with a raw card, whose states aren't the profile's; R8, Azahar's core keeping its saves in Azahar's own folder; R11, Vita3K in portable
    /// mode).
    /// Both null when its saves sync. Reads Dolphin's config, or RetroArch's core options.
    /// </summary>
    private async Task<(string? Note, string? Why)> SavesNoteAsync(
        EmulatorConfig emulator, string kind, string folder, string romPath, DolphinGame? game, CancellationToken cancellationToken)
    {
        if (LibretroCore(emulator) is { } core && FolderSaveCores.Contains(core, StringComparer.OrdinalIgnoreCase))
        {
            return ($"{emulator.Name} keeps its saves in a folder of its own, which doesn't sync yet.", null);
        }

        if (kind == ProfileSaves.Azahar)
        {
            return (null, await N3dsWhyAsync(emulator, folder, romPath, cancellationToken).ConfigureAwait(false));
        }

        if (kind == ProfileSaves.Vita3K)
        {
            return (null, await VitaWhyAsync(emulator, folder, cancellationToken).ConfigureAwait(false));
        }

        if (kind != ProfileSaves.Dolphin || game is not { Wii: false })
        {
            return (null, null);
        }

        // Finding Dolphin's program and reading its config is file I/O.
        var raw = await Task.Run(
            () => ProfileSaves.DolphinRawCard(
                new SaveContext(folder, game.Core ? string.Empty : ProgramSearch.System.Resolve(emulator).Emulator.Executable, _library.DataDir, ApplicationData, HomeDir),
                game.Core),
            cancellationToken).ConfigureAwait(false);
        return !raw ? (null, null)
            : game.Core ? ("Its memory card A is a single file every game shares (SlotA in the core's Dolphin.ini), so its GameCube saves don't sync.", null)
            : (null, "Dolphin's memory card A is a single file every game shares, so GameCube saves don't sync: set Slot A to GCI Folder in Dolphin's GameCube settings.");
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

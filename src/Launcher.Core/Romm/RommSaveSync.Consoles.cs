using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

// PS3 games on RPCS3 and Xbox 360 games on Xenia (R12; A5 RomM, "Saves sigil translates" and "Title ids"): save folders by the game's
// title id and the emulator's own user. The id is kept once known, RomM's winning, and RomM is told it when it has none.
public sealed partial class RommSaveSync
{
    /// <summary>
    /// The game as sigil knows it: its id RomM's, which wins; else the one kept; else its file's; else that of the one
    /// game whose save folders it wrote in a session. One found is kept. Its user is null when Xenia has none here yet.
    /// </summary>
    private async Task<(SigilGame Game, bool RommHasIt)> ConsoleGameAsync(
        GameDetails game, EmulatorConfig emulator, string kind, int romId, string folder, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        var (title, target) = await RommIdsAsync(romId, cancellationToken).ConfigureAwait(false);

        // Finding the program and reading its settings and users, and the game's file, is file I/O.
        var (console, romm, fromGame) = await Task.Run(() =>
        {
            var context = ContextOf(emulator, folder);
            var rom = FolderGame.LaunchTarget(game.RomPath);
            var known = (kind == ProfileSaves.Rpcs3 ? SigilSaves.Ps3Game(rom, null, ProfileSaves.Rpcs3User(context))
                : SigilSaves.Xbox360Game(rom, null, ProfileSaves.XeniaUser(context), ProfileSaves.IsXeniaEdge(context))) with { Problem = SigilProblem() };
            var given = SigilSaves.ConsoleId(known.Platform, target) ?? SigilSaves.ConsoleId(known.Platform, title);
            return (known, given, given is not null || kept is not null ? null
                : SigilSaves.ReadConsoleId(known) is { } read ? new GameTitleId(read, GameTitleId.FromFile) : ConsoleIdWritten(learned));
        }, cancellationToken).ConfigureAwait(false);
        var found = await SettleIdAsync(game, kept, romm, fromGame).ConfigureAwait(false);
        return (console with { SaveId = found?.TitleId }, title is not null);
    }

    /// <summary>The id of the one game whose save folders were written in the game's sessions; null for none or several.</summary>
    private static GameTitleId? ConsoleIdWritten(IReadOnlyCollection<string> learned) =>
        learned.Select(SigilSaves.ConsoleIdOf).OfType<string>().Distinct(StringComparer.Ordinal).ToList() is [var written] ? new GameTitleId(written, GameTitleId.FromSession) : null;

    /// <summary>A game whose id wasn't known takes that of the save folders, or of a Dreamcast game's memory cards, it wrote in its first session here, and keeps it.</summary>
    private async Task<SigilGame?> ConsoleFromSessionAsync(Target target, IReadOnlyCollection<string> learned)
    {
        if (target.Sigil is not { NeedsId: true, SaveId: null } game || (game.HasFolders ? ConsoleIdWritten(learned) : ProductNumberWritten(learned)) is not { } written)
        {
            return target.Sigil;
        }

        await KeepTitleIdAsync(target.Game, null, written).ConfigureAwait(false);
        return game with { SaveId = written.TitleId };
    }

    /// <summary>
    /// A game whose id wasn't known takes the one its save on the server is named after (<c>BLUS31426.zip</c>: the
    /// server's saves are the game's ROM's), keeps it, and has its save found again.
    /// </summary>
    private async Task<Target> ConsoleFromServerAsync(Target target, IReadOnlyDictionary<string, ServerSave> server)
    {
        if (target.Sigil is not { HasFolders: true, SaveId: null } game || !server.TryGetValue(SyncedSaves.Autosave, out var save)
            || SigilSaves.ConsoleId(game.Platform, Path.GetFileNameWithoutExtension(SyncedSaves.WithoutTimeTag(save.FileName))) is not { } named)
        {
            return target;
        }

        await KeepTitleIdAsync(target.Game, null, new GameTitleId(named, GameTitleId.FromServerSave)).ConfigureAwait(false);
        var found = game with { SaveId = named };
        return target with { Sigil = found, Saves = SyncedSaves.Of(target.Kind, target.Folder, target.Game.RomPath, target.Learned, sigilGame: found) };
    }

    /// <summary>What RomM is told of a PS3 or Xbox 360 game it has no title id for, as sigil writes them: its title id, and its save folders' name.</summary>
    private static RommIdentity? ConsoleIdentity(SigilGame game) =>
        game is { HasFolders: true, SaveId: { } id } ? new RommIdentity(id, id, game.Platform == SigilSaves.Ps3 ? "folder-prefix" : "folder-exact") : null;
}

using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

// Wii U games on Cemu and Vita games on Vita3K (R11; A5 RomM, "Save sync", cemu and vita3k, and "A Wii U or Vita game's
// id"): each a folder in the profile's storage, by the game's id and the emulator's own account or user. The id is kept
// once known, RomM's winning, and RomM is told it when it has none.
public sealed partial class RommSaveSync
{
    /// <summary>
    /// A Wii U game's save target and Cemu's account: RomM's target, which wins; else the one kept; else its file's (its
    /// name's tag, or a <c>.wua</c>'s list); else the one title folder it wrote in a session (a <c>.wux</c>'s, which is
    /// encrypted). One found is kept.
    /// </summary>
    private async Task<(WiiUGame Game, bool RommHasIt)> WiiUGameAsync(
        GameDetails game, EmulatorConfig emulator, int romId, string folder, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        var (title, target) = await RommIdsAsync(romId, cancellationToken).ConfigureAwait(false);
        var romm = TitleId.WiiUTarget(title, target);

        // Finding Cemu's program and reading its settings and accounts, and the game's file, is file I/O.
        var (fromGame, account) = await Task.Run(
            () => (romm is null && kept is null ? WiiUFromGame(game, learned) : null, ProfileSaves.CemuAccount(ContextOf(emulator, folder))), cancellationToken)
            .ConfigureAwait(false);
        var found = await SettleIdAsync(game, kept, romm, fromGame).ConfigureAwait(false);
        return (new WiiUGame(found?.TitleId, account), title is not null);
    }

    private static GameTitleId? WiiUFromGame(GameDetails game, IReadOnlyCollection<string> learned) =>
        TitleId.ReadWiiU(FolderGame.LaunchTarget(game.RomPath)) is { } read ? new GameTitleId(read, GameTitleId.FromFile) : WiiUWritten(learned);

    /// <summary>The save target of the one title folder the game wrote in its sessions; null for none or several.</summary>
    private static GameTitleId? WiiUWritten(IReadOnlyCollection<string> learned) =>
        learned.Select(SyncedSaves.CemuTarget).OfType<string>().Distinct(StringComparer.Ordinal).ToList() is [var written] ? new GameTitleId(written, GameTitleId.FromSession) : null;

    /// <summary>A Wii U game whose save target wasn't known takes the one title folder it wrote in its first session here, and keeps it.</summary>
    private async Task<WiiUGame?> WiiUFromSessionAsync(Target target, IReadOnlyCollection<string> learned)
    {
        if (target.WiiU is not { Target: null } game || WiiUWritten(learned) is not { } written)
        {
            return target.WiiU;
        }

        await KeepTitleIdAsync(target.Game, null, written).ConfigureAwait(false);
        return game with { Target = written.TitleId };
    }

    /// <summary>
    /// A Wii U game whose save target wasn't known takes the one its save on the server is named after
    /// (<c>00050000101F2800.zip</c>: the server's saves are the game's ROM's), keeps it, and has its save found again.
    /// </summary>
    private async Task<Target> WiiUFromServerAsync(Target target, IReadOnlyDictionary<string, ServerSave> server)
    {
        if (target.WiiU is not { Target: null } game || !server.TryGetValue(SyncedSaves.Autosave, out var save)
            || TitleId.WiiUTarget(Path.GetFileNameWithoutExtension(SyncedSaves.WithoutTimeTag(save.FileName)), null) is not { } named)
        {
            return target;
        }

        await KeepTitleIdAsync(target.Game, null, new GameTitleId(named, GameTitleId.FromServerSave)).ConfigureAwait(false);
        var found = game with { Target = named };
        return target with { WiiU = found, Saves = SyncedSaves.Of(target.Kind, target.Folder, target.Game.RomPath, target.Learned, wiiUGame: found) };
    }

    /// <summary>What RomM is told of a Wii U game it has no title id for, as sigil writes them: the title id's last 8 digits, and its save target.</summary>
    private static RommIdentity? WiiUIdentity(WiiUGame game) =>
        game.Target is { } target ? new RommIdentity(target[9..].ToUpperInvariant(), target, "folder-split") : null;

    /// <summary>
    /// A Vita game's save folder's name and Vita3K's user: RomM's save target, which wins; else the name kept; else what
    /// the game's <c>param.sfo</c> says (<see cref="TitleId.ReadVitaSave"/>). One found is kept.
    /// </summary>
    private async Task<(VitaGame Game, bool RommHasIt)> VitaGameAsync(GameDetails game, EmulatorConfig emulator, int romId, string folder, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        var (title, target) = await RommIdsAsync(romId, cancellationToken).ConfigureAwait(false);
        var romm = target is not null && TitleId.IsVitaSaveId(target) ? target : null;

        // Finding Vita3K's program and reading its config and users, and the game's param.sfo, is file I/O.
        var (fromGame, user) = await Task.Run(() =>
        {
            var context = ContextOf(emulator, folder);
            var read = romm is null && kept is null
                ? TitleId.ReadVitaSave(FolderGame.LaunchTarget(game.RomPath), ProfileSaves.StorageAtLaunch(ProfileSaves.Vita3K, context))
                : null;
            return (read is null ? null : new GameTitleId(read, GameTitleId.FromFile), ProfileSaves.Vita3KUser(context));
        }, cancellationToken).ConfigureAwait(false);
        var found = await SettleIdAsync(game, kept, romm, fromGame).ConfigureAwait(false);
        return (new VitaGame(found?.TitleId, user), title is not null && target is not null);
    }

    /// <summary>
    /// What RomM is told of a Vita game: its title id, and its save folder's name, another title's for some games, once
    /// that's known (a game only on the server has its file's name alone to go by).
    /// </summary>
    private static async Task<RommIdentity?> VitaIdentityAsync(GameDetails game, VitaGame vita, CancellationToken cancellationToken) =>
        await Task.Run(() => TitleId.Read(FolderGame.LaunchTarget(game.RomPath)), cancellationToken).ConfigureAwait(false) is not { } title ? null
            : vita.SaveId is { } save ? new RommIdentity(title, save, "folder-exact")
            : new RommIdentity(title);

    /// <summary>Why a Vita game's saves don't sync, or null: Vita3K in portable mode keeps one memory card for every profile.</summary>
    private async Task<string?> VitaWhyAsync(EmulatorConfig emulator, string folder, CancellationToken cancellationToken) =>
        await Task.Run(() => ProfileSaves.Storages(ProfileSaves.Vita3K, ContextOf(emulator, folder)).Count == 0, cancellationToken).ConfigureAwait(false)
            ? $"{emulator.Name} is in portable mode, so every profile shares its saves, and they don't sync."
            : null;

    /// <summary>RomM's title id and save target of a ROM, from the catalogue.</summary>
    private async Task<(string? TitleId, string? SaveTarget)> RommIdsAsync(int romId, CancellationToken cancellationToken) =>
        (RommTitleId is { } title ? await title(romId, cancellationToken).ConfigureAwait(false) : null,
            RommSaveTarget is { } target ? await target(romId, cancellationToken).ConfigureAwait(false) : null);

    /// <summary>The game's id: RomM's, else the one kept, else its own; kept when it's new or RomM's differs.</summary>
    private async Task<GameTitleId?> SettleIdAsync(GameDetails game, GameTitleId? kept, string? romm, GameTitleId? fromGame)
    {
        var found = romm is null ? kept ?? fromGame : kept?.TitleId == romm ? kept : new GameTitleId(romm, GameTitleId.FromRomm);
        if (found is not null && found != kept)
        {
            await KeepTitleIdAsync(game, kept, found).ConfigureAwait(false);
        }

        return found;
    }

    /// <summary>What finding an emulator's own config and storage needs. Looks for its program: file I/O.</summary>
    private SaveContext ContextOf(EmulatorConfig emulator, string folder) =>
        new(folder, ProgramSearch.System.Resolve(emulator).Emulator.Executable, _library.DataDir, ApplicationData, HomeDir) { LocalApplicationData = LocalApplicationData };
}

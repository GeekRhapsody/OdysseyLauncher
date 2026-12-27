using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

// RomM is told a game's id whenever it lacks it and the launcher handles the game (R11, the owner's rule, 2026-12-22; A5
// RomM, "Title ids"): with its saves when they sync (SendTitleIdAsync), else here, once it's been played. Never in bulk.
public sealed partial class RommSaveSync
{
    /// <summary>The built-in systems whose games have an id the launcher finds, each by the saves kind whose rules find it, whatever emulator runs the game.</summary>
    private static readonly Dictionary<string, string> IdKinds = new(StringComparer.Ordinal)
    {
        ["switch"] = ProfileSaves.Eden, ["switch2"] = ProfileSaves.Eden, ["ps2"] = ProfileSaves.Pcsx2, ["gc"] = ProfileSaves.Dolphin, [WiiSystem] = ProfileSaves.Dolphin,
        ["n3ds"] = ProfileSaves.Azahar, ["wiiu"] = ProfileSaves.Cemu, ["psvita"] = ProfileSaves.Vita3K, ["psp"] = ProfileSaves.Ppsspp, ["ps3"] = ProfileSaves.Rpcs3, ["xbox360"] = ProfileSaves.Xenia,
    };

    /// <summary>
    /// After a game whose saves don't sync (sync off, a profile not linked, an emulator's not synced): RomM is told its id
    /// if it lacks it and it can be found. A failure is logged. Throws only for cancellation. File and network I/O.
    /// </summary>
    /// <param name="startedAt">When the game started: what it wrote since may name it (a <c>.wux</c>'s title folder).</param>
    public async Task TellIdAsync(GameDetails game, Profile player, DateTimeOffset startedAt, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(player);
        if (SendTitleId is not { } send || !IdKinds.TryGetValue(game.Key.SystemId, out var kind) || _library.Config.Settings.Romm.Url is not { } server || !ServerReachable())
        {
            return;
        }

        try
        {
            var romId = game.RommId is { } id ? (int)id : await _library.GetRommLinkAsync(game.Key, server, cancellationToken).ConfigureAwait(false);
            if (romId is { } rom && await RommIdsAsync(rom, cancellationToken).ConfigureAwait(false) is { TitleId: null or TitleId.RommCisoBug }
                && await IdentityOfAsync(game, player, kind, rom, startedAt, cancellationToken).ConfigureAwait(false) is { } identity)
            {
                await send(rom, identity, cancellationToken).ConfigureAwait(false);
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or Microsoft.Data.Sqlite.SqliteException)
        {
            _log.Write(LogLevel.Warning, $"RomM: the title id of {game.Title} couldn't be looked for ({e.Message}).");
        }
    }

    /// <summary>What RomM can be told of a game's id, found as its saves' sync finds it; null when nothing here says.</summary>
    private async Task<RommIdentity?> IdentityOfAsync(GameDetails game, Profile player, string kind, int romId, DateTimeOffset startedAt, CancellationToken cancellationToken)
    {
        if (kind == ProfileSaves.Ppsspp)
        {
            var id = await Task.Run(() => TitleId.ReadPsp(FolderGame.LaunchTarget(game.RomPath)), cancellationToken).ConfigureAwait(false);
            return id is null ? null : new RommIdentity(id);
        }

        // The game's own emulator when it's of the kind, else any that is: its keys and folders are looked in.
        var (own, _) = LaunchPlanner.Resolve(_library.Config, game);
        var ran = SavesKind(own) == kind;
        if ((ran ? own : _library.Config.Emulators.Values.FirstOrDefault(e => SavesKind(e) == kind)) is not { } emulator)
        {
            return null;
        }

        var folder = Places(player.Id, game.Key.SystemId).Folder;
        var written = ran ? await Task.Run(() => SyncedSaves.Learn(kind, folder, startedAt), cancellationToken).ConfigureAwait(false) : [];
        var ids = await GameIdsAsync(game, emulator, kind, romId, folder, written, cancellationToken).ConfigureAwait(false);
        return await IdentityAsync(ids, game, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>What RomM is told of a game's ids, by its kind; null when they aren't known.</summary>
    private static async Task<RommIdentity?> IdentityAsync(GameIds ids, GameDetails game, CancellationToken cancellationToken) =>
        (ids.Switch?.TitleId ?? ids.Ps2Serial) is { } title ? new RommIdentity(title)
        : ids.Dolphin is { } dolphin ? DolphinIdentity(dolphin)
        : ids.N3ds is { } n3ds ? N3dsIdentity(n3ds)
        : ids.WiiU is { } wiiU ? WiiUIdentity(wiiU)
        : ids.Sigil is { HasFolders: true } console ? ConsoleIdentity(console)
        : ids.Vita is { } vita ? await VitaIdentityAsync(game, vita, cancellationToken).ConfigureAwait(false)
        : null;
}

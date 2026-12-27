using System.Globalization;
using Launcher.Core.Launching.Saves;

namespace Launcher.Core.Romm;

// The saves a negotiation doesn't offer (docs/ARCHITECTURE.md A5 RomM, "Saves RomM doesn't offer"): RomM leaves out one
// whose emulator the launcher didn't ask for, and goes on offering a channel's current when a newer upload was left out
// of it. Taken for no change on the server, the older save here went over the newer one there, with nobody asked.
public sealed partial class RommSaveSync
{
    /// <summary>How some clients name a RetroArch core's saves (Avalon's <c>retroarch-mgba</c>).</summary>
    private const string RetroArchPrefix = ProfileSaves.RetroArch + "-";

    /// <summary>
    /// The server's saves with a RetroArch game's main one as its newest in RomM's list, when that's newer than what RomM
    /// offered and may be the game's (<see cref="MayBeOfAsync"/>). A hardcore current stays, and so does one made since.
    /// </summary>
    private async Task<IReadOnlyDictionary<string, ServerSave>> WithUnofferedAsync(
        Target target, Session session, IReadOnlyDictionary<string, ServerSave> server, IReadOnlyDictionary<string, StoredRecord> records, CancellationToken cancellationToken)
    {
        if (target.SaveCore is not { } core || target.SavesNote is not null)
        {
            return server;
        }

        var offered = server.GetValueOrDefault(SyncedSaves.Autosave);
        var newer = (await session.Saves.Value.ConfigureAwait(false))
            .Where(s => s.RomId == target.RomId && s.Slot == SyncedSaves.Autosave && s.ContentHash is not (null or SaveFiles.EmptyMd5))
            .Where(s => offered?.UpdatedAt is not { } at || TimeOf(s.UpdatedAt) > at)
            .OrderByDescending(s => TimeOf(s.UpdatedAt)).ThenByDescending(s => s.Id);
        foreach (var listed in newer)
        {
            // This computer's own, which RomM left out or whose snapshot failed: its record already says what to do.
            if (listed.ContentHash == offered?.Md5 || listed.OriginDeviceId == session.DeviceId)
            {
                return server;
            }

            var save = new ServerSave(listed.Id, listed.ContentHash, listed.FileName, listed.Emulator, TimeOf(listed.UpdatedAt));

            if (!await MayBeOfAsync(target, core, save.Emulator, cancellationToken).ConfigureAwait(false))
            {
                continue;
            }

            // The one last synced was looked at then.
            return records.GetValueOrDefault(SyncedSaves.Autosave)?.Last?.ServerMd5 == save.Md5 || await IsAfterCurrentAsync(target, session, save, cancellationToken).ConfigureAwait(false)
                ? new Dictionary<string, ServerSave>(server, StringComparer.Ordinal) { [SyncedSaves.Autosave] = save }
                : server;
        }

        return server;
    }

    /// <summary>
    /// Whether a save by <paramref name="emulator"/> may be the game's: a name we know says so. One we don't, or
    /// <see cref="Libretro"/> (the list doesn't say its core), is only when there's a save here, so the player is asked
    /// and it's never brought unasked.
    /// </summary>
    private async Task<bool> MayBeOfAsync(Target target, string core, string? emulator, CancellationToken cancellationToken)
    {
        var name = emulator is not null && emulator.StartsWith(RetroArchPrefix, StringComparison.OrdinalIgnoreCase) ? emulator[RetroArchPrefix.Length..] : emulator;
        if (name is null || name == target.Kind || ReadsCore(target, core, name))
        {
            return true;
        }

        if (name != Libretro && PassEmulators().Contains(name, StringComparer.OrdinalIgnoreCase))
        {
            return false;
        }

        return target.Saves.FirstOrDefault(s => s.Slot == SyncedSaves.Autosave) is { } mine
            && await Task.Run(() => SaveFiles.Hash(target.Folder, mine), cancellationToken).ConfigureAwait(false) is not null;
    }

    /// <summary>Whether the save came after its channel's current, which RomM may not have offered (another core's), and that isn't hardcore.</summary>
    private async Task<bool> IsAfterCurrentAsync(Target target, Session session, ServerSave save, CancellationToken cancellationToken)
    {
        if (SyncFile is not { } syncFile || await syncFile(target.RomId, cancellationToken).ConfigureAwait(false) is not { } fileId)
        {
            return true;
        }

        var channels = await session.Client.GetChannelsAsync(fileId, session.DeviceId, cancellationToken).ConfigureAwait(false);
        var channel = channels.FirstOrDefault(c => c.IsOf(SyncedSaves.Autosave));
        return channel is not { IsHardcore: true } && (TimeOf(channel?.Current?.CreatedAt) is not { } current || save.UpdatedAt > current);
    }

    /// <summary>A time RomM gives, UTC when it doesn't say.</summary>
    private static DateTimeOffset? TimeOf(string? time) =>
        DateTimeOffset.TryParse(time, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out var at) ? at : null;
}

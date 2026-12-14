using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

// R3 (ROADMAP.md R3; A5 Profiles, "PC games"): a PC game's saves as a sync's target, the profile's copy of them as one
// zip on the game's RomM entry, which is added when RomM doesn't have the game yet; and the games being played, which
// a pass leaves alone.
public sealed partial class RommSaveSync
{
    /// <summary>The Steam system: Steam keeps its games' saves, so they never sync with RomM (the owner's decision, R3).</summary>
    public const string SteamSystem = "steam";

    private readonly HashSet<GameKey> _playing = [];

    /// <summary>The PC games' saves: without it, a PC game's saves don't sync.</summary>
    public PcSaves? PcSaves { get; set; }

    /// <summary>
    /// The ROM a PC game's saves go on (<see cref="RommService.EntryForSavesAsync"/>): one RomM has (another computer, or
    /// "Save to RomM", added it), or with its second argument true the game added to RomM first, with the device's token
    /// (a profile's can't add games); null when there's none. Without it, a PC game not linked to RomM doesn't sync.
    /// </summary>
    public Func<GameDetails, bool, CancellationToken, Task<int?>>? AddEntry { get; set; }

    /// <summary>The game is being played until the result is disposed: a pass leaves its saves alone meanwhile.</summary>
    public IDisposable Playing(GameKey game)
    {
        lock (_playing)
        {
            _playing.Add(game);
        }

        return new PlayingMark(this, game);
    }

    private bool IsPlaying(GameKey game)
    {
        lock (_playing)
        {
            return _playing.Contains(game);
        }
    }

    /// <summary>
    /// A PC game's target for <paramref name="profile"/>, or why its saves don't sync. With a mode, the game's folders are
    /// caught up into the profile's copy first when they're its saves (<see cref="PcSaves.PrepareAsync"/>), and a game not
    /// linked to RomM is found there; after a game and in a pass, it's added once its copy has files. A pass doesn't bring the server's save
    /// into a copy whose saves are in the game's folders: the pull before its launch does, which puts it in them.
    /// </summary>
    /// <param name="mode">Null for its status: nothing is changed, and nothing added.</param>
    private async Task<(Target? Target, SaveSyncState State, string? Why)> PcTargetAsync(GameDetails game, Profile? profile, Mode? mode, CancellationToken cancellationToken)
    {
        if (OffBecause(game, profile, _library.Config.FindSystem(game.Key.SystemId)) is { } off)
        {
            return (null, SaveSyncState.Off, off);
        }

        if (game.Key.SystemId == SteamSystem || PcSaves is not { } pcSaves)
        {
            return (null, SaveSyncState.NotSynced, game.Key.SystemId == SteamSystem ? "Steam keeps its games' saves." : "PC games' saves don't sync here.");
        }

        var profiles = _library.Config.Settings.Profiles;
        var (prepared, rule) = mode is null
            ? (null, await pcSaves.RuleAsync(game, cancellationToken).ConfigureAwait(false))
            : await pcSaves.PrepareAsync(game, profiles, profile!, SaveRoot, cancellationToken).ConfigureAwait(false);
        if (rule is not { Swaps: true })
        {
            return (null, SaveSyncState.NotSynced, rule?.Shared);
        }

        var (folder, backups) = Places(profile!.Id, game.Key.SystemId);
        var copy = Path.GetFileName(PcSaves.CopyOf(SaveRoot, profile.Id, game, rule));
        var mayAdd = mode is Mode.AfterGame or Mode.Pass && HasFiles(Path.Combine(folder, copy));
        var add = mode is not null && AddEntry is { } entry ? (Func<CancellationToken, Task<int?>>)(ct => entry(game, mayAdd, ct)) : null;
        var (link, state, why) = await LinkAsync(game, profile, add, cancellationToken).ConfigureAwait(false);
        if (link is null)
        {
            return (null, state, state == SaveSyncState.NotOnRomm
                ? "It isn't on your RomM server yet: it's added there once it has saves to send, when RomM has a platform for its system."
                : why);
        }

        var records = await _library.ReadAsync(c => RommSaveStore.Records(c, profile.Id, game.Key), cancellationToken).ConfigureAwait(false);
        var target = new Target(game, link.Profile, link.Account, link.Server, link.Token, SyncedSaves.Pc, null, folder, backups, link.RomId,
            [SyncedSaves.PcGame(copy)], records)
        {
            DeferDownloads = mode == Mode.Pass && prepared?.Owner == profile.Id,
        };
        return (target, SaveSyncState.UpToDate, null);
    }

    /// <summary>A PC game's copy and kept copies, whether or not its saves sync (the Saves page); null when they're shared.</summary>
    private async Task<(string Folder, string Backups, IReadOnlyList<SyncedSave> Saves)?> PcPlaceAsync(GameDetails game, Profile profile, CancellationToken cancellationToken)
    {
        if (PcSaves is not { } pcSaves || game.Key.SystemId == SteamSystem)
        {
            return null;
        }

        var rule = await pcSaves.RuleAsync(game, cancellationToken).ConfigureAwait(false);
        if (!rule.Swaps)
        {
            return null;
        }

        var (folder, backups) = Places(profile.Id, game.Key.SystemId);
        return (folder, backups, [SyncedSaves.PcGame(Path.GetFileName(PcSaves.CopyOf(SaveRoot, profile.Id, game, rule)))]);
    }

    /// <summary>
    /// The PC games that aren't linked to RomM yet, for a pass: each is found there (another computer added it), or
    /// added once it has saves (<see cref="PcTargetAsync"/>), saves from before R3 or from a game played outside the launcher too.
    /// </summary>
    private async Task<List<GameKey>> UnlinkedPcGamesAsync(Uri server, CancellationToken cancellationToken)
    {
        var config = _library.Config;
        var games = new List<GameKey>();
        if (PcSaves is null || AddEntry is null)
        {
            return games;
        }

        foreach (var system in config.Systems)
        {
            if (system.Id != SteamSystem && config.Emulators.GetValueOrDefault(system.Emulator) is { RunFile: true })
            {
                games.AddRange(await _library.ReadAsync(c => RommSaveStore.UnlinkedGames(c, server.AbsoluteUri, system.Id), cancellationToken).ConfigureAwait(false));
            }
        }

        return games;
    }

    private static bool HasFiles(string folder) => Directory.Exists(folder) && Directory.EnumerateFiles(folder, "*", SearchOption.AllDirectories).Any();

    private sealed class PlayingMark(RommSaveSync sync, GameKey game) : IDisposable
    {
        public void Dispose()
        {
            lock (sync._playing)
            {
                sync._playing.Remove(game);
            }
        }
    }
}

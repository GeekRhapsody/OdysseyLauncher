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

    /// <summary>The games being played, each with the slot of the savestate it starts from, if any.</summary>
    private readonly Dictionary<GameKey, string?> _playing = [];

    /// <summary>Why a PC game's saves don't sync without <see cref="PcSaves"/>, which the app gives on Windows alone.</summary>
    public const string WindowsOnly = "PC games' saves sync with RomM on Windows only, for now.";

    /// <summary>
    /// The PC games' saves: without it, a PC game's saves don't sync (<see cref="WindowsOnly"/>). The app gives it on
    /// Windows alone, as Linux doesn't find a Windows game's saves under Proton yet (ROADMAP.md R3, "Other OSes").
    /// </summary>
    public PcSaves? PcSaves { get; set; }

    /// <summary>
    /// The ROM a PC game's saves go on (<see cref="RommService.EntryForSavesAsync"/>): one RomM has (another computer, or
    /// "Save to RomM", added it), or with its second argument true the game added to RomM first, with the device's token
    /// (a profile's can't add games); without one, the platform it would go on, or why it can't. Without it, a PC game
    /// not linked to RomM doesn't sync.
    /// </summary>
    public Func<GameDetails, bool, CancellationToken, Task<RommSaveTarget>>? AddEntry { get; set; }

    /// <summary>The game is being played until the result is disposed: a pass leaves its saves alone meanwhile.</summary>
    /// <param name="loading">The slot of the savestate the player starts it from: the sync before the launch leaves that one as it is.</param>
    public IDisposable Playing(GameKey game, string? loading = null)
    {
        lock (_playing)
        {
            _playing[game] = loading;
        }

        return new PlayingMark(this, game);
    }

    private bool IsPlaying(GameKey game)
    {
        lock (_playing)
        {
            return _playing.ContainsKey(game);
        }
    }

    /// <summary>The slot of the savestate the game is started from, or null.</summary>
    private string? LoadingOf(GameKey game)
    {
        lock (_playing)
        {
            return _playing.GetValueOrDefault(game);
        }
    }

    /// <summary>
    /// A PC game's target for <paramref name="profile"/>, or why its saves don't sync. With a mode, the game's folders are
    /// caught up into the profile's copy first when they're its saves (<see cref="PcSaves.PrepareAsync"/>), and a game not
    /// linked to RomM is found there (for its status too); after a game and in a pass, it's added once its copy has files.
    /// A pass doesn't bring the server's save into a copy whose saves are in the game's folders: the pull before its
    /// launch does, which puts it in them.
    /// </summary>
    /// <param name="mode">Null for its status: no file is changed and nothing added, but a game found on RomM is remembered.</param>
    private async Task<(Target? Target, SaveSyncState State, string? Why)> PcTargetAsync(GameDetails game, Profile? profile, Mode? mode, CancellationToken cancellationToken)
    {
        if (OffBecause(game, profile, _library.Config.FindSystem(game.Key.SystemId)) is { } off)
        {
            return (null, SaveSyncState.Off, off);
        }

        if (game.Key.SystemId == SteamSystem || PcSaves is not { } pcSaves)
        {
            return (null, SaveSyncState.NotSynced, game.Key.SystemId == SteamSystem ? "Steam keeps its games' saves." : WindowsOnly);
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
        string? noEntry = null;
        Func<CancellationToken, Task<int?>>? add = AddEntry is { } entry
            ? async ct =>
            {
                var found = await entry(game, mayAdd, ct).ConfigureAwait(false);
                noEntry = found.RomId is null && found.Platform is null ? found.Problem : null;
                return found.RomId;
            }
            : null;
        var (link, state, why) = await LinkAsync(game, profile, add, cancellationToken).ConfigureAwait(false);
        if (link is null)
        {
            return state != SaveSyncState.NotOnRomm ? (null, state, why)
                : noEntry is { } problem ? (null, SaveSyncState.NotSynced, $"{problem}, so its saves stay on this computer.")
                : (null, state, "It isn't on your RomM server yet: it's added there the first time it has saves to send.");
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

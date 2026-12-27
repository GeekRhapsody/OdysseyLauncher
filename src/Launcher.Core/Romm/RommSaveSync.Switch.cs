using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Controllers;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

// Switch and Switch 2 games on Eden and its forks (A5 RomM, "Save sync", eden, and "Title ids"): a game's title id
// names its save folder in the profile's NAND, and its save's zip. It's kept once known, and RomM is told it when RomM
// has none.
public sealed partial class RommSaveSync
{
    /// <summary>Roaming application data (Windows) or <c>$XDG_CONFIG_HOME</c> (Linux), where Eden's config is: tests set their own.</summary>
    public string ApplicationData { get; set; } = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);

    /// <summary>Local application data (Windows) or <c>$XDG_DATA_HOME</c> (Linux), where Eden's keys are on Linux.</summary>
    public string LocalApplicationData { get; set; } = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    /// <summary>The user's home folder.</summary>
    public string HomeDir { get; set; } = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);

    /// <summary>
    /// RomM's own title id of a ROM, from the catalogue, without the network (<see cref="RommService.TitleIdAsync"/>);
    /// null when RomM has none. Without it, RomM's is never read nor told.
    /// </summary>
    public Func<int, CancellationToken, Task<string?>>? RommTitleId { get; set; }

    /// <summary>
    /// Tells RomM a ROM's title id (and a GameCube or Wii game's save target, R7), which it had none of
    /// (<see cref="RommService.SendTitleIdAsync"/>, with the device's token, as a profile's can't change ROMs). Never
    /// throws but for cancellation.
    /// </summary>
    public Func<int, RommIdentity, CancellationToken, Task>? SendTitleId { get; set; }

    /// <summary>
    /// A Switch game's title id and the folder of its profile's NAND's current Eden user. The title id is the one kept,
    /// unless RomM's differs (read from the game's contents, it wins); else its file's name's, its contents' (with the
    /// user's own keys), or the title folder it wrote in a session; one found is kept.
    /// </summary>
    private async Task<(SwitchGame Game, bool RommHasIt)> SwitchGameAsync(
        GameDetails game, EmulatorConfig emulator, int romId, string folder, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        var romm = RommTitleId is { } read && await read(romId, cancellationToken).ConfigureAwait(false) is { } given ? TitleId.SwitchBase(given) : null;

        // Finding Eden's program, config and keys, and reading the game's file, is file I/O.
        var (fromGame, user) = await Task.Run(() =>
        {
            var context = new SaveContext(folder, ProgramSearch.System.Resolve(emulator).Emulator.Executable, _library.DataDir, ApplicationData, HomeDir)
            {
                LocalApplicationData = LocalApplicationData,
            };
            var config = EdenControllers.ConfigFile(context.Executable, context.WorkingDirectory, context.ApplicationData);
            return (romm is null && kept is null ? FromGame(game, context, learned) : null, EdenUsers.Current(Path.Combine(folder, "nand"), config));
        }, cancellationToken).ConfigureAwait(false);
        var found = romm is not null ? new GameTitleId(romm, GameTitleId.FromRomm) : kept ?? fromGame;
        if (found is not null && found != kept)
        {
            await KeepTitleIdAsync(game, kept, found).ConfigureAwait(false);
        }

        return (new SwitchGame(found?.TitleId, user), romm is not null);
    }

    /// <summary>The game's title id from its file's name, else its contents (the user's own header key), else the one title folder it wrote.</summary>
    private static GameTitleId? FromGame(GameDetails game, SaveContext context, IReadOnlyCollection<string> learned)
    {
        var file = FolderGame.LaunchTarget(game.RomPath);
        if ((TitleId.SwitchFromName(file) ?? TitleId.SwitchFromName(game.RomPath)) is { } named)
        {
            return new GameTitleId(named, GameTitleId.FromName);
        }

        if (TitleId.SwitchHeaderKey(ProfileSaves.EdenKeysFile(context)) is { } key && TitleId.SwitchFromFile(file, key) is { } read)
        {
            return new GameTitleId(read, GameTitleId.FromFile);
        }

        var written = learned.Select(SyncedSaves.EdenTitle).OfType<string>().Distinct(StringComparer.Ordinal).ToList();
        return written.Count == 1 ? new GameTitleId(written[0], GameTitleId.FromSession) : null;
    }

    /// <summary>Keeps the game's title id; one RomM replaces is logged, as it was wrong (a file's name, say).</summary>
    private async Task KeepTitleIdAsync(GameDetails game, GameTitleId? kept, GameTitleId found)
    {
        await _library.SetTitleIdAsync(game.Key, found, CancellationToken.None).ConfigureAwait(false);
        _log.Write(LogLevel.Info, kept is null || kept.TitleId == found.TitleId
            ? $"Saves: {game.Title} is title {found.TitleId} (from {found.Source})."
            : $"Saves: {game.Title} is title {found.TitleId} as RomM has it, not {kept.TitleId} (from {kept.Source}).");
    }

    /// <summary>
    /// A Switch game whose title id wasn't known takes the one its save on the server is named after (the server's
    /// saves are the game's ROM's), and keeps it; a 3DS game the same (<see cref="N3dsFromServerAsync"/>, R8), and a
    /// Wii U game (<see cref="WiiUFromServerAsync"/>, R11).
    /// </summary>
    private async Task<Target> TitleFromServerAsync(Target target, IReadOnlyDictionary<string, ServerSave> server)
    {
        if (target.Kind == ProfileSaves.Azahar)
        {
            return await N3dsFromServerAsync(target, server).ConfigureAwait(false);
        }

        if (target.Kind == ProfileSaves.Cemu)
        {
            return await WiiUFromServerAsync(target, server).ConfigureAwait(false);
        }

        if (target.Kind is ProfileSaves.Rpcs3 or ProfileSaves.Xenia)
        {
            return await ConsoleFromServerAsync(target, server).ConfigureAwait(false);
        }

        if (target is not { Kind: ProfileSaves.Eden, Switch: { TitleId: null } game }
            || !server.TryGetValue(SyncedSaves.Autosave, out var save)
            || SyncedSaves.SwitchZipTitle(SyncedSaves.WithoutTimeTag(save.FileName)) is not { } title)
        {
            return target;
        }

        await KeepTitleIdAsync(target.Game, null, new GameTitleId(title, GameTitleId.FromServerSave)).ConfigureAwait(false);
        return target with { Switch = game with { TitleId = title } };
    }

    /// <summary>
    /// A Switch game whose title id wasn't known takes the title folder it wrote in its first session here, when it
    /// wrote one, and keeps it; the target's Switch game, as it now is.
    /// </summary>
    private async Task<SwitchGame?> TitleFromSessionAsync(Target target, IReadOnlyCollection<string> learned)
    {
        if (target is not { Kind: ProfileSaves.Eden, Switch: { TitleId: null } game })
        {
            return target.Switch;
        }

        var written = learned.Select(SyncedSaves.EdenTitle).OfType<string>().Distinct(StringComparer.Ordinal).ToList();
        if (written.Count != 1)
        {
            return game;
        }

        await KeepTitleIdAsync(target.Game, null, new GameTitleId(written[0], GameTitleId.FromSession)).ConfigureAwait(false);
        return game with { TitleId = written[0] };
    }

    /// <summary>
    /// After a game or in a pass, RomM is told a Switch game's title id, a PS2 game's serial (R6), a GameCube or Wii
    /// game's save target (R7), or a 3DS, Wii U, Vita, PS3 or Xbox 360 game's title id and save target (R8, R11, R12), it has none of.
    /// </summary>
    private async Task SendTitleIdAsync(Target target, Mode mode, CancellationToken cancellationToken)
    {
        if (mode is not (Mode.AfterGame or Mode.Pass) || target.RommHasTitleId || SendTitleId is not { } send)
        {
            return;
        }

        var ids = new GameIds(target.Switch, target.Ps2Serial, target.Dolphin, target.N3ds, target.WiiU, target.Vita, Sigil: target.Sigil);
        if (await IdentityAsync(ids, target.Game, cancellationToken).ConfigureAwait(false) is { } identity)
        {
            await send(target.RomId, identity, cancellationToken).ConfigureAwait(false);
        }
    }
}

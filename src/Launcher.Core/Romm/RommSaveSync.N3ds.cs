using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

// 3DS games on Azahar, standalone or RetroArch's core (R8; A5 RomM, "Save sync", azahar, and "A 3DS game's title id"):
// a game's title id finds its save and its extdata on the emulated SD card. It's kept once known, RomM's winning, and
// RomM is told it, with its save target, when it has none.
public sealed partial class RommSaveSync
{
    /// <summary>RetroArch's Azahar core, whose saves are Azahar's (<see cref="SavesKind"/>).</summary>
    private const string AzaharCore = "azahar";

    /// <summary>
    /// A 3DS game's title id: RomM's (its <c>title_id</c>, else its <c>save_target</c>), which wins; else the one kept;
    /// else its ROM's header (<see cref="TitleId.ReadN3ds"/>); else the one title folder it wrote in a session. One
    /// found is kept. The game's title id is null when none is known yet.
    /// </summary>
    private async Task<(N3dsGame Game, bool RommHasIt)> N3dsGameAsync(
        GameDetails game, EmulatorConfig? emulator, int romId, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        var kept = await _library.GetTitleIdAsync(game.Key, cancellationToken).ConfigureAwait(false);
        var rommTitle = RommTitleId is { } title ? await title(romId, cancellationToken).ConfigureAwait(false) : null;
        var rommTarget = RommSaveTarget is { } target ? await target(romId, cancellationToken).ConfigureAwait(false) : null;
        var romm = TitleId.N3dsTitle(rommTitle, rommTarget);

        // Reading the ROM's header is file I/O, a block or two of it (a compressed ROM's decompressed): done once, as the id is kept.
        var fromGame = romm is null && kept is null ? await Task.Run(() => N3dsFromGame(game, learned), cancellationToken).ConfigureAwait(false) : null;
        var found = romm is not null ? new GameTitleId(romm, GameTitleId.FromRomm) : kept ?? fromGame;
        if (found is not null && found != kept)
        {
            await KeepTitleIdAsync(game, kept, found).ConfigureAwait(false);
        }

        return (new N3dsGame(found?.TitleId, LibretroCore(emulator) is not null), romm is not null);
    }

    /// <summary>The game's title id from its ROM's header, else the one title folder it wrote in a session.</summary>
    private static GameTitleId? N3dsFromGame(GameDetails game, IReadOnlyCollection<string> learned)
    {
        if (TitleId.ReadN3ds(FolderGame.LaunchTarget(game.RomPath)) is { } read)
        {
            return new GameTitleId(read, GameTitleId.FromFile);
        }

        var written = learned.Select(SyncedSaves.AzaharTitle).OfType<string>().Distinct(StringComparer.Ordinal).ToList();
        return written.Count == 1 ? new GameTitleId(written[0], GameTitleId.FromSession) : null;
    }

    /// <summary>
    /// A 3DS game whose title id wasn't known takes the one title folder it wrote in its first session here, and keeps
    /// it; the target's 3DS game, as it now is.
    /// </summary>
    private async Task<N3dsGame?> N3dsFromSessionAsync(Target target, IReadOnlyCollection<string> learned)
    {
        if (target is not { Kind: ProfileSaves.Azahar, N3ds: { TitleId: null } game })
        {
            return target.N3ds;
        }

        var written = learned.Select(SyncedSaves.AzaharTitle).OfType<string>().Distinct(StringComparer.Ordinal).ToList();
        if (written.Count != 1)
        {
            return game;
        }

        await KeepTitleIdAsync(target.Game, null, new GameTitleId(written[0], GameTitleId.FromSession)).ConfigureAwait(false);
        return game with { TitleId = written[0] };
    }

    /// <summary>
    /// A 3DS game whose title id wasn't known takes the one its save on the server is named after (<c>&lt;title
    /// id&gt;.zip</c>: the server's saves are the game's ROM's), keeps it, and has its save found again.
    /// </summary>
    private async Task<Target> N3dsFromServerAsync(Target target, IReadOnlyDictionary<string, ServerSave> server)
    {
        if (target is not { Kind: ProfileSaves.Azahar, N3ds: { TitleId: null } game }
            || !server.TryGetValue(SyncedSaves.Autosave, out var save)
            || Path.GetFileNameWithoutExtension(SyncedSaves.WithoutTimeTag(save.FileName)) is not { } name
            || !TitleId.IsN3dsTitle(name))
        {
            return target;
        }

        var title = name.ToUpperInvariant();
        await KeepTitleIdAsync(target.Game, null, new GameTitleId(title, GameTitleId.FromServerSave)).ConfigureAwait(false);
        var found = game with { TitleId = title };
        var saves = await Task.Run(() => SyncedSaves.Of(target.Kind, target.Folder, target.Game.RomPath, target.Learned, n3dsGame: found)).ConfigureAwait(false);
        return target with { N3ds = found, Saves = saves };
    }

    /// <summary>
    /// Why a 3DS game's saves on RetroArch's Azahar core don't sync: the core set to keep them in Azahar's own folder,
    /// which isn't the profile's. Null when they sync (standalone Azahar's always do). Reads RetroArch's core options.
    /// </summary>
    private async Task<string?> N3dsWhyAsync(EmulatorConfig emulator, string folder, string romPath, CancellationToken cancellationToken)
    {
        if (LibretroCore(emulator) is null)
        {
            return null;
        }

        // Finding RetroArch's program and reading its config and core options is file I/O.
        var own = await Task.Run(
            () => ProfileSaves.AzaharCoreOwnFolder(
                new SaveContext(folder, ProgramSearch.System.Resolve(emulator).Emulator.Executable, _library.DataDir, ApplicationData, HomeDir) { RomPath = romPath }),
            cancellationToken).ConfigureAwait(false);
        return own
            ? $"{emulator.Name} keeps its saves in Azahar's own folder (its Save Data Location is Azahar Default), not the profile's, so they don't sync: set it to LibRetro Default in the core's options."
            : null;
    }

    /// <summary>What RomM is told of a 3DS game it has no title id for: its title id and its save target, as sigil writes them.</summary>
    private static RommIdentity? N3dsIdentity(N3dsGame game) =>
        game.TitleId is { } title ? new RommIdentity(title, TitleId.N3dsSaveTarget(title), "folder-split") : null;
}

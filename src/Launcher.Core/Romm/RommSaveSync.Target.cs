using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

// Which saves a game has for a profile, and whether they sync at all (R2): the target of a sync, its status, and what
// a session wrote.
public sealed partial class RommSaveSync
{
    /// <summary>The kinds whose saves sync (<see cref="SyncedSaves.Supports"/>), each save's <c>emulator</c> on the server.</summary>
    private static readonly string[] Kinds =
        [
            ProfileSaves.RetroArch, ProfileSaves.Mednafen, ProfileSaves.Pcsx2, ProfileSaves.DuckStation, ProfileSaves.Ppsspp, ProfileSaves.Eden, ProfileSaves.Dolphin,
            ProfileSaves.Azahar, ProfileSaves.Cemu, ProfileSaves.Vita3K, ProfileSaves.Rpcs3, ProfileSaves.Xenia,
        ];

    /// <summary>A game's saves for a profile linked to RomM: where they are, and its ROM there.</summary>
    /// <param name="Kind">The kind its saves sync as (<see cref="SavesKind"/>), sent as each save's <c>emulator</c>: the same on every device.</param>
    /// <param name="Core">The libretro core a RetroArch game runs (<see cref="LibretroCore"/>): its states' bank (R4), and its saves' core when they're RetroArch's (<see cref="SaveCore"/>).</param>
    private sealed record Target(
        GameDetails Game, Profile Profile, RommAccount Account, Uri Server, string Token, string Kind, string? Core, string Folder, string Backups, int RomId,
        IReadOnlyList<SyncedSave> Saves, IReadOnlyDictionary<string, StoredRecord> Records)
    {
        /// <summary>A pass leaves the server's saves for the pull before the game's launch (a PC game whose folders hold the profile's saves: R3).</summary>
        public bool DeferDownloads { get; init; }

        /// <summary>What the game wrote in its sessions (<see cref="SyncedSaves.Learn"/>): PPSSPP's states' prefixes among them (R5).</summary>
        public IReadOnlyCollection<string> Learned { get; init; } = [];

        /// <summary>A Switch game's title id and Eden user (<see cref="SwitchGameAsync"/>); null for another kind.</summary>
        public SwitchGame? Switch { get; init; }

        /// <summary>A PS2 game's serial on standalone PCSX2, which names its states (<see cref="Ps2SerialAsync"/>, R6); null for another kind, or when none is known.</summary>
        public string? Ps2Serial { get; init; }

        /// <summary>A GameCube or Wii game's save target on Dolphin (<see cref="DolphinGameAsync"/>, R7); null for another kind, or when none is known.</summary>
        public DolphinGame? Dolphin { get; init; }

        /// <summary>A 3DS game's title id on Azahar (<see cref="N3dsGameAsync"/>, R8); null for another kind.</summary>
        public N3dsGame? N3ds { get; init; }

        /// <summary>A Wii U game's save target and account on Cemu (<see cref="WiiUGameAsync"/>, R11); null for another kind.</summary>
        public WiiUGame? WiiU { get; init; }

        /// <summary>A Vita game's save folder and user on Vita3K (<see cref="VitaGameAsync"/>, R11); null for another kind.</summary>
        public VitaGame? Vita { get; init; }

        /// <summary>A game whose save sigil translates, a RetroArch one (<see cref="SigilGameAsync"/>, R12) or a PS3 or Xbox 360 one (<see cref="ConsoleGameAsync"/>); null for another.</summary>
        public SigilGame? Sigil { get; init; }

        /// <summary>Why its saves don't sync though its states do (<see cref="SavesNoteAsync"/>, R7): it then has no saves; null when they sync.
        public string? SavesNote { get; init; }

        /// <summary>Whether RomM has the game's title id, serial or save target already, so it isn't told it (<see cref="SendTitleIdAsync"/>).</summary>
        public bool RommHasTitleId { get; init; }

        /// <summary>
        /// The core a save names on RomM, besides its <c>emulator</c>: a RetroArch save's (so a save from RomM's web player
        /// with the same core is the game's); none for the other kinds, a PSP game's zip from PPSSPP's core too (R5), so
        /// it's the same save whichever PPSSPP wrote it.
        /// </summary>
        public string? SaveCore => Kind == ProfileSaves.RetroArch ? Core : null;

        /// <summary>The core whose saves of Batocera's (<see cref="Libretro"/>) are the game's: its own, or PPSSPP's for a PSP game and PCSX2's for a PS2 one, whose zip or card is the same whichever PPSSPP or PCSX2 wrote it.</summary>
        public string? ReadCore => Kind switch { ProfileSaves.Ppsspp => PpssppCore, ProfileSaves.Pcsx2 => Pcsx2Core, _ => SaveCore };
    }

    /// <summary>PPSSPP's libretro core, whose saves are PPSSPP's (<see cref="SavesKind"/>).</summary>
    private const string PpssppCore = "ppsspp";

    /// <summary>PCSX2's libretro core (LRPS2).</summary>
    private const string Pcsx2Core = "pcsx2";

    /// <summary>
    /// The kind a game's saves sync as: its emulator's, but <c>ppsspp</c> for a RetroArch game on PPSSPP's core (R5) and
    /// <c>dolphin</c> on Dolphin's (R7) and <c>azahar</c> on Azahar's (R8). PPSSPP's core's memory stick is RetroArch's
    /// save folder (PPSSPP's libretro.cpp), the profile's <c>psp</c> folder, which PPSSPP takes for its PSP folder, so its
    /// saves are the <c>SAVEDATA</c> folders standalone PPSSPP writes there; Dolphin's core keeps Dolphin's whole User
    /// folder in RetroArch's save folder (Boot.cpp), its cards and NAND as standalone Dolphin's are; Azahar's keeps its
    /// SD card there, in <c>Azahar/sdmc</c> (core_settings.cpp). None writes a RetroArch <c>.srm</c>. Their states stay
    /// RetroArch's (R4, <see cref="Target.Core"/>).
    /// </summary>
    private static string? SavesKind(EmulatorConfig? emulator) => LibretroCore(emulator) switch
    {
        { } core when core.Equals(PpssppCore, StringComparison.OrdinalIgnoreCase) => ProfileSaves.Ppsspp,
        { } core when core.Equals(DolphinCore, StringComparison.OrdinalIgnoreCase) => ProfileSaves.Dolphin,
        { } core when core.Equals(AzaharCore, StringComparison.OrdinalIgnoreCase) => ProfileSaves.Azahar,
        _ => emulator?.Saves,
    };

    /// <summary>
    /// The libretro core a RetroArch profile runs, by its file's name without <c>_libretro</c> (<c>mgba_libretro.dll</c>
    /// is <c>mgba</c>); null for another kind. RomM's web player (EmulatorJS) names a save's <c>emulator</c> and
    /// <c>core</c> after its core, by the same names, and RomM offers a client only the saves of the emulators it lists
    /// (2026-12-14, the owner's report: a save from the web player never came back).
    /// </summary>
    private static string? LibretroCore(EmulatorConfig? emulator)
    {
        const string Suffix = "_libretro";
        if (emulator is not { Saves: ProfileSaves.RetroArch, Core: { } core })
        {
            return null;
        }

        var name = Path.GetFileNameWithoutExtension(core);
        return name.EndsWith(Suffix, StringComparison.OrdinalIgnoreCase) && name.Length > Suffix.Length ? name[..^Suffix.Length] : null;
    }

    /// <summary>
    /// The emulator Batocera names a RetroArch core's saves with (R10; docs/romm-save-sync.md), and so do we
    /// (<see cref="LabelOf"/>). RomM's answer doesn't say which core, so one is the game's only when its channel says so
    /// (<see cref="WithoutOtherCoresAsync"/>).
    /// </summary>
    private const string Libretro = "libretro";

    /// <summary>The emulators a pass asks the server about: the kinds, PC games' (R3), every RetroArch profile's core for the web player's saves, and Batocera's.</summary>
    private string[] PassEmulators() =>
        [.. Kinds.SelectMany(KindNames).Append(SyncedSaves.Pc).Append(Libretro).Concat(_library.Config.Emulators.Values.Select(LibretroCore).OfType<string>().SelectMany(CoreNames)).Distinct(StringComparer.OrdinalIgnoreCase)];

    /// <summary>
    /// A kind by every name its saves have on RomM, its own first. Batocera's are its emulators' names, and its Switch
    /// add-on's are these (es_systems_switch.cfg in github.com/foclabroc/New-batocera-switch, 2026-12-26): sigil's zip is
    /// the same from Eden, Citron and Ryujinx.
    /// </summary>
    private static IEnumerable<string> KindNames(string kind) => kind switch
    {
        ProfileSaves.Eden => [kind, "eden-emu", "eden-pgo", "eden-nightly", "citron-emu", "ryujinx-emu"],
        ProfileSaves.Xenia => [kind, "xenia-canary", "xenia-edge"],
        _ => [kind],
    };

    /// <summary>
    /// The names other clients give a core we run: Batocera names Beetle Saturn after its hardware build, and calls Beetle
    /// PSX's hardware build <c>mednafen_psx</c> (its libretro-beetle-psx.mk); the N64's core has a build for GLES 3.
    /// </summary>
    private static readonly string[][] CoreAliases = [["mednafen_saturn", "mednafen_saturn_hw"], ["mednafen_psx_hw", "mednafen_psx"], ["mupen64plus_next", "mupen64plus_next_gles3"]];

    /// <summary>
    /// The cores of a system whose main save is the same file, by sigil's docs/platforms (2026-12-27): SNES save RAM, a raw
    /// PlayStation card, a Sega cart's save RAM (Genesis Plus GX's builds, by Batocera's names too).
    /// </summary>
    private static readonly string[][] SameFiles =
    [
        ["snes9x", "bsnes", "mesen-s", "mesen2"],
        ["mednafen_psx_hw", "mednafen_psx", "pcsx_rearmed", "swanstation"],
        ["genesis_plus_gx", "genesis_plus_gx_wide", "genesisplusgx-wide", "genesisplusgx-expanded"],
    ];

    /// <summary>A core by every name it goes by, its own first.</summary>
    private static IEnumerable<string> CoreNames(string core) =>
        CoreAliases.FirstOrDefault(names => names.Contains(core, StringComparer.OrdinalIgnoreCase)) is { } names ? names.Prepend(core).Distinct(StringComparer.OrdinalIgnoreCase) : [core];

    /// <summary>Whether a save <paramref name="other"/> wrote is the target's, on <paramref name="core"/>: the same core's, one that keeps the same file, or one sigil turns into its own (R12).</summary>
    private static bool ReadsCore(Target target, string core, string other) =>
        SameCore(core, other) || (target.Sigil is { } game && SigilSaves.Reads(game, other))
        || Array.Exists(SameFiles, cores => cores.Contains(core, StringComparer.OrdinalIgnoreCase) && cores.Contains(other, StringComparer.OrdinalIgnoreCase));

    /// <summary>
    /// Whether a save that <paramref name="other"/>, a RetroArch core of the game's system, wrote is asked about: it may not
    /// load in the game's core. Not for a game whose saves sigil translates, which can't use one it doesn't know.
    /// </summary>
    private bool IsAskedAbout(Target target, string slot, string? other) =>
        other is not null && slot == SyncedSaves.Autosave && target is { SaveCore: not null, Sigil: null } && !Kinds.SelectMany(KindNames).Contains(other, StringComparer.OrdinalIgnoreCase)
        && _library.Config.Emulators.Values.Any(e => LibretroCore(e) is { } core && SameCore(core, other));

    /// <summary>A core as the player knows it, by its emulator's name here.</summary>
    private string CoreTitle(string core) =>
        core == Libretro ? "another RetroArch core" : _library.Config.Emulators.Values.FirstOrDefault(e => LibretroCore(e) is { } ours && SameCore(ours, core))?.Name ?? core;

    private static bool SameCore(string core, string other) => CoreNames(core).Contains(other, StringComparer.OrdinalIgnoreCase);

    /// <summary>A save that's here, as a negotiation sends it.</summary>
    private sealed record PresentSave(Target Target, SyncedSave Save, RommClientSave Client);

    /// <summary>A profile linked to RomM, and a game tied to one of its ROMs: what its play sessions need.</summary>
    private sealed record Link(Profile Profile, RommAccount Account, Uri Server, string Token, int RomId);

    /// <summary>The profile's link and the game's ROM, or why there's none (sync off, not linked, not on RomM).</summary>
    /// <param name="add">Adds the game to RomM when it isn't there (a PC game with saves to send: R3); its ROM's id, or null.</param>
    private async Task<(Link? Link, SaveSyncState State, string? Why)> LinkAsync(
        GameDetails game, Profile? profile, Func<CancellationToken, Task<int?>>? add, CancellationToken cancellationToken)
    {
        var config = _library.Config;
        if (OffBecause(game, profile, config.FindSystem(game.Key.SystemId)) is { } off)
        {
            return (null, SaveSyncState.Off, off);
        }

        var server = config.Settings.Romm.Url!;
        var account = await _library.ReadAsync(c => RommSaveStore.Account(c, profile!.Id), cancellationToken).ConfigureAwait(false);
        if (account is null || _profileToken(profile!.Id) is not { } token || account.Server != server.AbsoluteUri)
        {
            return (null, SaveSyncState.NotLinked, account is null || account.Server == server.AbsoluteUri
                ? $"{profile!.Name} isn't linked to a RomM account."
                : $"{profile!.Name} was linked on another RomM server: link it again.");
        }

        var romId = game.RommId is { } id ? (int)id : await _library.GetRommLinkAsync(game.Key, server, cancellationToken).ConfigureAwait(false);
        if (romId is null && add is not null)
        {
            romId = await add(cancellationToken).ConfigureAwait(false);
        }

        return romId is null
            ? (null, SaveSyncState.NotOnRomm, "It isn't on your RomM server: download it from there, or save it to RomM.")
            : (new Link(profile, account, server, token, romId.Value), SaveSyncState.UpToDate, null);
    }

    /// <summary>The game's target for <paramref name="profile"/>, or why its saves don't sync.</summary>
    /// <param name="mode">What the target is for; null for its status, which changes nothing.</param>
    private async Task<(Target? Target, SaveSyncState State, string? Why)> TargetAsync(GameDetails game, Profile? profile, Mode? mode, CancellationToken cancellationToken)
    {
        var (emulator, _) = LaunchPlanner.Resolve(_library.Config, game);
        if (emulator is { RunFile: true })
        {
            return await PcTargetAsync(game, profile, mode, cancellationToken).ConfigureAwait(false);
        }

        var (link, state, why) = await LinkAsync(game, profile, null, cancellationToken).ConfigureAwait(false);
        if (link is null)
        {
            return (null, state, why);
        }

        var system = _library.Config.FindSystem(game.Key.SystemId)!;
        var card = emulator?.Saves == ProfileSaves.Pcsx2
            ? await new MemoryCards(_library).GetAsync(game.Key, cancellationToken).ConfigureAwait(false) ?? system.MemoryCard
            : system.MemoryCard;
        if (SavesKind(emulator) is not { } kind || !SyncedSaves.Supports(kind, card))
        {
            return (null, SaveSyncState.NotSynced, $"{emulator?.Name ?? "Its emulator"}'s saves don't sync with RomM yet.");
        }

        var id = link.Profile.Id;
        var (folder, backups) = Places(id, game.Key.SystemId);
        var (learned, records) = await _library.ReadAsync(
            c => (RommSaveStore.Learned(c, id, game.Key), RommSaveStore.Records(c, id, game.Key)), cancellationToken).ConfigureAwait(false);
        var ids = await GameIdsAsync(game, emulator!, kind, link.RomId, folder, learned, cancellationToken).ConfigureAwait(false);
        var saves = await Task.Run(() => SyncedSaves.Of(kind, folder, game.RomPath, learned, ids.Switch, ids.Dolphin, ids.N3ds, ids.WiiU, ids.Vita, ids.Sigil), cancellationToken).ConfigureAwait(false);
        if (UnknownGame(kind, emulator!, ids, saves.Count, mode) is { } unknown)
        {
            return (null, SaveSyncState.NotSynced, unknown);
        }

        var (note, unsynced) = await SavesNoteAsync(emulator!, kind, folder, game.RomPath, ids.Dolphin, cancellationToken).ConfigureAwait(false);
        if (unsynced is not null)
        {
            return (null, SaveSyncState.NotSynced, unsynced);
        }

        return (new Target(game, link.Profile, link.Account, link.Server, link.Token, kind, LibretroCore(emulator), folder, backups, link.RomId, note is null ? saves : [], records)
            {
                Learned = learned, Switch = ids.Switch, Ps2Serial = ids.Ps2Serial, Dolphin = ids.Dolphin, N3ds = ids.N3ds, WiiU = ids.WiiU, Vita = ids.Vita, Sigil = ids.Sigil, SavesNote = note,
                RommHasTitleId = ids.RommHasIt,
            },
            SaveSyncState.UpToDate, null);
    }

    /// <summary>What finds a game's saves besides its files, by its kind (A5 RomM, "Title ids"), and whether RomM has it already.</summary>
    private sealed record GameIds(
        SwitchGame? Switch = null, string? Ps2Serial = null, DolphinGame? Dolphin = null, N3dsGame? N3ds = null, WiiUGame? WiiU = null, VitaGame? Vita = null, bool RommHasIt = false,
        SigilGame? Sigil = null);

    /// <summary>The game's ids for its kind: a Switch game's title id and Eden user, a PS2 game's serial, a GameCube or Wii game's save target, a 3DS game's title id, a Wii U game's save target, a Vita game's save folder.</summary>
    private async Task<GameIds> GameIdsAsync(
        GameDetails game, EmulatorConfig emulator, string kind, int romId, string folder, IReadOnlyCollection<string> learned, CancellationToken cancellationToken)
    {
        switch (kind)
        {
            case ProfileSaves.Eden:
                var (switchGame, switchHas) = await SwitchGameAsync(game, emulator, romId, folder, learned, cancellationToken).ConfigureAwait(false);
                return new GameIds(Switch: switchGame, RommHasIt: switchHas);
            case ProfileSaves.Pcsx2:
                var (serial, serialHas) = await Ps2SerialAsync(game, romId, learned, cancellationToken).ConfigureAwait(false);
                return new GameIds(Ps2Serial: serial, RommHasIt: serialHas);
            case ProfileSaves.Dolphin:
                var (dolphin, dolphinHas) = await DolphinGameAsync(game, emulator, romId, cancellationToken).ConfigureAwait(false);
                return new GameIds(Dolphin: dolphin, RommHasIt: dolphinHas);
            case ProfileSaves.Azahar:
                var (n3ds, n3dsHas) = await N3dsGameAsync(game, emulator, romId, learned, cancellationToken).ConfigureAwait(false);
                return new GameIds(N3ds: n3ds, RommHasIt: n3dsHas);
            case ProfileSaves.Cemu:
                var (wiiU, wiiUHas) = await WiiUGameAsync(game, emulator, romId, folder, learned, cancellationToken).ConfigureAwait(false);
                return new GameIds(WiiU: wiiU, RommHasIt: wiiUHas);
            case ProfileSaves.Vita3K:
                var (vita, vitaHas) = await VitaGameAsync(game, emulator, romId, folder, cancellationToken).ConfigureAwait(false);
                return new GameIds(Vita: vita, RommHasIt: vitaHas);
            case ProfileSaves.Rpcs3 or ProfileSaves.Xenia:
                var (console, consoleHas) = await ConsoleGameAsync(game, emulator, kind, romId, folder, learned, cancellationToken).ConfigureAwait(false);
                return new GameIds(Sigil: console, RommHasIt: consoleHas);
            case ProfileSaves.RetroArch:
                return new GameIds(Sigil: await SigilGameAsync(game, emulator, romId, folder, learned, cancellationToken).ConfigureAwait(false));
            default:
                return new GameIds();
        }
    }

    /// <summary>
    /// Why a game's saves can't be found yet, or null: a Switch game's Eden user isn't in the profile yet; a GameCube or
    /// Wii game's save target isn't known; a Xenia profile isn't there yet; a 3DS, Wii U, Vita, PS3, Xbox 360 or Dreamcast game's id isn't known, for its status (a sync goes on, to learn it
    /// from the game's session or the server's save).
    /// </summary>
    private static string? UnknownGame(string kind, EmulatorConfig emulator, GameIds ids, int saves, Mode? mode) =>
        ids.Switch is { User: null } && saves == 0 ? $"{emulator.Name} has no user in this profile yet: start a game once, then its saves sync."
        : kind == ProfileSaves.Dolphin && ids.Dolphin is null ? "Its game code isn't known: RomM has none, and its disc couldn't be read."
        : ids.N3ds is { TitleId: null } && mode is null ? "Its title id isn't known yet: RomM has none, and its file couldn't be read. It syncs once the game has saved here."
        : ids.WiiU is { Target: null } && mode is null ? "Its title id isn't known yet: RomM has none, and its file doesn't say (a .wux disc is encrypted). It syncs once the game has saved here."
        : ids.Vita is { SaveId: null } && mode is null ? "Its save folder isn't known yet: RomM has no title id for it, and the game's own details couldn't be read. It syncs once it's installed in Vita3K."
        : ids.Sigil is { HasFolders: true, User: null } ? $"{emulator.Name} has no profile (gamertag) here yet, or several: start a game, make or sign in to one in Xenia, then its saves sync."
        : ids.Sigil is { HasFolders: true, SaveId: null } && mode is null ? "Its title id isn't known yet: RomM has none, and its file couldn't be read. It syncs once the game has saved here."
        : ids.Sigil is { Platform: SigilSaves.Dreamcast, SaveId: null } && mode is null ? "Its product number isn't known yet: its disc couldn't be read, and RomM has none. It syncs once the game has been played here."
        : null;

    /// <summary>
    /// Whether the game's saves may sync for <paramref name="player"/> at all (profiles, a server, the settings), read
    /// from config alone: a launch with nothing to sync skips the sync without a moment's work.
    /// </summary>
    public bool Applies(GameDetails game, Profile? player)
    {
        ArgumentNullException.ThrowIfNull(game);
        return OffBecause(game, player, _library.Config.FindSystem(game.Key.SystemId)) is null;
    }

    /// <summary>Why the game's saves don't sync for anyone, or null: profiles, a server and the settings come first.</summary>
    private string? OffBecause(GameDetails game, Profile? profile, SystemConfig? system)
    {
        var romm = _library.Config.Settings.Romm;
        return profile is null ? "Saves sync with RomM for profiles: add one in Settings > Library > Profiles, then link it to its RomM account."
            : !profile.ManageSaves ? $"The launcher doesn't manage {profile.Name}'s saves (Settings > Library > Profiles)."
            : romm.Url is null ? "There's no RomM server (Settings > Library > RomM server)."
            : !romm.SyncSaves ? "Save sync is off (Settings > Library > RomM server)."
            : system is not { RommSync: true } ? $"Save sync is off for {system?.Name ?? game.Key.SystemId}."
            : game.Remote ? "It isn't downloaded yet."
            : null;
    }

    /// <summary>Where profiles' saves are.</summary>
    private string SaveRoot => _library.Config.Settings.Profiles.SaveRootOf(_library.DataDir);

    /// <summary>The profile's folder for the system, and its kept copies' folder.</summary>
    private (string Folder, string Backups) Places(string profileId, string systemId) =>
        (ProfileSaves.Folder(SaveRoot, profileId, systemId), SaveBackups.Root(SaveRoot, profileId));

    /// <summary>
    /// Where the game's saves are for the profile, whether or not they sync (the Saves page's kept copies), with those
    /// the records name that the rules don't; null when its emulator's saves aren't a synced kind.
    /// </summary>
    private async Task<(string Folder, string Backups, IReadOnlyList<SyncedSave> Saves)?> PlaceAsync(GameDetails game, Profile profile, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(profile);
        var (emulator, _) = LaunchPlanner.Resolve(_library.Config, game);
        if (emulator is { RunFile: true })
        {
            return await PcPlaceAsync(game, profile, cancellationToken).ConfigureAwait(false);
        }

        if (SavesKind(emulator) is not { } kind || !Kinds.Contains(kind))
        {
            return null;
        }

        var (folder, backups) = Places(profile.Id, game.Key.SystemId);
        var (learned, records) = await _library.ReadAsync(
            c => (RommSaveStore.Learned(c, profile.Id, game.Key), RommSaveStore.Records(c, profile.Id, game.Key)), cancellationToken).ConfigureAwait(false);
        var romId = game.RommId is { } rom ? (int)rom : 0;
        var ids = await GameIdsAsync(game, emulator!, kind, romId, folder, learned, cancellationToken).ConfigureAwait(false);
        var saves = await Task.Run(
            () => WithRecorded(SyncedSaves.Of(kind, folder, game.RomPath, learned, ids.Switch, ids.Dolphin, ids.N3ds, ids.WiiU, ids.Vita, ids.Sigil), kind, game.RomPath, records, ids.Sigil)
                .Concat(AllStates(kind, LibretroCore(emulator), folder, game.RomPath, learned, records, ids.Ps2Serial)).ToList(),
            cancellationToken).ConfigureAwait(false);
        return (folder, backups, saves);
    }

    /// <summary>The rules' saves, and those the records name that they don't (a file gone since, a name from the server).</summary>
    private static List<SyncedSave> WithRecorded(IReadOnlyList<SyncedSave> saves, string kind, string romPath, IReadOnlyDictionary<string, StoredRecord> records, SigilGame? sigil)
    {
        var all = saves.ToList();
        foreach (var (slot, record) in records)
        {
            if (!all.Any(s => s.Slot == slot) && SyncedSaves.ForServer(kind, romPath, slot, record.LocalName, sigil) is { } recorded)
            {
                all.Add(recorded);
            }
        }

        return all;
    }

    /// <summary>The cards and folders the game wrote since its start, learned as its saves from now on; the target again when there were new ones.</summary>
    private async Task<Target> LearnAsync(Target target, DateTimeOffset since, CancellationToken cancellationToken)
    {
        var written = await Task.Run(() => SyncedSaves.Learn(target.Kind, target.Folder, since), cancellationToken).ConfigureAwait(false);
        var known = await _library.ReadAsync(c => RommSaveStore.Learned(c, target.Profile.Id, target.Game.Key), cancellationToken).ConfigureAwait(false);
        var fresh = written.Except(known, StringComparer.Ordinal).ToList();
        if (fresh.Count == 0)
        {
            return target;
        }

        await _library.WriteAsync(c =>
        {
            RommSaveStore.AddLearned(c, target.Profile.Id, target.Game.Key, fresh);
            return true;
        }, cancellationToken).ConfigureAwait(false);
        var learned = known.Concat(fresh).ToList();
        var switchGame = await TitleFromSessionAsync(target, learned).ConfigureAwait(false);
        var ps2Serial = await Ps2SerialFromSessionAsync(target, learned).ConfigureAwait(false);
        var n3ds = await N3dsFromSessionAsync(target, learned).ConfigureAwait(false);
        var wiiU = await WiiUFromSessionAsync(target, learned).ConfigureAwait(false);
        var sigil = await ConsoleFromSessionAsync(target, learned).ConfigureAwait(false);
        var saves = await Task.Run(
            () => SyncedSaves.Of(target.Kind, target.Folder, target.Game.RomPath, learned, switchGame, target.Dolphin, n3ds, wiiU, target.Vita, sigil), cancellationToken)
            .ConfigureAwait(false);
        return target with { Saves = saves, Learned = learned, Switch = switchGame, Ps2Serial = ps2Serial, N3ds = n3ds, WiiU = wiiU, Sigil = sigil };
    }

    /// <summary>The saves that are here, with their hashes, as a negotiation sends them; one past the limits, or that can't be read, is left out, and logged, its game's ROM in <c>Unread</c>.</summary>
    private (List<PresentSave> Saves, HashSet<int> Unread) Present(IEnumerable<Target> targets)
    {
        var present = new List<PresentSave>();
        var unread = new HashSet<int>();
        foreach (var target in targets)
        {
            foreach (var save in target.Saves)
            {
                try
                {
                    if (SaveFiles.Hash(target.Folder, save) is { } md5)
                    {
                        var (size, written) = SaveFiles.Stat(target.Folder, save);
                        present.Add(new PresentSave(target, save, new RommClientSave(target.RomId, save.Name, save.Slot, target.Kind, md5, written, size)));
                    }
                }
                catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
                {
                    _log.Write(Diagnostics.LogLevel.Warning, $"Saves: {ProblemOf(save.Name, e)}");
                    unread.Add(target.RomId);
                }
            }
        }

        return (present, unread);
    }

    /// <summary>
    /// Each save's and state's state, from its files and records (the server as it was at the last negotiation); a
    /// state too big to sync (R4), or another core's, is said so.
    /// </summary>
    private GameSaveStatus Status(Target target, IReadOnlyList<SyncedSave> states)
    {
        var slots = new List<SaveSlotStatus>();
        foreach (var save in WithRecorded(target.Saves, target.Kind, target.Game.RomPath, target.Records, target.Sigil).Concat(states))
        {
            target.Records.TryGetValue(save.Slot, out var record);
            if (TooBig(target.Folder, save) || IsAnotherCores(target, save))
            {
                slots.Add(new SaveSlotStatus(save.Slot, save.Name, SaveSyncState.NotSynced, null));
                continue;
            }

            string? here;
            try
            {
                here = SaveFiles.Hash(target.Folder, save);
            }
            catch (SaveFileException)
            {
                slots.Add(new SaveSlotStatus(save.Slot, save.Name, SaveSyncState.NotSynced, null));
                continue;
            }

            var server = record?.SeenServerMd5 ?? record?.ServerMd5;
            var state = SaveDecision.Decide(here, server, record?.Last) switch
            {
                SaveAction.Upload => SaveSyncState.ToSend,
                SaveAction.Download => SaveSyncState.ToFetch,
                SaveAction.Missing when ComesBack(save) => SaveSyncState.ToFetch,
                SaveAction.Conflict => SaveSyncState.Conflict,
                _ when here is null => SaveSyncState.NoSave,
                _ => SaveSyncState.UpToDate,
            };
            if (state != SaveSyncState.NoSave)
            {
                var at = record?.SyncedAt is { } ms ? DateTimeOffset.FromUnixTimeMilliseconds(ms) : (DateTimeOffset?)null;
                slots.Add(new SaveSlotStatus(save.Slot, save.Name, state, at));
            }
        }

        var overall = slots.Count == 0 ? SaveSyncState.NoSave : slots.Max(s => s.State);
        return new GameSaveStatus(overall, null, target.Account.Username, slots) { Note = target.SavesNote };
    }

    /// <summary>Whether <paramref name="save"/> is a state over <see cref="SyncedStates.MaxBytes"/>, which doesn't sync (R4).</summary>
    private static bool TooBig(string folder, SyncedSave save)
    {
        if (!SyncedStates.IsState(save.Slot))
        {
            return false;
        }

        var path = Path.Combine(folder, save.Paths[0]);
        return File.Exists(path) && new FileInfo(path).Length > SyncedStates.MaxBytes;
    }
}

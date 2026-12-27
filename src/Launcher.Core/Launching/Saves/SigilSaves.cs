using System.Collections.Concurrent;
using System.IO.Compression;
using System.Text.RegularExpressions;
using Launcher.Core.Platform;
using Launcher.Core.Scanning;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// A game whose save sigil translates (R12): a RetroArch game's, which each core keeps in a form of its own, or a PS3 or
/// Xbox 360 game's folders; RomM has it in sigil's.
/// </summary>
/// <param name="Platform">sigil's name for its system (<c>gb</c>, <c>gba</c>, <c>n64</c>, <c>nds</c>, <c>saturn</c>, <c>segacd</c>, <c>dreamcast</c>, <c>ps3</c>, <c>xbox360</c>).</param>
/// <param name="Layout">sigil's name for its core or emulator, which says what files it writes.</param>
/// <param name="RomPath">The file the emulator loads, whose name a RetroArch game's saves take.</param>
public sealed record SigilGame(string Platform, string Layout, string RomPath)
{
    /// <summary>The core's options that decide its files, by sigil's keys.</summary>
    public IReadOnlyDictionary<string, string> Options { get; init; } = new Dictionary<string, string>();

    /// <summary>The id a PS3 or Xbox 360 game's save folders, or a Dreamcast game's memory cards, are named by, when it's known.</summary>
    public string? SaveId { get; init; }

    /// <summary>The emulator's user whose saves they are (RPCS3's, or a Xenia profile's XUID); null when it has none yet.</summary>
    public string? User { get; init; }

    /// <summary>Its save is folders of a console's own, by its id and the emulator's user (SigilSaves.Consoles.cs).</summary>
    public bool HasFolders => Platform is SigilSaves.Ps3 or SigilSaves.Xbox360;

    /// <summary>Its save's files are named by its <see cref="SaveId"/>, so without it they can't be found.</summary>
    public bool NeedsId => HasFolders || Platform == SigilSaves.Dreamcast;

    /// <summary>Why the library can't be used, or null: its saves are then left alone, never sent in another form.</summary>
    public string? Problem { get; init; }

    /// <summary>
    /// Its saves, or some, are in one file for every game (the Mega-CD's RAM cart, Yaba Sanshiro's backup RAM), so what's
    /// whose has to be remembered.
    /// </summary>
    public bool SharesFile => Platform == SigilSaves.SegaCd || Layout == SigilSaves.YabaSanshiro;

    /// <summary>Whether its core's options decide its files.</summary>
    public bool HasOptions => Platform == SigilSaves.SegaCd || Layout == SigilSaves.Kronos;
}

/// <summary>A save as sigil gathers it: what goes to RomM, under which name, and its hashes.</summary>
/// <param name="ContentHash">The bytes' hash, as RomM gives it.</param>
/// <param name="Identity">The save's own fingerprint, which a clock that only ticked, or a part the game doesn't use, doesn't change.</param>
public sealed record SigilUnit(byte[] Bytes, string Name, string ContentHash, string Identity)
{
    /// <summary>What sigil remembers for the next call, on a file games share.</summary>
    internal byte[]? State { get; init; }

    /// <summary>The names of the shared file's saves that no game is known to own, those new or changed since the state it was given first.</summary>
    internal IReadOnlyList<string> Unowned { get; init; } = [];

    internal int UnownedChanged { get; init; }
}

/// <summary>A file games share as it was when a game started (<see cref="SigilSaves.AtLaunch"/>).</summary>
public sealed record SigilLaunch(byte[]? State, bool WasThere);

/// <summary>
/// The saves RomM's sigil translates (R12; docs/ARCHITECTURE.md A5 RomM, "As Batocera does"): Game Boy and Game Boy Color,
/// GBA, N64, DS, Saturn, Mega-CD (Genesis Plus GX) and Dreamcast (Flycast) games on RetroArch, as Batocera translates them, so a save also
/// passes from one core to another.
/// Odyssey decides what syncs and keeps the copies; sigil only turns a core's files into RomM's form and back. N64 and
/// GBA saves go up as the core's own <c>.srm</c>, which every version of sigil reads, Batocera's older one too. sigil is
/// told of the game's own files and the one its core shares between games, if any, and of no other. Does file I/O.
/// </summary>
public static partial class SigilSaves
{
    internal const string SegaCd = "segacd";
    private const string GameBoy = "gb";
    private const string GameBoyColor = "gbc";
    private const string GameBoyAdvance = "gba";
    private const string N64 = "n64";
    private const string Saturn = "saturn";
    private const string Ds = "nds";

    internal const string Kronos = "kronos";
    internal const string YabaSanshiro = "yabasanshiro";
    private const string BeetleSaturn = "mednafen_saturn";
    private const string Yabause = "yabause";
    private const string MelonDs = "melonds";
    private const string DeSmuMe = "desmume";

    /// <summary>Yaba Sanshiro's backup RAM, every game's.</summary>
    private const string YabaSanshiroFile = "yabasanshiro/backup.bin";

    /// <summary>Kronos's files of a game, before its name.</summary>
    private const string KronosFolder = "kronos/saturn/";

    private static readonly string[] KronosCarts = ["512K", "1M", "2M", "4M"];

    /// <summary>The folder beside a profile's systems for what sigil remembers of files games share.</summary>
    public const string FolderName = ".odyssey-sigil";

    private const string ClockFile = ".rtc";

    /// <summary>sigil's name for a cart's saves alone, which its bytes don't say, so its older version refuses them outside a zip.</summary>
    private const string CartRam = "cart.ram";

    /// <summary>From this size on, a GBA file may be padded: only the ROM says which chip it holds.</summary>
    private const long PaddedGba = 128 * 1024;

    /// <summary>The N64 cores' <c>.srm</c>, whole.</summary>
    private const int N64File = 0x48800;

    /// <summary>The smallest a cartridge's save is kept in (MBC2's, packed), which every other's size is a multiple of.</summary>
    private const int SmallestChip = 256;

    /// <summary>The systems whose saves are translated, by the launcher's ids.</summary>
    private static readonly Dictionary<string, string> Platforms = new(StringComparer.Ordinal)
    {
        ["gb"] = GameBoy, ["sgb"] = GameBoy, ["gbc"] = GameBoyColor, ["gba"] = GameBoyAdvance, ["n64"] = N64, ["nds"] = Ds, ["saturn"] = Saturn, ["megacd"] = SegaCd, ["segacd"] = SegaCd,
        ["dreamcast"] = Dreamcast,
    };

    /// <summary>The cores covered on the systems where another core's files are left as they are, by sigil's name for them.</summary>
    private static readonly Dictionary<string, Dictionary<string, string>> Cores = new(StringComparer.Ordinal)
    {
        [N64] = new(StringComparer.OrdinalIgnoreCase)
        {
            ["mupen64plus_next"] = "mupen64plus_next", ["mupen64plus_next_gles3"] = "mupen64plus_next", ["parallel_n64"] = "parallel_n64",
        },
        [Saturn] = new(StringComparer.OrdinalIgnoreCase)
        {
            ["mednafen_saturn"] = BeetleSaturn, ["mednafen_saturn_hw"] = BeetleSaturn, [Kronos] = Kronos, [Yabause] = Yabause, [YabaSanshiro] = YabaSanshiro,
        },

        // DeSmuME 2015's .dsv is DeSmuME's (both cores' mc.cpp). Not SkyEmu's, 8 MB whatever the game's, nor NooDS's, whose files weren't checked.
        [Ds] = new(StringComparer.OrdinalIgnoreCase) { ["melondsds"] = "melondsds", [MelonDs] = MelonDs, [DeSmuMe] = DeSmuMe, ["desmume2015"] = DeSmuMe },
        [SegaCd] = new(StringComparer.OrdinalIgnoreCase) { ["genesis_plus_gx"] = "genesis_plus_gx", ["genesis_plus_gx_wide"] = "genesis_plus_gx" },
        [Dreamcast] = new(StringComparer.OrdinalIgnoreCase) { ["flycast"] = "flycast" },
    };

    /// <summary>The Game Boy's and GBA's cores whose saves sigil knows the forms of; any other's is read by that core alone.</summary>
    private static readonly Dictionary<string, string[]> HandheldCores = new(StringComparer.Ordinal)
    {
        [GameBoy] = ["gambatte", "mgba", "sameboy", "gearboy", "tgbdual", "vbam"],
        [GameBoyColor] = ["gambatte", "mgba", "sameboy", "gearboy", "tgbdual", "vbam"],
        [GameBoyAdvance] = ["mgba", "vbam", "vba_next", "gpsp"],
    };

    /// <summary>What the member names of sigil's units say a save alone in its file is (its docs/sync.md): not a core's own file.</summary>
    private static readonly HashSet<string> Members =
        new(StringComparer.OrdinalIgnoreCase) { "eeprom", "sram", "flash", "pak1", "pak2", "pak3", "pak4", "backup.ram", CartRam };

    private static readonly string[] CartSizes = ["128Kbit", "256Kbit", "512Kbit", "1Mbit", "2Mbit", "4Mbit"];

    /// <summary>Genesis Plus GX's shared backup RAM, a file a region: a game of that name would write over it.</summary>
    private static readonly string[] SharedBackupRam = ["scd_U", "scd_E", "scd_J"];

    /// <summary>What each game's file says, for this run: a ROM is read once.</summary>
    private static readonly ConcurrentDictionary<string, RomFacts> Facts = new(StringComparer.Ordinal);

    /// <summary>What a ROM or disc says of its saves: the cartridge's features (null when it doesn't say), and its discs' ids.</summary>
    private sealed record RomFacts(uint? Features, IReadOnlyList<string> Ids);

    /// <summary>Tells the library's folder, for a run from Godot's editor alone, before its first use.</summary>
    public static void UseEditorFolder(string folder) => SigilNativeMethods.EditorFolder = folder;

    /// <summary>Why the library can't be used on this computer, or null.</summary>
    public static string? Problem() => SigilNativeMethods.Load();

    /// <summary>The game as sigil knows it, or null when its saves aren't translated: another system, or another core's files.</summary>
    public static SigilGame? Game(string systemId, string? core, string romPath)
    {
        if (core is null || !Platforms.TryGetValue(systemId, out var platform))
        {
            return null;
        }

        var layout = Cores.TryGetValue(platform, out var known) ? known.GetValueOrDefault(core) : core.ToLowerInvariant();
        return layout is null ? null : new SigilGame(platform, layout, FolderGame.LaunchTarget(romPath));
    }

    /// <summary>Whether <paramref name="serverName"/> is one of sigil's own names, which written as a core's file would break its save.</summary>
    public static bool IsMember(string serverName) => Members.Contains(SyncedSaves.WithoutTimeTag(serverName));

    /// <summary>Whether a save <paramref name="core"/> wrote can be the game's here: sigil knows both cores' forms, and turns one into the other.</summary>
    public static bool Reads(SigilGame game, string core)
    {
        ArgumentNullException.ThrowIfNull(game);
        return Cores.TryGetValue(game.Platform, out var known)
            ? known.ContainsKey(core)
            : HandheldCores[game.Platform] is var cores && cores.Contains(game.Layout, StringComparer.OrdinalIgnoreCase) && cores.Contains(core, StringComparer.OrdinalIgnoreCase);
    }

    /// <summary>The game's save, in the one slot Batocera reads.</summary>
    internal static SyncedSave Save(SigilGame game)
    {
        if (game.HasFolders)
        {
            return new SyncedSave(SyncedSaves.Autosave, game.SaveId + ".zip", [], Zipped: true) { Sigil = game };
        }

        var name = game.Platform == Dreamcast ? VmuFile(game.SaveId ?? Stem(game), "A1") : Stem(game) + (game.Platform == SegaCd ? ".brm" : ".srm");
        return new SyncedSave(SyncedSaves.Autosave, name, [name], Zipped: false) { Sigil = game };
    }

    /// <summary>Whether a core's file of the game, by its suffix, is part of its save, so it has no slot of its own.</summary>
    internal static bool Holds(SigilGame game, string suffix) =>
        suffix is "srm" or "rtc" || (game.Platform == Dreamcast && IsVmu("x." + suffix)) || (game.Platform == Saturn && suffix is "bkr" or "bcr") || (game.Platform == Ds && suffix is "sav" or "dsv") || (game.Platform == SegaCd && suffix == "brm");

    /// <summary>The game's save as sigil gathers it, or null when it has none here (a blank one, or a card with no save of the game).</summary>
    /// <exception cref="SaveFileException">The library, the game's file or its save can't be read.</exception>
    public static SigilUnit? Collect(string folder, SyncedSave save)
    {
        var game = Ready(save);
        var files = Files(folder, game);
        return files.Count == 0 || Gather(folder, game, files, ReadState(folder, game)) is not { Bytes.Length: > 0, Identity.Length: > 0 } unit ? null : unit;
    }

    /// <summary>
    /// The save as it travels, and its name on RomM: sigil's unit, but in a form Batocera's older sigil reads too. An
    /// N64's or GBA game's <c>.srm</c> goes as it is, and a cart's saves alone, or those of a memory card other than the
    /// first, in a zip. Null when there's none.
    /// </summary>
    /// <exception cref="SaveFileException">As <see cref="Collect"/>.</exception>
    public static SigilUnit? Read(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        if (Collect(folder, save) is not { } unit)
        {
            return null;
        }

        var game = save.Sigil!;
        if (game.Platform is N64 or GameBoyAdvance)
        {
            var bytes = File.ReadAllBytes(Path.Combine(folder, save.Name));
            return unit with { Bytes = bytes, Name = save.Name, ContentHash = SaveFiles.HashOf(bytes, zipped: false) };
        }

        KeepState(folder, game, unit.State);
        if (unit.Name == CartRam || (IsVmu(unit.Name) && unit.Name != FirstVmu))
        {
            unit = unit with { Bytes = InZip(unit.Name, unit.Bytes), Name = Stem(game) + ".zip" };
        }

        return unit with { ContentHash = SaveFiles.HashOf(unit.Bytes, zipped: false) };
    }

    private static byte[] InZip(string name, byte[] bytes)
    {
        using var file = new MemoryStream();
        using (var zip = new ZipArchive(file, ZipArchiveMode.Create, leaveOpen: true))
        {
            using var entry = zip.CreateEntry(name, CompressionLevel.Optimal).Open();
            entry.Write(bytes);
        }

        return file.ToArray();
    }

    /// <summary>The hashes RomM may have for the very save that's here: sigil's unit's, and the bytes' Odyssey sends.</summary>
    /// <exception cref="SaveFileException">As <see cref="Collect"/>.</exception>
    public static IReadOnlyList<string> Hashes(string folder, SyncedSave save) =>
        Collect(folder, save) is { } unit && Read(folder, save) is { } sent ? [unit.ContentHash, sent.ContentHash] : [];

    /// <summary>The size of the save's files here and when they were last written: the game's own, or the shared one when it has none.</summary>
    public static (long Size, DateTimeOffset Written) Stat(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        var files = Files(folder, save.Sigil!);
        var own = files.Where(f => !IsShared(f)).ToList();
        var infos = (own.Count > 0 ? own : files).Select(f => new FileInfo(Path.Combine(folder, f))).ToList();
        return infos.Count == 0 ? (0, DateTimeOffset.UnixEpoch) : (infos.Sum(f => f.Length), infos.Max(f => f.LastWriteTimeUtc));
    }

    /// <summary>
    /// Puts a save from RomM, in any form sigil reads, into the core's own files, then gathers them again: when that isn't
    /// the save that came, every file goes back as it was. A shared file is kept whole among the copies first, and only
    /// the game's saves in it are replaced.
    /// </summary>
    /// <param name="storedName">The name RomM has it under, which places a save its bytes don't (<c>cart.ram</c>, <c>pak2</c>).</param>
    /// <exception cref="SaveFileException">It isn't a save sigil can read or place; nothing here is changed.</exception>
    public static void Restore(string folder, SyncedSave save, byte[] bytes, string? storedName)
    {
        ArgumentNullException.ThrowIfNull(bytes);
        var game = Ready(save);
        CheckArrived(game, save, bytes);
        Directory.CreateDirectory(folder);
        var files = Files(folder, game);
        var held = files.ToDictionary(f => f, f => (Bytes: File.ReadAllBytes(Path.Combine(folder, f)), Written: File.GetLastWriteTimeUtc(Path.Combine(folder, f))), StringComparer.Ordinal);
        KeepShared(folder, held.Where(h => IsShared(h.Key)).Select(h => (h.Key, h.Value.Bytes)));
        var arrived = Arrived(folder, game, bytes);

        // The shared file as it is now, or sigil refuses it as changed since this game's last sync, by another game.
        var state = game.SharesFile && files.Count > 0 ? Gather(folder, game, files, ReadState(folder, game))?.State : null;
        try
        {
            var (identity, single, after) = Put(folder, game, files, arrived, state, bytes, storedName);
            CheckCartridge(folder, game, save);
            var now = Gather(folder, game, Files(folder, game), after, arrived);

            // An N64 save of one kind leaves the other kinds here as they are, so the game's may hold more than came.
            if ((now?.Identity ?? string.Empty) != identity && !(game.Platform == N64 && single && now is not null))
            {
                throw new SaveFileException($"{save.Name} from the server didn't come out as the same save, so it wasn't used.");
            }

            KeepState(folder, game, after);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            PutBack(folder, game, held);
            throw;
        }
    }

    /// <summary>A shared file as the game starts, for <see cref="Claim"/>; null for a game with none.</summary>
    /// <exception cref="SaveFileException">As <see cref="Collect"/>.</exception>
    public static SigilLaunch? AtLaunch(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        if (save.Sigil is not { SharesFile: true })
        {
            return null;
        }

        var game = Ready(save);
        var files = Files(folder, game);
        return new SigilLaunch(files.Count == 0 ? null : Gather(folder, game, files, ReadState(folder, game))?.State, files.Any(IsShared));
    }

    /// <summary>
    /// After a game, the shared file's saves that no game is known to own and that were written since it started are its
    /// own from now on, as on Batocera. A file that wasn't there when it started is all the game's. Their names.
    /// </summary>
    /// <exception cref="SaveFileException">As <see cref="Collect"/>.</exception>
    public static IReadOnlyList<string> Claim(string folder, SyncedSave save, SigilLaunch launch)
    {
        ArgumentNullException.ThrowIfNull(launch);
        var game = Ready(save);
        var files = Files(folder, game);
        if (files.Count == 0 || Gather(folder, game, files, launch.State ?? ReadState(folder, game)) is not { } unit)
        {
            return [];
        }

        List<string> names = [.. launch.WasThere ? unit.Unowned.Take(unit.UnownedChanged) : unit.Unowned];
        if (names.Count > 0)
        {
            var file = StatePath(folder, game, ".claimed");
            Directory.CreateDirectory(Path.GetDirectoryName(file)!);
            File.WriteAllLines(file, Claimed(folder, game).Union(names, StringComparer.Ordinal));
        }

        return names;
    }

    /// <summary>A kept copy's extension, which says what a save its bytes don't place is (<c>.cart_ram</c>, <c>.pak2</c>): <see cref="NameOfKept"/>.</summary>
    internal static string KeptExtension(string storedName)
    {
        var name = SyncedSaves.WithoutTimeTag(storedName);
        return Members.Contains(name) ? "." + name.Replace('.', '_').ToLowerInvariant()
            : IsVmu(name) ? "." + Path.GetFileNameWithoutExtension(name).ToLowerInvariant()
            : ProjectPak().Match(name) is { Success: true } pak ? ".pak" + pak.Groups[1].Value
            : name.EndsWith("_cart.brm", StringComparison.OrdinalIgnoreCase) ? ".cart_ram"
            : Path.GetExtension(name);
    }

    /// <summary>The name a kept copy was stored under, as far as it matters to sigil.</summary>
    internal static string NameOfKept(string path)
    {
        var extension = Path.GetExtension(path);
        var member = extension.TrimStart('.').Replace('_', '.');
        return Members.Contains(member) ? member
            : extension.StartsWith(".vmu_", StringComparison.Ordinal) ? $"vmu_{extension[5..].ToUpperInvariant()}.bin"
            : "save" + extension;
    }

    /// <summary>The game, once the library can be used and its name isn't a file's that other games share.</summary>
    private static SigilGame Ready(SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        var game = save.Sigil ?? throw new ArgumentException($"{save.Name} isn't a save sigil translates.", nameof(save));
        return (game.Problem ?? Problem()) is { } problem ? throw new SaveFileException($"{save.Name} can't be synced: {problem}.")
            : game.Platform == SegaCd && SharedBackupRam.Contains(Stem(game), StringComparer.OrdinalIgnoreCase)
                ? throw new SaveFileException($"{save.Name} can't be synced: it's also the backup RAM that Genesis Plus GX shares between games. Rename the game's file.")
            : game;
    }

    private static string Stem(SigilGame game) => Path.GetFileNameWithoutExtension(game.RomPath);

    /// <summary>The files here that sigil is told of, relative to the folder with '/': the core's of the game, and the one it shares between games. Never <c>scd_*.brm</c>.</summary>
    private static List<string> Files(string folder, SigilGame game)
    {
        if (game.HasFolders)
        {
            return ConsoleFiles(folder, game);
        }

        var stem = Stem(game);
        IEnumerable<string> names = game.Platform switch
        {
            GameBoy or GameBoyColor => [stem + ".srm", stem + ClockFile],
            Saturn => game.Layout switch
            {
                Kronos => [$"{KronosFolder}{stem}.ram", .. KronosCarts.Select(s => $"{KronosFolder}{stem}-ext{s}.ram"), stem + ".bkr", stem + ".bcr"],
                YabaSanshiro => [YabaSanshiroFile],
                Yabause => [stem + ".srm"],
                _ => [stem + ".srm", stem + ".bkr", stem + ".bcr"],
            },
            Dreamcast => VmuFiles(game),
            Ds => [stem + (game.Layout switch { MelonDs => ".sav", DeSmuMe => ".dsv", _ => ".srm" })],
            SegaCd => [stem + ".brm", .. CartSizes.Select(s => $"{stem}_{s}_cart.brm"), .. CartSizes.Select(s => s + "_cart.brm")],
            _ => [stem + ".srm"],
        };
        return [.. names.Where(n => File.Exists(Path.Combine(folder, n)))];
    }

    private static bool IsShared(string file) => file == YabaSanshiroFile || CartSizes.Any(s => file == s + "_cart.brm");

    /// <summary>The core's options for sigil. Beetle Saturn before 2026-05-26 keeps its save in <c>.bkr</c>, as a file on its own shows.</summary>
    private static Dictionary<string, string> OptionsOf(SigilGame game, List<string> files)
    {
        var options = new Dictionary<string, string>(game.Options, StringComparer.Ordinal);
        if (game.Layout == BeetleSaturn && files.Contains(Stem(game) + ".bkr") && !files.Contains(Stem(game) + ".srm"))
        {
            options["beetle_saturn_save_method"] = "mednafen";
        }

        if (game.Platform == SegaCd)
        {
            options["genesis_plus_gx_system_bram"] = "per game";
        }
        else if (game.Platform == Dreamcast)
        {
            options[ProfileSaves.FlycastCards] = ProfileSaves.FlycastOwnCards;
        }

        return options;
    }

    /// <summary>
    /// The cartridge's features: from its ROM, or, for one sigil can't open (a <c>.7z</c>), a clock when a clock came
    /// with its save. A GBA ROM is only read when it makes a difference, as all of it is.
    /// </summary>
    private static uint Features(string folder, SigilGame game, bool arriving, bool clockArrived)
    {
        if (game.Platform is not (GameBoy or GameBoyColor or GameBoyAdvance))
        {
            return 0;
        }

        if (game.Platform == GameBoyAdvance && !arriving && new FileInfo(Path.Combine(folder, Stem(game) + ".srm")) is { Exists: true, Length: < PaddedGba })
        {
            return 0;
        }

        return FactsOf(game).Features
            ?? (game.Platform != GameBoyAdvance && (clockArrived || File.Exists(Path.Combine(folder, Stem(game) + ClockFile))) ? SigilNativeMethods.FeatureClock : 0);
    }

    /// <summary>
    /// What sigil lets through in a zip that no client sends: a file in a folder, whose name it takes the end of, more
    /// than a save holds, and a cut-off N64 <c>.srm</c>, whose missing part it takes as unused.
    /// </summary>
    /// <exception cref="SaveFileException">The zip has one, or can't be read.</exception>
    private static void CheckArrived(SigilGame game, SyncedSave save, byte[] bytes)
    {
        if (!SaveFiles.IsZip(bytes))
        {
            return;
        }

        try
        {
            using var zip = new ZipArchive(new MemoryStream(bytes), ZipArchiveMode.Read);
            // A console's folders are what its zip holds: sigil itself refuses one with a file outside the game's.
            if (game.HasFolders ? zip.Entries.Sum(e => e.Length) <= SaveFiles.MaxTotalBytes
                : zip.Entries.All(e => e.FullName == e.Name && (game.Platform != N64 || !e.Name.EndsWith(".srm", StringComparison.OrdinalIgnoreCase) || e.Length >= N64File))
                && zip.Entries.Sum(e => e.Length) <= SaveFiles.MaxFileBytes)
            {
                return;
            }
        }
        catch (InvalidDataException)
        {
        }

        throw new SaveFileException($"The server's {save.Name} is a zip that isn't the game's save, so it wasn't used.");
    }

    /// <summary>A Game Boy's or GBA's save just written is the size of a chip's: sigil takes any length for one.</summary>
    /// <exception cref="SaveFileException">It isn't.</exception>
    private static void CheckCartridge(string folder, SigilGame game, SyncedSave save)
    {
        if (game.Platform is not (GameBoy or GameBoyColor or GameBoyAdvance))
        {
            return;
        }

        var file = new FileInfo(Path.Combine(folder, save.Name));
        if (!file.Exists || file.Length == 0 || file.Length % SmallestChip != 0)
        {
            throw new SaveFileException($"The server's {save.Name} isn't the size of a cartridge's save, so it wasn't used.");
        }
    }

    /// <summary>What's known of a save about to be put in place, which decides how the core's files are read.</summary>
    private static uint Arrived(string folder, SigilGame game, byte[] bytes) =>
        Features(folder, game, arriving: true, clockArrived: SaveFiles.IsZip(bytes));

    private static RomFacts FactsOf(SigilGame game)
    {
        if (Facts.TryGetValue(game.RomPath, out var known))
        {
            return known;
        }

        // A drive that isn't connected, or fails: read without its ROM, the save could be taken for a changed one, and
        // without its disc's id a game's saves in a shared file for gone. One that opens but sigil can't read (a .7z, a
        // playlist of .ccd discs) has no id at any time, which is no reason to wait.
        try
        {
            using var file = File.OpenRead(game.RomPath);
            file.ReadByte();
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new SaveFileException($"{Path.GetFileName(game.RomPath)} can't be read now, so its save waits for the next sync.");
        }

        return Facts[game.RomPath] = ReadFacts(game);
    }

    private static void PutBack(string folder, SigilGame game, Dictionary<string, (byte[] Bytes, DateTime Written)> held)
    {
        foreach (var file in Files(folder, game).Where(f => !held.ContainsKey(f)))
        {
            File.Delete(Path.Combine(folder, file));
        }

        foreach (var (file, (bytes, written)) in held)
        {
            var path = Path.Combine(folder, file);
            if (!File.Exists(path) || !File.ReadAllBytes(path).AsSpan().SequenceEqual(bytes))
            {
                SaveFiles.Replace(path, bytes, written);
            }
        }
    }

    /// <summary>A copy of each shared file, whole, among the profile's kept copies, as it holds other games' saves too.</summary>
    private static void KeepShared(string folder, IEnumerable<(string Name, byte[] Bytes)> files)
    {
        foreach (var (path, bytes) in files)
        {
            var name = Path.GetFileName(path);
            SaveBackups.Keep(Path.Combine(Path.GetDirectoryName(folder)!, SaveBackups.FolderName), Path.GetFileName(folder), new SyncedSave(string.Empty, name, [name], Zipped: false),
                bytes, SaveFiles.Md5(bytes), KeptFrom.Here, DateTimeOffset.UtcNow);
        }
    }

    /// <summary>What sigil remembers for the game, beside the profile's systems' folders so it moves with the saves.</summary>
    private static string StatePath(string folder, SigilGame game, string suffix) =>
        Path.Combine(Path.GetDirectoryName(folder)!, FolderName, Path.GetFileName(folder), Stem(game) + suffix);

    private static byte[]? ReadState(string folder, SigilGame game) =>
        game.SharesFile && StatePath(folder, game, ".state") is var file && File.Exists(file) ? File.ReadAllBytes(file) : null;

    private static void KeepState(string folder, SigilGame game, byte[]? state)
    {
        if (game.SharesFile && state is { Length: > 0 })
        {
            SaveFiles.Replace(StatePath(folder, game, ".state"), state, null);
        }
    }

    private static string[] Claimed(string folder, SigilGame game) =>
        game.SharesFile && StatePath(folder, game, ".claimed") is var file && File.Exists(file) ? File.ReadAllLines(file) : [];

    /// <summary>Project64's file for a controller pak, which an older sigil gave a lone one.</summary>
    [GeneratedRegex(@"_Cont_([1-4])\.mpk$", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase)]
    private static partial Regex ProjectPak();
}

using System.Text.RegularExpressions;
using Launcher.Core.Launching.Controllers;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// An emulator's storage that a profile gets its own of (A5 Profiles): where the emulator keeps it now, where the
/// profile's is, and which of its files are saves (a path relative to it, with '/'). A file storage (xemu's hard-disk
/// image) is copied whole: its saves can't be told apart.
/// </summary>
public sealed record Storage(string Current, string Profile, Func<string, bool> IsSave);

public static partial class ProfileSaves
{
    /// <summary>The name of a profile's copy of xemu's hard-disk image.</summary>
    public const string XemuImage = "xbox_hdd.qcow2";

    /// <summary>In a profile's system folder once the emulator's non-save files have been copied into it.</summary>
    public const string SeededMarker = ".odyssey-seeded";

    private static readonly Regex Vita3KSave = new("^ux0/user/[^/]+/savedata/", RegexOptions.CultureInvariant);
    private static readonly Regex AzaharSave = new("^Nintendo 3DS/[^/]+/[^/]+/(title/[^/]+/[^/]+/data|extdata)/", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase);
    private static readonly Regex Rpcs3Save = new("^home/[^/]+/(savedata|trophy)/", RegexOptions.CultureInvariant);
    private static readonly Regex CemuSave = new("^usr/save/[0-9a-fA-F]{8}/[0-9a-fA-F]{8}/user/", RegexOptions.CultureInvariant);
    private static readonly Regex XeniaSave = new("^(?!0{16}/)[0-9a-fA-F]{16}/", RegexOptions.CultureInvariant);

    /// <summary>The storage a profile gets its own of for <paramref name="kind"/>; none for the kinds that only move save folders.</summary>
    public static IReadOnlyList<Storage> Storages(string kind, SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var folder = context.Folder;
        return kind switch
        {
            Eden =>
            [
                new(EdenFolder(context, "nand"), Path.Combine(folder, "nand"), p => p.StartsWith("user/save/", StringComparison.Ordinal)),
                new(EdenFolder(context, "sdmc"), Path.Combine(folder, "sdmc"), _ => false),
            ],
            Ppsspp => [new(PpssppPspFolder(PpssppMemstick(context)), PpssppPspFolder(folder),
                p => p.StartsWith("SAVEDATA/", StringComparison.Ordinal) || p.StartsWith("PPSSPP_STATE/", StringComparison.Ordinal))],
            Azahar =>
            [
                new(AzaharFolder(context, "nand"), Path.Combine(folder, "nand"), _ => false),
                new(AzaharFolder(context, "sdmc"), Path.Combine(folder, "sdmc"), AzaharSave.IsMatch),
            ],
            Vita3K when !Vita3KPortable(context) => [new(Vita3KStorage(context), folder, Vita3KSave.IsMatch)],
            Rpcs3 => [new(Rpcs3Hdd0(context), Path.Combine(folder, "dev_hdd0"), Rpcs3Save.IsMatch)],
            Cemu => [new(CemuMlc(context), Path.Combine(folder, "mlc01"), CemuSave.IsMatch)],
            Xemu => [new(XemuImageNow(context), Path.Combine(folder, XemuImage), _ => false)],
            Xenia => [new(XeniaContent(context), Path.Combine(folder, "content"), XeniaSave.IsMatch)],
            _ => [],
        };
    }

    /// <summary>
    /// The first time a profile uses this system, copies the emulator's storage into the profile's but for its saves,
    /// never replacing a file: the firmware, the installed games and updates, or the settings it needs. Never from inside
    /// the save root (another profile's, left in the config by a launch that never ended). Runs before the config is
    /// written, so it reads where the emulator keeps it now.
    /// </summary>
    private static void Seed(string kind, SaveContext context)
    {
        var marker = Path.Combine(context.Folder, SeededMarker);
        var storages = Storages(kind, context);
        if (storages.Count == 0 || File.Exists(marker))
        {
            return;
        }

        var root = Path.GetFullPath(SaveRootOf(context)) + Path.DirectorySeparatorChar;
        foreach (var storage in storages)
        {
            if (storage.Current.Length == 0 || Path.GetFullPath(storage.Current).StartsWith(root, StringComparison.OrdinalIgnoreCase))
            {
                continue;
            }

            if (File.Exists(storage.Current) && !File.Exists(storage.Profile))
            {
                File.Copy(storage.Current, storage.Profile);
            }

            foreach (var (from, to) in Files(storage, save: false))
            {
                Directory.CreateDirectory(Path.GetDirectoryName(to)!);
                File.Copy(from, to);
            }
        }

        File.WriteAllText(marker, "Odyssey Launcher copied the emulator's files that aren't saves into this folder.\n");
    }

    /// <summary>The files of a folder storage that are saves (or aren't), each with where it goes in the profile's, if it isn't there yet.</summary>
    internal static IEnumerable<(string From, string To)> Files(Storage storage, bool save)
    {
        if (storage.Current.Length == 0 || !Directory.Exists(storage.Current))
        {
            yield break;
        }

        foreach (var file in Directory.EnumerateFiles(storage.Current, "*", SearchOption.AllDirectories))
        {
            var relative = Path.GetRelativePath(storage.Current, file);
            var target = Path.Combine(storage.Profile, relative);
            if (storage.IsSave(relative.Replace('\\', '/')) == save && !File.Exists(target))
            {
                yield return (file, target);
            }
        }
    }

    /// <summary>
    /// The NAND or SD card (<paramref name="which"/>: <c>nand</c> or <c>sdmc</c>) Eden uses now: its
    /// <c>_directory</c> when it isn't the default, else its default, beside the program when it's portable (a
    /// <c>user</c> folder), else the roaming folder (Windows) or <c>$XDG_DATA_HOME</c> (Linux).
    /// </summary>
    internal static string EdenFolder(SaveContext context, string which)
    {
        var file = EdenControllers.ConfigFile(context.Executable, context.WorkingDirectory, context.ApplicationData);
        var ini = IniText.Load(file);
        if (ini.Get(DataStorage, which + @"_directory\default") == "false" && ini.Get(DataStorage, which + "_directory") is { Length: > 0 } set)
        {
            return Path.GetFullPath(set);
        }

        return Path.Combine(EdenHome(context), which);
    }

    /// <summary>
    /// Eden's own folder, where its NAND, SD card and keys are by default: its <c>user</c> folder when it's portable,
    /// else <c>eden</c> in the roaming folder (Windows) or <c>$XDG_DATA_HOME</c> (Linux).
    /// </summary>
    internal static string EdenHome(SaveContext context)
    {
        var file = EdenControllers.ConfigFile(context.Executable, context.WorkingDirectory, context.ApplicationData);
        var portable = Path.GetDirectoryName(Path.GetDirectoryName(file)!)!;
        return Path.GetFileName(portable) == "user" ? portable
            : OperatingSystem.IsWindows() ? Path.Combine(context.ApplicationData, "eden")
            : Path.Combine(context.LocalApplicationData, "eden");
    }

    /// <summary>
    /// The <c>prod.keys</c> Eden reads (<c>keys</c> in its own folder: a profile's NAND doesn't move it), whose header
    /// key a Switch game's title id is read with (<see cref="TitleId.SwitchFromFile"/>).
    /// </summary>
    public static string EdenKeysFile(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        return Path.Combine(EdenHome(context), "keys", "prod.keys");
    }

    /// <summary>
    /// Whether Dolphin's memory card A is a raw card (<c>[Core] SlotA = 1</c>, every game's saves in one file) rather than a
    /// GCI folder (8, Dolphin's default since 2017), whose saves sync (R7). Its <c>Dolphin.ini</c>: RetroArch's core's in
    /// the profile's system folder (the core keeps Dolphin's User folder in RetroArch's save folder: <c>User/Config</c>);
    /// standalone Dolphin's in <see cref="DolphinConfigFolder"/>. Reads the file.
    /// </summary>
    internal static bool DolphinRawCard(SaveContext context, bool core)
    {
        ArgumentNullException.ThrowIfNull(context);
        var folder = core ? Path.Combine(context.Folder, "User", "Config") : DolphinConfigFolder(context);
        return IniText.Load(Path.Combine(folder, "Dolphin.ini")).Get("Core", "SlotA")?.Trim() == "1";
    }

    /// <summary>
    /// Standalone Dolphin's folder of settings: its User folder's <c>Config</c> (beside it when it's portable; on Windows,
    /// <see cref="DolphinWindowsUser"/>), else on Linux <c>~/.dolphin-emu/Config</c> when that's there, else
    /// <c>dolphin-emu</c> in the config folder, Flathub's sandbox's for its Dolphin (Dolphin's XDG layout).
    /// </summary>
    internal static string DolphinConfigFolder(SaveContext context)
    {
        const string Flatpak = "org.DolphinEmu.dolphin-emu";
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        var legacy = Path.Combine(context.HomeDir, ".dolphin-emu");
        return File.Exists(Path.Combine(program, "portable.txt")) ? Path.Combine(program, "User", "Config")
            : OperatingSystem.IsWindows() ? Path.Combine(DolphinWindowsUser(context), "Config")
            : Path.GetFileName(context.Executable) == Flatpak ? Path.Combine(context.HomeDir, ".var", "app", Flatpak, "config", "dolphin-emu")
            : Directory.Exists(legacy) ? Path.Combine(legacy, "Config")
            : Path.Combine(context.ApplicationData, "dolphin-emu");
    }

    /// <summary>Dolphin's User folder on Windows: Documents' "Dolphin Emulator" when it's there (older installs), else the roaming one.</summary>
    internal static string DolphinWindowsUser(SaveContext context)
    {
        var documents = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Dolphin Emulator");
        return Directory.Exists(documents) ? documents : Path.Combine(context.ApplicationData, "Dolphin Emulator");
    }

    /// <summary>Azahar's <c>qt-config.ini</c>: in a <c>user</c> folder beside it when it's portable, else <c>Azahar/config</c> (Windows) or <c>azahar-emu</c> (Linux) in the config folder.</summary>
    internal static string AzaharConfig(SaveContext context)
    {
        var portable = Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "user");
        return Directory.Exists(portable) ? Path.Combine(portable, "config", "qt-config.ini")
            : OperatingSystem.IsWindows() ? Path.Combine(context.ApplicationData, "Azahar", "config", "qt-config.ini")
            : Path.Combine(context.ApplicationData, "azahar-emu", "qt-config.ini");
    }

    /// <summary>
    /// Whether RetroArch's Azahar core keeps its user folder in Azahar's own (its option
    /// <c>citra_use_libretro_save_path</c> at <c>Azahar Default</c>: core_settings.cpp) instead of RetroArch's save
    /// folder, which is the profile's (R8): read from the core options file RetroArch would read for the game
    /// (<see cref="RetroArchCoreOptionsSource"/>, by the core's name, <c>Azahar</c>). Its default is RetroArch's.
    /// </summary>
    internal static bool AzaharCoreOwnFolder(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var options = RetroArchCoreOptionsSource(context, "Azahar", Path.Combine(context.DataDir, "profiles"));
        return ExistingSaves.ReadKeys(options, '=').GetValueOrDefault("citra_use_libretro_save_path") == "Azahar Default";
    }

    /// <summary>Azahar's NAND or SD card now: its custom folder when <c>use_custom_storage</c> is on, else beside its config's folder.</summary>
    private static string AzaharFolder(SaveContext context, string which)
    {
        var config = AzaharConfig(context);
        var ini = IniText.Load(config);
        if (ini.Get(DataStorage, "use_custom_storage") == "true" && ini.Get(DataStorage, which + "_directory") is { Length: > 0 } set)
        {
            return Path.GetFullPath(set.Replace(@"\\", @"\", StringComparison.Ordinal));
        }

        var home = Path.GetDirectoryName(Path.GetDirectoryName(config)!)!;
        return OperatingSystem.IsWindows() || Path.GetFileName(home) == "user"
            ? Path.Combine(home, which)
            : Path.Combine(context.LocalApplicationData, "azahar-emu", which);
    }

    /// <summary>
    /// PCSX2's data folder: beside the program when it's portable (<c>portable.ini</c> or <c>portable.txt</c> there),
    /// else Documents' PCSX2 (Windows), Flathub's sandbox, or <c>$XDG_CONFIG_HOME/PCSX2</c> (Linux).
    /// </summary>
    internal static string Pcsx2Root(SaveContext context)
    {
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        return File.Exists(Path.Combine(program, "portable.ini")) || File.Exists(Path.Combine(program, "portable.txt")) ? program
            : OperatingSystem.IsWindows() ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "PCSX2")
            : Path.GetFileName(context.Executable) == "net.pcsx2.PCSX2" ? Path.Combine(context.HomeDir, ".var", "app", "net.pcsx2.PCSX2", "config", "PCSX2")
            : Path.Combine(context.ApplicationData, "PCSX2");
    }

    /// <summary>PCSX2's memory card and savestate folders now: <c>[Folders]</c>'s, relative to its data folder, by default <c>memcards</c> and <c>sstates</c>.</summary>
    internal static (string MemoryCards, string Savestates) Pcsx2Folders(SaveContext context)
    {
        var root = Pcsx2Root(context);
        var ini = IniText.Load(Path.Combine(root, "inis", "PCSX2.ini"));
        return (Path.GetFullPath(Path.Combine(root, ini.Get("Folders", "MemoryCards") ?? "memcards")),
            Path.GetFullPath(Path.Combine(root, ini.Get("Folders", "Savestates") ?? "sstates")));
    }

    /// <summary>DuckStation's data folder: beside the program when it's portable (<c>portable.txt</c>), else Documents' DuckStation (Windows) or <c>$XDG_DATA_HOME/duckstation</c>.</summary>
    internal static string DuckStationRoot(SaveContext context)
    {
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        return File.Exists(Path.Combine(program, "portable.txt")) ? program
            : OperatingSystem.IsWindows() ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "DuckStation")
            : Path.Combine(context.LocalApplicationData, "duckstation");
    }

    /// <summary>DuckStation's memory card and savestate folders now, by default <c>memcards</c> and <c>savestates</c>.</summary>
    internal static (string MemoryCards, string Savestates) DuckStationFolders(SaveContext context)
    {
        var root = DuckStationRoot(context);
        var ini = IniText.Load(Path.Combine(root, "settings.ini"));
        return (Path.GetFullPath(Path.Combine(root, ini.Get("MemoryCards", "Directory") ?? "memcards")),
            Path.GetFullPath(Path.Combine(root, ini.Get("Folders", "SaveStates") ?? "savestates")));
    }

    /// <summary>Windows' PPSSPP's memory stick's place, read and never written (a launch gives <c>--memstick</c>).</summary>
    private static string PpssppInstalledFile(SaveContext context) => Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "installed.txt");

    /// <summary>Flathub's PPSSPP, which reads the host's files but writes only in its sandbox (<c>--filesystem=host:ro</c>).</summary>
    private const string PpssppFlatpakId = "org.ppsspp.PPSSPP";

    /// <summary>Whether the program is Flathub's PPSSPP, by its exported name, as <see cref="RetroArchConfig"/> tells Flathub's RetroArch.</summary>
    private static bool PpssppFlatpak(SaveContext context) => Path.GetFileName(context.Executable) == PpssppFlatpakId;

    /// <summary>
    /// PPSSPP's memory stick now, the one a profile's first launch copies from. On Windows: the path in
    /// <c>installed.txt</c>, Documents' PPSSPP when the file is empty, or <c>memstick</c> beside the program when there's
    /// no file. Elsewhere <c>$XDG_CONFIG_HOME/ppsspp</c> (its <c>GetDefaultDesktopMemStickDirectory</c>), Flathub's in its sandbox.
    /// </summary>
    internal static string PpssppMemstick(SaveContext context)
    {
        if (!OperatingSystem.IsWindows())
        {
            return PpssppFlatpak(context)
                ? Path.Combine(context.HomeDir, ".var", "app", PpssppFlatpakId, "config", "ppsspp")
                : Path.Combine(context.ApplicationData, "ppsspp");
        }

        var file = PpssppInstalledFile(context);
        if (!File.Exists(file))
        {
            return Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "memstick");
        }

        var path = File.ReadAllText(file).Trim();
        return path.Length > 0 ? path : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "PPSSPP");
    }

    /// <summary>
    /// The PSP folder PPSSPP uses on a memory stick: <c>PSP</c> in it, unless the memory stick's own folder is called
    /// <c>PSP</c> (any case), which PPSSPP takes for the PSP folder itself (<c>GetPSPFolderOf</c>, Core/Util/PathUtil.cpp).
    /// A profile's PSP system folder is named <c>psp</c>, so its saves are <c>psp/SAVEDATA/</c>, not <c>psp/PSP/SAVEDATA/</c>.
    /// </summary>
    public static string PpssppPspFolder(string memstick)
    {
        ArgumentNullException.ThrowIfNull(memstick);
        var trimmed = Path.TrimEndingDirectorySeparator(memstick);
        return string.Equals(Path.GetFileName(trimmed), "PSP", StringComparison.OrdinalIgnoreCase) ? trimmed : Path.Combine(trimmed, "PSP");
    }

    private static bool Vita3KPortable(SaveContext context) => Directory.Exists(Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "portable"));

    private static string Vita3KConfig(SaveContext context) => OperatingSystem.IsWindows()
        ? Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "config.yml")
        : Path.Combine(context.ApplicationData, "Vita3K", "config.yml");

    private static string Vita3KStorage(SaveContext context) => OperatingSystem.IsWindows()
        ? Vita3KGames.StorageFolder(context.Executable, context.ApplicationData)
        : Vita3KGames.LinuxStorageFolder(context.Executable, context.ApplicationData, context.LocalApplicationData);

    /// <summary>RPCS3's <c>vfs.yml</c>: in <c>config</c> beside the program (Windows), or its XDG config folder, Flathub's sandbox's on Linux.</summary>
    private static string Rpcs3Vfs(SaveContext context) => Path.Combine(Rpcs3Home(context), OperatingSystem.IsWindows() ? "config" : string.Empty, "vfs.yml");

    private static string Rpcs3Home(SaveContext context) =>
        OperatingSystem.IsWindows() ? Path.GetDirectoryName(context.Executable) ?? string.Empty
        : Path.GetFileName(context.Executable) == "net.rpcs3.RPCS3" ? Path.Combine(context.HomeDir, ".var", "app", "net.rpcs3.RPCS3", "config", "rpcs3")
        : Path.Combine(context.ApplicationData, "rpcs3");

    /// <summary>RPCS3's <c>/dev_hdd0/</c> now: <c>vfs.yml</c>'s, <c>$(EmulatorDir)</c> being its own folder, by default <c>dev_hdd0</c> there.</summary>
    private static string Rpcs3Hdd0(SaveContext context)
    {
        var home = Rpcs3Home(context);
        var line = File.Exists(Rpcs3Vfs(context))
            ? File.ReadLines(Rpcs3Vfs(context)).FirstOrDefault(l => l.TrimStart().StartsWith("/dev_hdd0/:", StringComparison.Ordinal))
            : null;
        var value = line?[(line.IndexOf(':', StringComparison.Ordinal) + 1)..].Trim().Trim('"') ?? string.Empty;
        value = value.Replace("$(EmulatorDir)", home + "/", StringComparison.Ordinal);
        return Path.GetFullPath(value.Length > 0 ? value : Path.Combine(home, "dev_hdd0"));
    }

    /// <summary>
    /// Cemu's storage now: <c>mlc_path</c> in its settings.xml when set, else <c>mlc01</c> in its <c>portable</c> folder,
    /// beside the program (older builds), or its data folder.
    /// </summary>
    private static string CemuMlc(SaveContext context)
    {
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        var portable = Path.Combine(program, "portable");
        var settings = CemuSettings(context);
        if (File.Exists(settings) && Regex.Match(File.ReadAllText(settings), "<mlc_path>([^<]+)</mlc_path>") is { Success: true } set)
        {
            return Path.GetFullPath(set.Groups[1].Value.Trim());
        }

        return Directory.Exists(portable) ? Path.Combine(portable, "mlc01")
            : Directory.Exists(Path.Combine(program, "mlc01")) ? Path.Combine(program, "mlc01")
            : OperatingSystem.IsWindows() ? Path.Combine(context.ApplicationData, "Cemu", "mlc01")
            : Path.Combine(context.LocalApplicationData, "Cemu", "mlc01");
    }

    /// <summary>Cemu's <c>settings.xml</c>: in its <c>portable</c> folder when that's there, else its config folder.</summary>
    private static string CemuSettings(SaveContext context)
    {
        var portable = Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "portable");
        return Path.Combine(Directory.Exists(portable) ? portable : Path.Combine(context.ApplicationData, "Cemu"), "settings.xml");
    }

    /// <summary>xemu's <c>xemu.toml</c>: beside the program when it's there (portable), else its data folder.</summary>
    private static string XemuConfig(SaveContext context)
    {
        var beside = Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "xemu.toml");
        return File.Exists(beside) ? beside
            : OperatingSystem.IsWindows() ? Path.Combine(context.ApplicationData, "xemu", "xemu", "xemu.toml")
            : Path.Combine(context.LocalApplicationData, "xemu", "xemu", "xemu.toml");
    }

    /// <summary>The hard-disk image xemu uses now: <c>[sys.files] hdd_path</c>.</summary>
    private static string XemuImageNow(SaveContext context) =>
        IniText.Load(XemuConfig(context)).Get("sys.files", "hdd_path")?.Trim('\'') is { Length: > 0 } path ? Path.GetFullPath(path) : string.Empty;

    /// <summary>Xenia's content folder now: <c>content</c> beside it when it's portable (<c>portable.txt</c>), else in Documents' Xenia.</summary>
    private static string XeniaContent(SaveContext context)
    {
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        return File.Exists(Path.Combine(program, "portable.txt")) ? Path.Combine(program, "content")
            : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Xenia", "content");
    }
}

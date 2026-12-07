using Launcher.Core.Launching.Controllers;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// The kinds that write the emulator's own config before a launch (put back after it by the guards they return), and
/// the two that take their storage folder as an option (Cemu, Xenia). Where an emulator keeps its saves with other
/// things (firmware, installed games), its storage is the profile's, and a profile's first is a copy of all but the
/// saves (ProfileSaves.Storage.cs).
/// </summary>
public static partial class ProfileSaves
{
    /// <summary>
    /// Eden and its forks (Lichii, Eglantine, Anka): the NAND, save data and SD card folders in <c>qt-config.ini</c>'s
    /// <c>[Data Storage]</c>, the save data the NAND's (where it is by default) whatever the player set. No savestates.
    /// </summary>
    public const string Eden = "eden";

    /// <summary>
    /// PCSX2: its memory card and savestate folders in <c>PCSX2.ini</c>'s <c>[Folders]</c>, and the cards in its slots
    /// (<c>[MemoryCards]</c>): two folder cards every game shares, or a file card of the game's own in slot 1 and none in slot 2.
    /// </summary>
    public const string Pcsx2 = "pcsx2";

    /// <summary>
    /// The folder cards in PCSX2's slots 1 and 2, in a profile's PS2 folder. PCSX2 takes a card that's a folder for a
    /// folder card, and shows a game only its own saves on one. Not <c>Mcd001.ps2</c>, so a file card copied in from
    /// PCSX2's own folder is never in the way.
    /// </summary>
    public static IReadOnlyList<string> Pcsx2FolderCards { get; } = ["Folder1.ps2", "Folder2.ps2"];

    /// <summary>The keys of PCSX2's two slots in <c>[MemoryCards]</c>.</summary>
    private static readonly string[] Pcsx2SlotKeys = ["Slot1_Enable", "Slot1_Filename", "Slot2_Enable", "Slot2_Filename"];

    /// <summary>The file in a folder card that PCSX2 reads its format from; an empty one is an unformatted card, as PCSX2 makes it.</summary>
    private const string Pcsx2Superblock = "_pcsx2_superblock";

    /// <summary>PPSSPP (Windows): its memory stick, named by <c>installed.txt</c> beside the program; its settings are in it too.</summary>
    public const string Ppsspp = "ppsspp";

    /// <summary>DuckStation: its memory card and savestate folders in <c>settings.ini</c>.</summary>
    public const string DuckStation = "duckstation";

    /// <summary>Vita3K: <c>pref-path</c> in <c>config.yml</c>, its emulated memory card (games installed in it too). Not in portable mode.</summary>
    public const string Vita3K = "vita3k";

    /// <summary>Azahar (and Citra): its NAND and SD card folders in <c>qt-config.ini</c>'s <c>[Data Storage]</c>.</summary>
    public const string Azahar = "azahar";

    /// <summary>RPCS3: <c>/dev_hdd0/</c> in <c>vfs.yml</c>, the PS3's hard disk (games, updates and licences installed on it too).</summary>
    public const string Rpcs3 = "rpcs3";

    /// <summary>Cemu: <c>--mlc</c>, the Wii U's storage (games, updates and DLC installed in it too), for this run only.</summary>
    public const string Cemu = "cemu";

    /// <summary>xemu: <c>hdd_path</c> in <c>xemu.toml</c>, the Xbox's hard-disk image, which holds its saves.</summary>
    public const string Xemu = "xemu";

    /// <summary>Xenia: <c>--content_root</c>, its content folder (title updates and DLC in it too), for this run only.</summary>
    public const string Xenia = "xenia";

    private const string DataStorage = "Data%20Storage";

    private static IReadOnlyList<ConfigGuard> Rewrite(string kind, SaveContext context)
    {
        var root = SaveRootOf(context);
        switch (kind)
        {
            case Eden:
                var nand = Slashes(Path.Combine(context.Folder, "nand"));
                return [SetIni(EdenControllers.ConfigFile(context.Executable, context.WorkingDirectory, context.ApplicationData), DataStorage, root,
                    (@"nand_directory\default", "false"), ("nand_directory", nand),
                    (@"save_directory\default", "false"), ("save_directory", nand),
                    (@"sdmc_directory\default", "false"), ("sdmc_directory", Slashes(Path.Combine(context.Folder, "sdmc"))))];
            case Azahar:
                return [SetIni(AzaharConfig(context), DataStorage, root,
                    (@"use_custom_storage\default", "false"), ("use_custom_storage", "true"),
                    (@"nand_directory\default", "false"), ("nand_directory", Slashes(Path.Combine(context.Folder, "nand")) + "/"),
                    (@"sdmc_directory\default", "false"), ("sdmc_directory", Slashes(Path.Combine(context.Folder, "sdmc")) + "/"))];
            case Pcsx2:
                return Pcsx2Rewrite(context, root);
            case DuckStation:
                var settings = Path.Combine(DuckStationRoot(context), "settings.ini");
                return [SetIni(settings, "MemoryCards", root, ("Directory", context.Folder)),
                    SetIni(settings, "Folders", root, ("SaveStates", Path.Combine(context.Folder, StatesFolder)))];
            case Ppsspp:
                return [SetWhole(PpssppInstalledFile(context), root, context.Folder)];
            case Vita3K:
                return Vita3KPortable(context) ? [] : [SetLine(Vita3KConfig(context), root, "pref-path", $"pref-path: {context.Folder}{Path.DirectorySeparatorChar}")];
            case Rpcs3:
                return [SetLine(Rpcs3Vfs(context), root, "/dev_hdd0/", $"/dev_hdd0/: {Slashes(Path.Combine(context.Folder, "dev_hdd0"))}/")];
            case Xemu:
                return [SetIni(XemuConfig(context), "sys.files", root, ("hdd_path", $"'{Path.Combine(context.Folder, XemuImage)}'"))];
            default:
                return [];
        }
    }

    /// <summary>
    /// PCSX2's folders, then its slots. A slot's card is a name in the memory card folder, so a launch never put back
    /// is told by <c>[Folders] MemoryCards</c>, read before it's written.
    /// </summary>
    private static List<ConfigGuard> Pcsx2Rewrite(SaveContext context, string root)
    {
        var ini = Path.Combine(Pcsx2Root(context), "inis", "PCSX2.ini");
        var left = IniText.Load(ini).Get("Folders", "MemoryCards") is { } cards && ConfigGuard.Names(cards, root);
        List<ConfigGuard> guards =
            [SetIni(ini, "Folders", root, ("MemoryCards", context.Folder), ("Savestates", Path.Combine(context.Folder, StatesFolder)))];
        if (context.MemoryCard is not { } card)
        {
            return guards;
        }

        guards.Add(ConfigGuard.Record(ini, Pcsx2SlotKeys, root, "MemoryCards", left));
        var text = IniText.Load(ini);
        text.Set("MemoryCards", "Slot1_Enable", "true");
        text.Set("MemoryCards", "Slot1_Filename", card.FileName ?? Pcsx2FolderCards[0]);
        text.Set("MemoryCards", "Slot2_Enable", card.FileName is null ? "true" : "false");
        if (card.FileName is null)
        {
            text.Set("MemoryCards", "Slot2_Filename", Pcsx2FolderCards[1]);
            MakeFolderCards(context.Folder);
        }

        text.Save(ini);
        return guards;
    }

    /// <summary>The folder cards not there yet, unformatted, as PCSX2 makes one: a folder with an empty superblock.</summary>
    private static void MakeFolderCards(string folder)
    {
        foreach (var name in Pcsx2FolderCards)
        {
            var path = Path.Combine(folder, name);
            if (!Directory.Exists(path) && !File.Exists(path))
            {
                Directory.CreateDirectory(path);
                File.WriteAllBytes(Path.Combine(path, Pcsx2Superblock), []);
            }
        }
    }

    /// <summary>The options of the kinds that take their storage on the command line.</summary>
    private static IReadOnlyList<string> StorageArguments(string kind, SaveContext context) => kind switch
    {
        Cemu => ["--mlc", Path.Combine(context.Folder, "mlc01")],
        Xenia => [$"--content_root={Path.Combine(context.Folder, "content")}"],
        _ => [],
    };

    /// <summary>Sets keys of an INI-style file's <paramref name="section"/>, guarding them first.</summary>
    private static ConfigGuard SetIni(string file, string section, string saveRoot, params (string Key, string Value)[] values)
    {
        var guard = ConfigGuard.Record(file, [.. values.Select(v => v.Key)], saveRoot, section);
        var ini = IniText.Load(file);
        foreach (var (key, value) in values)
        {
            ini.Set(section, key, value);
        }

        ini.Save(file);
        return guard;
    }

    /// <summary>
    /// Sets a line of a file outside any section (a YAML file's top-level key), guarding it first: the line that starts
    /// with <paramref name="key"/> is replaced, or added at the end.
    /// </summary>
    private static ConfigGuard SetLine(string file, string saveRoot, string key, string line)
    {
        var guard = ConfigGuard.Record(file, [key], saveRoot);
        var lines = File.Exists(file) ? new List<string>(File.ReadAllLines(file)) : [];
        var index = lines.FindIndex(l => l.TrimStart().StartsWith(key + ":", StringComparison.Ordinal));
        if (index < 0)
        {
            lines.Add(line);
        }
        else
        {
            lines[index] = line;
        }

        WriteKeepingBackup(file, string.Join('\n', lines) + "\n");
        return guard;
    }

    /// <summary>Replaces a whole file (PPSSPP's <c>installed.txt</c>), guarding it first.</summary>
    private static ConfigGuard SetWhole(string file, string saveRoot, string text)
    {
        var guard = ConfigGuard.RecordFile(file, saveRoot);
        WriteKeepingBackup(file, text);
        return guard;
    }

    /// <summary>Writes a file, keeping a copy of it beside it the first time (as <see cref="IniText.Save"/> does).</summary>
    private static void WriteKeepingBackup(string file, string text)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(file)!);
        var backup = file + IniText.BackupSuffix;
        if (File.Exists(file) && !File.Exists(backup))
        {
            File.Copy(file, backup);
        }

        var temporary = file + ".odyssey-tmp";
        File.WriteAllText(temporary, text);
        File.Move(temporary, file, overwrite: true);
    }

    private static string Slashes(string path) => path.Replace('\\', '/');

    /// <summary>The save root, two folders above a profile's system folder: what a key left pointing into it is a sign of.</summary>
    private static string SaveRootOf(SaveContext context) => Path.GetDirectoryName(Path.GetDirectoryName(context.Folder)!)!;
}

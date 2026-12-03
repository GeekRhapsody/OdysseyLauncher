using Launcher.Core.Launching.Controllers;

namespace Launcher.Core.Launching.Saves;

public static partial class ProfileSaves
{
    /// <summary>
    /// Eden and its forks (Lichii, Eglantine, Anka): the NAND folder in <c>qt-config.ini</c>'s <c>[Data Storage]</c>.
    /// The Switch keeps its saves there with its firmware, installed updates and DLC, so a profile's first NAND gets a
    /// copy of all but the saves. It has no savestates.
    /// </summary>
    public const string Eden = "eden";

    /// <summary>PCSX2: its memory card and savestate folders in <c>PCSX2.ini</c>'s <c>[Folders]</c>.</summary>
    public const string Pcsx2 = "pcsx2";

    /// <summary>
    /// PPSSPP (Windows): its memory stick, named by <c>installed.txt</c> beside the program. The memory stick holds its
    /// settings and controls too, so a profile's first gets a copy of all but the saves and savestates.
    /// </summary>
    public const string Ppsspp = "ppsspp";

    /// <summary>In a profile's system folder once the emulator's non-save files have been copied into it.</summary>
    public const string SeededMarker = ".odyssey-seeded";

    private const string EdenSection = "Data%20Storage";

    private static readonly string[] EdenKeys = [@"nand_directory\default", "nand_directory"];

    private static readonly string[] Pcsx2Keys = ["MemoryCards", "Savestates"];

    /// <summary>The memory stick's saves and savestates, which a profile's copy of it leaves out.</summary>
    private static readonly string[] PpssppSaves = [Path.Combine("PSP", "SAVEDATA"), Path.Combine("PSP", "PPSSPP_STATE")];

    /// <summary>The Switch's user saves, which a profile's copy of the NAND leaves out.</summary>
    private static readonly string[] EdenSaves = [Path.Combine("user", "save")];

    private static ConfigGuard Rewrite(string kind, SaveContext context) => kind switch
    {
        Eden => RewriteEden(context),
        Pcsx2 => RewritePcsx2(context),
        Ppsspp => RewritePpsspp(context),
        _ => throw new ArgumentException($"'{kind}' isn't a saves kind.", nameof(kind)),
    };

    private static ConfigGuard RewriteEden(SaveContext context)
    {
        var file = EdenControllers.ConfigFile(context.Executable, context.WorkingDirectory, context.ApplicationData);
        var nand = Path.Combine(context.Folder, "nand");
        var guard = ConfigGuard.Record(file, EdenKeys, SaveRootOf(context));
        Seed(EdenNand(context), nand, context, EdenSaves);
        var ini = IniText.Load(file);
        ini.Set(EdenSection, @"nand_directory\default", "false");
        ini.Set(EdenSection, "nand_directory", nand.Replace('\\', '/'));
        ini.Save(file);
        return guard;
    }

    private static ConfigGuard RewritePcsx2(SaveContext context)
    {
        var file = Path.Combine(Pcsx2Root(context), "inis", "PCSX2.ini");
        var guard = ConfigGuard.Record(file, Pcsx2Keys, SaveRootOf(context));
        var ini = IniText.Load(file);
        ini.Set("Folders", "MemoryCards", context.Folder);
        ini.Set("Folders", "Savestates", Path.Combine(context.Folder, StatesFolder));
        ini.Save(file);
        return guard;
    }

    private static ConfigGuard RewritePpsspp(SaveContext context)
    {
        var file = PpssppInstalledFile(context);
        var guard = ConfigGuard.RecordFile(file, SaveRootOf(context));
        Seed(PpssppMemstick(context), context.Folder, context, PpssppSaves);
        var backup = file + IniText.BackupSuffix;
        if (File.Exists(file) && !File.Exists(backup))
        {
            File.Copy(file, backup);
        }

        File.WriteAllText(file, context.Folder);
        return guard;
    }

    /// <summary>
    /// The NAND Eden uses now: <c>nand_directory</c> when it isn't the default, else its default, beside the program
    /// when it's portable (a <c>user</c> folder), else the roaming folder (Windows) or <c>$XDG_DATA_HOME</c> (Linux).
    /// </summary>
    internal static string EdenNand(SaveContext context)
    {
        var file = EdenControllers.ConfigFile(context.Executable, context.WorkingDirectory, context.ApplicationData);
        var ini = IniText.Load(file);
        if (ini.Get(EdenSection, @"nand_directory\default") == "false" && ini.Get(EdenSection, "nand_directory") is { Length: > 0 } set)
        {
            return Path.GetFullPath(set);
        }

        var portable = Path.GetDirectoryName(Path.GetDirectoryName(file)!)!;
        return Path.GetFileName(portable) == "user" ? Path.Combine(portable, "nand")
            : OperatingSystem.IsWindows() ? Path.Combine(context.ApplicationData, "eden", "nand")
            : Path.Combine(context.LocalApplicationData, "eden", "nand");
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

    private static string PpssppInstalledFile(SaveContext context) => Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "installed.txt");

    /// <summary>
    /// PPSSPP's memory stick now, by its Windows rules: the path in <c>installed.txt</c>, Documents' PPSSPP when the file
    /// is empty, or <c>memstick</c> beside the program when there's no file.
    /// </summary>
    internal static string PpssppMemstick(SaveContext context)
    {
        var file = PpssppInstalledFile(context);
        if (!File.Exists(file))
        {
            return Path.Combine(Path.GetDirectoryName(context.Executable) ?? string.Empty, "memstick");
        }

        var path = File.ReadAllText(file).Trim();
        return path.Length > 0 ? path : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "PPSSPP");
    }

    /// <summary>The save root, two folders above a profile's system folder: what a key left pointing into it is a sign of.</summary>
    private static string SaveRootOf(SaveContext context) => Path.GetDirectoryName(Path.GetDirectoryName(context.Folder)!)!;

    /// <summary>
    /// The first time a profile uses this system, copies the emulator's folder <paramref name="from"/> into
    /// <paramref name="to"/> but for <paramref name="leaveOut"/> (its saves), never replacing a file: the firmware, the
    /// installed updates or the settings the emulator needs. Never from inside the save root (another profile's).
    /// </summary>
    private static void Seed(string from, string to, SaveContext context, IReadOnlyList<string> leaveOut)
    {
        var marker = Path.Combine(context.Folder, SeededMarker);
        if (File.Exists(marker))
        {
            return;
        }

        var root = Path.GetFullPath(SaveRootOf(context)) + Path.DirectorySeparatorChar;
        if (Directory.Exists(from) && !Path.GetFullPath(from).StartsWith(root, StringComparison.OrdinalIgnoreCase))
        {
            foreach (var file in Directory.EnumerateFiles(from, "*", SearchOption.AllDirectories))
            {
                var relative = Path.GetRelativePath(from, file);
                if (leaveOut.Any(l => relative.StartsWith(l + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)))
                {
                    continue;
                }

                var target = Path.Combine(to, relative);
                if (!File.Exists(target))
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                    File.Copy(file, target);
                }
            }
        }

        File.WriteAllText(marker, "Odyssey Launcher copied the emulator's files that aren't saves into this folder.\n");
    }
}

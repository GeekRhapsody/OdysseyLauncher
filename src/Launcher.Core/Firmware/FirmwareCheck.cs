using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.Core.Firmware;

/// <summary>How one of an emulator's files is (F1).</summary>
public enum FirmwareState
{
    /// <summary>There, and one of the dumps the list knows (or the list knows none, or it's a folder with a dump in it).</summary>
    Present,

    /// <summary>There, but not one of the dumps the list knows: perhaps another region's or revision's. Never replaced unasked.</summary>
    OtherVersion,

    Missing,
}

/// <summary>A file's state, where it should be (<see cref="Target"/>: a folder for a folder entry) and what was found there.</summary>
public sealed record FirmwareStatus(FirmwareFile File, FirmwareState State, string Target, string? Found = null);

/// <summary>What an emulator expects, and where: its id and name, its firmware folder and the list's files for it.</summary>
public sealed record FirmwareTarget(string EmulatorId, string EmulatorName, string Folder, IReadOnlyList<FirmwareFile> Files);

/// <summary>An emulator's firmware, checked.</summary>
public sealed record FirmwareReport(FirmwareTarget Target, IReadOnlyList<FirmwareStatus> Files)
{
    /// <summary>The required files that aren't there: what's named before a launch.</summary>
    public IReadOnlyList<FirmwareStatus> MissingRequired => [.. Files.Where(f => f is { State: FirmwareState.Missing, File.Required: true })];
}

/// <summary>
/// Checks an emulator's firmware against the built-in list (F1; ARCHITECTURE.md A5, "Firmware"): a RetroArch core's by
/// its file's stem, a standalone emulator's by its profile id, in the folder it looks in (<see cref="FirmwareFolders"/>).
/// A file is hashed only when it changed since it was last (<see cref="FirmwareHashes"/>). File I/O: never on the main thread.
/// </summary>
public sealed class FirmwareCheck(FirmwareList list, FirmwareHashes hashes, string applicationData, string localApplicationData, string homeDir)
{
    /// <summary>
    /// What <paramref name="emulator"/> (its program and core as <see cref="Launching.ProgramSearch"/> found them)
    /// expects; null when the list knows nothing it needs, or its folder can't be told.
    /// </summary>
    public FirmwareTarget? TargetOf(EmulatorConfig emulator)
    {
        ArgumentNullException.ThrowIfNull(emulator);
        if (emulator.RunFile)
        {
            return null;
        }

        var (kind, files) = emulator.Core is { } core && CoreStem(core) is { } stem
            ? (FirmwareFolders.RetroArch, list.ForCore(stem))
            : list.ForEmulator(emulator.Id) is { } standalone ? (standalone.FolderKind, standalone.Files) : (null, []);
        if (kind is null || files.Count == 0)
        {
            return null;
        }

        var context = new SaveContext(string.Empty, emulator.Executable, string.Empty, applicationData, homeDir) { LocalApplicationData = localApplicationData };
        return FirmwareFolders.Of(kind, context) is { } folder ? new FirmwareTarget(emulator.Id, emulator.Name, folder, files) : null;
    }

    /// <summary>
    /// The firmware of the emulator <paramref name="game"/> launches with (its own, else its system's), found as a
    /// launch finds it; null when it expects nothing the list knows, or its program isn't there (the launch says so).
    /// </summary>
    public FirmwareReport? CheckGame(AppConfig config, GameDetails game)
    {
        ArgumentNullException.ThrowIfNull(config);
        ArgumentNullException.ThrowIfNull(game);
        return LaunchPlanner.Resolve(config, game).Emulator is { } emulator ? CheckEmulator(emulator) : null;
    }

    /// <summary>The firmware of <paramref name="systemId"/>'s emulator, as <see cref="CheckGame"/> does a game's.</summary>
    public FirmwareReport? CheckSystem(AppConfig config, string systemId)
    {
        ArgumentNullException.ThrowIfNull(config);
        return config.FindSystem(systemId) is { } system && config.Emulators.TryGetValue(system.Emulator, out var emulator) ? CheckEmulator(emulator) : null;
    }

    private FirmwareReport? CheckEmulator(EmulatorConfig emulator)
    {
        var (found, programFound, _) = ProgramSearch.System.Resolve(emulator);
        return programFound && TargetOf(found) is { } target ? Check(target) : null;
    }

    /// <summary>Each of the target's files, as it is now.</summary>
    public FirmwareReport Check(FirmwareTarget target)
    {
        ArgumentNullException.ThrowIfNull(target);
        var statuses = new List<FirmwareStatus>(target.Files.Count);
        foreach (var file in target.Files)
        {
            var path = PathOf(target.Folder, file);
            statuses.Add(file.Folder ? CheckFolder(file, path) : CheckFile(file, path));
        }

        hashes.Save();
        return new FirmwareReport(target, statuses);
    }

    /// <summary>Where a file of the list goes: '/'-separated in the list, "." the folder itself.</summary>
    public static string PathOf(string folder, FirmwareFile file)
    {
        ArgumentNullException.ThrowIfNull(file);
        return file.Path == "." ? folder : Path.GetFullPath(Path.Combine(folder, file.Path.Replace('/', Path.DirectorySeparatorChar)));
    }

    /// <summary>A core's stem from its file: <c>cores/swanstation_libretro.dll</c> is <c>swanstation</c>.</summary>
    public static string? CoreStem(string core)
    {
        var name = Path.GetFileNameWithoutExtension(core);
        return name.EndsWith("_libretro", StringComparison.Ordinal) ? name[..^"_libretro".Length] : null;
    }

    private FirmwareStatus CheckFile(FirmwareFile file, string path)
    {
        if (!File.Exists(path))
        {
            return new FirmwareStatus(file, FirmwareState.Missing, path);
        }

        // A file that can't be read can't be told another version: the emulator will say, if it is.
        if (file.Md5.Count == 0 || hashes.Md5Of(path) is not { } md5)
        {
            return new FirmwareStatus(file, FirmwareState.Present, path, path);
        }

        return new FirmwareStatus(file, file.Md5.Contains(md5) ? FirmwareState.Present : FirmwareState.OtherVersion, path, path);
    }

    /// <summary>A folder the emulator searches: present when a file in it is a dump's size.</summary>
    private static FirmwareStatus CheckFolder(FirmwareFile file, string folder)
    {
        if (Directory.Exists(folder))
        {
            foreach (var info in new DirectoryInfo(folder).EnumerateFiles())
            {
                if (file.Fits(info.Length))
                {
                    return new FirmwareStatus(file, FirmwareState.Present, folder, info.FullName);
                }
            }
        }

        return new FirmwareStatus(file, FirmwareState.Missing, folder);
    }
}

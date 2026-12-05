using System.Globalization;
using Launcher.Core.Launching.Controllers;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// The Steam emulator a PC game may run through instead of Steam (Goldberg, or its fork gbe_fork: A5 Profiles, "PC
/// games"). It keeps what the game stores in Steam Cloud in a folder of its own, from which the game takes its saves
/// back when its own folders are empty, so that folder is swapped with the game's others. Windows only: elsewhere a
/// Windows game's emulator writes inside its Wine prefix.
/// </summary>
public static class SteamEmulator
{
    /// <summary>How deep in a game's folder the emulator's <c>steam_settings</c> is looked for (beside its Steam DLL: a Unity game's is in <c>Game_Data/Plugins/x86_64</c>).</summary>
    private const int MaxDepth = 4;

    /// <summary>
    /// The emulator's Steam Cloud folder for the game in <paramref name="gameFolder"/>, as a location kept in a
    /// profile's copy as <c>remote</c>: <c>&lt;saves&gt;/&lt;app id&gt;/remote</c>, the saves folder being gbe_fork's
    /// <c>GSE Saves</c> in AppData (or the one its <c>configs.user.ini</c> names, or its local one beside the DLL) or
    /// Goldberg's <c>Goldberg SteamEmu Saves</c>. Null without an emulator or its app id.
    /// </summary>
    public static SaveLocation? CloudFolder(string? gameFolder, SaveRoots roots)
    {
        ArgumentNullException.ThrowIfNull(roots);
        if (!OperatingSystem.IsWindows() || gameFolder is null || !Directory.Exists(gameFolder))
        {
            return null;
        }

        var options = new EnumerationOptions
        {
            RecurseSubdirectories = true,
            MaxRecursionDepth = MaxDepth,
            IgnoreInaccessible = true,
            AttributesToSkip = FileAttributes.ReparsePoint,
        };
        if (Directory.EnumerateDirectories(gameFolder, "steam_settings", options).FirstOrDefault() is not { } settings
            || Path.GetDirectoryName(settings) is not { } dllFolder
            || (AppId(Path.Combine(settings, "steam_appid.txt")) ?? AppId(Path.Combine(dllFolder, "steam_appid.txt"))) is not { } appId)
        {
            return null;
        }

        return new SaveLocation(string.Empty, Path.Combine(SavesFolder(settings, dllFolder, roots), appId), "remote");
    }

    /// <summary>gbe_fork's (it has <c>configs.*.ini</c>), or Goldberg's.</summary>
    private static string SavesFolder(string settings, string dllFolder, SaveRoots roots)
    {
        if (!Directory.EnumerateFiles(settings, "configs.*.ini").Any())
        {
            return Path.Combine(roots.AppData, "Goldberg SteamEmu Saves");
        }

        var user = IniText.Load(Path.Combine(settings, "configs.user.ini"));
        if (user.Get("user::saves", "local_save_path") is { Length: > 0 } local)
        {
            return Path.GetFullPath(Path.Combine(dllFolder, local));
        }

        return Path.Combine(roots.AppData, user.Get("user::saves", "saves_folder_name") is { Length: > 0 } name ? name : "GSE Saves");
    }

    private static string? AppId(string file) =>
        File.Exists(file) && uint.TryParse(File.ReadLines(file).FirstOrDefault()?.Trim(), NumberStyles.None, CultureInfo.InvariantCulture, out var id)
            ? id.ToString(CultureInfo.InvariantCulture)
            : null;
}

using System.Globalization;
using System.Text;

namespace Launcher.Core.Platform.Linux;

/// <summary>
/// The Steam client's state on Linux, from <c>registry.vdf</c>, the text file Steam keeps its registry in off Windows,
/// read for the keys <see cref="Windows.WindowsSteamClient"/> reads from Windows' registry (ARCHITECTURE.md A1, Platform):
/// <list type="bullet">
/// <item><c>Registry/HKLM/Software/Valve/Steam/SteamPID</c>, the running client's process (0 once it has closed), as
/// Windows' <c>ActiveProcess\pid</c>;</item>
/// <item><c>Registry/HKCU/Software/Valve/Steam/RunningAppID</c>, the game it's running now (Linux's Steam has left it
/// 0 since its 2023 interface, Valve's steam-for-linux issue 9672, so the app's own flag usually decides);</item>
/// <item><c>Registry/HKCU/Software/Valve/Steam/Apps/&lt;app id&gt;</c>: <c>installed</c>, <c>Running</c> and
/// <c>Updating</c>, each "0" or "1".</item>
/// </list>
/// Steam's own package keeps the file at <c>~/.steam/registry.vdf</c>, Flathub's at
/// <c>~/.var/app/com.valvesoftware.Steam/.steam/registry.vdf</c>; with both, the one written last is the Steam in use.
/// Keys are matched ignoring case, as Steam's KeyValues match them. A file that can't be read as KeyValues says nothing
/// is running, as a missing one does.
/// </summary>
/// <param name="home">The user's home folder.</param>
/// <param name="proc">The proc file system: <c>/proc</c>, or a test's made-up one.</param>
public sealed class LinuxSteamClient(string home, string proc) : ISteamClient
{
    /// <summary>Far bigger than the registry of a library of thousands of games; a bigger file isn't read.</summary>
    private const long MaxBytes = 8 * 1024 * 1024;

    private readonly string[] _registries =
    [
        Path.Combine(home, ".steam", "registry.vdf"),
        Path.Combine(home, ".var", "app", "com.valvesoftware.Steam", ".steam", "registry.vdf"),
    ];

    /// <summary>The <c>registry.vdf</c> of the Steam in use, or null if Steam has never run for this user.</summary>
    public string? ClientPath => Registry()?.FullName;

    public SteamAppState GetAppState(uint appId)
    {
        var registry = Registry();
        if (registry is null || registry.Length > MaxBytes || KeyValues.Parse(File.ReadAllText(registry.FullName)) is not { } root)
        {
            return default;
        }

        var steam = KeyValues.Find(root, "Registry", "HKCU", "Software", "Valve", "Steam");
        var app = KeyValues.Find(steam, "Apps", appId.ToString(CultureInfo.InvariantCulture));
        return new SteamAppState(
            IsAlive(KeyValues.Number(KeyValues.Find(root, "Registry", "HKLM", "Software", "Valve", "Steam"), "SteamPID")),
            Installed: KeyValues.Number(app, "installed") == 1,
            Running: KeyValues.Number(app, "Running") == 1,
            Current: KeyValues.Number(steam, "RunningAppID") == appId,
            Updating: KeyValues.Number(app, "Updating") == 1);
    }

    /// <summary>The game's folder in one of Steam's libraries; Steam's own folder is the <c>steam</c> link beside its registry.</summary>
    public string? InstallFolder(uint appId) => SteamFolder is { } root ? SteamLibraries.InstallFolder(root, appId) : null;

    /// <summary>Steam's own folder: the <c>steam</c> link beside its registry.</summary>
    public string? SteamFolder => Registry() is { } registry ? Path.Combine(registry.DirectoryName!, "steam") : null;

    private FileInfo? Registry()
    {
        FileInfo? newest = null;
        foreach (var path in _registries)
        {
            var file = new FileInfo(path);
            if (file.Exists && (newest is null || file.LastWriteTimeUtc > newest.LastWriteTimeUtc))
            {
                newest = file;
            }
        }

        return newest;
    }

    private bool IsAlive(uint processId) =>
        processId != 0 && Directory.Exists(Path.Combine(proc, processId.ToString(CultureInfo.InvariantCulture)));
}

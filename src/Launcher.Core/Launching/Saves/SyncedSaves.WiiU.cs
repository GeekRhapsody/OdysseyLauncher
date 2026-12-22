using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// What a Wii U game's save needs to be found in a profile's folder (R11): its save target
/// (<see cref="TitleId.ReadWiiU"/>, <c>00050000/101f2800</c>), when it's known, and Cemu's account
/// (<see cref="ProfileSaves.CemuAccount"/>).
/// </summary>
public sealed record WiiUGame(string? Target, string Account);

// Cemu (A5 RomM, "Save sync", cemu), in the shape RomM's sigil converts and Batocera sends (docs/romm-api.md, "Wii U and
// Vita"): a game's folders in the profile's storage, mlc01/usr/save/<high>/<low>/user/<account> and .../user/common, as
// one zip of "<low>/user/account/..." and "<low>/user/common/...", so each computer's own account takes them. The
// "<low>/meta/..." beside them isn't sent: Cemu writes it itself, a time in it as the game saves, which would make an
// unchanged save look changed. One in a zip from elsewhere is left out.
public static partial class SyncedSaves
{
    private const string CemuSaves = "mlc01/usr/save";

    /// <summary>The game's save, whether it's here or not; none without a save target.</summary>
    private static List<SyncedSave> Cemu(WiiUGame? game)
    {
        if (game?.Target is not { } target)
        {
            return [];
        }

        var low = target[9..];
        return
        [
            new SyncedSave(Autosave, target.Replace("/", string.Empty, StringComparison.Ordinal).ToUpperInvariant() + ".zip", [], Zipped: true)
            {
                Parts =
                [
                    new SavePart($"{low}/user/account", $"{CemuSaves}/{target}/user/{game.Account}"),
                    new SavePart($"{low}/user/common", $"{CemuSaves}/{target}/user/common"),
                ],
                Skipped = $"{low}/meta",
            },
        ];
    }

    /// <summary>The save target of a learned path that's a game's save folder in Cemu's storage (<c>mlc01/usr/save/&lt;high&gt;/&lt;low&gt;</c>), or null.</summary>
    public static string? CemuTarget(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        return CemuSaveFolder().Match(path) is { Success: true } match ? match.Groups[1].Value : null;
    }

    /// <summary>The games' save folders with a file written since <paramref name="since"/> in their <c>user/</c>, relative to the system folder.</summary>
    private static List<string> CemuWritten(string folder, DateTimeOffset since)
    {
        var root = new DirectoryInfo(Path.Combine(folder, CemuSaves));
        return !root.Exists ? [] :
        [
            .. root.EnumerateDirectories().SelectMany(high => high.EnumerateDirectories())
                .Where(low => Directory.Exists(Path.Combine(low.FullName, "user"))
                    && new DirectoryInfo(Path.Combine(low.FullName, "user")).EnumerateFiles("*", SearchOption.AllDirectories).Any(f => f.LastWriteTimeUtc >= since.UtcDateTime))
                .Select(low => $"{CemuSaves}/{low.Parent!.Name}/{low.Name}".ToLowerInvariant())
                .Where(path => CemuTarget(path) is not null),
        ];
    }

    /// <summary>A game's (<c>00050000</c>) or a demo's (<c>00050002</c>) folder: an update's and its DLC's saves are the game's.</summary>
    [GeneratedRegex("^mlc01/usr/save/(0005000[02]/[0-9a-f]{8})$", RegexOptions.CultureInvariant)]
    private static partial Regex CemuSaveFolder();
}

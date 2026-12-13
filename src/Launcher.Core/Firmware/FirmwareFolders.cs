using Launcher.Core.Launching.Controllers;
using Launcher.Core.Launching.Saves;

namespace Launcher.Core.Firmware;

/// <summary>
/// Where an emulator looks for its firmware (F1; ARCHITECTURE.md A5, "Firmware"), by the list's folder kind, found as
/// the emulator finds it: its config's setting, else its default, from the folders the saves code already finds
/// (<see cref="ProfileSaves"/>: portable beside the program, or its user folder). Reads config files: never on the
/// main thread.
/// </summary>
public static class FirmwareFolders
{
    /// <summary>RetroArch's system folder: <c>system_directory</c> in retroarch.cfg, else its default.</summary>
    public const string RetroArch = "retroarch";

    /// <summary>PCSX2's BIOS folder: <c>[Folders] Bios</c> in its PCSX2.ini, by default <c>bios</c> in its data folder.</summary>
    public const string Pcsx2 = "pcsx2";

    /// <summary>DuckStation's BIOS folder: <c>[BIOS] SearchDirectory</c> in its settings.ini, by default <c>bios</c> in its data folder.</summary>
    public const string DuckStation = "duckstation";

    /// <summary>Every kind there's a rule for: a test checks the list names no other.</summary>
    public static IReadOnlyList<string> Kinds { get; } = [RetroArch, Pcsx2, DuckStation];

    /// <summary>The folder, absolute; null for a kind with no rule. <paramref name="context"/>'s <see cref="SaveContext.Folder"/> isn't used.</summary>
    public static string? Of(string kind, SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        return kind switch
        {
            RetroArch => RetroArchSystem(context),
            Pcsx2 => Path.GetFullPath(Path.Combine(ProfileSaves.Pcsx2Root(context),
                IniText.Load(Path.Combine(ProfileSaves.Pcsx2Root(context), "inis", "PCSX2.ini")).Get("Folders", "Bios") ?? "bios")),
            DuckStation => Path.GetFullPath(Path.Combine(ProfileSaves.DuckStationRoot(context),
                IniText.Load(Path.Combine(ProfileSaves.DuckStationRoot(context), "settings.ini")).Get("BIOS", "SearchDirectory") ?? "bios")),
            _ => null,
        };
    }

    /// <summary>
    /// <c>system_directory</c>, unless it's <c>default</c> or unset: then <c>system</c> beside the program on Windows
    /// (RetroArch's <c>:\system</c>), beside retroarch.cfg elsewhere (<c>~/.config/retroarch/system</c>, or Flathub's).
    /// </summary>
    private static string RetroArchSystem(SaveContext context)
    {
        var config = ProfileSaves.RetroArchConfig(context);
        var program = Path.GetDirectoryName(context.Executable) ?? string.Empty;
        if (ExistingSaves.ReadKeys(config, '=').GetValueOrDefault("system_directory") is { Length: > 0 } value && value != "default")
        {
            return ExistingSaves.RetroArchPath(value.StartsWith("~/", StringComparison.Ordinal) ? Path.Combine(context.HomeDir, value[2..]) : value, program);
        }

        return Path.Combine(OperatingSystem.IsWindows() ? program : Path.GetDirectoryName(config) ?? program, "system");
    }
}

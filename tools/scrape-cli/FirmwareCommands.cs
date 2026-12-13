using Launcher.Core.Config;
using Launcher.Core.Firmware;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

/// <summary>
/// <c>firmware [&lt;system&gt;]</c> and <c>firmware download [--optional] &lt;system&gt;</c> (F1): each system's firmware, by its
/// emulator, as a launch would find it (no network), and the missing files downloaded from the RomM server, never
/// replacing one. Nothing printed contains the token.
/// </summary>
internal static class FirmwareCommands
{
    public static async Task<int> RunAsync(
        AppConfig config, LibraryService library, PlatformPaths paths, ProviderAccounts accounts, IReadOnlyList<string> arguments, CancellationToken cancellationToken)
    {
        var download = arguments.Count > 0 && arguments[0] == "download";
        var optional = arguments.Contains("--optional");
        var named = arguments.Where(a => a is not ("download" or "--optional")).ToList();
        var systems = named.Count > 0
            ? named
            : (await library.GetSystemsAsync(cancellationToken)).Where(s => s.GameCount > 0).Select(s => s.SystemId).ToList();
        if (download && named.Count != 1)
        {
            Console.Error.WriteLine("firmware download takes one system: firmware download [--optional] <system>.");
            return 2;
        }

        var check = new FirmwareCheck(FirmwareList.BuiltIn, new FirmwareHashes(Path.Combine(paths.CacheDir, FirmwareHashes.FileName), new ConsoleLog()),
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), paths.HomeDir);
        var missing = 0;
        foreach (var id in systems)
        {
            if (Report(config, check, id) is not { } report)
            {
                continue;
            }

            var wanted = report.Files.Where(f => f.State == FirmwareState.Missing && (f.File.Required || optional)).ToList();
            missing += report.MissingRequired.Count;
            if (download && wanted.Count > 0)
            {
                missing -= await DownloadAsync(library, accounts, id, wanted, cancellationToken);
            }
        }

        return missing > 0 ? 1 : 0;
    }

    /// <summary>Prints a system's firmware: its emulator, its folder and each file that isn't as the list wants it.</summary>
    private static FirmwareReport? Report(AppConfig config, FirmwareCheck check, string systemId)
    {
        if (config.FindSystem(systemId) is not { } system || !config.Emulators.TryGetValue(system.Emulator, out var emulator))
        {
            Console.WriteLine($"{systemId}: not a system with an emulator.");
            return null;
        }

        var (found, programFound, _) = ProgramSearch.System.Resolve(emulator);
        if (check.TargetOf(found) is not { } target)
        {
            Console.WriteLine($"{systemId} ({emulator.Name}): needs no firmware the launcher knows of.");
            return null;
        }

        var report = check.Check(target);
        var counts = report.Files.GroupBy(f => f.State).ToDictionary(g => g.Key, g => g.Count());
        Console.WriteLine($"{systemId} ({emulator.Name}{(programFound ? string.Empty : ", not installed")}): {target.Folder}: " +
            $"{counts.GetValueOrDefault(FirmwareState.Present)} present, {counts.GetValueOrDefault(FirmwareState.OtherVersion)} another version, " +
            $"{counts.GetValueOrDefault(FirmwareState.Missing)} missing ({report.MissingRequired.Count} required).");
        foreach (var file in report.Files.Where(f => f.State != FirmwareState.Present))
        {
            Console.WriteLine($"  {(file.State == FirmwareState.Missing ? "missing" : "another version")}{(file.File.Required ? ", required" : string.Empty)}: {file.File.Path}" +
                (file.File.Description is { Length: > 0 } description ? $" ({description})" : string.Empty));
        }

        return report;
    }

    /// <summary>Downloads the best of the server's files for each missing one; returns how many required ones came.</summary>
    private static async Task<int> DownloadAsync(LibraryService library, ProviderAccounts accounts, string systemId, List<FirmwareStatus> wanted, CancellationToken cancellationToken)
    {
        if (library.Config.Settings.Romm.Url is null || accounts.RommToken is null)
        {
            Console.Error.WriteLine("RomM needs [romm] url in settings.toml and a token in secrets.toml ([romm] token) or ODYSSEY_ROMM_TOKEN.");
            return 0;
        }

        using var romm = new RommService(library, () => accounts.RommToken, log: new ConsoleLog());
        var files = await romm.GetFirmwareAsync(systemId, cancellationToken);
        Console.WriteLine($"  The server has {files.Count} firmware file(s) for {systemId}.");
        var came = 0;
        foreach (var status in wanted)
        {
            if (RommFirmwareMatcher.Match(status, files) is not [var best, ..])
            {
                Console.WriteLine($"  {status.File.Path}: the server has nothing for it.");
                continue;
            }

            try
            {
                await romm.DownloadFirmwareAsync(best, cancellationToken);
                Console.WriteLine($"  {status.File.Path}: downloaded {best.File.FileName} ({best.Kind}) into {best.Target}.");
                came += status.File.Required ? 1 : 0;
            }
            catch (RommDownloadException e)
            {
                Console.Error.WriteLine($"  {status.File.Path}: {e.Message}");
            }
        }

        return came;
    }
}

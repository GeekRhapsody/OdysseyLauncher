// odyssey-scrape: every M4 scraping operation from the command line, for testing live with your own credentials,
// and (M6) importing, inspecting and removing a game's own 3D model. It uses the app's config, library, queue, media
// folder (or a portable folder with --user-dir), so what it scrapes or imports shows in the launcher. Credentials come
// from ConfigDir/secrets.toml or ODYSSEY_* variables, never from the command line, and nothing it prints contains them.
// Ctrl+C pauses: `resume` carries on.

using System.Globalization;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Importing;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Models;
using Launcher.Core.Platform;
using Launcher.Core.Scanning;
using Launcher.Core.Scraping;

const string Usage = """
    odyssey-scrape [--user-dir=<folder>] [--save-responses] <command> [argument]

    --save-responses saves each provider's response (credentials redacted) in DataDir/scraped/responses/, to debug
    a scrape. Off by default.

    Commands:
      providers                   Each provider's state: credentials, and ScreenScraper's account limits
      game <system>/<rel path>    Scrapes one game (scanning its system first if it isn't in the library)
      system [--only=no-cover|no-screenshot|not-recent] <system>
                                  Scrapes every game of a system, or only those without a front cover, without a
                                  screenshot, or not scraped in the last 30 days
      missing                     Scrapes every game never scraped successfully, or with no front cover
      clear <system>/<rel path>   Clears a game's metadata, media files, matches and overrides
      show <system>/<rel path>    Prints what the library has for a game
      resume                      Carries on with batches a stopped run left unfinished
      bake                        Bakes every missing cover derivative (and removes stale ones)
      scan [--quick] [<system>]   Rescans ROM folders and media folders (every system without an argument); with
                                  --quick, media folders only for systems with new games, as F5 does in the app
      ss-systems                  Lists ScreenScraper's systems against each system's screenscraper_id
      launchbox-update [--force]  Downloads LaunchBox's database (about 110 MB) and indexes it in
                                  CacheDir/launchbox/, or checks for a newer one if the copy is a week old (--force:
                                  now). No credentials
      launchbox-info              The local copy of LaunchBox's database: its date and games. No network
      firmware [<system>]         Each system's firmware (every system with games), by its emulator, as a launch
                                  finds it: present, another version or missing. No network
      firmware download [--optional] <system>
                                  Downloads the system's missing required firmware (and optional, with --optional)
                                  from the RomM server, never replacing a file
      achievements <system> <file or folder>
                                  each file's hash as RetroAchievements knows it (no network)
      titleid ps2 <file or folder>
                                  A PS2 disc image's serial as PCSX2 names its states (R6), read from its SYSTEM.CNF
                                  (ISO, BIN/CUE, gzip, CSO, ZSO, CHD); a folder's images each, then how many had none.
                                  Reads only the images. No network
      titleid dolphin <file or folder>
                                  A GameCube or Wii disc image's save target (R7): a GameCube game's code, a Wii game's
                                  title from its game partition's ticket, else its code (ISO, GCM, CISO, GCZ, WBFS; RVZ
                                  and WIA their code alone); a folder's images each. Reads only the images. No network
      titleid n3ds <file or folder>
                                  A 3DS ROM's title id (R8), from its NCSD's or NCCH's header (3DS, CCI, CXI, APP, and
                                  Azahar's compressed ZCCI and ZCXI); a folder's ROMs each. Reads only the ROMs. No network
      titleid wiiu <file or folder>
                                  A Wii U game's save target (R11), from its name's [title id] or a WUA's list (a WUX is
                                  encrypted: none); a folder's games each. Reads only the games. No network
      titleid vita <file or folder>
                                  A Vita game's save folder's name (R11), from its param.sfo (VPK, ZIP, or a game's
                                  folder); a folder's packages each. Reads only the packages. No network

    Models (M6; no network):
      import-model --from=<file> <system>/<rel path>
                                  Imports a .glb, an OBJ zip (.obj, .mtl, textures) or an .obj as the game's model:
                                  converted, fitted to the per-game budget, put in its model slot and indexed
      remove-model <system>/<rel path>
                                  Removes the game's own model (it shows its system's template again)
      inspect-model [--kind=game|template|system] <file>
                                  Checks a model against the spec and budgets without importing it
      models-log                  Prints the model log (rejected and over-budget models, imports)

    Gamelists (2026-10-04; no network):
      import-gamelist [--from=<file>] <system>
                                  Imports an ES-DE gamelist.xml (the system's own, found in its ROM folders or
                                  ~/ES-DE/gamelists/<system>/, or --from): titles and metadata as your own edits,
                                  favourites and ScreenScraper matches, filling only what's missing; its thumbnails,
                                  images, marquees, videos and manuals copied in as covers, screenshots, logos,
                                  videos and manuals

    RomM (2026-12-08; A5 RomM):
      romm [status]               The RomM server's state: whether it answers, its version, whether it takes the
                                  token, and its platforms and games
      romm platforms              Each of its platforms: id, slug, games, IGDB and ScreenScraper ids, folder
      romm sync                   Brings the RomM catalogue (DataDir/romm/catalogue.db) up to date with the server
                                  and puts its games in the library: how many were added, linked to local games
                                  and removed, and the platforms no system takes
      romm download <system>/<rel path>
                                  Downloads a game only on the RomM server into its system's first ROM folder
                                  (resuming a stopped download, checking RomM's hash), and makes it a local game
      romm art                    Gets the RomM server's art and metadata for its games RomM hasn't given them yet,
                                  from RomM alone, as the launcher does after a sync
      romm link --profile=<id> (--code=<code> | --username=<name>)
                                  Links a profile to its own RomM account (R2), by the pairing code RomM shows its
                                  user, or by its username and password (asked for, hidden; used once to make the
                                  profile's token, never kept); the token goes in secrets.toml under the profile
      romm unlink --profile=<id>  Revokes the profile's RomM token and forgets the link
      romm saves status|pull|push|kept --profile=<id> <system>/<rel path>
                                  A game's saves for a linked profile (R2): where they stand (no network); a pull, as
                                  before a launch (conflicts listed, left); a push, as after a game (this computer's
                                  save wins a conflict, the server's kept); its kept copies. A PC game's are its
                                  profile's copy (R3): the game's folders get a pull at its next launch, and a push adds
                                  the game to RomM when it isn't there
      romm saves pass             Every linked profile's games with saves, both ways, conflicts left; PC games RomM
                                  doesn't have are added once they have saves
      romm probe <METHOD> <path> [--json=<text>|--json=@<file>] [--form=<k>=<v>]... [--file=<field>=<path>]...
                 [--out=<file>] [--no-token]
                                  One request to the server as it is, with the token (masked), printing the status,
                                  headers and body: for recording RomM's answers. It can write and delete: test data only

    Themes (2026-10-16; A6 Downloading themes):
      inspect-theme [--json] <folder>
                                  Checks a theme as the app loads it, and its models against the spec and budgets;
                                  --json also prints the list's covers block for it. No network
      themes [list]               The theme list, refreshed (git), and what's installed of each theme
      themes install [--replace] <id>
                                  Clones the theme at the commit the list pins into ConfigDir/themes/<id>/;
                                  --replace first moves a theme of that id that isn't the listed one to the backups
      themes update [--discard-changes] <id>
                                  Brings it to the commit the list pins; --discard-changes overwrites your edits
      themes remove <id>          Deletes it
      --themes-list=<folder> reads the list from a folder, as it is, instead of fetching it.

    <rel path> is the ROM's path under its system's ROM folder, as on disk: megadrive/Sonic the Hedgehog 3 (Europe).md
    Credentials: ConfigDir/secrets.toml ([screenscraper] dev_id, dev_password, username, password;
    [steamgriddb] api_key; [igdb] client_id, client_secret; [romm] token), or ODYSSEY_* environment variables. The Steam store
    ("steam") needs none; it looks up systems with steam_store = true (Windows and Steam) by title. LaunchBox
    ("launchbox") needs none either; it looks up systems with launchbox_platforms in its local copy.
    """;

Console.OutputEncoding = System.Text.Encoding.UTF8;
var arguments = args.ToList();
string? userDir = null;
string? from = null;
var saveResponses = false;
var json = false;
var replace = false;
var discardChanges = false;
var quick = false;
var force = false;
string? themesList = null;
var kind = ModelKind.PerGame;
var only = SystemScrapeFilter.All;
foreach (var argument in arguments.ToList())
{
    if (argument.StartsWith("--user-dir=", StringComparison.Ordinal))
    {
        userDir = Path.GetFullPath(argument["--user-dir=".Length..]);
        arguments.Remove(argument);
    }
    else if (argument == "--save-responses")
    {
        saveResponses = true;
        arguments.Remove(argument);
    }
    else if (argument is "--json" or "--replace" or "--discard-changes" or "--quick" or "--force")
    {
        force |= argument == "--force";
        json |= argument == "--json";
        replace |= argument == "--replace";
        discardChanges |= argument == "--discard-changes";
        quick |= argument == "--quick";
        arguments.Remove(argument);
    }
    else if (argument.StartsWith("--themes-list=", StringComparison.Ordinal))
    {
        themesList = Path.GetFullPath(argument["--themes-list=".Length..]);
        arguments.Remove(argument);
    }
    else if (argument.StartsWith("--from=", StringComparison.Ordinal))
    {
        from = Path.GetFullPath(argument["--from=".Length..]);
        arguments.Remove(argument);
    }
    else if (argument.StartsWith("--kind=", StringComparison.Ordinal))
    {
        kind = argument["--kind=".Length..] switch
        {
            "template" => ModelKind.GameTemplate,
            "system" => ModelKind.SystemModel,
            _ => ModelKind.PerGame,
        };
        arguments.Remove(argument);
    }
    else if (argument.StartsWith("--only=", StringComparison.Ordinal))
    {
        SystemScrapeFilter? filter = argument["--only=".Length..] switch
        {
            "no-cover" => SystemScrapeFilter.NoCover,
            "no-screenshot" => SystemScrapeFilter.NoScreenshot,
            "not-recent" => SystemScrapeFilter.NotRecent,
            _ => null,
        };
        if (filter is null)
        {
            Console.Error.WriteLine($"Unknown {argument}: use no-cover, no-screenshot or not-recent.");
            return 2;
        }

        only = filter.Value;
        arguments.Remove(argument);
    }
}

if (arguments.Count == 0 || arguments[0] is "help" or "-h" or "--help")
{
    Console.WriteLine(Usage);
    return arguments.Count == 0 ? 2 : 0;
}

var home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
var paths = userDir is null ? PlatformPaths.Detect(AppContext.BaseDirectory) : PlatformPaths.InOneFolder(userDir, home);

// The theme commands need neither the config nor the library.
if (arguments[0] is "inspect-theme" or "themes")
{
    using var cancel = new CancellationTokenSource();
    Console.CancelKeyPress += (_, e) =>
    {
        e.Cancel = true;
        cancel.Cancel();
    };
    try
    {
        return arguments[0] == "inspect-theme"
            ? ThemeCommands.Inspect(Require(arguments.Count > 1 ? string.Join(' ', arguments.Skip(1)) : null), json)
            : await ThemeCommands.RunAsync(paths, themesList, arguments.Skip(1).ToList(), replace, discardChanges, cancel.Token);
    }
    catch (OperationCanceledException)
    {
        Console.WriteLine("Stopped.");
        return 1;
    }
    catch (ArgumentException e)
    {
        Console.Error.WriteLine(e.Message);
        return 2;
    }
}
var loaded = new ConfigLoader().Load(ConfigSources.FromDirectory(paths.ConfigDir, paths.HomeDir) with { FileExists = null });
var accounts = ProviderAccounts.Load(paths.ConfigDir, builtIn: ProviderAccounts.BuiltIn);
foreach (var diagnostic in loaded.Diagnostics.Concat(accounts.Diagnostics).Where(d => d.Severity != Severity.Info))
{
    Console.Error.WriteLine(diagnostic);
}

Console.WriteLine($"Config: {paths.ConfigDir}");
Console.WriteLine($"Data:   {paths.DataDir}");
Console.WriteLine($"Media:  {MediaFolder.Of(loaded.Config.Settings, paths.DataDir)}");

// The RomM commands need the config and the token; only sync and download need the library.
if (arguments[0] == "romm" && !(arguments.Count > 1 && arguments[1] is "sync" or "download" or "art" or "link" or "unlink" or "saves"))
{
    using var cancelRomm = new CancellationTokenSource();
    Console.CancelKeyPress += (_, e) =>
    {
        e.Cancel = true;
        cancelRomm.Cancel();
    };
    return await RommCommands.RunAsync(loaded.Config.Settings.Romm, accounts.Accounts, arguments.Skip(1).ToList(), cancelRomm.Token);
}

using var stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;
    Console.WriteLine("Stopping after the games in progress; `resume` carries on.");
    stop.Cancel();
};

using var library = await LibraryService.OpenAsync(loaded.Config, paths.DataDir, null, CancellationToken.None);
library.IndexMedia = true;
library.Steam = PlatformServices.CreateSteamClient();
var log = new ConsoleLog();
var service = new ScrapeService(new ScrapeServiceOptions
{
    Library = library,
    Paths = paths,
    Accounts = accounts.Accounts,
    Log = log,
    ImageDecoder = PlatformServices.CreateImageDecoder(),
    SaveResponses = saveResponses,
});
service.ProviderNotice += (_, e) => Console.WriteLine($"  ! {e.Notice.Message}");
service.GameScraped += (_, e) =>
{
    var r = e.Result;
    var providers = r.Providers.Count == 0 ? "-" : string.Join(',', r.Providers);
    var media = r.Media.Count == 0 ? "no media" : string.Join(", ", r.Media.Select(k => r.MediaSources.TryGetValue(k, out var p) ? $"{k} from {p}" : k));
    Console.WriteLine($"  {r.Game.SystemId}/{r.Game.PathKey}: {r.Status} ({providers}; {media})");
    foreach (var entry in r.Log.Where(l => l.Detail is not null))
    {
        Console.WriteLine($"      {entry.Provider}: {entry.Status}: {entry.Detail}");
    }
};
service.Progress += (_, e) =>
{
    if (e.Current is null && e.Done > 0 && (e.Done % 10 == 0 || e.Done == e.Total))
    {
        Console.WriteLine($"  [{e.Done}/{e.Total}] {e.Failed} failed");
    }
};

try
{
    var argument = arguments.Count > 1 ? string.Join(' ', arguments.Skip(1)) : null;
    switch (arguments[0])
    {
        case "providers":
            await Providers();
            return 0;
        case "romm" when arguments[1] == "art":
            {
                Console.WriteLine($"{await service.CountRommAsync(stop.Token)} games want RomM's art.");
                var result = await service.ScrapeRommAsync(stop.Token);
                Console.WriteLine($"Done: {result.Done - result.Failed} of {result.Total} games, {result.Failed} failed.");
                return result.Failed > 0 ? 1 : 0;
            }

        case "romm" when arguments[1] == "saves":
            {
                var gameArgument = arguments.Skip(3).Where(a => !a.StartsWith("--", StringComparison.Ordinal)).ToList();
                GameKey? saveGame = gameArgument.Count > 0 ? Key(string.Join(' ', gameArgument)) : null;
                return await RommCommands.SavesAsync(loaded.Config, accounts.Accounts, library, paths.CacheDir, [.. arguments.Skip(2)], saveGame, stop.Token);
            }

        case "romm" when arguments[1] is "link" or "unlink":
            return await RommCommands.LinkAsync(loaded.Config, paths, accounts.Accounts, library, [.. arguments.Skip(1)], stop.Token);
        case "romm" when arguments[1] == "download":
            return await RommCommands.DownloadAsync(
                loaded.Config.Settings.Romm, accounts.Accounts, library, Key(Require(arguments.Count > 2 ? string.Join(' ', arguments.Skip(2)) : null)), stop.Token);
        case "romm":
            return await RommCommands.SyncAsync(loaded.Config.Settings.Romm, accounts.Accounts, library, stop.Token);
        case "game":
            {
                var key = await EnsureGame(Require(argument));
                return Report(await service.ScrapeGameAsync(key, stop.Token));
            }

        case "system":
            await EnsureScanned(Require(argument));
            return Report(await service.ScrapeSystemAsync(Require(argument), only, stop.Token));
        case "missing":
            return Report(await service.ScrapeAllMissingAsync(stop.Token));
        case "resume":
            {
                var results = await service.ResumeAsync(stop.Token);
                Console.WriteLine(results.Count == 0 ? "Nothing to resume." : $"Resumed {results.Count} batch(es).");
                return results.Select(Report).DefaultIfEmpty(0).Max();
            }

        case "clear":
            {
                var key = Key(Require(argument));
                var result = await service.ClearGameAsync(key, stop.Token);
                Console.WriteLine(result.Found ? $"Cleared: {result.FilesDeleted} file(s) deleted." : "Not in the library; its user data was cleared anyway.");
                foreach (var kept in result.KeptSharedArt)
                {
                    Console.WriteLine($"  Kept {kept}: another game uses it too.");
                }

                return 0;
            }

        case "show":
            return await Show(Key(Require(argument)));
        case "launchbox-info":
            LaunchBoxInfo(service.LaunchBox!);
            return 0;
        case "launchbox-update":
            {
                var database = service.LaunchBox!;
                var clock = System.Diagnostics.Stopwatch.StartNew();
                var phase = string.Empty;
                var tenth = -1;
                database.UpdateProgress += (_, e) =>
                {
                    var p = e.Progress;
                    var step = p.Total > 0 ? p.Done * 10 / p.Total : -1;
                    if (p.Phase != phase || step != tenth)
                    {
                        (phase, tenth) = (p.Phase, step);
                        Console.WriteLine(p.Total > 0
                            ? $"  {p.Phase}: {p.Done:N0} of {p.Total:N0} MB ({clock.Elapsed.TotalSeconds:0} s)"
                            : $"  {p.Phase}: {p.Done:N0} MB ({clock.Elapsed.TotalSeconds:0} s)");
                    }
                };
                using var cancelUpdate = stop.Token.Register(database.CancelUpdate);
                var outcome = await database.UpdateAsync(force, CancellationToken.None);
                Console.WriteLine($"{outcome} in {clock.Elapsed.TotalSeconds:0.0} s.");
                LaunchBoxInfo(database);
                return 0;
            }

        case "bake":
            {
                var summary = await service.Derivatives.BakeMissingAsync(null, stop.Token);
                Console.WriteLine($"Images: {summary.Images}; baked {summary.Baked}, already baked {summary.AlreadyBaked}, failed {summary.Failed}, stale removed {summary.Pruned} ({summary.Elapsed.TotalSeconds:0.0} s)");
                return summary.Failed > 0 ? 1 : 0;
            }

        case "scan":
            {
                // Systems are scanned in parallel: a start line shows what's still running if the scan seems stuck.
                var clock = System.Diagnostics.Stopwatch.StartNew();
                var progress = new InlineProgress<JobProgress>(p =>
                {
                    if (p.Phase == "scanning")
                    {
                        Console.WriteLine($"  [{clock.Elapsed.TotalSeconds,6:0.0} s] started {p.Current}");
                    }
                });
                var summary = await library.RescanAsync(argument, quick ? RescanMedia.SystemsWithNewGames : RescanMedia.All, progress, stop.Token);
                if (summary.Timings is { Count: > 0 } timings)
                {
                    Console.WriteLine();
                    Console.WriteLine($"{"System",-32} {"Listing",9} {"Media",9} {"Files",9} {"Playlists",9}");
                    foreach (var t in timings.OrderByDescending(t => t.Total))
                    {
                        Console.WriteLine($"{t.Name,-32} {t.Listing.TotalSeconds,7:0.0} s {t.Media.TotalSeconds,7:0.0} s {t.FilesSeen,9:N0} {t.PlaylistsRead,9:N0}");
                    }

                    Console.WriteLine();
                }

                Console.WriteLine($"Scanned: {summary.Added} added, {summary.Updated} updated, {summary.Removed} removed, {summary.Unchanged} unchanged ({summary.Elapsed.TotalSeconds:0.0} s)");
                Console.WriteLine($"Scan log: {library.ScanLogPath()}");
                return 0;
            }

        case "ss-systems":
            return await ScreenScraperSystems();
        case "import-model":
            return await ImportModel(await EnsureGame(Require(argument)), from ?? throw new ArgumentException("Give the model file with --from=<file>."));
        case "remove-model":
            {
                var result = await Models().RemoveGameModelAsync(Key(Require(argument)), stop.Token);
                Console.WriteLine(result.Status switch
                {
                    ModelRemoveStatus.Removed => "Removed: the game shows its system's template again.",
                    _ => "The game has no model of its own.",
                });
                return result.Status == ModelRemoveStatus.Removed ? 0 : 1;
            }

        case "inspect-model":
            {
                var file = Path.GetFullPath(Require(argument));
                var prepared = ModelImportService.Prepare(file, kind, PlatformServices.CreateImageDecoder(), Path.Combine(paths.CacheDir, ModelCache.FolderName, "scratch"));
                PrintModel(prepared.Processed?.Report, prepared.Converted, prepared.Messages);
                return prepared.Processed?.Report.Accepted == true ? 0 : 1;
            }

        case "achievements" when arguments.Count > 2:
            return AchievementHashes(arguments[1], arguments[2]);
        case "titleid" when arguments.Count > 2 && arguments[1] is "ps2" or "dolphin" or "n3ds" or "wiiu" or "vita" or "ps3" or "xbox360":
            return TitleIds(arguments[1], Path.GetFullPath(string.Join(' ', arguments.Skip(2))));
        case "firmware":
            return await FirmwareCommands.RunAsync(loaded.Config, library, paths, accounts.Accounts, [.. arguments.Skip(1)], stop.Token);
        case "import-gamelist":
            return await ImportGamelist(Require(argument), from);
        case "models-log":
            {
                var lines = ModelLog.ReadRecent(paths.DataDir, 400);
                Console.WriteLine(lines.Count == 0 ? $"The model log is empty ({ModelLog.PathIn(paths.DataDir)})." : $"{ModelLog.PathIn(paths.DataDir)}:");
                foreach (var line in lines)
                {
                    Console.WriteLine("  " + line);
                }

                return 0;
            }
        default:
            Console.Error.WriteLine($"Unknown command '{arguments[0]}'.");
            Console.WriteLine(Usage);
            return 2;
    }
}
catch (OperationCanceledException)
{
    Console.WriteLine("Stopped.");
    return 1;
}
catch (ArgumentException e)
{
    Console.Error.WriteLine(e.Message);
    return 2;
}
finally
{
    service.Dispose();
}

static string Require(string? argument) =>
    argument ?? throw new ArgumentException("This command needs an argument; see `odyssey-scrape help`.");

GameKey Key(string systemAndPath)
{
    var slash = systemAndPath.IndexOfAny(['/', '\\']);
    if (slash <= 0)
    {
        throw new ArgumentException("Give the game as <system>/<rel path>, e.g. megadrive/Sonic the Hedgehog 3 (Europe).md");
    }

    return new GameKey(systemAndPath[..slash], PathKeys.ToPathKey(PathKeys.ToRelPath(systemAndPath[(slash + 1)..])));
}

async Task EnsureScanned(string systemId)
{
    if (loaded.Config.FindSystem(systemId) is null)
    {
        throw new ArgumentException($"'{systemId}' isn't an enabled system.");
    }

    var systems = await library.GetSystemsAsync(stop.Token);
    if (systems.First(s => s.SystemId == systemId).ScannedAt is null)
    {
        Console.WriteLine($"Scanning {systemId} first...");
        await library.RescanAsync(systemId, null, stop.Token);
    }
}

async Task<GameKey> EnsureGame(string systemAndPath)
{
    var key = Key(systemAndPath);
    if (await library.GetGameAsync(key, stop.Token) is null)
    {
        await EnsureScanned(key.SystemId);
        if (await library.GetGameAsync(key, stop.Token) is null)
        {
            Console.WriteLine($"Scanning {key.SystemId}...");
            await library.RescanAsync(key.SystemId, null, stop.Token);
        }
    }

    return await library.GetGameAsync(key, stop.Token) is null
        ? throw new ArgumentException($"'{systemAndPath}' isn't in {key.SystemId}'s ROM folders.")
        : key;
}

ModelImportService Models() => new(library, paths, PlatformServices.CreateImageDecoder());

async Task<int> ImportModel(GameKey key, string file)
{
    var result = await Models().ImportGameModelAsync(key, file, stop.Token);
    Console.WriteLine(result.Status switch
    {
        ModelImportStatus.Imported => $"Imported{(result.Converted ? " (converted from OBJ)" : string.Empty)}: {library.MediaPath(result.ModelPath!)}",
        ModelImportStatus.Rejected => "Rejected: nothing was changed.",
        ModelImportStatus.Unsupported => "Not imported:",
        _ => "Not imported: the game isn't in the library.",
    });
    PrintModel(result.Report, result.Converted, result.Messages);
    return result.Status == ModelImportStatus.Imported ? 0 : 1;
}

static void PrintModel(ModelReport? report, bool converted, IReadOnlyList<string> messages)
{
    foreach (var message in messages)
    {
        Console.WriteLine($"  {(converted ? "OBJ: " : string.Empty)}{message}");
    }

    if (report is null)
    {
        return;
    }

    Console.WriteLine("  " + report.Summary());
    Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"  Size {report.Size[0]:0.###} × {report.Size[1]:0.###} × {report.Size[2]:0.###}; largest texture {report.LargestTextureSide}²; joints {report.Joints}; morph targets {report.MorphTargets}"));
    foreach (var error in report.Errors)
    {
        Console.WriteLine($"  error: {error}");
    }

    foreach (var warning in report.Warnings)
    {
        Console.WriteLine($"  warning: {warning}");
    }

    foreach (var note in report.Notes)
    {
        Console.WriteLine($"  note: {note}");
    }
}

async Task<int> ImportGamelist(string systemId, string? file)
{
    await EnsureScanned(systemId);
    var gamelists = new GamelistImportService(library, paths, service.Derivatives);
    if (file is null)
    {
        var found = await gamelists.FindAsync(systemId, stop.Token);
        if (found.Count == 0)
        {
            Console.Error.WriteLine($"No gamelist.xml for {systemId}: give one with --from=<file>.");
            return 1;
        }

        file = found[0];
        foreach (var other in found.Skip(1))
        {
            Console.WriteLine($"  Also found {other} (use --from to import it instead).");
        }
    }

    var plan = await gamelists.PlanAsync(systemId, file, stop.Token);
    if (plan.Error is not null)
    {
        Console.Error.WriteLine(plan.Error);
        return 1;
    }

    var kinds = string.Join(", ", plan.FilesByKind().Select(k => $"{k.Value} {k.Key}"));
    Console.WriteLine($"{file}: {plan.Entries} game(s), {plan.InLibrary} in the library, {plan.NotInLibrary} not; {plan.Hidden} hidden (not imported).");
    Console.WriteLine($"  To import: metadata for {plan.WithMetadata}, {plan.Favourites} favourite(s), {plan.Matches} ScreenScraper match(es), {plan.Files} file(s){(kinds.Length > 0 ? $" ({kinds})" : string.Empty)}.");
    var lastReported = -1;
    var progress = new InlineProgress<JobProgress>(p =>
    {
        var step = p.Total == 0 ? 0 : p.Done * 20 / p.Total;
        if (step != lastReported)
        {
            lastReported = step;
            Console.WriteLine($"  [{p.Done}/{p.Total}] files");
        }
    });
    var result = await gamelists.ImportAsync(plan, progress, null, stop.Token);
    var copied = string.Join(", ", result.Copied.Select(k => $"{k.Value} {k.Key}"));
    Console.WriteLine($"Imported: metadata for {result.MetadataGames}, {result.Favourites} favourite(s), {result.Matches} match(es); copied {result.CopiedTotal} file(s){(copied.Length > 0 ? $" ({copied})" : string.Empty)}, {result.AlreadyThere} already there, {result.Missing} missing, {result.Unreadable} unreadable.");
    return 0;
}

void LaunchBoxInfo(LaunchBoxDatabase database)
{
    if (database.Info is not { } info)
    {
        Console.WriteLine($"No copy of LaunchBox's database ({database.IndexPath}): `launchbox-update` downloads it.");
        return;
    }

    var size = new FileInfo(database.IndexPath).Length / (1024.0 * 1024.0);
    Console.WriteLine($"LaunchBox: {info.Games:N0} games, published {info.Published?.ToLocalTime().ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture) ?? "(unknown)"}, " +
        $"checked {info.Checked.ToLocalTime().ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture)}; {database.IndexPath} ({size:0} MB)");
}

int Report(ScrapeBatchResult result)
{
    if (result.BatchId == 0 && result.Total == 0)
    {
        Console.WriteLine("Nothing was scraped: no provider has credentials.");
        return 1;
    }

    var state = result.Paused ? "paused" : result.Cancelled ? "cancelled" : "done";
    Console.WriteLine($"Batch {result.BatchId} ({result.Kind}): {state}. {result.Done} of {result.Total} games, {result.Failed} failed.");
    return result.Failed > 0 || result.Paused || result.Cancelled ? 1 : 0;
}

async Task Providers()
{
    foreach (var provider in service.GetProviders())
    {
        var note = provider.InOrder ? string.Empty : " (not in [scraping] provider or fallback)";
        Console.WriteLine($"{provider.DisplayName}: {provider.State}{note}");
        if (provider.Message is not null)
        {
            Console.WriteLine($"  {provider.Message}");
        }
    }

    if (service.Scrapers[ScraperIds.ScreenScraper] is ScreenScraperScraper screenScraper && screenScraper.Unavailable is null)
    {
        await screenScraper.PrepareAsync(stop.Token);
        if (screenScraper.Limits is { } limits)
        {
            Console.WriteLine(string.Create(CultureInfo.InvariantCulture,
                $"ScreenScraper account: {limits.MaxThreads} thread(s), {limits.PerMinute} a minute; today {limits.Today} of {limits.PerDay} requests, {limits.KoToday} of {limits.KoPerDay} not found"));
        }
    }

    var order = loaded.Config.Settings.Scraping.ProviderOrder;
    Console.WriteLine($"Order: {string.Join(" > ", order)}; media: {string.Join(", ", loaded.Config.Settings.Scraping.Media)}");
}

async Task<int> Show(GameKey key)
{
    var game = await library.GetGameAsync(key, stop.Token);
    if (game is null)
    {
        Console.WriteLine("Not in the library.");
        return 1;
    }

    Console.WriteLine($"{game.Title}  ({game.Key.SystemId}/{game.RelPath})");
    Console.WriteLine(game.Scrape is { } s ? $"  Scraped: {s.Status} by {string.Join(',', s.Providers)} at {s.ScrapedAt.ToLocalTime():yyyy-MM-dd HH:mm}" : "  Never scraped");
    if (game.Metadata is { } m)
    {
        Console.WriteLine($"  Released {m.ReleaseDate}; developer {m.Developer}; publisher {m.Publisher}; genre {m.Genre}; players {m.Players}; rating {m.Rating:0.00} (from {m.Source})");
        Console.WriteLine($"  Age ratings: {AgeRatings.Format(m.AgeRatings) ?? "none"}");
        Console.WriteLine($"  {m.Description}");
    }

    var row = (await library.GetGamesAsync(key.SystemId, stop.Token)).Games.FirstOrDefault(g => g.GameId == game.GameId);
    if (row.CoverPath is not null)
    {
        var derivative = TextureDerivatives.PathFor(paths.CacheDir, row.CoverPath, row.CoverSizeBytes, row.CoverMtimeMs);
        Console.WriteLine($"  Cover: {library.MediaPath(row.CoverPath)} (derivative {(File.Exists(derivative) ? "baked" : "missing")})");
    }

    return 0;
}

async Task<int> ScreenScraperSystems()
{
    if (service.Scrapers[ScraperIds.ScreenScraper] is not ScreenScraperScraper screenScraper || screenScraper.Unavailable is not null)
    {
        Console.WriteLine((service.Scrapers[ScraperIds.ScreenScraper] as ScreenScraperScraper)?.Unavailable ?? "ScreenScraper isn't available.");
        return 1;
    }

    var systems = await screenScraper.ListSystemsAsync(stop.Token);
    Console.WriteLine($"ScreenScraper lists {systems.Count} systems.");
    var problems = 0;
    foreach (var system in loaded.Config.Systems)
    {
        var names = system.ScreenScraperId is { } id && systems.TryGetValue(id, out var found) ? string.Join(" / ", found) : "(not listed)";
        Console.WriteLine($"  {system.Id,-14} {system.ScreenScraperId,4}  {system.Name,-32} ScreenScraper: {names}");
        if (names == "(not listed)")
        {
            problems++;
        }
    }

    // What no system uses, so a system without an id (or with a wrong one) can be given one.
    var used = loaded.Config.Systems.Select(system => system.ScreenScraperId).OfType<int>().ToHashSet();
    Console.WriteLine("Not used by any system:");
    foreach (var (id, names) in systems)
    {
        if (!used.Contains(id))
        {
            Console.WriteLine($"  {id,4}  {string.Join(" / ", names)}");
        }
    }

    return problems == 0 ? 0 : 1;
}

/// <summary>Warnings and errors to stderr, already redacted by the service.</summary>
// achievements <system>: each file's hash as RetroAchievements knows it (A5 "RetroAchievements"), to compare with its list.
static int AchievementHashes(string system, string path)
{
    var files = Directory.Exists(path) ? Directory.EnumerateFiles(path).Order(StringComparer.OrdinalIgnoreCase).ToList() : [path];
    var none = 0;
    foreach (var file in files)
    {
        var timer = System.Diagnostics.Stopwatch.StartNew();
        string? hash = null;
        var why = string.Empty;
        try
        {
            hash = Launcher.Core.RetroAchievements.RaService.ReadHash(system, file, []);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            why = $"  ({e.Message})";
        }

        none += hash is null ? 1 : 0;
        Console.WriteLine($"{hash ?? "-",-32} {timer.ElapsedMilliseconds,5} ms  {Path.GetFileName(file)}{why}");
    }

    Console.WriteLine($"{files.Count - none} of {files.Count} with a hash.");
    return none == 0 ? 0 : 1;
}

// titleid ps2|dolphin|n3ds|wiiu|vita|ps3|xbox360: each image's serial (TitleId.ReadPs2, R6), save target (TitleId.ReadDolphin, R7;
// ReadWiiU, R11), title id (ReadN3ds, R8) or save folder (ReadVitaSave, R11), timed, as the sync reads it.
static int TitleIds(string kind, string path)
{
    var files = Directory.Exists(path) ? Directory.EnumerateFiles(path).Order(StringComparer.OrdinalIgnoreCase).ToList() : [path];
    var none = 0;
    foreach (var file in files)
    {
        var timer = System.Diagnostics.Stopwatch.StartNew();
        var serial = kind switch
        {
            "ps2" => Launcher.Core.Launching.TitleId.ReadPs2(file),
            "n3ds" => Launcher.Core.Launching.TitleId.ReadN3ds(file),
            "wiiu" => Launcher.Core.Launching.TitleId.ReadWiiU(file),
            "vita" => Launcher.Core.Launching.TitleId.ReadVitaSave(file, string.Empty),
            "ps3" => Launcher.Core.Launching.Saves.SigilSaves.ReadConsoleId(Launcher.Core.Launching.Saves.SigilSaves.Ps3Game(file, null, "00000001")),
            "xbox360" => Launcher.Core.Launching.Saves.SigilSaves.ReadConsoleId(Launcher.Core.Launching.Saves.SigilSaves.Xbox360Game(file, null, null, edge: false)),
            _ => Launcher.Core.Launching.TitleId.ReadDolphin(file),
        };
        none += serial is null ? 1 : 0;
        Console.WriteLine($"{serial ?? "-",-18} {timer.ElapsedMilliseconds,5} ms  {Path.GetFileName(file)}");
    }

    Console.WriteLine($"{files.Count - none} of {files.Count} with {kind switch { "ps2" => "a serial", "n3ds" or "ps3" or "xbox360" => "a title id", "vita" => "a save folder", _ => "a save target" }}.");
    return none == 0 ? 0 : 1;
}

internal sealed class ConsoleLog : ILog
{
    public void Write(LogLevel level, string message)
    {
        if (level != LogLevel.Info)
        {
            Console.Error.WriteLine($"  {level}: {message}");
        }
        else
        {
            Console.WriteLine($"  {message}");
        }
    }
}

/// <summary>Progress reported on the caller's thread (Progress&lt;T&gt; would post to the thread pool, out of order).</summary>
internal sealed class InlineProgress<T>(Action<T> report) : IProgress<T>
{
    public void Report(T value) => report(value);
}

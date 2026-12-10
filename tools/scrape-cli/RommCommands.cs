using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

/// <summary>
/// <c>romm status</c>, <c>romm platforms</c>, <c>romm sync</c>, <c>romm download</c> and <c>romm art</c> (2026-12-08, A5 RomM): the RomM server <c>[romm]</c> names, checked
/// with the token from secrets.toml or ODYSSEY_ROMM_TOKEN, for live tests. Nothing printed contains the token.
/// </summary>
internal static class RommCommands
{
    public static async Task<int> RunAsync(RommSettings settings, ProviderAccounts accounts, IReadOnlyList<string> arguments, CancellationToken cancellationToken)
    {
        var command = arguments.Count > 0 ? arguments[0] : "status";
        if (command is not ("status" or "platforms"))
        {
            Console.Error.WriteLine($"Unknown romm command '{command}': use status, platforms, sync, download or art.");
            return 2;
        }

        if (settings.Url is null)
        {
            Console.Error.WriteLine("RomM is off: set [romm] url in settings.toml (\"http://<server>:<port>\").");
            return 1;
        }

        var status = await new RommConnection().CheckAsync(settings, accounts.RommToken, cancellationToken);
        Console.WriteLine($"RomM at {settings.Url}: {RommConnection.Describe(status)}");
        if (status.State != RommState.Online)
        {
            return 1;
        }

        if (command == "platforms")
        {
            await PrintPlatformsAsync(settings, accounts.RommToken!, cancellationToken);
        }

        return 0;
    }

    /// <summary>Syncs the catalogue with the server, then applies it to the library.</summary>
    public static async Task<int> SyncAsync(RommSettings settings, ProviderAccounts accounts, LibraryService library, CancellationToken cancellationToken)
    {
        if (settings.Url is null || accounts.RommToken is null)
        {
            Console.Error.WriteLine("RomM needs [romm] url in settings.toml and a token in secrets.toml ([romm] token) or ODYSSEY_ROMM_TOKEN.");
            return 1;
        }

        using var romm = new RommService(library, () => accounts.RommToken, log: new ConsoleLog());
        var started = DateTime.UtcNow;
        var outcome = await romm.SyncAsync(null, cancellationToken);
        var sync = outcome.Catalogue;
        Console.WriteLine($"Catalogue: {sync.Roms} games on {sync.Platforms} platforms; {sync.Fetched} fetched, {sync.Removed} removed ({(DateTime.UtcNow - started).TotalSeconds:0.0} s).");
        var r = outcome.Library.Library;
        Console.WriteLine($"Library: {r.Added} remote games added, {r.Updated} updated, {r.Removed} removed; {r.Linked} local games linked; media of {r.Written.Count} games indexed ({outcome.Times.Media.TotalSeconds:0.0} s).");
        foreach (var unmapped in outcome.Library.Unmapped)
        {
            Console.WriteLine($"  Not shown: {unmapped.Platform.Name} ({unmapped.Platform.Slug}, {unmapped.Platform.RomCount} games): {unmapped.Why}");
        }

        return 0;
    }

    /// <summary>Downloads a remote game, then makes it local: what was there, how long it took, and where it went.</summary>
    public static async Task<int> DownloadAsync(
        RommSettings settings, ProviderAccounts accounts, LibraryService library, GameKey game, CancellationToken cancellationToken)
    {
        if (settings.Url is null || accounts.RommToken is null)
        {
            Console.Error.WriteLine("RomM needs [romm] url in settings.toml and a token in secrets.toml ([romm] token) or ODYSSEY_ROMM_TOKEN.");
            return 1;
        }

        using var romm = new RommService(library, () => accounts.RommToken, log: new ConsoleLog());
        var plan = await romm.PlanDownloadAsync(game, cancellationToken);
        if (plan is null)
        {
            Console.Error.WriteLine($"{game.SystemId}/{game.PathKey} isn't a game only on the RomM server (`romm sync` first?).");
            return 1;
        }

        var free = plan.FreeBytes is { } bytes ? $"{bytes:N0} bytes free" : "free space unknown";
        Console.WriteLine($"{plan.Game.Title}: {plan.Files.Count} file(s), {plan.TotalBytes:N0} bytes, {plan.DoneBytes:N0} already here; into {plan.Folder} ({free}).");
        if (plan.Refusal is not null)
        {
            Console.Error.WriteLine(plan.Refusal);
            return 1;
        }

        var started = DateTime.UtcNow;
        var last = -1L;
        var progress = new Progress<RommDownloadProgress>(p =>
        {
            var tenth = p.Total == 0 ? 10 : p.Received * 10 / p.Total;
            if (tenth != last)
            {
                last = tenth;
                Console.WriteLine($"  {p.Received:N0} of {p.Total:N0} bytes");
            }
        });
        try
        {
            var local = await romm.DownloadAsync(plan, progress, cancellationToken);
            Console.WriteLine($"Downloaded in {(DateTime.UtcNow - started).TotalSeconds:0.0} s: {local.RomPath} ({(local.Remote ? "still remote" : "now a local game")}).");
            return 0;
        }
        catch (RommDownloadException e)
        {
            Console.Error.WriteLine(e.Message);
            return 1;
        }
    }

    private static RommClient Client(RommSettings settings, string token, HttpClient http)
    {
        var clock = TimeProvider.System;
        return new RommClient(
            settings.Url!,
            token,
            new ScraperHttp(http, clock, ScraperHttp.RealDelay(clock), RetryPolicy.Default, new ConsoleLog()),
            new ProviderGate(RommClient.Provider, 2, null, null, clock, ScraperHttp.RealDelay(clock)));
    }

    private static async Task PrintPlatformsAsync(RommSettings settings, string token, CancellationToken cancellationToken)
    {
        using var http = RommClient.CreateHttpClient(settings.Certificate);
        var platforms = await Client(settings, token, http).GetPlatformsAsync(cancellationToken);
        Console.WriteLine($"{"id",4}  {"slug",-24} {"games",6}  {"IGDB",5} {"SS",5}  folder");
        foreach (var platform in platforms.OrderBy(p => p.Slug, StringComparer.Ordinal))
        {
            Console.WriteLine($"{platform.Id,4}  {platform.Slug,-24} {platform.RomCount,6}  {platform.IgdbId,5} {platform.SsId,5}  {platform.FsSlug}");
        }
    }
}

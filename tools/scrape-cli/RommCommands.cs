using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

/// <summary>
/// <c>romm status</c>, <c>romm platforms</c> and <c>romm sync</c> (2026-12-08, A5 RomM): the RomM server <c>[romm]</c> names, checked
/// with the token from secrets.toml or ODYSSEY_ROMM_TOKEN, for live tests. Nothing printed contains the token.
/// </summary>
internal static class RommCommands
{
    public static async Task<int> RunAsync(RommSettings settings, ProviderAccounts accounts, IReadOnlyList<string> arguments, CancellationToken cancellationToken)
    {
        var command = arguments.Count > 0 ? arguments[0] : "status";
        if (command is not ("status" or "platforms"))
        {
            Console.Error.WriteLine($"Unknown romm command '{command}': use status, platforms or sync.");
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
    public static async Task<int> SyncAsync(RommSettings settings, ProviderAccounts accounts, LibraryService library, string dataDir, CancellationToken cancellationToken)
    {
        if (settings.Url is null || accounts.RommToken is null)
        {
            Console.Error.WriteLine("RomM needs [romm] url in settings.toml and a token in secrets.toml ([romm] token) or ODYSSEY_ROMM_TOKEN.");
            return 1;
        }

        using var http = RommClient.CreateHttpClient(settings.Certificate);
        var client = Client(settings, accounts.RommToken, http);
        var started = DateTime.UtcNow;
        RommSnapshot snapshot;
        using (var catalogue = RommCatalogue.Open(RommCatalogue.PathIn(dataDir), settings.Url, new ConsoleLog()))
        {
            var sync = await RommSync.RunAsync(client, catalogue, null, cancellationToken);
            Console.WriteLine($"Catalogue: {sync.Roms} games on {sync.Platforms} platforms; {sync.Fetched} fetched, {sync.Removed} removed ({(DateTime.UtcNow - started).TotalSeconds:0.0} s).");
            snapshot = catalogue.Read();
        }

        var result = await library.ApplyRommAsync(snapshot, cancellationToken);
        var r = result.Library;
        Console.WriteLine($"Library: {r.Added} remote games added, {r.Updated} updated, {r.Removed} removed; {r.Linked} local games linked, in {r.Systems.Count} systems.");
        foreach (var unmapped in result.Unmapped)
        {
            Console.WriteLine($"  Not shown: {unmapped.Platform.Name} ({unmapped.Platform.Slug}, {unmapped.Platform.RomCount} games): {unmapped.Why}");
        }

        return 0;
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

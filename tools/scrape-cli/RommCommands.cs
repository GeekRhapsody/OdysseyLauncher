using Launcher.Core.Config;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

/// <summary>
/// <c>romm status</c> and <c>romm platforms</c> (2026-12-08, A5 RomM): the RomM server <c>[romm]</c> names, checked
/// with the token from secrets.toml or ODYSSEY_ROMM_TOKEN, for live tests. Nothing printed contains the token.
/// </summary>
internal static class RommCommands
{
    public static async Task<int> RunAsync(RommSettings settings, ProviderAccounts accounts, IReadOnlyList<string> arguments, CancellationToken cancellationToken)
    {
        var command = arguments.Count > 0 ? arguments[0] : "status";
        if (command is not ("status" or "platforms"))
        {
            Console.Error.WriteLine($"Unknown romm command '{command}': use status or platforms.");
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

    private static async Task PrintPlatformsAsync(RommSettings settings, string token, CancellationToken cancellationToken)
    {
        using var http = RommClient.CreateHttpClient(settings.Certificate);
        var clock = TimeProvider.System;
        var client = new RommClient(
            settings.Url!,
            token,
            new ScraperHttp(http, clock, ScraperHttp.RealDelay(clock), RetryPolicy.Default, new ConsoleLog()),
            new ProviderGate(RommClient.Provider, 2, null, null, clock, ScraperHttp.RealDelay(clock)));
        var platforms = await client.GetPlatformsAsync(cancellationToken);
        Console.WriteLine($"{"id",4}  {"slug",-24} {"games",6}  {"IGDB",5} {"SS",5}  folder");
        foreach (var platform in platforms.OrderBy(p => p.Slug, StringComparer.Ordinal))
        {
            Console.WriteLine($"{platform.Id,4}  {platform.Slug,-24} {platform.RomCount,6}  {platform.IgdbId,5} {platform.SsId,5}  {platform.FsSlug}");
        }
    }
}

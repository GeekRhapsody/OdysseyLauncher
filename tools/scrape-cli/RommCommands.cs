using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

/// <summary>
/// <c>romm status</c>, <c>romm platforms</c>, <c>romm firmware</c>, <c>romm sync</c>, <c>romm download</c> and <c>romm art</c> (2026-12-08, A5 RomM): the RomM server <c>[romm]</c> names, checked
/// with the token from secrets.toml or ODYSSEY_ROMM_TOKEN, for live tests. Nothing printed or saved contains the token.
/// </summary>
internal static class RommCommands
{
    public static async Task<int> RunAsync(RommSettings settings, ProviderAccounts accounts, IReadOnlyList<string> arguments, CancellationToken cancellationToken)
    {
        var command = arguments.Count > 0 ? arguments[0] : "status";
        if (command is not ("status" or "platforms" or "firmware"))
        {
            Console.Error.WriteLine($"Unknown romm command '{command}': use status, platforms, firmware, sync, download or art.");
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
        else if (command == "firmware")
        {
            var save = arguments.Skip(1).FirstOrDefault(a => a.StartsWith("--save=", StringComparison.Ordinal))?["--save=".Length..];
            await FirmwareAsync(settings, accounts.RommToken!, save, cancellationToken);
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

    /// <summary>
    /// <c>romm firmware [--save=&lt;folder&gt;]</c> (F1, read-only): every firmware file the server lists, then a HEAD and two
    /// ranged GETs of the smallest one's content, printing the headers that say whether a download resumes. With
    /// <c>--save</c>, the raw list, the platforms and those headers are written there for fixtures; a file's bytes never are.
    /// </summary>
    private static async Task FirmwareAsync(RommSettings settings, string token, string? save, CancellationToken cancellationToken)
    {
        using var http = RommClient.CreateHttpClient(settings.Certificate);
        var firmware = await Client(settings, token, http).GetFirmwareAsync(null, cancellationToken);
        Console.WriteLine($"{firmware.Count} firmware files.");
        Console.WriteLine($"{"id",5} {"platform",8} {"size",10}  {"md5",-32} verified missing  file");
        foreach (var f in firmware.OrderBy(f => f.PlatformId).ThenBy(f => f.FileName, StringComparer.Ordinal))
        {
            Console.WriteLine($"{f.Id,5} {f.PlatformId,8} {f.FileSizeBytes,10}  {f.Md5Hash,-32} {(f.IsVerified ? "yes" : "no"),-8} {(f.MissingFromFs ? "yes" : "no"),-7}  {f.FileName}");
        }

        if (save is not null)
        {
            Directory.CreateDirectory(save);
            await File.WriteAllTextAsync(Path.Combine(save, "firmware.json"), await RawAsync(http, settings, token, "api/firmware", cancellationToken), cancellationToken);
            await File.WriteAllTextAsync(Path.Combine(save, "platforms.json"), await RawAsync(http, settings, token, "api/platforms", cancellationToken), cancellationToken);
        }

        // The smallest over 200 bytes, so a range from byte 100 is a resume, not past the end.
        if (firmware.Where(f => !f.MissingFromFs && f.FileSizeBytes > 200).MinBy(f => f.FileSizeBytes) is not { } smallest)
        {
            return;
        }

        var content = new Uri(settings.Url!, $"api/firmware/{smallest.Id}/content/{Uri.EscapeDataString(smallest.FileName)}");
        var report = new System.Text.StringBuilder();
        report.AppendLine($"Content of firmware {smallest.Id} ({smallest.FileSizeBytes} bytes):");
        string? etag = null;
        foreach (var (method, range, ifRange) in new (HttpMethod, string?, bool)[] { (HttpMethod.Head, null, false), (HttpMethod.Get, "bytes=0-99", false), (HttpMethod.Get, "bytes=100-", true) })
        {
            using var request = new HttpRequestMessage(method, content);
            request.Headers.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", token);
            if (range is not null)
            {
                request.Headers.TryAddWithoutValidation("Range", range);
            }

            if (ifRange && etag is not null)
            {
                request.Headers.TryAddWithoutValidation("If-Range", etag);
            }

            using var reply = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancellationToken);
            etag ??= reply.Headers.ETag?.ToString();
            var body = method == HttpMethod.Head ? 0 : (await reply.Content.ReadAsByteArrayAsync(cancellationToken)).Length;
            report.AppendLine($"{method} {(range ?? "(whole)")}{(ifRange ? " If-Range" : string.Empty)}: {(int)reply.StatusCode}, body {body} bytes");
            foreach (var header in reply.Headers.Concat(reply.Content.Headers))
            {
                if (header.Key is "Content-Length" or "Content-Range" or "Accept-Ranges" or "ETag" or "Last-Modified" or "Content-Type" or "Content-Disposition")
                {
                    report.AppendLine($"  {header.Key}: {string.Join(", ", header.Value)}");
                }
            }
        }

        Console.Write(report);
        if (save is not null)
        {
            await File.WriteAllTextAsync(Path.Combine(save, "content-headers.txt"), report.ToString(), cancellationToken);
        }
    }

    /// <summary>A GET's body as the server sent it, for fixtures.</summary>
    private static async Task<string> RawAsync(HttpClient http, RommSettings settings, string token, string path, CancellationToken cancellationToken)
    {
        using var request = new HttpRequestMessage(HttpMethod.Get, new Uri(settings.Url!, path));
        request.Headers.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", token);
        using var reply = await http.SendAsync(request, cancellationToken);
        reply.EnsureSuccessStatusCode();
        return await reply.Content.ReadAsStringAsync(cancellationToken);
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

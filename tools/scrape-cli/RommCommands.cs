using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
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
        if (command is not ("status" or "platforms" or "firmware" or "probe"))
        {
            Console.Error.WriteLine($"Unknown romm command '{command}': use status, platforms, firmware, probe, sync, download or art.");
            return 2;
        }

        if (settings.Url is null)
        {
            Console.Error.WriteLine("RomM is off: set [romm] url in settings.toml (\"http://<server>:<port>\").");
            return 1;
        }

        if (command == "probe")
        {
            return await ProbeAsync(settings, accounts, [.. arguments.Skip(1)], cancellationToken);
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

    /// <summary>
    /// <c>romm link --profile=&lt;id&gt; (--code=&lt;code&gt; | --username=&lt;name&gt;)</c> and <c>romm unlink --profile=&lt;id&gt;</c>
    /// (R2): a profile's own RomM account. The password is read from the console without echo, used once, and never
    /// kept; the token goes in secrets.toml under the profile, and is never printed.
    /// </summary>
    public static async Task<int> LinkAsync(
        AppConfig config, Launcher.Core.Platform.PlatformPaths paths, ProviderAccounts accounts, LibraryService library, IReadOnlyList<string> arguments, CancellationToken cancellationToken)
    {
        string? Option(string name) => arguments.LastOrDefault(a => a.StartsWith(name, StringComparison.Ordinal))?[name.Length..];
        var profile = config.Settings.Profiles.List.FirstOrDefault(p => p.Id == Option("--profile="));
        if (profile is null)
        {
            Console.Error.WriteLine($"romm {arguments[0]} needs --profile=<id>, one of: {string.Join(", ", config.Settings.Profiles.List.Select(p => p.Id))}.");
            return 2;
        }

        var romm = new RommAccounts(library, accounts.ProfileRommToken, log: new ConsoleLog());
        var writer = new ConfigWriter(paths.ConfigDir, paths.HomeDir);
        var tokenPath = new[] { ProviderAccounts.ProfilesSection, profile.Id, ProviderAccounts.ProfileRommTokenKey };
        if (arguments[0] == "unlink")
        {
            var unlinked = await romm.UnlinkAsync(profile.Id, cancellationToken);
            var removed = writer.Save([new ConfigEdit(ConfigFileKind.Secrets, tokenPath, null)]);
            Console.WriteLine(unlinked ? $"{profile.Name} is no longer linked to RomM." : $"{profile.Name} wasn't linked to RomM.");
            return removed.Saved ? 0 : Fail(removed.Problem!);
        }

        try
        {
            RommLinkResult linked;
            if (Option("--code=") is { } code)
            {
                linked = await romm.LinkWithCodeAsync(profile, code, cancellationToken);
            }
            else if (Option("--username=") is { } username)
            {
                Console.Write($"RomM password for {username}: ");
                var password = ReadHidden();
                linked = await romm.LinkWithPasswordAsync(profile, username, password, cancellationToken);
            }
            else
            {
                Console.Error.WriteLine("romm link needs --code=<code> (RomM shows it when you pair a token) or --username=<name>.");
                return 2;
            }

            var saved = writer.Save([new ConfigEdit(ConfigFileKind.Secrets, tokenPath, linked.Token)]);
            if (!saved.Saved)
            {
                return Fail(saved.Problem!);
            }

            await romm.SaveAsync(linked, cancellationToken);
            Console.WriteLine($"{profile.Name} is linked to {linked.Account.Username} on RomM (token {linked.Account.TokenId}).");
            return 0;
        }
        catch (ProviderException e)
        {
            return Fail(e.Message);
        }
    }

    /// <summary>
    /// <c>romm saves status|pull|push|kept --profile=&lt;id&gt; &lt;system&gt;/&lt;rel path&gt;</c> and <c>romm saves pass</c> (R2):
    /// a linked profile's saves of one game, or a pass over every linked profile's games. A PC game's (R3) are its
    /// profile's copy: a pull brings the server's into it, and the game's folders get it at its next launch; a push or a
    /// pass adds a PC game RomM doesn't have, with the device's token.
    /// </summary>
    public static async Task<int> SavesAsync(
        AppConfig config, ProviderAccounts accounts, LibraryService library, string cacheDir, IReadOnlyList<string> arguments, GameKey? key, CancellationToken cancellationToken)
    {
        var command = arguments.Count > 0 ? arguments[0] : "pass";
        using var manifest = new SaveManifest(Path.Combine(cacheDir, "ludusavi"), null, TimeProvider.System, null, null);
        using var romm = new RommService(library, () => accounts.RommToken, log: new ConsoleLog());
        using var sync = new RommSaveSync(library, accounts.ProfileRommToken, log: new ConsoleLog())
        {
            PcSaves = OperatingSystem.IsWindows()
                ? new PcSaves(library, new SaveLocations(manifest, PlatformServices.CreateSteamClient(), SaveRoots.Current())) { Manifest = manifest }
                : null,
            AddEntry = romm.EntryForSavesAsync,
            SyncFile = romm.SyncFileAsync,
            RommTitleId = romm.TitleIdAsync,
            RommSaveTarget = romm.SaveTargetAsync,
            SendTitleId = romm.SendTitleIdAsync,
        };
        if (command == "pass")
        {
            return Print(await sync.PassAsync(null, cancellationToken));
        }

        var profileId = arguments.LastOrDefault(a => a.StartsWith("--profile=", StringComparison.Ordinal))?["--profile=".Length..];
        var profile = config.Settings.Profiles.List.FirstOrDefault(p => p.Id == profileId);
        var game = key is { } k ? await library.GetGameAsync(k, cancellationToken) : null;
        if (profile is null || game is null || command is not ("status" or "pull" or "push" or "kept"))
        {
            Console.Error.WriteLine("romm saves status|pull|push|kept --profile=<id> <system>/<rel path> (a scanned game), or romm saves pass.");
            return 2;
        }

        switch (command)
        {
            case "status":
                var status = await sync.StatusAsync(game, profile, cancellationToken);
                Console.WriteLine($"{game.Title} for {profile.Name}: {status.State}{(status.Why is null ? string.Empty : ": " + status.Why)}{(status.Username is null ? string.Empty : $" (RomM user {status.Username})")}");
                foreach (var slot in status.Saves)
                {
                    Console.WriteLine($"  {slot.Slot,-16} {slot.State,-10} {slot.Name}{(slot.SyncedAt is { } at ? $", synced {at.ToLocalTime():yyyy-MM-dd HH:mm}" : string.Empty)}");
                }

                return 0;
            case "kept":
                foreach (var kept in await sync.KeptCopiesAsync(game, profile, cancellationToken))
                {
                    Console.WriteLine(kept.Save.Name);
                    foreach (var copy in kept.Copies)
                    {
                        Console.WriteLine($"  {copy.At.ToLocalTime():yyyy-MM-dd HH:mm:ss}  {(copy.From == Launcher.Core.Launching.Saves.KeptFrom.Here ? "this computer's" : "the server's"),-16} {copy.Md5}");
                    }
                }

                return 0;
            case "pull":
                return Print(await sync.BeforeLaunchAsync(game, profile, cancellationToken));
            default:
                return Print(await sync.AfterGameAsync(game, profile, DateTimeOffset.UtcNow, TimeSpan.Zero, cancellationToken));
        }
    }

    private static int Print(SaveSyncReport report)
    {
        Console.WriteLine($"{(report.Reached ? "Synced" : "The server wasn't reached")}{(report.TimedOut ? " (timed out)" : string.Empty)}: {report.Uploaded} sent, {report.Downloaded} brought, {report.Conflicts.Count} changed on both sides.");
        foreach (var conflict in report.Conflicts)
        {
            Console.WriteLine($"  Changed on both sides: {conflict.Name} ({conflict.Game.SystemId}, {conflict.Profile})");
        }

        foreach (var note in report.Notes)
        {
            Console.WriteLine($"  {note}");
        }

        foreach (var problem in report.Problems)
        {
            Console.Error.WriteLine($"  {problem}");
        }

        return report.Problems.Count == 0 ? 0 : 1;
    }

    private static int Fail(string message)
    {
        Console.Error.WriteLine(message);
        return 1;
    }

    /// <summary>A line typed at the console, not shown; read as typed when the input isn't a console (a pipe).</summary>
    private static string ReadHidden()
    {
        if (Console.IsInputRedirected)
        {
            return Console.ReadLine() ?? string.Empty;
        }

        var text = new System.Text.StringBuilder();
        for (var key = Console.ReadKey(intercept: true); key.Key != ConsoleKey.Enter; key = Console.ReadKey(intercept: true))
        {
            if (key.Key == ConsoleKey.Backspace)
            {
                text.Length = Math.Max(0, text.Length - 1);
            }
            else if (!char.IsControl(key.KeyChar))
            {
                text.Append(key.KeyChar);
            }
        }

        Console.WriteLine();
        return text.ToString();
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

    /// <summary>
    /// <c>romm probe &lt;METHOD&gt; &lt;path&gt; [--json=&lt;text&gt;|--json=@&lt;file&gt;] [--form=&lt;k&gt;=&lt;v&gt;]... [--file=&lt;field&gt;=&lt;path&gt;]
    /// [--out=&lt;file&gt;] [--no-token]</c> (R2 phase 1): one request to the server as it is, with the token from
    /// secrets.toml (never shown), printing the status, the headers that matter and the body, every credential masked.
    /// <c>--form</c> fields go url-encoded, or with <c>--file</c> (repeatable: a snapshot push has several) as a multipart form. For recording RomM's answers as
    /// fixtures and checking a route by hand; it can write and delete on the server, so it's for test data only.
    /// </summary>
    private static async Task<int> ProbeAsync(RommSettings settings, ProviderAccounts accounts, IReadOnlyList<string> arguments, CancellationToken cancellationToken)
    {
        if (arguments.Count < 2)
        {
            Console.Error.WriteLine("romm probe <METHOD> <path> [--json=<text>|--json=@<file>] [--form=<k>=<v>]... [--file=<field>=<path>] [--out=<file>] [--no-token]");
            return 2;
        }

        string? Option(string name) => arguments.LastOrDefault(a => a.StartsWith(name, StringComparison.Ordinal))?[name.Length..];
        var json = Option("--json=") is { } j ? (j.StartsWith('@') ? await File.ReadAllTextAsync(j[1..], cancellationToken) : j) : null;
        var forms = arguments.Where(a => a.StartsWith("--form=", StringComparison.Ordinal)).Select(a => a["--form=".Length..].Split('=', 2)).ToList();
        var files = arguments.Where(a => a.StartsWith("--file=", StringComparison.Ordinal)).Select(a => a["--file=".Length..].Split('=', 2)).ToList();
        var redactor = new Launcher.Core.Diagnostics.Redactor(accounts.Values);
        using var http = RommClient.CreateHttpClient(settings.Certificate);
        using var request = new HttpRequestMessage(new HttpMethod(arguments[0].ToUpperInvariant()), new Uri(settings.Url!, arguments[1].TrimStart('/')));
        if (!arguments.Contains("--no-token") && accounts.RommToken is { } token)
        {
            request.Headers.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", token);
        }

        if (json is not null)
        {
            request.Content = new StringContent(json, System.Text.Encoding.UTF8, "application/json");
        }
        else if (files.Count > 0)
        {
            var form = new MultipartFormDataContent();
            foreach (var pair in forms)
            {
                form.Add(new StringContent(pair.Length > 1 ? pair[1] : string.Empty), pair[0]);
            }

            foreach (var file in files)
            {
                if (file is [var field, var path])
                {
                    form.Add(new ByteArrayContent(await File.ReadAllBytesAsync(path, cancellationToken)), field, Path.GetFileName(path));
                }
            }

            request.Content = form;
        }
        else if (forms.Count > 0)
        {
            request.Content = new FormUrlEncodedContent(forms.Select(p => new KeyValuePair<string, string>(p[0], p.Length > 1 ? p[1] : string.Empty)));
        }

        using var reply = await http.SendAsync(request, cancellationToken);
        var body = await reply.Content.ReadAsByteArrayAsync(cancellationToken);
        Console.WriteLine($"{request.Method} {redactor.Redact(request.RequestUri!.PathAndQuery)}: {(int)reply.StatusCode} {reply.ReasonPhrase}, {body.Length} bytes");
        foreach (var header in reply.Headers.Concat(reply.Content.Headers))
        {
            if (header.Key is "Content-Type" or "Content-Disposition" or "Content-Length" or "ETag" or "Last-Modified" or "Location" or "X-Save-Path")
            {
                Console.WriteLine($"  {header.Key}: {redactor.Redact(string.Join(", ", header.Value))}");
            }
        }

        var text = reply.Content.Headers.ContentType?.MediaType is { } type && (type.Contains("json", StringComparison.Ordinal) || type.StartsWith("text/", StringComparison.Ordinal))
            ? redactor.Redact(System.Text.Encoding.UTF8.GetString(body))
            : null;
        if (Option("--out=") is { } outFile)
        {
            // A credential never reaches the file: text is saved masked, and bytes only when they aren't text.
            if (text is not null)
            {
                await File.WriteAllTextAsync(outFile, text, cancellationToken);
            }
            else
            {
                await File.WriteAllBytesAsync(outFile, body, cancellationToken);
            }
        }

        Console.WriteLine(text is null ? $"  (binary body, MD5 {Convert.ToHexStringLower(System.Security.Cryptography.MD5.HashData(body))})" : text.Length > 6000 ? text[..6000] + " …" : text);
        return reply.IsSuccessStatusCode ? 0 : 1;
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

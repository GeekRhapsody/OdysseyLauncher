using System.Text.Json;
using Launcher.Core.Diagnostics;

namespace Launcher.Core.Scraping;

/// <summary>
/// The file names of a Steam game's logo, which the store's API leaves out: newer games keep it under a hashed folder
/// no one can guess. They're in Steam's app info, which only a Steam client connection gives out, so they come from
/// api.steamcmd.net, an independent, keyless copy of it that is sent the app id alone (docs/ARCHITECTURE.md decisions
/// log, 2026-12-27). It's a volunteers' service with no stated limits: asked gently, and left alone for
/// <see cref="Rest"/> once it fails, so a scrape of a whole library isn't held up by it.
/// </summary>
internal sealed class SteamLogoFinder
{
    public const string BaseUrl = "https://api.steamcmd.net/v1/info/";

    /// <summary>How long it isn't asked again after a failure.</summary>
    public static readonly TimeSpan Rest = TimeSpan.FromMinutes(10);

    private static readonly TimeSpan RequestTimeout = TimeSpan.FromSeconds(10);

    private readonly ScraperHttp _http;
    private readonly ILog _log;
    private readonly ProviderGate _gate;

    public SteamLogoFinder(ScraperHttp http, ILog log)
    {
        // Two tries, not the usual five: without an answer there's still the old address to check.
        _http = new ScraperHttp(http.Client, http.Clock, http.Delay, new RetryPolicy(2, TimeSpan.FromSeconds(2), TimeSpan.FromSeconds(10)), log);
        _log = log;
        _gate = new ProviderGate("steamcmd.net", 2, 1, null, http.Clock, http.Delay);
    }

    /// <summary>The logo's files, best first, relative to the app's art folder; none when it has none or the service failed.</summary>
    public async Task<IReadOnlyList<string>> FindAsync(string appId, string language, CancellationToken cancellationToken)
    {
        try
        {
            var (reply, kind) = await _http.SendAsync(ScraperIds.Steam, _gate, () => new HttpRequestMessage(HttpMethod.Get, BaseUrl + appId),
                SteamStoreScraper.Classify, "logo name from steamcmd.net", cancellationToken, RequestTimeout).ConfigureAwait(false);
            return kind == ReplyKind.Ok ? Parse(reply.Text, appId, language) : [];
        }
        catch (ProviderException e) when (e.Failure == ProviderFailure.Closed)
        {
            return [];
        }
        catch (ProviderException e)
        {
            _gate.Close(new ProviderException(ScraperIds.Steam, ProviderFailure.Closed, e.Message, _http.Clock.GetUtcNow() + Rest));
            _log.Write(LogLevel.Warning, $"{ScraperIds.Steam}: {e.Message}; not asked again for {Rest.TotalMinutes:0} minutes");
            return [];
        }
    }

    /// <summary>Reads an answer: the logo in <paramref name="language"/>, then in English, each at 2x before 1x.</summary>
    public static IReadOnlyList<string> Parse(string answer, string appId, string language)
    {
        using var document = LenientJson.Parse(answer);
        if (document?.RootElement.Obj("data")?.Obj(appId)?.Obj("common")?.Obj("library_assets_full")?.Obj("library_logo") is not { } logo)
        {
            return [];
        }

        var files = new List<string>();
        foreach (var wanted in (ReadOnlySpan<string>)[language, "english"])
        {
            foreach (var size in (ReadOnlySpan<string>)["image2x", "image"])
            {
                if (logo.Obj(size)?.Str(wanted) is { } file && !files.Contains(file))
                {
                    files.Add(file);
                }
            }
        }

        return files;
    }
}

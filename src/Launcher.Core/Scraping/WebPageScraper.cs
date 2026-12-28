using System.Net.Http.Headers;
using System.Text;
using System.Text.Json.Nodes;
using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Media;

namespace Launcher.Core.Scraping;

/// <summary>
/// A browser game's own web page as its provider (A5 "Browser games"): one request to the address in its shortcut, read by
/// <see cref="WebPage"/>. Only for systems with <c>web_page = true</c>, and the only one asked for them unless the user
/// chose a match: a page's picture is always its game's, where a title like "Aquarium" finds another game elsewhere.
/// Each game is on a site of its own, so one that refuses says nothing of the rest: it never rests the provider.
/// </summary>
public sealed class WebPageScraper : IScraper
{
    /// <summary>Enough for any page's head and its data; what's after isn't read.</summary>
    private const int MaxPageBytes = 2 * 1024 * 1024;

    private const int MaxMediaBytes = 32 * 1024 * 1024;

    private readonly ScraperHttp _http;
    private readonly string _languages;
    private readonly ProviderGate _gate;

    public WebPageScraper(ScraperHttp http, ScrapingSettings settings)
    {
        ArgumentNullException.ThrowIfNull(http);
        ArgumentNullException.ThrowIfNull(settings);
        _http = http;
        _languages = string.Join(", ", settings.Languages);
        _gate = new ProviderGate(Id, 2, 2, null, http.Clock, http.Delay);
    }

    public string Id => ScraperIds.WebPage;

    public string DisplayName => "The game's web page";

    public ScraperCapabilities Capabilities => Supplies;

    public static ScraperCapabilities Supplies { get; } = new(
        new HashSet<MetadataField>([MetadataField.Title, MetadataField.Description, MetadataField.ReleaseDate, MetadataField.Developer,
            MetadataField.Genre, MetadataField.Rating]),
        new HashSet<string>([MediaKinds.Cover, MediaKinds.Hero, MediaKinds.Screenshot, MediaKinds.Video], StringComparer.Ordinal));

    public string? Unavailable => null;

    public int MaxConcurrency => _gate.MaxConcurrency;

    public string? Unsupported(SystemConfig system)
    {
        ArgumentNullException.ThrowIfNull(system);
        return system.WebPage ? null : $"{system.Name} has no web_page in systems.toml";
    }

    public Task PrepareAsync(CancellationToken cancellationToken) => Task.CompletedTask;

    public async Task<ProviderResult> LookupAsync(ScrapeQuery query, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(query);
        if (query.RomPath is not { } path
            || await Task.Run(() => InternetShortcut.ReadWebAddress(path), cancellationToken).ConfigureAwait(false) is not { } address
            || await ReadAsync(address, cancellationToken).ConfigureAwait(false) is not { } page)
        {
            return ProviderResult.NotFound;
        }

        // Without the query: it can hold a pass, and this is kept.
        var id = address.GetLeftPart(UriPartial.Path);
        var response = new JsonObject { ["id"] = id, ["page"] = page.ToJson() }.ToJsonString();
        return new ProviderResult(page.ToGame(id), MatchMethods.Filename, response);
    }

    /// <summary>The page is the shortcut's, whatever was kept: its address may have been changed since.</summary>
    public Task<ProviderResult> FetchAsync(string providerGameId, ScrapeQuery query, CancellationToken cancellationToken) => LookupAsync(query, cancellationToken);

    /// <summary>The page itself, for choosing a match: the only one there is.</summary>
    public async Task<ScrapeCandidate?> IdentifyFileAsync(ScrapeQuery query, CancellationToken cancellationToken)
    {
        var result = await LookupAsync(query, cancellationToken).ConfigureAwait(false);
        return result.Game is { } game
            ? new ScrapeCandidate(game.ProviderGameId, game.Title ?? query.Title, game.ReleaseDate?[..4], MatchMethods.Filename,
                game.MediaOrEmpty.FirstOrDefault(m => m.Kind == MediaKinds.Cover))
            : null;
    }

    public Task<IReadOnlyList<ScrapeCandidate>> SearchAsync(string title, SystemConfig system, CancellationToken cancellationToken) =>
        Task.FromResult<IReadOnlyList<ScrapeCandidate>>([]);

    public Task<ScrapedMedia?> SearchCoverAsync(ScrapeCandidate candidate, CancellationToken cancellationToken) => Task.FromResult(candidate?.Cover);

    public Task<string> TestConnectionAsync(CancellationToken cancellationToken) => Task.FromResult("Each game's page is asked for itself.");

    public async Task<byte[]> DownloadAsync(ScrapedMedia media, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(media);
        if (!Uri.TryCreate(media.Url, UriKind.Absolute, out var address) || address.Scheme != Uri.UriSchemeHttps)
        {
            throw new ProviderException(Id, ProviderFailure.Rejected, $"{media.Kind}: the page's address for it isn't https");
        }

        var (reply, kind) = await _http.SendAsync(Id, _gate, () => new HttpRequestMessage(HttpMethod.Get, address), Classify, media.Kind + " download",
            cancellationToken, media.Kind == MediaKinds.Video ? ScraperHttp.LongTimeout : null, MaxMediaBytes).ConfigureAwait(false);
        return kind == ReplyKind.NotFound || reply.Body.Length >= MaxMediaBytes
            ? throw new ProviderException(Id, ProviderFailure.Rejected, $"{media.Kind}: the file is gone, or too big")
            : reply.Body;
    }

    /// <summary>What the page at <paramref name="address"/> says of its game; null when it isn't there.</summary>
    /// <exception cref="ProviderException">It couldn't be reached, refused, or isn't a web page.</exception>
    public async Task<WebPage?> ReadAsync(Uri address, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(address);
        HttpRequestMessage Request()
        {
            var request = new HttpRequestMessage(HttpMethod.Get, address);
            request.Headers.Accept.Add(new MediaTypeWithQualityHeaderValue("text/html"));
            request.Headers.TryAddWithoutValidation("Accept-Language", _languages);
            return request;
        }

        var (reply, kind) = await _http.SendAsync(Id, _gate, Request, ClassifyPage, "the page", cancellationToken, maxBytes: MaxPageBytes).ConfigureAwait(false);
        return kind == ReplyKind.NotFound ? null : WebPage.Parse(Decode(reply.Body), address);
    }

    /// <summary>Reads a saved response back. Offline and pure.</summary>
    public static ScrapedGame? Parse(string response)
    {
        using var document = LenientJson.Parse(response);
        return document?.RootElement is { } root && root.Str("id") is { } id && root.Obj("page") is { } page ? WebPage.FromJson(page).ToGame(id) : null;
    }

    private static Classification ClassifyPage(HttpReply reply) =>
        reply.Status is >= 200 and < 300 && reply.MediaType is not (null or "text/html" or "application/xhtml+xml")
            ? new Classification(ReplyKind.Rejected, "it isn't a web page")
            : Classify(reply);

    /// <summary>A refusal is this site's alone, so it's never the provider's credentials or limits.</summary>
    private static Classification Classify(HttpReply reply) => reply.Status switch
    {
        >= 200 and < 300 => Classification.Ok,
        404 or 410 => Classification.NotFound,
        408 or 429 or >= 500 => new Classification(ReplyKind.Transient, $"the site couldn't answer (HTTP {reply.Status})"),
        _ => new Classification(ReplyKind.Rejected, $"the site refused (HTTP {reply.Status})"),
    };

    /// <summary>UTF-8, as nearly every page is; one that isn't is read as Latin-1, right for the old pages that are left.</summary>
    private static string Decode(byte[] body)
    {
        try
        {
            // The page may be cut mid-character at the limit, which isn't another encoding.
            return new UTF8Encoding(false, throwOnInvalidBytes: body.Length < MaxPageBytes).GetString(body);
        }
        catch (DecoderFallbackException)
        {
            return Encoding.Latin1.GetString(body);
        }
    }
}

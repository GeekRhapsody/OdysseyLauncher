using System.Globalization;
using System.Net;
using System.Text.Json;
using System.Text.Json.Nodes;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Media;

namespace Launcher.Core.Scraping;

/// <summary>
/// The Steam store's own Web API (no key): Steam's official library art (the 600×900 capsule as the cover, the library
/// hero, the logo, a screenshot), a short clip of its first trailer and its store metadata. Games are found by a
/// title search (<c>IStoreQueryService/SearchSuggestions</c>, which returns each hit's store item, assets and all, in one request),
/// never by the app id in a shortcut; a stored match is fetched by its app id (<c>IStoreBrowseService/GetItems</c>),
/// which still answers for a game since taken off the store. Only systems with <c>steam_store = true</c> are looked
/// up, so a console ROM can't match a PC re-release. The API has no logo, so its file name comes from
/// <see cref="SteamLogoFinder"/> and is checked with a HEAD request. Its limits aren't documented, so it's paced
/// gently: 2 requests in flight, 1 a second.
/// </summary>
public sealed class SteamStoreScraper : IScraper
{
    public const string BaseUrl = "https://api.steampowered.com/";

    /// <summary>Where the store's images are served (the Cloudflare host redirects).</summary>
    public const string ImageHost = "shared.akamai.steamstatic.com";

    public const string ImageBaseUrl = "https://" + ImageHost + "/store_item_assets/";

    /// <summary>Where the trailers are served.</summary>
    public const string VideoHost = "video.akamai.steamstatic.com";

    public const string VideoBaseUrl = "https://" + VideoHost + "/store_trailers/";

    /// <summary>The logo's fixed name, which older games still have.</summary>
    private const string OldLogoFile = "logo.png";

    /// <summary>The country the store is asked as: it decides which games a search can see.</summary>
    public const string Country = "US";

    /// <summary>Our language codes to Steam's language names.</summary>
    private static readonly Dictionary<string, string> SteamLanguages = new(StringComparer.Ordinal)
    {
        ["en"] = "english", ["fr"] = "french", ["de"] = "german", ["es"] = "spanish", ["it"] = "italian",
        ["pt"] = "portuguese", ["ja"] = "japanese", ["ko"] = "koreana", ["zh"] = "schinese", ["ru"] = "russian",
        ["pl"] = "polish", ["nl"] = "dutch",
    };

    private readonly ScraperHttp _http;
    private readonly ILog _log;
    private readonly string _language;
    private readonly ProviderGate _gate;
    private readonly ProviderGate _cdn;
    private readonly SteamLogoFinder _logos;

    public SteamStoreScraper(ScraperHttp http, ScrapingSettings settings, ILog log)
    {
        ArgumentNullException.ThrowIfNull(settings);
        _http = http;
        _log = log;
        _language = LanguageFor(settings);
        _gate = new ProviderGate(Id, 2, 1, null, http.Clock, http.Delay);
        _cdn = new ProviderGate(Id + " images", 4, null, null, http.Clock, http.Delay);
        _logos = new SteamLogoFinder(http, log);
    }

    public string Id => ScraperIds.Steam;

    public string DisplayName => "Steam store";

    public ScraperCapabilities Capabilities => Supplies;

    /// <summary>What this provider can supply (its capability map). No genre (tag ids only) and no players.</summary>
    public static ScraperCapabilities Supplies { get; } = new(
        new HashSet<MetadataField>([MetadataField.Title, MetadataField.Description, MetadataField.ReleaseDate,
            MetadataField.Developer, MetadataField.Publisher, MetadataField.Rating, MetadataField.AgeRating]),
        new HashSet<string>([MediaKinds.Cover, MediaKinds.Hero, MediaKinds.Logo, MediaKinds.Screenshot, MediaKinds.Video], StringComparer.Ordinal));

    public int MaxConcurrency => _gate.MaxConcurrency;

    /// <summary>Always available: the store's API needs no credentials.</summary>
    public string? Unavailable => null;

    public string? Unsupported(SystemConfig system)
    {
        ArgumentNullException.ThrowIfNull(system);
        return system.SteamStore ? null : $"{system.Name} has no steam_store in systems.toml";
    }

    public Task PrepareAsync(CancellationToken cancellationToken) => Task.CompletedTask;

    /// <summary>Steam's name for the first of <c>[scraping] languages</c> it has; English otherwise.</summary>
    public static string LanguageFor(ScrapingSettings settings)
    {
        ArgumentNullException.ThrowIfNull(settings);
        foreach (var code in settings.Languages)
        {
            if (SteamLanguages.TryGetValue(code, out var language))
            {
                return language;
            }
        }

        return "english";
    }

    public async Task<ProviderResult> LookupAsync(ScrapeQuery query, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(query);
        var term = TitleMatcher.SearchTerm(query.Title);
        if (term.Length == 0)
        {
            return ProviderResult.NotFound;
        }

        var text = await GetAsync("IStoreQueryService/SearchSuggestions", Search(term, DataRequest(query.WantedMedia.Contains(MediaKinds.Video))), "search", cancellationToken).ConfigureAwait(false);
        using var document = text is null ? null : LenientJson.Parse(text);
        if (document is null || Best(term, StoreItems(document.RootElement)) is not { } best)
        {
            return ProviderResult.NotFound;
        }

        var result = await ResultAsync(best, query, cancellationToken).ConfigureAwait(false);
        return result with { Method = MatchMethods.Search };
    }

    public async Task<ProviderResult> FetchAsync(string providerGameId, ScrapeQuery query, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(query);
        if (!uint.TryParse(providerGameId, NumberStyles.None, CultureInfo.InvariantCulture, out var appId) || appId == 0)
        {
            return ProviderResult.NotFound;
        }

        var input = new JsonObject
        {
            ["ids"] = new JsonArray(new JsonObject { ["appid"] = appId }),
            ["context"] = Context(),
            ["data_request"] = DataRequest(query.WantedMedia.Contains(MediaKinds.Video)),
        };
        var text = await GetAsync("IStoreBrowseService/GetItems", input, "fetch", cancellationToken).ConfigureAwait(false);
        using var document = text is null ? null : LenientJson.Parse(text);
        var item = document is null ? default : StoreItems(document.RootElement).FirstOrDefault(i => i.Str("appid") == providerGameId);
        return item.ValueKind == JsonValueKind.Object
            ? await ResultAsync(item, query, cancellationToken).ConfigureAwait(false)
            : ProviderResult.NotFound;
    }

    public async Task<string> TestConnectionAsync(CancellationToken cancellationToken)
    {
        var text = await GetAsync("IStoreQueryService/SearchSuggestions", Search("Portal 2"), "connection test", cancellationToken).ConfigureAwait(false);
        using var document = text is null ? null : LenientJson.Parse(text);
        return document?.RootElement.Obj("response")?.Arr("ids").Any() == true
            ? "The Steam store answered."
            : throw new ProviderException(Id, ProviderFailure.Rejected, "The Steam store didn't answer the test search as expected");
    }

    /// <summary>The Steam store has no ROM index.</summary>
    public Task<ScrapeCandidate?> IdentifyFileAsync(ScrapeQuery query, CancellationToken cancellationToken) => Task.FromResult<ScrapeCandidate?>(null);

    /// <summary>The search's store items carry their assets, so no request.</summary>
    public Task<ScrapedMedia?> SearchCoverAsync(ScrapeCandidate candidate, CancellationToken cancellationToken) =>
        Task.FromResult(candidate?.Cover);

    public async Task<IReadOnlyList<ScrapeCandidate>> SearchAsync(string title, SystemConfig system, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(title);
        var candidates = new List<ScrapeCandidate>();
        if (title.Length == 0)
        {
            return candidates;
        }

        var text = await GetAsync("IStoreQueryService/SearchSuggestions", Search(title, DataRequest(trailers: false)), "search", cancellationToken).ConfigureAwait(false);
        using var document = text is null ? null : LenientJson.Parse(text);
        if (document is null)
        {
            return candidates;
        }

        foreach (var item in StoreItems(document.RootElement))
        {
            if (item.Str("appid") is { } id && item.Str("name") is { } name)
            {
                candidates.Add(new ScrapeCandidate(id, name, ReleaseDate(item)?[..4], Cover: SearchCover(item)));
            }
        }

        return candidates;
    }

    public async Task<byte[]> DownloadAsync(ScrapedMedia media, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(media);
        if (!Uri.TryCreate(media.Url, UriKind.Absolute, out var uri) || uri.Scheme != Uri.UriSchemeHttps || uri.Host is not (ImageHost or VideoHost))
        {
            throw new ProviderException(Id, ProviderFailure.Rejected, $"{media.Kind}: the URL isn't on {ImageHost} or {VideoHost}");
        }

        var timeout = media.Kind == MediaKinds.Video ? ScraperHttp.LongTimeout : (TimeSpan?)null;
        var (reply, kind) = await _http.SendAsync(Id, _cdn, () => new HttpRequestMessage(HttpMethod.Get, uri), Classify,
            media.Kind + " download", cancellationToken, timeout).ConfigureAwait(false);
        return kind == ReplyKind.NotFound
            ? throw new ProviderException(Id, ProviderFailure.Rejected, $"{media.Kind}: the file is gone")
            : reply.Body;
    }

    /// <summary>
    /// Reads a saved response (<c>{"id": app id, "item": the store item, "logo": its logo's file, or false}</c>;
    /// an older response has true, for <c>logo.png</c>): the metadata and the media URLs. Offline and pure.
    /// </summary>
    public static ScrapedGame? Parse(string response)
    {
        ArgumentNullException.ThrowIfNull(response);
        using var document = LenientJson.Parse(response);
        if (document is null || document.RootElement.Str("id") is not { } id || document.RootElement.Obj("item") is not { } item)
        {
            return null;
        }

        var media = new List<ScrapedMedia>();
        var assets = item.Obj("assets");
        if (assets is { } a && a.Str("asset_url_format") is { } format && format.Contains("${FILENAME}", StringComparison.Ordinal))
        {
            foreach (var (kind, names) in (ReadOnlySpan<(string, string[])>)
                [(MediaKinds.Cover, ["library_capsule_2x", "library_capsule"]), (MediaKinds.Hero, ["library_hero_2x", "library_hero"])])
            {
                if (names.Select(n => a.Str(n)).FirstOrDefault(n => n is not null) is { } file)
                {
                    media.Add(new ScrapedMedia(kind, ImageBaseUrl + format.Replace("${FILENAME}", file, StringComparison.Ordinal)));
                }
            }
        }

        if (document.RootElement.Str("logo") is { } logo and not "false")
        {
            media.Add(new ScrapedMedia(MediaKinds.Logo, LogoUrl(id, logo == "true" ? OldLogoFile : logo)));
        }

        var screenshot = item.Obj("screenshots")?.Arr("all_ages_screenshots")
            .Where(s => s.Str("filename") is not null)
            .OrderBy(s => s.Num("ordinal") ?? double.MaxValue)
            .FirstOrDefault();
        if (screenshot is { ValueKind: JsonValueKind.Object } shot && shot.Str("filename") is { } path)
        {
            media.Add(new ScrapedMedia(MediaKinds.Screenshot, ImageBaseUrl + path.TrimStart('/')));
        }

        if (TrailerClip(item) is { } clip)
        {
            media.Add(new ScrapedMedia(MediaKinds.Video, VideoBaseUrl + clip));
        }

        var basics = item.Obj("basic_info");
        var reviews = item.Obj("reviews")?.Obj("summary_filtered");
        double? rating = reviews is { } r && r.Num("review_count") > 0 && r.Num("percent_positive") is { } percent
            ? Math.Clamp(percent / 100.0, 0, 1)
            : null;
        var description = basics?.Str("short_description") is { } summary ? WebUtility.HtmlDecode(summary).Trim() : null;

        // One rating, the US store's (Country): its board is named only by a number, and by the folder of its image
        // (public/shared/images/game_ratings/ESRB/m.png).
        var ageRating = item.Obj("game_rating");
        var folders = ageRating?.Str("image_url")?.Split('/');

        return new ScrapedGame(
            id,
            item.Str("name"),
            string.IsNullOrEmpty(description) ? null : description,
            ReleaseDate(item),
            Names(basics, "developers"),
            Names(basics, "publishers"),
            Rating: rating,
            Media: media)
        {
            AgeRatings = AgeRatings.From([(folders is { Length: >= 2 } ? folders[^2] : null, ageRating?.Str("rating"))]),
        };
    }

    /// <summary>The store item a search answer holds whose name is closest to <paramref name="term"/>, Steam's order breaking ties.</summary>
    public static JsonElement? Best(string term, IEnumerable<JsonElement> items)
    {
        ArgumentNullException.ThrowIfNull(items);
        JsonElement? best = null;
        var bestScore = 0.0;
        foreach (var item in items)
        {
            var score = item.Str("name") is { } name ? TitleMatcher.Similarity(term, name) : 0;
            if (score > bestScore)
            {
                (best, bestScore) = (item, score);
            }
        }

        return bestScore >= TitleMatcher.Threshold ? best : null;
    }

    /// <summary>The store items in an answer that Steam found (<c>success</c> 1), in its order.</summary>
    public static IEnumerable<JsonElement> StoreItems(JsonElement root) =>
        (root.Obj("response") ?? default).Arr("store_items").Where(i => i.Num("success") == 1 && i.Str("appid") is not null);

    /// <summary>A store item's library capsule at its 1× size (300×450), for a search hit; null when it has none.</summary>
    private static ScrapedMedia? SearchCover(JsonElement item) =>
        item.Obj("assets") is { } a && a.Str("asset_url_format") is { } format && format.Contains("${FILENAME}", StringComparison.Ordinal)
            && (a.Str("library_capsule") ?? a.Str("library_capsule_2x")) is { } file
            ? new ScrapedMedia(MediaKinds.Cover, ImageBaseUrl + format.Replace("${FILENAME}", file, StringComparison.Ordinal))
            : null;

    private static string LogoUrl(string appId, string file) => ImageBaseUrl + "steam/apps/" + appId + "/" + file;

    /// <summary>
    /// The first trailer's short clip (a few seconds, 480p, silent), the only one Steam still serves as a single MP4:
    /// whole trailers are DASH and HLS streams. Only a trailer for all ages, as with the screenshots.
    /// </summary>
    private static string? TrailerClip(JsonElement item) =>
        (item.Obj("trailers") ?? default).Arr("highlights")
            .Where(t => t.Str("all_ages") != "false")
            .SelectMany(t => t.Arr("microtrailer"))
            .Where(f => f.Str("type") == "video/mp4")
            .Select(f => f.Str("filename"))
            .FirstOrDefault(f => f is not null);

    /// <summary>
    /// The original release date when Steam has one (a game sold elsewhere first), else its Steam release; none for a
    /// game still to come, whose date is a placeholder.
    /// </summary>
    private static string? ReleaseDate(JsonElement item)
    {
        var release = item.Obj("release");
        if (release is not { } r || r.Str("is_coming_soon") == "true")
        {
            return null;
        }

        return (r.Num("original_release_date") ?? r.Num("steam_release_date")) is { } seconds and > 0
            ? DateTimeOffset.FromUnixTimeSeconds((long)seconds).ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)
            : null;
    }

    private static string? Names(JsonElement? basics, string role)
    {
        var list = (basics ?? default).Arr(role)
            .Select(c => c.Str("name")?.Trim())
            .OfType<string>()
            .Where(n => n.Length > 0)
            .Distinct(StringComparer.Ordinal)
            .ToList();
        return list.Count == 0 ? null : string.Join(", ", list);
    }

    /// <summary>The saved response for a store item, after checking for its logo when one is wanted.</summary>
    private async Task<ProviderResult> ResultAsync(JsonElement item, ScrapeQuery query, CancellationToken cancellationToken)
    {
        var id = item.Str("appid")!;
        var saved = new JsonObject { ["id"] = id, ["item"] = LenientJson.ToNode(item) };
        if (query.WantedMedia.Contains(MediaKinds.Logo))
        {
            saved["logo"] = await LogoFileAsync(id, query, cancellationToken).ConfigureAwait(false) is { } logo ? logo : false;
        }

        var response = saved.ToJsonString();
        return new ProviderResult(Parse(response), null, response);
    }

    /// <summary>
    /// The first of the logo's files that's there, the old fixed name last: a listed one can be missing (Team Fortress
    /// 2's 2x), and offering a missing one would keep the fallbacks from being asked for it. Null when there's none, or
    /// when the check failed.
    /// </summary>
    private async Task<string?> LogoFileAsync(string appId, ScrapeQuery query, CancellationToken cancellationToken)
    {
        var files = await _logos.FindAsync(appId, _language, cancellationToken).ConfigureAwait(false);
        try
        {
            foreach (var file in files.Append(OldLogoFile).Distinct(StringComparer.Ordinal))
            {
                var (_, kind) = await _http.SendAsync(Id, _cdn, () => new HttpRequestMessage(HttpMethod.Head, LogoUrl(appId, file)), Classify,
                    "logo check", cancellationToken).ConfigureAwait(false);
                if (kind == ReplyKind.Ok)
                {
                    return file;
                }
            }
        }
        catch (ProviderException e) when (e.Failure is ProviderFailure.Transient or ProviderFailure.Rejected)
        {
            _log.Write(LogLevel.Warning, $"{Id}: {query.Game.SystemId}/{query.Game.PathKey}: {e.Message}");
        }

        return null;
    }

    /// <summary>GETs a service method with its <c>input_json</c>; null when it answered with nothing to read.</summary>
    private async Task<string?> GetAsync(string method, JsonObject input, string what, CancellationToken cancellationToken)
    {
        var url = BaseUrl + method + "/v1/?input_json=" + Uri.EscapeDataString(input.ToJsonString());
        var (reply, kind) = await _http.SendAsync(Id, _gate, () => new HttpRequestMessage(HttpMethod.Get, url), Classify, what, cancellationToken).ConfigureAwait(false);
        return kind == ReplyKind.Ok ? reply.Text : null;
    }

    /// <param name="items">What to say of each hit (<see cref="DataRequest"/>); null for the ids alone.</param>
    private JsonObject Search(string term, JsonObject? items = null)
    {
        var input = new JsonObject
        {
            ["context"] = Context(),
            ["search_term"] = term,
            ["max_results"] = 10,
            ["filters"] = new JsonObject { ["type_filters"] = new JsonObject { ["include_games"] = true } },
        };
        if (items is not null)
        {
            input["data_request"] = items;
        }

        return input;
    }

    /// <summary>The country is required: without it Steam answers with an empty response.</summary>
    private JsonObject Context() => new() { ["language"] = _language, ["country_code"] = Country };

    /// <param name="trailers">Only when a video is wanted: a game can have dozens.</param>
    private static JsonObject DataRequest(bool trailers) => new()
    {
        ["include_assets"] = true,
        ["include_basic_info"] = true,
        ["include_release"] = true,
        ["include_reviews"] = true,
        ["include_screenshots"] = true,
        ["include_ratings"] = true,
        ["include_trailers"] = trailers,
    };

    /// <summary>The common mapping, except that a refusal isn't about credentials (there are none): this game only.</summary>
    internal static Classification Classify(HttpReply reply) => reply.Status is 401 or 403
        ? new Classification(ReplyKind.Rejected, $"the Steam store refused the request (HTTP {reply.Status})")
        : ScraperHttp.ClassifyCommon(reply, string.Empty);
}

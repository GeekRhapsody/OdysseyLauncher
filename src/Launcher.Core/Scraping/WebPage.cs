using System.Globalization;
using System.Net;
using System.Text.Json;
using System.Text.Json.Nodes;
using Launcher.Core.Media;

namespace Launcher.Core.Scraping;

/// <summary>
/// What a game's web page says of the game (A5 "Browser games"), read from what sites put in their pages for search
/// engines and link previews: schema.org's structured data (a <c>VideoGame</c>, or the nearest thing to one), the
/// <c>og:</c> and <c>twitter:</c> tags, the page's own title and description, and an image marked as a screenshot. By rule,
/// with no list of sites. Every field can be missing; pictures are absolute <c>https</c> addresses.
/// </summary>
/// <param name="Name">The game's, else the page's title without its site's name.</param>
/// <param name="IsGamesName">The name is the game's, from structured data; a title says more than a name, so it's offered but never replaces one.</param>
/// <param name="Hero">The page's preview picture, when it says it's wide and big enough.</param>
public sealed record WebPage(
    string? Name,
    string? Description = null,
    string? Developer = null,
    string? Genre = null,
    string? ReleaseDate = null,
    double? Rating = null,
    string? Cover = null,
    string? Hero = null,
    string? Screenshot = null,
    string? Video = null,
    bool IsGamesName = false)
{
    private const int MaxName = 200;
    private const int MaxDescription = 4000;
    private const int HeroWidth = 1000;
    private const double HeroShape = 1.5;

    /// <summary>What structured data may call a game, the surest first. An <c>ItemPage</c> is about its page, so only its words are used.</summary>
    private static readonly string[][] GameTypes =
        [["VideoGame"], ["SoftwareApplication", "WebApplication", "MobileApplication", "Game"], ["Product", "CreativeWork"], ["ItemPage"]];

    /// <summary>What comes between a page's name and its site's in a title.</summary>
    private static readonly string[] TitleBreaks = [" | ", " — ", " – ", " · ", " • "];

    /// <param name="address">Where the page is, for its relative addresses.</param>
    public static WebPage Parse(string html, Uri address)
    {
        ArgumentNullException.ThrowIfNull(html);
        ArgumentNullException.ThrowIfNull(address);
        var tags = HtmlTags.Parse(html);
        var meta = Meta(tags);
        string? Said(params string[] names) => names.Select(meta.GetValueOrDefault).FirstOrDefault(v => v is not null);

        var things = tags.Where(t => t.Name == "script" && t["type"]?.Contains("ld+json", StringComparison.OrdinalIgnoreCase) == true)
            .SelectMany(t => Things(t.Text!)).ToList();
        var game = GameTypes.Select(types => things.FirstOrDefault(t => Types(t).Any(types.Contains))).FirstOrDefault(t => t.ValueKind == JsonValueKind.Object);
        string?[] titles = [Said("og:title"), Said("twitter:title"), Words(tags.FirstOrDefault(t => t.Name == "title")?.Text)];
        var gamesName = Words(game.Str("name"));
        var name = gamesName ?? titles.Select(ShortTitle).FirstOrDefault(t => t is not null);

        var preview = Address(address, Said("og:image", "og:image:url", "twitter:image"));
        var cover = (Types(game).Contains("ItemPage") ? null : Address(address, Image(game, "image"))) ?? preview;
        var hero = IsWide(Said("og:image:width"), Said("og:image:height")) ? preview : null;
        return new WebPage(
            Cut(name, MaxName),
            Cut(Words(game.Str("description")) ?? Said("og:description", "description", "twitter:description"), MaxDescription),
            Cut(Person(game, "author") ?? Person(game, "creator") ?? titles.Select(t => By(t, name)).FirstOrDefault(t => t is not null), MaxName),
            Cut(Genres(game) ?? things.Select(BreadcrumbGenre).FirstOrDefault(g => g is not null), MaxName),
            Date(game.Str("datePublished")),
            Score(game),
            cover,
            hero,
            Address(address, Image(game, "screenshot")) ?? Address(address, MarkedScreenshot(tags)) ?? (hero == cover ? null : hero),
            Said("og:video:type") is null or "video/mp4" && Address(address, Said("og:video", "og:video:url")) is { } video
                && video.Contains(".mp4", StringComparison.OrdinalIgnoreCase) ? video : null,
            gamesName is not null);
    }

    /// <summary>The page as a provider's game.</summary>
    public ScrapedGame ToGame(string id)
    {
        (string Kind, string? Url)[] pictures =
            [(MediaKinds.Cover, Cover), (MediaKinds.Hero, Hero), (MediaKinds.Screenshot, Screenshot), (MediaKinds.Video, Video)];
        return new ScrapedGame(id, IsGamesName ? Name : null, Description, ReleaseDate, Developer, Genre: Genre, Rating: Rating,
            Media: [.. pictures.Where(p => p.Url is not null).Select(p => new ScrapedMedia(p.Kind, p.Url!))]);
    }

    /// <summary>What's kept of the page as the provider's response: these fields, not the page.</summary>
    public JsonObject ToJson() => new()
    {
        ["name"] = Name, ["description"] = Description, ["developer"] = Developer, ["genre"] = Genre, ["release_date"] = ReleaseDate,
        ["rating"] = Rating, ["cover"] = Cover, ["hero"] = Hero, ["screenshot"] = Screenshot, ["video"] = Video, ["games_name"] = IsGamesName,
    };

    public static WebPage FromJson(JsonElement saved) => new(
        saved.Str("name"), saved.Str("description"), saved.Str("developer"), saved.Str("genre"), saved.Str("release_date"),
        saved.Num("rating"), saved.Str("cover"), saved.Str("hero"), saved.Str("screenshot"), saved.Str("video"), saved.Str("games_name") == "true");

    // ---- The page's tags ----

    /// <summary>The <c>meta</c> tags with something in them, by name or property, the first of each.</summary>
    private static Dictionary<string, string> Meta(List<HtmlTag> tags)
    {
        var meta = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var tag in tags.Where(t => t.Name == "meta"))
        {
            if ((tag["property"] ?? tag["name"]) is { } name && Words(tag["content"]) is { } content)
            {
                meta.TryAdd(name, content);
            }
        }

        return meta;
    }

    /// <summary>The first image whose class says it's a screenshot: the picture its link opens, else its biggest version.</summary>
    private static string? MarkedScreenshot(List<HtmlTag> tags)
    {
        string? link = null;
        foreach (var tag in tags)
        {
            if (tag.Name is "a" or "/a")
            {
                link = tag["href"];
            }
            else if (tag.Name == "img" && tag["class"]?.Split(' ').Any(c => c.StartsWith("screenshot", StringComparison.OrdinalIgnoreCase)) == true)
            {
                return link is not null && IsPicture(link) ? link : tag["srcset"]?.Split(", ")[^1].Trim().Split(' ')[0] ?? tag["src"];
            }
        }

        return null;
    }

    private static bool IsPicture(string url) =>
        Path.GetExtension(url.Split('?', '#')[0]).ToLowerInvariant() is ".png" or ".jpg" or ".jpeg" or ".webp";

    private static bool IsWide(string? width, string? height) =>
        int.TryParse(width, NumberStyles.None, CultureInfo.InvariantCulture, out var w)
        && int.TryParse(height, NumberStyles.None, CultureInfo.InvariantCulture, out var h) && w >= HeroWidth && w >= h * HeroShape;

    /// <summary>A title without its site's name.</summary>
    private static string? ShortTitle(string? title)
    {
        var end = title is null ? -1 : TitleBreaks.Select(b => title.IndexOf(b, StringComparison.Ordinal)).Where(i => i > 0).DefaultIfEmpty(-1).Min();
        return end < 0 ? title : title![..end].Trim();
    }

    /// <summary>Who made it, from a title that says "<paramref name="name"/> by them".</summary>
    private static string? By(string? title, string? name)
    {
        const string Mark = " by ";
        return name is not null && ShortTitle(title) is { } text && text.StartsWith(name + Mark, StringComparison.OrdinalIgnoreCase)
            ? Words(text[(name.Length + Mark.Length)..]) : null;
    }

    // ---- Structured data ----

    /// <summary>Every thing a script's structured data describes: one, a list, or a graph of them.</summary>
    private static IEnumerable<JsonElement> Things(string script)
    {
        using var document = LenientJson.Parse(script);
        if (document is null)
        {
            return [];
        }

        var root = document.RootElement.Clone();
        var all = root.ValueKind == JsonValueKind.Array ? root.EnumerateArray().ToList() : [root];
        return all.SelectMany(t => t.Arr("@graph").Prepend(t)).Where(t => t.ValueKind == JsonValueKind.Object);
    }

    private static IEnumerable<string> Types(JsonElement thing) =>
        Texts(thing, "@type").Select(t => t[(t.LastIndexOf('/') + 1)..]);

    /// <summary>A property that's a text, or a list of them.</summary>
    private static IEnumerable<string> Texts(JsonElement thing, string property) =>
        thing.Str(property) is { } one ? [one] : thing.Arr(property).Where(t => t.ValueKind == JsonValueKind.String).Select(t => t.GetString()!);

    private static string? Genres(JsonElement game)
    {
        var genres = Texts(game, "genre").Select(Words).OfType<string>().Distinct(StringComparer.OrdinalIgnoreCase).ToList();
        return genres.Count == 0 ? null : string.Join(", ", genres);
    }

    /// <summary>The genre a page is filed under, when its breadcrumbs have a step whose address says it's one.</summary>
    private static string? BreadcrumbGenre(JsonElement thing)
    {
        foreach (var step in thing.Arr("itemListElement"))
        {
            var item = step.Obj("item");
            var address = item?.Str("@id") ?? step.Str("item");
            if (address?.Contains("genre", StringComparison.OrdinalIgnoreCase) == true)
            {
                return Words(item?.Str("name") ?? step.Str("name"));
            }
        }

        return null;
    }

    /// <summary>A person's or a studio's name: a text, a thing with a name, or the first of a list of either.</summary>
    private static string? Person(JsonElement game, string property)
    {
        var name = game.Str(property) ?? game.Obj(property)?.Str("name")
            ?? game.Arr(property).Select(p => p.ValueKind == JsonValueKind.String ? p.GetString() : p.Str("name")).FirstOrDefault(n => n is not null);
        return Words(name)?.TrimStart('@');
    }

    /// <summary>A picture: an address, a thing with one, or the first of a list of either.</summary>
    private static string? Image(JsonElement game, string property)
    {
        static string? Of(JsonElement picture) =>
            picture.ValueKind == JsonValueKind.String ? picture.GetString() : picture.Str("url") ?? picture.Str("contentUrl");
        return game.ValueKind == JsonValueKind.Object && game.TryGetProperty(property, out var value)
            ? value.ValueKind == JsonValueKind.Array ? value.EnumerateArray().Select(Of).FirstOrDefault(u => u is not null) : Of(value)
            : null;
    }

    /// <summary>The day, else the year, a date starts with.</summary>
    private static string? Date(string? text)
    {
        if (text is { Length: >= 10 } && DateOnly.TryParseExact(text[..10], "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out _))
        {
            return text[..10];
        }

        return text is { Length: 4 } && text.All(char.IsAsciiDigit) ? text : null;
    }

    /// <summary>Players' average, 0 to 1: out of 5 unless it says otherwise, and only when somebody rated it.</summary>
    private static double? Score(JsonElement game)
    {
        if (game.Obj("aggregateRating") is not { } rating || rating.Num("ratingValue") is not { } value
            || !((rating.Num("ratingCount") ?? rating.Num("reviewCount")) > 0))
        {
            return null;
        }

        var best = rating.Num("bestRating") ?? 5;
        return best > 0 ? Math.Clamp(value / best, 0, 1) : null;
    }

    // ---- Text and addresses ----

    /// <summary>Decoded, on one line, without spare spaces; null when nothing's left.</summary>
    private static string? Words(string? text)
    {
        var words = text is null ? string.Empty : string.Join(' ', WebUtility.HtmlDecode(text).Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries));
        return words.Length == 0 ? null : words;
    }

    private static string? Cut(string? text, int length) => text is null || text.Length <= length ? text : text[..length].TrimEnd() + "…";

    /// <summary>An address on the page as an absolute <c>https</c> one (an <c>http</c> picture is asked for securely); null for anything else.</summary>
    private static string? Address(Uri page, string? url)
    {
        if (url is null || !Uri.TryCreate(page, url, out var address))
        {
            return null;
        }

        if (address.Scheme == Uri.UriSchemeHttp && address.IsDefaultPort)
        {
            address = new UriBuilder(address) { Scheme = Uri.UriSchemeHttps, Port = -1 }.Uri;
        }

        return address.Scheme == Uri.UriSchemeHttps ? address.AbsoluteUri : null;
    }
}

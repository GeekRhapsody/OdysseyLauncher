using System.Net;
using System.Text;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Scraping;

/// <summary>
/// A browser game's own page as its provider (A5 "Browser games"): what's read from it, and how a scrape uses it. The
/// pages are made up, in the shapes game sites write.
/// </summary>
public sealed class WebPageTests
{
    private static readonly Uri Address = new("https://frogs.example/play/bolt?pass=secret");

    /// <summary>As itch.io writes one: a product, the genre in the breadcrumbs, the maker in the title, screenshots in links.</summary>
    private const string ShopPage = """
        <!DOCTYPE html><html><head><title>Bolt &amp; Bramble by Two Frogs</title><!-- <meta property="og:image" content="https://frogs.example/no.png"> -->
        <meta content="Wind him up &#39;n&#39; let him   go." name="description"/><meta property="og:image" content="//img.example/cover.png"/>
        <meta name='twitter:title' content='Bolt &amp; Bramble by Two Frogs'>
        <script type="application/ld+json">{"@type":"BreadcrumbList","itemListElement":[{"position":1,"item":{"@id":"https:\/\/frogs.example\/games","name":"Games"}},
          {"position":2,"item":{"@id":"https:\/\/frogs.example\/games\/genre-platformer","name":"Platformer"}}]}</script>
        <script type="application/ld+json">{"@type":"Product","name":"Bolt & Bramble","aggregateRating":{"ratingValue":"4.5","ratingCount":12},}</script>
        <script>if (1 < 2) document.write("<meta property='og:image' content='https://frogs.example/fake.png'>")</script></head>
        <body><img class="logo" src="/logo.png"><a href="https://img.example/shot-full.jpg"><img src="small.jpg" class="screenshot"></a></body></html>
        """;

    /// <summary>As a site with full structured data writes one: a video game in a graph, a wide preview, a clip.</summary>
    private const string GamePage = """
        <head><title>Play Tidepool — Frogs</title><meta property="og:title" content="Play Tidepool now | Frogs"><meta property="og:description" content="Short.">
        <meta property="og:image" content="/share.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
        <meta property="og:video" content="https://img.example/clip.mp4"><meta property="og:video:type" content="video/mp4">
        <script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"WebSite","name":"Frogs"},
          {"@type":["https://schema.org/VideoGame","WebApplication"],"name":"Tidepool","description":"Swim about.","genre":["Exploration","Simulation"],
           "author":[{"@type":"Person","name":"@anna"}],"datePublished":"2026-12-11T15:24:47+00:00","image":[{"url":"http://img.example/box.png"},"https://img.example/other.png"]}]}</script></head>
        """;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    // ---- Reading a page ----

    [Fact]
    public void A_shop_s_page_gives_the_product_its_genre_its_maker_and_its_screenshot()
    {
        var page = WebPage.Parse(ShopPage, Address);

        Assert.Equal(new WebPage("Bolt & Bramble", "Wind him up 'n' let him go.", "Two Frogs", "Platformer", null, 0.9,
            Cover: "https://img.example/cover.png", Screenshot: "https://img.example/shot-full.jpg", IsGamesName: true), page);
    }

    [Fact]
    public void Structured_data_for_a_video_game_wins_and_a_wide_preview_is_its_artwork()
    {
        var page = WebPage.Parse(GamePage, Address);

        Assert.Equal(new WebPage("Tidepool", "Swim about.", "anna", "Exploration, Simulation", "2026-12-11", null,
            Cover: "https://img.example/box.png", Hero: "https://frogs.example/share.jpg", Screenshot: "https://frogs.example/share.jpg",
            Video: "https://img.example/clip.mp4", IsGamesName: true), page);
    }

    [Fact]
    public void A_bare_page_s_title_is_offered_as_a_name_but_isn_t_the_game_s()
    {
        var page = WebPage.Parse("<title>Lighthouse: demo · Frogs</title><p>Play", Address);

        Assert.Equal("Lighthouse: demo", page.Name);
        Assert.Null(page.ToGame("x").Title);
        Assert.Null(page.Cover);
    }

    [Theory]
    [InlineData("")]
    [InlineData("<")]
    [InlineData("<meta property=\"og:title\" content=\"cut off")]
    [InlineData("<script type=\"application/ld+json\">{\"@type\":\"VideoGame\",")]
    [InlineData("<script type=\"application/ld+json\">[1,null,\"VideoGame\",{\"@type\":7},{\"@type\":\"VideoGame\",\"name\":{},\"image\":[],\"author\":[3]}]</script>")]
    [InlineData("<!-- <title>no</title>")]
    [InlineData("<title></title><meta name=description content><img class=screenshot>")]
    public void A_broken_page_gives_nothing_and_never_fails(string html) => Assert.Equal(new WebPage(null), WebPage.Parse(html, Address) with { IsGamesName = false });

    [Fact]
    public void Only_https_pictures_are_taken_and_a_long_text_is_cut()
    {
        static string? Cover(string url) => WebPage.Parse($"<meta property=og:image content=\"{url}\">", Address).Cover;

        Assert.Equal("https://img.example/a.png", Cover("http://img.example/a.png")); // asked for securely
        Assert.Null(Cover("http://192.168.0.1:8080/a.png"));
        Assert.Null(Cover("data:image/png;base64,AAAA"));
        Assert.Null(Cover("file:///C:/secret.png"));
        Assert.Equal(4001, WebPage.Parse($"<meta name=description content=\"{new string('x', 9000)}\">", Address).Description!.Length);
    }

    [Fact]
    public void A_page_is_kept_as_what_it_said_and_reads_back_the_same()
    {
        var page = WebPage.Parse(GamePage, Address);
        using var saved = LenientJson.Parse(page.ToJson().ToJsonString())!;

        Assert.Equal(page, WebPage.FromJson(saved.RootElement));
    }

    // ---- Scraping ----

    private static HttpResponseMessage Html(string text, string type = "text/html") =>
        new(HttpStatusCode.OK) { Content = new StringContent(text, Encoding.UTF8, type) };

    private static async Task<ScrapeBed> BedAsync(string page, HttpStatusCode status = HttpStatusCode.OK, string type = "text/html")
    {
        var bed = await ScrapeBed.CreateAsync("media = [\"cover\", \"screenshot\", \"logo\"]\n");
        bed.Rom("webgames/The frog one.url", $"[InternetShortcut]\r\nURL={Address}\r\n");
        bed.Http.On("GET", u => u.Host == "frogs.example", _ =>
        {
            var reply = Html(page, type);
            reply.StatusCode = status;
            return reply;
        });
        bed.Http.On("GET", u => u.Host == "img.example", r => FakeHttpHandler.Bytes(ScrapeBed.Png(r.Uri.AbsolutePath)));
        await bed.ScanAsync();
        return bed;
    }

    private static readonly GameKey Frogs = new("webgames", "the frog one.url");

    [Fact]
    public async Task A_browser_game_is_scraped_from_its_own_page_alone()
    {
        await using var bed = await BedAsync(ShopPage);
        using (var service = bed.Service(saveResponses: true))
        {
            await service.ScrapeGameAsync(Frogs, Ct);
        }

        var game = (await bed.Library.GetGameAsync(Frogs, Ct))!;
        Assert.Equal(("Bolt & Bramble", "Two Frogs", "Platformer"), (game.Title, game.Metadata!.Developer, game.Metadata.Genre));
        Assert.Equal(("ok", ScraperIds.WebPage), (game.Scrape!.Status, Assert.Single(game.Scrape.Providers)));
        Assert.True(File.Exists(bed.MediaFile("webgames/The frog one.url", MediaKinds.Cover, ".png")));
        Assert.True(File.Exists(bed.MediaFile("webgames/The frog one.url", MediaKinds.Screenshot, ".png")));

        // The logo is still wanted, but a search for the title could bring another game's: nobody else is asked.
        Assert.All(bed.Http.Requests, r => Assert.Contains(r.Uri.Host, (string[])["frogs.example", "img.example"]));

        // The address's pass isn't kept, and the library is rebuilt from what is, offline.
        Assert.DoesNotContain("secret", string.Concat(Directory.EnumerateFiles(bed.Paths.DataDir, "*.json", SearchOption.AllDirectories).Select(File.ReadAllText)), StringComparison.Ordinal);
        bed.Http.Offline = true;
        await bed.ReopenAsync(deleteLibrary: true);
        await bed.ScanAsync();
        Assert.Equal("Bolt & Bramble", (await bed.Library.GetGameAsync(Frogs, Ct))!.Title);
    }

    [Fact]
    public async Task Browser_games_are_scraped_with_no_provider_set_up()
    {
        await using var bed = await BedAsync(ShopPage);
        bed.Reconfigure("provider = \"igdb\"\nfallback = []\nmedia = [\"cover\"]\n");
        using var service = bed.Service(ScrapeBed.Accounts(screenScraper: false, igdb: false, steamGridDb: false));

        var result = await service.ScrapeSystemAsync("webgames", Ct);

        Assert.Equal((1, 1, 0), (result.Total, result.Done, result.Notices.Count));
        Assert.Equal([ScraperIds.WebPage], service.GetProviders("webgames").Where(p => p.InOrder && p.State == ProviderState.Ready).Select(p => p.Id));
        Assert.DoesNotContain(service.GetProviders(), p => p.Id == ScraperIds.WebPage && p.InOrder);
        Assert.Equal("ok", (await bed.Library.GetGameAsync(Frogs, Ct))!.Scrape!.Status);
    }

    [Theory]
    [InlineData(HttpStatusCode.Forbidden, "text/html", "error")]
    [InlineData(HttpStatusCode.NotFound, "text/html", "not_found")]
    [InlineData(HttpStatusCode.OK, "application/zip", "error")]
    public async Task A_site_that_refuses_is_that_game_s_failure_and_not_the_next_one_s(HttpStatusCode status, string type, string scraped)
    {
        await using var bed = await BedAsync(ShopPage, status, type);
        bed.Rom("webgames/Tidepool.url", "[InternetShortcut]\r\nURL=https://tides.example/\r\n");
        bed.Http.On("GET", u => u.Host == "tides.example", _ => Html(GamePage));
        await bed.ScanAsync();
        using var service = bed.Service();

        await service.ScrapeGameAsync(Frogs, Ct);
        await service.ScrapeGameAsync(new GameKey("webgames", "tidepool.url"), Ct);

        Assert.Equal(scraped, (await bed.Library.GetGameAsync(Frogs, Ct))!.Scrape!.Status);
        Assert.Equal("ok", (await bed.Library.GetGameAsync(new GameKey("webgames", "tidepool.url"), Ct))!.Scrape!.Status);
    }

    [Fact]
    public async Task Matching_by_hand_shows_the_page_first_and_other_systems_never_see_it()
    {
        await using var bed = await BedAsync(ShopPage);
        bed.Rom("megadrive/Sonic.md");
        await bed.ScanAsync();
        using var service = bed.Service();

        var frogs = (await service.SearchMatchesAsync(Frogs, null, Ct))!.Providers;
        Assert.Equal((ScraperIds.WebPage, "Bolt & Bramble"), (frogs[0].Provider, Assert.Single(frogs[0].Candidates).Name));
        Assert.DoesNotContain((await service.SearchMatchesAsync(new GameKey("megadrive", "sonic.md"), "", Ct))!.Providers, p => p.Provider == ScraperIds.WebPage);
    }

    [Fact]
    public async Task A_page_read_to_add_its_game_is_read_no_further_than_it_need_be_and_never_throws()
    {
        await using var bed = await BedAsync(ShopPage + new string(' ', 5_000_000) + "<meta property=og:type content=late>");
        using var service = bed.Service();

        Assert.Equal("Bolt & Bramble", (await service.ReadWebPageAsync(Address, Ct))!.Name);
        bed.Http.Offline = true;
        Assert.Null(await service.ReadWebPageAsync(Address, Ct));
    }
}

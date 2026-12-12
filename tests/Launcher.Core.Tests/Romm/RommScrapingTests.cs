using System.Text.Json;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>The RomM server as a scraping provider (A5 RomM, "Scraping"): its art for its games, and its ids for the others.</summary>
public sealed class RommScrapingTests : IAsyncLifetime
{
    private const string Settings = "[romm]\nurl = 'http://romm.test:8080/'\n";
    private const string Sha1 = "a80f876a89a8ceacc71da5d9c02b546970b17730";
    private static readonly GameKey Sonic = new("megadrive", "sonic the hedgehog 3 (europe).md");
    private static readonly GameKey Streets = new("megadrive", "streets of rage 2 (europe).md");

    private static readonly RommRom SonicRom = new()
    {
        Id = 1, PlatformId = 1, FsName = "Sonic the Hedgehog 3 (Europe).md", FullPath = "roms/Sega Mega Drive/Sonic the Hedgehog 3 (Europe).md",
        HasSimpleSingleFile = true, FsSizeBytes = 8, Name = "Sonic the Hedgehog 3", UpdatedAt = "2026-12-01T10:00:00+00:00",
    };

    private static readonly RommRom StreetsRom = new()
    {
        Id = 2, PlatformId = 1, FsName = "Streets of Rage 2 (Europe).md", FullPath = "roms/Sega Mega Drive/Streets of Rage 2 (Europe).md",
        HasSimpleSingleFile = true, FsSizeBytes = 2_097_152, Name = "Streets of Rage II", Summary = "Mr. X is back.",
        CrcHash = "e01fa526", Md5Hash = "aff6dc8b3df5cb1e3be1c2e2e9a8a0f5", Sha1Hash = Sha1, UpdatedAt = "2026-12-01T10:00:00+00:00",
        SsId = 1187, IgdbId = 1234,
        PathCoverLarge = "/assets/romm/resources/roms/1/2/cover/big.png?ts=2026-08-23 23:59:45",
        MergedScreenshots = ["/assets/romm/resources/roms/1/2/screenshots/0.png"],
        SsMetadata = new RommMediaPaths { Box2dPath = "roms/1/2/box2d/box2d.png", Box2dBackPath = "roms/1/2/box2d_back/back.png" },
    };

    private ScrapeBed _bed = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _bed = await ScrapeBed.CreateAsync("provider = 'screenscraper'\nfallback = []\nmedia = ['cover', 'back', 'screenshot']", Settings);
        _bed.Http
            .On("GET", u => u.Host == "romm.test" && u.AbsolutePath == "/api/platforms",
                _ => FakeHttpHandler.Json("""[{"id": 1, "slug": "megadrive", "fs_slug": "Sega Mega Drive", "name": "Mega Drive", "rom_count": 2}]"""))
            .On("GET", u => u.Host == "romm.test" && u.AbsolutePath == "/api/roms", r => FakeHttpHandler.Json(r.Query("with_rom_id_index") == "true"
                ? JsonSerializer.Serialize(new RommRomPage { RomIdIndex = [1, 2] }, RommJsonContext.Default.RommRomPage)
                : JsonSerializer.Serialize(new RommRomPage { Items = [SonicRom, StreetsRom] }, RommJsonContext.Default.RommRomPage)))
            .On("GET", u => u.Host == "romm.test" && u.AbsolutePath.StartsWith("/assets/romm/resources/", StringComparison.Ordinal),
                r => FakeHttpHandler.Bytes(ScrapeBed.Png(r.Uri.AbsolutePath)));
        _bed.Rom("megadrive/Sonic the Hedgehog 3 (Europe).md", "sonic 3!");
        await _bed.ScanAsync();
        using var romm = new RommService(_bed.Library, () => "rmm_test", (_, _) => new HttpClient(_bed.Http, disposeHandler: false));
        await romm.SyncAsync(null, Ct);
        _bed.Http.Requests.Clear();
    }

    public async ValueTask DisposeAsync() => await _bed.DisposeAsync();

    private Task<Dictionary<string, (string Id, string Method)>> MatchesOf(GameKey game) =>
        _bed.Library.ReadAsync(c => ScrapeStore.LoadContext(c, game)!.StoredMatches.ToDictionary(), Ct);

    private bool Asked(string host) => _bed.Http.Requests.Any(r => r.Uri.Host.EndsWith(host, StringComparison.Ordinal));

    [Fact]
    public async Task After_a_sync_RomM_alone_gives_the_servers_games_its_art_and_metadata_once()
    {
        using var service = _bed.Service();

        var first = await service.ScrapeRommAsync(Ct);
        var again = await service.ScrapeRommAsync(Ct);

        Assert.Equal((1, 0), (first.Total, again.Total));                       // the remote game, not the local one
        Assert.Equal("romm", _bed.SuppliedBy(Streets, MediaKinds.Cover));
        Assert.Equal("romm", _bed.SuppliedBy(Streets, MediaKinds.Back));
        Assert.Equal("romm", _bed.SuppliedBy(Streets, MediaKinds.Screenshot));
        Assert.Contains(_bed.Http.Requests, r => r.Uri.PathAndQuery == "/assets/romm/resources/roms/1/2/box2d/box2d.png");
        Assert.DoesNotContain(_bed.Http.Requests, r => r.Uri.AbsolutePath.Contains("/cover/", StringComparison.Ordinal));
        Assert.False(Asked("screenscraper.fr"));
        var game = (await _bed.Library.GetGameAsync(Streets, Ct))!;
        Assert.Equal(("Streets of Rage II", "Mr. X is back."), (game.Title, game.Metadata?.Description));
    }

    [Fact]
    public async Task RomMs_ids_become_the_other_providers_matches_and_they_fetch_by_them()
    {
        using var service = _bed.Service();
        await service.ScrapeRommAsync(Ct);

        var matches = await MatchesOf(Streets);
        await service.ScrapeGameAsync(Streets, Ct);

        Assert.Equal(("1187", MatchMethods.Romm), matches[ScraperIds.ScreenScraper]);
        Assert.Equal(("1234", MatchMethods.Romm), matches[ScraperIds.Igdb]);
        var request = Assert.Single(_bed.Http.Requests, r => r.Uri.AbsolutePath.Contains("jeuInfos.php", StringComparison.Ordinal));
        Assert.Equal(("1187", null), (request.Query("gameid"), request.Query("romnom")));
    }

    [Fact]
    public async Task A_game_only_on_the_server_is_scraped_with_RomMs_hashes_without_a_file()
    {
        _bed.Reconfigure("provider = 'screenscraper'\nfallback = []\nmedia = ['cover']");
        using var service = _bed.Service();

        await service.ScrapeGameAsync(Streets, Ct);

        var request = Assert.Single(_bed.Http.Requests, r => r.Uri.AbsolutePath.Contains("jeuInfos.php", StringComparison.Ordinal));
        Assert.Equal((Sha1, "Streets of Rage 2 (Europe).md"), (request.Query("sha1"), request.Query("romnom")));
        Assert.DoesNotContain(_bed.Log.Lines, l => l.Contains("Couldn't hash", StringComparison.Ordinal));
    }

    [Fact]
    public async Task A_local_game_the_sync_linked_is_RomMs_by_its_link()
    {
        _bed.Reconfigure("provider = 'romm'\nfallback = []\nmedia = ['cover']");
        using var service = _bed.Service();

        var result = await service.ScrapeGameAsync(Sonic, Ct);

        Assert.Equal((1, 0), (result.Done, result.Failed));
        Assert.Equal(("1", MatchMethods.Filename), (await MatchesOf(Sonic))[ScraperIds.Romm]);
        Assert.Equal("Sonic the Hedgehog 3", (await _bed.Library.GetGameAsync(Sonic, Ct))!.Title);
    }

    [Fact]
    public async Task The_match_panel_offers_RomMs_games_with_their_covers()
    {
        using var service = _bed.Service();

        var search = (await service.SearchMatchesAsync(Streets, "Streets of Rage", Ct))!;

        var romm = Assert.Single(search.Providers, p => p.Provider == ScraperIds.Romm);
        var hit = Assert.Single(romm.Candidates);
        Assert.Equal(("2", "Streets of Rage II"), (hit.ProviderGameId, hit.Name));
        Assert.NotNull(hit.Cover);
    }

    [Fact]
    public void The_front_cover_is_the_boxs_front_whatever_RomMs_cover_art_is()
    {
        var server = new Uri("http://romm.test:8080/");
        string? CoverOf(RommRom rom) => RommScraper.Parse(rom, server).Media!.SingleOrDefault(m => m.Kind == MediaKinds.Cover)?.Url;
        var coverArtOnly = StreetsRom with { SsMetadata = null };  // RomM's cover art may be a 3D box or a mix image

        var screenScraper = CoverOf(coverArtOnly with { SsMetadata = new RommMediaPaths { Box2dPath = "roms/1/2/box2d/box2d.png" } });
        var launchBox = CoverOf(coverArtOnly with { SsMetadata = new RommMediaPaths(), LaunchboxMetadata = new RommMediaPaths { Box2dPath = "roms/1/2/box2d/lb.png" } });
        var neither = CoverOf(coverArtOnly);

        Assert.Equal("http://romm.test:8080/assets/romm/resources/roms/1/2/box2d/box2d.png", screenScraper);
        Assert.Equal("http://romm.test:8080/assets/romm/resources/roms/1/2/box2d/lb.png", launchBox);
        Assert.Null(neither);
    }

    [Fact]
    public void Each_kind_of_art_is_ScreenScrapers_else_LaunchBoxs()
    {
        // RomM sends both blobs, the provider it didn't match with every path null (Sonic on the owner's server).
        var server = new Uri("http://romm.test:8080/");
        var rom = StreetsRom with
        {
            SsMetadata = new RommMediaPaths { Box2dBackPath = "roms/1/2/ss_back.png" },
            LaunchboxMetadata = new RommMediaPaths
            {
                Box2dBackPath = "roms/1/2/lb_back.png", Box2dSidePath = "roms/1/2/lb_side.png", PhysicalPath = "roms/1/2/lb_physical.png",
                LogoPath = "roms/1/2/lb_logo.png", FanartPath = "roms/1/2/lb_fanart.png",
            },
        };

        var media = RommScraper.Parse(rom, server).Media!.ToDictionary(m => m.Kind, m => m.Url[(server.AbsoluteUri.Length + "assets/romm/resources/".Length)..]);

        Assert.Equal("roms/1/2/ss_back.png", media[MediaKinds.Back]);
        Assert.Equal("roms/1/2/lb_side.png", media[MediaKinds.Spine]);
        Assert.Equal("roms/1/2/lb_physical.png", media[MediaKinds.Label]);
        Assert.Equal("roms/1/2/lb_logo.png", media[MediaKinds.Logo]);
        Assert.Equal("roms/1/2/lb_fanart.png", media[MediaKinds.Hero]);
    }

    [Fact]
    public async Task A_systems_scrape_takes_its_games_on_the_server_only_while_they_are_shown()
    {
        using var service = _bed.Service();

        var hidden = await service.CountSystemAsync("megadrive", Ct);
        _bed.Library.ShowRemote = true;
        var shown = await service.CountSystemAsync("megadrive", Ct);

        Assert.Equal((1, 2), (hidden.Games, shown.Games));
    }
}

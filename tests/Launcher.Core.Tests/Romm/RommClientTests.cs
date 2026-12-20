using System.Net;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>RomM's API (A5 RomM; docs/romm-api.md), on answers recorded from a RomM 5.5.2 server.</summary>
public class RommClientTests
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string Token = "rmm_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";

    internal static string Fixture(string name) => File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "Romm", "Fixtures", name));

    private static (RommClient Client, FakeHttpHandler Handler) Create(string? token = Token)
    {
        var handler = new FakeHttpHandler();
        var http = new ScraperHttp(new HttpClient(handler), TimeProvider.System, (_, _) => Task.CompletedTask, new RetryPolicy(2, TimeSpan.Zero, TimeSpan.Zero), new ListLog());
        var gate = new ProviderGate(RommClient.Provider, 2, null, null, TimeProvider.System, (_, _) => Task.CompletedTask);
        return (new RommClient(Server, token, http, gate), handler);
    }

    private static Func<Uri, bool> At(string path) => uri => uri.AbsolutePath == path;

    [Fact]
    public async Task The_heartbeat_gives_the_version_and_is_asked_without_the_token()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/heartbeat"), _ => FakeHttpHandler.Json(Fixture("heartbeat.json")));

        Assert.Equal("5.5.2", await client.GetVersionAsync(TimeSpan.FromSeconds(5), CancellationToken.None));
        Assert.Null(Assert.Single(handler.Requests).Authorization);
    }

    [Fact]
    public async Task Platforms_are_read_with_their_slug_folder_and_scraping_ids()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/platforms"), _ => FakeHttpHandler.Json(Fixture("platforms.json")));

        var platforms = (await client.GetPlatformsAsync(CancellationToken.None)).ToDictionary(p => p.Slug!);

        Assert.Equal(["dc", "dos", "gp32", "sega32"], platforms.Keys.Order(StringComparer.Ordinal));
        var dreamcast = platforms["dc"];
        Assert.Equal(("Sega Dreamcast", 235, 23, 23), (dreamcast.FsSlug, dreamcast.RomCount, dreamcast.IgdbId, dreamcast.SsId));
        Assert.Null(platforms["gp32"].IgdbId);
        Assert.Equal("Bearer " + Token, Assert.Single(handler.Requests).Authorization);
    }

    [Fact]
    public async Task Firmware_is_listed_with_its_platform_hashes_and_RomM_s_check()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/firmware"), _ => FakeHttpHandler.Json(Fixture("firmware.json")));

        var firmware = (await client.GetFirmwareAsync(12, CancellationToken.None)).ToDictionary(f => f.FileName);

        var bios = firmware["scph39001.bin"];
        Assert.Equal((12, 4194304L, "d5ce2c7d119f563ce04bc04dbc3a323e", true, false), (bios.PlatformId, bios.FileSizeBytes, bios.Md5Hash, bios.IsVerified, bios.MissingFromFs));
        Assert.False(firmware["SCPH30004R.bin"].IsVerified);
        Assert.Equal(16, firmware.Count);
        var request = Assert.Single(handler.Requests);
        Assert.Equal(("12", "Bearer " + Token), (request.Query("platform_id"), request.Authorization));
    }

    [Fact]
    public async Task A_page_of_ROMs_has_their_paths_metadata_and_art()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/roms"), _ => FakeHttpHandler.Json(Fixture("roms_page.json")));

        var page = await client.GetRomsAsync(0, null, CancellationToken.None);

        var skulls = page.Items[0];
        Assert.Equal(("3 Skulls of the Toltecs (1996).zip", "roms/Microsoft MS-DOS/3 Skulls of the Toltecs (1996).zip"), (skulls.FsName, skulls.FullPath));
        Assert.True(skulls.HasSimpleSingleFile);
        Assert.Equal(["Adventure", "Point-and-click", "Puzzle"], skulls.Metadatum!.Genres);
        Assert.Equal((851990400000L, 60.6, "1"), (skulls.Metadatum.FirstReleaseDate!.Value, skulls.Metadatum.AverageRating!.Value, skulls.Metadatum.PlayerCount));
        Assert.StartsWith("/assets/romm/resources/roms/15/1436/cover/big.png?ts=", skulls.PathCoverLarge, StringComparison.Ordinal);
        Assert.Equal("roms/15/1436/manual/1436.pdf", skulls.PathManual);
        Assert.Equal("roms/15/1436/box2d_back/box2d_back.png", skulls.SsMetadata!.Box2dBackPath);
        Assert.Equal("3587c8a3", skulls.CrcHash);
        Assert.True(page.Items[1].HasMultipleFiles);
        Assert.True(page.Items[1].Files is null or { Count: 0 });

        // The age ratings with their boards are the providers' blobs': IGDB's, then ScreenScraper's, then LaunchBox's ESRB.
        Assert.Equal([new AgeRating("usk", "6")], RommScraper.AgeRatingsOf(skulls));              // LaunchBox's "Not Rated" left out
        Assert.Equal([new AgeRating("pegi", "12"), new AgeRating("esrb", "M"), new AgeRating("usk", "12"), new AgeRating("classind", "16")],
            RommScraper.AgeRatingsOf(page.Items.Single(r => r.Id == 1619)));
        Assert.Equal([new AgeRating("esrb", "E"), new AgeRating("cero", "A")], RommScraper.AgeRatingsOf(page.Items.Single(r => r.Id == 40)));   // KA is E; ELSPA left out

        var query = Assert.Single(handler.Requests);
        Assert.Equal(("1000", "0", "false", "true", null),
            (query.Query("limit"), query.Query("offset"), query.Query("with_files"), query.Query("with_provider_metadata"), query.Query("updated_after")));
    }

    [Fact]
    public async Task Every_ROMs_id_comes_in_one_small_request()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/roms"), _ => FakeHttpHandler.Json(Fixture("roms_page.json")));

        Assert.Equal([1436, 1619, 40], await client.GetRomIdsAsync(CancellationToken.None));
        var request = Assert.Single(handler.Requests);
        Assert.Equal(("1", "true"), (request.Query("limit"), request.Query("with_rom_id_index")));
    }

    [Fact]
    public async Task Changes_since_a_time_are_asked_for_with_it_encoded()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/roms"), _ => FakeHttpHandler.Json("""{"items": []}"""));

        await client.GetRomsAsync(1000, "2026-12-08T22:17:49+00:00", CancellationToken.None);

        var request = Assert.Single(handler.Requests);
        Assert.Equal(("1000", "2026-12-08T22:17:49+00:00"), (request.Query("offset"), request.Query("updated_after")));
        Assert.Contains("%2B00%3A00", request.Uri.Query, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_multi_file_ROMs_files_are_asked_for_by_id_with_their_hashes()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/roms"), _ => FakeHttpHandler.Json(Fixture("roms_files.json")));

        var rom = Assert.Single(await client.GetRomsByIdAsync([1619], withFiles: true, CancellationToken.None));

        Assert.Equal(
            ["Alone in the Dark - The New Nightmare (Europe) (Disc 1).chd", "Alone in the Dark - The New Nightmare (Europe) (Disc 2).chd", "Alone in the Dark - The New Nightmare (Europe).m3u"],
            rom.Files!.Select(f => f.FileName).Order(StringComparer.Ordinal));
        Assert.All(rom.Files!, f => Assert.True(f.IsTopLevel && f.FileSizeBytes > 0 && f.Sha1Hash is { Length: 40 }));
        var request = Assert.Single(handler.Requests);
        Assert.Equal(("true", "1619"), (request.Query("with_files"), request.Query("rom_ids")));
    }

    [Fact]
    public async Task Ids_are_asked_for_at_most_500_at_a_time()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/roms"), _ => FakeHttpHandler.Json("""{"items": []}"""));

        await client.GetRomsByIdAsync([.. Enumerable.Range(1, 1001)], withFiles: false, CancellationToken.None);

        Assert.Equal([500, 500, 1], handler.Requests.Select(r => r.Uri.Query.Split("rom_ids=").Length - 1));
    }

    [Fact]
    public async Task Ids_are_asked_for_with_their_files_at_most_10_at_a_time()
    {
        // 500, then 50, at once took a real server longer than a request may (2026-12-11).
        var (client, handler) = Create();
        handler.On("GET", At("/api/roms"), _ => FakeHttpHandler.Json("""{"items": []}"""));

        await client.GetRomsByIdAsync([.. Enumerable.Range(1, 21)], withFiles: true, CancellationToken.None);

        Assert.Equal([10, 10, 1], handler.Requests.Select(r => r.Uri.Query.Split("rom_ids=").Length - 1));
    }

    [Fact]
    public async Task What_is_read_never_holds_the_ScreenScraper_credentials_RomM_puts_in_its_urls()
    {
        // RomM's url_cover, url_manual and the blobs' *_url carry RomM's ScreenScraper developer id and password in
        // plain text (docs/romm-api.md): the launcher's types leave them out, so nothing it keeps can hold them.
        Assert.Contains("devpassword=FAKEDEVPASSWORD", Fixture("roms_page.json"), StringComparison.Ordinal);
        var (client, handler) = Create();
        handler.On("GET", At("/api/roms"), _ => FakeHttpHandler.Json(Fixture("roms_page.json")));

        var page = await client.GetRomsAsync(0, null, CancellationToken.None);

        var kept = JsonSerializer.Serialize(page, RommJsonContext.Default.RommRomPage);
        Assert.DoesNotContain("FAKEDEV", kept, StringComparison.Ordinal);
        Assert.DoesNotContain("screenscraper.fr", kept, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_refused_token_is_an_auth_failure()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/platforms"), _ => FakeHttpHandler.Json("""{"detail": "Not authenticated"}""", HttpStatusCode.Unauthorized));

        var failure = await Assert.ThrowsAsync<ProviderException>(() => client.GetPlatformsAsync(CancellationToken.None));

        Assert.Equal(ProviderFailure.AuthFailed, failure.Failure);
    }

    [Fact]
    public async Task Without_a_token_nothing_that_needs_one_is_asked()
    {
        var (client, handler) = Create(token: null);

        var failure = await Assert.ThrowsAsync<ProviderException>(() => client.GetPlatformsAsync(CancellationToken.None));

        Assert.Equal(ProviderFailure.AuthFailed, failure.Failure);
        Assert.Empty(handler.Requests);
    }

    [Fact]
    public async Task An_answer_that_isnt_RomMs_json_fails_safely()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/platforms"), _ => FakeHttpHandler.Text("<html>a router's login page</html>", HttpStatusCode.OK));

        var failure = await Assert.ThrowsAsync<ProviderException>(() => client.GetPlatformsAsync(CancellationToken.None));

        Assert.Equal(ProviderFailure.Rejected, failure.Failure);
    }

    [Fact]
    public async Task A_pairing_code_is_exchanged_for_a_token_that_its_ToString_never_shows()
    {
        var (client, handler) = Create(token: null);
        handler.On("POST", At("/api/client-tokens/exchange"), _ => FakeHttpHandler.Json(Fixture("pairing.json")));

        var pairing = await client.ExchangeCodeAsync("3F8N5FKA", CancellationToken.None);

        Assert.Equal((7, "rmm_" + string.Concat(Enumerable.Repeat("0123456789abcdef", 4))), (pairing.Id, pairing.RawToken));
        Assert.DoesNotContain("rmm_", pairing.ToString(), StringComparison.Ordinal);
        var request = Assert.Single(handler.Requests);
        Assert.Equal(("""{"code":"3F8N5FKA"}""", null), (request.Body, request.Authorization));
    }

    [Theory]
    [InlineData(HttpStatusCode.NotFound)]
    [InlineData(HttpStatusCode.Forbidden)]
    public async Task A_wrong_or_stale_pairing_code_says_so(HttpStatusCode status)
    {
        var (client, handler) = Create(token: null);
        handler.On("POST", At("/api/client-tokens/exchange"), _ => FakeHttpHandler.Json("""{"detail": "Invalid or expired code"}""", status));

        var failure = await Assert.ThrowsAsync<ProviderException>(() => client.ExchangeCodeAsync("3F8N5FKA", CancellationToken.None));

        Assert.Equal(ProviderFailure.Rejected, failure.Failure);
        Assert.Contains("a minute old", failure.Message, StringComparison.Ordinal);
    }

    [Fact]
    public void A_certificate_the_system_rejects_is_accepted_only_if_the_user_trusted_it()
    {
        using var key = ECDsa.Create();
        using var certificate = new CertificateRequest("CN=romm.home", key, HashAlgorithmName.SHA256)
            .CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(1));
        var expected = Convert.ToHexString(SHA256.HashData(certificate.RawData));

        Assert.False(RommClient.Accepts(SslPolicyErrors.RemoteCertificateChainErrors, certificate, null, out var fingerprint));
        Assert.Equal(expected, fingerprint);
        Assert.True(RommClient.Accepts(SslPolicyErrors.RemoteCertificateChainErrors, certificate, expected, out _));
        Assert.False(RommClient.Accepts(SslPolicyErrors.RemoteCertificateNameMismatch, certificate, expected, out var mismatch));
        Assert.Null(mismatch);
        Assert.True(RommClient.Accepts(SslPolicyErrors.None, certificate, null, out _));
    }
}

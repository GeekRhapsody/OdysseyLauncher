using System.Text.Json;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Romm;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>RomM's art for its games, fetched as it's shown and kept apart from the media folder (A5 RomM, "Art on demand").</summary>
public sealed class RommArtCacheTests : IAsyncLifetime
{
    private const string Settings = "[romm]\nurl = 'http://romm.test:8080/'\n";
    private static readonly GameKey Sonic = new("megadrive", "sonic the hedgehog 3 (europe).md");
    private static readonly GameKey Streets = new("megadrive", "streets of rage 2 (europe).md");

    private static readonly RommRom SonicRom = new()
    {
        Id = 1, PlatformId = 1, FsName = "Sonic the Hedgehog 3 (Europe).md", FullPath = "roms/Sega Mega Drive/Sonic the Hedgehog 3 (Europe).md",
        HasSimpleSingleFile = true, FsSizeBytes = 8, Name = "Sonic the Hedgehog 3", UpdatedAt = "2026-12-01T10:00:00+00:00",
        SsMetadata = new RommMediaPaths { Box2dPath = "roms/1/1/box2d/box2d.png" },
    };

    private static readonly RommRom StreetsRom = new()
    {
        Id = 2, PlatformId = 1, FsName = "Streets of Rage 2 (Europe).md", FullPath = "roms/Sega Mega Drive/Streets of Rage 2 (Europe).md",
        HasSimpleSingleFile = true, FsSizeBytes = 2_097_152, Name = "Streets of Rage II", UpdatedAt = "2026-12-01T10:00:00+00:00",
        MergedScreenshots = ["/assets/romm/resources/roms/1/2/screenshots/0.png"],
        SsMetadata = new RommMediaPaths { Box2dPath = "roms/1/2/box2d/box2d.png", Box2dBackPath = "roms/1/2/box2d_back/back.png", LogoPath = "roms/1/2/logo/logo.png" },
    };

    private ScrapeBed _bed = null!;
    private RommArtCache _art = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _bed = await ScrapeBed.CreateAsync("provider = 'screenscraper'\nfallback = []\nmedia = ['cover', 'back', 'screenshot', 'video']", Settings);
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
        using (var romm = new RommService(_bed.Library, () => "rmm_test", (_, _) => new HttpClient(_bed.Http, disposeHandler: false)))
        {
            await romm.SyncAsync(null, Ct);
        }

        _bed.Library.ShowRemote = true;
        _bed.Http.Requests.Clear();
        _art = new RommArtCache(_bed.Library, _bed.Log, _ => new HttpClient(_bed.Http, disposeHandler: false));
    }

    public async ValueTask DisposeAsync()
    {
        _art.Dispose();
        await _bed.DisposeAsync();
    }

    private async Task<long> IdOf(GameKey game) => (await _bed.Library.GetGameAsync(game, Ct))!.GameId;

    private async Task<Dictionary<string, string>> ShownMedia(GameKey game)
    {
        var rows = await _bed.Library.GetGameMediaAsync("megadrive", [MediaKinds.Cover, MediaKinds.Back, MediaKinds.Screenshot], Ct);
        var id = await IdOf(game);
        return rows.Where(r => r.GameId == id).ToDictionary(r => r.Kind, r => r.Media.Path);
    }

    private int AssetRequests => _bed.Http.Requests.Count(r => r.Uri.AbsolutePath.StartsWith("/assets/", StringComparison.Ordinal));

    [Fact]
    public async Task A_shown_games_art_is_fetched_apart_from_the_media_folder_and_the_grid_shows_it()
    {
        using var arrived = new SemaphoreSlim(0);
        _bed.Library.MediaChanged += (_, e) =>
        {
            if (e.Games?.Contains(Streets) == true)
            {
                arrived.Release();
            }
        };

        await _art.RequestAsync([await IdOf(Sonic), await IdOf(Streets)], [MediaKinds.Cover, MediaKinds.Back], Ct);

        // The two kinds download side by side, and the first to arrive raises MediaChanged before the second is in.
        Dictionary<string, string> shown;
        while ((shown = await ShownMedia(Streets)).Count < 2)
        {
            Assert.True(await arrived.WaitAsync(TimeSpan.FromSeconds(10), Ct), "the art never arrived");
        }

        Assert.Equal([MediaKinds.Back, MediaKinds.Cover], shown.Keys.Order());               // what was asked for, not the screenshot
        Assert.All(shown.Values, path => Assert.StartsWith("romm-art/megadrive/", path, StringComparison.Ordinal));
        Assert.All(shown.Values, path => Assert.True(File.Exists(_bed.Library.MediaPath(path))));
        Assert.Empty(await ShownMedia(Sonic));                                               // a local game isn't RomM's to show
        Assert.Equal(2, AssetRequests);
        Assert.False(Directory.Exists(Path.Combine(_bed.Library.MediaDir, "megadrive")));
        var row = (await _bed.Library.GetGamesAsync("megadrive", Ct)).Games.Single(g => g.Title == "Streets of Rage II");
        Assert.Equal(shown[MediaKinds.Cover], row.CoverPath);
    }

    [Fact]
    public async Task Only_what_Scraping_Media_names_and_the_ROM_has_is_asked_and_never_twice()
    {
        var id = await IdOf(Streets);

        await _art.FetchAsync(id, [MediaKinds.Cover, MediaKinds.Logo, MediaKinds.Video], Ct);   // logo isn't in Scraping > Media; no video on the server
        await _art.FetchAsync(id, [MediaKinds.Cover, MediaKinds.Logo, MediaKinds.Video], Ct);

        Assert.Equal(1, AssetRequests);
        Assert.Contains(_bed.Http.Requests, r => r.Uri.AbsolutePath == "/assets/romm/resources/roms/1/2/box2d/box2d.png");
    }

    [Fact]
    public async Task The_media_folders_file_wins_and_its_kind_is_not_fetched()
    {
        var id = await IdOf(Streets);
        var own = _bed.MediaFile("megadrive/Streets of Rage 2 (Europe).md", MediaKinds.Cover, ".png");
        Directory.CreateDirectory(Path.GetDirectoryName(own)!);
        File.WriteAllBytes(own, ScrapeBed.Png("own"));
        await _bed.ScanAsync();

        await _art.FetchAsync(id, [MediaKinds.Cover, MediaKinds.Screenshot], Ct);

        var shown = await ShownMedia(Streets);
        Assert.StartsWith("media/", shown[MediaKinds.Cover], StringComparison.Ordinal);
        Assert.StartsWith("romm-art/", shown[MediaKinds.Screenshot], StringComparison.Ordinal);
        Assert.Equal(1, AssetRequests);
    }

    [Fact]
    public async Task Forgetting_a_games_art_deletes_its_rows_and_files_and_a_rebuild_finds_the_files_again()
    {
        var id = await IdOf(Streets);
        await _art.FetchAsync(id, [MediaKinds.Cover], Ct);
        var file = _bed.Library.MediaPath((await ShownMedia(Streets))[MediaKinds.Cover]);

        await _bed.Library.WriteAsync(c => LibraryStore.DeleteRommArt(c, [Streets]), Ct);  // as a rebuild leaves it: the file, no row
        await _art.FetchAsync(id, [MediaKinds.Cover], Ct);
        var found = await ShownMedia(Streets);
        await _art.ForgetAsync(Streets, Ct);

        Assert.Equal(1, AssetRequests);                                                       // the file was used again
        Assert.True(found.ContainsKey(MediaKinds.Cover));
        Assert.Empty(await ShownMedia(Streets));
        Assert.False(File.Exists(file));
    }

    [Fact]
    public async Task Clearing_at_start_up_deletes_the_last_sessions_art_and_what_an_earlier_start_left_and_it_is_fetched_again()
    {
        var id = await IdOf(Streets);
        await _art.FetchAsync(id, [MediaKinds.Cover], Ct);
        var file = _bed.Library.MediaPath((await ShownMedia(Streets))[MediaKinds.Cover]);
        var left = Path.Combine(_bed.Library.RommArtDir + "-old", "killed", "megadrive", "covers", "x.png");     // a start killed while deleting
        Directory.CreateDirectory(Path.GetDirectoryName(left)!);
        File.WriteAllBytes(left, ScrapeBed.Png("left"));

        await _art.ClearAsync();

        Assert.Empty(await ShownMedia(Streets));
        Assert.False(File.Exists(file));
        Assert.False(Directory.Exists(_bed.Library.RommArtDir));
        Assert.False(Directory.Exists(_bed.Library.RommArtDir + "-old"));

        await _art.FetchAsync(id, [MediaKinds.Cover], Ct);                                     // not the file again, as after a rebuild: it's gone
        Assert.Equal(2, AssetRequests);
        Assert.True(File.Exists(_bed.Library.MediaPath((await ShownMedia(Streets))[MediaKinds.Cover])));
    }
}

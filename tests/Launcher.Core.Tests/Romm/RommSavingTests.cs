using System.Net;
using System.Text.Json;
using System.Text.Json.Nodes;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>Saving a game's metadata and media to RomM (A5 RomM, "Saving to RomM"), adding it there when RomM doesn't have it.</summary>
public sealed class RommSavingTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    // The Windows system's extensions are each OS's own (systems.linux.toml): a shortcut on Windows, a script on Linux.
    private static readonly string HalfLifeFile = OperatingSystem.IsWindows() ? "Half-Life.lnk" : "Half-Life.sh";
    private static readonly GameKey HalfLife = new("windows", HalfLifeFile.ToLowerInvariant());

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly List<RommRom> _roms = [];
    private LibraryService _library = null!;
    private RommService _romm = null!;

    public RommSavingTests()
    {
        _handler
            .On("GET", u => u.AbsolutePath == "/api/platforms", _ => FakeHttpHandler.Json("""
                [{"id": 5, "slug": "win", "fs_slug": "windows", "name": "Windows", "rom_count": 40},
                 {"id": 6, "slug": "snes", "fs_slug": "snes", "name": "SNES", "rom_count": 2}]
                """))
            .On("GET", u => u.AbsolutePath == "/api/roms", r => FakeHttpHandler.Json(r.Query("with_rom_id_index") == "true"
                ? JsonSerializer.Serialize(new RommRomPage { RomIdIndex = [.. _roms.Select(rom => rom.Id)] }, RommJsonContext.Default.RommRomPage)
                : JsonSerializer.Serialize(new RommRomPage { Items = [.. _roms] }, RommJsonContext.Default.RommRomPage)))
            .On("GET", u => u.AbsolutePath == "/api/roms/9", _ => FakeHttpHandler.Json("""{"id": 9, "manual_metadata": {"franchises": ["Half-Life"]}}"""))
            .On("PUT", u => u.AbsolutePath == "/api/roms/9", _ => FakeHttpHandler.Json("""{"id": 9}"""))
            .On("POST", u => u.AbsolutePath == "/api/roms/physical", _ => FakeHttpHandler.Json("""{"id": 9, "manual_metadata": null}"""));
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _dir.File($"ROMs/windows/{HalfLifeFile}", "shortcut");
        _library = await LibraryService.OpenAsync(LoadConfig(), _dir.Combine("data"), null, Ct);
        _library.IndexMedia = true;
        await _library.RescanAsync(null, null, Ct);
        await _library.SetMetadataOverrideAsync(
            HalfLife, new MetadataOverride("Gordon Freeman's first day.", "1998-11-19", "Valve", "Sierra", "Shooter, Action", "1", 0.9), Ct);
        _romm = new RommService(_library, () => "rmm_test", (_, _) => new HttpClient(_handler, disposeHandler: false));
        await _romm.SyncAsync(null, Ct);
    }

    public ValueTask DisposeAsync()
    {
        _romm.Dispose();
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private AppConfig LoadConfig() =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\n"),
        }).Config;

    private RecordedRequest[] Sent(string method, string path) => [.. _handler.Requests.Where(r => r.Method == method && r.Uri.AbsolutePath == path)];

    [Fact]
    public async Task A_game_RomM_lacks_is_added_to_its_systems_platform_with_no_file_then_its_metadata_saved()
    {
        Assert.Equal(("Windows", null), ((await _romm.DescribeSaveAsync(HalfLife, Ct))!.Platform?.Name, (await _romm.DescribeSaveAsync(HalfLife, Ct))!.RomId));

        var outcome = await _romm.SaveAsync(HalfLife, Ct);

        Assert.Equal((9, true), (outcome.RomId, outcome.Added));
        Assert.Equal(["title", "description", "genre", "developer", "publisher", "release date"], outcome.Fields);
        Assert.Equal(["players", "rating"], outcome.FieldsLeft);
        Assert.Empty(outcome.Media);
        var added = JsonNode.Parse(Assert.Single(Sent("POST", "/api/roms/physical")).Body!)!;
        Assert.Equal((5, "Half-Life"), ((int)added["platform_id"]!, (string?)added["name"]));
        var form = Assert.Single(Sent("PUT", "/api/roms/9")).Body!;
        Assert.Contains("Gordon Freeman's first day.", form, StringComparison.Ordinal);
        Assert.Contains("""{"franchises":["Half-Life"],"genres":["Shooter","Action"],"developers":["Valve"],"publishers":["Sierra"],"first_release_date":911433600000}""", form, StringComparison.Ordinal);
        Assert.Equal("Bearer rmm_test", Assert.Single(Sent("PUT", "/api/roms/9")).Authorization);
        Assert.DoesNotContain("name=artwork", form, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Saving_again_changes_the_ROM_it_was_saved_to_rather_than_adding_another()
    {
        await _romm.SaveAsync(HalfLife, Ct);

        var again = await _romm.SaveAsync(HalfLife, Ct);

        Assert.Equal((9, false), (again.RomId, again.Added));
        Assert.Single(Sent("POST", "/api/roms/physical"));
        Assert.Equal(9, (await _romm.DescribeSaveAsync(HalfLife, Ct))!.RomId);
    }

    [Fact]
    public async Task A_ROM_RomM_has_lost_since_is_forgotten_and_the_game_added_again()
    {
        await _romm.SaveAsync(HalfLife, Ct);
        _handler
            .On("GET", u => u.AbsolutePath == "/api/roms/9", _ => FakeHttpHandler.Text("""{"detail": "Not found"}""", HttpStatusCode.NotFound))
            .On("POST", u => u.AbsolutePath == "/api/roms/physical", _ => FakeHttpHandler.Json("""{"id": 12}"""))
            .On("GET", u => u.AbsolutePath == "/api/roms/12", _ => FakeHttpHandler.Json("""{"id": 12}"""))
            .On("PUT", u => u.AbsolutePath == "/api/roms/12", _ => FakeHttpHandler.Json("""{"id": 12}"""));

        var outcome = await _romm.SaveAsync(HalfLife, Ct);

        Assert.Equal((12, true), (outcome.RomId, outcome.Added));
        Assert.Equal(12, (await _romm.DescribeSaveAsync(HalfLife, Ct))!.RomId);
    }

    [Fact]
    public async Task A_name_RomM_already_has_on_the_platform_is_found_after_a_sync_and_used()
    {
        _handler.On("POST", u => u.AbsolutePath == "/api/roms/physical", _ => FakeHttpHandler.Text("""{"detail": "exists"}""", HttpStatusCode.Conflict));
        _roms.Add(new RommRom { Id = 9, PlatformId = 5, FsName = "Half-Life", FullPath = "roms/windows/physical/Half-Life", IsPhysical = true, Name = "Half-Life", UpdatedAt = "2026-12-09T10:00:00+00:00" });

        var outcome = await _romm.SaveAsync(HalfLife, Ct);

        Assert.Equal((9, false), (outcome.RomId, outcome.Added));
        _library.ShowRemote = true;
        Assert.Equal(["Half-Life"], (await _library.GetGamesAsync("windows", Ct)).Games.Select(g => g.Title));
    }

    [Fact]
    public async Task The_cover_goes_with_the_metadata_and_a_PDF_manual_after_and_what_RomM_cant_take_is_named()
    {
        _dir.File("data/media/windows/manuals/Half-Life.pdf", "%PDF-1.4");
        _dir.File("data/media/windows/screenshots/Half-Life.png");
        File.WriteAllBytes(_dir.Combine("data", "media", "windows", "screenshots", "Half-Life.png"), TestImages.Png(16, 16));
        _dir.File("data/media/windows/covers/Half-Life.png");
        File.WriteAllBytes(_dir.Combine("data", "media", "windows", "covers", "Half-Life.png"), TestImages.Png(16, 16));
        await _library.RescanAsync(null, null, Ct);
        _handler.On("POST", u => u.AbsolutePath == "/api/roms/9/manuals", _ => new HttpResponseMessage(HttpStatusCode.Created));

        var outcome = await _romm.SaveAsync(HalfLife, Ct);

        Assert.Equal([MediaKinds.Cover, MediaKinds.Manual], outcome.Media);
        Assert.Equal([MediaKinds.Screenshot], outcome.MediaLeft);
        Assert.Contains("title", outcome.Fields);
        var form = Assert.Single(Sent("PUT", "/api/roms/9")).Body!;
        Assert.Contains("name=artwork; filename=cover.png", form, StringComparison.Ordinal);
        Assert.Contains("Gordon Freeman's first day.", form, StringComparison.Ordinal);
        Assert.Contains("name=manual.pdf", Assert.Single(Sent("POST", "/api/roms/9/manuals")).Body!, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_read_only_token_is_told_it_needs_the_write_scope()
    {
        _handler.On("POST", u => u.AbsolutePath == "/api/roms/physical", _ => FakeHttpHandler.Text("""{"detail": "Forbidden"}""", HttpStatusCode.Forbidden));

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _romm.SaveAsync(HalfLife, Ct));

        Assert.Equal(ProviderFailure.Rejected, refused.Failure);
        Assert.Contains("roms.write", refused.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_system_with_no_platform_on_the_server_cant_be_saved_and_says_why()
    {
        _dir.File("ROMs/n64/Mario.z64", "rom");
        await _library.RescanAsync(null, null, Ct);
        var mario = new GameKey("n64", "mario.z64");

        Assert.Contains("no platform for Nintendo 64", (await _romm.DescribeSaveAsync(mario, Ct))!.Problem, StringComparison.Ordinal);
        await Assert.ThrowsAsync<InvalidOperationException>(() => _romm.SaveAsync(mario, Ct));
        Assert.Empty(Sent("POST", "/api/roms/physical"));
    }

    [Fact]
    public void A_ROM_with_the_games_file_name_on_its_systems_platforms_is_the_one_it_saves_to()
    {
        var game = new GameDetails(new GameKey("snes", "f-zero (usa).sfc"), 1, "", "F-Zero (USA).sfc", "", "F-Zero", null, null, null, null, null, 0, false, false, null);
        var snapshot = new RommSnapshot(
            [new RommPlatform { Id = 6, Slug = "snes", FsSlug = "snes", RomCount = 2 }],
            [
                new RommRom { Id = 3, PlatformId = 6, FsName = "F-Zero", IsPhysical = true },
                new RommRom { Id = 4, PlatformId = 6, FsName = "F-ZERO (USA).sfc", Name = "F-Zero" },
            ]);

        Assert.Equal(4, RommSaving.Target(game, null, snapshot, _library.Config).RomId);
        Assert.Equal(3, RommSaving.Target(game with { RelPath = "Other.sfc" }, null, snapshot, _library.Config).RomId);
        Assert.Equal(7, RommSaving.Target(game, 7, snapshot, _library.Config).RomId);
        Assert.Equal(8, RommSaving.Target(game with { RommId = 8 }, 7, snapshot, _library.Config).RomId);
    }

    [Fact]
    public void RomMs_games_with_no_file_never_become_remote_games()
    {
        var snapshot = new RommSnapshot(
            [new RommPlatform { Id = 5, Slug = "win", FsSlug = "windows" }],
            [new RommRom { Id = 9, PlatformId = 5, FsName = "Half-Life.lnk", FullPath = "roms/windows/Half-Life.lnk", IsPhysical = true }]);

        Assert.Empty(RommGames.From(snapshot, RommPlatformMap.Map(snapshot.Platforms, _library.Config)));
    }

    [Fact]
    public async Task A_pc_game_s_saves_add_it_to_RomM_with_its_name_alone_only_when_asked_and_once()
    {
        _handler.On("POST", u => u.AbsolutePath == "/api/roms/physical", _ => FakeHttpHandler.Json(RommClientTests.Fixture("roms_physical.json")));
        var game = (await _library.GetGameAsync(HalfLife, Ct))!;

        Assert.Null((await _romm.EntryForSavesAsync(game, add: false, Ct)).RomId);
        Assert.Empty(Sent("POST", "/api/roms/physical"));

        Assert.Equal(9, (await _romm.EntryForSavesAsync(game, add: true, Ct)).RomId);
        Assert.Equal(9, (await _romm.EntryForSavesAsync(game, add: false, Ct)).RomId);

        var added = JsonNode.Parse(Assert.Single(Sent("POST", "/api/roms/physical")).Body!)!.AsObject();
        Assert.Equal(["name", "platform_id"], added.Select(p => p.Key).Order(StringComparer.Ordinal));
        Assert.Equal((5, "Half-Life"), ((int)added["platform_id"]!, (string?)added["name"]));
        Assert.Empty(Sent("PUT", "/api/roms/9"));
        Assert.Equal(9, (await _romm.DescribeSaveAsync(HalfLife, Ct))!.RomId);
    }

    [Fact]
    public async Task A_program_whose_system_has_no_platform_on_RomM_says_why_and_isn_t_added()
    {
        var file = OperatingSystem.IsWindows() ? "Notepad.lnk" : "Notepad.sh";
        _dir.File($"ROMs/desktop/{file}", "shortcut");
        await _library.RescanAsync("desktop", null, Ct);
        var notepad = (await _library.GetGameAsync(new GameKey("desktop", file.ToLowerInvariant()), Ct))!;

        var target = await _romm.EntryForSavesAsync(notepad, add: true, Ct);

        Assert.Equal((null, null), (target.RomId, target.Platform));
        Assert.StartsWith("Your RomM server has no platform for Desktop Apps", target.Problem, StringComparison.Ordinal);
        Assert.Empty(Sent("POST", "/api/roms/physical"));
    }

    [Fact]
    public async Task A_pc_game_another_computer_added_is_found_in_the_catalogue_without_adding_it_again()
    {
        _roms.Add(new RommRom { Id = 9, PlatformId = 5, FsName = "Half-Life", FullPath = "roms/Windows/.physical/Half-Life", IsPhysical = true, Name = "Half-Life", UpdatedAt = "2026-12-14T12:31:31+00:00" });
        await _romm.SyncAsync(null, Ct);
        var requests = _handler.Requests.Count;

        Assert.Equal(9, (await _romm.EntryForSavesAsync((await _library.GetGameAsync(HalfLife, Ct))!, add: false, Ct)).RomId);
        Assert.Equal(requests, _handler.Requests.Count);
        Assert.Equal(9, (await _romm.DescribeSaveAsync(HalfLife, Ct))!.RomId);
    }
}

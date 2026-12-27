using System.Net;
using System.Text.Json;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.RetroAchievements;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.RetroAchievements;

/// <summary>A5 "RetroAchievements": which game a ROM is, a profile's progress in it, and what's kept for offline.</summary>
public sealed class RaServiceTests : IAsyncLifetime
{
    private const string Key = "RaKey0123456789abcdefABCDEF01234";
    private const string NesHash = "6a2305a2b6675a97ff792709be1ca857";
    private const string Ulid = "00003EMFWR7XB8SDPEHB3K56ZQ";

    private static readonly Uri RommServer = new("http://romm.test:8080/");
    private static readonly byte[] Badge = [0x89, (byte)'P', (byte)'N', (byte)'G'];

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _http = new();
    private readonly ListLog _log = new();
    private readonly SteppingClock _clock = new(new DateTimeOffset(2026, 12, 27, 20, 0, 0, TimeSpan.Zero));
    private readonly Profile _ana = new("ana", "Ana") { RetroAchievements = new RaAccount("AnaPlays", Ulid) };

    private string? _key = Key;
    private LibraryService _library = null!;
    private RaService _service = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private static string Fixture(string name) => File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "RetroAchievements", "Fixtures", name));

    public async ValueTask InitializeAsync()
    {
        _http
            .On("GET", u => u.AbsolutePath == "/API/API_GetGameList.php", r => FakeHttpHandler.Json(r.Query("i") switch
            {
                "7" => $$"""
                    [{"Title":"Moon Garden","ID":101,"ConsoleID":7,"NumAchievements":4,"Hashes":["{{NesHash.ToUpperInvariant()}}"]},
                     {"Title":"Star Field 2","ID":102,"ConsoleID":7,"NumAchievements":10,"Hashes":["00000000000000000000000000000002"]}]
                    """,
                "12" => """
                    [{"Title":"Sky Lane | Air Road","ID":201,"NumAchievements":3,"Hashes":["00000000000000000000000000000003"]},
                     {"Title":"Sky Lane 2","ID":202,"NumAchievements":3,"Hashes":[]},
                     {"Title":"Sky Lane [Subset - Bonus]","ID":203,"NumAchievements":3,"Hashes":[]},
                     {"Title":"~Hack~ Sky Lane","ID":204,"NumAchievements":3,"Hashes":[]},
                     {"Title":"Twin","ID":205,"NumAchievements":3,"Hashes":[]},{"Title":"Twin","ID":206,"NumAchievements":3,"Hashes":[]}]
                    """,
                _ => "[]",
            }))
            .On("GET", u => u.AbsolutePath == "/API/API_GetGameInfoAndUserProgress.php", r => FakeHttpHandler.Json(r.Query("g") == "404" ? "[]" : Fixture("progress.json")))
            .On("GET", u => u.AbsolutePath == "/API/API_GetUserProfile.php", r => r.Query("u") == "AnaPlays"
                ? FakeHttpHandler.Json($$"""{"User":"AnaPlays","ULID":"{{Ulid}}","ID":16446}""")
                : FakeHttpHandler.Json("[]", HttpStatusCode.NotFound))
            .On("GET", u => u.AbsolutePath == "/API/API_GetConsoleIDs.php", _ => FakeHttpHandler.Json("""[{"ID":1,"Name":"Mega Drive"},{"ID":7,"Name":"NES"}]"""))
            .On("GET", u => u.Host == "media.retroachievements.org", _ => FakeHttpHandler.Bytes(Badge));

        Write("nes/Some Name.nes", MadeUpRoms.WithHeader([.. "NES\x1a"u8], 16, 32768));
        Write("nes/Star Field 2.nes", MadeUpRoms.Generic(1000));
        foreach (var name in (string[])["Sky Lane (Europe)", "Twin (USA)", "Sky Lane 3 (USA)", "Air Road (Japan)"])
        {
            Write($"psx/{name}.chd", [1, 2, 3]);
        }

        Write("ps4/Thing.ps4", [1]);
        _library = await LibraryService.OpenAsync(new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{RommServer}'\n"),
        }).Config, _dir.Combine("data"), null, Ct);
        await _library.RescanAsync(null, null, Ct);
        _service = Service();
    }

    public ValueTask DisposeAsync()
    {
        _service.Dispose();
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private RaService Service() =>
        new(_library, _dir.Combine("cache"), () => _key, new HttpClient(_http, disposeHandler: false), _clock, (wait, _) =>
        {
            _clock.Advance(wait);
            return Task.CompletedTask;
        }, _log);

    /// <summary>The next start of the launcher: nothing in memory.</summary>
    private void Restart()
    {
        _service.Dispose();
        _service = Service();
    }

    private void Write(string relPath, byte[] bytes)
    {
        var path = _dir.Combine(["ROMs", .. relPath.Split('/')]);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
    }

    private async Task<GameDetails> GameAsync(string system, string file) =>
        Assert.IsType<GameDetails>(await _library.GetGameAsync(new GameKey(system, file.ToLowerInvariant()), Ct));

    private async Task<List<RaView>> LoadAsync(GameDetails game, Profile? profile = null)
    {
        var views = new List<RaView>();
        await _service.LoadAsync(game, profile ?? _ana, views.Add, Ct);
        return views;
    }

    private async Task<RaView> OnlyAsync(string system, string file) => Assert.Single(await LoadAsync(await GameAsync(system, file)));

    [Fact]
    public async Task A_ROM_s_hash_finds_its_game_and_the_profile_s_progress()
    {
        var view = await OnlyAsync("nes", "Some Name.nes");

        Assert.Equal((RaStatus.Ready, new RaMatch(101, RaMatchMethod.Hash)), (view.Status, view.Match));
        var progress = view.Progress!;
        Assert.Equal((2, 1, 50, 15, 2000), (progress.Earned, progress.EarnedHardcore, progress.Points, progress.EarnedPoints, progress.Players));
        Assert.Equal(new DateTimeOffset(2026, 3, 12, 17, 47, 29, TimeSpan.Zero), progress.Achievements[0].EarnedHardcore);
        Assert.Equal((400, null, (DateTimeOffset?)null), (progress.Achievements[1].Players, progress.Achievements[1].Type, progress.Achievements[1].EarnedHardcore));
        Assert.Null(progress.Achievements[2].Earned);

        // The account's permanent id is asked for, not its name.
        var asked = Assert.Single(_http.Requests, r => r.Uri.AbsolutePath.EndsWith("UserProgress.php", StringComparison.Ordinal));
        Assert.Equal((Ulid, "101", Key), (asked.Query("u"), asked.Query("g"), asked.Query("y")));
    }

    [Fact]
    public async Task Each_profile_sees_its_own_progress()
    {
        var game = await GameAsync("nes", "Some Name.nes");
        await LoadAsync(game);

        var views = await LoadAsync(game, new Profile("ben", "Ben") { RetroAchievements = new RaAccount("con", null) });

        // Ben's first view isn't Ana's, kept a moment ago.
        Assert.False(Assert.Single(views).Updating);
        Assert.Equal("con", _http.Requests.Last().Query("u"));
        Assert.Equal(2, Directory.GetDirectories(_dir.Combine("cache", "retroachievements", "progress")).Length);
    }

    [Fact]
    public async Task A_version_that_isn_t_on_the_list_isn_t_matched_by_its_title()
    {
        var view = await OnlyAsync("nes", "Star Field 2.nes");

        Assert.Equal(RaStatus.UnknownVersion, view.Status);
        Assert.Equal(0, _http.Count("UserProgress"));
    }

    [Theory]
    [InlineData("Sky Lane (Europe).chd", 201)]
    [InlineData("Air Road (Japan).chd", 201)]
    [InlineData("Sky Lane 3 (USA).chd", null)]
    [InlineData("Twin (USA).chd", null)]
    public async Task A_disc_is_matched_by_its_exact_title_alone(string file, int? expected)
    {
        var view = await OnlyAsync("psx", file);

        Assert.Equal(expected is { } id ? new RaMatch(id, RaMatchMethod.Title) : null, view.Match);
        Assert.Equal(expected is null ? RaStatus.NotFound : RaStatus.Ready, view.Status);
    }

    [Fact]
    public async Task The_user_s_choice_wins_until_it_s_forgotten()
    {
        var game = await GameAsync("nes", "Some Name.nes");
        await _service.ChooseAsync(game.Key, 102, Ct);
        Assert.Equal(new RaMatch(102, RaMatchMethod.Manual), Assert.Single(await LoadAsync(game)).Match);

        await _service.ChooseAsync(game.Key, null, Ct);
        Assert.Equal(new RaMatch(101, RaMatchMethod.Hash), (await LoadAsync(game))[^1].Match);
    }

    [Fact]
    public async Task A_ROM_is_read_once_until_its_file_changes()
    {
        await OnlyAsync("nes", "Some Name.nes");
        var game = await GameAsync("nes", "Some Name.nes");
        File.Delete(game.RomPath);
        Restart();

        // Its drive is off: what it was is still known.
        Assert.Equal(RaMatchMethod.Hash, (await LoadAsync(game))[^1].Match!.Method);

        Write("nes/Some Name.nes", MadeUpRoms.Generic(2000));
        Assert.Equal(RaStatus.UnknownVersion, (await LoadAsync(game))[^1].Status);
    }

    [Fact]
    public async Task Progress_shows_at_once_from_the_cache_then_the_answer()
    {
        var game = await GameAsync("nes", "Some Name.nes");
        await LoadAsync(game);

        // Straight back: nothing is asked again.
        Assert.False(Assert.Single(await LoadAsync(game)).Updating);
        Assert.Equal(1, _http.Count("UserProgress"));

        _clock.Advance(TimeSpan.FromMinutes(5));
        Restart();
        var views = await LoadAsync(game);
        Assert.Equal([true, false], views.Select(v => v.Updating));
        Assert.Equal(2, _http.Count("UserProgress"));
        Assert.Equal(1, _http.Count("GetGameList"));
    }

    [Fact]
    public async Task Offline_the_last_progress_stays_with_why()
    {
        var game = await GameAsync("nes", "Some Name.nes");
        await LoadAsync(game);
        _clock.Advance(TimeSpan.FromDays(30));
        _http.Offline = true;
        Restart();

        var last = (await LoadAsync(game))[^1];

        Assert.Equal(RaStatus.Ready, last.Status);
        Assert.Equal(2, last.Progress!.Earned);
        Assert.Contains("can't be reached", last.Problem, StringComparison.Ordinal);

        var never = Assert.Single(await LoadAsync(await GameAsync("psx", "Sky Lane (Europe).chd")));
        Assert.Equal((RaStatus.Failed, (RaProgress?)null), (never.Status, never.Progress));
    }

    [Fact]
    public async Task A_list_a_week_old_is_fetched_again()
    {
        await OnlyAsync("nes", "Some Name.nes");
        _clock.Advance(TimeSpan.FromDays(8));

        await LoadAsync(await GameAsync("nes", "Some Name.nes"));

        Assert.Equal(2, _http.Count("GetGameList"));
    }

    [Fact]
    public async Task What_s_missing_is_said_without_asking_anything()
    {
        var game = await GameAsync("nes", "Some Name.nes");
        Assert.Equal(RaStatus.NotSupported, (await OnlyAsync("ps4", "Thing.ps4")).Status);
        Assert.Equal(RaStatus.NoAccount, Assert.Single(await LoadAsync(game, new Profile("ben", "Ben"))).Status);
        _key = null;
        Assert.Equal(RaStatus.NoKey, Assert.Single(await LoadAsync(game)).Status);
        await Assert.ThrowsAsync<InvalidOperationException>(() => _service.FindUserAsync("AnaPlays", Ct));
        Assert.Empty(_http.Requests);
    }

    [Fact]
    public async Task A_refused_key_is_said_and_a_new_one_used_at_once_and_neither_is_ever_logged()
    {
        _http.On("GET", u => u.Host == "retroachievements.org" && u.Query.Contains(Key, StringComparison.Ordinal),
            _ => FakeHttpHandler.Json("""{"message":"Unauthenticated."}""", HttpStatusCode.Unauthorized));
        var game = await GameAsync("nes", "Some Name.nes");

        var refused = Assert.Single(await LoadAsync(game));
        Assert.Equal(RaStatus.Failed, refused.Status);
        Assert.Contains("refused the web API key", refused.Problem, StringComparison.Ordinal);
        Assert.False((await _service.TestConnectionAsync(Ct)).Succeeded);

        _key = "Another-key-0123456789";
        Assert.Equal(RaStatus.Ready, Assert.Single(await LoadAsync(game)).Status);
        Assert.True((await _service.TestConnectionAsync(Ct)).Succeeded);
        Assert.NotEmpty(_log.Lines);
        Assert.DoesNotContain(_log.Lines, l => l.Contains(Key, StringComparison.Ordinal) || l.Contains(_key, StringComparison.Ordinal));
        Assert.DoesNotContain(Key, refused.Problem, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_player_is_found_by_name()
    {
        Assert.Equal(new RaUser("AnaPlays", Ulid), await _service.FindUserAsync(" AnaPlays ", Ct));
        Assert.Null(await _service.FindUserAsync("nobody & co", Ct));
        Assert.Equal("nobody & co", _http.Requests.Last().Query("u"));
    }

    [Fact]
    public async Task Signing_in_gives_the_account_s_token_and_keeps_the_password_out_of_every_address_and_log()
    {
        const string Password = "p&ss word=1";
        _http.On("POST", u => u.AbsoluteUri == "https://retroachievements.org/dorequest.php", r => r.Body!.Contains("u=anaplays", StringComparison.Ordinal)
            ? FakeHttpHandler.Json("""{"Success":true,"User":"AnaPlays","Token":"tok123ABC","Score":5}""")
            : FakeHttpHandler.Json("""{"Success":false,"Status":401,"Code":"invalid_credentials","Error":"Invalid user/password combination. Please try again."}""", HttpStatusCode.Unauthorized));

        var signedIn = await _service.SignInAsync(" anaplays ", Password, Ct);

        Assert.Equal((new RaUser("AnaPlays", Ulid), "tok123ABC"), (signedIn.User, signedIn.Token));
        Assert.Equal("r=login2&u=anaplays&p=p%26ss+word%3D1", _http.Requests.First().Body);
        Assert.DoesNotContain(_http.Requests, r => r.Uri.Query.Contains("p=", StringComparison.Ordinal));
        Assert.DoesNotContain("tok123ABC", signedIn.ToString(), StringComparison.Ordinal);

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _service.SignInAsync("ben", Password, Ct));
        Assert.Equal("The username or password is wrong.", refused.Message);

        // Without the launcher's key it signs in all the same, with no permanent id.
        _key = null;
        Assert.Equal(new RaUser("AnaPlays", null), (await _service.SignInAsync("anaplays", Password, Ct)).User);
        Assert.DoesNotContain(_log.Lines, l => l.Contains("ss word", StringComparison.Ordinal) || l.Contains("tok123ABC", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("""{"Success":false,"Status":403,"Code":"access_denied","Error":"Access denied. Please verify your email address."}""", HttpStatusCode.Forbidden, "verify your email")]
    [InlineData("""{"Success":true,"User":"AnaPlays","Token":"a\"b"}""", HttpStatusCode.OK, "couldn't be read")]
    [InlineData("<html>down</html>", HttpStatusCode.OK, "couldn't be read")]
    public async Task A_sign_in_that_can_t_be_used_says_why(string answer, HttpStatusCode status, string expected)
    {
        _http.On("POST", u => u.AbsolutePath == "/dorequest.php", _ => FakeHttpHandler.Json(answer, status));

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _service.SignInAsync("anaplays", "x", Ct));

        Assert.Contains(expected, refused.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_player_or_game_RetroAchievements_doesn_t_know_is_said()
    {
        var game = await GameAsync("nes", "Some Name.nes");
        await _service.ChooseAsync(game.Key, 404, Ct);

        var view = Assert.Single(await LoadAsync(game));

        Assert.Equal(RaStatus.Failed, view.Status);
        Assert.Contains("AnaPlays", view.Problem, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_badge_is_fetched_once_grey_until_earned()
    {
        var achievements = (await OnlyAsync("nes", "Some Name.nes")).Progress!.Achievements;

        Assert.Equal(Badge, await _service.GetBadgeAsync(achievements[0], Ct));
        Assert.Equal(Badge, await _service.GetBadgeAsync(achievements[0], Ct));
        await _service.GetBadgeAsync(achievements[2], Ct);

        // A name that would leave the folder is never asked for.
        Assert.Null(await _service.GetBadgeAsync(achievements[3], Ct));
        Assert.Equal(["/Badge/250336.png", "/Badge/250338_lock.png"], _http.Requests.Where(r => r.Uri.Host.StartsWith("media", StringComparison.Ordinal)).Select(r => r.Uri.AbsolutePath));
        Assert.DoesNotContain(_http.Requests, r => r.Uri.Host.StartsWith("media", StringComparison.Ordinal) && r.Uri.Query.Length > 0);
    }

    [Fact]
    public async Task Choosing_by_hand_searches_the_console_s_games()
    {
        var found = await _service.SearchAsync("psx", "air road", 2, Ct);

        Assert.Equal(201, found[0].Id);
        Assert.Equal(2, found.Count);
        Assert.Empty(await _service.SearchAsync("ps4", "air road", 2, Ct));
    }

    [Fact]
    public async Task A_RomM_game_s_match_is_RomM_s_own()
    {
        List<RommRom> roms = [new() { Id = 20, PlatformId = 7, FsName = "Deep Well.nes", FullPath = "roms/nes/Deep Well.nes", HasSimpleSingleFile = true, FsSizeBytes = 5, Name = "Deep Well", RaId = 101 }];
        using var handler = new FakeHttpHandler();
        handler
            .On("GET", u => u.AbsolutePath == "/api/platforms", _ => FakeHttpHandler.Json("""[{"id": 7, "slug": "nes", "fs_slug": "nes", "name": "NES", "rom_count": 1}]"""))
            .On("GET", u => u.AbsolutePath == "/api/roms", r => FakeHttpHandler.Json(r.Query("with_rom_id_index") == "true"
                ? JsonSerializer.Serialize(new RommRomPage { RomIdIndex = [20] }, RommJsonContext.Default.RommRomPage)
                : JsonSerializer.Serialize(new RommRomPage { Items = [.. roms] }, RommJsonContext.Default.RommRomPage)));
        using (var romm = new RommService(_library, () => "rmm_test", (_, _) => new HttpClient(handler, disposeHandler: false)))
        {
            await romm.SyncAsync(null, Ct);
        }

        Assert.Equal(new RaMatch(101, RaMatchMethod.Romm), (await OnlyAsync("nes", "Deep Well.nes")).Match);
    }

    [Fact]
    public void A_profile_s_account_is_read_from_settings_and_the_key_from_secrets()
    {
        var loaded = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[profiles.ana]\nretroachievements = \" AnaPlays \"\nretroachievements_id = \"{Ulid}\"\n[profiles.ben]\nretroachievements = \"\"\n[profiles.cat]\nretroachievements = 5\n"),
        });

        Assert.Equal([new RaAccount("AnaPlays", Ulid), null, null], loaded.Config.Settings.Profiles.List.Select(p => p.RetroAchievements));
        Assert.Contains("retroachievements", Assert.Single(loaded.Diagnostics, d => d.Message.Contains("expected a string", StringComparison.Ordinal)).ToString(), StringComparison.Ordinal);

        var accounts = ProviderAccounts.Parse($"[retroachievements]\napi_key = \"{Key}\"\n", "secrets.toml", _ => null);
        Assert.Empty(accounts.Diagnostics);
        Assert.Equal(Key, accounts.Accounts.RetroAchievementsKey);

        // Signed in: the token is in secrets.toml, and the profile only says so.
        var secrets = ProviderAccounts.Parse("[profiles.ana]\nretroachievements_token = \"tok123ABC\"\n[profiles.ben]\nretroachievements_token = 5\n", "secrets.toml", _ => null);
        Assert.Equal(("tok123ABC", true, false), (secrets.Accounts.ProfileRetroAchievementsToken("ana"), secrets.Accounts.HasRetroAchievementsToken("ana"), secrets.Accounts.HasRetroAchievementsToken("ben")));
        Assert.Contains("isn't signed in", Assert.Single(secrets.Diagnostics).Message, StringComparison.Ordinal);
    }
}

using System.Net;
using System.Text.Json;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>The app's RomM server (A5 RomM): its games shown while it's online, synced, re-mapped and forgotten.</summary>
public sealed class RommServiceTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private static readonly RommRom FZero = new()
    {
        Id = 1, PlatformId = 1, FsName = "F-Zero (USA).sfc", FullPath = "roms/Nintendo SNES/F-Zero (USA).sfc", HasSimpleSingleFile = true,
        FsSizeBytes = 512, UpdatedAt = "2026-12-01T10:00:00+00:00", Name = "F-Zero",
    };

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private LibraryService _library = null!;
    private RommService _romm = null!;
    private bool _down;

    public RommServiceTests()
    {
        _handler
            .On("GET", u => u.AbsolutePath == "/api/heartbeat", _ => _down
                ? FakeHttpHandler.Text("Bad gateway", HttpStatusCode.BadGateway)
                : FakeHttpHandler.Json(RommClientTests.Fixture("heartbeat.json")))
            .On("GET", u => u.AbsolutePath == "/api/platforms", _ => FakeHttpHandler.Json("""[{"id": 1, "slug": "snes", "fs_slug": "Nintendo SNES", "name": "SNES", "rom_count": 1}]"""))
            .On("GET", u => u.AbsolutePath == "/api/roms", r => FakeHttpHandler.Json(r.Query("with_rom_id_index") == "true"
                ? JsonSerializer.Serialize(new RommRomPage { RomIdIndex = [1] }, RommJsonContext.Default.RommRomPage)
                : JsonSerializer.Serialize(new RommRomPage { Items = [FZero] }, RommJsonContext.Default.RommRomPage)));
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _library = await LibraryService.OpenAsync(LoadConfig(string.Empty), _dir.Combine("data"), null, Ct);
        _romm = new RommService(_library, () => "rmm_test", (_, _) => new HttpClient(_handler, disposeHandler: false));
    }

    public ValueTask DisposeAsync()
    {
        _romm.Dispose();
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private AppConfig LoadConfig(string romm) =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\n{romm}"),
        }).Config;

    private async Task<string[]> Titles() => (await _library.GetGamesAsync("snes", Ct)).Games.Select(g => g.Title).ToArray();

    [Fact]
    public async Task The_servers_games_show_while_a_check_finds_it_online_and_hide_when_one_doesnt()
    {
        await _romm.SyncAsync(null, Ct);
        Assert.Empty(await Titles());

        var online = await _romm.CheckAsync(Ct);
        Assert.Equal((RommState.Online, true), (online.Status.State, online.ShownChanged));
        Assert.Equal(["F-Zero"], await Titles());

        _down = true;
        var offline = await _romm.CheckAsync(Ct);
        Assert.Equal((RommState.Offline, true), (offline.Status.State, offline.ShownChanged));
        Assert.Empty(await Titles());
    }

    [Fact]
    public async Task With_show_remote_off_the_servers_games_stay_hidden_while_it_is_online()
    {
        _library.Config = LoadConfig("show_remote = false\n");

        var check = await _romm.CheckAsync(Ct);

        Assert.Equal((RommState.Online, false, false), (check.Status.State, check.ShownChanged, _library.ShowRemote));

        _library.Config = LoadConfig(string.Empty);
        Assert.True(_romm.UpdateShown());
        Assert.True(_library.ShowRemote);
    }

    [Fact]
    public async Task A_sync_fills_the_catalogue_and_the_library()
    {
        var outcome = await _romm.SyncAsync(null, Ct);

        Assert.Equal((1, 1), (outcome.Catalogue.Roms, outcome.Library.Library.Added));
        Assert.Equal("snes", Assert.Single(await _romm.ReadPlatformsAsync(Ct)).Slug);
        Assert.True((await _library.GetGameAsync(new GameKey("snes", "f-zero (usa).sfc"), Ct))!.Remote);
    }

    [Fact]
    public async Task A_sync_says_when_the_servers_part_is_done_and_times_each_stage()
    {
        var phases = new Phases();

        var outcome = await _romm.SyncAsync(phases, Ct);

        Assert.Equal(["romm", "romm", "library", "library"], phases.Seen);
        Assert.All([outcome.Times.Server, outcome.Times.Waited, outcome.Times.Library], t => Assert.True(t >= TimeSpan.Zero));
    }

    [Fact]
    public async Task A_sync_says_it_is_waiting_while_a_scan_has_the_library()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs", "snes"));
        using var release = new ManualResetEventSlim();
        var scanning = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var scan = _library.RescanAsync("snes", new BlockingProgress(scanning, release), Ct);
        await scanning.Task.WaitAsync(Ct);
        var phases = new Phases();

        var sync = _romm.SyncAsync(phases, Ct);
        await phases.Waiting.Task.WaitAsync(Ct);
        release.Set();
        await scan;
        var outcome = await sync;

        Assert.Equal(["romm", "romm", "library", "waiting", "library"], phases.Seen);
        Assert.True(outcome.Times.Waited > TimeSpan.Zero);
        Assert.Equal(1, outcome.Library.Library.Added);
    }

    [Fact]
    public async Task A_platform_given_no_system_takes_its_games_out_without_the_network()
    {
        await _romm.SyncAsync(null, Ct);
        _down = true;
        _handler.Requests.Clear();

        _library.Config = LoadConfig("[romm.platforms]\nsnes = ''\n");
        var result = await _romm.ApplyCatalogueAsync(Ct);

        Assert.Equal(1, result!.Library.Removed);
        Assert.Equal("snes", Assert.Single(result.Unmapped).Platform.Slug);
        Assert.Empty(_handler.Requests);
    }

    [Fact]
    public async Task A_downloaded_game_is_a_local_one_at_once_and_keeps_its_favourite()
    {
        var key = new GameKey("snes", "f-zero (usa).sfc");
        _handler.On("GET", u => u.AbsolutePath == "/api/roms/1/content/F-Zero%20%28USA%29.sfc", _ => FakeHttpHandler.Bytes(new byte[512], "application/octet-stream"));
        await _romm.SyncAsync(null, Ct);
        await _library.SetFavouriteAsync(key, true, Ct);

        var plan = await _romm.PlanDownloadAsync(key, Ct);
        var game = await _romm.DownloadAsync(plan!, null, Ct);

        Assert.Equal((null, 512L), (plan!.Refusal, plan.TotalBytes));
        Assert.Equal((false, true, 512L), (game.Remote, game.IsFavourite, game.SizeBytes));
        Assert.False((await _library.GetGamesAsync("snes", Ct)).Games.Single(g => g.GameId == game.GameId).Remote);
        Assert.True(File.Exists(_dir.Combine("ROMs", "snes", "F-Zero (USA).sfc")));
        Assert.Null(await _romm.PlanDownloadAsync(key, Ct));
    }

    [Fact]
    public async Task Forgetting_the_server_removes_its_games_and_its_catalogue()
    {
        await _romm.SyncAsync(null, Ct);
        await _romm.CheckAsync(Ct);

        var result = await _romm.ForgetAsync(Ct);

        Assert.Equal(1, result.Library.Removed);
        Assert.False(_library.ShowRemote);
        Assert.False(File.Exists(RommCatalogue.PathIn(_dir.Combine("data"))));
        Assert.Null(await _library.GetGameAsync(new GameKey("snes", "f-zero (usa).sfc"), Ct));
        Assert.Null(await _romm.ApplyCatalogueAsync(Ct));
    }

    [Fact]
    public async Task Pairing_sends_the_code_without_a_token_and_gets_the_servers()
    {
        _handler.On("POST", u => u.AbsolutePath == "/api/client-tokens/exchange", _ => FakeHttpHandler.Json(RommClientTests.Fixture("pairing.json")));

        var pairing = await _romm.PairAsync("3F8N5FKA", Ct);

        Assert.StartsWith("rmm_", pairing.RawToken, StringComparison.Ordinal);
        Assert.Null(Assert.Single(_handler.Requests, r => r.Method == "POST").Authorization);
    }

    [Fact]
    public async Task A_sync_needs_a_token()
    {
        using var romm = new RommService(_library, () => null, (_, _) => new HttpClient(_handler, disposeHandler: false));

        await Assert.ThrowsAsync<InvalidOperationException>(() => romm.SyncAsync(null, Ct));
    }

    /// <summary>The phases a sync reports, in order, on the thread that reports them.</summary>
    private sealed class Phases : IProgress<JobProgress>
    {
        private readonly List<string> _seen = [];

        public TaskCompletionSource Waiting { get; } = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public string[] Seen
        {
            get
            {
                lock (_seen)
                {
                    return [.. _seen];
                }
            }
        }

        public void Report(JobProgress value)
        {
            lock (_seen)
            {
                _seen.Add(value.Phase);
            }

            if (value.Phase == "waiting")
            {
                Waiting.TrySetResult();
            }
        }
    }

    /// <summary>Holds a scan at its first report, which it makes with the library's job lock held, until released.</summary>
    private sealed class BlockingProgress(TaskCompletionSource reached, ManualResetEventSlim release) : IProgress<JobProgress>
    {
        public void Report(JobProgress value)
        {
            reached.TrySetResult();
            release.Wait(TestContext.Current.CancellationToken);
        }
    }
}

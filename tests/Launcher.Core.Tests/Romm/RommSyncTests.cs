using System.Text.Json;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>The catalogue's sync with the server (A5 RomM): everything the first time, then only what changed.</summary>
public sealed class RommSyncTests : IDisposable
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly Dictionary<int, RommRom> _server = [];

    public RommSyncTests()
    {
        _handler
            .On("GET", u => u.AbsolutePath == "/api/platforms", _ => FakeHttpHandler.Json("""[{"id": 1, "slug": "snes", "fs_slug": "Nintendo SNES", "name": "SNES", "rom_count": 2}]"""))
            .On("GET", u => u.AbsolutePath == "/api/roms", r => FakeHttpHandler.Json(Answer(r)));
    }

    public void Dispose()
    {
        Microsoft.Data.Sqlite.SqliteConnection.ClearAllPools();
        _dir.Dispose();
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private RommCatalogue Open() => RommCatalogue.Open(RommCatalogue.PathIn(_dir.Path), Server);

    private Task<RommSyncResult> SyncAsync(RommCatalogue catalogue, IProgress<JobProgress>? progress = null)
    {
        var http = new ScraperHttp(new HttpClient(_handler), TimeProvider.System, (_, _) => Task.CompletedTask, RetryPolicy.Default, new ListLog());
        var gate = new ProviderGate(RommClient.Provider, 2, null, null, TimeProvider.System, (_, _) => Task.CompletedTask);
        return RommSync.RunAsync(new RommClient(Server, "rmm_test", http, gate), catalogue, progress, Ct);
    }

    private void Put(int id, string name, string updatedAt, bool multi = false) =>
        _server[id] = new RommRom
        {
            Id = id,
            PlatformId = 1,
            FsName = name,
            FullPath = "roms/Nintendo SNES/" + name,
            UpdatedAt = updatedAt,
            HasMultipleFiles = multi,
            HasSimpleSingleFile = !multi,
        };

    /// <summary>What the fake server answers a /api/roms query: the ids, a page (since a time), or ROMs by id (with files for a folder).</summary>
    private string Answer(RecordedRequest request)
    {
        var query = System.Web.HttpUtility.ParseQueryString(request.Uri.Query);
        IEnumerable<RommRom> items;
        if (query.GetValues("rom_ids") is { } ids)
        {
            items = ids.Select(int.Parse).Where(_server.ContainsKey).Select(id => query["with_files"] == "true" && _server[id].HasMultipleFiles
                ? _server[id] with { Files = [new RommFile { Id = id * 10, FileName = "Game.m3u", FullPath = _server[id].FullPath + "/Game.m3u", IsTopLevel = true }] }
                : _server[id]);
        }
        else if (query["with_rom_id_index"] == "true")
        {
            return JsonSerializer.Serialize(new RommRomPage { Items = [], RomIdIndex = [.. _server.Keys] }, RommJsonContext.Default.RommRomPage);
        }
        else
        {
            var since = query["updated_after"];
            items = _server.Values.Where(r => since is null || string.CompareOrdinal(r.UpdatedAt, since.Replace("Z", "+00:00", StringComparison.Ordinal)) > 0)
                .Skip(int.Parse(query["offset"] ?? "0", System.Globalization.CultureInfo.InvariantCulture));
        }

        return JsonSerializer.Serialize(new RommRomPage { Items = [.. items] }, RommJsonContext.Default.RommRomPage);
    }

    [Fact]
    public async Task The_first_sync_takes_every_ROM_and_a_folders_files()
    {
        Put(1, "Super Mario World (USA).sfc", "2026-12-01T10:00:00+00:00");
        Put(2, "Chrono Trigger (USA)", "2026-12-01T10:00:00+00:00", multi: true);
        using var catalogue = Open();

        var result = await SyncAsync(catalogue);

        Assert.Equal((1, 2, 2, 0), (result.Platforms, result.Roms, result.Fetched, result.Removed));
        var snapshot = catalogue.Read();
        Assert.Equal(["Super Mario World (USA).sfc", "Chrono Trigger (USA)"], snapshot.Roms.OrderBy(r => r.Id).Select(r => r.FsName));
        Assert.Equal("Game.m3u", Assert.Single(snapshot.Roms.Single(r => r.Id == 2).Files!).FileName);
        Assert.Equal("Nintendo SNES", Assert.Single(snapshot.Platforms).FsSlug);
    }

    [Fact]
    public async Task Folders_files_are_fetched_10_at_a_time_and_counted_as_they_come()
    {
        for (var id = 1; id <= 25; id++)
        {
            Put(id, $"Game {id} (USA)", "2026-12-01T10:00:00+00:00", multi: true);
        }

        using var catalogue = Open();
        var reports = new Reports();

        await SyncAsync(catalogue, reports);

        Assert.Equal([(0, 25), (10, 25), (20, 25)], reports.Seen.Where(r => r.Phase == "files").Select(r => (r.Done, r.Total)));
        Assert.All(catalogue.Read().Roms, r => Assert.Equal("Game.m3u", Assert.Single(r.Files!).FileName));
    }

    [Fact]
    public async Task A_later_sync_asks_only_for_what_changed_and_drops_what_went()
    {
        Put(1, "Super Mario World (USA).sfc", "2026-12-01T10:00:00+00:00");
        Put(2, "F-Zero (USA).sfc", "2026-12-01T10:00:00+00:00");
        using var catalogue = Open();
        await SyncAsync(catalogue);
        _handler.Requests.Clear();

        _server.Remove(2);
        Put(3, "Pilotwings (USA).sfc", "2026-12-02T09:00:00+00:00");
        var result = await SyncAsync(catalogue);

        Assert.Equal((2, 1), (result.Fetched, result.Removed));
        Assert.Contains(_handler.Requests, r => r.Query("updated_after") == "2026-12-01T09:59:59Z");
        Assert.Equal([1, 3], catalogue.Read().Roms.Select(r => r.Id).Order());
    }

    [Fact]
    public async Task A_ROM_the_catalogue_lacks_but_didnt_change_since_is_fetched_by_id()
    {
        Put(1, "Super Mario World (USA).sfc", "2026-12-05T10:00:00+00:00");
        using var catalogue = Open();
        await SyncAsync(catalogue);

        Put(2, "Older (USA).sfc", "2026-01-01T00:00:00+00:00");
        await SyncAsync(catalogue);

        Assert.Equal([1, 2], catalogue.Read().Roms.Select(r => r.Id).Order());
        Assert.Contains(_handler.Requests, r => r.Query("rom_ids") == "2");
    }

    [Fact]
    public async Task A_catalogue_written_with_fewer_fields_keeps_its_ROMs_and_fetches_them_all_again()
    {
        Put(1, "Super Mario World (USA).sfc", "2026-12-01T10:00:00+00:00");
        using var catalogue = Open();
        await SyncAsync(catalogue);
        using (var connection = new Microsoft.Data.Sqlite.SqliteConnection("Data Source=" + RommCatalogue.PathIn(_dir.Path)))
        {
            connection.Open();
            using var command = connection.CreateCommand();
            command.CommandText = "DELETE FROM meta WHERE key = 'fields'";
            command.ExecuteNonQuery();
        }

        var kept = catalogue.Read().Roms.Select(r => r.Id).ToList();
        _handler.Requests.Clear();
        await SyncAsync(catalogue);
        var whole = Pages();
        _handler.Requests.Clear();
        await SyncAsync(catalogue);
        var later = Pages();

        Assert.Equal([1], kept);
        Assert.All(whole, r => Assert.Null(r.Query("updated_after")));
        Assert.All(later, r => Assert.NotNull(r.Query("updated_after")));
    }

    private List<RecordedRequest> Pages() =>
        [.. _handler.Requests.Where(r => r.Uri.AbsolutePath == "/api/roms" && r.Query("with_rom_id_index") is null && r.Query("rom_ids") is null)];

    [Fact]
    public async Task Another_servers_catalogue_starts_empty()
    {
        Put(1, "Super Mario World (USA).sfc", "2026-12-01T10:00:00+00:00");
        using (var catalogue = Open())
        {
            await SyncAsync(catalogue);
        }

        Microsoft.Data.Sqlite.SqliteConnection.ClearAllPools();
        using var other = RommCatalogue.Open(RommCatalogue.PathIn(_dir.Path), new Uri("http://another:8080/"));

        Assert.Empty(other.Read().Roms);
    }

    /// <summary>Every report, as made (Progress&lt;T&gt; would post them to the thread pool).</summary>
    private sealed class Reports : IProgress<JobProgress>
    {
        public List<JobProgress> Seen { get; } = [];

        public void Report(JobProgress value) => Seen.Add(value);
    }
}

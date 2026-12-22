using System.Net;
using System.Text.Json;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// A ROM's title id on RomM (A5 RomM, "Title ids"): read from the catalogue, and told to RomM only when it has none, or
/// has the CISO it reads from a <c>.ciso</c> (R7), with a GameCube or Wii game's save target.
/// </summary>
public sealed class RommTitleIdTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly List<RommRom> _roms =
    [
        new() { Id = 20, PlatformId = 7, FsName = "Moon Garden.nsp", Name = "Moon Garden" },
        new() { Id = 21, PlatformId = 7, FsName = "Star Field.xci", Name = "Star Field", TitleId = "04001234ABCD0000" },
        new() { Id = 22, PlatformId = 7, FsName = "Sky Lane.nsp", Name = "Sky Lane" },
        new() { Id = 23, PlatformId = 7, FsName = "Deep Well.nsp", Name = "Deep Well" },
        new() { Id = 30, PlatformId = 7, FsName = "Tide Pool.ciso", Name = "Tide Pool", TitleId = "4349534F", SaveTarget = string.Empty },
        new() { Id = 31, PlatformId = 7, FsName = "Reef.rvz", Name = "Reef", TitleId = "534D3250", SaveTarget = "00010000/534d3250" },
        new() { Id = 32, PlatformId = 7, FsName = "Paper Fox [PCSF00476].vpk", Name = "Paper Fox", TitleId = "PCSF00476" },
    ];

    private LibraryService _library = null!;
    private RommService _romm = null!;

    public RommTitleIdTests()
    {
        _handler
            .On("GET", u => u.AbsolutePath == "/api/platforms", _ => FakeHttpHandler.Json("""
                [{"id": 7, "slug": "switch", "fs_slug": "switch", "name": "Nintendo Switch", "rom_count": 4}]
                """))
            .On("GET", u => u.AbsolutePath == "/api/roms", r => FakeHttpHandler.Json(r.Query("with_rom_id_index") == "true"
                ? JsonSerializer.Serialize(new RommRomPage { RomIdIndex = [.. _roms.Select(rom => rom.Id)] }, RommJsonContext.Default.RommRomPage)
                : JsonSerializer.Serialize(new RommRomPage { Items = [.. _roms] }, RommJsonContext.Default.RommRomPage)))
            .On("PUT", u => u.AbsolutePath == "/api/roms/20/identity", _ => FakeHttpHandler.Json("""{"id": 20, "title_id": "0100ABCD12340000"}"""))
            .On("PUT", u => u.AbsolutePath == "/api/roms/22/identity", _ => FakeHttpHandler.Text("""{"detail": "Forbidden"}""", HttpStatusCode.Forbidden))
            .On("PUT", u => u.AbsolutePath == "/api/roms/23/identity", _ => FakeHttpHandler.Json("""{"id": 23}"""))
            .On("PUT", u => u.AbsolutePath == "/api/roms/32/identity", _ => FakeHttpHandler.Json("""{"id": 32}"""))
            .On("PUT", u => u.AbsolutePath == "/api/roms/30/identity", _ => FakeHttpHandler.Json("""{"id": 30}"""));
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _library = await LibraryService.OpenAsync(new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\n"),
        }).Config, _dir.Combine("data"), null, Ct);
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

    private RecordedRequest[] Sent(int romId) => [.. _handler.Requests.Where(r => r.Method == "PUT" && r.Uri.AbsolutePath == $"/api/roms/{romId}/identity")];

    [Fact]
    public async Task A_save_target_RomM_lacks_is_added_to_its_own_title_id_and_never_to_another()
    {
        await _romm.SendTitleIdAsync(32, new RommIdentity("PCSF00999", "PCSF00214", "folder-exact"), Ct);
        await _romm.SendTitleIdAsync(32, new RommIdentity("PCSF00476"), Ct);
        Assert.Empty(Sent(32));

        await _romm.SendTitleIdAsync(32, new RommIdentity("PCSF00476", "PCSF00214", "folder-exact"), Ct);

        Assert.Contains("PCSF00214", Assert.Single(Sent(32)).Body, StringComparison.Ordinal);
    }

    [Fact]
    public async Task RomM_s_title_id_is_read_from_the_catalogue()
    {
        Assert.Equal("04001234ABCD0000", await _romm.TitleIdAsync(21, Ct));
        Assert.Null(await _romm.TitleIdAsync(20, Ct));
        Assert.Null(await _romm.TitleIdAsync(99, Ct));
    }

    [Fact]
    public async Task A_title_id_RomM_lacks_is_sent_once_with_the_device_s_token()
    {
        await _romm.SendTitleIdAsync(20, new RommIdentity("0100ABCD12340000"), Ct);
        await _romm.SendTitleIdAsync(20, new RommIdentity("0100ABCD12340000"), Ct);

        var sent = Assert.Single(Sent(20));
        Assert.Equal("""{"title_id":"0100ABCD12340000"}""", sent.Body);
        Assert.Equal("Bearer rmm_test", sent.Authorization);
    }

    [Fact]
    public async Task RomM_s_own_title_id_is_never_written_over()
    {
        await _romm.SendTitleIdAsync(21, new RommIdentity("0400FFFF00000000"), Ct);

        Assert.Empty(Sent(21));
    }

    [Fact]
    public async Task A_refusal_ends_the_tries_until_the_next_start()
    {
        await _romm.SendTitleIdAsync(22, new RommIdentity("0100000000AAA000"), Ct);
        await _romm.SendTitleIdAsync(23, new RommIdentity("0100000000BBB000"), Ct);

        Assert.Single(Sent(22));
        Assert.Empty(Sent(23));
    }

    [Fact]
    public async Task RomM_s_save_target_is_read_from_the_catalogue()
    {
        Assert.Equal("00010000/534d3250", await _romm.SaveTargetAsync(31, Ct));
        Assert.Null(await _romm.SaveTargetAsync(30, Ct));
        Assert.Null(await _romm.SaveTargetAsync(20, Ct));
    }

    [Fact]
    public async Task The_CISO_RomM_reads_from_a_ciso_is_written_over_with_the_save_target()
    {
        await _romm.SendTitleIdAsync(30, new RommIdentity("53424C45", "00010000/53424c45", "folder-split"), Ct);
        await _romm.SendTitleIdAsync(31, new RommIdentity("534D3250", "00010000/534d3250", "folder-split"), Ct);

        var sent = Assert.Single(Sent(30));
        Assert.Equal("""{"title_id":"53424C45","save_target":"00010000/53424c45","save_target_layout":"folder-split"}""", sent.Body);
        Assert.Empty(Sent(31));
    }
}

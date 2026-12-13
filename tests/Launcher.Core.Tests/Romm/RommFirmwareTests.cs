using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using Launcher.Core.Config;
using Launcher.Core.Firmware;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>Firmware from the RomM server (F1; ARCHITECTURE.md A5, "Firmware"): matched to what's missing, downloaded, never replaced unasked.</summary>
public sealed class RommFirmwareTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private static readonly byte[] Bios = [.. Enumerable.Range(0, 2048).Select(i => (byte)(i * 11))];
    private static readonly string BiosMd5 = Convert.ToHexStringLower(MD5.HashData(Bios));

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private LibraryService _library = null!;
    private RommService _romm = null!;
    private string _served = BiosMd5;

    public RommFirmwareTests()
    {
        _handler
            .On("GET", u => u.AbsolutePath == "/api/platforms", _ => FakeHttpHandler.Json(
                """[{"id": 49, "slug": "psx", "fs_slug": "Sony PlayStation", "name": "PlayStation", "rom_count": 1}, {"id": 12, "slug": "ps2", "fs_slug": "Sony PlayStation 2", "name": "PlayStation 2", "rom_count": 1}]"""))
            .On("GET", u => u.AbsolutePath == "/api/firmware", _ => FakeHttpHandler.Json(RommClientTests.Fixture("firmware.json")))
            .On("GET", u => u.AbsolutePath.StartsWith("/api/firmware/24/content/", StringComparison.Ordinal), _ => Serve());
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        var config = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\n"),
        }).Config;
        _library = await LibraryService.OpenAsync(config, _dir.Combine("data"), null, Ct);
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

    private HttpResponseMessage Serve()
    {
        var response = new HttpResponseMessage(HttpStatusCode.OK) { Content = new ByteArrayContent(Bios) };
        response.Headers.ETag = new EntityTagHeaderValue("\"etag\"");
        return response;
    }

    private static RommFirmware File(int id, string name, string md5, long size = 524288, bool verified = true, bool missing = false) =>
        new() { Id = id, PlatformId = 49, FileName = name, Md5Hash = md5, FileSizeBytes = size, IsVerified = verified, MissingFromFs = missing };

    private static FirmwareStatus Missing(string path, params string[] md5) =>
        new(new FirmwareFile(path, null, true, false, md5), FirmwareState.Missing, Path.Combine("sys", path));

    private RommFirmwareMatch Match(string target, string? md5 = null) =>
        new(File(24, "psxonpsp660.bin", md5 ?? _served, Bios.Length), RommFirmwareMatchKind.SameDump, target);

    [Fact]
    public void A_dump_the_list_knows_comes_first_under_the_list_s_name_then_the_name_then_another_version()
    {
        var status = Missing("scph5501.bin", "490f666e1afb15b7362b406ed1cea246");
        RommFirmware[] files =
        [
            File(1, "scph5501.bin", "00000000000000000000000000000000"),
            File(2, "usa.bin", "490f666e1afb15b7362b406ed1cea246"),
            File(3, "scph5501.bin", "490f666e1afb15b7362b406ed1cea246", missing: true),
            File(4, "../scph5501.bin", "490f666e1afb15b7362b406ed1cea246"),
            File(5, "scph1001.bin", "11111111111111111111111111111111"),
        ];

        var matches = RommFirmwareMatcher.Match(status, files);

        Assert.Equal([(2, RommFirmwareMatchKind.SameDump), (1, RommFirmwareMatchKind.AnotherVersion)], matches.Select(m => (m.File.Id, m.Kind)));
        Assert.All(matches, m => Assert.Equal(status.Target, m.Target));
    }

    [Fact]
    public void With_no_MD5_in_the_list_the_name_is_enough()
    {
        var match = Assert.Single(RommFirmwareMatcher.Match(Missing("SCPH1001.BIN"), [File(1, "scph1001.bin", "22222222222222222222222222222222")]));

        Assert.Equal(RommFirmwareMatchKind.SameName, match.Kind);
    }

    [Fact]
    public void A_folder_takes_any_dump_of_its_size_RomM_s_verified_first_under_RomM_s_name()
    {
        var folder = new FirmwareStatus(new FirmwareFile(".", null, true, true, [], 4194304, 8388608), FirmwareState.Missing, "bios");
        RommFirmware[] files =
        [
            File(17, "SCPH30004R.bin", "a", 4194304, verified: false),
            File(18, "SCPH30004R.MEC", "b", 4),
            File(20, "scph39001.bin", "c", 4194304),
        ];

        var matches = RommFirmwareMatcher.Match(folder, files);

        Assert.Equal([20, 17], matches.Select(m => m.File.Id));
        Assert.Equal((RommFirmwareMatchKind.AnyDump, Path.Combine("bios", "scph39001.bin")), (matches[0].Kind, matches[0].Target));
    }

    [Fact]
    public async Task A_system_s_firmware_is_its_RomM_platform_s()
    {
        var firmware = await _romm.GetFirmwareAsync("psx", Ct);

        Assert.Equal(["openbios.bin", "psxonpsp660.bin", "scph1000.bin"], firmware.Select(f => f.FileName).Order(StringComparer.Ordinal));
        Assert.Equal(["SCPH30004R.MEC", "SCPH30004R.bin", "scph39001.bin"], (await _romm.GetFirmwareAsync("ps2", Ct)).Select(f => f.FileName).Order(StringComparer.Ordinal));
        Assert.Empty(await _romm.GetFirmwareAsync("snes", Ct));
    }

    [Fact]
    public async Task A_download_is_checked_against_RomM_s_hash_and_put_in_place()
    {
        var target = _dir.Combine("system", "scph5501.bin");

        await _romm.DownloadFirmwareAsync(Match(target), Ct);

        Assert.Equal(Bios, await System.IO.File.ReadAllBytesAsync(target, Ct));
        Assert.Equal(["/api/firmware/24/content/psxonpsp660.bin"], _handler.Requests.Where(r => r.Uri.AbsolutePath.Contains("content", StringComparison.Ordinal)).Select(r => r.Uri.AbsolutePath));
    }

    [Fact]
    public async Task A_download_that_isn_t_what_RomM_says_is_kept_out_of_place()
    {
        var target = _dir.Combine("system", "scph5501.bin");

        await Assert.ThrowsAsync<RommDownloadException>(() => _romm.DownloadFirmwareAsync(Match(target, "ffffffffffffffffffffffffffffffff"), Ct));

        Assert.False(System.IO.File.Exists(target));
    }

    [Fact]
    public async Task A_file_already_there_is_never_replaced_by_a_download()
    {
        var target = _dir.Combine("system", "scph5501.bin");
        Directory.CreateDirectory(Path.GetDirectoryName(target)!);
        await System.IO.File.WriteAllBytesAsync(target, [1, 2, 3], Ct);

        await Assert.ThrowsAsync<RommDownloadException>(() => _romm.DownloadFirmwareAsync(Match(target), Ct));

        Assert.Equal([1, 2, 3], await System.IO.File.ReadAllBytesAsync(target, Ct));
    }

    [Fact]
    public async Task Replacing_another_version_keeps_it_beside_and_a_failed_one_puts_it_back()
    {
        var target = _dir.Combine("system", "scph5501.bin");
        Directory.CreateDirectory(Path.GetDirectoryName(target)!);
        await System.IO.File.WriteAllBytesAsync(target, [1, 2, 3], Ct);

        await Assert.ThrowsAsync<RommDownloadException>(() => _romm.ReplaceFirmwareAsync(Match(target, "ffffffffffffffffffffffffffffffff"), Ct));
        Assert.Equal([1, 2, 3], await System.IO.File.ReadAllBytesAsync(target, Ct));
        Assert.False(System.IO.File.Exists(target + RommService.BackupSuffix));

        var backup = await _romm.ReplaceFirmwareAsync(Match(target), Ct);

        Assert.Equal(target + RommService.BackupSuffix, backup);
        Assert.Equal([1, 2, 3], await System.IO.File.ReadAllBytesAsync(backup, Ct));
        Assert.Equal(Bios, await System.IO.File.ReadAllBytesAsync(target, Ct));
    }
}

using System.Net;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>The local copy of Ludusavi's manifest (A5 Profiles, "PC games"): downloaded, indexed and looked up.</summary>
public sealed class SaveManifestTests : IDisposable
{
    /// <summary>A few entries in the manifest's own layout (two-space indents, block lists, quoted keys where needed).</summary>
    internal const string Fixture = """
        Hades:
          files:
            <winDocuments>/Saved Games/Hades:
              tags:
                - save
              when:
                - os: windows
            <base>/Content/Game/settings.sjson:
              tags:
                - config
          installDir:
            Hades: {}
          launch:
            "<base>/Hades.exe":
              - when:
                  - os: windows
            "<base>/<storeGameId>/x64/Hades.exe":
              - {}
          steam:
            id: 1145360
          cloud:
            steam: true
        "Celeste":
          files:
            <base>/Saves:
              tags:
                - save
                - config
              when:
                - os: windows
                  store: steam
                - os: linux
          registry:
            HKEY_CURRENT_USER/Software/Celeste:
              tags:
                - save
          id:
            steamExtra:
              - 504230
        Hades (Epic):
          alias: Hades
        Only Settings:
          files:
            <winAppData>/Only Settings/options.ini:
              tags:
                - config
          notes:
            - message: "Nothing here is a save."
        """;

    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 3, 10, 0, 0, TimeSpan.Zero));
    private readonly FakeHttpHandler _http = new();
    private SaveManifest? _manifest;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public void Dispose()
    {
        _manifest?.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
    }

    private SaveManifest Manifest() => _manifest ??= new SaveManifest(_dir.Combine("ludusavi"), _http, _clock, (_, _) => Task.CompletedTask, null);

    private void Serve()
    {
        _http.On("GET", u => u.AbsoluteUri == SaveManifest.ManifestUrl, r =>
        {
            if (r.IfNoneMatch == "\"v1\"")
            {
                return new HttpResponseMessage(HttpStatusCode.NotModified);
            }

            var response = FakeHttpHandler.Text(Fixture, HttpStatusCode.OK);
            response.Headers.ETag = new System.Net.Http.Headers.EntityTagHeaderValue("\"v1\"");
            return response;
        });
    }

    [Fact]
    public async Task The_manifest_is_indexed_with_save_locations_only()
    {
        Serve();
        var manifest = Manifest();

        Assert.True(await manifest.UpdateAsync(force: false, null, Ct));

        Assert.Equal(4, manifest.Info!.Games);
        var hades = manifest.FindBySteamId(1145360)!;
        Assert.Equal("Hades", hades.Title);
        Assert.True(hades.SteamCloud);
        Assert.False(hades.Registry);
        Assert.Equal(["Hades"], hades.InstallDirs);
        Assert.Equal([new SavePath("<winDocuments>/Saved Games/Hades", "windows", null)], hades.Paths);
        Assert.Equal(["Hades.exe"], hades.Launches);

        var celeste = manifest.FindBySteamId(504230)!;
        Assert.True(celeste.Registry);
        Assert.Equal([new SavePath("<base>/Saves", "windows", "steam"), new SavePath("<base>/Saves", "linux", null)], celeste.Paths);

        Assert.Equal("Hades", manifest.Find("Hades (Epic)")!.Title);
        Assert.Empty(manifest.Find("Only Settings")!.Paths);
        Assert.Null(manifest.Find("Not a game"));
        Assert.Equal(["Hades", "Celeste", "Hades (Epic)", "Only Settings"], manifest.Titles().Select(t => t.Title));
        Assert.Equal(TitleMatcher.Normalise("Hades (Epic)"), manifest.Titles()[2].Norm);
    }

    [Fact]
    public async Task A_copy_is_checked_weekly_with_its_ETag()
    {
        Serve();
        var manifest = Manifest();
        await manifest.UpdateAsync(force: false, null, Ct);

        Assert.False(manifest.NeedsCheck);
        Assert.False(await manifest.UpdateAsync(force: false, null, Ct));
        Assert.Single(_http.Requests);

        _clock.Advance(SaveManifest.CheckInterval);
        Assert.True(manifest.NeedsCheck);
        Assert.False(await manifest.UpdateAsync(force: false, null, Ct));
        Assert.Equal("\"v1\"", _http.Requests.Last().IfNoneMatch);
        Assert.False(manifest.NeedsCheck);
        Assert.Equal(4, manifest.Info!.Games);
    }

    [Fact]
    public async Task A_refused_download_keeps_no_copy_and_says_why()
    {
        _http.On("GET", u => u.AbsoluteUri == SaveManifest.ManifestUrl, _ => FakeHttpHandler.Text("gone", HttpStatusCode.NotFound));

        var failure = await Assert.ThrowsAsync<ProviderException>(() => Manifest().UpdateAsync(force: false, null, Ct));

        Assert.Contains("Ludusavi's manifest download was refused (HTTP 404)", failure.Message, StringComparison.Ordinal);
        Assert.Null(Manifest().Info);
        Assert.Null(Manifest().FindBySteamId(1145360));
    }

    /// <summary>Without a limit, the reader's recursion overflows the stack, which nothing can catch.</summary>
    [Fact]
    public async Task A_manifest_nested_too_deeply_is_refused_and_the_old_copy_kept()
    {
        Serve();
        var manifest = Manifest();
        await manifest.UpdateAsync(force: false, null, Ct);
        var nested = "Hades:\n  files: " + new string('[', 10_000) + new string(']', 10_000) + "\n";
        _http.On("GET", u => u.AbsoluteUri == SaveManifest.ManifestUrl, _ => FakeHttpHandler.Text(nested, HttpStatusCode.OK));

        var failure = await Assert.ThrowsAsync<ProviderException>(() => manifest.UpdateAsync(force: true, null, Ct));

        Assert.Contains("Ludusavi's manifest couldn't be read", failure.Message, StringComparison.Ordinal);
        Assert.Equal(4, manifest.Info!.Games);
        Assert.Equal("Hades", manifest.FindBySteamId(1145360)!.Title);
    }
}

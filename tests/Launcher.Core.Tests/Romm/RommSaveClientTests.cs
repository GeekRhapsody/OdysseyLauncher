using System.Net;
using System.Text.Json;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// A profile's account and saves on RomM (R2; docs/romm-api.md, "Save sync"), on answers recorded from the owner's
/// RomM 5.5.2 with made-up bytes on a test ROM (ids and names replaced).
/// </summary>
public class RommSaveClientTests
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string Token = "rmm_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
    private const string DeviceA = "11111111-1111-4111-8111-111111111111";

    internal static string Saves(string name) => RommClientTests.Fixture(Path.Combine("saves", name));

    private static (RommClient Client, FakeHttpHandler Handler) Create(string? token = Token)
    {
        var handler = new FakeHttpHandler();
        var http = new ScraperHttp(new HttpClient(handler), TimeProvider.System, (_, _) => Task.CompletedTask, new RetryPolicy(2, TimeSpan.Zero, TimeSpan.Zero), new ListLog());
        var gate = new ProviderGate(RommClient.Provider, 2, null, null, TimeProvider.System, (_, _) => Task.CompletedTask);
        return (new RommClient(Server, token, http, gate), handler);
    }

    private static Func<Uri, bool> At(string path) => uri => uri.AbsolutePath == path;

    [Fact]
    public async Task The_token_s_user_is_read_by_id_and_name()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/users/me"), _ => FakeHttpHandler.Json(Saves("me.json")));

        var me = await client.GetMeAsync(CancellationToken.None);

        Assert.Equal((7, "player"), (me.Id, me.Username));
        Assert.Equal("Bearer " + Token, Assert.Single(handler.Requests).Authorization);
    }

    [Fact]
    public async Task A_sign_in_sends_the_password_in_the_body_and_a_wrong_one_doesn_t_close_the_gate()
    {
        var (client, handler) = Create(token: null);
        var refuse = true;

        // RomM's answer as its source gives it (the owner's account wasn't signed into for a recording).
        handler.On("POST", At("/api/token"), _ => refuse
            ? FakeHttpHandler.Json("""{"detail":"Invalid username or password"}""", HttpStatusCode.Unauthorized)
            : FakeHttpHandler.Json("""{"access_token":"eyJ.access","refresh_token":"eyJ.refresh","token_type":"bearer","expires":1800,"refresh_expires":604800}"""));

        var wrong = await Assert.ThrowsAsync<ProviderException>(() => client.SignInAsync("player", "wrong", RommClient.ProfileScopes, CancellationToken.None));
        refuse = false;
        var token = await client.SignInAsync("player", "s3cret", RommClient.ProfileScopes, CancellationToken.None);

        Assert.Equal(ProviderFailure.AuthFailed, wrong.Failure);
        Assert.Equal("eyJ.access", token);
        var sent = handler.Requests.Last();
        Assert.DoesNotContain("s3cret", sent.Uri.AbsoluteUri, StringComparison.Ordinal);
        Assert.Contains("password=s3cret", sent.Body, StringComparison.Ordinal);
        Assert.Contains("grant_type=password", sent.Body, StringComparison.Ordinal);
        Assert.Null(sent.Authorization);
    }

    [Fact]
    public async Task A_client_token_is_made_with_the_profile_s_scopes_and_no_expiry()
    {
        var (client, handler) = Create(token: "eyJ.access");
        handler.On("POST", At("/api/client-tokens"), _ => FakeHttpHandler.Json(RommClientTests.Fixture("pairing.json"), HttpStatusCode.Created));

        var made = await client.CreateTokenAsync("Odyssey Launcher (Ana)", RommClient.ProfileScopes, CancellationToken.None);

        Assert.StartsWith("rmm_", made.RawToken, StringComparison.Ordinal);
        var sent = Assert.Single(handler.Requests);
        Assert.Equal("Bearer eyJ.access", sent.Authorization);
        using var body = JsonDocument.Parse(sent.Body!);
        Assert.Equal("Odyssey Launcher (Ana)", body.RootElement.GetProperty("name").GetString());
        Assert.Equal(RommClient.ProfileScopes, body.RootElement.GetProperty("scopes").EnumerateArray().Select(s => s.GetString()));
        Assert.Equal(JsonValueKind.Null, body.RootElement.GetProperty("expires_in").ValueKind);
    }

    [Fact]
    public async Task A_device_is_registered_or_found_again_by_its_hostname()
    {
        var (client, handler) = Create();
        handler.On("POST", At("/api/devices"), _ => FakeHttpHandler.Json(Saves("device-a.json"), HttpStatusCode.Created));

        var device = await client.RegisterDeviceAsync(
            new RommDeviceRequest("Odyssey Launcher on PC", "Windows", "odyssey-launcher", "1.0.0", "odyssey-pc-1234abcd"), CancellationToken.None);

        Assert.Equal(DeviceA, device.DeviceId);
        using var body = JsonDocument.Parse(Assert.Single(handler.Requests).Body!);
        Assert.Equal("odyssey-pc-1234abcd", body.RootElement.GetProperty("hostname").GetString());
        Assert.Equal("api", body.RootElement.GetProperty("sync_mode").GetString());
        Assert.True(body.RootElement.GetProperty("allow_existing").GetBoolean());
    }

    [Theory]
    [InlineData("negotiate-upload.json", "upload", null, null)]
    [InlineData("negotiate-download.json", "download", 7, "e7d9befc38280c62a9fa40eae7633c90")]
    [InlineData("negotiate-noop.json", "no_op", 7, "e7d9befc38280c62a9fa40eae7633c90")]
    [InlineData("negotiate-conflict.json", "upload", 8, "bc8177cd3eda0a4750c6e17b57eaa076")]
    public async Task A_negotiation_gives_the_server_s_save_in_each_slot(string fixture, string action, int? saveId, string? serverHash)
    {
        var (client, handler) = Create();
        handler.On("POST", At("/api/sync/negotiate"), _ => FakeHttpHandler.Json(Saves(fixture)));

        var negotiation = await client.NegotiateAsync(
            new RommNegotiateRequest(DeviceA, [new RommClientSave(17871, "Amida (Japan).srm", "autosave", "retroarch", "e7d9befc38280c62a9fa40eae7633c90", DateTimeOffset.UnixEpoch, 8192)],
                [17871], ["retroarch"]),
            CancellationToken.None);

        var operation = Assert.Single(negotiation!.Operations);
        Assert.Equal((action, saveId, serverHash, "autosave"), (operation.Action, operation.SaveId, operation.ServerContentHash, operation.Slot));
        Assert.True(negotiation.SessionId > 0);
        using var body = JsonDocument.Parse(Assert.Single(handler.Requests).Body!);
        var save = body.RootElement.GetProperty("saves")[0];
        Assert.Equal(("autosave", "retroarch", 8192), (save.GetProperty("slot").GetString(), save.GetProperty("emulator").GetString(), save.GetProperty("file_size_bytes").GetInt32()));
        Assert.Equal(17871, body.RootElement.GetProperty("rom_ids")[0].GetInt32());
    }

    [Fact]
    public async Task A_negotiation_for_a_device_RomM_lost_is_null()
    {
        var (client, handler) = Create();
        handler.On("POST", At("/api/sync/negotiate"), _ => FakeHttpHandler.Json("""{"detail":"Device not found"}""", HttpStatusCode.NotFound));

        Assert.Null(await client.NegotiateAsync(new RommNegotiateRequest(DeviceA, [], [17871], null), CancellationToken.None));
    }

    [Fact]
    public async Task An_upload_names_its_slot_emulator_device_and_hash_and_a_stale_one_is_null()
    {
        var (client, handler) = Create();
        var stale = false;
        handler.On("POST", At("/api/saves"), _ => stale
            ? FakeHttpHandler.Json(Saves("upload-b-stale.json"), HttpStatusCode.Conflict)
            : FakeHttpHandler.Json(Saves("upload-a1.json")));
        var upload = new RommSaveUpload(17871, "autosave", "retroarch", DeviceA, 7, "e7d9befc38280c62a9fa40eae7633c90", "Amida (Japan).srm", [1, 2, 3], Overwrite: false);

        var saved = await client.UploadSaveAsync(upload, CancellationToken.None);
        stale = true;
        var refused = await client.UploadSaveAsync(upload with { Overwrite = true }, CancellationToken.None);

        Assert.Equal((7, "e7d9befc38280c62a9fa40eae7633c90", "Amida (Japan) [2026-12-13_22-08-14-872].srm"), (saved!.Id, saved.ContentHash, saved.FileName));
        Assert.Null(refused);
        var (first, second) = (handler.Requests.First(), handler.Requests.Last());
        Assert.Equal(("17871", "autosave", "retroarch", DeviceA, "7", null), (first.Query("rom_id"), first.Query("slot"), first.Query("emulator"), first.Query("device_id"), first.Query("session_id"), first.Query("overwrite")));
        Assert.Equal("true", second.Query("overwrite"));
        Assert.Contains("name=saveFile", first.Body, StringComparison.Ordinal);
        Assert.Contains("Amida (Japan).srm", first.Body, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_download_is_the_save_s_bytes_recorded_for_the_device()
    {
        var (client, handler) = Create();
        byte[] bytes = [5, 6, 7];
        handler.On("GET", At("/api/saves/7/content"), _ => FakeHttpHandler.Bytes(bytes, "application/octet-stream"));

        Assert.Equal(bytes, await client.DownloadSaveAsync(7, DeviceA, 8, CancellationToken.None));
        var sent = Assert.Single(handler.Requests);
        Assert.Equal((DeviceA, "8"), (sent.Query("device_id"), sent.Query("session_id")));
    }

    [Fact]
    public async Task Completing_a_session_carries_its_play_sessions()
    {
        var (client, handler) = Create();
        handler.On("POST", At("/api/sync/sessions/14/complete"), _ => FakeHttpHandler.Json(Saves("complete-with-play.json")));
        var start = new DateTimeOffset(2026, 12, 13, 21, 0, 0, TimeSpan.Zero);

        var ingest = await client.CompleteSessionAsync(14, 0, 0, [new RommPlaySession(17871, "autosave", start, start.AddMinutes(3), 180_000)], CancellationToken.None);

        Assert.Equal((1, 0), (ingest!.CreatedCount, ingest.SkippedCount));
        using var body = JsonDocument.Parse(Assert.Single(handler.Requests).Body!);
        var play = body.RootElement.GetProperty("play_sessions")[0];
        Assert.Equal((180_000, 17871), (play.GetProperty("duration_ms").GetInt32(), play.GetProperty("rom_id").GetInt32()));
    }

    [Fact]
    public async Task A_play_session_sent_twice_is_a_duplicate_RomM_skips()
    {
        var (client, handler) = Create();
        var again = false;
        handler.On("POST", At("/api/play-sessions"), _ => FakeHttpHandler.Json(Saves(again ? "play-post-again.json" : "play-post.json")));
        var start = new DateTimeOffset(2026, 12, 13, 20, 0, 0, TimeSpan.Zero);
        RommPlaySession[] plays = [new(17871, "autosave", start, start.AddMinutes(5), 300_000)];

        var first = await client.SendPlaySessionsAsync(DeviceA, plays, CancellationToken.None);
        again = true;
        var second = await client.SendPlaySessionsAsync(DeviceA, plays, CancellationToken.None);

        Assert.Equal((1, 0, 0, 1), (first.CreatedCount, first.SkippedCount, second.CreatedCount, second.SkippedCount));
    }

    [Fact]
    public async Task A_ROM_s_play_sessions_are_listed_with_their_devices()
    {
        var (client, handler) = Create();
        handler.On("GET", At("/api/play-sessions"), _ => FakeHttpHandler.Json(Saves("play-list.json")));

        var plays = await client.GetPlaySessionsAsync(17871, CancellationToken.None);

        Assert.Equal([(DeviceA, 300_000L), ("22222222-2222-4222-8222-222222222222", 180_000L)], plays.Select(p => (p.DeviceId!, p.DurationMs)).OrderBy(p => p.Item1, StringComparer.Ordinal));
        var sent = Assert.Single(handler.Requests);
        Assert.Equal(("17871", "1970-01-01T00:00:00Z"), (sent.Query("rom_id"), sent.Query("start_after")));
    }

    [Fact]
    public async Task A_missing_scope_is_said_and_doesn_t_close_the_gate()
    {
        var (client, handler) = Create();
        handler.On("POST", At("/api/devices"), _ => FakeHttpHandler.Json("""{"detail":"Forbidden"}""", HttpStatusCode.Forbidden));
        handler.On("GET", At("/api/users/me"), _ => FakeHttpHandler.Json(Saves("me.json")));

        var refused = await Assert.ThrowsAsync<ProviderException>(() =>
            client.RegisterDeviceAsync(new RommDeviceRequest("n", "Windows", "c", "1", "h"), CancellationToken.None));
        var me = await client.GetMeAsync(CancellationToken.None);

        Assert.Contains("lacks a scope", refused.Message, StringComparison.Ordinal);
        Assert.Equal(7, me.Id);
    }
}

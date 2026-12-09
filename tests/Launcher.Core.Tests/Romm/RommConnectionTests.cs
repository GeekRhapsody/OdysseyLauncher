using System.Net;
using Launcher.Core.Config;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>Whether the RomM server is online (A5 RomM): only then do its games show.</summary>
public class RommConnectionTests
{
    private static readonly RommSettings Settings = new(new Uri("http://romm.test:8080/"), null);
    private const string Token = "rmm_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";

    private static (RommConnection Connection, FakeHttpHandler Handler) Create()
    {
        var handler = new FakeHttpHandler()
            .On("GET", u => u.AbsolutePath == "/api/heartbeat", _ => FakeHttpHandler.Json(RommClientTests.Fixture("heartbeat.json")))
            .On("GET", u => u.AbsolutePath == "/api/platforms", r => r.Authorization == "Bearer " + Token
                ? FakeHttpHandler.Json(RommClientTests.Fixture("platforms.json"))
                : FakeHttpHandler.Json("""{"detail": "Not authenticated"}""", HttpStatusCode.Unauthorized));
        return (new RommConnection((_, _) => new HttpClient(handler, disposeHandler: false)), handler);
    }

    [Fact]
    public async Task A_server_that_answers_and_takes_the_token_is_online_with_its_counts()
    {
        var (connection, _) = Create();

        var status = await connection.CheckAsync(Settings, Token, CancellationToken.None);

        Assert.Equal((RommState.Online, "5.5.2", 4, 235 + 178 + 20 + 40), (status.State, status.Version, status.Platforms, status.Games));
        Assert.Same(status, connection.Status);
    }

    [Fact]
    public async Task Without_an_address_RomM_is_off_and_nothing_is_asked()
    {
        var (connection, handler) = Create();

        var status = await connection.CheckAsync(RommSettings.Off, Token, CancellationToken.None);

        Assert.Equal(RommState.Off, status.State);
        Assert.Empty(handler.Requests);
    }

    [Fact]
    public async Task A_server_that_doesnt_answer_is_offline()
    {
        var (connection, handler) = Create();
        handler.Offline = true;

        var status = await connection.CheckAsync(Settings, Token, CancellationToken.None);

        Assert.Equal(RommState.Offline, status.State);
        Assert.Single(handler.Requests);
    }

    [Fact]
    public async Task A_refused_token_and_no_token_say_which()
    {
        var (connection, _) = Create();

        Assert.Equal(RommState.Refused, (await connection.CheckAsync(Settings, "rmm_wrong", CancellationToken.None)).State);
        var none = await connection.CheckAsync(Settings, null, CancellationToken.None);
        Assert.Equal((RommState.NoToken, "5.5.2"), (none.State, none.Version));
    }

    [Fact]
    public async Task A_server_that_redirects_to_https_has_moved_there_rather_than_refusing_the_token()
    {
        var (connection, handler) = Create();
        handler.On("GET", u => u.Scheme == Uri.UriSchemeHttp, request => new HttpResponseMessage(HttpStatusCode.PermanentRedirect)
        {
            Headers = { Location = new Uri("https://romm.test" + request.Uri.PathAndQuery) },
        });

        var status = await connection.CheckAsync(Settings, Token, CancellationToken.None);

        Assert.Equal((RommState.Moved, new Uri("https://romm.test/")), (status.State, status.MovedTo));
        Assert.Single(handler.Requests);
    }

    [Theory]
    [InlineData("4.4.1", RommState.TooOld)]
    [InlineData("5.0.0", RommState.Online)]
    [InlineData("development", RommState.Online)]
    public async Task A_server_older_than_RomM_5_is_too_old(string version, RommState expected)
    {
        var (connection, handler) = Create();
        handler.On("GET", u => u.AbsolutePath == "/api/heartbeat", _ => FakeHttpHandler.Json($$$"""{"SYSTEM": {"VERSION": "{{{version}}}"}}"""));

        Assert.Equal(expected, (await connection.CheckAsync(Settings, Token, CancellationToken.None)).State);
    }

    [Fact]
    public async Task Changed_is_raised_only_when_the_state_changes()
    {
        var (connection, handler) = Create();
        var seen = new List<RommState>();
        connection.Changed += (_, status) => seen.Add(status.State);

        await connection.CheckAsync(Settings, Token, CancellationToken.None);
        await connection.CheckAsync(Settings, Token, CancellationToken.None);
        handler.Offline = true;
        await connection.CheckAsync(Settings, Token, CancellationToken.None);

        Assert.Equal([RommState.Online, RommState.Offline], seen);
    }

    [Fact]
    public void Until_a_check_the_state_is_unknown_so_no_remote_game_shows()
    {
        Assert.Equal(RommState.Unknown, new RommConnection().Status.State);
    }
}

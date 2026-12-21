using System.Net;
using System.Text.Json;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Profiles;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>A profile linked to its own RomM user (R2 phase 0): by a pairing code, or a username and password never kept.</summary>
public sealed class RommAccountsTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string NewToken = "rmm_cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc";
    private static readonly Profile Ana = new("ana", "Ana", Role: ProfileRole.Admin);
    private static readonly Profile Ben = new("ben", "Ben");

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly Dictionary<string, string> _tokens = [];
    private LibraryService _library = null!;
    private RommAccounts _accounts = null!;
    private string _scopes = string.Join("\",\"", RommClient.ProfileScopes);
    private int _userId = 7;

    public RommAccountsTests()
    {
        _handler
            .On("POST", u => u.AbsolutePath == "/api/client-tokens/exchange", _ => FakeHttpHandler.Json(
                $$"""{"id": 41, "name": "launcher", "raw_token": "{{NewToken}}", "scopes": ["{{_scopes}}"], "user_id": {{_userId}}}"""))
            .On("GET", u => u.AbsolutePath == "/api/users/me", _ => FakeHttpHandler.Json($$"""{"id": {{_userId}}, "username": "player{{_userId}}", "email": "x@example.test"}"""))
            .On("DELETE", u => u.AbsolutePath.StartsWith("/api/client-tokens/", StringComparison.Ordinal), _ => new HttpResponseMessage(HttpStatusCode.NoContent));
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        var config = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml",
                $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\n[profiles]\ncurrent = 'ana'\n[profiles.ana]\nname = 'Ana'\nrole = 'admin'\n[profiles.ben]\nname = 'Ben'\n"),
        }).Config;
        _library = await LibraryService.OpenAsync(config, _dir.Combine("data"), null, Ct);
        _accounts = new RommAccounts(_library, id => _tokens.GetValueOrDefault(id), (_, _) => new HttpClient(_handler, disposeHandler: false));
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private async Task LinkAsync(Profile profile)
    {
        var linked = await _accounts.LinkWithCodeAsync(profile, "ABCD2345", Ct);
        _tokens[profile.Id] = linked.Token;
        await _accounts.SaveAsync(linked, Ct);
    }

    private int Revoked(int id) => _handler.Requests.Count(r => r.Method == "DELETE" && r.Uri.AbsolutePath == $"/api/client-tokens/{id}");

    [Fact]
    public async Task A_pairing_code_links_the_profile_to_the_token_s_user()
    {
        var linked = await _accounts.LinkWithCodeAsync(Ana, "ABCD-2345", Ct);
        await _accounts.SaveAsync(linked, Ct);

        Assert.Equal(NewToken, linked.Token);
        Assert.Equal(new RommAccount("ana", Server.AbsoluteUri, 7, "player7", 41, null), await _accounts.GetAsync("ana", Ct));
        Assert.DoesNotContain(NewToken, linked.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_token_without_the_scopes_saves_need_is_refused_and_revoked()
    {
        _scopes = "roms.read";

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _accounts.LinkWithCodeAsync(Ana, "ABCD2345", Ct));

        Assert.Contains("assets.write", refused.Message, StringComparison.Ordinal);
        Assert.Equal(1, Revoked(41));
        Assert.Null(await _accounts.GetAsync("ana", Ct));
    }

    [Fact]
    public async Task One_RomM_user_is_never_two_profiles()
    {
        await LinkAsync(Ana);

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _accounts.LinkWithCodeAsync(Ben, "ABCD2345", Ct));
        _userId = 8;
        await LinkAsync(Ben);

        Assert.Contains("already Ana's", refused.Message, StringComparison.Ordinal);
        Assert.Equal(1, Revoked(41));
        Assert.Equal(["ana", "ben"], (await _accounts.AllAsync(Ct)).Select(a => a.Profile));
    }

    [Fact]
    public async Task Linking_a_profile_again_keeps_it_one_user_s()
    {
        await LinkAsync(Ana);
        _userId = 9;
        await LinkAsync(Ana);

        Assert.Equal(9, Assert.Single(await _accounts.AllAsync(Ct)).UserId);
    }

    [Fact]
    public async Task A_username_and_password_make_a_token_once_and_neither_is_kept()
    {
        _handler
            .On("POST", u => u.AbsolutePath == "/api/token", _ => FakeHttpHandler.Json("""{"access_token": "eyJ.short", "refresh_token": "eyJ.long", "token_type": "bearer"}"""))
            .On("POST", u => u.AbsolutePath == "/api/client-tokens", _ => FakeHttpHandler.Json($$"""{"id": 52, "name": "x", "raw_token": "{{NewToken}}", "scopes": ["{{_scopes}}"]}""", HttpStatusCode.Created));

        var linked = await _accounts.LinkWithPasswordAsync(Ana, "player7", "s3cret", Ct);
        await _accounts.SaveAsync(linked, Ct);

        Assert.Equal((NewToken, 52), (linked.Token, linked.Account.TokenId));
        var signIn = _handler.Requests.Single(r => r.Uri.AbsolutePath == "/api/token");
        Assert.Contains("me.write", Uri.UnescapeDataString(signIn.Body!.Replace('+', ' ')), StringComparison.Ordinal);
        var create = _handler.Requests.Single(r => r.Uri.AbsolutePath == "/api/client-tokens");
        Assert.Equal("Bearer eyJ.short", create.Authorization);
        using var body = JsonDocument.Parse(create.Body!);
        Assert.StartsWith("Odyssey Launcher: Ana on ", body.RootElement.GetProperty("name").GetString(), StringComparison.Ordinal);
        Assert.Equal("Bearer " + NewToken, _handler.Requests.Single(r => r.Uri.AbsolutePath == "/api/users/me").Authorization);

        // The database and its write-ahead log, read beside the library's open connections.
        var text = string.Empty;
        foreach (var suffix in (string[])["", "-wal"])
        {
            var path = Path.Combine(_library.DataDir, LibraryService.UserDataFileName + suffix);
            if (File.Exists(path))
            {
                await using var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
                using var reader = new StreamReader(stream, System.Text.Encoding.Latin1);
                text += await reader.ReadToEndAsync(Ct);
            }
        }

        Assert.Contains("player7", text, StringComparison.Ordinal);
        Assert.DoesNotContain("s3cret", text, StringComparison.Ordinal);
        Assert.DoesNotContain("eyJ.short", text, StringComparison.Ordinal);
        Assert.DoesNotContain(NewToken, text, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_wrong_password_says_so()
    {
        _handler.On("POST", u => u.AbsolutePath == "/api/token", _ => FakeHttpHandler.Json("""{"detail":"Invalid username or password"}""", HttpStatusCode.Unauthorized));

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _accounts.LinkWithPasswordAsync(Ana, "player7", "nope", Ct));

        Assert.Equal(ProviderFailure.AuthFailed, refused.Failure);
    }

    private const string DeviceToken = "rmm_dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd";

    /// <summary>
    /// The setup's sign-in (P4): RomM answers the password grant unless it asks for <paramref name="refused"/>, and makes
    /// the device's token (id 61) and the profile's (id 62) by their names.
    /// </summary>
    private void SignInRoutes(string? refused = null) =>
        _handler
            .On("POST", u => u.AbsolutePath == "/api/token", r => refused is not null && Uri.UnescapeDataString(r.Body!.Replace('+', ' ')).Contains(refused, StringComparison.Ordinal)
                ? FakeHttpHandler.Json("""{"detail":"Insufficient scope"}""", HttpStatusCode.Forbidden)
                : FakeHttpHandler.Json("""{"access_token": "eyJ.short", "refresh_token": "eyJ.long", "token_type": "bearer"}"""))
            .On("POST", u => u.AbsolutePath == "/api/client-tokens", r => r.Body!.Contains("Launcher on ", StringComparison.Ordinal)
                ? FakeHttpHandler.Json($$"""{"id": 61, "name": "x", "raw_token": "{{DeviceToken}}", "scopes": []}""", HttpStatusCode.Created)
                : FakeHttpHandler.Json($$"""{"id": 62, "name": "x", "raw_token": "{{NewToken}}", "scopes": ["{{_scopes}}"]}""", HttpStatusCode.Created));

    private string[] TokenScopes(string name) => _handler.Requests
        .Where(r => r.Uri.AbsolutePath == "/api/client-tokens" && r.Body!.Contains(name, StringComparison.Ordinal))
        .Select(r => JsonDocument.Parse(r.Body!).RootElement.GetProperty("scopes").EnumerateArray().Select(s => s.GetString()!).ToArray())
        .Single();

    [Fact]
    public async Task One_sign_in_makes_the_device_s_token_and_links_the_profile()
    {
        SignInRoutes();

        var signedIn = await _accounts.SignInAsync(Ana, "player7", "s3cret", Ct);
        await _accounts.SaveAsync(signedIn.Link, Ct);

        Assert.Equal((DeviceToken, true, NewToken), (signedIn.DeviceToken, signedIn.CanWrite, signedIn.Link.Token));
        var signIn = Uri.UnescapeDataString(Assert.Single(_handler.Requests, r => r.Uri.AbsolutePath == "/api/token").Body!.Replace('+', ' '));
        Assert.Contains("roms.write", signIn, StringComparison.Ordinal);
        Assert.Contains("me.write", signIn, StringComparison.Ordinal);
        Assert.Equal(RommClient.DeviceScopes, TokenScopes("Launcher on "));
        Assert.Equal(RommClient.ProfileScopes, TokenScopes("Launcher: Ana on "));
        Assert.Equal(new RommAccount("ana", Server.AbsoluteUri, 7, "player7", 62, null), await _accounts.GetAsync("ana", Ct));
        Assert.DoesNotContain(DeviceToken, signedIn.ToString(), StringComparison.Ordinal);
        Assert.DoesNotContain(NewToken, signedIn.ToString(), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_user_who_may_only_read_gets_a_device_token_that_only_reads()
    {
        SignInRoutes(refused: "roms.write");

        var signedIn = await _accounts.SignInAsync(Ana, "player7", "s3cret", Ct);

        Assert.False(signedIn.CanWrite);
        Assert.Equal(2, _handler.Requests.Count(r => r.Uri.AbsolutePath == "/api/token"));
        Assert.Equal(RommClient.DeviceReadScopes, TokenScopes("Launcher on "));
        Assert.Equal(NewToken, signedIn.Link.Token);
    }

    [Fact]
    public async Task A_wrong_password_at_sign_in_makes_no_token()
    {
        _handler.On("POST", u => u.AbsolutePath == "/api/token", _ => FakeHttpHandler.Json("""{"detail":"Invalid username or password"}""", HttpStatusCode.Unauthorized));

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _accounts.SignInAsync(Ana, "player7", "nope", Ct));

        Assert.Equal(ProviderFailure.AuthFailed, refused.Failure);
        Assert.DoesNotContain(_handler.Requests, r => r.Uri.AbsolutePath == "/api/client-tokens");
    }

    [Fact]
    public async Task A_sign_in_as_another_profile_s_RomM_user_revokes_both_new_tokens()
    {
        await LinkAsync(Ana);
        SignInRoutes();

        var refused = await Assert.ThrowsAsync<ProviderException>(() => _accounts.SignInAsync(Ben, "player7", "s3cret", Ct));

        Assert.Contains("already Ana's", refused.Message, StringComparison.Ordinal);
        Assert.Equal((1, 1), (Revoked(61), Revoked(62)));
        Assert.Null(await _accounts.GetAsync("ben", Ct));
    }

    [Fact]
    public async Task Unlinking_revokes_the_token_and_forgets_the_link()
    {
        await LinkAsync(Ana);

        Assert.True(await _accounts.UnlinkAsync("ana", Ct));
        Assert.False(await _accounts.UnlinkAsync("ana", Ct));

        Assert.Equal(1, Revoked(41));
        Assert.Null(await _accounts.GetAsync("ana", Ct));
    }

    [Fact]
    public async Task Unlinking_offline_forgets_the_link_all_the_same()
    {
        await LinkAsync(Ana);
        _handler.Offline = true;

        Assert.True(await _accounts.UnlinkAsync("ana", Ct));

        Assert.Null(await _accounts.GetAsync("ana", Ct));
    }

    [Fact]
    public void Only_an_Admin_or_the_profile_itself_links_its_account()
    {
        var asBen = new ProfileSettings([Ana, Ben], Ben, null).Rules;
        var asAna = new ProfileSettings([Ana, Ben], Ana, null).Rules;

        Assert.Equal((true, false, true, true), (asBen.CanLinkRomm(Ben), asBen.CanLinkRomm(Ana), asAna.CanLinkRomm(Ben), asAna.CanLinkRomm(Ana)));
    }

    [Fact]
    public void A_profile_s_token_is_read_from_its_table_and_redacted()
    {
        var accounts = ProviderAccounts.Parse("[profiles.ana]\npin = \"pbkdf2-sha256$1$a$b\"\nromm_token = \"" + NewToken + "\"\n[profiles.ben]\nromm_token = 5\n", "secrets.toml", _ => null);

        Assert.Equal(NewToken, accounts.Accounts.ProfileRommToken("ana"));
        Assert.Null(accounts.Accounts.ProfileRommToken("ben"));
        Assert.Contains(NewToken, accounts.Accounts.Values);
        var problem = Assert.Single(accounts.Diagnostics);
        Assert.Equal("profiles.ben.romm_token", problem.Key);
        Assert.DoesNotContain("5", problem.Message, StringComparison.Ordinal);
    }
}

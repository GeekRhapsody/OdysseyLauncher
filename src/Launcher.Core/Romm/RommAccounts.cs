using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

/// <summary>A profile's RomM account (R2, A5 RomM "Save sync"): the RomM user its saves are on.</summary>
/// <param name="Server">The address it was linked on (<c>[romm] url</c>, as parsed): a link to another server doesn't sync.</param>
/// <param name="TokenId">RomM's id of the profile's token, which unlinking revokes.</param>
/// <param name="DeviceId">This device for that user, once registered (the first sync).</param>
public sealed record RommAccount(string Profile, string Server, int UserId, string Username, int? TokenId, string? DeviceId);

/// <summary>A link made: the account, and its token, which the caller writes to secrets.toml before <see cref="RommAccounts.SaveAsync"/>.</summary>
public sealed record RommLinkResult(RommAccount Account, string Token)
{
    public override string ToString() => $"RommLinkResult ({Account.Profile} as {Account.Username}, token redacted)";
}

/// <summary>
/// One sign-in's two tokens (P4, the setup's RomM step): the device's (<c>[romm] token</c>, the library's, downloads'
/// and firmware's), and the profile's link. The caller writes both tokens to secrets.toml before
/// <see cref="RommAccounts.SaveAsync"/>.
/// </summary>
/// <param name="CanWrite">The device's token has <c>roms.write</c>: false for a RomM user who may only read, whose launcher can't save to RomM.</param>
public sealed record RommSignInResult(string DeviceToken, bool CanWrite, RommLinkResult Link)
{
    public override string ToString() => $"RommSignInResult ({Link}, device token redacted, {(CanWrite ? "can write" : "read only")})";
}

/// <summary>
/// Links a profile to its own RomM user (R2): by a pairing code RomM shows that user, or by the user's username and
/// password, which make a client token once and are never kept. The token RomM gives must have
/// <see cref="RommClient.ProfileScopes"/>, and one RomM user is never two profiles'. Who may link a profile is
/// <see cref="Profiles.ProfileRules.CanLinkRomm"/>'s to say, not this class's. Network and DB work: never on the main thread.
/// </summary>
public sealed class RommAccounts
{
    private readonly LibraryService _library;
    private readonly Func<string, string?> _profileToken;
    private readonly Func<string?, Action<string>, HttpClient> _clients;
    private readonly TimeProvider _clock;
    private readonly ILog _log;

    /// <param name="profileToken">Reads a profile's token from secrets.toml at each use (<see cref="ProviderAccounts.ProfileRommToken"/>).</param>
    /// <param name="clients">Makes the HttpClients, as <see cref="RommService"/>'s do; tests pass one over a fake handler.</param>
    public RommAccounts(
        LibraryService library, Func<string, string?> profileToken, Func<string?, Action<string>, HttpClient>? clients = null, TimeProvider? clock = null, ILog? log = null)
    {
        ArgumentNullException.ThrowIfNull(library);
        ArgumentNullException.ThrowIfNull(profileToken);
        _library = library;
        _profileToken = profileToken;
        _clients = clients ?? RommClient.CreateHttpClient;
        _clock = clock ?? TimeProvider.System;
        _log = log ?? new NullLog();
    }

    /// <summary>Exchanges the pairing code RomM showed the profile's user for its token, and checks the token's user and scopes.</summary>
    /// <exception cref="ProviderException">The code was refused, the token lacks a scope, its user is another profile's, or the server failed.</exception>
    /// <exception cref="InvalidOperationException">No server is set.</exception>
    public async Task<RommLinkResult> LinkWithCodeAsync(Profile profile, string code, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(profile);
        var (server, certificate) = Server();
        using var http = _clients(certificate, static _ => { });
        var paired = await Client(server, null, http).ExchangeCodeAsync(code, cancellationToken).ConfigureAwait(false);
        var missing = RommClient.ProfileScopes.Except(paired.Scopes ?? [], StringComparer.Ordinal).ToList();
        if (missing.Count > 0)
        {
            await RevokeQuietlyAsync(Client(server, paired.RawToken, http), paired.Id, cancellationToken).ConfigureAwait(false);
            throw new ProviderException(RommClient.Provider, ProviderFailure.Rejected,
                $"that token can't sync saves: make one in RomM with the scopes {string.Join(", ", RommClient.ProfileScopes)} (it lacks {string.Join(", ", missing)}), then pair again");
        }

        return await CheckAsync(profile, server, paired.RawToken!, paired.Id, http, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// Signs in as <paramref name="username"/> for a moment's access token, makes the profile's client token with it,
    /// and checks the token's user. Neither the password nor the access token is kept anywhere.
    /// </summary>
    /// <exception cref="ProviderException">The username or password is wrong (<see cref="ProviderFailure.AuthFailed"/>), the user is another profile's, or the server failed.</exception>
    /// <exception cref="InvalidOperationException">No server is set.</exception>
    public async Task<RommLinkResult> LinkWithPasswordAsync(Profile profile, string username, string password, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(profile);
        var (server, certificate) = Server();
        using var http = _clients(certificate, static _ => { });
        var access = await Client(server, null, http).SignInAsync(username, password, [.. RommClient.ProfileScopes, "me.write"], cancellationToken).ConfigureAwait(false);
        return await LinkWithAccessAsync(profile, server, access, http, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// The setup's sign-in (P4): one password sign-in makes the device's token (<see cref="RommClient.DeviceScopes"/>,
    /// or <see cref="RommClient.DeviceReadScopes"/> when RomM refuses the user <c>roms.write</c>) and links
    /// <paramref name="profile"/> as <see cref="LinkWithPasswordAsync"/> does. If the link is refused, the device's new
    /// token is revoked too. Neither the password nor the access token is kept anywhere.
    /// </summary>
    /// <exception cref="ProviderException">The username or password is wrong, the user may not have the scopes, the user is another profile's, or the server failed.</exception>
    /// <exception cref="InvalidOperationException">No server is set.</exception>
    public async Task<RommSignInResult> SignInAsync(Profile profile, string username, string password, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(profile);
        var (server, certificate) = Server();
        using var http = _clients(certificate, static _ => { });
        string access;
        var canWrite = true;
        try
        {
            access = await Client(server, null, http).SignInAsync(username, password, [.. RommClient.DeviceScopes, .. RommClient.ProfileScopes, "me.write"], cancellationToken).ConfigureAwait(false);
        }
        catch (ProviderException e) when (e.Failure == ProviderFailure.Rejected)
        {
            _log.Write(LogLevel.Info, "RomM: the sign-in was refused roms.write, so the device's token only reads.");
            canWrite = false;

            // A client of its own: a refusal may have closed the first one's gate.
            access = await Client(server, null, http).SignInAsync(username, password, [.. RommClient.DeviceReadScopes, .. RommClient.ProfileScopes, "me.write"], cancellationToken).ConfigureAwait(false);
        }

        var device = await Client(server, access, http)
            .CreateTokenAsync(DeviceTokenName, canWrite ? RommClient.DeviceScopes : RommClient.DeviceReadScopes, cancellationToken).ConfigureAwait(false);
        try
        {
            var link = await LinkWithAccessAsync(profile, server, access, http, cancellationToken).ConfigureAwait(false);
            return new RommSignInResult(device.RawToken!, canWrite, link);
        }
        catch (ProviderException)
        {
            await RevokeQuietlyAsync(Client(server, device.RawToken, http), device.Id, cancellationToken).ConfigureAwait(false);
            throw;
        }
    }

    /// <summary>Makes the profile's client token with a sign-in's access token, and checks the token's user.</summary>
    private async Task<RommLinkResult> LinkWithAccessAsync(Profile profile, Uri server, string access, HttpClient http, CancellationToken cancellationToken)
    {
        var made = await Client(server, access, http).CreateTokenAsync(TokenName(profile), RommClient.ProfileScopes, cancellationToken).ConfigureAwait(false);
        return await CheckAsync(profile, server, made.RawToken!, made.Id, http, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>Records the link, once its token is in secrets.toml; a profile linked before is linked anew (its sync records go).</summary>
    public Task SaveAsync(RommLinkResult linked, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(linked);
        var at = _clock.GetUtcNow().ToUnixTimeMilliseconds();
        return _library.WriteAsync(c =>
        {
            RommSaveStore.SetAccount(c, linked.Account, at);
            return true;
        }, cancellationToken);
    }

    /// <summary>
    /// Forgets the profile's link and its sync records, after revoking its token in RomM when the server answers (an
    /// offline server's is logged: it stays valid in RomM until deleted there). The caller removes the token from
    /// secrets.toml. False when it wasn't linked.
    /// </summary>
    public async Task<bool> UnlinkAsync(string profileId, CancellationToken cancellationToken)
    {
        var account = await GetAsync(profileId, cancellationToken).ConfigureAwait(false);
        if (account is null)
        {
            return false;
        }

        if (account.TokenId is { } tokenId && _profileToken(profileId) is { } token && _library.Config.Settings.Romm.Url is { } server
            && server.AbsoluteUri == account.Server)
        {
            using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
            await RevokeQuietlyAsync(Client(server, token, http), tokenId, cancellationToken).ConfigureAwait(false);
        }

        await _library.WriteAsync(c =>
        {
            RommSaveStore.DeleteAccount(c, profileId);
            return true;
        }, cancellationToken).ConfigureAwait(false);
        _log.Write(LogLevel.Info, $"RomM: {profileId} unlinked from {account.Username}.");
        return true;
    }

    /// <summary>The profile's link, or null.</summary>
    public Task<RommAccount?> GetAsync(string profileId, CancellationToken cancellationToken) =>
        _library.ReadAsync(c => RommSaveStore.Account(c, profileId), cancellationToken);

    /// <summary>Every profile's link.</summary>
    public Task<IReadOnlyList<RommAccount>> AllAsync(CancellationToken cancellationToken) =>
        _library.ReadAsync<IReadOnlyList<RommAccount>>(RommSaveStore.Accounts, cancellationToken);

    /// <summary>A token made for a profile is named after it and this computer, so its user knows it in RomM's list.</summary>
    internal static string TokenName(Profile profile) => $"Odyssey Launcher: {profile.Name} on {Environment.MachineName}";

    /// <summary>The device's token made at sign-in (P4), named after this computer, as a profile's is.</summary>
    internal static string DeviceTokenName => $"Odyssey Launcher on {Environment.MachineName}";

    /// <summary>Who the new token is, refused (and revoked) when that RomM user is another profile's.</summary>
    private async Task<RommLinkResult> CheckAsync(Profile profile, Uri server, string token, int tokenId, HttpClient http, CancellationToken cancellationToken)
    {
        var client = Client(server, token, http);
        var me = await client.GetMeAsync(cancellationToken).ConfigureAwait(false);
        var others = await AllAsync(cancellationToken).ConfigureAwait(false);
        if (others.FirstOrDefault(a => a.Server == server.AbsoluteUri && a.UserId == me.Id && a.Profile != profile.Id) is { } taken)
        {
            await RevokeQuietlyAsync(client, tokenId, cancellationToken).ConfigureAwait(false);
            var name = _library.Config.Settings.Profiles.List.FirstOrDefault(p => p.Id == taken.Profile)?.Name ?? taken.Profile;
            throw new ProviderException(RommClient.Provider, ProviderFailure.Rejected, $"{me.Username} on RomM is already {name}'s: each profile links its own RomM account");
        }

        _log.Write(LogLevel.Info, $"RomM: {profile.Id} linked to {me.Username}.");
        return new RommLinkResult(new RommAccount(profile.Id, server.AbsoluteUri, me.Id, me.Username, tokenId, null), token);
    }

    private async Task RevokeQuietlyAsync(RommClient client, int tokenId, CancellationToken cancellationToken)
    {
        try
        {
            await client.RevokeTokenAsync(tokenId, cancellationToken).ConfigureAwait(false);
        }
        catch (ProviderException e)
        {
            _log.Write(LogLevel.Warning, $"RomM: token {tokenId} couldn't be revoked ({e.Message}); delete it in RomM (Administration > Client API Tokens).");
        }
    }

    private (Uri Server, string? Certificate) Server()
    {
        var settings = _library.Config.Settings.Romm;
        return settings.Url is { } url ? (url, settings.Certificate) : throw new InvalidOperationException("RomM needs the server's address.");
    }

    private RommClient Client(Uri server, string? token, HttpClient http) =>
        new(server,
            token,
            new ScraperHttp(http, _clock, ScraperHttp.RealDelay(_clock), new RetryPolicy(2, TimeSpan.FromSeconds(1), TimeSpan.FromSeconds(5)), _log),
            new ProviderGate(RommClient.Provider, 2, null, null, _clock, ScraperHttp.RealDelay(_clock)));
}

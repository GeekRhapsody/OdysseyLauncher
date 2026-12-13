using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization.Metadata;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

/// <summary>
/// RomM's API (A5 RomM; docs/romm-api.md), through <see cref="ScraperHttp"/> and a gate of its own. The token goes in
/// a header, never a URL. A refused token closes the gate, as a provider's does: a new token needs a new client.
/// Redirects aren't followed (<see cref="MovedTo"/>).
/// </summary>
public sealed partial class RommClient
{
    /// <summary>The name its gate, its failures and its log lines go by.</summary>
    public const string Provider = "romm";

    /// <summary>The most ROMs RomM gives a page.</summary>
    public const int PageSize = 1000;

    /// <summary>The most ids RomM takes in one <c>rom_ids</c> query.</summary>
    public const int IdsPerRequest = 500;

    /// <summary>
    /// The most ids asked for with their files at once, each request with <see cref="ScraperHttp.LongTimeout"/>: a zip's
    /// or a folder's file list can be megabytes of JSON, and 500, then 50, of the owner's 74 multi-file ROMs took RomM
    /// longer than the default 30 s (2026-12-11). Ten at a time keeps a sync's bar moving.
    /// </summary>
    public const int FilesPerRequest = 10;

    private const string RefusedMessage = "RomM refused the token: pair again, or enter a new token (Settings > Library > RomM)";

    private readonly Uri _server;
    private readonly string? _token;
    private readonly ScraperHttp _http;
    private readonly ProviderGate _gate;

    /// <param name="server">Ending in '/' (<see cref="RommAddress.ParseUrl"/>).</param>
    /// <param name="token">Null only for what needs none: <see cref="GetVersionAsync"/> and <see cref="ExchangeCodeAsync"/>.</param>
    public RommClient(Uri server, string? token, ScraperHttp http, ProviderGate gate)
    {
        ArgumentNullException.ThrowIfNull(server);
        ArgumentNullException.ThrowIfNull(http);
        ArgumentNullException.ThrowIfNull(gate);
        _server = server;
        _token = token;
        _http = http;
        _gate = gate;
    }

    /// <summary>
    /// Where the server answered a request from instead, when it redirected one to the same request at another address
    /// (a reverse proxy sending http:// to https://, say): the address to use. Null until then.
    /// </summary>
    public Uri? MovedTo { get; private set; }

    /// <summary><c>SYSTEM.VERSION</c> from <c>GET /api/heartbeat</c>, which needs no token: whether the server answers at all.</summary>
    public async Task<string?> GetVersionAsync(TimeSpan timeout, CancellationToken cancellationToken)
    {
        var heartbeat = await GetAsync("api/heartbeat", RommJsonContext.Default.RommHeartbeat, "heartbeat", authorised: false, cancellationToken, timeout)
            .ConfigureAwait(false);
        return heartbeat.System?.Version;
    }

    /// <summary>Every platform on the server.</summary>
    public async Task<IReadOnlyList<RommPlatform>> GetPlatformsAsync(CancellationToken cancellationToken, TimeSpan? timeout = null) =>
        await GetAsync("api/platforms", RommJsonContext.Default.ListRommPlatform, "platforms", authorised: true, cancellationToken, timeout)
            .ConfigureAwait(false);

    /// <summary>The firmware on the server (F1, scope <c>firmware.read</c>), every platform's, or <paramref name="platformId"/>'s: one list, unpaged.</summary>
    public async Task<IReadOnlyList<RommFirmware>> GetFirmwareAsync(int? platformId, CancellationToken cancellationToken)
    {
        var path = platformId is { } id ? string.Create(CultureInfo.InvariantCulture, $"api/firmware?platform_id={id}") : "api/firmware";
        return await GetAsync(path, RommJsonContext.Default.ListRommFirmware, "firmware", authorised: true, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>The id of every ROM on the server (<c>rom_id_index</c>), in one small request: what a sync compares to find the ones deleted.</summary>
    public async Task<IReadOnlyList<int>> GetRomIdsAsync(CancellationToken cancellationToken)
    {
        var page = await GetAsync("api/roms?limit=1&with_rom_id_index=true&with_provider_metadata=false", RommJsonContext.Default.RommRomPage, "ROM ids", authorised: true, cancellationToken)
            .ConfigureAwait(false);
        return page.RomIdIndex ?? throw new ProviderException(Provider, ProviderFailure.Rejected, "ROM ids: RomM didn't list them (RomM 5 or later does)");
    }

    /// <summary>
    /// A page of ROMs, from <paramref name="offset"/>, without their files (a zip's file list can be a megabyte of JSON)
    /// but with the provider blobs that name the back covers and spines; with <paramref name="updatedAfter"/> (ISO 8601),
    /// only those changed since.
    /// </summary>
    public Task<RommRomPage> GetRomsAsync(int offset, string? updatedAfter, CancellationToken cancellationToken)
    {
        var since = updatedAfter is null ? string.Empty : "&updated_after=" + Uri.EscapeDataString(updatedAfter);
        return GetAsync(
            string.Create(CultureInfo.InvariantCulture, $"api/roms?limit={PageSize}&offset={offset}&with_files=false&with_provider_metadata=true{since}"),
            RommJsonContext.Default.RommRomPage, "ROM list", authorised: true, cancellationToken);
    }

    /// <summary>These ROMs, by id (ids RomM no longer has are left out); with <paramref name="withFiles"/>, with their files.</summary>
    public async Task<IReadOnlyList<RommRom>> GetRomsByIdAsync(IReadOnlyList<int> romIds, bool withFiles, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(romIds);
        var roms = new List<RommRom>(romIds.Count);
        foreach (var chunk in romIds.Chunk(withFiles ? FilesPerRequest : IdsPerRequest))
        {
            var query = new StringBuilder(withFiles ? "api/roms?with_files=true" : "api/roms?with_files=false");
            query.Append("&with_provider_metadata=true");
            foreach (var id in chunk)
            {
                query.Append(CultureInfo.InvariantCulture, $"&rom_ids={id}");
            }

            var page = await GetAsync(
                    query.ToString(), RommJsonContext.Default.RommRomPage, withFiles ? "ROM files" : "ROMs", authorised: true, cancellationToken,
                    withFiles ? ScraperHttp.LongTimeout : null)
                .ConfigureAwait(false);
            roms.AddRange(page.Items);
        }

        return roms;
    }

    /// <summary>
    /// Exchanges a pairing code (<see cref="RommAddress.ParsePairingCode"/>) for a client API token
    /// (<c>POST /api/client-tokens/exchange</c>, which needs no token).
    /// </summary>
    /// <exception cref="ProviderException">The code is wrong or has expired (<see cref="ProviderFailure.Rejected"/>), or the server failed.</exception>
    public async Task<RommPairing> ExchangeCodeAsync(string code, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(code);
        var body = JsonSerializer.Serialize(new RommExchangeRequest(code), RommJsonContext.Default.RommExchangeRequest);
        var uri = new Uri(_server, "api/client-tokens/exchange");
        var (reply, kind) = await _http.SendAsync(
            Provider,
            _gate,
            () => new HttpRequestMessage(HttpMethod.Post, uri)
            {
                Content = new StringContent(body, Encoding.UTF8, "application/json"),
            },
            reply => reply.Status is 403 or 404 or 422
                ? new Classification(ReplyKind.Rejected, "RomM didn't accept the code: it may be mistyped or more than a minute old. Make a new one in RomM")
                : Classify(reply, uri, "pairing"),
            "pairing",
            cancellationToken).ConfigureAwait(false);
        var pairing = kind == ReplyKind.Ok ? Parse(reply, RommJsonContext.Default.RommPairing, "pairing") : null;
        if (pairing?.RawToken is not { Length: > 0 })
        {
            throw new ProviderException(Provider, ProviderFailure.Rejected, "pairing: RomM's answer had no token");
        }

        return pairing;
    }

    /// <summary>
    /// The HttpClient RomM's requests go through: gzip, no timeout of its own (<see cref="ScraperHttp"/> times each
    /// attempt), and a certificate the system doesn't trust accepted only if its SHA-256 is <paramref name="trustedCertificate"/>.
    /// </summary>
    /// <param name="untrusted">Told the fingerprint of a certificate refused, for the "trust this server?" question.</param>
    public static HttpClient CreateHttpClient(string? trustedCertificate, Action<string>? untrusted = null)
    {
        var handler = new SocketsHttpHandler
        {
            AutomaticDecompression = DecompressionMethods.All,
            AllowAutoRedirect = false,
            PooledConnectionLifetime = TimeSpan.FromMinutes(5),
        };
        handler.SslOptions.RemoteCertificateValidationCallback = (_, certificate, _, errors) =>
        {
            if (Accepts(errors, certificate, trustedCertificate, out var fingerprint))
            {
                return true;
            }

            if (fingerprint is not null)
            {
                untrusted?.Invoke(fingerprint);
            }

            return false;
        };
        var client = new HttpClient(handler, disposeHandler: true) { Timeout = Timeout.InfiniteTimeSpan };
        client.DefaultRequestHeaders.UserAgent.ParseAdd("OdysseyLauncher/" + CoreInfo.Version.Split('+')[0]);
        return client;
    }

    /// <summary>
    /// Whether a server's certificate is accepted: the system trusts it, or its SHA-256 is the one the user chose to
    /// trust. A name mismatch or a missing certificate is never overridden.
    /// </summary>
    /// <param name="fingerprint">The certificate's SHA-256 when it was refused only for its chain (the question can offer it); else null.</param>
    public static bool Accepts(SslPolicyErrors errors, X509Certificate? certificate, string? trustedCertificate, out string? fingerprint)
    {
        fingerprint = null;
        if (errors == SslPolicyErrors.None)
        {
            return true;
        }

        if (certificate is null || errors != SslPolicyErrors.RemoteCertificateChainErrors)
        {
            return false;
        }

        fingerprint = Convert.ToHexString(certificate.GetCertHash(HashAlgorithmName.SHA256));
        return string.Equals(fingerprint, trustedCertificate, StringComparison.Ordinal);
    }

    private async Task<T> GetAsync<T>(
        string path, JsonTypeInfo<T> type, string what, bool authorised, CancellationToken cancellationToken, TimeSpan? timeout = null)
    {
        if (authorised && _token is null)
        {
            throw new ProviderException(Provider, ProviderFailure.AuthFailed, "there's no RomM token: pair with RomM, or enter a token (Settings > Library > RomM)");
        }

        var uri = new Uri(_server, path);
        var (reply, kind) = await _http.SendAsync(
            Provider,
            _gate,
            () =>
            {
                var request = new HttpRequestMessage(HttpMethod.Get, uri);
                if (authorised)
                {
                    request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _token);
                }

                return request;
            },
            reply => Classify(reply, uri, what),
            what,
            cancellationToken,
            timeout).ConfigureAwait(false);
        if (kind != ReplyKind.Ok)
        {
            throw new ProviderException(Provider, ProviderFailure.Rejected, $"{what}: RomM has no such page (HTTP {reply.Status}): is the address RomM's?");
        }

        return Parse(reply, type, what);
    }

    private Classification Classify(HttpReply reply, Uri sent, string what) =>
        reply.Status is >= 300 and < 400 ? throw Moved(reply, sent, what) : ScraperHttp.ClassifyCommon(reply, RefusedMessage);

    /// <summary>
    /// A redirect, which isn't followed: .NET drops the token on the way, so RomM would refuse every request as if the
    /// token were wrong. When it's to the same request at another address, that address is <see cref="MovedTo"/>.
    /// </summary>
    private ProviderException Moved(HttpReply reply, Uri sent, string what)
    {
        var asked = sent.AbsoluteUri[_server.AbsoluteUri.Length..];
        var target = reply.Location?.AbsoluteUri;
        if (target is not null && target.EndsWith(asked, StringComparison.Ordinal) && RommAddress.ParseUrl(target[..^asked.Length]) is { } moved)
        {
            MovedTo = moved;
            return new ProviderException(Provider, ProviderFailure.Rejected, $"{what}: the server answers at {moved} instead (HTTP {reply.Status}): use that address");
        }

        return new ProviderException(Provider, ProviderFailure.Rejected, $"{what}: the server sends the launcher elsewhere (HTTP {reply.Status}): is the address RomM's?");
    }

    private static T Parse<T>(HttpReply reply, JsonTypeInfo<T> type, string what)
    {
        try
        {
            return JsonSerializer.Deserialize(reply.Body, type)
                ?? throw new ProviderException(Provider, ProviderFailure.Rejected, $"{what}: RomM's answer was empty");
        }
        catch (JsonException e)
        {
            throw new ProviderException(Provider, ProviderFailure.Rejected, $"{what}: RomM's answer couldn't be read ({e.Message})", inner: e);
        }
    }
}

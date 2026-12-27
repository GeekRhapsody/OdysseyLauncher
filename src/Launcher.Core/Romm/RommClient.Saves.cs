using System.Globalization;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization.Metadata;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// A profile's RomM account and its saves (R2; docs/romm-api.md, "A profile's account" and "Save sync"), as recorded
// from the owner's RomM 5.5.2. These go through the profile's own token and gate, never the device's.
public sealed partial class RommClient
{
    /// <summary>
    /// The scopes a profile's token needs (R2): who it is, its devices, its saves, and its play sessions. A token
    /// made by pairing must have them all; one made from a username and password asks for exactly these.
    /// </summary>
    public static readonly IReadOnlyList<string> ProfileScopes =
        ["me.read", "assets.read", "assets.write", "devices.read", "devices.write", "roms.user.read", "roms.user.write"];

    /// <summary>
    /// The scopes the device's token (<c>[romm] token</c>) is made with when the setup signs in with a password (P4):
    /// the platforms, games and firmware to read, and <c>roms.write</c> for Save to RomM, adding a PC game and title
    /// ids (docs/romm-api.md). RomM gives only a user's own scopes, and a Viewer has no <c>roms.write</c>, so
    /// <see cref="DeviceReadScopes"/> are asked for then.
    /// </summary>
    public static readonly IReadOnlyList<string> DeviceScopes = ["platforms.read", "roms.read", "roms.write", "firmware.read"];

    /// <summary><see cref="DeviceScopes"/> without <c>roms.write</c>: a RomM user who may only read (P4).</summary>
    public static readonly IReadOnlyList<string> DeviceReadScopes = ["platforms.read", "roms.read", "firmware.read"];

    private const string ScopeMessage =
        "RomM refused: this profile's RomM token lacks a scope saves need (assets, devices and play sessions). Link the profile again";

    /// <summary>A save's upload or download may take this long: a PSP game's saves can be tens of megabytes.</summary>
    private static readonly TimeSpan SaveTimeout = TimeSpan.FromMinutes(5);

    /// <summary>The user the token belongs to (<c>GET /api/users/me</c>, scope <c>me.read</c>).</summary>
    public async Task<RommUser> GetMeAsync(CancellationToken cancellationToken)
    {
        var reply = await SendAsync(HttpMethod.Get, "api/users/me", null, "who the token belongs to", cancellationToken).ConfigureAwait(false);
        return Parse(reply ?? throw Gone("who the token belongs to"), RommJsonContext.Default.RommUser, "who the token belongs to");
    }

    /// <summary>
    /// Signs in with a username and password (<c>POST /api/token</c>, the password grant) for an access token with
    /// <paramref name="scopes"/>, which lasts minutes: used at once to make a client token, never stored. The password
    /// goes in the form body, never a URL or a log.
    /// </summary>
    /// <exception cref="ProviderException"><see cref="ProviderFailure.AuthFailed"/>: the username or password is wrong.</exception>
    public async Task<string> SignInAsync(string username, string password, IReadOnlyList<string> scopes, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(username);
        ArgumentNullException.ThrowIfNull(password);
        ArgumentNullException.ThrowIfNull(scopes);
        var uri = new Uri(_server, "api/token");
        var (reply, kind) = await _http.SendAsync(
            Provider,
            _gate,
            () => new HttpRequestMessage(HttpMethod.Post, uri)
            {
                Content = new FormUrlEncodedContent(
                [
                    new("grant_type", "password"), new("username", username), new("password", password), new("scope", string.Join(' ', scopes)),
                ]),
            },
            reply => reply.Status switch
            {
                400 or 401 => new Classification(ReplyKind.NotFound),
                403 => new Classification(ReplyKind.Rejected, "RomM refused: that account is disabled, or isn't allowed what saves need (assets, devices and play sessions)"),
                _ => Classify(reply, uri, "signing in"),
            },
            "signing in",
            cancellationToken).ConfigureAwait(false);

        // Not AuthFailed through the gate: a mistyped password mustn't close the gate for the profile's next try.
        if (kind == ReplyKind.NotFound)
        {
            throw new ProviderException(Provider, ProviderFailure.AuthFailed, "RomM didn't accept that username and password");
        }

        return Parse(reply, RommJsonContext.Default.RommAccessToken, "signing in").AccessToken is { Length: > 0 } token
            ? token
            : throw new ProviderException(Provider, ProviderFailure.Rejected, "signing in: RomM's answer had no token");
    }

    /// <summary>
    /// Makes a client token for the user this client's token belongs to (<c>POST /api/client-tokens</c>, scope
    /// <c>me.write</c>), with no expiry; its answer carries the secret, which can't be read again.
    /// </summary>
    public async Task<RommPairing> CreateTokenAsync(string name, IReadOnlyList<string> scopes, CancellationToken cancellationToken)
    {
        var body = JsonSerializer.Serialize(new RommTokenRequest(name, scopes, null), RommJsonContext.Default.RommTokenRequest);
        var reply = await SendAsync(HttpMethod.Post, "api/client-tokens", Json(body), "making the profile's token", cancellationToken).ConfigureAwait(false);
        var token = Parse(reply ?? throw Gone("making the profile's token"), RommJsonContext.Default.RommPairing, "making the profile's token");
        return token.RawToken is { Length: > 0 } ? token : throw new ProviderException(Provider, ProviderFailure.Rejected, "making the profile's token: RomM's answer had no token");
    }

    /// <summary>Revokes a client token (<c>DELETE /api/client-tokens/{id}</c>), which a token may do to itself. False when RomM no longer has it.</summary>
    public async Task<bool> RevokeTokenAsync(int tokenId, CancellationToken cancellationToken) =>
        await SendAsync(HttpMethod.Delete, string.Create(CultureInfo.InvariantCulture, $"api/client-tokens/{tokenId}"), null, "revoking the token", cancellationToken)
            .ConfigureAwait(false) is not null;

    /// <summary>Registers this device for the user, or finds the one it registered before by its hostname and platform.</summary>
    public async Task<RommDevice> RegisterDeviceAsync(RommDeviceRequest device, CancellationToken cancellationToken)
    {
        var body = JsonSerializer.Serialize(device, RommJsonContext.Default.RommDeviceRequest);
        var reply = await SendAsync(HttpMethod.Post, "api/devices", Json(body), "registering the device", cancellationToken).ConfigureAwait(false);
        var registered = Parse(reply ?? throw Gone("registering the device"), RommJsonContext.Default.RommDevice, "registering the device");
        return registered.DeviceId.Length > 0 ? registered : throw new ProviderException(Provider, ProviderFailure.Rejected, "registering the device: RomM's answer had no id");
    }

    /// <summary>
    /// Negotiates a sync session (<c>POST /api/sync/negotiate</c>): the server's current save in each slot of the ROMs
    /// asked about, beside the device's. Null when RomM doesn't know the device (removed in RomM): register it again.
    /// </summary>
    public async Task<RommNegotiation?> NegotiateAsync(RommNegotiateRequest request, CancellationToken cancellationToken, TimeSpan? timeout = null)
    {
        var body = JsonSerializer.Serialize(request, RommJsonContext.Default.RommNegotiateRequest);
        var reply = await SendAsync(HttpMethod.Post, "api/sync/negotiate", Json(body), "negotiating", cancellationToken, timeout).ConfigureAwait(false);
        return reply is null ? null : Parse(reply, RommJsonContext.Default.RommNegotiation, "negotiating");
    }

    /// <summary>Every version of the user's saves of a ROM, or of all of them (<c>GET /api/saves</c>), whoever wrote them; it doesn't say their cores.</summary>
    public async Task<IReadOnlyList<RommSave>> GetSavesAsync(int? romId, CancellationToken cancellationToken)
    {
        var path = romId is { } id ? string.Create(CultureInfo.InvariantCulture, $"api/saves?rom_id={id}") : "api/saves";
        var reply = await SendAsync(HttpMethod.Get, path, null, "listing saves", cancellationToken).ConfigureAwait(false) ?? throw Gone("listing saves");
        return Parse(reply, RommJsonContext.Default.ListRommSave, "listing saves");
    }

    /// <summary>
    /// Uploads a save into its slot (<c>POST /api/saves</c>), which adds a version to the slot's channel; RomM keeps
    /// the ones before. Null when the slot has a newer save than the device last synced and <paramref name="overwrite"/>
    /// is off (409): a conflict.
    /// </summary>
    /// <exception cref="SaveFileException">RomM refused the save itself.</exception>
    public async Task<RommSave?> UploadSaveAsync(RommSaveUpload upload, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(upload);
        var query = new StringBuilder(string.Create(CultureInfo.InvariantCulture, $"api/saves?rom_id={upload.RomId}"));
        query.Append("&slot=").Append(Uri.EscapeDataString(upload.Slot));
        query.Append("&emulator=").Append(Uri.EscapeDataString(upload.Emulator));
        if (upload.Core is { } core)
        {
            query.Append("&core=").Append(Uri.EscapeDataString(core));
        }

        query.Append("&device_id=").Append(Uri.EscapeDataString(upload.DeviceId));
        query.Append("&content_hash=").Append(upload.ContentHash);
        query.Append(CultureInfo.InvariantCulture, $"&session_id={upload.SessionId}");
        query.Append(upload.Overwrite ? "&overwrite=true" : string.Empty);
        var reply = await SendAsync(
            HttpMethod.Post,
            query.ToString(),
            () =>
            {
                var form = new MultipartFormDataContent();
                form.Add(new ByteArrayContent(upload.Bytes), "saveFile", upload.FileName);
                return form;
            },
            "uploading a save",
            cancellationToken,
            SaveTimeout,
            answered: true).ConfigureAwait(false);
        if (reply is null)
        {
            throw Gone("uploading a save");
        }

        ThrowIfRefused(reply, upload.FileName);
        return reply.Status == 409 ? null : Parse(reply, RommJsonContext.Default.RommSave, "uploading a save");
    }

    /// <summary>
    /// A save's bytes (<c>GET /api/saves/{id}/content</c>), recorded as downloaded to the device unless only
    /// <paramref name="keeping"/> a copy of it (<c>optimistic=false</c>). Null when RomM no longer has it.
    /// </summary>
    public async Task<byte[]?> DownloadSaveAsync(int saveId, string deviceId, int sessionId, CancellationToken cancellationToken, bool keeping = false)
    {
        var path = string.Create(CultureInfo.InvariantCulture,
            $"api/saves/{saveId}/content?device_id={Uri.EscapeDataString(deviceId)}&session_id={sessionId}{(keeping ? "&optimistic=false" : string.Empty)}");
        var reply = await SendAsync(HttpMethod.Get, path, null, "downloading a save", cancellationToken, SaveTimeout).ConfigureAwait(false);
        return reply?.Body;
    }

    /// <summary>
    /// Ends a sync session (<c>POST /api/sync/sessions/{id}/complete</c>) with its counts, and the play sessions
    /// queued (at most <see cref="PlaySessionsPerRequest"/>); what RomM made of them, when there were any.
    /// </summary>
    public async Task<RommPlaySessionIngest?> CompleteSessionAsync(
        int sessionId, int completed, int failed, IReadOnlyList<RommPlaySession>? plays, CancellationToken cancellationToken)
    {
        var body = JsonSerializer.Serialize(new RommCompleteRequest(completed, failed, plays is { Count: > 0 } ? plays : null), RommJsonContext.Default.RommCompleteRequest);
        var reply = await SendAsync(
            HttpMethod.Post, string.Create(CultureInfo.InvariantCulture, $"api/sync/sessions/{sessionId}/complete"), Json(body), "completing the sync", cancellationToken)
            .ConfigureAwait(false);
        return reply is null ? null : Parse(reply, RommJsonContext.Default.RommCompleteReply, "completing the sync").PlaySessionIngest;
    }

    /// <summary>The most play sessions RomM takes at once.</summary>
    public const int PlaySessionsPerRequest = 100;

    /// <summary>Sends play sessions for the device (<c>POST /api/play-sessions</c>); one sent before comes back <c>duplicate</c>.</summary>
    public async Task<RommPlaySessionIngest> SendPlaySessionsAsync(string deviceId, IReadOnlyList<RommPlaySession> plays, CancellationToken cancellationToken)
    {
        var body = JsonSerializer.Serialize(new RommPlaySessionsRequest(deviceId, plays), RommJsonContext.Default.RommPlaySessionsRequest);
        var reply = await SendAsync(HttpMethod.Post, "api/play-sessions", Json(body), "sending play sessions", cancellationToken).ConfigureAwait(false);
        return Parse(reply ?? throw Gone("sending play sessions"), RommJsonContext.Default.RommPlaySessionIngest, "sending play sessions");
    }

    /// <summary>
    /// Every play session of a ROM, every device's (<c>GET /api/play-sessions</c>; a start time given makes RomM
    /// return every match, not a page).
    /// </summary>
    public async Task<IReadOnlyList<RommPlayRecord>> GetPlaySessionsAsync(int romId, CancellationToken cancellationToken)
    {
        var path = string.Create(CultureInfo.InvariantCulture, $"api/play-sessions?rom_id={romId}&start_after=1970-01-01T00%3A00%3A00Z");
        var reply = await SendAsync(HttpMethod.Get, path, null, "reading play sessions", cancellationToken).ConfigureAwait(false);
        return reply is null ? [] : Parse(reply, RommJsonContext.Default.ListRommPlayRecord, "reading play sessions");
    }

    private static Func<HttpContent> Json(string body) => () => new StringContent(body, Encoding.UTF8, "application/json");

    private static ProviderException Gone(string what) =>
        new(Provider, ProviderFailure.Rejected, $"{what}: RomM has no such page (HTTP 404): is it RomM 5.5 or later?");

    /// <summary>
    /// One request with the token, a fresh body each attempt; the reply, or null for 404. With
    /// <paramref name="answered"/>, a conflict (409) and a refusal of the file it was sent
    /// (<see cref="ThrowIfRefused"/>) are returned too. A 403 is a missing scope, which doesn't close the gate.
    /// </summary>
    private async Task<HttpReply?> SendAsync(
        HttpMethod method, string path, Func<HttpContent>? content, string what, CancellationToken cancellationToken, TimeSpan? timeout = null, bool answered = false)
    {
        if (_token is null)
        {
            throw new ProviderException(Provider, ProviderFailure.AuthFailed, "this profile has no RomM token: link it to its RomM account");
        }

        var uri = new Uri(_server, path);
        var (reply, kind) = await _http.SendAsync(
            Provider,
            _gate,
            () =>
            {
                var request = new HttpRequestMessage(method, uri) { Content = content?.Invoke() };
                request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _token);
                return request;
            },
            reply => reply.Status switch
            {
                409 or 400 or 413 or 422 when answered => Classification.NotFound,
                403 => new Classification(ReplyKind.Rejected, ScopeMessage),
                400 or 422 => new Classification(ReplyKind.Rejected, $"RomM refused it (HTTP {reply.Status}){Detail(reply)}"),
                _ => Classify(reply, uri, what),
            },
            what,
            cancellationToken,
            timeout).ConfigureAwait(false);
        return kind == ReplyKind.NotFound && reply.Status is not (409 or 400 or 413 or 422) ? null : reply;
    }

    /// <summary>A save or a state RomM won't store is that file's problem (R10), not the server's: the game's others still sync.</summary>
    private static void ThrowIfRefused(HttpReply reply, string name)
    {
        if (reply.Status is 400 or 413 or 422)
        {
            throw new SaveFileException($"RomM refused {name} (HTTP {reply.Status}){Detail(reply)}.");
        }
    }
}

/// <summary>One save going up: its slot and bytes, and what RomM stores beside it.</summary>
/// <param name="ContentHash">MD5, or RomM's hash of a zip's entries (<c>SaveHash</c>): stored as what the device last synced.</param>
/// <param name="Overwrite">Replace a newer save in the slot (after a game, whose session wins); RomM keeps it as a version.</param>
/// <param name="Core">
/// The libretro core that wrote it (a RetroArch game's): RomM makes an upload its slot's current only when the current
/// may load for the uploader, by core before emulator, so without it a save after one from RomM's web player (whose
/// emulator is its core) would never be the slot's (docs/romm-api.md, "RomM's web player's saves").
/// </param>
public sealed record RommSaveUpload(
    int RomId, string Slot, string Emulator, string DeviceId, int SessionId, string ContentHash, string FileName, byte[] Bytes, bool Overwrite,
    string? Core = null);

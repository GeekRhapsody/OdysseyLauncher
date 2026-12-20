using System.Globalization;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

// Saving a game to RomM (2026-12-09, A5 RomM "Saving to RomM"; docs/romm-api.md "Writing"): the writes need the
// token's roms.write scope, which a read-only token lacks. RomM answers that with 403, which here says so instead of
// closing the gate as a refused token does, so the server's games stay usable.
public sealed partial class RommClient
{
    private const string ReadOnlyMessage =
        "your RomM token can only read: make one with the roms.write scope in RomM (Administration > Client API Tokens), then pair again or enter it (Settings > Library > RomM)";

    /// <summary>An upload's attempt may take this long: a manual can run to tens of megabytes.</summary>
    private static readonly TimeSpan UploadTimeout = TimeSpan.FromMinutes(5);

    /// <summary>Adding a game may take this long: RomM matches it with each of its providers before it answers.</summary>
    private static readonly TimeSpan AddTimeout = TimeSpan.FromMinutes(2);

    /// <summary>One ROM's id and manual metadata (<c>GET /api/roms/{id}</c>); null when RomM no longer has it.</summary>
    public async Task<RommRomEdit?> GetRomEditAsync(int romId, CancellationToken cancellationToken)
    {
        var reply = await RequestAsync(HttpMethod.Get, Path(romId), null, null, "ROM", cancellationToken).ConfigureAwait(false);
        return reply is null ? null : Parse(reply, RommJsonContext.Default.RommRomEdit, "ROM");
    }

    /// <summary>
    /// Changes a ROM (<c>PUT /api/roms/{id}</c>, a form): <paramref name="fields"/> (RomM's names: <c>name</c>,
    /// <c>summary</c>, <c>raw_manual_metadata</c>), and with <paramref name="artworkPath"/> that image as its cover,
    /// which RomM then keeps from its providers. False when RomM no longer has it.
    /// </summary>
    public async Task<bool> UpdateRomAsync(int romId, IReadOnlyList<KeyValuePair<string, string>> fields, string? artworkPath, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(fields);
        var reply = await RequestAsync(
            HttpMethod.Put,
            Path(romId),
            () =>
            {
                var form = new MultipartFormDataContent();
                foreach (var (name, value) in fields)
                {
                    form.Add(new StringContent(value, Encoding.UTF8), name);
                }

                if (artworkPath is not null)
                {
                    form.Add(new StreamContent(File.OpenRead(artworkPath)), "artwork", "cover" + System.IO.Path.GetExtension(artworkPath).ToLowerInvariant());
                }

                return form;
            },
            null,
            artworkPath is null ? "saving the metadata" : "saving the metadata and cover",
            cancellationToken,
            artworkPath is null ? null : UploadTimeout).ConfigureAwait(false);
        return reply is not null;
    }

    /// <summary>
    /// Uploads a ROM's manual (<c>POST /api/roms/{id}/manuals</c>), replacing RomM's: a PDF, Markdown or text file
    /// (<paramref name="path"/>'s extension says which). False when RomM no longer has the ROM.
    /// </summary>
    public async Task<bool> UploadManualAsync(int romId, string path, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(path);

        // RomM stores it as <rom id><extension> and takes the form part named as the header names the file.
        var name = "manual" + System.IO.Path.GetExtension(path).ToLowerInvariant();
        var reply = await RequestAsync(
            HttpMethod.Post,
            Path(romId) + "/manuals",
            () =>
            {
                var form = new MultipartFormDataContent();
                form.Add(new StreamContent(File.OpenRead(path)), name, name);
                return form;
            },
            name,
            "saving the manual",
            cancellationToken,
            UploadTimeout).ConfigureAwait(false);
        return reply is not null;
    }

    /// <summary>
    /// Adds a game with no file to a platform (<c>POST /api/roms/physical</c>), which RomM matches with its own
    /// providers by <paramref name="name"/>; its id. Null when the platform already has a game of that name (409), which
    /// a retry of a create that went through also gets.
    /// </summary>
    /// <exception cref="ProviderException">The platform is gone (404), or RomM refused or failed.</exception>
    public async Task<int?> CreatePhysicalRomAsync(int platformId, string name, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(name);
        var body = JsonSerializer.Serialize(new RommPhysicalRequest(platformId, name), RommJsonContext.Default.RommPhysicalRequest);
        var reply = await RequestAsync(
            HttpMethod.Post,
            "api/roms/physical",
            () => new StringContent(body, Encoding.UTF8, "application/json"),
            null,
            "adding the game",
            cancellationToken,
            AddTimeout,
            conflict: true).ConfigureAwait(false);
        if (reply is null)
        {
            throw new ProviderException(Provider, ProviderFailure.Rejected, "adding the game: RomM doesn't have that platform any more: sync with it, then try again");
        }

        return reply.Status == 409 ? null : Parse(reply, RommJsonContext.Default.RommRomEdit, "adding the game").Id;
    }

    /// <summary>
    /// Tells RomM a ROM's title id (<c>PUT /api/roms/{id}/identity</c>, A5 RomM "Title ids"), which RomM folds to a
    /// Switch game's base id and takes as its save target too. False when RomM no longer has the ROM.
    /// </summary>
    public async Task<bool> SetTitleIdAsync(int romId, RommIdentity identity, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(identity);
        var body = identity is { SaveTarget: { } target, Layout: { } layout }
            ? JsonSerializer.Serialize(new RommTargetIdentityRequest(identity.TitleId, target, layout), RommJsonContext.Default.RommTargetIdentityRequest)
            : JsonSerializer.Serialize(new RommIdentityRequest(identity.TitleId), RommJsonContext.Default.RommIdentityRequest);
        var reply = await RequestAsync(
            HttpMethod.Put,
            Path(romId) + "/identity",
            () => new StringContent(body, Encoding.UTF8, "application/json"),
            null,
            "saving the title id",
            cancellationToken).ConfigureAwait(false);
        return reply is not null;
    }

    private static string Path(int romId) => string.Create(CultureInfo.InvariantCulture, $"api/roms/{romId}");

    /// <summary>
    /// Sends one request with the token, as each attempt asks for a new body (<paramref name="content"/>, which may
    /// open a file); the reply, or null for 404. With <paramref name="conflict"/>, a 409 is returned too.
    /// </summary>
    /// <param name="fileName">The <c>x-upload-filename</c> header an upload names its file with; null for none.</param>
    private async Task<HttpReply?> RequestAsync(
        HttpMethod method, string path, Func<HttpContent>? content, string? fileName, string what, CancellationToken cancellationToken,
        TimeSpan? timeout = null, bool conflict = false)
    {
        if (_token is null)
        {
            throw new ProviderException(Provider, ProviderFailure.AuthFailed, "there's no RomM token: pair with RomM, or enter a token (Settings > Library > RomM)");
        }

        var uri = new Uri(_server, path);
        var (reply, kind) = await _http.SendAsync(
            Provider,
            _gate,
            () =>
            {
                var request = new HttpRequestMessage(method, uri) { Content = content?.Invoke() };
                request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _token);
                if (fileName is not null)
                {
                    request.Headers.Add("x-upload-filename", fileName);
                }

                return request;
            },
            reply => reply.Status switch
            {
                409 when conflict => Classification.NotFound,
                403 => new Classification(ReplyKind.Rejected, ReadOnlyMessage),
                400 or 422 => new Classification(ReplyKind.Rejected, $"RomM refused it (HTTP {reply.Status}){Detail(reply)}"),
                _ => Classify(reply, uri, what),
            },
            what,
            cancellationToken,
            timeout).ConfigureAwait(false);
        return kind == ReplyKind.NotFound && reply.Status != 409 ? null : reply;
    }

    /// <summary>RomM's reason for refusing a request (its <c>detail</c>, when it's text), for the message.</summary>
    private static string Detail(HttpReply reply)
    {
        try
        {
            using var document = JsonDocument.Parse(reply.Body);
            return document.RootElement.ValueKind == JsonValueKind.Object
                && document.RootElement.TryGetProperty("detail", out var detail)
                && detail.ValueKind == JsonValueKind.String
                ? ": " + detail.GetString()
                : string.Empty;
        }
        catch (JsonException)
        {
            return string.Empty;
        }
    }
}

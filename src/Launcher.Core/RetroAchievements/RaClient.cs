using System.Globalization;
using System.Text.Json;
using Launcher.Core.Scraping;

namespace Launcher.Core.RetroAchievements;

/// <summary>
/// RetroAchievements' web API (https://api-docs.retroachievements.org), read only: a console's games, a player and their
/// progress in a game, and achievements' badges. The key goes in the address, so an address never goes in a message.
/// </summary>
/// <param name="http">Its client sends no key of its own.</param>
/// <param name="api">The API's limits; a refused key closes it.</param>
/// <param name="media">The badges' limits.</param>
internal sealed class RaClient(string key, ScraperHttp http, ProviderGate api, ProviderGate media)
{
    private const string Provider = RaService.Provider;

    private const string Api = "https://retroachievements.org/API/API_";
    private const string Badges = "https://media.retroachievements.org/Badge/";

    public string Key => key;

    /// <summary>The key was refused: nothing more is asked with this client.</summary>
    public bool Refused { get; private set; }

    /// <summary>A console's games that have achievements, with their hashes.</summary>
    /// <exception cref="ProviderException">The key was refused, or the site couldn't be reached.</exception>
    public async Task<IReadOnlyList<RaGame>> GetGamesAsync(int consoleId, CancellationToken cancellationToken)
    {
        using var json = await GetAsync("GetGameList", $"i={Text(consoleId)}&h=1&f=1", "game list", cancellationToken).ConfigureAwait(false);
        var games = new List<RaGame>();
        foreach (var item in Items(json, "game list"))
        {
            if (Int(item, "ID") is > 0 and var id && item.Str("Title") is { } title)
            {
                games.Add(new RaGame(id, title.Trim(), Int(item, "NumAchievements"),
                    [.. item.Arr("Hashes").Where(h => h.ValueKind == JsonValueKind.String).Select(h => h.GetString()!.ToLowerInvariant())]));
            }
        }

        return games;
    }

    /// <summary>A player's progress in a game; null when RetroAchievements knows no such player or game.</summary>
    /// <param name="user">A name or a permanent id.</param>
    /// <exception cref="ProviderException">The key was refused, or the site couldn't be reached.</exception>
    public async Task<RaProgress?> GetProgressAsync(string user, int gameId, CancellationToken cancellationToken)
    {
        using var json = await GetAsync("GetGameInfoAndUserProgress", $"g={Text(gameId)}&u={Uri.EscapeDataString(user)}&a=1", "progress", cancellationToken).ConfigureAwait(false);

        // Neither is an error there: the answer is an empty list.
        if (json?.RootElement is not { ValueKind: JsonValueKind.Object } root || Int(root, "ID") == 0)
        {
            return null;
        }

        var achievements = new List<RaAchievement>();
        foreach (var item in root.Obj("Achievements")?.EnumerateObject().Select(p => p.Value) ?? [])
        {
            var hardcore = Date(item, "DateEarnedHardcore");
            achievements.Add(new RaAchievement(
                Int(item, "ID"), item.Str("Title") ?? "?", item.Str("Description") ?? string.Empty, Int(item, "Points"), item.Str("BadgeName") ?? string.Empty,
                item.Str("Type") ?? item.Str("type"), Int(item, "DisplayOrder"), Int(item, "NumAwarded"), Date(item, "DateEarned") ?? hardcore, hardcore));
        }

        return new RaProgress(gameId, root.Str("Title") ?? string.Empty, Int(root, "NumDistinctPlayers"), root.Str("HighestAwardKind"), achievements);
    }

    /// <summary>The player called <paramref name="name"/>; null when there's none.</summary>
    /// <exception cref="ProviderException">The key was refused, or the site couldn't be reached.</exception>
    public async Task<RaUser?> GetUserAsync(string name, CancellationToken cancellationToken)
    {
        using var json = await GetAsync("GetUserProfile", $"u={Uri.EscapeDataString(name)}", "player", cancellationToken).ConfigureAwait(false);
        return json?.RootElement.Str("User") is { } user ? new RaUser(user, json.RootElement.Str("ULID")) : null;
    }

    /// <summary>The cheapest request there is, for "Test connection": how many consoles there are.</summary>
    /// <exception cref="ProviderException">The key was refused, or the site couldn't be reached.</exception>
    public async Task<int> CountConsolesAsync(CancellationToken cancellationToken)
    {
        using var json = await GetAsync("GetConsoleIDs", "a=1&g=1", "consoles", cancellationToken).ConfigureAwait(false);
        return Items(json, "consoles").Count();
    }

    /// <summary>An achievement's badge (a PNG), its grey one when <paramref name="locked"/>; null when there's none.</summary>
    /// <exception cref="ProviderException">The site couldn't be reached.</exception>
    public async Task<byte[]?> GetBadgeAsync(string badge, bool locked, CancellationToken cancellationToken)
    {
        var (reply, kind) = await http.SendAsync(Provider, media, () => new HttpRequestMessage(HttpMethod.Get, $"{Badges}{badge}{(locked ? "_lock" : string.Empty)}.png"),
            r => ScraperHttp.ClassifyCommon(r, "refused"), "badge", cancellationToken).ConfigureAwait(false);
        return kind == ReplyKind.Ok ? reply.Body : null;
    }

    /// <summary>One request's answer; null for a 404, and for the 422 a malformed player's name gets.</summary>
    private async Task<JsonDocument?> GetAsync(string method, string query, string what, CancellationToken cancellationToken)
    {
        var (reply, kind) = await http.SendAsync(Provider, api, () => new HttpRequestMessage(HttpMethod.Get, $"{Api}{method}.php?{query}&y={Uri.EscapeDataString(key)}"),
            Classify, what, cancellationToken).ConfigureAwait(false);
        return kind == ReplyKind.Ok
            ? LenientJson.Parse(reply.Text) ?? throw new ProviderException(Provider, ProviderFailure.Rejected, $"{what}: the answer isn't JSON")
            : null;
    }

    /// <summary>
    /// Signs in as an emulator does (rcheevos' <c>login2</c>), which gives the account's token. In the request's body, so
    /// the password is in no address. Needs no web API key.
    /// </summary>
    /// <exception cref="ProviderException">The username or password is wrong, the account can't be used, or the site couldn't be reached.</exception>
    public static async Task<(string Name, string Token)> SignInAsync(ScraperHttp http, ProviderGate gate, string username, string password, CancellationToken cancellationToken)
    {
        // A refusal is an answer to read, with its reason, so 401 and 403 aren't failures here.
        var (reply, _) = await http.SendAsync(Provider, gate,
            () => new HttpRequestMessage(HttpMethod.Post, "https://retroachievements.org/dorequest.php")
            {
                Content = new FormUrlEncodedContent([new("r", "login2"), new("u", username), new("p", password)]),
            },
            r => r.Status is 401 or 403 ? Classification.Ok : ScraperHttp.ClassifyCommon(r, "refused"), "sign-in", cancellationToken).ConfigureAwait(false);
        using var json = LenientJson.Parse(reply.Text);
        if (json?.RootElement is { } root && root.Str("Success") == "true" && root.Str("Token") is { } token && root.Str("User") is { } user && IsPlain(token) && IsPlain(user))
        {
            return (user, token);
        }

        throw json?.RootElement.Str("Code") == "invalid_credentials"
            ? new ProviderException(Provider, ProviderFailure.AuthFailed, "The username or password is wrong.")
            : new ProviderException(Provider, ProviderFailure.Rejected, json?.RootElement.Str("Error") ?? "RetroAchievements' answer couldn't be read.");
    }

    /// <summary>Whether a value can go between quotes in an emulator's config as it is.</summary>
    private static bool IsPlain(string value) => value.All(c => char.IsAsciiLetterOrDigit(c) || c is '_' or '-');

    private Classification Classify(HttpReply reply)
    {
        Refused |= reply.Status is 401 or 403;
        return reply.Status == 422 ? Classification.NotFound : ScraperHttp.ClassifyCommon(reply, "RetroAchievements refused the web API key");
    }

    private static IEnumerable<JsonElement> Items(JsonDocument? json, string what) =>
        json?.RootElement is { ValueKind: JsonValueKind.Array } root
            ? root.EnumerateArray()
            : throw new ProviderException(Provider, ProviderFailure.Rejected, $"{what}: the answer isn't a list");

    private static int Int(JsonElement element, string name) => element.Num(name) is { } number and >= 0 and <= int.MaxValue ? (int)number : 0;

    /// <summary>A date as <c>2016-03-12 17:47:29</c>, in UTC.</summary>
    private static DateTimeOffset? Date(JsonElement element, string name) =>
        DateTimeOffset.TryParse(element.Str(name), CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out var date) ? date : null;

    private static string Text(int number) => number.ToString(CultureInfo.InvariantCulture);
}

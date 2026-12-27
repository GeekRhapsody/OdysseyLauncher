using System.Globalization;
using System.Text.RegularExpressions;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scanning;
using Launcher.Core.Scraping;

namespace Launcher.Core.RetroAchievements;

/// <summary>
/// A game's RetroAchievements and a profile's progress in them (A5 "RetroAchievements"): which game a ROM is, and what
/// the profile's account has earned, kept in the cache so it shows at once and offline. The launcher has one web API key,
/// and each profile only its account's name: the API gives any player's progress to any key. File, database and network
/// I/O: never on the main thread.
/// </summary>
public sealed partial class RaService : IDisposable
{
    /// <summary>The provider's id: secrets.toml's section, and manual matches' <c>scraper</c>.</summary>
    public const string Provider = "retroachievements";

    /// <summary>RetroAchievements asks for its lists to be cached: new sets come out most days, so a week misses a few.</summary>
    private static readonly TimeSpan ListAge = TimeSpan.FromDays(7);

    /// <summary>Progress this fresh isn't asked for again: going from tab to tab and back.</summary>
    private static readonly TimeSpan ProgressAge = TimeSpan.FromMinutes(1);

    private const int BadgesAtOnce = 4;

    private readonly LibraryService _library;
    private readonly Func<string?> _key;
    private readonly HttpClient _http;
    private readonly TimeProvider _clock;
    private readonly Delay _delay;
    private readonly ILog _log;
    private readonly RaCache _cache;
    private readonly ProviderGate _media;
    private readonly SemaphoreSlim _listLock = new(1, 1);
    private readonly Dictionary<int, (RaListFile List, Dictionary<string, RaGame> ByHash)> _lists = [];
    private RaClient? _client;

    /// <param name="key">Reads the web API key from secrets.toml at each use (<see cref="ProviderAccounts.RetroAchievementsKey"/>).</param>
    /// <param name="http">Tests pass one over a fake handler.</param>
    public RaService(LibraryService library, string cacheDir, Func<string?> key, HttpClient? http = null, TimeProvider? clock = null, Delay? delay = null, ILog? log = null)
    {
        ArgumentNullException.ThrowIfNull(library);
        ArgumentNullException.ThrowIfNull(cacheDir);
        ArgumentNullException.ThrowIfNull(key);
        _library = library;
        _key = key;
        _http = http ?? ScraperHttp.CreateClient();
        _clock = clock ?? TimeProvider.System;
        _delay = delay ?? ScraperHttp.RealDelay(_clock);
        _log = log ?? NullLog.Instance;
        _cache = new RaCache(Path.Combine(cacheDir, Provider), _log);
        _media = new ProviderGate(Provider, BadgesAtOnce, null, null, _clock, _delay);
    }

    public void Dispose()
    {
        _http.Dispose();
        _listLock.Dispose();
    }

    /// <summary>
    /// What <paramref name="game"/>'s tab shows for <paramref name="profile"/>, given to <paramref name="show"/> on this
    /// thread: the progress kept from last time, if any, then the answer.
    /// </summary>
    public async Task LoadAsync(GameDetails game, Profile? profile, Action<RaView> show, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(show);
        if (RaSystems.Find(game.Key.SystemId) is not { } system)
        {
            show(new RaView(RaStatus.NotSupported));
            return;
        }

        if (Client() is not { } client)
        {
            show(new RaView(RaStatus.NoKey));
            return;
        }

        if (profile?.RetroAchievements is not { } account)
        {
            show(new RaView(RaStatus.NoAccount));
            return;
        }

        RaMatch? match = null;
        RaProgressFile? kept = null;
        var user = account.Id ?? account.Name;
        try
        {
            (match, var missing) = await MatchAsync(client, system, game, cancellationToken).ConfigureAwait(false);
            if (match is null)
            {
                show(new RaView(missing));
                return;
            }

            kept = _cache.Progress(user, match.GameId);
            var fresh = kept is not null && _clock.GetUtcNow() - kept.Fetched < ProgressAge;
            if (kept is not null)
            {
                show(new RaView(RaStatus.Ready, match, kept.Progress, kept.Fetched, Updating: !fresh));
            }

            if (!fresh)
            {
                show(await FetchAsync(client, match, account.Name, user, cancellationToken).ConfigureAwait(false));
            }
        }
        catch (ProviderException e)
        {
            _log.Write(LogLevel.Warning, $"RetroAchievements: {game.Key.SystemId}/{game.Key.PathKey}: {e.Message}");
            show(kept is null
                ? new RaView(RaStatus.Failed, match, Problem: Explain(e))
                : new RaView(RaStatus.Ready, match, kept.Progress, kept.Fetched, Problem: Explain(e)));
        }
    }

    /// <summary>The player called <paramref name="name"/>, for linking a profile; null when there's none.</summary>
    /// <exception cref="ProviderException">The key was refused, or the site couldn't be reached.</exception>
    /// <exception cref="InvalidOperationException">The launcher has no key.</exception>
    public async Task<RaUser?> FindUserAsync(string name, CancellationToken cancellationToken)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(name);
        return await NeedClient().GetUserAsync(name.Trim(), cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// Signs a player in with their password, which is used once and never kept: the token it gives is what emulators
    /// play with. The caller saves the token in secrets.toml.
    /// </summary>
    /// <exception cref="ProviderException">Why it was refused (its message is for the user), or the site couldn't be reached.</exception>
    public async Task<RaSignedIn> SignInAsync(string username, string password, CancellationToken cancellationToken)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(username);
        ArgumentException.ThrowIfNullOrEmpty(password);
        var (name, token) = await RaClient.SignInAsync(Http(), new ProviderGate(Provider, 1, null, null, _clock, _delay), username.Trim(), password, cancellationToken).ConfigureAwait(false);
        RaUser? user = null;
        try
        {
            // The account's permanent id, for reading its progress; its name does without.
            user = Client() is { } client ? await client.GetUserAsync(name, cancellationToken).ConfigureAwait(false) : null;
        }
        catch (ProviderException e)
        {
            _log.Write(LogLevel.Warning, $"RetroAchievements: {name}'s id couldn't be read ({e.Message}).");
        }

        return new RaSignedIn(user ?? new RaUser(name, null), token);
    }

    /// <summary>Tries the key with one small request.</summary>
    public async Task<ConnectionTestResult> TestConnectionAsync(CancellationToken cancellationToken)
    {
        if (Client() is not { } client)
        {
            return new ConnectionTestResult(Provider, false, "Type the web API key first.");
        }

        try
        {
            var consoles = await client.CountConsolesAsync(cancellationToken).ConfigureAwait(false);
            return new ConnectionTestResult(Provider, true, string.Create(CultureInfo.InvariantCulture, $"The key works: RetroAchievements has games for {consoles} consoles."));
        }
        catch (ProviderException e)
        {
            return new ConnectionTestResult(Provider, false, Explain(e));
        }
    }

    /// <summary>The games of <paramref name="systemId"/>'s console most like <paramref name="term"/>, for choosing one by hand.</summary>
    /// <exception cref="ProviderException">The key was refused, or the site couldn't be reached.</exception>
    /// <exception cref="InvalidOperationException">The launcher has no key.</exception>
    public async Task<IReadOnlyList<RaGame>> SearchAsync(string systemId, string term, int count, CancellationToken cancellationToken)
    {
        if (RaSystems.Find(systemId) is not { } system)
        {
            return [];
        }

        var wanted = TitleMatcher.Normalise(term);
        var (list, _) = await ListAsync(NeedClient(), system.ConsoleId, cancellationToken).ConfigureAwait(false);
        return
        [
            .. list.Games
                .Select(g => (Game: g, Score: Names(g.Title).Max(n => TitleMatcher.SimilarityOfNormalised(wanted, n))))
                .OrderByDescending(g => g.Score).ThenBy(g => g.Game.Title, StringComparer.Ordinal)
                .Take(count)
                .Select(g => g.Game),
        ];
    }

    /// <summary>Remembers the game the user chose for <paramref name="game"/>; null forgets it, so it's matched again.</summary>
    public Task ChooseAsync(GameKey game, int? raGameId, CancellationToken cancellationToken) =>
        _library.WriteAsync(c =>
        {
            if (raGameId is { } id)
            {
                ScrapeStore.SaveManualMatch(c, game, Provider, id.ToString(CultureInfo.InvariantCulture), _clock.GetUtcNow().ToUnixTimeMilliseconds());
            }
            else
            {
                ScrapeStore.DeleteManualMatch(c, game, Provider);
            }

            return true;
        }, cancellationToken);

    /// <summary>An achievement's badge as the player sees it, grey until it's earned; null when it can't be had (logged).</summary>
    public async Task<byte[]?> GetBadgeAsync(RaAchievement achievement, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(achievement);
        var locked = achievement.Earned is null;
        if (Client() is not { } client || !BadgeName().IsMatch(achievement.Badge))
        {
            return null;
        }

        try
        {
            if (_cache.Badge(achievement.Badge, locked) is { } kept)
            {
                return kept;
            }

            var image = await client.GetBadgeAsync(achievement.Badge, locked, cancellationToken).ConfigureAwait(false);
            if (image is not null)
            {
                _cache.SaveBadge(achievement.Badge, locked, image);
            }

            return image;
        }
        catch (Exception e) when (e is ProviderException or IOException or UnauthorizedAccessException)
        {
            _log.Write(LogLevel.Warning, $"RetroAchievements: badge {achievement.Badge}: {e.Message}");
            return null;
        }
    }

    private async Task<RaView> FetchAsync(RaClient client, RaMatch match, string name, string user, CancellationToken cancellationToken)
    {
        var progress = await client.GetProgressAsync(user, match.GameId, cancellationToken).ConfigureAwait(false);
        if (progress is null)
        {
            return new RaView(RaStatus.Failed, match, Problem: $"RetroAchievements has no player called {name}, or no longer has this game. If the player changed their name, enter it again on their profile.");
        }

        var fetched = _clock.GetUtcNow();
        _cache.SaveProgress(user, new RaProgressFile(fetched, progress));
        return new RaView(RaStatus.Ready, match, progress, fetched);
    }

    /// <summary>
    /// The user's choice, else the ROM's hash, else (only for one that can't be hashed) RomM's match, then the title. A
    /// hash that isn't on the list ends it: that version earns nothing, so its title mustn't say otherwise.
    /// </summary>
    private async Task<(RaMatch? Match, RaStatus Missing)> MatchAsync(RaClient client, RaSystem system, GameDetails game, CancellationToken cancellationToken)
    {
        var manual = await _library.ReadAsync(c => ScrapeStore.ManualMatches(c, game.Key), cancellationToken).ConfigureAwait(false);
        if (manual.Find(m => m.Provider == Provider) is { Id: { } chosen } && int.TryParse(chosen, CultureInfo.InvariantCulture, out var id))
        {
            return (new RaMatch(id, RaMatchMethod.Manual), default);
        }

        var hash = game.Remote ? null : await HashAsync(system, game, cancellationToken).ConfigureAwait(false);
        if (hash is null && RommMatch(game) is { } romm)
        {
            return (new RaMatch(romm, RaMatchMethod.Romm), default);
        }

        var (list, byHash) = await ListAsync(client, system.ConsoleId, cancellationToken).ConfigureAwait(false);
        if (hash is not null)
        {
            return byHash.TryGetValue(hash, out var known) ? (new RaMatch(known.Id, RaMatchMethod.Hash), default) : (null, RaStatus.UnknownVersion);
        }

        return ByTitle(list.Games, game) is { } titled ? (new RaMatch(titled.Id, RaMatchMethod.Title), default) : (null, RaStatus.NotFound);
    }

    /// <summary>The ROM's hash, read once and kept until its file changes; null when it can't be hashed.</summary>
    private async Task<string?> HashAsync(RaSystem system, GameDetails game, CancellationToken cancellationToken)
    {
        if (system.Hash == RaHashKind.None)
        {
            return null;
        }

        var kept = await _library.ReadAsync(c => LibraryStore.GetRaHash(c, game.Key), cancellationToken).ConfigureAwait(false);
        try
        {
            var file = new FileInfo(game.RomPath);
            if (!file.Exists)
            {
                // Its drive may be off: what the file was is the best there is.
                return kept?.Hash;
            }

            var (size, time) = (file.Length, new DateTimeOffset(file.LastWriteTimeUtc).ToUnixTimeMilliseconds());
            if (kept is not null && kept.SizeBytes == size && kept.MtimeMs == time)
            {
                return kept.Hash;
            }

            var extensions = _library.Config.FindSystem(game.Key.SystemId)?.Extensions ?? [];
            var hash = Hash(system, game, extensions, cancellationToken);
            await _library.WriteAsync(c =>
            {
                LibraryStore.SetRaHash(c, game.Key, new RaHash(hash, size, time));
                return true;
            }, cancellationToken).ConfigureAwait(false);
            return hash;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            _log.Write(LogLevel.Warning, $"RetroAchievements: {game.Key.SystemId}/{game.Key.PathKey} couldn't be read ({e.Message}).");
            return kept?.Hash;
        }
    }

    private string? Hash(RaSystem system, GameDetails game, IReadOnlyList<string> extensions, CancellationToken cancellationToken)
    {
        try
        {
            return RaHasher.Hash(system, game.RomPath, extensions, _cache.TempDir, cancellationToken);
        }
        catch (InvalidDataException e)
        {
            _log.Write(LogLevel.Warning, $"RetroAchievements: {game.Key.SystemId}/{game.Key.PathKey}: {e.Message}.");
            return null;
        }
    }

    /// <summary>The RetroAchievements game RomM matched the ROM to, from the catalogue the last sync left.</summary>
    private int? RommMatch(GameDetails game)
    {
        var path = RommCatalogue.PathIn(_library.DataDir);
        if (game.RommId is not { } romId || _library.Config.Settings.Romm.Url is not { } server || !File.Exists(path))
        {
            return null;
        }

        using var catalogue = RommCatalogue.Open(path, server, _log);
        return catalogue.Find((int)romId)?.Rom.RaId;
    }

    /// <summary>
    /// The one game whose name is the ROM's own title or the library's, compared as scraping compares names. Exactly:
    /// "Sonic 2" is very like "Sonic 3".
    /// </summary>
    private static RaGame? ByTitle(IReadOnlyList<RaGame> games, GameDetails game)
    {
        foreach (var title in (string[])[TitleParser.Parse(LibraryStore.FileStemOf(game.RelPath)).Title, game.Title])
        {
            var wanted = TitleMatcher.Normalise(TitleMatcher.SearchTerm(title));
            var found = games.Where(g => !IsVariant(g.Title) && Names(g.Title).Contains(wanted, StringComparer.Ordinal)).Take(2).ToList();
            if (wanted.Length > 0 && found.Count == 1)
            {
                return found[0];
            }
        }

        return null;
    }

    /// <summary>A bonus set (<c>[Subset - Bonus]</c>), or a hack, homebrew or prototype (<c>~Hack~</c>): never what a title means.</summary>
    private static bool IsVariant(string title) => title.StartsWith('~') || title.Contains("[Subset", StringComparison.OrdinalIgnoreCase);

    /// <summary>A game's names, normalised: it has one for each region, as <c>Streets of Rage | Bare Knuckle</c>.</summary>
    private static IEnumerable<string> Names(string title) => title.Split('|').Select(TitleMatcher.Normalise);

    /// <summary>A console's games: this run's, else the cache's if it's recent enough, else RetroAchievements', else the cache's however old.</summary>
    private async Task<(RaListFile List, Dictionary<string, RaGame> ByHash)> ListAsync(RaClient client, int consoleId, CancellationToken cancellationToken)
    {
        await _listLock.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            if (_lists.TryGetValue(consoleId, out var held) && IsRecent(held.List))
            {
                return held;
            }

            var list = held.List ?? _cache.Games(consoleId);
            if (list is null || !IsRecent(list))
            {
                list = await RefreshAsync(client, consoleId, list, cancellationToken).ConfigureAwait(false);
            }

            var byHash = new Dictionary<string, RaGame>(StringComparer.Ordinal);
            foreach (var game in list.Games)
            {
                foreach (var hash in game.Hashes)
                {
                    byHash.TryAdd(hash, game);
                }
            }

            return _lists[consoleId] = (list, byHash);
        }
        finally
        {
            _listLock.Release();
        }
    }

    private bool IsRecent(RaListFile list) => _clock.GetUtcNow() - list.Fetched < ListAge;

    private async Task<RaListFile> RefreshAsync(RaClient client, int consoleId, RaListFile? old, CancellationToken cancellationToken)
    {
        try
        {
            var list = new RaListFile(_clock.GetUtcNow(), await client.GetGamesAsync(consoleId, cancellationToken).ConfigureAwait(false));
            _cache.SaveGames(consoleId, list);
            return list;
        }
        catch (ProviderException e) when (old is not null)
        {
            _log.Write(LogLevel.Warning, $"RetroAchievements: the list from {old.Fetched:d} is used ({e.Message}).");
            return old;
        }
    }

    /// <summary>A client with the key as it is now; null without one. A refused key's is made again, so a site's mistake doesn't last.</summary>
    private RaClient? Client()
    {
        if (_key() is not { Length: > 0 } key)
        {
            return null;
        }

        var client = Volatile.Read(ref _client);
        if (client?.Key != key || client.Refused)
        {
            client = new RaClient(key, Http(), new ProviderGate(Provider, 1, 2, null, _clock, _delay), _media);
            Volatile.Write(ref _client, client);
        }

        return client;
    }

    private ScraperHttp Http() => new(_http, _clock, _delay, new RetryPolicy(2, TimeSpan.FromSeconds(1), TimeSpan.FromSeconds(5)), _log);

    private RaClient NeedClient() => Client() ?? throw new InvalidOperationException("RetroAchievements needs the launcher's web API key.");

    /// <summary>
    /// A file's hash as RetroAchievements knows its games by, for <c>odyssey-scrape achievements</c>; null when it has
    /// none or the system isn't one it hashes.
    /// </summary>
    /// <exception cref="InvalidDataException">The archive or image can't be read.</exception>
    public static string? ReadHash(string systemId, string path, IReadOnlyList<string> extensions) =>
        RaSystems.Find(systemId) is { } system ? RaHasher.Hash(system, path, extensions, Path.GetTempPath(), CancellationToken.None) : null;

    /// <summary>A failure, for the user.</summary>
    public static string Explain(ProviderException failure)
    {
        ArgumentNullException.ThrowIfNull(failure);
        return failure.Failure == ProviderFailure.AuthFailed
            ? "RetroAchievements refused the web API key. An Admin can change it in Settings, Library, RetroAchievements."
            : $"RetroAchievements can't be reached: {failure.Message}.";
    }

    /// <summary>A badge's name is part of a file's: only letters and digits.</summary>
    [GeneratedRegex("^[A-Za-z0-9]{1,32}$", RegexOptions.CultureInvariant)]
    private static partial Regex BadgeName();
}

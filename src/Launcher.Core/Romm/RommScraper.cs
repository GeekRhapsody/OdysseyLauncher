using System.Globalization;
using System.Text.Json;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

/// <summary>
/// The RomM server as a scraping provider (A5 RomM, "Scraping"): its metadata and art for its own games, read from the
/// catalogue (no request), and its art downloaded from the server (<c>/assets/romm/resources/</c>, which needs no token).
/// A game is the server's ROM it's linked to (<c>romm_id</c>: every remote game, and a local game the sync found at the
/// same path), else a ROM of the system's platforms with the same file name, else with the same hash. Its answer carries
/// RomM's ids at ScreenScraper, IGDB, LaunchBox and SteamGridDB (<see cref="ScrapedGame.OtherIds"/>), which those
/// providers then fetch by instead of searching. Its downloads go through a client of its own, as the checks' do
/// (<see cref="RommClient.CreateHttpClient"/>: the certificate the user trusted, no redirects). Thread-safe: the
/// catalogue is read into memory once per change.
/// </summary>
public sealed class RommScraper : IScraper, IDisposable
{
    /// <summary>Where RomM's nginx serves the art, below the server's address.</summary>
    public const string AssetPrefix = "assets/romm/resources/";

    /// <summary>How many hits a title search offers.</summary>
    private const int SearchLimit = 20;

    private readonly LibraryService _library;
    private readonly ScraperHttp _shared;
    private readonly RetryPolicy _retry;
    private readonly ILog _log;
    private readonly Func<string?, HttpClient> _clients;
    private readonly ProviderGate _gate;
    private readonly object _lock = new();
    private RommIndex? _index;
    private (string? Certificate, HttpClient Client, ScraperHttp Http)? _http;

    /// <param name="shared">The scrape service's, for its clock and waits.</param>
    /// <param name="clients">Makes the client for the trusted certificate; <see cref="RommClient.CreateHttpClient"/> unless a test gives one.</param>
    public RommScraper(LibraryService library, ScraperHttp shared, RetryPolicy retry, ILog log, Func<string?, HttpClient>? clients = null)
    {
        ArgumentNullException.ThrowIfNull(library);
        ArgumentNullException.ThrowIfNull(shared);
        ArgumentNullException.ThrowIfNull(retry);
        _library = library;
        _shared = shared;
        _retry = retry;
        _log = log ?? new NullLog();
        _clients = clients ?? (certificate => RommClient.CreateHttpClient(certificate));

        // The user's own server: no rate limit, a few downloads at once.
        _gate = new ProviderGate(ScraperIds.Romm, 4, null, null, shared.Clock, shared.Delay);
    }

    public string Id => ScraperIds.Romm;

    public string DisplayName => "RomM";

    public ScraperCapabilities Capabilities => Supplies;

    /// <summary>What RomM can supply: its metadata, and every kind of art a ROM can have on the server.</summary>
    public static ScraperCapabilities Supplies { get; } = new(
        new HashSet<MetadataField>(Enum.GetValues<MetadataField>()),
        new HashSet<string>(
            [MediaKinds.Cover, MediaKinds.Back, MediaKinds.Spine, MediaKinds.Label, MediaKinds.Screenshot, MediaKinds.Logo, MediaKinds.Hero,
             MediaKinds.Video, MediaKinds.Manual],
            StringComparer.Ordinal));

    public int MaxConcurrency => _gate.MaxConcurrency;

    /// <summary>Unavailable without a server, or before its first sync (the catalogue is what it reads).</summary>
    public string? Unavailable =>
        _library.Config.Settings.Romm.Url is null ? "RomM isn't connected: Settings > Library > RomM server"
        : !File.Exists(RommCatalogue.PathIn(_library.DataDir)) ? "Sync with your RomM server first: Settings > Library > RomM server"
        : null;

    /// <summary>Only for a system a RomM platform is mapped to; until the catalogue has been read (no I/O here), every system.</summary>
    public string? Unsupported(SystemConfig system)
    {
        ArgumentNullException.ThrowIfNull(system);
        RommIndex? index;
        lock (_lock)
        {
            index = _index;
        }

        return index is null || index.BySystem.ContainsKey(system.Id) ? null : $"No RomM platform is {system.Name}";
    }

    /// <summary>Reads the catalogue into memory, if a sync changed it since.</summary>
    public Task PrepareAsync(CancellationToken cancellationToken) => Task.Run(Index, cancellationToken);

    public Task<ProviderResult> LookupAsync(ScrapeQuery query, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(query);
        var index = Index();
        return Task.FromResult(Find(index, query) is { } found && Result(index, found.Rom, found.Method) is { } result ? result : ProviderResult.NotFound);
    }

    public Task<ProviderResult> FetchAsync(string providerGameId, ScrapeQuery query, CancellationToken cancellationToken)
    {
        var index = Index();
        return Task.FromResult(
            int.TryParse(providerGameId, NumberStyles.None, CultureInfo.InvariantCulture, out var id) && index.ById.TryGetValue(id, out var rom)
                ? Result(index, rom, null) ?? ProviderResult.NotFound
                : ProviderResult.NotFound);
    }

    /// <summary>What the catalogue has, without a request: the server's own checks are on the RomM page.</summary>
    public Task<string> TestConnectionAsync(CancellationToken cancellationToken)
    {
        if (Unavailable is { } why)
        {
            throw new ProviderException(Id, ProviderFailure.AuthFailed, why);
        }

        var index = Index();
        return Task.FromResult(string.Create(CultureInfo.InvariantCulture,
            $"The RomM catalogue has {index.ById.Count:N0} games, in {index.BySystem.Count} of the launcher's systems."));
    }

    public Task<IReadOnlyList<ScrapeCandidate>> SearchAsync(string title, SystemConfig system, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(title);
        ArgumentNullException.ThrowIfNull(system);
        var term = TitleMatcher.Normalise(title);
        var index = Index();
        if (term.Length == 0 || !index.BySystem.TryGetValue(system.Id, out var roms))
        {
            return Task.FromResult<IReadOnlyList<ScrapeCandidate>>([]);
        }

        var hits = roms
            .Select(rom => (Rom: rom, Score: LaunchBoxScraper.SearchScore(term, TitleMatcher.Normalise(rom.Name ?? rom.FsName ?? string.Empty))))
            .Where(hit => hit.Score > 0.3)
            .OrderByDescending(hit => hit.Score).ThenBy(hit => hit.Rom.Id)
            .Take(SearchLimit)
            .Select(hit => Candidate(index, hit.Rom, null))
            .ToList();
        return Task.FromResult<IReadOnlyList<ScrapeCandidate>>(hits);
    }

    public Task<ScrapeCandidate?> IdentifyFileAsync(ScrapeQuery query, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(query);
        var index = Index();
        return Task.FromResult(Find(index, query) is { } found ? Candidate(index, found.Rom, found.Method) : null);
    }

    /// <summary>The hits carry their covers, so no request.</summary>
    public Task<ScrapedMedia?> SearchCoverAsync(ScrapeCandidate candidate, CancellationToken cancellationToken) =>
        Task.FromResult(candidate?.Cover);

    /// <summary>An image, video or manual from the server's assets, which nginx serves without a token.</summary>
    public async Task<byte[]> DownloadAsync(ScrapedMedia media, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(media);
        if (_library.Config.Settings.Romm.Url is not { } server || !media.Url.StartsWith(server.AbsoluteUri, StringComparison.Ordinal))
        {
            throw new ProviderException(Id, ProviderFailure.Rejected, $"{media.Kind}: the file isn't on the RomM server the launcher uses");
        }

        var timeout = media.Kind is MediaKinds.Video or MediaKinds.Manual ? ScraperHttp.LongTimeout : (TimeSpan?)null;
        var (reply, kind) = await Http().SendAsync(Id, _gate, () => new HttpRequestMessage(HttpMethod.Get, media.Url),
            reply => ScraperHttp.ClassifyCommon(reply, "RomM refused the download"), media.Kind + " download", cancellationToken, timeout).ConfigureAwait(false);
        return kind == ReplyKind.NotFound
            ? throw new ProviderException(Id, ProviderFailure.Rejected, $"{media.Kind}: the server no longer has it")
            : reply.Body;
    }

    public void Dispose()
    {
        lock (_lock)
        {
            _http?.Client.Dispose();
            _http = null;
        }
    }

    /// <summary>The client for the certificate the user trusts now, made again when that changed.</summary>
    private ScraperHttp Http()
    {
        var certificate = _library.Config.Settings.Romm.Certificate;
        lock (_lock)
        {
            if (_http is { } current && current.Certificate == certificate)
            {
                return current.Http;
            }

            _http?.Client.Dispose();
            var client = _clients(certificate);
            var http = new ScraperHttp(client, _shared.Clock, _shared.Delay, _retry, _log);
            _http = (certificate, client, http);
            return http;
        }
    }

    /// <summary>
    /// A ROM as the provider's answer, as <see cref="RommCatalogue"/> keeps it (a scrape saves it too): RomM's metadata,
    /// its art's addresses on <paramref name="server"/>, and its ids at the other providers. Pure.
    /// </summary>
    public static ScrapedGame Parse(RommRom rom, Uri server)
    {
        ArgumentNullException.ThrowIfNull(rom);
        ArgumentNullException.ThrowIfNull(server);
        var metadatum = rom.Metadatum;
        var media = new List<ScrapedMedia>();
        void Add(string kind, string? path)
        {
            if (Asset(server, path) is { } url)
            {
                media.Add(new ScrapedMedia(kind, url));
            }
        }

        // Each kind is ScreenScraper's, else LaunchBox's, as the cover is: RomM sends both blobs, the one it didn't match
        // on with every path null, so picking a blob would lose the other's art.
        void AddBoxArt(string kind, Func<RommMediaPaths, string?> path) =>
            Add(kind, (rom.SsMetadata is { } ss ? path(ss) : null) ?? (rom.LaunchboxMetadata is { } lb ? path(lb) : null));

        if (Cover(server, rom) is { } cover)
        {
            media.Add(new ScrapedMedia(MediaKinds.Cover, cover));
        }

        Add(MediaKinds.Screenshot, rom.MergedScreenshots?.FirstOrDefault());
        AddBoxArt(MediaKinds.Back, b => b.Box2dBackPath);
        AddBoxArt(MediaKinds.Spine, b => b.Box2dSidePath);
        AddBoxArt(MediaKinds.Label, b => b.PhysicalPath);
        AddBoxArt(MediaKinds.Logo, b => b.LogoPath);
        AddBoxArt(MediaKinds.Hero, b => b.FanartPath);
        Add(MediaKinds.Video, rom.PathVideo);
        Add(MediaKinds.Manual, rom.PathManual is { } manual && manual.EndsWith(".pdf", StringComparison.OrdinalIgnoreCase) ? manual : null);

        return new ScrapedGame(
            rom.Id.ToString(CultureInfo.InvariantCulture),
            Blank(rom.Name),
            Blank(rom.Summary),
            metadatum?.FirstReleaseDate is { } ms ? DateTimeOffset.FromUnixTimeMilliseconds(ms).UtcDateTime.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) : null,
            Join(metadatum?.Developers),
            Join(metadatum?.Publishers),
            Join(metadatum?.Genres),
            Blank(metadatum?.PlayerCount),
            metadatum?.AverageRating is { } rating and >= 0 and <= 100 ? rating / 100 : null,
            media)
        {
            OtherIds = OtherIds(rom),
            AgeRatings = AgeRatingsOf(rom),
        };
    }

    /// <summary>
    /// A ROM's age ratings, from its providers' blobs: IGDB's, then ScreenScraper's, then LaunchBox's ESRB, the first
    /// of each board kept. Null when it has none.
    /// </summary>
    internal static IReadOnlyList<AgeRating>? AgeRatingsOf(RommRom rom)
    {
        IEnumerable<(string?, string?)> Of(RommMediaPaths? blob) =>
            blob?.AgeRatings?.Select(r => (r.Category, r.Rating)) ?? [];

        return AgeRatings.From(Of(rom.IgdbMetadata).Concat(Of(rom.SsMetadata)).Append((AgeRatings.Esrb, rom.LaunchboxMetadata?.Esrb)));
    }

    /// <summary>A saved answer read back (a rebuild restoring scrapes): the ROM's JSON, as the catalogue keeps it; null when it doesn't read.</summary>
    public static ScrapedGame? Parse(string response, Uri? server)
    {
        ArgumentNullException.ThrowIfNull(response);
        try
        {
            return server is not null && JsonSerializer.Deserialize(response, RommJsonContext.Default.RommRom) is { } rom ? Parse(rom, server) : null;
        }
        catch (JsonException)
        {
            return null;
        }
    }

    /// <summary>RomM's ids for the game at the providers that fetch by id: a later scrape by them needs no search.</summary>
    private static Dictionary<string, string> OtherIds(RommRom rom)
    {
        var ids = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var (provider, id) in (ReadOnlySpan<(string, int?)>)[
            (ScraperIds.ScreenScraper, rom.SsId), (ScraperIds.Igdb, rom.IgdbId), (ScraperIds.LaunchBox, rom.LaunchboxId), (ScraperIds.SteamGridDb, rom.SgdbId)])
        {
            if (id is > 0)
            {
                ids[provider] = id.Value.ToString(CultureInfo.InvariantCulture);
            }
        }

        return ids;
    }

    /// <summary>
    /// An asset's address on the server: <c>merged_screenshots</c> come with the asset prefix
    /// and a <c>?ts=</c> cache-buster with a space in it, the others without the prefix (docs/romm-api.md, "Art"). Below
    /// the server's address either way, which may have a path of its own.
    /// </summary>
    private static string? Asset(Uri server, string? path)
    {
        if (string.IsNullOrWhiteSpace(path))
        {
            return null;
        }

        var relative = path.TrimStart('/');
        if (!relative.StartsWith(AssetPrefix, StringComparison.Ordinal))
        {
            relative = AssetPrefix + relative;
        }

        return Uri.TryCreate(server, relative, out var url) && url.AbsoluteUri.StartsWith(server.AbsoluteUri, StringComparison.Ordinal) ? url.AbsoluteUri : null;
    }

    /// <summary>
    /// The front cover's address: the box's front (<c>box2d_path</c>), ScreenScraper's else LaunchBox's. Never RomM's
    /// cover art (<c>path_cover_large</c>), which is whatever its <c>cover_priority</c> chose: a ROM without a box front
    /// has no cover here, so the user sees it and fixes it in RomM (the owner's choice, 2026-12-10).
    /// </summary>
    private static string? Cover(Uri server, RommRom rom) =>
        Asset(server, rom.SsMetadata?.Box2dPath) ?? Asset(server, rom.LaunchboxMetadata?.Box2dPath);

    /// <summary>The ROM the game is: its link, else a ROM of its system's platforms with its file's name, else with its file's hash.</summary>
    private static (RommRom Rom, string Method)? Find(RommIndex index, ScrapeQuery query)
    {
        if (query.RommId is { } linked && index.ById.TryGetValue((int)linked, out var rom))
        {
            return (rom, MatchMethods.Filename);
        }

        if (index.ByFile.TryGetValue((query.Game.SystemId, query.FileName.ToUpperInvariant()), out rom))
        {
            return (rom, MatchMethods.Filename);
        }

        return query.Hashes is { } hashes && index.ByHash.TryGetValue((query.Game.SystemId, hashes.Sha1.ToUpperInvariant()), out rom)
            ? (rom, MatchMethods.Hash)
            : null;
    }

    private ProviderResult? Result(RommIndex index, RommRom rom, string? method) =>
        index.Server is { } server
            ? new ProviderResult(Parse(rom, server), method, JsonSerializer.Serialize(rom, RommJsonContext.Default.RommRom))
            : null;

    private static ScrapeCandidate Candidate(RommIndex index, RommRom rom, string? method)
    {
        var year = rom.Metadatum?.FirstReleaseDate is { } ms ? DateTimeOffset.FromUnixTimeMilliseconds(ms).UtcDateTime.Year.ToString(CultureInfo.InvariantCulture) : null;
        var cover = index.Server is { } server && Cover(server, rom) is { } url ? new ScrapedMedia(MediaKinds.Cover, url) : null;
        return new ScrapeCandidate(rom.Id.ToString(CultureInfo.InvariantCulture), rom.Name ?? rom.FsName ?? $"ROM {rom.Id}", year, method, cover);
    }

    /// <summary>
    /// The catalogue in memory, read again when a sync has changed its file or the config (the platforms' systems)
    /// changed. Reads the disk: never on the main thread.
    /// </summary>
    private RommIndex Index()
    {
        var config = _library.Config;
        var path = RommCatalogue.PathIn(_library.DataDir);
        var stamp = Stamp(path);
        lock (_lock)
        {
            if (_index is { } current && current.Stamp == stamp && ReferenceEquals(current.Config, config))
            {
                return current;
            }
        }

        var index = RommIndex.Empty(config, stamp);
        if (config.Settings.Romm.Url is { } server && File.Exists(path))
        {
            using var catalogue = RommCatalogue.Open(path, server, _log);
            index = RommIndex.Build(catalogue.Read(), config, server, stamp);
        }

        lock (_lock)
        {
            _index = index;
        }

        return index;
    }

    /// <summary>When the catalogue last changed: its file's or its write-ahead log's time, whichever is later.</summary>
    private static DateTime Stamp(string path)
    {
        var wal = path + "-wal";
        var main = File.Exists(path) ? File.GetLastWriteTimeUtc(path) : DateTime.MinValue;
        return File.Exists(wal) && File.GetLastWriteTimeUtc(wal) is var log && log > main ? log : main;
    }

    private static string? Join(IReadOnlyList<string>? values) =>
        values?.Where(v => !string.IsNullOrWhiteSpace(v)).ToList() is { Count: > 0 } list ? string.Join(", ", list) : null;

    private static string? Blank(string? value) => string.IsNullOrWhiteSpace(value) ? null : value.Trim();

    /// <summary>The catalogue's ROMs by id, by system, and by system and file name or SHA-1, for the scrapes between syncs.</summary>
    private sealed record RommIndex(
        AppConfig Config, DateTime Stamp, Uri? Server, IReadOnlyDictionary<int, RommRom> ById, IReadOnlyDictionary<string, List<RommRom>> BySystem,
        IReadOnlyDictionary<(string, string), RommRom> ByFile, IReadOnlyDictionary<(string, string), RommRom> ByHash)
    {
        public static RommIndex Empty(AppConfig config, DateTime stamp) => new(config, stamp, null, new Dictionary<int, RommRom>(),
            new Dictionary<string, List<RommRom>>(), new Dictionary<(string, string), RommRom>(), new Dictionary<(string, string), RommRom>());

        public static RommIndex Build(RommSnapshot snapshot, AppConfig config, Uri server, DateTime stamp)
        {
            var mapping = RommPlatformMap.Map(snapshot.Platforms, config);
            var byId = new Dictionary<int, RommRom>();
            var bySystem = new Dictionary<string, List<RommRom>>(StringComparer.Ordinal);
            var byFile = new Dictionary<(string, string), RommRom>();
            var byHash = new Dictionary<(string, string), RommRom>();
            foreach (var rom in snapshot.Roms)
            {
                byId[rom.Id] = rom;
                if (rom.MissingFromFs || !mapping.Systems.TryGetValue(rom.PlatformId, out var system))
                {
                    continue;
                }

                if (!bySystem.TryGetValue(system.Id, out var list))
                {
                    bySystem[system.Id] = list = [];
                }

                list.Add(rom);
                if (rom.FsName is { Length: > 0 } name)
                {
                    byFile.TryAdd((system.Id, name.ToUpperInvariant()), rom);
                }

                if (rom.Sha1Hash is { Length: > 0 } sha1)
                {
                    byHash.TryAdd((system.Id, sha1.ToUpperInvariant()), rom);
                }
            }

            return new RommIndex(config, stamp, server, byId, bySystem, byFile, byHash);
        }
    }
}

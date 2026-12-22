using System.Globalization;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Scraping;
using Microsoft.Data.Sqlite;
using YamlDotNet.Core;
using YamlDotNet.Core.Events;

namespace Launcher.Core.Launching.Saves;

/// <summary>One save location of a game in Ludusavi's manifest: a path with placeholders, for an OS and a store or any.</summary>
public sealed record SavePath(string Path, string? Os, string? Store);

/// <summary>A game's entry in Ludusavi's manifest, its save locations only (A5 Profiles, "PC games").</summary>
/// <param name="SteamCloud">The manifest says Steam Cloud keeps its saves (<c>cloud: steam</c>).</param>
/// <param name="Registry">It also keeps saves in the Windows registry, which isn't swapped.</param>
/// <param name="InstallDirs">The folder names it installs to (<c>installDir</c>), for <c>&lt;game&gt;</c> and <c>&lt;base&gt;</c>.</param>
public sealed record SaveEntry(string Title, bool SteamCloud, bool Registry, IReadOnlyList<string> InstallDirs, IReadOnlyList<SavePath> Paths)
{
    /// <summary>
    /// Its programs in its install folder (<c>launch</c>'s <c>&lt;base&gt;/...</c> paths, '/'-separated, without
    /// <c>&lt;base&gt;/</c>), for finding that folder from a shortcut's target whatever it's named.
    /// </summary>
    public IReadOnlyList<string> Launches { get; init; } = [];
}

/// <summary>A title in the manifest, for matching a game to its entry.</summary>
public sealed record SaveTitle(string Title, string Norm);

/// <summary>The local copy's state: when it was last checked, and its games.</summary>
public sealed record SaveManifestInfo(DateTimeOffset Checked, int Games);

/// <summary>
/// The local copy of Ludusavi's manifest (A5 Profiles, "PC games"): where about 19,000 PC games keep their saves,
/// compiled from PCGamingWiki. Downloaded as LaunchBox's database is (<see cref="DumpDownload"/>: a week between
/// checks, a conditional request), read as a YAML stream into an SQLite index, <c>ludusavi.db</c>, which replaces the
/// old one with one move. Only locations tagged <c>save</c> are kept. Every member does file I/O: never on the main thread.
/// </summary>
public sealed class SaveManifest : IDisposable
{
    public const string ManifestUrl = "https://raw.githubusercontent.com/mtkennerly/ludusavi-manifest/refs/heads/data/data/manifest.yaml";

    public const string FileName = "ludusavi.db";

    /// <summary>The id in logs and failures.</summary>
    public const string ProviderId = "ludusavi";

    /// <summary>The index's tables' version: an index of another one counts as none.</summary>
    public const int SchemaVersion = 2;

    public static readonly TimeSpan CheckInterval = TimeSpan.FromDays(7);

    /// <summary>Far deeper than the manifest nests (under ten levels); a deeper file is refused, as it could overflow the stack.</summary>
    private const int MaxDepth = 100;

    private static readonly DumpSource Source = new(ProviderId, "Ludusavi's manifest", "GitHub", ManifestUrl);

    private readonly string _folder;
    private readonly string _path;
    private readonly HttpClient _client;
    private readonly TimeProvider _clock;
    private readonly Delay _delay;
    private readonly ILog _log;
    private readonly ReaderWriterLockSlim _swap = new();
    private readonly SemaphoreSlim _updating = new(1, 1);
    private IReadOnlyList<SaveTitle>? _titles;

    /// <param name="folder">Where the index lives (<c>CacheDir/ludusavi</c>).</param>
    /// <param name="handler">Null uses the network (tests pass a fake).</param>
    /// <param name="delay">Null waits for real.</param>
    public SaveManifest(string folder, HttpMessageHandler? handler, TimeProvider clock, Delay? delay, ILog? log)
    {
        ArgumentNullException.ThrowIfNull(folder);
        ArgumentNullException.ThrowIfNull(clock);
        _folder = folder;
        _path = Path.Combine(folder, FileName);
        _client = ScraperHttp.CreateClient(handler);
        _clock = clock;
        _delay = delay ?? ScraperHttp.RealDelay(clock);
        _log = log ?? NullLog.Instance;
    }

    /// <summary>The copy's state; null when there's none (or one of another schema).</summary>
    public SaveManifestInfo? Info => Read(connection =>
    {
        var meta = Meta(connection);
        return meta.GetValueOrDefault("schema") == SchemaVersion.ToString(CultureInfo.InvariantCulture)
            && DateTimeOffset.TryParse(meta.GetValueOrDefault("checked"), CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out var checkedAt)
            ? new SaveManifestInfo(checkedAt, int.Parse(meta.GetValueOrDefault("games") ?? "0", CultureInfo.InvariantCulture))
            : null;
    }, null);

    /// <summary>There's no copy, or GitHub hasn't been asked for a newer one in <see cref="CheckInterval"/>.</summary>
    public bool NeedsCheck => Info is not { } info || _clock.GetUtcNow() - info.Checked >= CheckInterval;

    /// <summary>
    /// Brings the copy up to date: downloads and indexes the manifest when there's none, or when GitHub has a newer one
    /// (asked only when <paramref name="force"/> or <see cref="NeedsCheck"/>). One update runs at a time; a second waits.
    /// Returns whether the copy changed.
    /// </summary>
    /// <param name="progress">The download's megabytes, then the indexing's games.</param>
    /// <exception cref="ProviderException">The download or the index failed; the old copy, if any, is kept.</exception>
    public async Task<bool> UpdateAsync(bool force, IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        await _updating.WaitAsync(cancellationToken).ConfigureAwait(false);
        var part = Path.Combine(_folder, "manifest.yaml.part");
        var temp = _path + ".tmp";
        try
        {
            if (!force && !NeedsCheck)
            {
                return false;
            }

            Directory.CreateDirectory(_folder);
            var current = Info is null ? null : Read(connection => Meta(connection).GetValueOrDefault("etag"), null);
            var download = await DumpDownload.RunAsync(_client, Source, part, current, null, _delay, _log,
                (done, total) => progress?.Report(new JobProgress("Downloading", (int)(done / 1048576), (int)(total / 1048576))), cancellationToken).ConfigureAwait(false);
            if (download.NotModified)
            {
                MarkChecked();
                _log.Write(LogLevel.Info, $"{ProviderId}: the manifest is up to date");
                return false;
            }

            var games = await Task.Run(() => BuildIndex(part, temp, download.ETag, progress, cancellationToken), cancellationToken).ConfigureAwait(false);
            _swap.EnterWriteLock();
            try
            {
                File.Move(temp, _path, overwrite: true);
                _titles = null;
            }
            finally
            {
                _swap.ExitWriteLock();
            }

            _log.Write(LogLevel.Info, string.Create(CultureInfo.InvariantCulture, $"{ProviderId}: indexed {games:N0} games"));
            return true;
        }
        catch (Exception e) when (e is YamlException or SqliteException or IOException or InvalidDataException)
        {
            throw new ProviderException(ProviderId, ProviderFailure.Transient, "Ludusavi's manifest couldn't be read: " + e.Message, inner: e);
        }
        finally
        {
            TryDelete(part);
            TryDelete(temp);
            _updating.Release();
        }
    }

    /// <summary>The entry whose Steam id (or one of its other Steam ids) is <paramref name="appId"/>.</summary>
    public SaveEntry? FindBySteamId(uint appId) => Read(connection =>
    {
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT g.title FROM steam_ids s JOIN games g ON g.id = s.game_id WHERE s.steam_id = $id ORDER BY g.id LIMIT 1";
        command.Parameters.AddWithValue("$id", (long)appId);
        return command.ExecuteScalar() is string title ? Load(connection, title, 0) : null;
    }, null);

    /// <summary>The entry of <paramref name="title"/> (an alias's, its game's), or null.</summary>
    public SaveEntry? Find(string title)
    {
        ArgumentNullException.ThrowIfNull(title);
        return Read(connection => Load(connection, title, 0), null);
    }

    /// <summary>Every title, normalised for matching; kept in memory until the copy changes.</summary>
    public IReadOnlyList<SaveTitle> Titles()
    {
        if (Volatile.Read(ref _titles) is { } titles)
        {
            return titles;
        }

        var read = Read<IReadOnlyList<SaveTitle>>(connection =>
        {
            using var command = connection.CreateCommand();
            command.CommandText = "SELECT title, norm FROM games ORDER BY id";
            using var reader = command.ExecuteReader();
            var list = new List<SaveTitle>();
            while (reader.Read())
            {
                list.Add(new SaveTitle(reader.GetString(0), reader.GetString(1)));
            }

            return list;
        }, []);
        if (read.Count > 0)
        {
            Volatile.Write(ref _titles, read);
        }

        return read;
    }

    public void Dispose()
    {
        _client.Dispose();
        _swap.Dispose();
        _updating.Dispose();
    }

    /// <summary>An entry by its title, following <c>alias</c> (twice at most: the manifest never chains them).</summary>
    private static SaveEntry? Load(SqliteConnection connection, string title, int depth)
    {
        long id;
        string? alias;
        bool cloud;
        bool registry;
        using (var command = connection.CreateCommand())
        {
            command.CommandText = "SELECT id, alias, cloud_steam, registry FROM games WHERE title = $title";
            command.Parameters.AddWithValue("$title", title);
            using var reader = command.ExecuteReader();
            if (!reader.Read())
            {
                return null;
            }

            (id, alias, cloud, registry) = (reader.GetInt64(0), reader.IsDBNull(1) ? null : reader.GetString(1), reader.GetInt64(2) != 0, reader.GetInt64(3) != 0);
        }

        if (alias is not null)
        {
            return depth < 2 ? Load(connection, alias, depth + 1) : null;
        }

        var dirs = new List<string>();
        using (var command = connection.CreateCommand())
        {
            command.CommandText = "SELECT dir FROM install_dirs WHERE game_id = $id ORDER BY rowid";
            command.Parameters.AddWithValue("$id", id);
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                dirs.Add(reader.GetString(0));
            }
        }

        var paths = new List<SavePath>();
        using (var command = connection.CreateCommand())
        {
            command.CommandText = "SELECT path, os, store FROM paths WHERE game_id = $id ORDER BY rowid";
            command.Parameters.AddWithValue("$id", id);
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                paths.Add(new SavePath(reader.GetString(0), reader.IsDBNull(1) ? null : reader.GetString(1), reader.IsDBNull(2) ? null : reader.GetString(2)));
            }
        }

        var launches = new List<string>();
        using (var command = connection.CreateCommand())
        {
            command.CommandText = "SELECT path FROM launches WHERE game_id = $id ORDER BY rowid";
            command.Parameters.AddWithValue("$id", id);
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                launches.Add(reader.GetString(0));
            }
        }

        return new SaveEntry(title, cloud, registry, dirs, paths) { Launches = launches };
    }

    /// <summary>Reads the YAML into the index at <paramref name="temp"/>; returns the games indexed.</summary>
    internal static int BuildIndex(string yaml, string temp, string? etag, DateTimeOffset now, IProgress<JobProgress>? progress, CancellationToken token)
    {
        TryDelete(temp);
        using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = temp, Mode = SqliteOpenMode.ReadWriteCreate, Pooling = false }.ToString());
        connection.Open();
        Execute(connection, null, """
            PRAGMA journal_mode = OFF; PRAGMA synchronous = OFF;
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT) WITHOUT ROWID;
            CREATE TABLE games (id INTEGER PRIMARY KEY, title TEXT NOT NULL UNIQUE, norm TEXT NOT NULL, alias TEXT,
                                cloud_steam INTEGER NOT NULL, registry INTEGER NOT NULL);
            CREATE TABLE steam_ids (steam_id INTEGER NOT NULL, game_id INTEGER NOT NULL);
            CREATE TABLE install_dirs (game_id INTEGER NOT NULL, dir TEXT NOT NULL);
            CREATE TABLE paths (game_id INTEGER NOT NULL, path TEXT NOT NULL, os TEXT, store TEXT);
            CREATE TABLE launches (game_id INTEGER NOT NULL, path TEXT NOT NULL);
            """);
        var games = 0;
        using (var transaction = connection.BeginTransaction())
        {
            var writer = new IndexWriter(connection, transaction);
            using var stream = File.OpenText(yaml);
            var parser = new Parser(stream);
            parser.Consume<StreamStart>();
            if (parser.TryConsume<DocumentStart>(out _) && parser.TryConsume<MappingStart>(out _))
            {
                while (!parser.TryConsume<MappingEnd>(out _))
                {
                    token.ThrowIfCancellationRequested();
                    var title = parser.Consume<Scalar>().Value;
                    if (ReadNode(parser, 1) is Dictionary<string, object?> game)
                    {
                        writer.Add(++games, title, game);
                    }

                    if (games % 1000 == 0)
                    {
                        progress?.Report(new JobProgress("Indexing", games, 0));
                    }
                }
            }

            foreach (var (key, value) in (ReadOnlySpan<(string, string?)>)[
                ("schema", SchemaVersion.ToString(CultureInfo.InvariantCulture)), ("etag", etag),
                ("checked", now.ToString("O", CultureInfo.InvariantCulture)), ("games", games.ToString(CultureInfo.InvariantCulture))])
            {
                Execute(connection, transaction, "INSERT INTO meta VALUES ($p0, $p1)", key, value);
            }

            Execute(connection, transaction, """
                CREATE INDEX steam_ids_id ON steam_ids (steam_id);
                CREATE INDEX install_dirs_game ON install_dirs (game_id);
                CREATE INDEX paths_game ON paths (game_id);
                CREATE INDEX launches_game ON launches (game_id);
                """);
            transaction.Commit();
        }

        return games;
    }

    private int BuildIndex(string yaml, string temp, string? etag, IProgress<JobProgress>? progress, CancellationToken token) =>
        BuildIndex(yaml, temp, etag, _clock.GetUtcNow(), progress, token);

    /// <summary>A YAML node as plain values: a scalar's text, a list, or a map by key (anchors and tags ignored).</summary>
    /// <exception cref="InvalidDataException">It nests deeper than <see cref="MaxDepth"/>.</exception>
    private static object? ReadNode(IParser parser, int depth)
    {
        if (depth > MaxDepth)
        {
            throw new InvalidDataException(string.Create(CultureInfo.InvariantCulture, $"it nests more than {MaxDepth} levels deep"));
        }

        if (parser.TryConsume<Scalar>(out var scalar))
        {
            return scalar.Value;
        }

        if (parser.TryConsume<SequenceStart>(out _))
        {
            var list = new List<object?>();
            while (!parser.TryConsume<SequenceEnd>(out _))
            {
                list.Add(ReadNode(parser, depth + 1));
            }

            return list;
        }

        if (parser.TryConsume<MappingStart>(out _))
        {
            var map = new Dictionary<string, object?>(StringComparer.Ordinal);
            while (!parser.TryConsume<MappingEnd>(out _))
            {
                var key = ReadNode(parser, depth + 1) as string ?? string.Empty;
                map[key] = ReadNode(parser, depth + 1);
            }

            return map;
        }

        parser.MoveNext();
        return null;
    }

    /// <summary>Writes one game's rows: its save paths (one for each <c>when</c>), Steam ids, install folders and flags.</summary>
    private sealed class IndexWriter(SqliteConnection connection, SqliteTransaction transaction)
    {
        public void Add(long id, string title, Dictionary<string, object?> game)
        {
            var cloud = game.GetValueOrDefault("cloud") is Dictionary<string, object?> stores && stores.GetValueOrDefault("steam") is "true";
            var registry = game.GetValueOrDefault("registry") is Dictionary<string, object?> keys && keys.Values.Any(IsSave);
            Execute(connection, transaction, "INSERT OR IGNORE INTO games VALUES ($p0, $p1, $p2, $p3, $p4, $p5)",
                id, title, TitleMatcher.Normalise(title), game.GetValueOrDefault("alias") as string, cloud ? 1L : 0L, registry ? 1L : 0L);
            foreach (var steamId in SteamIds(game))
            {
                Execute(connection, transaction, "INSERT INTO steam_ids VALUES ($p0, $p1)", steamId, id);
            }

            if (game.GetValueOrDefault("installDir") is Dictionary<string, object?> dirs)
            {
                foreach (var dir in dirs.Keys)
                {
                    Execute(connection, transaction, "INSERT INTO install_dirs VALUES ($p0, $p1)", id, dir);
                }
            }

            // A program in the install folder, named plainly (no other placeholder or glob), says where that folder is.
            if (game.GetValueOrDefault("launch") is Dictionary<string, object?> launches)
            {
                foreach (var program in launches.Keys)
                {
                    if (program.StartsWith("<base>/", StringComparison.Ordinal) && program.IndexOfAny(['<', '*', '?', '['], 7) < 0)
                    {
                        Execute(connection, transaction, "INSERT INTO launches VALUES ($p0, $p1)", id, program[7..]);
                    }
                }
            }

            if (game.GetValueOrDefault("files") is not Dictionary<string, object?> files)
            {
                return;
            }

            foreach (var (path, value) in files)
            {
                if (!IsSave(value))
                {
                    continue;
                }

                var when = (value as Dictionary<string, object?>)?.GetValueOrDefault("when") as List<object?>;
                foreach (var constraint in when is { Count: > 0 } ? when : [null])
                {
                    var c = constraint as Dictionary<string, object?>;
                    Execute(connection, transaction, "INSERT INTO paths VALUES ($p0, $p1, $p2, $p3)",
                        id, path, c?.GetValueOrDefault("os") as string, c?.GetValueOrDefault("store") as string);
                }
            }
        }

        private static bool IsSave(object? location) =>
            (location as Dictionary<string, object?>)?.GetValueOrDefault("tags") is List<object?> tags && tags.Contains("save");

        private static IEnumerable<long> SteamIds(Dictionary<string, object?> game)
        {
            if ((game.GetValueOrDefault("steam") as Dictionary<string, object?>)?.GetValueOrDefault("id") is string id
                && long.TryParse(id, CultureInfo.InvariantCulture, out var steam))
            {
                yield return steam;
            }

            if ((game.GetValueOrDefault("id") as Dictionary<string, object?>)?.GetValueOrDefault("steamExtra") is List<object?> extra)
            {
                foreach (var other in extra)
                {
                    if (other is string text && long.TryParse(text, CultureInfo.InvariantCulture, out var value))
                    {
                        yield return value;
                    }
                }
            }
        }
    }

    private static Dictionary<string, string> Meta(SqliteConnection connection)
    {
        var meta = new Dictionary<string, string>(StringComparer.Ordinal);
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT key, value FROM meta";
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            if (!reader.IsDBNull(1))
            {
                meta[reader.GetString(0)] = reader.GetString(1);
            }
        }

        return meta;
    }

    private void MarkChecked()
    {
        _swap.EnterReadLock();
        try
        {
            using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = _path, Mode = SqliteOpenMode.ReadWrite, Pooling = false }.ToString());
            connection.Open();
            Execute(connection, null, "INSERT OR REPLACE INTO meta VALUES ('checked', $p0)", _clock.GetUtcNow().ToString("O", CultureInfo.InvariantCulture));
        }
        finally
        {
            _swap.ExitReadLock();
        }
    }

    /// <summary>Runs a query on the copy, which isn't swapped meanwhile; <paramref name="missing"/> when there's none or it can't be read.</summary>
    private T Read<T>(Func<SqliteConnection, T> read, T missing)
    {
        _swap.EnterReadLock();
        try
        {
            if (!File.Exists(_path))
            {
                return missing;
            }

            using var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = _path, Mode = SqliteOpenMode.ReadOnly, Pooling = false }.ToString());
            connection.Open();
            return read(connection);
        }
        catch (SqliteException e)
        {
            _log.Write(LogLevel.Warning, $"{ProviderId}: the local copy couldn't be read ({e.Message}); it's downloaded again at the next check");
            return missing;
        }
        finally
        {
            _swap.ExitReadLock();
        }
    }

    private static void Execute(SqliteConnection connection, SqliteTransaction? transaction, string sql, params object?[] values)
    {
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = sql;
        for (var i = 0; i < values.Length; i++)
        {
            command.Parameters.AddWithValue("$p" + i.ToString(CultureInfo.InvariantCulture), values[i] ?? DBNull.Value);
        }

        command.ExecuteNonQuery();
    }

    private static void TryDelete(string path)
    {
        try
        {
            File.Delete(path);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // Left for the next update, which overwrites it.
        }
    }
}

using System.Globalization;
using System.Text.Json;
using Launcher.Core.Data;
using Launcher.Core.Diagnostics;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Romm;

/// <summary>What the catalogue holds: the server's platforms and ROMs as of the last sync.</summary>
public sealed record RommSnapshot(IReadOnlyList<RommPlatform> Platforms, IReadOnlyList<RommRom> Roms)
{
    public static readonly RommSnapshot Empty = new([], []);
}

/// <summary>
/// The RomM server's catalogue, mirrored in <c>DataDir/romm/catalogue.db</c> (A5 RomM): each platform and ROM as RomM
/// last gave it (only the fields the launcher reads), so the library can be rebuilt, and a sync asks only for what
/// changed. In DataDir, not CacheDir: making it again needs the network. It has no migrations: a file of another
/// <see cref="SchemaVersion"/>, or another server's, is emptied, and the next sync fills it. Not thread-safe: one sync
/// at a time.
/// </summary>
public sealed class RommCatalogue : IDisposable
{
    public const int SchemaVersion = 1;

    /// <summary>
    /// Which of RomM's fields its ROMs hold. A catalogue written with an older set isn't emptied (the library keeps its
    /// remote games meanwhile): its next sync fetches every ROM again (<see cref="Newest"/>). 2: the box's front,
    /// <c>box2d_path</c> (2026-12-10). 3: <c>title_id</c> (2026-12-19). 4: the providers' age ratings (2026-12-20).
    /// 5: <c>save_target</c> (2026-12-20, R7: a Wii game's save category). 6: <c>ra_id</c> (2026-12-27).
    /// </summary>
    public const int RomFields = 6;

    private readonly SqliteConnection _connection;
    private readonly ILog _log;

    private RommCatalogue(SqliteConnection connection, ILog log)
    {
        _connection = connection;
        _log = log;
    }

    /// <summary>The catalogue's file in <paramref name="dataDir"/>.</summary>
    public static string PathIn(string dataDir)
    {
        ArgumentNullException.ThrowIfNull(dataDir);
        return Path.Combine(dataDir, "romm", "catalogue.db");
    }

    /// <summary>Opens (or makes) the catalogue of <paramref name="server"/>. Does file I/O: never on the main thread.</summary>
    public static RommCatalogue Open(string path, Uri server, ILog? log = null)
    {
        ArgumentNullException.ThrowIfNull(path);
        ArgumentNullException.ThrowIfNull(server);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        var connection = Sqlite.Open(path);
        try
        {
            MigrationRunner.Execute(connection, """
                CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
                CREATE TABLE IF NOT EXISTS platforms (id INTEGER PRIMARY KEY, json TEXT NOT NULL) STRICT;
                CREATE TABLE IF NOT EXISTS roms (id INTEGER PRIMARY KEY, updated_at TEXT, json TEXT NOT NULL) STRICT;
                """);
            var catalogue = new RommCatalogue(connection, log ?? new NullLog());
            var schema = SchemaVersion.ToString(CultureInfo.InvariantCulture);
            if (catalogue.Meta("schema") != schema || catalogue.Meta("server") != server.AbsoluteUri)
            {
                catalogue.Reset(schema, server.AbsoluteUri);
            }

            return catalogue;
        }
        catch
        {
            connection.Dispose();
            throw;
        }
    }

    /// <summary>Every platform and ROM the catalogue has. A row that no longer reads is deleted and logged, so the next sync fetches it again.</summary>
    public RommSnapshot Read() =>
        new(ReadAll("platforms", RommJsonContext.Default.RommPlatform),
            ReadAll("roms", RommJsonContext.Default.RommRom));

    /// <summary>
    /// Every platform, and the ROMs of only those <paramref name="platforms"/> picks from them: a lookup on a system's
    /// platforms without reading every ROM (R3: a PC game's entry, before its launch). An unreadable ROM is left out, and logged.
    /// </summary>
    public RommSnapshot ReadOn(Func<IReadOnlyList<RommPlatform>, IEnumerable<int>> platforms)
    {
        ArgumentNullException.ThrowIfNull(platforms);
        var all = ReadAll("platforms", RommJsonContext.Default.RommPlatform);
        var roms = new List<RommRom>();
        using var command = _connection.CreateCommand();
        command.CommandText = "SELECT id, json FROM roms WHERE json_extract(json, '$.platform_id') IN (SELECT value FROM json_each($ids)) ORDER BY id";
        command.Parameters.AddWithValue("$ids", "[" + string.Join(',', platforms(all).Select(id => id.ToString(CultureInfo.InvariantCulture))) + "]");
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            try
            {
                roms.Add(JsonSerializer.Deserialize(reader.GetString(1), RommJsonContext.Default.RommRom) ?? throw new JsonException("null"));
            }
            catch (JsonException e)
            {
                _log.Write(LogLevel.Warning, $"RomM catalogue: ROM {reader.GetInt64(0)} couldn't be read ({e.Message}).");
            }
        }

        return new RommSnapshot(all, roms);
    }

    /// <summary>One ROM and its platform, as the last sync left them; null when the catalogue has either no longer (or can't read it).</summary>
    public (RommRom Rom, RommPlatform Platform)? Find(int romId)
    {
        using var command = _connection.CreateCommand();
        command.CommandText = """
            SELECT r.json, p.json FROM roms r JOIN platforms p ON p.id = json_extract(r.json, '$.platform_id') WHERE r.id = $id
            """;
        command.Parameters.AddWithValue("$id", romId);
        using var reader = command.ExecuteReader();
        if (!reader.Read())
        {
            return null;
        }

        try
        {
            var rom = JsonSerializer.Deserialize(reader.GetString(0), RommJsonContext.Default.RommRom);
            var platform = JsonSerializer.Deserialize(reader.GetString(1), RommJsonContext.Default.RommPlatform);
            return rom is null || platform is null ? null : (rom, platform);
        }
        catch (JsonException e)
        {
            _log.Write(LogLevel.Warning, $"RomM catalogue: ROM {romId} couldn't be read ({e.Message}).");
            return null;
        }
    }

    /// <summary>The ids of the ROMs the catalogue has.</summary>
    public HashSet<int> RomIds()
    {
        using var command = _connection.CreateCommand();
        command.CommandText = "SELECT id FROM roms";
        using var reader = command.ExecuteReader();
        var ids = new HashSet<int>();
        while (reader.Read())
        {
            ids.Add(reader.GetInt32(0));
        }

        return ids;
    }

    /// <summary>
    /// The newest <c>updated_at</c> of its ROMs (ISO 8601, which RomM writes in UTC, so they sort as text); null when it
    /// has none, or they were written with fewer fields than <see cref="RomFields"/>.
    /// </summary>
    public string? Newest()
    {
        if (Meta("fields") != RomFields.ToString(CultureInfo.InvariantCulture))
        {
            return null;
        }

        using var command = _connection.CreateCommand();
        command.CommandText = "SELECT MAX(updated_at) FROM roms";
        return command.ExecuteScalar() as string;
    }

    /// <summary>
    /// Writes a sync in one transaction: the platforms replace the old ones, <paramref name="roms"/> replace those of
    /// their ids, and <paramref name="removed"/> go.
    /// </summary>
    public void Write(IReadOnlyList<RommPlatform> platforms, IReadOnlyList<RommRom> roms, IReadOnlyCollection<int> removed)
    {
        ArgumentNullException.ThrowIfNull(platforms);
        ArgumentNullException.ThrowIfNull(roms);
        ArgumentNullException.ThrowIfNull(removed);
        using var transaction = _connection.BeginTransaction();
        using (var clear = _connection.CreateCommand())
        {
            clear.Transaction = transaction;
            clear.CommandText = "DELETE FROM platforms";
            clear.ExecuteNonQuery();
        }

        using (var insert = _connection.CreateCommand())
        {
            insert.Transaction = transaction;
            insert.CommandText = "INSERT INTO platforms (id, json) VALUES ($id, $json)";
            var id = insert.Parameters.Add("$id", SqliteType.Integer);
            var json = insert.Parameters.Add("$json", SqliteType.Text);
            foreach (var platform in platforms)
            {
                id.Value = platform.Id;
                json.Value = JsonSerializer.Serialize(platform, RommJsonContext.Default.RommPlatform);
                insert.ExecuteNonQuery();
            }
        }

        using (var upsert = _connection.CreateCommand())
        {
            upsert.Transaction = transaction;
            upsert.CommandText = "INSERT OR REPLACE INTO roms (id, updated_at, json) VALUES ($id, $updated, $json)";
            var id = upsert.Parameters.Add("$id", SqliteType.Integer);
            var updated = upsert.Parameters.Add("$updated", SqliteType.Text);
            var json = upsert.Parameters.Add("$json", SqliteType.Text);
            foreach (var rom in roms)
            {
                id.Value = rom.Id;
                updated.Value = (object?)rom.UpdatedAt ?? DBNull.Value;
                json.Value = JsonSerializer.Serialize(rom, RommJsonContext.Default.RommRom);
                upsert.ExecuteNonQuery();
            }
        }

        using (var delete = _connection.CreateCommand())
        {
            delete.Transaction = transaction;
            delete.CommandText = "DELETE FROM roms WHERE id = $id";
            var id = delete.Parameters.Add("$id", SqliteType.Integer);
            foreach (var gone in removed)
            {
                id.Value = gone;
                delete.ExecuteNonQuery();
            }
        }

        using (var fields = _connection.CreateCommand())
        {
            fields.Transaction = transaction;
            fields.CommandText = "INSERT OR REPLACE INTO meta (key, value) VALUES ('fields', $fields)";
            fields.Parameters.AddWithValue("$fields", RomFields.ToString(CultureInfo.InvariantCulture));
            fields.ExecuteNonQuery();
        }

        transaction.Commit();
    }

    public void Dispose() => _connection.Dispose();

    private List<T> ReadAll<T>(string table, System.Text.Json.Serialization.Metadata.JsonTypeInfo<T> type)
    {
        var items = new List<T>();
        var unreadable = new List<long>();
        using (var command = _connection.CreateCommand())
        {
            command.CommandText = $"SELECT id, json FROM {table} ORDER BY id";
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                try
                {
                    items.Add(JsonSerializer.Deserialize(reader.GetString(1), type) ?? throw new JsonException("null"));
                }
                catch (JsonException)
                {
                    unreadable.Add(reader.GetInt64(0));
                }
            }
        }

        if (unreadable.Count > 0)
        {
            // Written by this class from the same types, so only a damaged file gets here.
            _log.Write(LogLevel.Warning, $"RomM catalogue: {unreadable.Count} of its {table} couldn't be read, so they were dropped; the next sync fetches them again.");
            using var delete = _connection.CreateCommand();
            delete.CommandText = $"DELETE FROM {table} WHERE id = $id";
            var id = delete.Parameters.Add("$id", SqliteType.Integer);
            foreach (var bad in unreadable)
            {
                id.Value = bad;
                delete.ExecuteNonQuery();
            }
        }

        return items;
    }

    private string? Meta(string key)
    {
        using var command = _connection.CreateCommand();
        command.CommandText = "SELECT value FROM meta WHERE key = $key";
        command.Parameters.AddWithValue("$key", key);
        return command.ExecuteScalar() as string;
    }

    private void Reset(string schema, string server)
    {
        using var transaction = _connection.BeginTransaction();
        using var command = _connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = """
            DELETE FROM platforms; DELETE FROM roms; DELETE FROM meta;
            INSERT INTO meta (key, value) VALUES ('schema', $schema), ('server', $server);
            """;
        command.Parameters.AddWithValue("$schema", schema);
        command.Parameters.AddWithValue("$server", server);
        command.ExecuteNonQuery();
        transaction.Commit();
    }
}

using Launcher.Core.Config;
using Launcher.Core.Scanning;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

// A RomM server's games in the library (2026-12-08, A5 RomM): remote rows, written from the catalogue by a sync and
// by a rebuild. Scans keep them (ApplyOne); only this replaces or deletes them.
internal static partial class LibraryStore
{
    /// <param name="RommMetadata">Its <c>metadata</c> row is RomM's own, not a scrape's.</param>
    /// <param name="AgeRatingsText">Its <c>metadata.age_ratings</c>.</param>
    private sealed record Row(
        long GameId, string RelPath, bool Remote, long? RommId, long DirId, long SizeBytes, long MtimeMs, string? Region, bool RommMetadata,
        string? AgeRatingsText);

    /// <summary>
    /// Makes each of <paramref name="systems"/>' remote rows <paramref name="games"/>' (theirs only), in one
    /// transaction: a game a local one already is (the same <c>path_key</c>, or for a folder ROM a file inside it) links
    /// that local game (<c>romm_id</c>) instead of having a row; a remote row of another game goes; every remote row is
    /// in the folder a download would go to, and a system whose <c>show_remote</c> is off has none (its local games are
    /// still linked). A local game no ROM is any more loses its link. Remote games get RomM's
    /// title and metadata (source <c>romm</c>), never over another provider's.
    /// </summary>
    public static RemoteApplyResult ApplyRemote(SqliteConnection connection, IReadOnlyList<SystemConfig> systems, IReadOnlyList<RemoteGame> games)
    {
        var bySystem = games.GroupBy(g => g.SystemId, StringComparer.Ordinal).ToDictionary(g => g.Key, g => g.ToList(), StringComparer.Ordinal);
        int added = 0, updated = 0, removed = 0, linked = 0;
        var changed = new List<GameKey>();
        var written = new List<GameKey>();
        using var transaction = connection.BeginTransaction();
        foreach (var system in systems)
        {
            var wanted = bySystem.TryGetValue(system.Id, out var list) ? list : [];
            var rows = LoadRows(connection, transaction, system.Id);
            if (wanted.Count == 0 && !rows.Values.Any(r => r.Remote || r.RommId is not null))
            {
                continue;
            }

            var counts = ApplySystem(connection, transaction, system, wanted, rows, changed, written);
            (added, updated, removed, linked) = (added + counts.Added, updated + counts.Updated, removed + counts.Removed, linked + counts.Linked);
        }

        transaction.Commit();
        return new RemoteApplyResult(added, updated, removed, linked, changed, written);
    }

    private static (int Added, int Updated, int Removed, int Linked) ApplySystem(
        SqliteConnection connection, SqliteTransaction transaction, SystemConfig system, List<RemoteGame> wanted,
        Dictionary<string, Row> rows, List<GameKey> changed, List<GameKey> written)
    {
        Execute(connection, transaction, "INSERT INTO systems (system_id) VALUES ($system) ON CONFLICT DO NOTHING", ("$system", system.Id));
        var dir = TargetDir(connection, transaction, system);
        var locals = rows.Where(r => !r.Value.Remote).Select(r => r.Key).Order(StringComparer.Ordinal).ToList();
        var links = new Dictionary<string, int>(StringComparer.Ordinal);
        var keep = new HashSet<string>(StringComparer.Ordinal);
        int added = 0, updated = 0;
        foreach (var game in wanted)
        {
            if (LocalFor(game, rows, locals) is { } local)
            {
                links.TryAdd(local, game.RommId);
                continue;
            }

            // A system whose show_remote is off links its local games to the server's but shows none of the others.
            if (!system.ShowRemote)
            {
                continue;
            }

            keep.Add(game.PathKey);
            if (!rows.TryGetValue(game.PathKey, out var row))
            {
                WriteRemote(connection, transaction, system.Id, dir, game, null);
                added++;
                changed.Add(new GameKey(system.Id, game.PathKey));
                written.Add(new GameKey(system.Id, game.PathKey));
            }
            else if (row.RommId != game.RommId || row.MtimeMs != game.UpdatedMs || row.SizeBytes != game.SizeBytes
                || row.DirId != dir || !string.Equals(row.RelPath, game.RelPath, StringComparison.Ordinal)
                || !string.Equals(row.Region, game.Region, StringComparison.Ordinal)
                || (row.RommMetadata && !string.Equals(row.AgeRatingsText, AgeRatings.Format(game.Metadata.AgeRatings), StringComparison.Ordinal)))
            {
                // RomM changed it (new art, say): the next RomM art batch asks again (ScrapeStore.RommGames).
                Execute(connection, transaction, "DELETE FROM scrape_log WHERE game_id = $id AND scraper = 'romm'", ("$id", row.GameId));
                WriteRemote(connection, transaction, system.Id, dir, game, row.GameId);
                updated++;
                changed.Add(new GameKey(system.Id, game.PathKey));
                written.Add(new GameKey(system.Id, game.PathKey));
            }
        }

        var removed = 0;
        var linked = 0;
        foreach (var (key, row) in rows)
        {
            if (row.Remote && !keep.Contains(key))
            {
                Execute(connection, transaction, "DELETE FROM games WHERE game_id = $id", ("$id", row.GameId));
                removed++;
                changed.Add(new GameKey(system.Id, key));
            }
            else if (!row.Remote)
            {
                long? link = links.TryGetValue(key, out var rommId) ? rommId : null;
                if (link != row.RommId)
                {
                    Execute(connection, transaction, "UPDATE games SET romm_id = $romm WHERE game_id = $id", ("$romm", link), ("$id", row.GameId));
                    linked += link is null ? 0 : 1;
                }
            }
        }

        Execute(connection, transaction, """
            DELETE FROM rom_dirs WHERE system_id = $system AND position < 0 AND NOT EXISTS (SELECT 1 FROM games g WHERE g.dir_id = rom_dirs.dir_id);
            UPDATE systems SET remote_count = (SELECT COUNT(*) FROM games WHERE system_id = $system AND remote = 1) WHERE system_id = $system;
            """, ("$system", system.Id));
        return (added, updated, removed, linked);
    }

    /// <summary>The local game <paramref name="game"/> already is: the same path, or for a folder ROM the first file inside it.</summary>
    private static string? LocalFor(RemoteGame game, Dictionary<string, Row> rows, List<string> locals)
    {
        if (rows.TryGetValue(game.PathKey, out var row) && !row.Remote)
        {
            return game.PathKey;
        }

        if (game.Folder is null)
        {
            return null;
        }

        var prefix = game.Folder + "/";
        var index = locals.BinarySearch(prefix, StringComparer.Ordinal);
        index = index < 0 ? ~index : index;
        return index < locals.Count && locals[index].StartsWith(prefix, StringComparison.Ordinal) ? locals[index] : null;
    }

    /// <summary>
    /// The folder the system's remote games would be downloaded into: its first folder at the last scan, else its
    /// first folder by config (a row of its own, position -1, which a scan of that folder takes over).
    /// </summary>
    private static long TargetDir(SqliteConnection connection, SqliteTransaction transaction, SystemConfig system)
    {
        using (var first = connection.CreateCommand())
        {
            first.Transaction = transaction;
            first.CommandText = "SELECT dir_id FROM rom_dirs WHERE system_id = $system AND position >= 0 ORDER BY position LIMIT 1";
            first.Parameters.AddWithValue("$system", system.Id);
            if (first.ExecuteScalar() is long id)
            {
                return id;
            }
        }

        var path = Path.TrimEndingDirectorySeparator(system.RomDirs[0]);
        using var upsert = connection.CreateCommand();
        upsert.Transaction = transaction;
        upsert.CommandText = """
            INSERT INTO rom_dirs (system_id, position, path) VALUES ($system, -1, $path)
            ON CONFLICT (system_id, path) DO UPDATE SET position = position
            RETURNING dir_id
            """;
        upsert.Parameters.AddWithValue("$system", system.Id);
        upsert.Parameters.AddWithValue("$path", path);
        return (long)upsert.ExecuteScalar()!;
    }

    private static void WriteRemote(SqliteConnection connection, SqliteTransaction transaction, string systemId, long dir, RemoteGame game, long? gameId)
    {
        var title = TitleParser.Parse(FileStem(game.RelPath));
        if (game.Title is { } rommTitle)
        {
            // A lone disc keeps its number, as a scraped title does (A4).
            var full = title.Disc is { } disc ? $"{rommTitle} (Disc {disc})" : rommTitle;
            title = title with { Title = full, SortTitle = TitleParser.SortKey(full) };
        }

        using var write = connection.CreateCommand();
        write.Transaction = transaction;
        write.CommandText = gameId is null
            ? """
              INSERT INTO games (system_id, dir_id, rel_path, path_key, size_bytes, mtime_ms, title, sort_title, region, languages,
                                 revision, disc, tags, crc32, md5, sha1, remote, romm_id)
              VALUES ($system, $dir, $rel, $key, $size, $mtime, $title, $sort, $region, $languages, $revision, $disc, $tags,
                      $crc, $md5, $sha1, 1, $romm)
              RETURNING game_id
              """
            : """
              UPDATE games SET dir_id = $dir, rel_path = $rel, size_bytes = $size, mtime_ms = $mtime, title = $title, sort_title = $sort,
                  region = $region, languages = $languages, revision = $revision, disc = $disc, tags = $tags,
                  crc32 = $crc, md5 = $md5, sha1 = $sha1, romm_id = $romm
              WHERE game_id = $id
              RETURNING game_id
              """;
        foreach (var (name, value) in (ReadOnlySpan<(string, object?)>)[
            ("$system", systemId), ("$dir", dir), ("$rel", game.RelPath), ("$key", game.PathKey), ("$size", game.SizeBytes),
            ("$mtime", game.UpdatedMs), ("$title", title.Title), ("$sort", title.SortTitle), ("$region", game.Region),
            ("$languages", title.Languages), ("$revision", title.Revision), ("$disc", title.Disc), ("$tags", title.Tags),
            ("$crc", game.Crc32), ("$md5", game.Md5), ("$sha1", game.Sha1), ("$romm", game.RommId), ("$id", gameId)])
        {
            write.Parameters.AddWithValue(name, value ?? DBNull.Value);
        }

        var id = (long)write.ExecuteScalar()!;
        WriteRemoteMetadata(connection, transaction, id, game);
    }

    /// <summary>RomM's metadata for a remote game, unless a scrape has given it another provider's.</summary>
    private static void WriteRemoteMetadata(SqliteConnection connection, SqliteTransaction transaction, long gameId, RemoteGame game)
    {
        var m = game.Metadata;
        using var upsert = connection.CreateCommand();
        upsert.Transaction = transaction;
        upsert.CommandText = """
            INSERT INTO metadata (game_id, title, description, release_date, developer, publisher, genre, players, rating, age_ratings, source)
            VALUES ($id, $title, $description, $release, $developer, $publisher, $genre, $players, $rating, $ages, 'romm')
            ON CONFLICT (game_id) DO UPDATE SET title = excluded.title, description = excluded.description,
                release_date = excluded.release_date, developer = excluded.developer, publisher = excluded.publisher,
                genre = excluded.genre, players = excluded.players, rating = excluded.rating, age_ratings = excluded.age_ratings
            WHERE metadata.source = 'romm'
            """;
        foreach (var (name, value) in (ReadOnlySpan<(string, object?)>)[
            ("$id", gameId), ("$title", game.Title), ("$description", m.Description), ("$release", m.ReleaseDate),
            ("$developer", m.Developer), ("$publisher", m.Publisher), ("$genre", m.Genre), ("$players", m.Players), ("$rating", m.Rating),
            ("$ages", AgeRatings.Format(m.AgeRatings))])
        {
            upsert.Parameters.AddWithValue(name, value ?? DBNull.Value);
        }

        upsert.ExecuteNonQuery();
    }

    /// <summary>
    /// A remote game downloaded (A5 RomM, "Downloading"): its row becomes local, with its file's size and times as a
    /// scan would read them, keeping its id, so its media, metadata, favourite and history stay. Its hashes go, as new
    /// content's do in a scan: RomM's are of an archive's contents, not of the file. False when it's no longer a remote
    /// row (a sync or a scan got there first).
    /// </summary>
    public static bool MarkDownloaded(SqliteConnection connection, GameKey game, long sizeBytes, long mtimeMs, long addedMs)
    {
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = """
            UPDATE games SET remote = 0, size_bytes = $size, mtime_ms = $mtime, added_ms = $added, crc32 = NULL, md5 = NULL, sha1 = NULL
            WHERE system_id = $system AND path_key = $key AND remote = 1
            """;
        foreach (var (name, value) in (ReadOnlySpan<(string, object)>)[
            ("$system", game.SystemId), ("$key", game.PathKey), ("$size", sizeBytes), ("$mtime", mtimeMs), ("$added", addedMs)])
        {
            command.Parameters.AddWithValue(name, value);
        }

        if (command.ExecuteNonQuery() == 0)
        {
            return false;
        }

        command.CommandText = """
            UPDATE systems SET game_count = (SELECT COUNT(*) FROM games WHERE system_id = $system AND remote = 0),
                remote_count = (SELECT COUNT(*) FROM games WHERE system_id = $system AND remote = 1)
            WHERE system_id = $system
            """;
        command.ExecuteNonQuery();
        transaction.Commit();
        return true;
    }

    private static Dictionary<string, Row> LoadRows(SqliteConnection connection, SqliteTransaction transaction, string systemId)
    {
        using var select = connection.CreateCommand();
        select.Transaction = transaction;
        // The age ratings too: catalogues of RomFields 4 (2026-12-20) brought them with no change to a ROM's time, and a
        // remote game's are stored without waiting for RomM to change it.
        select.CommandText = """
            SELECT g.path_key, g.game_id, g.rel_path, g.remote, g.romm_id, g.dir_id, g.size_bytes, g.mtime_ms, g.region,
                   COALESCE(mt.source = 'romm', 0), mt.age_ratings
            FROM games g LEFT JOIN metadata mt ON mt.game_id = g.game_id
            WHERE g.system_id = $system
            """;
        select.Parameters.AddWithValue("$system", systemId);
        using var reader = select.ExecuteReader();
        var rows = new Dictionary<string, Row>(StringComparer.Ordinal);
        while (reader.Read())
        {
            rows[reader.GetString(0)] = new Row(
                reader.GetInt64(1), reader.GetString(2), reader.GetBoolean(3), reader.IsDBNull(4) ? null : reader.GetInt64(4),
                reader.GetInt64(5), reader.GetInt64(6), reader.GetInt64(7), reader.IsDBNull(8) ? null : reader.GetString(8),
                reader.GetBoolean(9), reader.IsDBNull(10) ? null : reader.GetString(10));
        }

        return rows;
    }

    /// <summary>The RomM ROM <paramref name="game"/> was saved to on <paramref name="server"/> (userdata.db); null when none.</summary>
    public static int? GetRommLink(SqliteConnection connection, GameKey game, string server)
    {
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT rom_id FROM user.romm_links WHERE system_id = $system AND path_key = $key AND server = $server";
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$server", server);
        return command.ExecuteScalar() is long id ? (int)id : null;
    }

    /// <summary>Links <paramref name="game"/> to a RomM ROM on <paramref name="server"/>, or with null unlinks it.</summary>
    public static void SetRommLink(SqliteConnection connection, GameKey game, string server, int? romId)
    {
        using var command = connection.CreateCommand();
        command.CommandText = romId is null
            ? "DELETE FROM user.romm_links WHERE system_id = $system AND path_key = $key AND server = $server"
            : """
              INSERT INTO user.romm_links (system_id, path_key, server, rom_id) VALUES ($system, $key, $server, $rom)
              ON CONFLICT (system_id, path_key, server) DO UPDATE SET rom_id = excluded.rom_id
              """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$server", server);
        command.Parameters.AddWithValue("$rom", (object?)romId ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    private static void Execute(SqliteConnection connection, SqliteTransaction transaction, string sql, params (string Name, object? Value)[] values)
    {
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = sql;
        foreach (var (name, value) in values)
        {
            command.Parameters.AddWithValue(name, value ?? DBNull.Value);
        }

        command.ExecuteNonQuery();
    }
}

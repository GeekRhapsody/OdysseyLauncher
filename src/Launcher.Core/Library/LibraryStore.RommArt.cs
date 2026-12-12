using System.Globalization;
using Launcher.Core.Media;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

/// <summary>A remote game's kind of art the grid or its details want and it has no file of, with what fetching it needs.</summary>
public sealed record RommArtWant(long GameId, GameKey Game, string RelPath, long RommId, string Kind);

// RomM's art for its remote games, fetched as they're shown (2026-12-11, A5 RomM, "Art on demand"): romm_art rows,
// apart from media so scans, scrapes and clears never see them.
internal static partial class LibraryStore
{
    /// <summary>
    /// The kinds of <paramref name="kinds"/> each of <paramref name="gameIds"/> that's a remote game linked to a RomM ROM
    /// has neither a media row nor a <c>romm_art</c> row of, in <paramref name="gameIds"/>' order, then the kinds' order.
    /// </summary>
    public static List<RommArtWant> RommArtWants(SqliteConnection connection, IReadOnlyList<long> gameIds, IReadOnlyList<string> kinds)
    {
        const int Chunk = 500;
        var games = new Dictionary<long, (GameKey Game, string RelPath, long RommId)>();
        var has = new HashSet<(long, string)>();
        for (var start = 0; start < gameIds.Count; start += Chunk)
        {
            using var command = connection.CreateCommand();
            var ids = new string[Math.Min(Chunk, gameIds.Count - start)];
            for (var i = 0; i < ids.Length; i++)
            {
                ids[i] = "$g" + i.ToString(CultureInfo.InvariantCulture);
                command.Parameters.AddWithValue(ids[i], gameIds[start + i]);
            }

            var list = string.Join(", ", ids);
            command.CommandText = $"""
                SELECT game_id, system_id, path_key, rel_path, romm_id FROM games
                WHERE game_id IN ({list}) AND remote = 1 AND romm_id IS NOT NULL;
                SELECT game_id, kind FROM media WHERE game_id IN ({list})
                UNION ALL SELECT game_id, kind FROM romm_art WHERE game_id IN ({list});
                """;
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                games[reader.GetInt64(0)] = (new GameKey(reader.GetString(1), reader.GetString(2)), reader.GetString(3), reader.GetInt64(4));
            }

            reader.NextResult();
            while (reader.Read())
            {
                has.Add((reader.GetInt64(0), reader.GetString(1)));
            }
        }

        var wants = new List<RommArtWant>();
        foreach (var id in gameIds)
        {
            if (!games.TryGetValue(id, out var game))
            {
                continue;
            }

            foreach (var kind in kinds)
            {
                if (!has.Contains((id, kind)))
                {
                    wants.Add(new RommArtWant(id, game.Game, game.RelPath, game.RommId, kind));
                }
            }
        }

        return wants;
    }

    /// <summary>Records a remote game's art of a kind, fetched into <c>DataDir/romm/art</c>; false when the game is gone.</summary>
    /// <param name="media">Its path as stored: <c>romm-art/&lt;system&gt;/&lt;folder&gt;/&lt;name&gt;.&lt;ext&gt;</c>.</param>
    public static bool AddRommArt(SqliteConnection connection, long gameId, string kind, StoredMedia media)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO romm_art (game_id, kind, path, width, height, size_bytes, mtime_ms)
            SELECT $id, $kind, $path, $width, $height, $size, $mtime WHERE EXISTS (SELECT 1 FROM games WHERE game_id = $id)
            ON CONFLICT (game_id, kind) DO UPDATE SET path = excluded.path, width = excluded.width, height = excluded.height,
                size_bytes = excluded.size_bytes, mtime_ms = excluded.mtime_ms
            """;
        command.Parameters.AddWithValue("$id", gameId);
        command.Parameters.AddWithValue("$kind", kind);
        command.Parameters.AddWithValue("$path", media.RelativePath);
        command.Parameters.AddWithValue("$width", media.Width > 0 ? media.Width : DBNull.Value);
        command.Parameters.AddWithValue("$height", media.Height > 0 ? media.Height : DBNull.Value);
        command.Parameters.AddWithValue("$size", media.SizeBytes);
        command.Parameters.AddWithValue("$mtime", media.MtimeMs);
        return command.ExecuteNonQuery() > 0;
    }

    /// <summary>Deletes every <c>romm_art</c> row, at start-up (its folder goes too); returns how many went.</summary>
    public static int ClearRommArt(SqliteConnection connection)
    {
        using var command = connection.CreateCommand();
        command.CommandText = "DELETE FROM romm_art";
        return command.ExecuteNonQuery();
    }

    /// <summary>Deletes the games' <c>romm_art</c> rows and returns their paths, as stored, for their files to go too.</summary>
    public static List<string> DeleteRommArt(SqliteConnection connection, IReadOnlyCollection<GameKey> games)
    {
        var paths = new List<string>();
        if (games.Count == 0)
        {
            return paths;
        }

        using var transaction = connection.BeginTransaction();
        using var select = connection.CreateCommand();
        select.Transaction = transaction;
        select.CommandText = """
            DELETE FROM romm_art WHERE game_id = (SELECT game_id FROM games WHERE system_id = $system AND path_key = $key)
            RETURNING path
            """;
        foreach (var game in games)
        {
            select.Parameters.Clear();
            select.Parameters.AddWithValue("$system", game.SystemId);
            select.Parameters.AddWithValue("$key", game.PathKey);
            using var reader = select.ExecuteReader();
            while (reader.Read())
            {
                paths.Add(reader.GetString(0));
            }
        }

        transaction.Commit();
        return paths;
    }
}

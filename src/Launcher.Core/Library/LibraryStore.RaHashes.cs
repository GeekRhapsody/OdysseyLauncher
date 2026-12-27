using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

/// <summary>A ROM's hash for RetroAchievements (null: it couldn't be hashed), and the file it was read from.</summary>
internal sealed record RaHash(string? Hash, long SizeBytes, long MtimeMs);

// A game's hash for RetroAchievements (library.db, migration 0009; A5 "RetroAchievements").
internal static partial class LibraryStore
{
    public static RaHash? GetRaHash(SqliteConnection connection, GameKey game)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT h.hash, h.size_bytes, h.mtime_ms FROM ra_hashes h JOIN games g USING (game_id) WHERE g.system_id = $system AND g.path_key = $key
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        using var reader = command.ExecuteReader();
        return reader.Read() ? new RaHash(reader.IsDBNull(0) ? null : reader.GetString(0), reader.GetInt64(1), reader.GetInt64(2)) : null;
    }

    /// <summary>Does nothing for a game that left the library meanwhile.</summary>
    public static void SetRaHash(SqliteConnection connection, GameKey game, RaHash hash)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO ra_hashes (game_id, hash, size_bytes, mtime_ms)
            SELECT game_id, $hash, $size, $mtime FROM games WHERE system_id = $system AND path_key = $key
            ON CONFLICT (game_id) DO UPDATE SET hash = excluded.hash, size_bytes = excluded.size_bytes, mtime_ms = excluded.mtime_ms
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$hash", (object?)hash.Hash ?? DBNull.Value);
        command.Parameters.AddWithValue("$size", hash.SizeBytes);
        command.Parameters.AddWithValue("$mtime", hash.MtimeMs);
        command.ExecuteNonQuery();
    }
}

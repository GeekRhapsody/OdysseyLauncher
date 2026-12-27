using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Romm;

/// <summary>A local game tied to a RomM ROM: downloaded from it, matched to it by a sync, or saved to it.</summary>
public sealed record RommLinkedGame(GameKey Game, int RomId);

// The SQL behind the sync itself: each save's record of its last sync, the paths a game wrote, and which games are
// tied to RomM ROMs (userdata.db, migration 0012).
internal static partial class RommSaveStore
{
    /// <summary>The record of each of the game's saves the profile synced, by slot.</summary>
    public static Dictionary<string, StoredRecord> Records(SqliteConnection connection, string profile, GameKey game)
    {
        using var command = GameCommand(connection, null, """
            SELECT slot, local_name, local_md5, server_md5, server_save_id, seen_server_md5, synced_at
            FROM user.save_sync WHERE profile = $profile AND system_id = $system AND path_key = $key
            """, profile, game);
        using var reader = command.ExecuteReader();
        var records = new Dictionary<string, StoredRecord>(StringComparer.Ordinal);
        while (reader.Read())
        {
            records[reader.GetString(0)] = new StoredRecord(
                reader.GetString(1), Text(reader, 2), Text(reader, 3), reader.IsDBNull(4) ? null : reader.GetInt32(4), Text(reader, 5),
                reader.IsDBNull(6) ? null : reader.GetInt64(6));
        }

        return records;
    }

    public static void SetRecord(SqliteConnection connection, string profile, GameKey game, string slot, int romId, StoredRecord record)
    {
        using var command = GameCommand(connection, null, """
            INSERT INTO user.save_sync (profile, system_id, path_key, slot, rom_id, local_name, local_md5, server_md5, server_save_id, seen_server_md5, synced_at)
            VALUES ($profile, $system, $key, $slot, $rom, $name, $local, $server, $save, $seen, $at)
            ON CONFLICT (profile, system_id, path_key, slot) DO UPDATE SET
              rom_id = excluded.rom_id, local_name = excluded.local_name, local_md5 = excluded.local_md5, server_md5 = excluded.server_md5,
              server_save_id = excluded.server_save_id, seen_server_md5 = excluded.seen_server_md5, synced_at = excluded.synced_at
            """, profile, game);
        command.Parameters.AddWithValue("$slot", slot);
        command.Parameters.AddWithValue("$rom", romId);
        command.Parameters.AddWithValue("$name", record.LocalName);
        command.Parameters.AddWithValue("$local", (object?)record.LocalMd5 ?? DBNull.Value);
        command.Parameters.AddWithValue("$server", (object?)record.ServerMd5 ?? DBNull.Value);
        command.Parameters.AddWithValue("$save", (object?)record.ServerSaveId ?? DBNull.Value);
        command.Parameters.AddWithValue("$seen", (object?)record.SeenServerMd5 ?? DBNull.Value);
        command.Parameters.AddWithValue("$at", (object?)record.SyncedAt ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    /// <summary>What the server had at the last negotiation, for the status while offline; the record is made if there's none.</summary>
    public static void SetSeen(SqliteConnection connection, string profile, GameKey game, string slot, int romId, string localName, string? seen)
    {
        using var command = GameCommand(connection, null, """
            INSERT INTO user.save_sync (profile, system_id, path_key, slot, rom_id, local_name, seen_server_md5)
            VALUES ($profile, $system, $key, $slot, $rom, $name, $seen)
            ON CONFLICT (profile, system_id, path_key, slot) DO UPDATE SET seen_server_md5 = excluded.seen_server_md5
            """, profile, game);
        command.Parameters.AddWithValue("$slot", slot);
        command.Parameters.AddWithValue("$rom", romId);
        command.Parameters.AddWithValue("$name", localName);
        command.Parameters.AddWithValue("$seen", (object?)seen ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    public static List<string> Learned(SqliteConnection connection, string profile, GameKey game)
    {
        using var command = GameCommand(connection, null, "SELECT path FROM user.save_learned WHERE profile = $profile AND system_id = $system AND path_key = $key ORDER BY path", profile, game);
        using var reader = command.ExecuteReader();
        var paths = new List<string>();
        while (reader.Read())
        {
            paths.Add(reader.GetString(0));
        }

        return paths;
    }

    public static void AddLearned(SqliteConnection connection, string profile, GameKey game, IReadOnlyList<string> paths)
    {
        foreach (var path in paths)
        {
            using var command = GameCommand(connection, null, "INSERT OR IGNORE INTO user.save_learned VALUES ($profile, $system, $key, $path)", profile, game);
            command.Parameters.AddWithValue("$path", path);
            command.ExecuteNonQuery();
        }
    }

    /// <summary>
    /// Every local game tied to a RomM ROM: by the sync (<c>romm_id</c>), else saved to it on <paramref name="server"/>
    /// (<c>romm_links</c>).
    /// </summary>
    public static List<RommLinkedGame> LinkedGames(SqliteConnection connection, string server)
    {
        using var command = Command(connection, null, """
            SELECT g.system_id, g.path_key, COALESCE(g.romm_id, l.rom_id)
            FROM games g LEFT JOIN user.romm_links l ON l.system_id = g.system_id AND l.path_key = g.path_key AND l.server = $server
            WHERE g.remote = 0 AND (g.romm_id IS NOT NULL OR l.rom_id IS NOT NULL)
            """);
        command.Parameters.AddWithValue("$server", server);
        using var reader = command.ExecuteReader();
        var games = new List<RommLinkedGame>();
        while (reader.Read())
        {
            games.Add(new RommLinkedGame(new GameKey(reader.GetString(0), reader.GetString(1)), (int)reader.GetInt64(2)));
        }

        return games;
    }

    /// <summary>The system's local games tied to no RomM ROM on <paramref name="server"/>: a pass adds a PC game with saves to RomM (R3).</summary>
    public static List<GameKey> UnlinkedGames(SqliteConnection connection, string server, string systemId)
    {
        using var command = Command(connection, null, """
            SELECT g.system_id, g.path_key
            FROM games g LEFT JOIN user.romm_links l ON l.system_id = g.system_id AND l.path_key = g.path_key AND l.server = $server
            WHERE g.system_id = $system AND g.remote = 0 AND g.romm_id IS NULL AND l.rom_id IS NULL
            """);
        command.Parameters.AddWithValue("$server", server);
        command.Parameters.AddWithValue("$system", systemId);
        using var reader = command.ExecuteReader();
        var games = new List<GameKey>();
        while (reader.Read())
        {
            games.Add(new GameKey(reader.GetString(0), reader.GetString(1)));
        }

        return games;
    }

    /// <summary>The games the profile has records for (a pass looks at them even when their files are gone).</summary>
    public static HashSet<GameKey> RecordedGames(SqliteConnection connection, string profile)
    {
        using var command = Command(connection, null, "SELECT DISTINCT system_id, path_key FROM user.save_sync WHERE profile = $profile");
        command.Parameters.AddWithValue("$profile", profile);
        using var reader = command.ExecuteReader();
        var games = new HashSet<GameKey>();
        while (reader.Read())
        {
            games.Add(new GameKey(reader.GetString(0), reader.GetString(1)));
        }

        return games;
    }

    /// <summary>The games whose saves the profile couldn't send after playing them (migration 0014).</summary>
    public static HashSet<GameKey> UnsentGames(SqliteConnection connection, string profile)
    {
        using var command = Command(connection, null, "SELECT system_id, path_key FROM user.romm_save_unsent WHERE profile = $profile");
        command.Parameters.AddWithValue("$profile", profile);
        using var reader = command.ExecuteReader();
        var games = new HashSet<GameKey>();
        while (reader.Read())
        {
            games.Add(new GameKey(reader.GetString(0), reader.GetString(1)));
        }

        return games;
    }

    /// <summary>Marks the game's saves as not sent yet for the profile, or as sent.</summary>
    public static void SetUnsent(SqliteConnection connection, string profile, GameKey game, bool unsent)
    {
        using var command = GameCommand(connection, null, unsent
            ? "INSERT OR IGNORE INTO user.romm_save_unsent VALUES ($profile, $system, $key)"
            : "DELETE FROM user.romm_save_unsent WHERE profile = $profile AND system_id = $system AND path_key = $key", profile, game);
        command.ExecuteNonQuery();
    }

    /// <summary>Queues a finished play session for the profile's RomM user (R2 phase 5).</summary>
    public static void QueuePlay(SqliteConnection connection, string profile, RommPlaySession play)
    {
        using var command = Command(connection, null, """
            INSERT INTO user.romm_play_queue (profile, rom_id, start_time, end_time, duration_ms) VALUES ($profile, $rom, $start, $end, $ms)
            """);
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$rom", play.RomId ?? 0);
        command.Parameters.AddWithValue("$start", play.StartTime.ToUnixTimeMilliseconds());
        command.Parameters.AddWithValue("$end", play.EndTime.ToUnixTimeMilliseconds());
        command.Parameters.AddWithValue("$ms", play.DurationMs);
        command.ExecuteNonQuery();
    }

    /// <summary>The profile's oldest queued play sessions, at most <paramref name="limit"/>, each with its id in the queue.</summary>
    public static List<(long Id, RommPlaySession Play)> QueuedPlays(SqliteConnection connection, string profile, int limit)
    {
        using var command = Command(connection, null, "SELECT id, rom_id, start_time, end_time, duration_ms FROM user.romm_play_queue WHERE profile = $profile ORDER BY id LIMIT $limit");
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$limit", limit);
        using var reader = command.ExecuteReader();
        var plays = new List<(long, RommPlaySession)>();
        while (reader.Read())
        {
            plays.Add((reader.GetInt64(0), new RommPlaySession(
                (int)reader.GetInt64(1), SyncedSaves.Autosave, DateTimeOffset.FromUnixTimeMilliseconds(reader.GetInt64(2)),
                DateTimeOffset.FromUnixTimeMilliseconds(reader.GetInt64(3)), reader.GetInt64(4))));
        }

        return plays;
    }

    public static void DeletePlays(SqliteConnection connection, IReadOnlyList<long> ids)
    {
        foreach (var id in ids)
        {
            using var command = Command(connection, null, "DELETE FROM user.romm_play_queue WHERE id = $id");
            command.Parameters.AddWithValue("$id", id);
            command.ExecuteNonQuery();
        }
    }

    private static string? Text(SqliteDataReader reader, int column) => reader.IsDBNull(column) ? null : reader.GetString(column);

    private static SqliteCommand GameCommand(SqliteConnection connection, SqliteTransaction? transaction, string sql, string profile, GameKey game)
    {
        var command = Command(connection, transaction, sql);
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        return command;
    }
}

/// <summary>A save's record as stored: <see cref="SyncRecord"/>'s MD5s, with its name here, the server's save and what was seen there last.</summary>
internal sealed record StoredRecord(string LocalName, string? LocalMd5, string? ServerMd5, int? ServerSaveId, string? SeenServerMd5, long? SyncedAt)
{
    /// <summary>Null when it was never synced (only seen).</summary>
    public SyncRecord? Last => SyncedAt is null ? null : new SyncRecord(LocalMd5, ServerMd5);

    /// <summary>
    /// A state the player deleted, none here and one still on the server: the next sync that sends deletes that one there
    /// (<see cref="RommSaveSync.DeleteStateAsync"/>). A state gone from here any other way keeps both its MD5s.
    /// </summary>
    public bool DeletionOwed => SyncedAt is not null && LocalMd5 is null && ServerMd5 is not null;
}

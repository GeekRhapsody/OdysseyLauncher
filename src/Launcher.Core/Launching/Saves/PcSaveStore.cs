using Launcher.Core.Library;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Launching.Saves;

/// <summary>The SQL behind <see cref="PcSaves"/>: a PC game's save settings and whose saves are in its folders (userdata.db, A4).</summary>
internal static class PcSaveStore
{
    public static GameSaveSettings Settings(SqliteConnection connection, GameKey game)
    {
        var paths = new List<string>();
        using (var command = Command(connection, null, "SELECT path FROM user.pc_save_paths WHERE system_id = $system AND path_key = $key ORDER BY seq", game))
        {
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                paths.Add(reader.GetString(0));
            }
        }

        using var overrides = Command(connection, null, "SELECT save_entry, steam_cloud_off FROM user.game_overrides WHERE system_id = $system AND path_key = $key", game);
        using var row = overrides.ExecuteReader();
        return row.Read()
            ? new GameSaveSettings(paths, row.IsDBNull(0) ? null : row.GetString(0), row.GetInt64(1) != 0)
            : new GameSaveSettings(paths, null, false);
    }

    public static void SetSettings(SqliteConnection connection, GameKey game, GameSaveSettings settings)
    {
        using var transaction = connection.BeginTransaction();
        using (var delete = Command(connection, transaction, "DELETE FROM user.pc_save_paths WHERE system_id = $system AND path_key = $key", game))
        {
            delete.ExecuteNonQuery();
        }

        for (var i = 0; i < settings.OwnPaths.Count; i++)
        {
            using var insert = Command(connection, transaction, "INSERT INTO user.pc_save_paths VALUES ($system, $key, $seq, $path)", game);
            insert.Parameters.AddWithValue("$seq", i);
            insert.Parameters.AddWithValue("$path", settings.OwnPaths[i]);
            insert.ExecuteNonQuery();
        }

        using var upsert = Command(connection, transaction, """
            INSERT INTO user.game_overrides (system_id, path_key, save_entry, steam_cloud_off) VALUES ($system, $key, $entry, $off)
            ON CONFLICT (system_id, path_key) DO UPDATE SET save_entry = excluded.save_entry, steam_cloud_off = excluded.steam_cloud_off
            """, game);
        upsert.Parameters.AddWithValue("$entry", (object?)settings.ChosenEntry ?? DBNull.Value);
        upsert.Parameters.AddWithValue("$off", settings.SteamCloudOff ? 1 : 0);
        upsert.ExecuteNonQuery();
        transaction.Commit();
    }

    /// <summary>Whose saves are in the game's own folders, and what they held when the launcher last left them (<see cref="PcSaves"/>' stamp); null when not recorded.</summary>
    public static (string? Owner, string? Stamp) OwnerAndStamp(SqliteConnection connection, GameKey game)
    {
        using var command = Command(connection, null, "SELECT profile, stamp FROM user.pc_save_owner WHERE system_id = $system AND path_key = $key", game);
        using var reader = command.ExecuteReader();
        return reader.Read() ? (reader.GetString(0), reader.IsDBNull(1) ? null : reader.GetString(1)) : (null, null);
    }

    /// <summary>Records whose saves the game's folders hold, and their stamp (null: not known, as when another program put them there).</summary>
    public static void SetOwner(SqliteConnection connection, GameKey game, string profile, string? stamp = null)
    {
        using var command = Command(connection, null, """
            INSERT INTO user.pc_save_owner (system_id, path_key, profile, stamp) VALUES ($system, $key, $profile, $stamp)
            ON CONFLICT (system_id, path_key) DO UPDATE SET profile = excluded.profile, stamp = excluded.stamp
            """, game);
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$stamp", (object?)stamp ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    /// <summary>The folders and files found for the game, the most files first.</summary>
    public static List<FoundFolder> Found(SqliteConnection connection, GameKey game)
    {
        using var command = Command(connection, null,
            "SELECT folder, files, file, profile FROM user.pc_save_found WHERE system_id = $system AND path_key = $key ORDER BY files DESC, folder", game);
        using var reader = command.ExecuteReader();
        var found = new List<FoundFolder>();
        while (reader.Read())
        {
            found.Add(new FoundFolder(reader.GetString(0), reader.GetInt32(1), reader.GetInt64(2) != 0, reader.GetString(3)));
        }

        return found;
    }

    /// <summary>Keeps what a session found, replacing what an earlier one found at the same path.</summary>
    public static void AddFound(SqliteConnection connection, GameKey game, IReadOnlyList<FoundSave> found, string profile, long now)
    {
        using var transaction = connection.BeginTransaction();
        foreach (var save in found)
        {
            using var command = Command(connection, transaction, """
                INSERT INTO user.pc_save_found (system_id, path_key, folder, files, file, profile, found_at) VALUES ($system, $key, $folder, $files, $file, $profile, $now)
                ON CONFLICT (system_id, path_key, folder) DO UPDATE SET files = excluded.files, file = excluded.file, profile = excluded.profile, found_at = excluded.found_at
                """, game);
            command.Parameters.AddWithValue("$folder", save.Path);
            command.Parameters.AddWithValue("$files", save.Files);
            command.Parameters.AddWithValue("$file", save.IsFile ? 1 : 0);
            command.Parameters.AddWithValue("$profile", profile);
            command.Parameters.AddWithValue("$now", now);
            command.ExecuteNonQuery();
        }

        transaction.Commit();
    }

    public static void ClearFound(SqliteConnection connection, GameKey game)
    {
        using var command = Command(connection, null, "DELETE FROM user.pc_save_found WHERE system_id = $system AND path_key = $key", game);
        command.ExecuteNonQuery();
    }

    private static SqliteCommand Command(SqliteConnection connection, SqliteTransaction? transaction, string sql, GameKey game)
    {
        var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = sql;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        return command;
    }
}

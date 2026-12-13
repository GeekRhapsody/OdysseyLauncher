using Microsoft.Data.Sqlite;

namespace Launcher.Core.Romm;

/// <summary>The SQL behind R2's save sync: profiles' RomM accounts (userdata.db, migration 0012).</summary>
internal static partial class RommSaveStore
{
    public static RommAccount? Account(SqliteConnection connection, string profile)
    {
        using var command = Command(connection, null, $"SELECT {AccountColumns} FROM user.romm_accounts WHERE profile = $profile");
        command.Parameters.AddWithValue("$profile", profile);
        using var reader = command.ExecuteReader();
        return reader.Read() ? ReadAccount(reader) : null;
    }

    public static List<RommAccount> Accounts(SqliteConnection connection)
    {
        using var command = Command(connection, null, $"SELECT {AccountColumns} FROM user.romm_accounts ORDER BY profile");
        using var reader = command.ExecuteReader();
        var accounts = new List<RommAccount>();
        while (reader.Read())
        {
            accounts.Add(ReadAccount(reader));
        }

        return accounts;
    }

    /// <summary>Links the profile anew: its sync records belonged to the RomM user it had, so they go.</summary>
    public static void SetAccount(SqliteConnection connection, RommAccount account, long linkedAt)
    {
        using var transaction = connection.BeginTransaction();
        DeleteAccount(connection, transaction, account.Profile);
        using var insert = Command(connection, transaction, """
            INSERT INTO user.romm_accounts (profile, server, user_id, username, token_id, device_id, linked_at)
            VALUES ($profile, $server, $user, $name, $token, $device, $at)
            """);
        insert.Parameters.AddWithValue("$profile", account.Profile);
        insert.Parameters.AddWithValue("$server", account.Server);
        insert.Parameters.AddWithValue("$user", account.UserId);
        insert.Parameters.AddWithValue("$name", account.Username);
        insert.Parameters.AddWithValue("$token", (object?)account.TokenId ?? DBNull.Value);
        insert.Parameters.AddWithValue("$device", (object?)account.DeviceId ?? DBNull.Value);
        insert.Parameters.AddWithValue("$at", linkedAt);
        insert.ExecuteNonQuery();
        transaction.Commit();
    }

    public static void DeleteAccount(SqliteConnection connection, string profile)
    {
        using var transaction = connection.BeginTransaction();
        DeleteAccount(connection, transaction, profile);
        transaction.Commit();
    }

    public static void SetDevice(SqliteConnection connection, string profile, string deviceId)
    {
        using var command = Command(connection, null, "UPDATE user.romm_accounts SET device_id = $device WHERE profile = $profile");
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$device", deviceId);
        command.ExecuteNonQuery();
    }

    private const string AccountColumns = "profile, server, user_id, username, token_id, device_id";

    private static RommAccount ReadAccount(SqliteDataReader reader) =>
        new(reader.GetString(0), reader.GetString(1), reader.GetInt32(2), reader.GetString(3),
            reader.IsDBNull(4) ? null : reader.GetInt32(4), reader.IsDBNull(5) ? null : reader.GetString(5));

    /// <summary>An account goes with what was synced as it (its records); its queued play sessions too, being that user's.</summary>
    private static void DeleteAccount(SqliteConnection connection, SqliteTransaction transaction, string profile)
    {
        foreach (var table in (ReadOnlySpan<string>)["romm_accounts", "save_sync", "romm_play_queue"])
        {
            using var delete = Command(connection, transaction, $"DELETE FROM user.{table} WHERE profile = $profile");
            delete.Parameters.AddWithValue("$profile", profile);
            delete.ExecuteNonQuery();
        }
    }

    private static SqliteCommand Command(SqliteConnection connection, SqliteTransaction? transaction, string sql)
    {
        var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = sql;
        return command;
    }
}

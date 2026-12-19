using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

// A game's title id once it's known (userdata.db, migration 0015; A5 RomM, "Title ids").
internal static partial class LibraryStore
{
    public static GameTitleId? GetTitleId(SqliteConnection connection, GameKey game)
    {
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT title_id, source FROM user.game_title_ids WHERE system_id = $system AND path_key = $key";
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        using var reader = command.ExecuteReader();
        return reader.Read() ? new GameTitleId(reader.GetString(0), reader.GetString(1)) : null;
    }

    public static void SetTitleId(SqliteConnection connection, GameKey game, GameTitleId id)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_title_ids (system_id, path_key, title_id, source) VALUES ($system, $key, $id, $source)
            ON CONFLICT (system_id, path_key) DO UPDATE SET title_id = excluded.title_id, source = excluded.source
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$id", id.TitleId);
        command.Parameters.AddWithValue("$source", id.Source);
        command.ExecuteNonQuery();
    }
}
